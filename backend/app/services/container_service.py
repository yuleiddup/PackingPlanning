from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, case
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict
from fastapi import HTTPException, status
from app.models.container import Container
from app.models.draft_change import DraftChangeType
from app.schemas.container import ContainerCreate, ContainerUpdate, ContainerBatchUpdate
from app.services.draft_change_service import DraftChangeService

class ContainerService:
    @staticmethod
    async def get_containers(
        db: AsyncSession,
        plan_id: Optional[int] = None,
        with_assignments: bool = False
    ) -> List[Container]:
        """
        获取容器列表

        Args:
            db: Database session
            plan_id: Filter by plan ID
            with_assignments: If True, eagerly load material assignments
        """
        query = select(Container)

        # Eager load assignments if requested (optimized for editor)
        if with_assignments:
            query = query.options(
                selectinload(Container.material_assignments)
            )

        if plan_id:
            query = query.where(Container.plan_id == plan_id)

        # 按sequence_number排序，如果sequence_number为空则按id排序
        # MySQL兼容方式：使用CASE语句将NULL值排到最后
        query = query.order_by(
            case((Container.sequence_number.is_(None), 1), else_=0),
            Container.sequence_number.asc(),
            Container.id.asc()
        )

        result = await db.execute(query)
        containers = result.scalars().unique().all() if with_assignments else result.scalars().all()
        return containers

    @staticmethod
    async def create_container(
        db: AsyncSession,
        container: ContainerCreate,
        user_id: Optional[int] = None
    ) -> Container:
        """创建容器"""
        # Check for duplicate container_code within the same plan
        if container.container_code:
            duplicate_query = select(Container).where(
                Container.plan_id == container.plan_id,
                Container.container_code == container.container_code
            )
            duplicate_result = await db.execute(duplicate_query)
            duplicate_container = duplicate_result.scalar_one_or_none()

            if duplicate_container:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Container code '{container.container_code}' already exists in this packing plan"
                )

        db_container = Container(**container.dict())
        db.add(db_container)
        await db.commit()
        await db.refresh(db_container)

        # 记录变更
        if user_id:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=db_container.plan_id,
                change_type=DraftChangeType.CONTAINER_CREATED,
                entity_type="container",
                entity_id=db_container.id,
                old_data=None,
                new_data={
                    "container_code": db_container.container_code,
                    "container_name": db_container.container_name,
                    "sequence_number": db_container.sequence_number,
                    "length": float(db_container.length) if db_container.length else None,
                    "width": float(db_container.width) if db_container.width else None,
                    "height": float(db_container.height) if db_container.height else None,
                    "gross_weight": float(db_container.gross_weight) if db_container.gross_weight else None
                },
                user_id=user_id
            )
            # 提交变更记录
            await db.commit()

        return db_container

    @staticmethod
    async def get_container(db: AsyncSession, container_id: int) -> Optional[Container]:
        """获取容器详情"""
        query = select(Container).where(Container.id == container_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_container(
        db: AsyncSession,
        container_id: int,
        container: ContainerUpdate,
        user_id: Optional[int] = None
    ) -> Optional[Container]:
        """更新容器"""
        db_container = await ContainerService.get_container(db, container_id)
        if not db_container:
            return None

        # 保存旧数据用于变更记录
        old_data = {
            "container_code": db_container.container_code,
            "container_name": db_container.container_name,
            "sequence_number": db_container.sequence_number,
            "packaging_method": db_container.packaging_method,
            "packaging_supplier": db_container.packaging_supplier,
            "packing_drawing": db_container.packing_drawing,
            "length": float(db_container.length) if db_container.length else None,
            "width": float(db_container.width) if db_container.width else None,
            "height": float(db_container.height) if db_container.height else None,
            "dimension_unit": db_container.dimension_unit,
            "net_weight": float(db_container.net_weight) if db_container.net_weight else None,
            "gross_weight": float(db_container.gross_weight) if db_container.gross_weight else None,
            "weight_unit": db_container.weight_unit,
            "notes": db_container.notes
        } if user_id else None

        update_data = container.dict(exclude_unset=True)

        # Check for duplicate container_code within the same plan (if container_code is being updated)
        if 'container_code' in update_data:
            new_container_code = update_data['container_code']

            # Only check if the code is actually changing
            if new_container_code != db_container.container_code:
                # Check if another container in the same plan has this code
                duplicate_query = select(Container).where(
                    Container.plan_id == db_container.plan_id,
                    Container.container_code == new_container_code,
                    Container.id != container_id  # Exclude current container
                )
                duplicate_result = await db.execute(duplicate_query)
                duplicate_container = duplicate_result.scalar_one_or_none()

                if duplicate_container:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Container code '{new_container_code}' already exists in this packing plan"
                    )

        for field, value in update_data.items():
            setattr(db_container, field, value)

        await db.commit()
        await db.refresh(db_container)

        # 记录变更
        if user_id and old_data:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=db_container.plan_id,
                change_type=DraftChangeType.CONTAINER_UPDATED,
                entity_type="container",
                entity_id=db_container.id,
                old_data=old_data,
                new_data={
                    "container_code": db_container.container_code,
                    "container_name": db_container.container_name,
                    "sequence_number": db_container.sequence_number,
                    "packaging_method": db_container.packaging_method,
                    "packaging_supplier": db_container.packaging_supplier,
                    "packing_drawing": db_container.packing_drawing,
                    "length": float(db_container.length) if db_container.length else None,
                    "width": float(db_container.width) if db_container.width else None,
                    "height": float(db_container.height) if db_container.height else None,
                    "dimension_unit": db_container.dimension_unit,
                    "net_weight": float(db_container.net_weight) if db_container.net_weight else None,
                    "gross_weight": float(db_container.gross_weight) if db_container.gross_weight else None,
                    "weight_unit": db_container.weight_unit,
                    "notes": db_container.notes
                },
                user_id=user_id
            )
            # 提交变更记录
            await db.commit()

        return db_container

    @staticmethod
    async def delete_container(
        db: AsyncSession,
        container_id: int,
        user_id: Optional[int] = None
    ) -> bool:
        """
        删除容器

        注意：删除容器时，会将该容器的所有物料分配记录的 container_id 设置为 NULL，
        而不是直接删除这些记录。这样可以保持物料在列表中显示为"未分配"状态，
        避免物料从列表中消失。变更会被记录到draft_changes表中以便追踪。
        """
        from app.models.material_assignment import MaterialAssignment
        from sqlalchemy import update as sql_update

        db_container = await ContainerService.get_container(db, container_id)
        if not db_container:
            return False

        # 保存数据用于变更记录
        old_data = {
            "container_code": db_container.container_code,
            "container_name": db_container.container_name,
            "sequence_number": db_container.sequence_number,
            "length": float(db_container.length) if db_container.length else None,
            "width": float(db_container.width) if db_container.width else None,
            "height": float(db_container.height) if db_container.height else None,
            "gross_weight": float(db_container.gross_weight) if db_container.gross_weight else None
        } if user_id else None

        plan_id = db_container.plan_id

        # 查询该容器的所有物料分配记录（用于记录变更）
        stmt = (
            select(MaterialAssignment)
            .where(MaterialAssignment.container_id == container_id)
        )
        result = await db.execute(stmt)
        assignments = result.scalars().all()

        # 如果需要记录变更，收集物料分配的old_data
        assignment_old_data_list = []
        if user_id:
            from app.models.material import Material
            for assignment in assignments:
                # 获取物料信息
                material_stmt = select(Material).where(Material.id == assignment.material_id)
                material_result = await db.execute(material_stmt)
                material = material_result.scalar_one_or_none()

                assignment_old_data_list.append({
                    'assignment_id': assignment.id,
                    'material_id': assignment.material_id,
                    'material_code': material.material_code if material else None,
                    'part_drawing': material.part_drawing if material else None,
                    'description': material.description if material else None,
                    'container_code': db_container.container_code,
                    'packed_quantity': assignment.packed_quantity
                })

        # 将该容器的所有物料分配记录的 container_id 设置为 NULL
        # 这样物料会保持在列表中显示为"未分配"状态
        update_stmt = sql_update(MaterialAssignment).where(
            MaterialAssignment.container_id == container_id
        ).values(container_id=None)
        await db.execute(update_stmt)
        print(f"将容器 {container_id} 的 {len(assignments)} 个物料分配记录的 container_id 设置为 NULL")

        # 删除容器
        await db.delete(db_container)
        await db.commit()

        print(f"删除容器 {container_id} 完成")

        # 记录变更 - 只记录容器删除，不记录分配变更
        # 因为我们只是设置 container_id=NULL（取消分配），而不是删除分配记录
        # 物料仍然保留在方案中，只是变成"未分配"状态
        if user_id and old_data:
            print(f"[记录变更] 容器删除: {old_data.get('container_code')}")
            change_service = DraftChangeService(db)

            # 只记录容器删除，在变更描述中包含受影响的物料信息
            affected_materials = []
            for assignment_data in assignment_old_data_list:
                material_code = assignment_data.get('material_code', '未知')
                qty = assignment_data.get('packed_quantity', 0)
                affected_materials.append(f"{material_code}({qty}件)")

            # 记录容器删除
            container_old_data = {
                **old_data,
                "affected_materials": affected_materials,
                "affected_count": len(assignment_old_data_list)
            }

            await change_service.record_change(
                plan_id=plan_id,
                change_type=DraftChangeType.CONTAINER_DELETED,
                entity_type="container",
                entity_id=container_id,
                old_data=container_old_data,
                new_data=None,
                user_id=user_id
            )
            print(f"  ✅ 容器删除变更已记录（影响 {len(assignment_old_data_list)} 个物料分配，变为未分配状态）")
            # 提交变更记录
            await db.commit()
        elif user_id:
            print(f"⚠️ 有user_id但没有old_data，不记录容器删除变更")
        else:
            print(f"ℹ️ 没有user_id，不记录变更（这是正常的快速删除）")

        return True

    @staticmethod
    async def batch_update_containers(
        db: AsyncSession,
        updates: List[ContainerBatchUpdate],
        user_id: Optional[int] = None
    ) -> Dict:
        """
        批量更新容器

        性能优化：
        - 使用单个数据库事务处理所有更新
        - 批量查询所有待更新的容器
        - 减少数据库往返从 O(N) 到 O(1)

        Args:
            db: Database session
            updates: List of container updates with IDs
            user_id: User ID for change recording (optional)

        Returns:
            Dict with updated_count and failed items
        """
        from app.utils.logger import logger
        import time

        if not updates:
            return {"updated_count": 0, "failed": []}

        start_time = time.time()
        container_ids = [update.id for update in updates]

        # 初始化变更记录服务（如果提供了user_id）
        change_service = None
        if user_id:
            from app.services.draft_change_service import DraftChangeService
            from app.models.draft_change import DraftChangeType
            change_service = DraftChangeService(db)

        try:
            # Step 1: Bulk fetch all containers in a single query
            logger.info(f"Batch update: fetching {len(container_ids)} containers")
            query = select(Container).where(Container.id.in_(container_ids))
            result = await db.execute(query)
            containers_list = result.scalars().all()

            # Create lookup map: id -> container object
            containers_map = {c.id: c for c in containers_list}
            logger.info(f"Found {len(containers_map)} containers in database")

            # Step 2: Apply updates to fetched containers
            updated_count = 0
            failed = []

            for update in updates:
                container = containers_map.get(update.id)

                if not container:
                    failed.append({
                        "id": update.id,
                        "error": "Container not found"
                    })
                    continue

                # 保存旧数据（如果需要记录变更）
                old_data = None
                if change_service:
                    old_data = {
                        "container_code": container.container_code,
                        "container_name": container.container_name,
                        "sequence_number": container.sequence_number,
                        "packaging_method": container.packaging_method,
                        "packaging_supplier": container.packaging_supplier,
                        "packing_drawing": container.packing_drawing,
                        "length": float(container.length) if container.length else None,
                        "width": float(container.width) if container.width else None,
                        "height": float(container.height) if container.height else None,
                        "dimension_unit": container.dimension_unit,
                        "net_weight": float(container.net_weight) if container.net_weight else None,
                        "gross_weight": float(container.gross_weight) if container.gross_weight else None,
                        "weight_unit": container.weight_unit,
                        "notes": container.notes
                    }

                # Apply updates (exclude unset fields and id)
                update_data = update.dict(exclude_unset=True, exclude={'id'})

                logger.info(f"[Batch Update] Processing container {container.id}: {list(update_data.keys())}")

                for field, value in update_data.items():
                    setattr(container, field, value)

                # 记录变更（在更新后）
                if change_service and old_data:
                    logger.info(f"[Batch Update] Recording change for container {container.id}, user_id={user_id}")
                    new_data = {
                        "container_code": container.container_code,
                        "container_name": container.container_name,
                        "sequence_number": container.sequence_number,
                        "packaging_method": container.packaging_method,
                        "packaging_supplier": container.packaging_supplier,
                        "packing_drawing": container.packing_drawing,
                        "length": float(container.length) if container.length else None,
                        "width": float(container.width) if container.width else None,
                        "height": float(container.height) if container.height else None,
                        "dimension_unit": container.dimension_unit,
                        "net_weight": float(container.net_weight) if container.net_weight else None,
                        "gross_weight": float(container.gross_weight) if container.gross_weight else None,
                        "weight_unit": container.weight_unit,
                        "notes": container.notes
                    }

                    await change_service.record_change(
                        plan_id=container.plan_id,
                        change_type=DraftChangeType.CONTAINER_UPDATED,
                        entity_type="container",
                        entity_id=container.id,
                        old_data=old_data,
                        new_data=new_data,
                        user_id=user_id
                    )
                    logger.info(f"[Batch Update] Change recorded for container {container.id}")
                elif not change_service:
                    logger.warning(f"[Batch Update] No change_service available for container {container.id}")
                elif not old_data:
                    logger.warning(f"[Batch Update] No old_data available for container {container.id}")

                updated_count += 1

            # Step 3: Single commit for all changes
            logger.info(f"[Batch Update] Committing {updated_count} container updates with change records...")
            await db.commit()
            logger.info(f"[Batch Update] Commit successful!")

            duration = time.time() - start_time
            logger.info(f"Batch update completed in {duration:.2f}s: "
                       f"{updated_count} updated, {len(failed)} failed")

            return {
                "updated_count": updated_count,
                "failed": failed,
                "duration_ms": int(duration * 1000)
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Batch update failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Batch update failed: {str(e)}"
            )