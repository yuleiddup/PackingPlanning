from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional
from datetime import datetime
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.packing_plan import (
    PackingPlanCreate, PackingPlanUpdate, PackingPlanResponse,
    PackingPlanDetailResponse, PackingPlanListResponse,
    PackingPlanCloneRequest, PackingPlanCloneResponse,
    PlanComparisonResponse, PackingPlanPublishResponse,
    SaveComparisonRequest
)
from app.services.packing_plan_service import PackingPlanService

router = APIRouter()

def check_plan_permission(plan, current_user, action: str = "edit"):
    """检查用户对装箱方案的操作权限"""
    from app.utils.logger import logger
    from app.models.user import UserRole
    
    logger.info(f"=== 后端权限检查开始 ===")
    logger.info(f"用户信息: username={current_user.username}, id={current_user.id}")
    logger.info(f"用户角色: {repr(current_user.role)} (类型: {type(current_user.role)})")
    logger.info(f"方案信息: id={plan.id}, created_by={plan.created_by}")
    logger.info(f"执行操作: {action}")
    
    # 检查角色比较 - 修复Enum比较问题
    if hasattr(current_user.role, 'value'):
        role_value = current_user.role.value
        logger.info(f"用户角色值: {role_value}")
        logger.info(f"角色比较: current_user.role.value == 'admin' -> {role_value == 'admin'}")
        logger.info(f"角色比较: current_user.role == UserRole.ADMIN -> {current_user.role == UserRole.ADMIN}")
        
        # 使用枚举比较和字符串值比较
        if current_user.role == UserRole.ADMIN or role_value == "admin":
            logger.info("管理员权限: 允许操作")
            return True
    else:
        # 如果role不是枚举，直接字符串比较
        logger.info(f"角色比较: current_user.role == 'admin' -> {current_user.role == 'admin'}")
        if current_user.role == "admin":
            logger.info("管理员权限: 允许操作")
            return True

    logger.info("非管理员用户，继续检查其他权限...")
    
    # 对于created_by为空的旧记录，只有管理员可以操作
    if plan.created_by is None:
        role_check = False
        if hasattr(current_user.role, 'value'):
            role_check = current_user.role == UserRole.ADMIN or current_user.role.value == "admin"
        else:
            role_check = current_user.role == "admin"
        
        logger.info(f"created_by为空: 权限结果={role_check}")
        return role_check
    
    if action in ["edit", "delete", "upgrade"] and plan.created_by == current_user.id:
        logger.info("✅ 创建者权限: 允许操作")
        return True  # 创建者可以编辑、删除、升版
    
    logger.info("❌ 权限检查: 拒绝操作")
    logger.info(f"=== 后端权限检查结束 ===")
    return False

