from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import Optional
from datetime import datetime
from fastapi import HTTPException, status
from app.models.packing_plan import PackingPlan, PlanStatus
from app.models.user import User
from app.schemas.packing_plan import PackingPlanCreate, PackingPlanUpdate, PackingPlanListResponse

class PackingPlanService:
    @staticmethod
    async def get_packing_plans(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 50,  # Changed default from 100 to 50
        project_id: Optional[int] = None,
        status: Optional[str] = None,
        search: Optional[str] = None
    ) -> PackingPlanListResponse:
        """获取装箱方案列表 - Optimized with CTE for batch aggregation"""
        from sqlalchemy.orm import joinedload
        from sqlalchemy import text
        from app.models.container import Container
        from app.models.material_assignment import MaterialAssignment

        # Build WHERE clause for filters
        where_clauses = []
        params = {}

        # Default: filter out archived plans
        where_clauses.append("pp.status != :archived_status")
        params['archived_status'] = PlanStatus.ARCHIVED.value

        # Filter out deleted plans (moved to recycle bin)
        where_clauses.append("pp.deleted_at IS NULL")

        if project_id:
            where_clauses.append("pp.project_id = :project_id")
            params['project_id'] = project_id

        if status:
            where_clauses.append("pp.status = :status")
            params['status'] = status

        if search:
            where_clauses.append("(pp.plan_name LIKE :search OR pp.plan_code LIKE :search)")
            params['search'] = f'%{search}%'

        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

        # Get total count using optimized query
        count_query = text(f"""
            SELECT COUNT(*) as total
            FROM packing_plans pp
            WHERE {where_clause}
        """)
        count_result = await db.execute(count_query, params)
        total = count_result.scalar()

        # Get plans with counts using CTE for batch aggregation
        # This eliminates N+1 queries by calculating all counts in a single query
        query_with_counts = text(f"""
            WITH plan_counts AS (
                SELECT
                    pp.id,
                    COALESCE(COUNT(DISTINCT c.id), 0) as container_count,
                    COALESCE(COUNT(DISTINCT ma.material_id), 0) as material_count
                FROM packing_plans pp
                LEFT JOIN containers c ON c.plan_id = pp.id
                LEFT JOIN material_assignments ma ON ma.plan_id = pp.id
                WHERE {where_clause}
                GROUP BY pp.id
            )
            SELECT
                pp.id,
                pp.plan_code,
                pp.plan_name,
                pp.project_id,
                pp.version,
                pp.status,
                pp.created_by,
                pp.approved_by,
                pp.created_at,
                pp.updated_at,
                COALESCE(pc.container_count, 0) as container_count,
                COALESCE(pc.material_count, 0) as material_count
            FROM packing_plans pp
            LEFT JOIN plan_counts pc ON pc.id = pp.id
            WHERE {where_clause}
            ORDER BY pp.created_at DESC
            LIMIT :limit OFFSET :offset
        """)

        params['limit'] = limit
        params['offset'] = skip

        result = await db.execute(query_with_counts, params)
        rows = result.fetchall()

        # Convert rows to PackingPlan objects with counts
        plans = []
        for row in rows:
            # Fetch full plan object with relationships
            plan_query = select(PackingPlan).options(
                joinedload(PackingPlan.project, innerjoin=False),
                joinedload(PackingPlan.creator, innerjoin=False)
            ).where(PackingPlan.id == row.id)
            plan_result = await db.execute(plan_query)
            plan = plan_result.scalar_one_or_none()

            if plan:
                # Set counts from CTE result
                plan.container_count = row.container_count
                plan.material_count = row.material_count
                plans.append(plan)

        return PackingPlanListResponse(
            items=plans,
            total=total,
            page=(skip // limit) + 1 if limit > 0 else 1,
            size=limit,
            pages=(total + limit - 1) // limit if limit > 0 else 0
        )

    @staticmethod
    async def create_packing_plan(
        db: AsyncSession, 
        plan: PackingPlanCreate, 
        current_user: User
    ) -> PackingPlan:
        """创建装箱方案"""
        # 检查方案编号是否已存在（包括回收站中的）
        query = select(PackingPlan).where(PackingPlan.plan_code == plan.plan_code)
        result = await db.execute(query)
        existing_plan = result.scalar_one_or_none()
        if existing_plan:
            if existing_plan.status == PlanStatus.ARCHIVED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"方案编号 {plan.plan_code} 已存在于回收站中，请先彻底删除或使用其他编号"
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"方案编号 {plan.plan_code} 已存在"
                )
        
        # 自动设置初始版本号为 "00"
        plan_dict = plan.dict()
        if not plan_dict.get('version'):
            plan_dict['version'] = "00"

        # 如果未设置编制人员，默认为方案创建者
        if not plan_dict.get('preparer'):
            plan_dict['preparer'] = current_user.full_name or current_user.username

        db_plan = PackingPlan(
            **plan_dict,
            created_by=current_user.id
        )
        db.add(db_plan)
        await db.commit()
        await db.refresh(db_plan)

        # 创建初始版本记录
        from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
        initial_version = PackingPlanVersion(
            plan_id=db_plan.id,
            version=db_plan.version or "00",
            status=VersionStatus.DRAFT,
            upgrade_remark="首次发布",
            created_by=current_user.id
        )
        db.add(initial_version)
        await db.commit()

        # 重新加载包含关联关系的对象，避免异步访问问题
        from sqlalchemy.orm import joinedload
        query = select(PackingPlan).options(
            joinedload(PackingPlan.project, innerjoin=False),
            joinedload(PackingPlan.creator, innerjoin=False),
            joinedload(PackingPlan.approver, innerjoin=False)
        ).where(PackingPlan.id == db_plan.id)
        result = await db.execute(query)
        db_plan = result.scalar_one()

        return db_plan

    @staticmethod
    async def get_packing_plan(db: AsyncSession, plan_id: int) -> Optional[PackingPlan]:
        """获取装箱方案详情"""
        from sqlalchemy.orm import joinedload
        query = select(PackingPlan).options(
            joinedload(PackingPlan.project, innerjoin=False),
            joinedload(PackingPlan.creator, innerjoin=False),
            joinedload(PackingPlan.approver, innerjoin=False),
            selectinload(PackingPlan.containers),
            selectinload(PackingPlan.material_assignments)
        ).where(PackingPlan.id == plan_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_packing_plan(
        db: AsyncSession, 
        plan_id: int, 
        plan: PackingPlanUpdate
    ) -> Optional[PackingPlan]:
        """更新装箱方案"""
        db_plan = await PackingPlanService.get_packing_plan(db, plan_id)
        if not db_plan:
            return None
        
        update_data = plan.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_plan, field, value)
        
        await db.commit()
        await db.refresh(db_plan)
        return db_plan

    @staticmethod
    async def delete_packing_plan(db: AsyncSession, plan_id: int) -> bool:
        """删除装箱方案及其所有相关记录"""
        from app.models.container import Container
        from app.models.material_assignment import MaterialAssignment
        from app.models.packing_plan_version import PackingPlanVersion
        from app.models.draft_change import DraftChange
        from app.models.version_change import VersionChange, PlanVersionHistory
        from app.models.import_history import ImportHistory
        from app.utils.logger import logger
        from sqlalchemy import delete, update

        query = select(PackingPlan).where(PackingPlan.id == plan_id)
        result = await db.execute(query)
        db_plan = result.scalar_one_or_none()
        if not db_plan:
            return False

        try:
            logger.info(f"开始彻底删除装箱方案 {plan_id} 及其相关记录")

            # 1. 删除物料分配记录
            material_delete = delete(MaterialAssignment).where(MaterialAssignment.plan_id == plan_id)
            material_result = await db.execute(material_delete)
            logger.info(f"删除了 {material_result.rowcount} 条物料分配记录")

            # 2. 删除容器记录
            container_delete = delete(Container).where(Container.plan_id == plan_id)
            container_result = await db.execute(container_delete)
            logger.info(f"删除了 {container_result.rowcount} 条容器记录")

            # 3. 删除版本记录
            version_delete = delete(PackingPlanVersion).where(PackingPlanVersion.plan_id == plan_id)
            version_result = await db.execute(version_delete)
            logger.info(f"删除了 {version_result.rowcount} 条版本记录")

            # 4. 删除草稿变更记录
            draft_delete = delete(DraftChange).where(DraftChange.plan_id == plan_id)
            draft_result = await db.execute(draft_delete)
            logger.info(f"删除了 {draft_result.rowcount} 条草稿变更记录")

            # 5. 删除版本变更记录
            try:
                vc_delete = delete(VersionChange).where(VersionChange.plan_id == plan_id)
                vc_result = await db.execute(vc_delete)
                logger.info(f"删除了 {vc_result.rowcount} 条版本变更记录")
            except Exception as e:
                logger.warning(f"删除版本变更记录时出错(可忽略): {str(e)}")

            # 6. 删除版本历史记录
            try:
                history_delete = delete(PlanVersionHistory).where(PlanVersionHistory.plan_id == plan_id)
                history_result = await db.execute(history_delete)
                logger.info(f"删除了 {history_result.rowcount} 条版本历史记录")
            except Exception as e:
                logger.warning(f"删除版本历史记录时出错(可忽略): {str(e)}")

            # 7. 清除导入历史中的方案关联 (设为NULL而不是删除，保留导入记录)
            try:
                import_update = update(ImportHistory).where(ImportHistory.packing_plan_id == plan_id).values(packing_plan_id=None)
                import_result = await db.execute(import_update)
                logger.info(f"清除了 {import_result.rowcount} 条导入历史的方案关联")
            except Exception as e:
                logger.warning(f"清除导入历史关联时出错(可忽略): {str(e)}")

            # 8. 最后删除装箱方案本身
            await db.delete(db_plan)
            logger.info(f"删除了装箱方案主记录")

            # 9. 提交所有删除操作
            await db.commit()
            logger.info(f"装箱方案 {plan_id} 彻底删除成功")

            return True

        except Exception as e:
            logger.error(f"彻底删除装箱方案 {plan_id} 失败: {str(e)}")
            await db.rollback()
            raise e

    @staticmethod
    async def approve_packing_plan(
        db: AsyncSession, 
        plan_id: int, 
        current_user: User
    ) -> Optional[PackingPlan]:
        """审批装箱方案"""
        db_plan = await PackingPlanService.get_packing_plan(db, plan_id)
        if not db_plan:
            return None
        
        db_plan.status = PlanStatus.PUBLISHED
        db_plan.approved_by = current_user.id
        
        await db.commit()
        await db.refresh(db_plan)
        return db_plan

    @staticmethod
    async def publish_packing_plan(
        db: AsyncSession,
        plan_id: int,
        current_user: User
    ) -> Optional[PackingPlan]:
        """发布装箱方案 - 自动更新版本号"""
        import logging
        logger = logging.getLogger(__name__)

        try:
            logger.info(f"开始发布装箱方案: plan_id={plan_id}, user_id={current_user.id}")

            # 查询装箱方案 - 预加载 project 关系以避免 MissingGreenlet 错误
            from sqlalchemy.orm import joinedload
            query = select(PackingPlan).options(
                joinedload(PackingPlan.project, innerjoin=False)
            ).where(PackingPlan.id == plan_id)
            result = await db.execute(query)
            db_plan = result.scalar_one_or_none()

            if not db_plan:
                logger.warning(f"装箱方案不存在: plan_id={plan_id}")
                return None

            logger.info(f"找到装箱方案: {db_plan.plan_code}, 当前状态: {db_plan.status}, 当前版本: {db_plan.version}")

            # 验证装箱方案基本信息
            if not db_plan.plan_code or not db_plan.plan_name:
                raise ValueError("装箱方案缺少必要的基本信息（方案编码或方案名称）")

            if not db_plan.project_id:
                raise ValueError("装箱方案未关联项目")

            # 验证工作流人员信息（编制、校对、审核、批准）
            missing_workflow_fields = []
            if not db_plan.preparer:
                missing_workflow_fields.append("编制人")
            if not db_plan.checker:
                missing_workflow_fields.append("校对人")
            if not db_plan.reviewer:
                missing_workflow_fields.append("审核人")
            if not db_plan.approver_name:
                missing_workflow_fields.append("批准人")

            if missing_workflow_fields:
                raise ValueError(f"请先维护以下工作流人员信息：{', '.join(missing_workflow_fields)}")

            # 验证是否所有物料都已完全分配到箱件
            logger.info("验证物料分配情况...")
            from app.models.material import Material
            from app.models.material_assignment import MaterialAssignment
            from app.exceptions import UnassignedMaterialsError
            from sqlalchemy import func, case

            # 查询本方案中未完全分配的物料
            # 只检查在本方案中有分配记录的物料
            # 条件：已分配到箱件的数量 < 物料总数量
            incomplete_materials_query = select(
                Material.id,
                Material.material_code,
                Material.total_quantity,
                func.sum(
                    case(
                        (MaterialAssignment.container_id.isnot(None), MaterialAssignment.packed_quantity),
                        else_=0
                    )
                ).label('assigned_quantity')
            ).join(
                MaterialAssignment,
                MaterialAssignment.material_id == Material.id
            ).where(
                MaterialAssignment.plan_id == plan_id
            ).group_by(
                Material.id,
                Material.material_code,
                Material.total_quantity
            ).having(
                # 已分配到箱件的数量 < 物料总数量
                func.sum(
                    case(
                        (MaterialAssignment.container_id.isnot(None), MaterialAssignment.packed_quantity),
                        else_=0
                    )
                ) < Material.total_quantity
            )

            incomplete_result = await db.execute(incomplete_materials_query)
            incomplete_materials = incomplete_result.fetchall()

            if incomplete_materials:
                # 构建详细的未完全分配物料信息
                unassigned_codes = []
                details = []
                for mat_id, mat_code, total_qty, assigned_qty in incomplete_materials:
                    unassigned_codes.append(mat_code)
                    remaining = total_qty - assigned_qty
                    details.append(f"{mat_code}: 总数{total_qty}, 已分配{assigned_qty}, 剩余{remaining}")

                logger.warning(f"存在 {len(unassigned_codes)} 个未完全分配的物料，无法发布")
                logger.warning(f"未完全分配物料清单: {details}")
                raise UnassignedMaterialsError(
                    material_codes=unassigned_codes,
                    message=f"存在 {len(unassigned_codes)} 个未完全分配的物料，请先将所有物料完全分配到箱件"
                )

            # 发布前生成 changelog
            from app.services.draft_change_service import DraftChangeService
            logger.info("生成草稿变更汇总...")
            change_service = DraftChangeService(db)
            changelog = await change_service.generate_changelog(plan_id)
            logger.info(f"Changelog 生成完成: {changelog.summary.total_changes} 项变更")

            # 发布时不更新版本号,只更新状态
            logger.info(f"发布方案，保持版本号: {db_plan.version}")

            # 更新字段（不修改版本号）
            db_plan.status = PlanStatus.PUBLISHED
            db_plan.approved_by = current_user.id

            # 设置首次发布时间（仅在首次发布时设置）
            if db_plan.published_at is None:
                db_plan.published_at = datetime.now()
                logger.info(f"设置首次发布时间: {db_plan.published_at}")
            else:
                logger.info(f"保持原有发布时间: {db_plan.published_at}")

            # 同时更新对应的版本记录状态，并存储 changelog
            from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
            from sqlalchemy import update

            # 将 changelog 转换为 JSON 可序列化的格式
            changelog_data = {
                "summary": {
                    "materials": changelog.summary.materials,
                    "containers": changelog.summary.containers,
                    "assignments": changelog.summary.assignments,
                    "total_changes": changelog.summary.total_changes
                },
                "highlights": changelog.summary.highlights,
                "generated_at": changelog.generated_at.isoformat()
            }

            version_update = update(PackingPlanVersion).where(
                PackingPlanVersion.plan_id == plan_id,
                PackingPlanVersion.version == db_plan.version
            ).values(
                status=VersionStatus.PUBLISHED,
                changelog_summary=changelog_data
            )
            await db.execute(version_update)

            logger.info("版本记录已更新，changelog 已存储")

            # 归档变更记录（标记为已归档，并记录归档时的版本号）
            archived_count = await change_service.archive_changes(plan_id, db_plan.version)
            logger.info(f"已归档 {archived_count} 条草稿变更记录，版本号: {db_plan.version}")

            logger.info(f"准备提交数据库更改...")

            # 提交更改
            await db.commit()
            await db.refresh(db_plan)

            logger.info(f"装箱方案发布成功: plan_id={plan_id}, 版本号={db_plan.version}")

            return db_plan

        except Exception as e:
            logger.error(f"发布装箱方案失败: plan_id={plan_id}, 错误: {str(e)}")
            logger.error(f"错误类型: {type(e).__name__}")

            try:
                await db.rollback()
                logger.info("数据库回滚成功")
            except Exception as rollback_error:
                logger.error(f"数据库回滚失败: {str(rollback_error)}")

            # 重新抛出异常，让上层处理
            raise e

    @staticmethod
    async def upgrade_packing_plan(
        db: AsyncSession, 
        plan_id: int, 
        current_user: User
    ) -> Optional[PackingPlan]:
        """升级装箱方案版本 - 创建新版本"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            logger.info(f"开始升级装箱方案: plan_id={plan_id}, user_id={current_user.id}")
            
            # 查询原装箱方案
            query = select(PackingPlan).where(PackingPlan.id == plan_id)
            result = await db.execute(query)
            original_plan = result.scalar_one_or_none()
            
            if not original_plan:
                logger.warning(f"装箱方案不存在: plan_id={plan_id}")
                return None
            
            # 检查方案是否已发布，只有已发布的方案才能升版
            if original_plan.status != PlanStatus.PUBLISHED:
                raise ValueError("只有已发布的装箱方案才能升版")
            
            logger.info(f"找到原装箱方案: {original_plan.plan_code}, 当前版本: {original_plan.version}")
            
            # 计算新版本号
            current_version = original_plan.version or "00"
            try:
                version_num = int(current_version)
                new_version = f"{version_num + 1:02d}"
            except (ValueError, TypeError):
                # 如果版本号不是数字，从01开始
                new_version = "01"
            
            logger.info(f"版本号升级: {current_version} -> {new_version}")
            
            # 生成新的唯一plan_code，在原来的基础上加版本号
            new_plan_code = f"{original_plan.plan_code}_v{new_version}"
            
            # 检查新的plan_code是否已存在，如果存在则添加时间戳
            check_query = select(PackingPlan).where(PackingPlan.plan_code == new_plan_code)
            check_result = await db.execute(check_query)
            if check_result.scalar_one_or_none():
                import time
                timestamp = int(time.time())
                new_plan_code = f"{original_plan.plan_code}_v{new_version}_{timestamp}"
            
            logger.info(f"生成新的plan_code: {new_plan_code}")
            
            # 创建新版本
            new_plan = PackingPlan(
                plan_code=new_plan_code,
                plan_name=f"{original_plan.plan_name} (v{new_version})",
                project_id=original_plan.project_id,
                version=new_version,
                status=PlanStatus.DRAFT,  # 新版本默认为草稿状态
                created_by=current_user.id
            )
            
            logger.info(f"创建新版本装箱方案...")
            
            # 保存新版本
            db.add(new_plan)
            await db.commit()
            await db.refresh(new_plan)
            
            logger.info(f"装箱方案升级成功: 新plan_id={new_plan.id}, 新版本={new_version}")
            
            return new_plan
            
        except Exception as e:
            import traceback
            logger.error(f"升级装箱方案失败: plan_id={plan_id}, 错误: {str(e)}")
            logger.error(f"错误类型: {type(e).__name__}")
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            
            try:
                await db.rollback()
                logger.info("数据库回滚成功")
            except Exception as rollback_error:
                logger.error(f"数据库回滚失败: {str(rollback_error)}")
            
            # 重新抛出异常，让上层处理
            raise e

    @staticmethod
    async def transfer_ownership(
        db: AsyncSession,
        plan_id: int,
        new_owner_id: int
    ) -> Optional[PackingPlan]:
        """转移装箱方案所有权"""
        query = select(PackingPlan).where(PackingPlan.id == plan_id)
        result = await db.execute(query)
        db_plan = result.scalar_one_or_none()

        if not db_plan:
            return None

        db_plan.created_by = new_owner_id

        await db.commit()
        await db.refresh(db_plan)
        return db_plan

    @staticmethod
    async def clone_packing_plan(
        db: AsyncSession,
        source_plan_id: int,
        new_plan_name: str,
        target_project_id: int,
        current_user: User
    ) -> dict:
        """Clone a packing plan with all containers and material assignments"""
        from app.models.container import Container
        from app.models.material_assignment import MaterialAssignment
        from app.models.material import Material
        from app.models.project import Project
        from app.utils.logger import logger
        import time

        try:
            logger.info(f"Starting clone operation: source_plan_id={source_plan_id}")

            # Get source plan
            source_plan = await PackingPlanService.get_packing_plan(db, source_plan_id)
            if not source_plan:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Source packing plan {source_plan_id} not found"
                )

            # Verify target project exists
            project_query = select(Project).where(Project.id == target_project_id)
            project_result = await db.execute(project_query)
            target_project = project_result.scalar_one_or_none()
            if not target_project:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Target project {target_project_id} not found"
                )

            # Generate unique plan_code
            timestamp = int(time.time())
            new_plan_code = f"{source_plan.plan_code}_clone_{timestamp}"

            # Check for uniqueness
            check_query = select(PackingPlan).where(PackingPlan.plan_code == new_plan_code)
            check_result = await db.execute(check_query)
            if check_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Plan code {new_plan_code} already exists"
                )

            # Generate clone source description for plan notes
            source_project_name = source_plan.project.project_name if source_plan.project else "无项目"
            clone_source_note = f"克隆自方案 {source_project_name}-{source_plan.plan_name}"

            # Create new plan
            new_plan = PackingPlan(
                plan_code=new_plan_code,
                plan_name=new_plan_name,
                project_id=target_project_id,
                version="00",
                status=PlanStatus.DRAFT,
                created_by=current_user.id,
                notes=clone_source_note
            )
            db.add(new_plan)
            await db.flush()  # Get new_plan.id without committing

            logger.info(f"Created new plan: id={new_plan.id}, code={new_plan_code}, notes={clone_source_note}")

            # Create initial version record for cloned plan
            from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
            initial_version = PackingPlanVersion(
                plan_id=new_plan.id,
                version=new_plan.version or "00",
                status=VersionStatus.DRAFT,
                upgrade_remark="首次发布",
                created_by=current_user.id
            )
            db.add(initial_version)
            await db.flush()  # Flush to persist version record
            logger.info(f"Created initial version record: version={initial_version.version}")

            # Clone containers
            containers_query = select(Container).where(Container.plan_id == source_plan_id)
            containers_result = await db.execute(containers_query)
            source_containers = containers_result.scalars().all()

            container_mapping = {}  # Maps source container_id to new container_id
            containers_cloned = 0

            for source_container in source_containers:
                new_container = Container(
                    plan_id=new_plan.id,
                    sequence_number=source_container.sequence_number,
                    batch_number=source_container.batch_number,
                    container_code=source_container.container_code,
                    container_name=source_container.container_name,
                    packing_drawing=source_container.packing_drawing,
                    packaging_supplier=source_container.packaging_supplier,
                    packaging_method=source_container.packaging_method,
                    length=source_container.length,
                    width=source_container.width,
                    height=source_container.height,
                    net_weight=source_container.net_weight,
                    gross_weight=source_container.gross_weight,
                    notes=source_container.notes
                )
                db.add(new_container)
                await db.flush()
                container_mapping[source_container.id] = new_container.id
                containers_cloned += 1

            logger.info(f"Cloned {containers_cloned} containers")

            # Clone material assignments and create materials if needed
            # OPTIMIZED: Use bulk operations to reduce database queries from O(N) to O(1)
            start_time = time.time()

            assignments_query = select(MaterialAssignment).where(
                MaterialAssignment.plan_id == source_plan_id
            )
            assignments_result = await db.execute(assignments_query)
            source_assignments = assignments_result.scalars().all()

            if not source_assignments:
                logger.info("No material assignments to clone")
                await db.commit()
                await db.refresh(new_plan)

                logger.info(f"Clone operation completed in {time.time() - start_time:.2f}s")
                return {
                    "id": new_plan.id,
                    "plan_code": new_plan.plan_code,
                    "plan_name": new_plan.plan_name,
                    "project_id": new_plan.project_id,
                    "version": new_plan.version,
                    "status": new_plan.status,
                    "container_count": containers_cloned,
                    "material_count": 0,
                    "assignment_count": 0
                }

            # Step 1: Bulk fetch all source materials in a single query
            source_material_ids = [a.material_id for a in source_assignments if a.material_id]
            if not source_material_ids:
                logger.warning("No valid material IDs found in assignments")
                await db.commit()
                await db.refresh(new_plan)

                logger.info(f"Clone operation completed in {time.time() - start_time:.2f}s")
                return {
                    "id": new_plan.id,
                    "plan_code": new_plan.plan_code,
                    "plan_name": new_plan.plan_name,
                    "project_id": new_plan.project_id,
                    "version": new_plan.version,
                    "status": new_plan.status,
                    "container_count": containers_cloned,
                    "material_count": 0,
                    "assignment_count": 0
                }

            bulk_material_query = select(Material).where(Material.id.in_(source_material_ids))
            bulk_material_result = await db.execute(bulk_material_query)
            source_materials_list = bulk_material_result.scalars().all()

            # Create lookup map: material_id -> material object
            source_materials_map = {m.id: m for m in source_materials_list}
            logger.info(f"Fetched {len(source_materials_map)} source materials in bulk")

            # Step 2: Bulk check which materials already exist in TARGET project
            # Materials are project-scoped: same material_code in different projects = different materials
            material_codes = [m.material_code for m in source_materials_list if m.material_code]
            existing_materials_query = select(Material).where(
                Material.material_code.in_(material_codes),
                Material.project_id == target_project_id  # CRITICAL: Filter by target project
            )
            existing_materials_result = await db.execute(existing_materials_query)
            existing_materials_list = existing_materials_result.scalars().all()

            # Create lookup map: material_code -> material object (within target project)
            existing_materials_map = {m.material_code: m for m in existing_materials_list}
            logger.info(f"Found {len(existing_materials_map)} existing materials in target project to reuse")

            # Step 3: Prepare bulk material creation
            material_mapping = {}  # Maps source material_id to target material_id
            new_materials = []
            materials_created = 0

            for source_material in source_materials_list:
                existing_material = existing_materials_map.get(source_material.material_code)

                if existing_material:
                    # Reuse existing material
                    material_mapping[source_material.id] = existing_material.id
                else:
                    # Prepare new material for bulk insert
                    new_material = Material(
                        material_code=source_material.material_code,
                        part_drawing=source_material.part_drawing,
                        component_drawing=source_material.component_drawing,
                        part_sequence=source_material.part_sequence,
                        description=source_material.description,
                        english_description=source_material.english_description,
                        project_id=target_project_id,
                        specification=source_material.specification,
                        unit=source_material.unit,
                        chinese_unit=source_material.chinese_unit,
                        category=source_material.category,
                        weight=source_material.weight,
                        dimensions=source_material.dimensions,
                        sap_reference=source_material.sap_reference,
                        factory=source_material.factory,
                        total_quantity=source_material.total_quantity,
                        notes=source_material.notes
                    )
                    new_materials.append(new_material)
                    # Store temporary reference to map after bulk insert
                    new_material._source_id = source_material.id

            # Step 4: Bulk insert new materials
            if new_materials:
                db.add_all(new_materials)
                await db.flush()  # Single flush for all materials

                # Map new material IDs
                for new_material in new_materials:
                    material_mapping[new_material._source_id] = new_material.id
                    materials_created += 1

                logger.info(f"Created {materials_created} new materials in bulk")

            logger.info(f"Material mapping complete: {len(existing_materials_map)} reused, {materials_created} created")

            # Step 5: Bulk create material assignments
            new_assignments = []
            assignments_cloned = 0

            for source_assignment in source_assignments:
                if not source_assignment.material_id:
                    logger.warning(f"Assignment {source_assignment.id} has no material_id, skipping")
                    continue

                target_material_id = material_mapping.get(source_assignment.material_id)
                if not target_material_id:
                    logger.warning(f"No material mapping found for material_id {source_assignment.material_id}, skipping")
                    continue

                new_assignment = MaterialAssignment(
                    plan_id=new_plan.id,
                    container_id=container_mapping.get(source_assignment.container_id) if source_assignment.container_id else None,
                    material_id=target_material_id,
                    sequence_number=source_assignment.sequence_number,
                    planned_quantity=source_assignment.planned_quantity,
                    packed_quantity=source_assignment.packed_quantity,
                    actually_packed=source_assignment.actually_packed,
                    small_box_quantity=source_assignment.small_box_quantity,
                    category_type=source_assignment.category_type,
                    source=source_assignment.source,
                    sap_reference_box=source_assignment.sap_reference_box,
                    list_version_notes=source_assignment.list_version_notes,
                    assigned_by=current_user.id,
                    notes=source_assignment.notes
                )
                new_assignments.append(new_assignment)
                assignments_cloned += 1

            # Step 6: Bulk insert all assignments
            if new_assignments:
                db.add_all(new_assignments)
                logger.info(f"Created {assignments_cloned} assignments in bulk")

            clone_duration = time.time() - start_time
            logger.info(f"Material processing completed in {clone_duration:.2f}s: {materials_created} materials created, {assignments_cloned} assignments cloned")

            # Commit transaction
            await db.commit()
            await db.refresh(new_plan)

            total_duration = time.time() - timestamp
            logger.info(f"Clone operation completed successfully in {total_duration:.2f}s")
            logger.info(f"Performance summary: {containers_cloned} containers, {materials_created} new materials, "
                       f"{len(existing_materials_map)} reused materials, {assignments_cloned} assignments")

            return {
                "id": new_plan.id,
                "plan_code": new_plan.plan_code,
                "plan_name": new_plan.plan_name,
                "project_id": new_plan.project_id,
                "version": new_plan.version,
                "status": new_plan.status,
                "container_count": containers_cloned,
                "material_count": materials_created,
                "assignment_count": assignments_cloned
            }

        except HTTPException:
            await db.rollback()
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Clone operation failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Clone operation failed: {str(e)}"
            )

    @staticmethod
    async def compare_packing_plans(
        db: AsyncSession,
        source_plan_id: int,
        target_plan_id: int
    ) -> dict:
        """Compare two packing plans and return differences"""
        from app.models.container import Container
        from app.models.material_assignment import MaterialAssignment
        from app.models.material import Material
        from app.utils.logger import logger
        from sqlalchemy.orm import joinedload

        try:
            logger.info(f"Starting comparison: source={source_plan_id}, target={target_plan_id}")

            # Get both plans
            source_plan = await PackingPlanService.get_packing_plan(db, source_plan_id)
            target_plan = await PackingPlanService.get_packing_plan(db, target_plan_id)

            if not source_plan:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Source plan {source_plan_id} not found"
                )
            if not target_plan:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Target plan {target_plan_id} not found"
                )

            # Get containers for both plans
            source_containers_query = select(Container).where(Container.plan_id == source_plan_id)
            source_containers_result = await db.execute(source_containers_query)
            source_containers = {c.container_code: c for c in source_containers_result.scalars().all()}

            target_containers_query = select(Container).where(Container.plan_id == target_plan_id)
            target_containers_result = await db.execute(target_containers_query)
            target_containers = {c.container_code: c for c in target_containers_result.scalars().all()}

            # Compare containers
            container_differences = []
            all_container_codes = set(source_containers.keys()) | set(target_containers.keys())

            for code in all_container_codes:
                source_c = source_containers.get(code)
                target_c = target_containers.get(code)

                if source_c and not target_c:
                    # Removed
                    container_differences.append({
                        "container_id": source_c.id,
                        "container_code": source_c.container_code,
                        "container_name": source_c.container_name,
                        "dimensions_source": f"{source_c.length}x{source_c.width}x{source_c.height}" if source_c.length else None,
                        "dimensions_target": None,
                        "weight_source": float(source_c.gross_weight) if source_c.gross_weight else None,
                        "weight_target": None,
                        "difference_type": "removed",
                        "changed_fields": None
                    })
                elif target_c and not source_c:
                    # Added
                    container_differences.append({
                        "container_id": target_c.id,
                        "container_code": target_c.container_code,
                        "container_name": target_c.container_name,
                        "dimensions_source": None,
                        "dimensions_target": f"{target_c.length}x{target_c.width}x{target_c.height}" if target_c.length else None,
                        "weight_source": None,
                        "weight_target": float(target_c.gross_weight) if target_c.gross_weight else None,
                        "difference_type": "added",
                        "changed_fields": None
                    })
                else:
                    # Compare properties
                    changed_fields = []
                    if source_c.container_name != target_c.container_name:
                        changed_fields.append("container_name")
                    if source_c.length != target_c.length or source_c.width != target_c.width or source_c.height != target_c.height:
                        changed_fields.append("dimensions")
                    if source_c.gross_weight != target_c.gross_weight:
                        changed_fields.append("weight")
                    if source_c.packaging_method != target_c.packaging_method:
                        changed_fields.append("packaging_method")

                    diff_type = "modified" if changed_fields else "identical"
                    container_differences.append({
                        "container_id": target_c.id,
                        "container_code": target_c.container_code,
                        "container_name": target_c.container_name,
                        "dimensions_source": f"{source_c.length}x{source_c.width}x{source_c.height}" if source_c.length else None,
                        "dimensions_target": f"{target_c.length}x{target_c.width}x{target_c.height}" if target_c.length else None,
                        "weight_source": float(source_c.gross_weight) if source_c.gross_weight else None,
                        "weight_target": float(target_c.gross_weight) if target_c.gross_weight else None,
                        "difference_type": diff_type,
                        "changed_fields": changed_fields if changed_fields else None
                    })

            # Get material assignments for both plans with material and container details
            source_assignments_query = select(MaterialAssignment).options(
                joinedload(MaterialAssignment.material),
                joinedload(MaterialAssignment.container)
            ).where(MaterialAssignment.plan_id == source_plan_id)
            source_assignments_result = await db.execute(source_assignments_query)
            source_assignments_raw = source_assignments_result.scalars().all()

            # Group by material_code
            source_materials = {}
            for assignment in source_assignments_raw:
                if assignment.material:
                    code = assignment.material.material_code
                    if code not in source_materials:
                        source_materials[code] = {
                            "material": assignment.material,
                            "total_quantity": 0
                        }
                    source_materials[code]["total_quantity"] += assignment.packed_quantity or 0

            target_assignments_query = select(MaterialAssignment).options(
                joinedload(MaterialAssignment.material),
                joinedload(MaterialAssignment.container)
            ).where(MaterialAssignment.plan_id == target_plan_id)
            target_assignments_result = await db.execute(target_assignments_query)
            target_assignments_raw = target_assignments_result.scalars().all()

            target_materials = {}
            for assignment in target_assignments_raw:
                if assignment.material:
                    code = assignment.material.material_code
                    if code not in target_materials:
                        target_materials[code] = {
                            "material": assignment.material,
                            "total_quantity": 0
                        }
                    target_materials[code]["total_quantity"] += assignment.packed_quantity or 0

            # ===== NEW: Compare material assignments (packing logic) - supports multiple containers per material =====
            # Build assignment maps grouped by material: {material_code: [{container_code, quantity}, ...]}
            source_assignment_by_material = {}
            for assignment in source_assignments_raw:
                if assignment.material and assignment.container:
                    material_code = assignment.material.material_code
                    if material_code not in source_assignment_by_material:
                        source_assignment_by_material[material_code] = {
                            "material": assignment.material,
                            "containers": []
                        }
                    container_info = {
                        "container_code": assignment.container.container_code,
                        "quantity": assignment.packed_quantity or 0
                    }
                    source_assignment_by_material[material_code]["containers"].append(container_info)

            target_assignment_by_material = {}
            for assignment in target_assignments_raw:
                if assignment.material and assignment.container:
                    material_code = assignment.material.material_code
                    if material_code not in target_assignment_by_material:
                        target_assignment_by_material[material_code] = {
                            "material": assignment.material,
                            "containers": []
                        }
                    container_info = {
                        "container_code": assignment.container.container_code,
                        "quantity": assignment.packed_quantity or 0
                    }
                    target_assignment_by_material[material_code]["containers"].append(container_info)

            logger.debug(f"Source: {len(source_assignment_by_material)} materials, Target: {len(target_assignment_by_material)} materials")

            # Aggregate quantities for duplicate container codes (same material-container combinations)
            def aggregate_containers(containers):
                """Aggregate quantities for the same container_code"""
                aggregated = {}
                for container in containers:
                    code = container["container_code"]
                    if code in aggregated:
                        aggregated[code] += container["quantity"]
                    else:
                        aggregated[code] = container["quantity"]
                return [{"container_code": code, "quantity": qty} for code, qty in sorted(aggregated.items())]

            # Apply aggregation to both source and target
            for material_code in source_assignment_by_material:
                source_assignment_by_material[material_code]["containers"] = aggregate_containers(
                    source_assignment_by_material[material_code]["containers"]
                )

            for material_code in target_assignment_by_material:
                target_assignment_by_material[material_code]["containers"] = aggregate_containers(
                    target_assignment_by_material[material_code]["containers"]
                )

            # Compare assignments grouped by material
            assignment_differences = []
            all_material_codes_in_assignments = set(source_assignment_by_material.keys()) | set(target_assignment_by_material.keys())

            for material_code in all_material_codes_in_assignments:
                source_assign = source_assignment_by_material.get(material_code)
                target_assign = target_assignment_by_material.get(material_code)

                if source_assign and not target_assign:
                    # Material removed
                    assignment_differences.append({
                        "material_code": material_code,
                        "component_drawing": source_assign["material"].component_drawing,
                        "part_drawing": source_assign["material"].part_drawing,
                        "material_description": source_assign["material"].description,
                        "source_containers": source_assign["containers"],
                        "target_containers": [],
                        "difference_type": "removed",
                        "changed_fields": None
                    })
                elif target_assign and not source_assign:
                    # Material added
                    assignment_differences.append({
                        "material_code": material_code,
                        "component_drawing": target_assign["material"].component_drawing,
                        "part_drawing": target_assign["material"].part_drawing,
                        "material_description": target_assign["material"].description,
                        "source_containers": [],
                        "target_containers": target_assign["containers"],
                        "difference_type": "added",
                        "changed_fields": None
                    })
                else:
                    # Compare container assignments (already aggregated and sorted)
                    source_containers = source_assign["containers"]
                    target_containers = target_assign["containers"]

                    # Check if assignments are identical
                    changed_fields = []
                    if source_containers != target_containers:
                        changed_fields.append("containers")

                    diff_type = "modified" if changed_fields else "identical"

                    # Only log when there are differences (reduce log volume)
                    if diff_type != "identical":
                        logger.debug(f"Assignment diff: {material_code} - {diff_type}")

                    assignment_differences.append({
                        "material_code": material_code,
                        "component_drawing": target_assign["material"].component_drawing,
                        "part_drawing": target_assign["material"].part_drawing,
                        "material_description": target_assign["material"].description,
                        "source_containers": source_containers,
                        "target_containers": target_containers,
                        "difference_type": diff_type,
                        "changed_fields": changed_fields if changed_fields else None
                    })

            # Summary log only
            diff_count = sum(1 for d in assignment_differences if d["difference_type"] != "identical")
            logger.info(f"Assignment comparison: {diff_count} differences out of {len(assignment_differences)} materials")

            # Compare materials (total quantities across all containers)
            material_differences = []
            all_material_codes = set(source_materials.keys()) | set(target_materials.keys())

            for code in all_material_codes:
                source_m = source_materials.get(code)
                target_m = target_materials.get(code)

                if source_m and not target_m:
                    # Removed
                    material_differences.append({
                        "material_id": source_m["material"].id,
                        "material_code": code,
                        "part_drawing": source_m["material"].part_drawing,
                        "component_drawing": source_m["material"].component_drawing,
                        "description": source_m["material"].description,
                        "category": source_m["material"].category,
                        "remark_source": source_m["material"].notes,
                        "remark_target": None,
                        "quantity_source": source_m["total_quantity"],
                        "quantity_target": None,
                        "difference_type": "removed",
                        "changed_fields": None
                    })
                elif target_m and not source_m:
                    # Added
                    material_differences.append({
                        "material_id": target_m["material"].id,
                        "material_code": code,
                        "part_drawing": target_m["material"].part_drawing,
                        "component_drawing": target_m["material"].component_drawing,
                        "description": target_m["material"].description,
                        "category": target_m["material"].category,
                        "remark_source": None,
                        "remark_target": target_m["material"].notes,
                        "quantity_source": None,
                        "quantity_target": target_m["total_quantity"],
                        "difference_type": "added",
                        "changed_fields": None
                    })
                else:
                    # Compare properties
                    changed_fields = []
                    if source_m["material"].description != target_m["material"].description:
                        changed_fields.append("description")
                    if source_m["material"].category != target_m["material"].category:
                        changed_fields.append("category")
                    if source_m["material"].notes != target_m["material"].notes:
                        changed_fields.append("remark")
                    if source_m["total_quantity"] != target_m["total_quantity"]:
                        changed_fields.append("quantity")

                    diff_type = "modified" if changed_fields else "identical"
                    material_differences.append({
                        "material_id": target_m["material"].id,
                        "material_code": code,
                        "part_drawing": target_m["material"].part_drawing,
                        "component_drawing": target_m["material"].component_drawing,
                        "description": target_m["material"].description,
                        "category": target_m["material"].category,
                        "remark_source": source_m["material"].notes,
                        "remark_target": target_m["material"].notes,
                        "quantity_source": source_m["total_quantity"],
                        "quantity_target": target_m["total_quantity"],
                        "difference_type": diff_type,
                        "changed_fields": changed_fields if changed_fields else None
                    })

            # Summary log for materials
            mat_diff_count = sum(1 for d in material_differences if d["difference_type"] != "identical")
            logger.info(f"Material comparison: {mat_diff_count} differences out of {len(material_differences)} materials")

            # Calculate comprehensive summary
            summary = {
                "materials_added": sum(1 for d in material_differences if d["difference_type"] == "added"),
                "materials_removed": sum(1 for d in material_differences if d["difference_type"] == "removed"),
                "materials_modified": sum(1 for d in material_differences if d["difference_type"] == "modified"),
                "materials_identical": sum(1 for d in material_differences if d["difference_type"] == "identical"),
                "containers_added": sum(1 for d in container_differences if d["difference_type"] == "added"),
                "containers_removed": sum(1 for d in container_differences if d["difference_type"] == "removed"),
                "containers_modified": sum(1 for d in container_differences if d["difference_type"] == "modified"),
                "containers_identical": sum(1 for d in container_differences if d["difference_type"] == "identical"),
                # New: Assignment-level statistics (packing logic)
                "assignments_added": sum(1 for d in assignment_differences if d["difference_type"] == "added"),
                "assignments_removed": sum(1 for d in assignment_differences if d["difference_type"] == "removed"),
                "assignments_modified": sum(1 for d in assignment_differences if d["difference_type"] == "modified"),
                "assignments_identical": sum(1 for d in assignment_differences if d["difference_type"] == "identical")
            }

            # Prepare plan responses
            from app.models.container import Container as ContainerModel
            from app.models.material_assignment import MaterialAssignment as MaterialAssignmentModel

            source_container_count = await db.execute(select(func.count(ContainerModel.id)).where(ContainerModel.plan_id == source_plan_id))
            target_container_count = await db.execute(select(func.count(ContainerModel.id)).where(ContainerModel.plan_id == target_plan_id))

            source_material_count = await db.execute(select(func.count(func.distinct(MaterialAssignmentModel.material_id))).where(MaterialAssignmentModel.plan_id == source_plan_id))
            target_material_count = await db.execute(select(func.count(func.distinct(MaterialAssignmentModel.material_id))).where(MaterialAssignmentModel.plan_id == target_plan_id))

            source_plan_dict = {
                "id": source_plan.id,
                "plan_code": source_plan.plan_code,
                "plan_name": source_plan.plan_name,
                "version": source_plan.version,
                "status": source_plan.status,
                "project_id": source_plan.project_id,
                "created_by": source_plan.created_by,
                "approved_by": source_plan.approved_by,
                "created_at": source_plan.created_at,
                "updated_at": source_plan.updated_at,
                "container_count": source_container_count.scalar(),
                "material_count": source_material_count.scalar()
            }

            target_plan_dict = {
                "id": target_plan.id,
                "plan_code": target_plan.plan_code,
                "plan_name": target_plan.plan_name,
                "version": target_plan.version,
                "status": target_plan.status,
                "project_id": target_plan.project_id,
                "created_by": target_plan.created_by,
                "approved_by": target_plan.approved_by,
                "created_at": target_plan.created_at,
                "updated_at": target_plan.updated_at,
                "container_count": target_container_count.scalar(),
                "material_count": target_material_count.scalar()
            }

            logger.info(f"Comparison complete: {len(material_differences)} material diffs, "
                       f"{len(container_differences)} container diffs, "
                       f"{len(assignment_differences)} assignment diffs")

            return {
                "source_plan": source_plan_dict,
                "target_plan": target_plan_dict,
                "material_differences": material_differences,
                "container_differences": container_differences,
                "assignment_differences": assignment_differences,  # NEW: Packing logic comparison
                "summary": summary
            }

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Comparison failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Comparison failed: {str(e)}"
            )

    @staticmethod
    async def save_comparison_as_new_plan(
        db: AsyncSession,
        source_plan_id: int,
        target_plan_id: int,
        new_plan_name: str,
        decisions: list,
        user_id: int
    ):
        """
        Save comparison decisions as a new packing plan.

        This function:
        1. Clones the target plan as a new plan
        2. Applies user decisions:
           - 'use_source' on 'removed' items: Add material to new plan
           - 'use_source' on 'added' items: Delete material from new plan
           - 'use_source_qty' or 'custom_qty' on 'modified' items: Update quantity

        Args:
            db: Database session
            source_plan_id: ID of the source plan
            target_plan_id: ID of the target plan (base for new plan)
            new_plan_name: Name for the new plan
            decisions: List of MaterialDecision objects
            user_id: ID of the user creating the plan

        Returns:
            The newly created PackingPlan
        """
        from app.models.packing_plan import PackingPlan
        from app.models.container import Container
        from app.models.material import Material
        from app.models.material_assignment import MaterialAssignment
        from fastapi import HTTPException, status
        import uuid

        try:
            logger.info(f"Starting save_comparison_as_new_plan: source={source_plan_id}, "
                       f"target={target_plan_id}, new_name={new_plan_name}")

            # Step 1: Get target plan (base for clone)
            target_plan = await db.get(PackingPlan, target_plan_id)
            if not target_plan:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Target plan {target_plan_id} not found"
                )

            # Step 2: Clone the target plan as new plan
            new_plan_code = f"CP-{uuid.uuid4().hex[:8].upper()}"
            new_plan = PackingPlan(
                plan_code=new_plan_code,
                plan_name=new_plan_name,
                version="00",
                status="draft",
                project_id=target_plan.project_id,
                created_by=user_id
            )
            db.add(new_plan)
            await db.flush()  # Get new_plan.id

            logger.info(f"Created new plan: id={new_plan.id}, code={new_plan_code}")

            # Step 3: Clone containers from target plan
            container_map = {}  # old_id -> new_id
            target_containers = await db.execute(
                select(Container).where(Container.plan_id == target_plan_id)
            )
            for container in target_containers.scalars().all():
                new_container = Container(
                    plan_id=new_plan.id,
                    container_code=container.container_code,
                    container_name=container.container_name,
                    length=container.length,
                    width=container.width,
                    height=container.height,
                    weight=container.weight,
                    packaging_method=container.packaging_method
                )
                db.add(new_container)
                await db.flush()
                container_map[container.id] = new_container.id

            logger.info(f"Cloned {len(container_map)} containers")

            # Step 4: Clone material assignments from target plan
            target_assignments = await db.execute(
                select(MaterialAssignment).where(MaterialAssignment.plan_id == target_plan_id)
            )
            assignment_count = 0
            for assignment in target_assignments.scalars().all():
                if assignment.container_id in container_map:
                    new_assignment = MaterialAssignment(
                        plan_id=new_plan.id,
                        material_id=assignment.material_id,
                        container_id=container_map[assignment.container_id],
                        packed_quantity=assignment.packed_quantity,
                        notes=assignment.notes
                    )
                    db.add(new_assignment)
                    assignment_count += 1

            logger.info(f"Cloned {assignment_count} material assignments")

            # Step 5: Apply user decisions
            changes_applied = {"added": 0, "deleted": 0, "modified": 0}

            for decision in decisions:
                material_code = decision.material_code
                decision_type = decision.decision
                diff_type = decision.difference_type

                logger.info(f"Processing decision: material={material_code}, "
                           f"diff_type={diff_type}, decision={decision_type}")

                if diff_type == "removed" and decision_type == "use_source":
                    # Source has material, target doesn't -> Add to new plan
                    # Find material from source plan assignments
                    source_assignments = await db.execute(
                        select(MaterialAssignment)
                        .join(Material)
                        .where(
                            MaterialAssignment.plan_id == source_plan_id,
                            Material.material_code == material_code
                        )
                    )
                    for src_assign in source_assignments.scalars().all():
                        # Find corresponding container in new plan by code
                        src_container = await db.get(Container, src_assign.container_id)
                        if src_container:
                            new_container_result = await db.execute(
                                select(Container).where(
                                    Container.plan_id == new_plan.id,
                                    Container.container_code == src_container.container_code
                                )
                            )
                            new_container = new_container_result.scalar_one_or_none()
                            if new_container:
                                new_assignment = MaterialAssignment(
                                    plan_id=new_plan.id,
                                    material_id=src_assign.material_id,
                                    container_id=new_container.id,
                                    packed_quantity=src_assign.packed_quantity,
                                    notes=src_assign.notes
                                )
                                db.add(new_assignment)
                                changes_applied["added"] += 1

                elif diff_type == "added" and decision_type == "use_source":
                    # Target has material, source doesn't -> Delete from new plan
                    material_result = await db.execute(
                        select(Material).where(Material.material_code == material_code)
                    )
                    material = material_result.scalar_one_or_none()
                    if material:
                        await db.execute(
                            MaterialAssignment.__table__.delete().where(
                                MaterialAssignment.plan_id == new_plan.id,
                                MaterialAssignment.material_id == material.id
                            )
                        )
                        changes_applied["deleted"] += 1

                elif diff_type == "modified":
                    # Both have material, update quantity if needed
                    new_quantity = None
                    if decision_type == "use_source_qty":
                        new_quantity = decision.quantity_source
                    elif decision_type == "custom_qty":
                        new_quantity = decision.custom_quantity

                    if new_quantity is not None:
                        material_result = await db.execute(
                            select(Material).where(Material.material_code == material_code)
                        )
                        material = material_result.scalar_one_or_none()
                        if material:
                            # Update all assignments for this material in new plan
                            await db.execute(
                                MaterialAssignment.__table__.update()
                                .where(
                                    MaterialAssignment.plan_id == new_plan.id,
                                    MaterialAssignment.material_id == material.id
                                )
                                .values(packed_quantity=new_quantity)
                            )
                            changes_applied["modified"] += 1

            logger.info(f"Applied decisions: {changes_applied}")

            await db.commit()

            # Refresh and return the new plan
            await db.refresh(new_plan)
            return new_plan

        except HTTPException:
            await db.rollback()
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"save_comparison_as_new_plan failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save comparison: {str(e)}"
            )
