from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from app.models.material_assignment import MaterialAssignment, AssignmentStatus
from app.models.user import User
from app.models.draft_change import DraftChangeType
from app.schemas.material_assignment import MaterialAssignmentCreate, MaterialAssignmentUpdate
from app.services.draft_change_service import DraftChangeService

class MaterialAssignmentService:
    @staticmethod
    async def get_material_assignments(
        db: AsyncSession,
        plan_id: Optional[int] = None,
        container_id: Optional[int] = None
    ) -> List[MaterialAssignment]:
        """
        获取物料分配列表

        优化：使用 selectinload 进行关联查询，但设置合理的超时
        """
        # 基础查询，只加载必要的关联
        query = select(MaterialAssignment).options(
            selectinload(MaterialAssignment.material),
            # container 可能为 NULL（删除箱件后），使用 selectinload 可以正确处理
            selectinload(MaterialAssignment.container),
            selectinload(MaterialAssignment.packing_plan)
        )

        filters = []
        if plan_id:
            filters.append(MaterialAssignment.plan_id == plan_id)
        if container_id:
            filters.append(MaterialAssignment.container_id == container_id)

        if filters:
            query = query.where(*filters)

        # 过滤掉 material_id 为 NULL 的记录，这些记录在逻辑上是无效的
        query = query.where(MaterialAssignment.material_id.is_not(None))

        # 添加排序：优先返回已分配的记录 (container_id NOT NULL)
        # 这样前端Map去重时会优先保留已分配状态的记录
        # 对于有多条记录的物料，如果有已分配记录就显示已分配状态
        from sqlalchemy import case
        query = query.order_by(
            case(
                (MaterialAssignment.container_id.is_(None), 1),  # NULL排在后面
                else_=0  # NOT NULL排在前面
            ),
            MaterialAssignment.id  # 相同状态下按ID排序
        )

        result = await db.execute(query)
        assignments = result.scalars().all()

        print(f"查询到 {len(assignments)} 个物料分配记录（plan_id={plan_id}, container_id={container_id}）")

        return assignments

    @staticmethod
    async def create_material_assignment(
        db: AsyncSession,
        assignment: MaterialAssignmentCreate,
        current_user: User
    ) -> MaterialAssignment:
        """创建物料分配"""
        assignment_dict = assignment.dict()
        assignment_dict['assigned_by'] = current_user.id
        assignment_dict['status'] = AssignmentStatus.ACTIVE

        db_assignment = MaterialAssignment(**assignment_dict)
        db.add(db_assignment)
        await db.commit()
        await db.refresh(db_assignment)

        # 重新查询以获取完整的关联数据
        result = await db.execute(
            select(MaterialAssignment).options(
                selectinload(MaterialAssignment.material),
                selectinload(MaterialAssignment.container),
                selectinload(MaterialAssignment.packing_plan)
            ).where(MaterialAssignment.id == db_assignment.id)
        )
        db_assignment = result.scalar_one()

        # 记录变更
        change_service = DraftChangeService(db)
        await change_service.record_change(
            plan_id=db_assignment.plan_id,
            change_type=DraftChangeType.ASSIGNMENT_CREATED,
            entity_type="assignment",
            entity_id=db_assignment.material_id,  # 使用 material_id 而不是 assignment.id
            old_data=None,
            new_data={
                "material_code": db_assignment.material.material_code if db_assignment.material else None,
                "container_code": db_assignment.container.container_code if db_assignment.container else None,
                "packed_quantity": db_assignment.packed_quantity,
                "planned_quantity": db_assignment.planned_quantity
            },
            user_id=current_user.id
        )
        # 立即提交变更记录
        await db.commit()

        return db_assignment

    @staticmethod
    async def get_material_assignment(
        db: AsyncSession, 
        assignment_id: int
    ) -> Optional[MaterialAssignment]:
        """获取物料分配详情"""
        query = select(MaterialAssignment).options(
            selectinload(MaterialAssignment.material),
            selectinload(MaterialAssignment.container),
            selectinload(MaterialAssignment.packing_plan)
        ).where(MaterialAssignment.id == assignment_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_material_assignment(
        db: AsyncSession,
        assignment_id: int,
        assignment: MaterialAssignmentUpdate,
        user_id: Optional[int] = None
    ) -> Optional[MaterialAssignment]:
        """更新物料分配"""
        db_assignment = await MaterialAssignmentService.get_material_assignment(db, assignment_id)
        if not db_assignment:
            return None

        # 保存旧数据用于变更记录
        old_container_id = db_assignment.container_id
        old_packed_quantity = db_assignment.packed_quantity
        old_data = {
            "material_code": db_assignment.material.material_code if db_assignment.material else None,
            "container_code": db_assignment.container.container_code if db_assignment.container else None,
            "packed_quantity": old_packed_quantity,
            "planned_quantity": db_assignment.planned_quantity
        } if user_id else None

        update_data = assignment.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_assignment, field, value)

        await db.commit()
        await db.refresh(db_assignment)

        # 重新加载关联数据
        result = await db.execute(
            select(MaterialAssignment).options(
                selectinload(MaterialAssignment.material),
                selectinload(MaterialAssignment.container),
                selectinload(MaterialAssignment.packing_plan)
            ).where(MaterialAssignment.id == assignment_id)
        )
        db_assignment = result.scalar_one()

        # 记录变更
        if user_id and old_data:
            change_service = DraftChangeService(db)

            # 判断是移动操作还是普通更新
            new_container_id = db_assignment.container_id
            new_packed_quantity = db_assignment.packed_quantity

            if old_container_id != new_container_id:
                # 容器发生变化，记录为移动操作
                change_type = DraftChangeType.ASSIGNMENT_MOVED
            else:
                # 容器未变化，记录为更新操作
                change_type = DraftChangeType.ASSIGNMENT_UPDATED

            await change_service.record_change(
                plan_id=db_assignment.plan_id,
                change_type=change_type,
                entity_type="assignment",
                entity_id=db_assignment.material_id,  # 使用 material_id 而不是 assignment.id
                old_data=old_data,
                new_data={
                    "material_code": db_assignment.material.material_code if db_assignment.material else None,
                    "container_code": db_assignment.container.container_code if db_assignment.container else None,
                    "packed_quantity": new_packed_quantity,
                    "planned_quantity": db_assignment.planned_quantity
                },
                user_id=user_id
            )
            # 立即提交变更记录
            await db.commit()

        return db_assignment

    @staticmethod
    async def delete_material_assignment(
        db: AsyncSession,
        assignment_id: int,
        user_id: Optional[int] = None
    ) -> bool:
        """删除物料分配"""
        db_assignment = await MaterialAssignmentService.get_material_assignment(db, assignment_id)
        if not db_assignment:
            return False

        # 保存数据用于变更记录
        material_id = db_assignment.material_id
        old_data = {
            "material_code": db_assignment.material.material_code if db_assignment.material else None,
            "container_code": db_assignment.container.container_code if db_assignment.container else None,
            "packed_quantity": db_assignment.packed_quantity,
            "planned_quantity": db_assignment.planned_quantity
        } if user_id else None

        plan_id = db_assignment.plan_id

        await db.delete(db_assignment)
        await db.commit()

        # 记录变更
        if user_id and old_data:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=plan_id,
                change_type=DraftChangeType.ASSIGNMENT_DELETED,
                entity_type="assignment",
                entity_id=material_id,  # 使用 material_id 而不是 assignment_id
                old_data=old_data,
                new_data=None,
                user_id=user_id
            )
            # 立即提交变更记录，确保不会丢失
            await db.commit()

        return True

    @staticmethod
    async def batch_delete_material_assignments(
        db: AsyncSession,
        assignment_ids: List[int],
        user_id: Optional[int] = None
    ) -> int:
        """批量删除物料分配"""
        from sqlalchemy import delete

        if not assignment_ids:
            return 0

        # 先查询要删除的记录（用于变更记录）
        query = select(MaterialAssignment).options(
            selectinload(MaterialAssignment.material),
            selectinload(MaterialAssignment.container)
        ).where(MaterialAssignment.id.in_(assignment_ids))

        result = await db.execute(query)
        assignments_to_delete = result.scalars().all()

        if not assignments_to_delete:
            return 0

        # 记录变更（在删除之前）
        if user_id:
            change_service = DraftChangeService(db)
            for assignment in assignments_to_delete:
                old_data = {
                    "material_code": assignment.material.material_code if assignment.material else "未知物料",
                    "container_id": assignment.container_id,  # 添加 container_id 用于前端合并
                    "container_code": assignment.container.container_code if assignment.container else None,
                    "packed_quantity": assignment.packed_quantity,
                    "planned_quantity": assignment.planned_quantity
                }
                await change_service.record_change(
                    plan_id=assignment.plan_id,
                    change_type=DraftChangeType.ASSIGNMENT_DELETED,
                    entity_type="assignment",
                    entity_id=assignment.material_id,
                    old_data=old_data,
                    new_data=None,
                    user_id=user_id
                )
            # 确保变更记录在删除前被写入数据库
            await db.flush()

        # 执行批量删除
        delete_stmt = delete(MaterialAssignment).where(
            MaterialAssignment.id.in_(assignment_ids)
        )
        result = await db.execute(delete_stmt)
        await db.commit()

        deleted_count = result.rowcount
        print(f"批量删除了 {deleted_count} 个物料分配记录")

        return deleted_count

    @staticmethod
    async def batch_update_material_assignments(
        db: AsyncSession,
        updates: List[dict],
        user_id: Optional[int] = None
    ) -> List[MaterialAssignment]:
        """批量更新物料分配"""
        if not updates:
            return []

        updated_assignments = []
        change_service = DraftChangeService(db) if user_id else None

        for update_data in updates:
            assignment_id = update_data.get('id')
            if not assignment_id:
                continue

            # 获取当前记录
            db_assignment = await MaterialAssignmentService.get_material_assignment(db, assignment_id)
            if not db_assignment:
                continue

            # 保存旧数据用于变更记录
            old_container_id = db_assignment.container_id
            old_packed_quantity = db_assignment.packed_quantity
            old_data = {
                "material_code": db_assignment.material.material_code if db_assignment.material else None,
                "container_id": old_container_id,  # 添加 container_id 用于前端合并
                "container_code": db_assignment.container.container_code if db_assignment.container else None,
                "packed_quantity": old_packed_quantity,
                "planned_quantity": db_assignment.planned_quantity
            }

            # 更新字段（排除id）
            for field, value in update_data.items():
                if field != 'id' and hasattr(db_assignment, field):
                    setattr(db_assignment, field, value)

            await db.flush()  # 刷新但不提交

            # 记录变更
            if change_service:
                new_container_id = db_assignment.container_id

                # 判断是移动操作还是普通更新
                if old_container_id != new_container_id:
                    change_type = DraftChangeType.ASSIGNMENT_MOVED
                else:
                    change_type = DraftChangeType.ASSIGNMENT_UPDATED

                # 重新加载container以获取新的container_code
                await db.refresh(db_assignment)
                result = await db.execute(
                    select(MaterialAssignment).options(
                        selectinload(MaterialAssignment.container)
                    ).where(MaterialAssignment.id == assignment_id)
                )
                refreshed = result.scalar_one_or_none()

                new_data = {
                    "material_code": db_assignment.material.material_code if db_assignment.material else None,
                    "container_id": db_assignment.container_id,  # 添加 container_id 用于前端合并
                    "container_code": refreshed.container.container_code if refreshed and refreshed.container else None,
                    "packed_quantity": db_assignment.packed_quantity,
                    "planned_quantity": db_assignment.planned_quantity
                }

                await change_service.record_change(
                    plan_id=db_assignment.plan_id,
                    change_type=change_type,
                    entity_type="assignment",
                    entity_id=db_assignment.material_id,
                    old_data=old_data,
                    new_data=new_data,
                    user_id=user_id
                )

            updated_assignments.append(db_assignment)

        await db.commit()

        print(f"批量更新了 {len(updated_assignments)} 个物料分配记录")
        return updated_assignments