@router.get("/", response_model=PackingPlanListResponse)
async def get_packing_plans(
    skip: int = 0,
    limit: int = 100,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取装箱方案列表"""
    return await PackingPlanService.get_packing_plans(
        db, skip=skip, limit=limit, project_id=project_id, 
        status=status, search=search
    )

@router.post("/", response_model=PackingPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_packing_plan(
    plan: PackingPlanCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建装箱方案"""
    return await PackingPlanService.create_packing_plan(db, plan, current_user)

@router.get("/recycle-bin")
async def get_recycle_bin_plans(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取回收站中的装箱方案"""
    try:
        from app.models.packing_plan import PackingPlan, PlanStatus
        from app.utils.logger import logger
        
        logger.info(f"用户 {current_user.username} 获取回收站方案列表")
        
        # 查询已归档（回收站）的方案
        logger.info(f"查询回收站方案，状态筛选: {PlanStatus.ARCHIVED.value}")
        
        query = select(PackingPlan).where(
            PackingPlan.status == PlanStatus.ARCHIVED
        ).order_by(PackingPlan.updated_at.desc())
        
        result = await db.execute(query)
        plans = result.scalars().all()
        
        logger.info(f"回收站中找到 {len(plans)} 个方案")
        
        plans_data = []
        for plan in plans:
            # 获取关联的项目信息
            project_name = "未知项目"
            if plan.project_id:
                try:
                    from app.models.project import Project
                    project_query = select(Project).where(Project.id == plan.project_id)
                    project_result = await db.execute(project_query)
                    project = project_result.scalar_one_or_none()
                    if project:
                        project_name = project.project_name or project.project_code or f"项目{plan.project_id}"
                except Exception as e:
                    logger.warning(f"获取项目信息失败 project_id={plan.project_id}: {e}")
            
            # 获取删除者信息
            deleted_by_name = "未知用户"
            if plan.deleted_by:
                try:
                    from app.models.user import User
                    user_query = select(User).where(User.id == plan.deleted_by)
                    user_result = await db.execute(user_query)
                    user = user_result.scalar_one_or_none()
                    if user:
                        deleted_by_name = user.full_name or user.username or f"用户{plan.deleted_by}"
                except Exception as e:
                    logger.warning(f"获取删除者信息失败 deleted_by={plan.deleted_by}: {e}")
            
            # 获取箱件数量
            container_count = 0
            try:
                from app.models.container import Container
                container_query = select(Container).where(Container.plan_id == plan.id)
                container_result = await db.execute(container_query)
                containers = container_result.scalars().all()
                container_count = len(containers)
            except Exception as e:
                logger.warning(f"获取箱件数量失败 plan_id={plan.id}: {e}")
            
            # 获取物料数量
            material_count = 0
            try:
                from app.models.material_assignment import MaterialAssignment
                material_query = select(MaterialAssignment).where(MaterialAssignment.plan_id == plan.id)
                material_result = await db.execute(material_query)
                assignments = material_result.scalars().all()
                material_count = len(assignments)
            except Exception as e:
                logger.warning(f"获取物料数量失败 plan_id={plan.id}: {e}")
            
            plans_data.append({
                "id": plan.id,
                "plan_code": plan.plan_code,
                "plan_name": plan.plan_name,
                "version": plan.version,
                "project_id": plan.project_id,
                "project_name": project_name,
                "created_by": plan.created_by,
                "deleted_by": plan.deleted_by,
                "deleted_by_name": deleted_by_name,
                "container_count": container_count,
                "material_count": material_count,
                "created_at": plan.created_at.isoformat() if plan.created_at else None,
                "updated_at": plan.updated_at.isoformat() if plan.updated_at else None,
                "deleted_at": plan.deleted_at.isoformat() if plan.deleted_at else None
            })
        
        return {"plans": plans_data, "total": len(plans_data)}
        
    except Exception as e:
        logger.error(f"获取回收站方案失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取回收站方案失败: {str(e)}"
        )

@router.get("/debug/all")
async def debug_all_plans(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """调试：获取所有方案（包括回收站）"""
    try:
        from app.models.packing_plan import PackingPlan
        from app.utils.logger import logger

        # 查询所有方案，不过滤状态
        query = select(PackingPlan).order_by(PackingPlan.updated_at.desc())
        result = await db.execute(query)
        plans = result.scalars().all()

        plans_data = []
        for plan in plans:
            plans_data.append({
                "id": plan.id,
                "plan_code": plan.plan_code,
                "plan_name": plan.plan_name,
                "version": plan.version,
                "status": plan.status.value if plan.status else None,
                "project_id": plan.project_id,
                "created_by": plan.created_by,
                "created_at": plan.created_at.isoformat() if plan.created_at else None,
                "updated_at": plan.updated_at.isoformat() if plan.updated_at else None
            })

        logger.info(f"调试：找到总共 {len(plans)} 个方案")
        for plan_data in plans_data:
            logger.info(f"方案 {plan_data['id']}: {plan_data['plan_name']} - 状态: {plan_data['status']}")

        return {"plans": plans_data, "total": len(plans_data)}

    except Exception as e:
        logger.error(f"调试获取所有方案失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"调试失败: {str(e)}"
        )

@router.get("/compare", response_model=PlanComparisonResponse)
async def compare_packing_plans(
    source_id: int = Query(..., description="Source plan ID"),
    target_id: int = Query(..., description="Target plan ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Compare two packing plans"""
    from app.utils.logger import logger

    try:
        logger.info(f"Comparison request: user={current_user.username}, source={source_id}, target={target_id}")

        if source_id == target_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot compare a plan with itself"
            )

        result = await PackingPlanService.compare_packing_plans(
            db=db,
            source_plan_id=source_id,
            target_plan_id=target_id
        )

        logger.info(f"Comparison successful")

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Comparison endpoint error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comparison failed: {str(e)}"
        )


