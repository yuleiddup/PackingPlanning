"""
批量操作服务
提供高性能的批量数据库操作
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func
from loguru import logger

from app.models.material import Material
from app.models.container import Container
from app.models.material_assignment import MaterialAssignment
from app.utils.batch_utils import (
    batch_insert,
    batch_insert_with_validation,
    batch_update,
    batch_delete,
    batch_upsert,
    BatchOperationResult
)


class BatchService:
    """批量操作服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== 物料批量操作 ====================

    async def batch_create_materials(
        self,
        packing_plan_id: int,
        materials_data: List[Dict[str, Any]]
    ) -> BatchOperationResult:
        """
        批量创建物料

        Args:
            packing_plan_id: 装箱方案ID
            materials_data: 物料数据列表

        Returns:
            BatchOperationResult: 批量操作结果
        """
        logger.info(f"开始批量创建物料: 方案ID={packing_plan_id}, 数量={len(materials_data)}")

        # 为每条数据添加packing_plan_id
        for item in materials_data:
            item['packing_plan_id'] = packing_plan_id

        # 验证函数
        def validate_material(data: Dict) -> tuple[bool, str]:
            # 必填字段检查
            required_fields = ['material_code', 'material_name']
            for field in required_fields:
                if not data.get(field):
                    return False, f"缺少必填字段: {field}"

            # 数量验证
            quantity = data.get('quantity', 0)
            if quantity < 0:
                return False, "数量不能为负数"

            return True, ""

        # 批量插入（带验证）
        result = await batch_insert_with_validation(
            self.db,
            Material,
            materials_data,
            validator_func=validate_material,
            batch_size=100
        )

        logger.info(
            f"物料批量创建完成: 成功={result.created_count}, "
            f"失败={len(result.errors)}, 耗时={result.execution_time:.3f}秒"
        )

        return result

    async def batch_update_materials(
        self,
        updates: List[Dict[str, Any]]
    ) -> BatchOperationResult:
        """
        批量更新物料

        Args:
            updates: 更新数据列表，每项必须包含id

        Returns:
            BatchOperationResult: 批量操作结果
        """
        logger.info(f"开始批量更新物料: 数量={len(updates)}")

        result = await batch_update(self.db, Material, updates)

        logger.info(
            f"物料批量更新完成: 成功={result.updated_count}, "
            f"失败={len(result.errors)}, 耗时={result.execution_time:.3f}秒"
        )

        return result

    async def batch_delete_materials(
        self,
        material_ids: List[int]
    ) -> BatchOperationResult:
        """
        批量删除物料

        重要：删除物料前，会自动处理外键约束：
        1. 创建 version_change 记录用于记录删除操作（用于Excel导出显示已删除物料带删除线）
        2. 将物料信息保存到 version_changes 快照字段（用于Excel导出显示已删除物料）
        3. 将 version_changes.material_id 设为 NULL（保留版本历史）
        4. 删除所有相关的物料分配记录
        5. 删除物料本身

        Args:
            material_ids: 要删除的物料ID列表

        Returns:
            BatchOperationResult: 批量操作结果
        """
        from app.models.material_assignment import MaterialAssignment
        from app.models.version_change import VersionChange, ChangeType
        from app.models.packing_plan import PackingPlan
        from app.models.container import Container
        from sqlalchemy import select, delete as sql_delete, update as sql_update

        logger.info(f"开始批量删除物料: 数量={len(material_ids)}")

        # Step 1: Create version_change records for deleted materials
        # This enables Excel export to show deleted materials with strikethrough
        logger.info(f"创建删除记录到 version_changes (用于Excel导出显示删除线)...")
        for material_id in material_ids:
            # Get material info
            material_stmt = select(Material).where(Material.id == material_id)
            result = await self.db.execute(material_stmt)
            material = result.scalar_one_or_none()
            if not material:
                continue

            # Find all assignments for this material (to know which plans are affected)
            assignment_query = select(MaterialAssignment).where(
                MaterialAssignment.material_id == material_id
            )
            assignment_result = await self.db.execute(assignment_query)
            assignments = assignment_result.scalars().all()

            # Group by plan_id to create one version_change per plan
            plan_assignments = {}
            for assignment in assignments:
                if assignment.plan_id not in plan_assignments:
                    plan_assignments[assignment.plan_id] = []
                plan_assignments[assignment.plan_id].append(assignment)

            # Create version_change records for each affected plan
            for plan_id, plan_assignment_list in plan_assignments.items():
                # Get current plan version
                plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
                plan_result = await self.db.execute(plan_query)
                plan = plan_result.scalar_one_or_none()
                if not plan:
                    continue

                # Get container code and total quantity
                container_code = None
                total_quantity = 0
                for pa in plan_assignment_list:
                    total_quantity += pa.packed_quantity or 0
                    if not container_code and pa.container_id:
                        container_query = select(Container).where(Container.id == pa.container_id)
                        container_result = await self.db.execute(container_query)
                        container = container_result.scalar_one_or_none()
                        if container:
                            container_code = container.container_code

                # Create version_change record for Excel export
                current_version = plan.version if isinstance(plan.version, int) else 1
                version_change = VersionChange(
                    plan_id=plan_id,
                    from_version=current_version,
                    to_version=current_version,
                    change_type=ChangeType.MATERIAL_DELETED,
                    material_id=None,  # Set to NULL since we're deleting the material
                    material_code=material.material_code,
                    material_description=material.description,
                    old_container_code=container_code,
                    old_quantity=total_quantity,
                    description=f"Material permanently deleted: {material.material_code}"
                )
                self.db.add(version_change)
                logger.info(f"创建物料删除记录: material_code={material.material_code}, plan_id={plan_id}")

        # Step 2: Save material info to version_changes snapshot fields before deletion
        logger.info(f"保存物料快照信息到已有的 version_changes 记录...")
        for material_id in material_ids:
            # Get material info
            material_stmt = select(Material).where(Material.id == material_id)
            result = await self.db.execute(material_stmt)
            material = result.scalar_one_or_none()
            if material:
                # Update version_changes with snapshot data
                update_snapshot_stmt = sql_update(VersionChange).where(
                    VersionChange.material_id == material_id
                ).values(
                    material_code=material.material_code,
                    material_description=material.description
                )
                await self.db.execute(update_snapshot_stmt)

        # Step 3: Set version_changes.material_id to NULL (preserves version history)
        logger.info(f"处理 version_changes 外键约束...")
        update_version_changes_stmt = sql_update(VersionChange).where(
            VersionChange.material_id.in_(material_ids)
        ).values(material_id=None)
        await self.db.execute(update_version_changes_stmt)

        # Step 4: 删除相关的物料分配记录（级联删除）
        logger.info(f"删除物料前，先删除相关的物料分配记录...")

        # 查询有多少分配记录会被删除
        count_stmt = select(func.count(MaterialAssignment.id)).where(
            MaterialAssignment.material_id.in_(material_ids)
        )
        count_result = await self.db.execute(count_stmt)
        assignments_count = count_result.scalar()

        if assignments_count > 0:
            logger.info(f"发现 {assignments_count} 个物料分配记录需要删除")

            # 删除这些分配记录
            delete_stmt = sql_delete(MaterialAssignment).where(
                MaterialAssignment.material_id.in_(material_ids)
            )
            await self.db.execute(delete_stmt)
            await self.db.commit()

            logger.info(f"已删除 {assignments_count} 个物料分配记录")
        else:
            logger.info("没有相关的物料分配记录需要删除")

        # Step 5: 删除物料本身
        result = await batch_delete(self.db, Material, material_ids)

        logger.info(
            f"物料批量删除完成: 删除物料={result.deleted_count}, "
            f"删除分配={assignments_count}, 耗时={result.execution_time:.3f}秒"
        )

        return result

    async def batch_upsert_materials(
        self,
        packing_plan_id: int,
        materials_data: List[Dict[str, Any]]
    ) -> BatchOperationResult:
        """
        批量插入或更新物料（Upsert）

        Args:
            packing_plan_id: 装箱方案ID
            materials_data: 物料数据列表

        Returns:
            BatchOperationResult: 批量操作结果
        """
        logger.info(f"开始批量Upsert物料: 方案ID={packing_plan_id}, 数量={len(materials_data)}")

        # 为每条数据添加packing_plan_id
        for item in materials_data:
            item['packing_plan_id'] = packing_plan_id

        # 使用material_code作为唯一性字段
        result = await batch_upsert(
            self.db,
            Material,
            materials_data,
            unique_fields=['packing_plan_id', 'material_code'],
            batch_size=100
        )

        logger.info(
            f"物料批量Upsert完成: 插入={result.created_count}, "
            f"更新={result.updated_count}, 失败={len(result.errors)}, "
            f"耗时={result.execution_time:.3f}秒"
        )

        return result

    # ==================== 容器批量操作 ====================

    async def batch_create_containers(
        self,
        packing_plan_id: int,
        containers_data: List[Dict[str, Any]]
    ) -> BatchOperationResult:
        """
        批量创建容器

        Args:
            packing_plan_id: 装箱方案ID
            containers_data: 容器数据列表

        Returns:
            BatchOperationResult: 批量操作结果
        """
        logger.info(f"开始批量创建容器: 方案ID={packing_plan_id}, 数量={len(containers_data)}")

        # 为每条数据添加packing_plan_id
        for item in containers_data:
            item['packing_plan_id'] = packing_plan_id

        # 验证函数
        def validate_container(data: Dict) -> tuple[bool, str]:
            # 必填字段检查
            if not data.get('container_code'):
                return False, "缺少必填字段: container_code"

            # 尺寸验证
            for field in ['length', 'width', 'height']:
                value = data.get(field)
                if value is not None and value < 0:
                    return False, f"{field}不能为负数"

            return True, ""

        # 批量插入（带验证）
        result = await batch_insert_with_validation(
            self.db,
            Container,
            containers_data,
            validator_func=validate_container,
            batch_size=100
        )

        logger.info(
            f"容器批量创建完成: 成功={result.created_count}, "
            f"失败={len(result.errors)}, 耗时={result.execution_time:.3f}秒"
        )

        return result

    async def batch_update_containers(
        self,
        updates: List[Dict[str, Any]],
        user_id: Optional[int] = None
    ) -> BatchOperationResult:
        """
        批量更新容器

        Args:
            updates: 更新数据列表
            user_id: 用户ID，如果提供则记录变更历史
        """
        logger.info(f"开始批量更新容器: 数量={len(updates)}, user_id={user_id}")

        # 如果提供了user_id，使用ContainerService来记录变更历史
        if user_id:
            from app.services.container_service import ContainerService
            from app.schemas.container import ContainerBatchUpdate

            # 将Dict转换为ContainerBatchUpdate对象
            batch_updates = [ContainerBatchUpdate(**update) for update in updates]
            result_dict = await ContainerService.batch_update_containers(self.db, batch_updates, user_id=user_id)

            # 将结果转换为BatchOperationResult格式
            result = BatchOperationResult()
            result.updated_count = result_dict.get('updated_count', 0)
            result.errors = result_dict.get('failed', [])
            result.success = len(result.errors) == 0
        else:
            # 没有user_id时使用原来的快速批量更新（不记录变更）
            result = await batch_update(self.db, Container, updates)

        logger.info(f"容器批量更新完成: 成功={result.updated_count}")
        return result

    async def batch_delete_containers(
        self,
        container_ids: List[int],
        user_id: Optional[int] = None
    ) -> BatchOperationResult:
        """
        批量删除容器
        如果提供user_id，会记录变更历史（包括容器删除和物料分配删除）
        """
        logger.info(f"开始批量删除容器: 数量={len(container_ids)}, user_id={user_id}")

        if user_id:
            # 逐个删除以记录变更历史
            deleted_count = 0
            failed_count = 0

            for container_id in container_ids:
                try:
                    success = await ContainerService.delete_container(
                        self.db,
                        container_id,
                        user_id=user_id
                    )
                    if success:
                        deleted_count += 1
                    else:
                        failed_count += 1
                        logger.warning(f"删除失败（未找到）: container_id={container_id}")
                except Exception as e:
                    failed_count += 1
                    logger.error(f"删除容器失败: container_id={container_id}, error={str(e)}")

            logger.info(f"容器批量删除完成: 成功={deleted_count}, 失败={failed_count}")

            result = BatchOperationResult()
            result.deleted_count = deleted_count
            if failed_count > 0:
                result.success = False

            return result
        else:
            # 不记录变更历史，使用快速批量删除
            result = await batch_delete(self.db, Container, container_ids)
            logger.info(f"容器批量删除完成（无变更记录）: 删除={result.deleted_count}")
            return result

    # ==================== 物料分配批量操作 ====================

    async def batch_create_assignments(
        self,
        packing_plan_id: int,
        assignments_data: List[Dict[str, Any]]
    ) -> BatchOperationResult:
        """
        批量创建物料分配

        Args:
            packing_plan_id: 装箱方案ID
            assignments_data: 分配数据列表

        Returns:
            BatchOperationResult: 批量操作结果
        """
        logger.info(f"开始批量创建分配: 方案ID={packing_plan_id}, 数量={len(assignments_data)}")

        # 为每条数据添加plan_id（模型字段名是plan_id）
        for item in assignments_data:
            item['plan_id'] = packing_plan_id

        # 验证函数
        def validate_assignment(data: Dict) -> tuple[bool, str]:
            # 必填字段检查 - container_id 可以为 NULL（未分配状态）
            if 'material_id' not in data:
                return False, "缺少必填字段: material_id"

            # 数量验证 - 支持 packed_quantity 或 assigned_quantity
            quantity = data.get('packed_quantity') or data.get('assigned_quantity') or 0
            if quantity < 0:
                return False, "分配数量不能为负数"

            return True, ""

        # 批量插入（带验证）
        result = await batch_insert_with_validation(
            self.db,
            MaterialAssignment,
            assignments_data,
            validator_func=validate_assignment,
            batch_size=100
        )

        logger.info(
            f"分配批量创建完成: 成功={result.created_count}, "
            f"失败={len(result.errors)}, 耗时={result.execution_time:.3f}秒"
        )

        return result

    async def batch_update_assignments(
        self,
        updates: List[Dict[str, Any]],
        user_id: Optional[int] = None
    ) -> BatchOperationResult:
        """
        批量更新物料分配
        如果提供user_id，会记录变更历史（支持移动操作识别）
        """
        logger.info(f"开始批量更新分配: 数量={len(updates)}, user_id={user_id}")

        if user_id:
            # 使用MaterialAssignmentService逐个更新，记录变更历史
            from app.services.material_assignment_service import MaterialAssignmentService
            from app.schemas.material_assignment import MaterialAssignmentUpdate

            updated_count = 0
            failed_count = 0

            for update_data in updates:
                try:
                    assignment_id = update_data.get('id')
                    if not assignment_id:
                        logger.warning(f"跳过无效更新（缺少ID）: {update_data}")
                        failed_count += 1
                        continue

                    # 创建update schema
                    update_fields = {k: v for k, v in update_data.items() if k != 'id'}
                    assignment_update = MaterialAssignmentUpdate(**update_fields)

                    # 调用service更新（会记录变更，包括移动操作）
                    result = await MaterialAssignmentService.update_material_assignment(
                        self.db,
                        assignment_id,
                        assignment_update,
                        user_id=user_id
                    )

                    if result:
                        updated_count += 1
                    else:
                        failed_count += 1
                        logger.warning(f"更新失败（未找到）: assignment_id={assignment_id}")

                except Exception as e:
                    failed_count += 1
                    logger.error(f"更新物料分配失败: {update_data}, error={str(e)}")

            logger.info(f"分配批量更新完成: 成功={updated_count}, 失败={failed_count}")

            # 创建批量操作结果
            result = BatchOperationResult()
            result.updated_count = updated_count

            # 如果有失败的，记录错误
            if failed_count > 0:
                result.success = False

            return result
        else:
            # 不记录变更历史，使用快速批量更新
            result = await batch_update(self.db, MaterialAssignment, updates)
            logger.info(f"分配批量更新完成（无变更记录）: 成功={result.updated_count}")
            return result

    async def batch_delete_assignments(
        self,
        assignment_ids: List[int],
        user_id: Optional[int] = None
    ) -> BatchOperationResult:
        """
        批量删除物料分配
        如果提供user_id，会记录变更历史

        Args:
            assignment_ids: 物料分配ID列表
            user_id: 用户ID（可选，用于记录变更历史）
        """
        logger.info(f"开始批量删除分配: 数量={len(assignment_ids)}, user_id={user_id}")

        if user_id:
            # 使用MaterialAssignmentService逐个删除，记录变更历史
            from app.services.material_assignment_service import MaterialAssignmentService

            deleted_count = 0
            failed_count = 0

            for assignment_id in assignment_ids:
                try:
                    # 调用service删除（会记录变更历史）
                    success = await MaterialAssignmentService.delete_material_assignment(
                        self.db,
                        assignment_id,
                        user_id=user_id
                    )

                    if success:
                        deleted_count += 1
                    else:
                        failed_count += 1
                        logger.warning(f"删除失败（未找到）: assignment_id={assignment_id}")

                except Exception as e:
                    failed_count += 1
                    logger.error(f"删除物料分配失败: assignment_id={assignment_id}, error={str(e)}")

            logger.info(f"分配批量删除完成: 成功={deleted_count}, 失败={failed_count}")

            # 创建批量操作结果
            result = BatchOperationResult()
            result.deleted_count = deleted_count

            # 如果有失败的，记录错误
            if failed_count > 0:
                result.success = False

            return result
        else:
            # 不记录变更历史，使用快速批量删除
            result = await batch_delete(self.db, MaterialAssignment, assignment_ids)
            logger.info(f"分配批量删除完成（无变更记录）: 删除={result.deleted_count}")
            return result


# ==================== 快捷函数 ====================

async def create_materials_batch(
    db: AsyncSession,
    packing_plan_id: int,
    materials_data: List[Dict[str, Any]]
) -> BatchOperationResult:
    """快捷函数：批量创建物料"""
    service = BatchService(db)
    return await service.batch_create_materials(packing_plan_id, materials_data)


async def create_containers_batch(
    db: AsyncSession,
    packing_plan_id: int,
    containers_data: List[Dict[str, Any]]
) -> BatchOperationResult:
    """快捷函数：批量创建容器"""
    service = BatchService(db)
    return await service.batch_create_containers(packing_plan_id, containers_data)


async def create_assignments_batch(
    db: AsyncSession,
    packing_plan_id: int,
    assignments_data: List[Dict[str, Any]]
) -> BatchOperationResult:
    """快捷函数：批量创建分配"""
    service = BatchService(db)
    return await service.batch_create_assignments(packing_plan_id, assignments_data)
