from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from sqlalchemy.orm import joinedload, selectinload
from typing import List, Optional
from fastapi import HTTPException, status
from app.models.material import Material
from app.models.draft_change import DraftChangeType
from app.schemas.material import MaterialCreate, MaterialUpdate, MaterialListResponse
from app.services.draft_change_service import DraftChangeService

class MaterialService:
    @staticmethod
    async def get_materials(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 50,  # Changed default from 100 to 50
        category: Optional[str] = None,
        search: Optional[str] = None,
        project_id: Optional[str] = None  # Changed to str to support "null" for filtering materials without project
    ) -> MaterialListResponse:
        """获取物料列表 - Optimized with eager loading

        Args:
            project_id: 项目ID，可以是:
                - 数字字符串: 筛选指定项目的物料
                - "null": 筛选没有项目的物料
                - 空/不传: 不筛选项目
        """
        # Use joinedload for project relationship (one-to-many is optimal for joined)
        query = select(Material).options(
            joinedload(Material.project, innerjoin=False)
        )

        # 过滤条件
        filters = []
        if category:
            filters.append(Material.category == category)

        # 处理project_id参数: 支持 "null" 表示筛选无项目的物料
        if project_id:
            if project_id.lower() == "null":
                # 筛选没有项目的物料
                filters.append(Material.project_id.is_(None))
            else:
                # 筛选指定项目的物料
                try:
                    filters.append(Material.project_id == int(project_id))
                except ValueError:
                    pass  # Invalid project_id, ignore the filter

        if search:
            search_filter = or_(
                Material.material_code.contains(search),
                Material.description.contains(search),
                Material.specification.contains(search)
            )
            filters.append(search_filter)

        if filters:
            query = query.where(*filters)

        # Optimize count query - use direct count instead of subquery
        count_query = select(func.count(Material.id))
        if filters:
            count_query = count_query.where(*filters)
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # 获取数据
        query = query.offset(skip).limit(limit).order_by(Material.created_at.desc())
        result = await db.execute(query)
        materials = result.scalars().all()

        return MaterialListResponse(
            items=materials,
            total=total,
            page=(skip // limit) + 1 if limit > 0 else 1,
            size=limit,
            pages=(total + limit - 1) // limit if limit > 0 else 0
        )

    @staticmethod
    async def create_material(
        db: AsyncSession,
        material: MaterialCreate,
        plan_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> Material:
        """创建物料"""
        # 检查物料编号是否已存在
        query = select(Material).where(Material.material_code == material.material_code)
        result = await db.execute(query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Material code {material.material_code} already exists"
            )

        db_material = Material(**material.dict())
        db.add(db_material)
        await db.commit()
        await db.refresh(db_material)

        # 记录变更（如果提供了 plan_id 和 user_id）
        if plan_id and user_id:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=plan_id,
                change_type=DraftChangeType.MATERIAL_CREATED,
                entity_type="material",
                entity_id=db_material.id,
                old_data=None,
                new_data={
                    "material_code": db_material.material_code,
                    "description": db_material.description,
                    "total_quantity": db_material.total_quantity,
                    "category": db_material.category
                },
                user_id=user_id
            )

        return db_material

    @staticmethod
    async def get_material(db: AsyncSession, material_id: int) -> Optional[Material]:
        """获取物料详情"""
        query = select(Material).where(Material.id == material_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_material(
        db: AsyncSession,
        material_id: int,
        material: MaterialUpdate,
        plan_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> Optional[Material]:
        """更新物料"""
        db_material = await MaterialService.get_material(db, material_id)
        if not db_material:
            return None

        # 保存旧数据用于变更记录
        old_data = {
            "material_code": db_material.material_code,
            "description": db_material.description,
            "total_quantity": db_material.total_quantity,
            "category": db_material.category,
            "specification": db_material.specification
        } if (plan_id and user_id) else None

        update_data = material.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_material, field, value)

        await db.commit()
        await db.refresh(db_material)

        # 记录变更
        if plan_id and user_id and old_data:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=plan_id,
                change_type=DraftChangeType.MATERIAL_UPDATED,
                entity_type="material",
                entity_id=db_material.id,
                old_data=old_data,
                new_data={
                    "material_code": db_material.material_code,
                    "description": db_material.description,
                    "total_quantity": db_material.total_quantity,
                    "category": db_material.category,
                    "specification": db_material.specification
                },
                user_id=user_id
            )

        return db_material

    @staticmethod
    async def delete_material(
        db: AsyncSession,
        material_id: int,
        plan_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> bool:
        """
        Delete a material

        Note: This function handles foreign key constraints by:
        1. Creating version_change records for deleted materials (for Excel export with strikethrough)
        2. Saving material info to existing version_changes snapshot fields
        3. Setting version_changes.material_id to NULL (removes FK reference)
        4. Deleting related material_assignments
        5. Deleting the material itself
        """
        from app.models.material_assignment import MaterialAssignment
        from app.models.version_change import VersionChange, ChangeType
        from app.models.packing_plan import PackingPlan
        from app.models.container import Container
        from sqlalchemy import delete as sql_delete, update as sql_update

        db_material = await MaterialService.get_material(db, material_id)
        if not db_material:
            return False

        # Save data for change record
        old_data = {
            "material_code": db_material.material_code,
            "description": db_material.description,
            "total_quantity": db_material.total_quantity,
            "category": db_material.category
        } if (plan_id and user_id) else None

        # Step 1: Create version_change records for each affected plan (for Excel export)
        assignment_query = select(MaterialAssignment).where(
            MaterialAssignment.material_id == material_id
        )
        assignment_result = await db.execute(assignment_query)
        assignments = assignment_result.scalars().all()

        # Group by plan_id
        plan_assignments = {}
        for assignment in assignments:
            if assignment.plan_id not in plan_assignments:
                plan_assignments[assignment.plan_id] = []
            plan_assignments[assignment.plan_id].append(assignment)

        # Create version_change records for each affected plan
        for affected_plan_id, plan_assignment_list in plan_assignments.items():
            plan_query = select(PackingPlan).where(PackingPlan.id == affected_plan_id)
            plan_result = await db.execute(plan_query)
            plan = plan_result.scalar_one_or_none()
            if not plan:
                continue

            container_code = None
            total_quantity = 0
            for pa in plan_assignment_list:
                total_quantity += pa.packed_quantity or 0
                if not container_code and pa.container_id:
                    container_query = select(Container).where(Container.id == pa.container_id)
                    container_result = await db.execute(container_query)
                    container = container_result.scalar_one_or_none()
                    if container:
                        container_code = container.container_code

            current_version = plan.version if isinstance(plan.version, int) else 1
            version_change = VersionChange(
                plan_id=affected_plan_id,
                from_version=current_version,
                to_version=current_version,
                change_type=ChangeType.MATERIAL_DELETED,
                material_id=None,
                material_code=db_material.material_code,
                material_description=db_material.description,
                old_container_code=container_code,
                old_quantity=total_quantity,
                description=f"Material permanently deleted: {db_material.material_code}"
            )
            db.add(version_change)

        # Step 2: Save material info to existing version_changes snapshot fields before deletion
        update_snapshot_stmt = sql_update(VersionChange).where(
            VersionChange.material_id == material_id
        ).values(
            material_code=db_material.material_code,
            material_description=db_material.description
        )
        await db.execute(update_snapshot_stmt)

        # Step 3: Set version_changes.material_id to NULL (removes FK reference)
        update_version_changes_stmt = sql_update(VersionChange).where(
            VersionChange.material_id == material_id
        ).values(material_id=None)
        await db.execute(update_version_changes_stmt)

        # Step 4: Delete related material assignments
        delete_stmt = sql_delete(MaterialAssignment).where(
            MaterialAssignment.material_id == material_id
        )
        await db.execute(delete_stmt)

        # Step 5: Delete the material itself
        await db.delete(db_material)
        await db.commit()

        # Record change to draft_changes (if plan_id and user_id provided)
        if plan_id and user_id and old_data:
            change_service = DraftChangeService(db)
            await change_service.record_change(
                plan_id=plan_id,
                change_type=DraftChangeType.MATERIAL_DELETED,
                entity_type="material",
                entity_id=material_id,
                old_data=old_data,
                new_data=None,
                user_id=user_id
            )

        return True

    @staticmethod
    async def get_categories(db: AsyncSession) -> List[str]:
        """获取物料分类列表"""
        query = select(Material.category).distinct().where(Material.category.isnot(None))
        result = await db.execute(query)
        categories = result.scalars().all()
        return [cat for cat in categories if cat]

    @staticmethod
    async def batch_delete_materials(
        db: AsyncSession,
        material_ids: List[int]
    ) -> dict:
        """
        Batch delete materials
        Returns dict with success_count, fail_count, deleted_ids

        Note: This function handles foreign key constraints by:
        1. Creating version_change records for deleted materials (for Excel export with strikethrough)
        2. Saving material info to existing version_changes snapshot fields
        3. Setting version_changes.material_id to NULL (removes FK reference)
        4. Deleting related material_assignments
        5. Deleting the materials themselves
        """
        from app.models.material_assignment import MaterialAssignment
        from app.models.version_change import VersionChange, ChangeType
        from app.models.packing_plan import PackingPlan
        from app.models.container import Container
        from sqlalchemy import delete as sql_delete, update as sql_update

        if not material_ids:
            return {"success_count": 0, "fail_count": 0, "deleted_ids": []}

        # Step 1: Create version_change records for deleted materials
        # This enables Excel export to show deleted materials with strikethrough
        for material_id in material_ids:
            # Get material info
            material = await MaterialService.get_material(db, material_id)
            if not material:
                continue

            # Find all assignments for this material (to know which plans are affected)
            assignment_query = select(MaterialAssignment).where(
                MaterialAssignment.material_id == material_id
            )
            assignment_result = await db.execute(assignment_query)
            assignments = assignment_result.scalars().all()

            # Group by plan_id to create one version_change per plan
            plan_assignments = {}
            for assignment in assignments:
                if assignment.plan_id not in plan_assignments:
                    plan_assignments[assignment.plan_id] = []
                plan_assignments[assignment.plan_id].append(assignment)

            # Create version_change records for each affected plan
            for plan_id, plan_assignment_list in plan_assignments.items():
                # Get plan info for version number
                plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
                plan_result = await db.execute(plan_query)
                plan = plan_result.scalar_one_or_none()
                if not plan:
                    continue

                # Get container info and calculate total quantity
                container_code = None
                total_quantity = 0
                for pa in plan_assignment_list:
                    total_quantity += pa.packed_quantity or 0
                    if not container_code and pa.container_id:
                        container_query = select(Container).where(Container.id == pa.container_id)
                        container_result = await db.execute(container_query)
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
                db.add(version_change)

        # Step 2: Save material info to existing version_changes snapshot fields before deletion
        for material_id in material_ids:
            material = await MaterialService.get_material(db, material_id)
            if material:
                update_snapshot_stmt = sql_update(VersionChange).where(
                    VersionChange.material_id == material_id
                ).values(
                    material_code=material.material_code,
                    material_description=material.description
                )
                await db.execute(update_snapshot_stmt)

        # Step 3: Set version_changes.material_id to NULL for these materials
        update_version_changes_stmt = sql_update(VersionChange).where(
            VersionChange.material_id.in_(material_ids)
        ).values(material_id=None)
        await db.execute(update_version_changes_stmt)

        # Step 4: Delete all related material assignments in one query
        delete_assignments_stmt = sql_delete(MaterialAssignment).where(
            MaterialAssignment.material_id.in_(material_ids)
        )
        await db.execute(delete_assignments_stmt)

        # Step 5: Delete all materials in one query
        delete_materials_stmt = sql_delete(Material).where(
            Material.id.in_(material_ids)
        )
        result = await db.execute(delete_materials_stmt)
        deleted_count = result.rowcount

        await db.commit()

        return {
            "success_count": deleted_count,
            "fail_count": len(material_ids) - deleted_count,
            "deleted_ids": material_ids
        }

    @staticmethod
    async def get_materials_by_plan(
        db: AsyncSession,
        plan_id: int,
        skip: int = 0,
        limit: int = 1000  # Higher limit for editor page
    ) -> List[Material]:
        """
        Get materials for a specific plan with eager loading
        Optimized for plan editor with all related data
        """
        # Use selectinload for material_assignments (one-to-many)
        # This will execute 2 queries total instead of N+1
        query = (
            select(Material)
            .options(
                selectinload(Material.material_assignments),
                joinedload(Material.project, innerjoin=False)
            )
            .where(Material.project_id == plan_id)
            .order_by(Material.material_code)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        materials = result.scalars().unique().all()
        return materials