@router.post("/save-comparison", response_model=PackingPlanResponse)
async def save_comparison_as_new_plan(
    request: SaveComparisonRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Save comparison decisions as a new packing plan"""
    from app.utils.logger import logger

    try:
        logger.info(f"Save comparison request: user={current_user.username}, "
                    f"source={request.source_plan_id}, target={request.target_plan_id}, "
                    f"new_name={request.new_plan_name}, decisions={len(request.decisions)}")

        result = await PackingPlanService.save_comparison_as_new_plan(
            db=db,
            source_plan_id=request.source_plan_id,
            target_plan_id=request.target_plan_id,
            new_plan_name=request.new_plan_name,
            decisions=request.decisions,
            user_id=current_user.id
        )

        logger.info(f"Save comparison successful: new plan id={result.id}")

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Save comparison error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save comparison: {str(e)}"
        )


@router.get("/{plan_id}", response_model=PackingPlanDetailResponse)
async def get_packing_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取装箱方案详情"""
    plan = await PackingPlanService.get_packing_plan(db, plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing plan not found"
        )
    return plan

@router.put("/{plan_id}", response_model=PackingPlanResponse)
async def update_packing_plan(
    plan_id: int,
    plan: PackingPlanUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新装箱方案"""
    # 先获取方案检查权限
    existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
    if not existing_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing plan not found"
        )
    
    # 检查权限
    if not check_plan_permission(existing_plan, current_user, "edit"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限修改此装箱方案"
        )
    
    updated_plan = await PackingPlanService.update_packing_plan(db, plan_id, plan)
    return updated_plan

@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_packing_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除装箱方案（软删除，移到回收站）"""
    from datetime import datetime
    from sqlalchemy import update
    from app.models.packing_plan import PackingPlan, PlanStatus
    from app.utils.logger import logger

    # 先获取方案检查权限
    existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
    if not existing_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing plan not found"
        )

    # 检查权限
    if not check_plan_permission(existing_plan, current_user, "delete"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限删除此装箱方案"
        )

    # 软删除：更新状态为 ARCHIVED 并记录删除信息
    try:
        update_stmt = update(PackingPlan).where(
            PackingPlan.id == plan_id
        ).values(
            status=PlanStatus.ARCHIVED,
            deleted_by=current_user.id,
            deleted_at=datetime.utcnow()
        )

        result = await db.execute(update_stmt)
        await db.commit()

        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Packing plan not found"
            )

        logger.info(f"装箱方案 {plan_id} 已软删除（移到回收站），操作者: {current_user.username}")

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"软删除装箱方案失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除失败: {str(e)}"
        )

@router.post("/{plan_id}/approve", response_model=PackingPlanResponse)
async def approve_packing_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """审批装箱方案"""
    # 检查用户权限（仅管理员和经理可以审批）
    from app.models.user import UserRole
    
    # 修复Enum比较问题
    allowed_roles = False
    if hasattr(current_user.role, 'value'):
        allowed_roles = current_user.role in [UserRole.ADMIN, UserRole.MANAGER] or current_user.role.value in ["admin", "manager"]
    else:
        allowed_roles = current_user.role in ["admin", "manager"]
    
    if not allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to approve packing plan"
        )
    
    approved_plan = await PackingPlanService.approve_packing_plan(db, plan_id, current_user)
    if not approved_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing plan not found"
        )
    return approved_plan

@router.post("/{plan_id}/publish", response_model=PackingPlanPublishResponse)
async def publish_packing_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    发布装箱方案，自动生成changelog并更新版本号

    返回:
    - plan: 发布后的方案信息
    - changelog: 草稿变更汇总（包含统计和变更亮点）
    """
    try:
        published_plan = await PackingPlanService.publish_packing_plan(db, plan_id, current_user)
        if not published_plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Packing plan not found"
            )

        # 获取刚刚发布时生成并存储的changelog
        from app.models.packing_plan_version import PackingPlanVersion
        stmt = select(PackingPlanVersion).where(
            PackingPlanVersion.plan_id == plan_id,
            PackingPlanVersion.version == published_plan.version
        )
        result = await db.execute(stmt)
        version_record = result.scalar_one_or_none()

        changelog_data = None
        if version_record and version_record.changelog_summary:
            changelog_data = version_record.changelog_summary

        return PackingPlanPublishResponse(
            plan=published_plan,
            changelog=changelog_data
        )
    except HTTPException:
        raise
    except Exception as e:
        from app.utils.logger import logger
        from app.exceptions import UnassignedMaterialsError

        # 处理未分配物料错误，返回结构化数据
        if isinstance(e, UnassignedMaterialsError):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=e.to_dict()
            )
        # 处理其他验证错误
        elif isinstance(e, ValueError):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": str(e)}
            )
        # 其他未知错误
        else:
            logger.error(f"Error publishing packing plan {plan_id}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to publish packing plan: {str(e)}"
            )

@router.post("/{plan_id}/upgrade")
async def upgrade_packing_plan(
    plan_id: int,
    upgrade_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """升级装箱方案版本（新版本管理）"""
    import logging
    import traceback
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"开始升级装箱方案API: plan_id={plan_id}, user={current_user.username}")
        
        # 使用版本管理API
        from app.api.packing_plan_versions import upgrade_plan_version
        result = await upgrade_plan_version(plan_id, upgrade_data, current_user, db)
        
        logger.info(f"升级成功: {result}")
        return result
        
    except HTTPException as he:
        logger.warning(f"HTTP异常: {he.detail}")
        raise
    except Exception as e:
        logger.error(f"升级装箱方案时发生未知错误: {str(e)}")
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upgrade packing plan: {str(e)}"
        )

@router.put("/{plan_id}/touch")
async def touch_packing_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新装箱方案的最后修改时间（用于触发updated_at字段更新）"""
    from sqlalchemy import select, update
    from app.models.packing_plan import PackingPlan
    from datetime import datetime

    # 验证方案存在
    query = select(PackingPlan).where(PackingPlan.id == plan_id)
    result = await db.execute(query)
    plan = result.scalar_one_or_none()

    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="装箱方案不存在"
        )

    # 更新updated_at字段（通过修改一个字段触发onupdate）
    # 由于我们只想更新updated_at，可以使用update语句
    stmt = update(PackingPlan).where(PackingPlan.id == plan_id).values(updated_at=datetime.now())
    await db.execute(stmt)
    await db.commit()

    return {"success": True, "message": "最后修改时间已更新"}

@router.put("/{plan_id}/transfer-ownership", response_model=PackingPlanResponse)
async def transfer_plan_ownership(
    plan_id: int,
    new_owner_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """转移装箱方案所有权 - 管理员或方案所有者可操作"""
    from app.models.user import UserRole
    from app.utils.logger import logger
    
    logger.info(f"转移所有权请求: 用户 {current_user.username} (角色: {current_user.role})")
    
    # 获取方案以检查所有权
    existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
    if not existing_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="装箱方案不存在"
        )
    
    # 修复Enum比较问题
    is_admin = False
    if hasattr(current_user.role, 'value'):
        is_admin = current_user.role == UserRole.ADMIN or current_user.role.value == "admin"
    else:
        is_admin = current_user.role == "admin"
    
    is_owner = existing_plan.created_by == current_user.id
    
    logger.info(f"权限检查: 是否为管理员 = {is_admin}, 是否为所有者 = {is_owner}")
    
    if not (is_admin or is_owner):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员或方案所有者可以转移装箱方案所有权"
        )
    
    new_owner_id = new_owner_data.get("new_owner_id")
    if not new_owner_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="必须指定新的所有者ID"
        )
    
    # 验证新所有者是否存在
    from sqlalchemy import select
    from app.models.user import User
    query = select(User).where(User.id == new_owner_id)
    result = await db.execute(query)
    new_owner = result.scalar_one_or_none()
    if not new_owner:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="指定的用户不存在"
        )
    
    # 转移所有权
    transferred_plan = await PackingPlanService.transfer_ownership(db, plan_id, new_owner_id)
    return transferred_plan

@router.post("/batch-delete", status_code=status.HTTP_200_OK)
async def batch_delete_plans(
    plan_ids: list[int],
    confirmed: bool = Query(False, description="已发布方案需要确认删除"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    批量删除装箱方案（移动到回收站）

    - **plan_ids**: 要删除的方案ID列表
    - **confirmed**: 是否确认删除已发布的方案
    """
    from app.utils.logger import logger

    if not plan_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请选择要删除的装箱方案"
        )

    results = {
        "success": [],
        "failed": [],
        "no_permission": [],
        "need_confirm": []
    }

    for plan_id in plan_ids:
        try:
            # 获取方案
            existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
            if not existing_plan:
                results["failed"].append({"id": plan_id, "reason": "方案不存在"})
                continue

            # 检查权限
            if not check_plan_permission(existing_plan, current_user, "delete"):
                results["no_permission"].append({
                    "id": plan_id,
                    "name": existing_plan.plan_name,
                    "reason": "没有权限删除此方案"
                })
                continue

            # 检查是否为已发布的方案
            if existing_plan.status.value == "published" and not confirmed:
                results["need_confirm"].append({
                    "id": plan_id,
                    "name": existing_plan.plan_name,
                    "reason": "已发布的方案需要确认删除"
                })
                continue

            # 执行删除（移动到回收站）- 使用 UPDATE 语句直接更新数据库
            from app.models.packing_plan import PlanStatus, PackingPlan
            from sqlalchemy import update

            update_stmt = update(PackingPlan).where(
                PackingPlan.id == plan_id
            ).values(
                status=PlanStatus.ARCHIVED,
                deleted_by=current_user.id,
                deleted_at=datetime.now()
            )

            result = await db.execute(update_stmt)
            logger.info(f"方案 {plan_id} UPDATE 影响行数: {result.rowcount}")

            if result.rowcount == 0:
                logger.warning(f"方案 {plan_id} 更新失败")
                results["failed"].append({"id": plan_id, "reason": "更新失败"})
                continue

            await db.commit()

            results["success"].append({
                "id": plan_id,
                "name": existing_plan.plan_name
            })
            logger.info(f"用户 {current_user.username} 批量删除方案 {plan_id} ({existing_plan.plan_name}) 到回收站")

        except Exception as e:
            logger.error(f"批量删除方案 {plan_id} 失败: {str(e)}")
            results["failed"].append({"id": plan_id, "reason": str(e)})

    return {
        "message": f"成功删除 {len(results['success'])} 个方案",
        "results": results
    }


@router.post("/{plan_id}/move-to-recycle-bin", status_code=status.HTTP_200_OK)
async def move_to_recycle_bin(
    plan_id: int,
    confirmed: bool = Query(False, description="已发布方案需要确认删除"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """移动装箱方案到回收站"""
    # 先获取方案检查权限
    existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
    if not existing_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing plan not found"
        )
    
    # 检查权限
    if not check_plan_permission(existing_plan, current_user, "delete"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限删除此装箱方案"
        )
    
    # 检查是否为已发布的方案，需要双重确认
    if existing_plan.status.value == "published" and not confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="删除已发布的装箱方案需要确认。请在请求中添加 confirmed=true 参数。"
        )
    
    # 移动到回收站（这里暂时使用逻辑删除，设置状态为archived）
    try:
        from app.models.packing_plan import PackingPlan, PlanStatus
        from app.utils.logger import logger
        
        logger.info(f"开始移动装箱方案 {plan_id} 到回收站")
        
        # 更新状态为归档（作为回收站状态）
        logger.info(f"将方案状态更新为: {PlanStatus.ARCHIVED} ({PlanStatus.ARCHIVED.value})")
        
        update_stmt = update(PackingPlan).where(
            PackingPlan.id == plan_id
        ).values(
            status=PlanStatus.ARCHIVED,
            deleted_by=current_user.id,
            deleted_at=datetime.utcnow()
        )
        
        result = await db.execute(update_stmt)
        logger.info(f"更新影响行数: {result.rowcount}")
        
        if result.rowcount == 0:
            logger.warning(f"装箱方案 {plan_id} 更新失败，没有行被影响")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="更新失败，可能方案不存在或状态不正确"
            )
        
        await db.commit()
        logger.info(f"装箱方案 {plan_id} 已成功移动到回收站")
        
        # 验证更新是否成功
        verification_query = select(PackingPlan).where(PackingPlan.id == plan_id)
        verification_result = await db.execute(verification_query)
        updated_plan = verification_result.scalar_one_or_none()
        
        if updated_plan:
            logger.info(f"验证：方案 {plan_id} 当前状态为 {updated_plan.status.value}")
        else:
            logger.error(f"验证失败：找不到方案 {plan_id}")
        
        return {"message": "装箱方案已移动到回收站", "plan_id": plan_id}
        
    except Exception as e:
        logger.error(f"移动装箱方案 {plan_id} 到回收站失败: {str(e)}")
        logger.error(f"错误类型: {type(e).__name__}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"移动到回收站失败: {str(e)}"
        )

@router.post("/{plan_id}/restore")
async def restore_from_recycle_bin(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """从回收站恢复装箱方案"""
    try:
        from app.models.packing_plan import PackingPlan, PlanStatus
        from app.utils.logger import logger
        
        logger.info(f"开始恢复装箱方案 {plan_id}")
        
        # 检查方案是否在回收站中
        existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
        if not existing_plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="装箱方案不存在"
            )
        
        if existing_plan.status != PlanStatus.ARCHIVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="装箱方案不在回收站中"
            )
        
        # 检查权限
        if not check_plan_permission(existing_plan, current_user, "edit"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="没有权限恢复此装箱方案"
            )
        
        # 恢复为草稿状态，清空删除跟踪字段
        update_stmt = update(PackingPlan).where(
            PackingPlan.id == plan_id
        ).values(
            status=PlanStatus.DRAFT,
            deleted_by=None,
            deleted_at=None
        )
        
        result = await db.execute(update_stmt)
        await db.commit()
        
        logger.info(f"装箱方案 {plan_id} 已成功从回收站恢复")
        
        return {"message": "装箱方案已从回收站恢复", "plan_id": plan_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"恢复装箱方案 {plan_id} 失败: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"恢复失败: {str(e)}"
        )

@router.delete("/{plan_id}/permanent")
async def permanently_delete_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """彻底删除装箱方案"""
    try:
        from app.models.packing_plan import PackingPlan, PlanStatus
        from app.models.user import UserRole
        from app.utils.logger import logger

        logger.info(f"开始彻底删除装箱方案 {plan_id}")
        logger.info(f"用户信息: {current_user.username} (角色: {current_user.role})")

        # 检查方案是否在回收站中
        existing_plan = await PackingPlanService.get_packing_plan(db, plan_id)
        if not existing_plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="装箱方案不存在"
            )

        logger.info(f"方案状态: {existing_plan.status}")
        if existing_plan.status != PlanStatus.ARCHIVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能彻底删除回收站中的方案"
            )

        # 检查权限（只有管理员可以彻底删除）- 修复Enum比较
        is_admin = False
        if hasattr(current_user.role, 'value'):
            is_admin = current_user.role == UserRole.ADMIN or current_user.role.value == "admin"
        else:
            is_admin = current_user.role == "admin"

        logger.info(f"权限检查: 是否为管理员 = {is_admin}")

        if not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="只有管理员可以彻底删除装箱方案"
            )

        # 彻底删除
        logger.info(f"开始执行彻底删除操作")
        success = await PackingPlanService.delete_packing_plan(db, plan_id)
        if not success:
            logger.error(f"PackingPlanService.delete_packing_plan 返回 False")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="删除失败，方案不存在"
            )

        logger.info(f"装箱方案 {plan_id} 已彻底删除")

        return {"message": "装箱方案已彻底删除", "plan_id": plan_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"彻底删除装箱方案 {plan_id} 失败: {str(e)}")
        logger.error(f"错误类型: {type(e).__name__}")
        import traceback
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"彻底删除失败: {str(e)}"
        )

@router.post("/{plan_id}/clone", response_model=PackingPlanCloneResponse)
async def clone_packing_plan(
    plan_id: int,
    clone_request: PackingPlanCloneRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clone a packing plan with all containers and materials"""
    from app.utils.logger import logger

    try:
        logger.info(f"Clone request: user={current_user.username}, source_plan={plan_id}")

        # Check if user has permission to create plans
        # (already authenticated by get_current_user dependency)

        result = await PackingPlanService.clone_packing_plan(
            db=db,
            source_plan_id=plan_id,
            new_plan_name=clone_request.new_plan_name,
            target_project_id=clone_request.target_project_id,
            current_user=current_user
        )

        logger.info(f"Clone successful: new_plan_id={result['id']}")

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Clone endpoint error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Clone operation failed: {str(e)}"
        )