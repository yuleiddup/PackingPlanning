from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import logging

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.packing_plan import PackingPlan, PlanStatus
from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
from app.schemas.packing_plan import PackingPlanResponse

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/{plan_id}/versions")
async def get_plan_versions(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取装箱方案的所有版本历史"""
    # 检查方案是否存在
    plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
    plan_result = await db.execute(plan_query)
    plan = plan_result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="装箱方案不存在"
        )
    
    # 获取所有版本
    versions_query = select(PackingPlanVersion).where(
        PackingPlanVersion.plan_id == plan_id
    ).order_by(PackingPlanVersion.version.desc())
    
    versions_result = await db.execute(versions_query)
    versions = versions_result.scalars().all()
    
    versions_data = []
    for version in versions:
        # 对于当前版本，使用方案的 updated_at；对于历史版本，使用版本的 created_at
        if version.version == plan.version:
            updated_at = plan.updated_at.isoformat() if plan.updated_at else None
        else:
            updated_at = version.created_at.isoformat() if version.created_at else None

        versions_data.append({
            "id": version.id,
            "version": version.version,
            "status": version.status.value,
            "upgrade_remark": version.upgrade_remark,
            "created_at": version.created_at.isoformat() if version.created_at else None,
            "updated_at": updated_at,
            "created_by": version.created_by,
            "is_current": version.version == plan.version
        })
    
    return {
        "plan_id": plan_id,
        "plan_name": plan.plan_name,
        "current_version": plan.version,
        "versions": versions_data
    }

@router.post("/{plan_id}/upgrade")
async def upgrade_plan_version(
    plan_id: int,
    upgrade_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """升级装箱方案版本"""
    # 检查权限
    from app.api.packing_plans import check_plan_permission
    
    plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
    plan_result = await db.execute(plan_query)
    plan = plan_result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="装箱方案不存在"
        )
    
    # 检查权限
    if not check_plan_permission(plan, current_user, "upgrade"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限升级此装箱方案"
        )
    
    # 检查是否已发布
    logger.info(f"方案当前状态: {plan.status} (期望: {PlanStatus.PUBLISHED})")
    if plan.status != PlanStatus.PUBLISHED:
        logger.warning(f"方案状态不符合升版要求: {plan.status}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有已发布的方案才能升版，当前状态: {plan.status.value if plan.status else 'None'}"
        )
    
    # 计算新版本号
    current_version = plan.version or "00"
    try:
        version_num = int(current_version)
        new_version = f"{version_num + 1:02d}"
    except (ValueError, TypeError):
        new_version = "01"
    
    # 创建当前版本的快照（如果还没有）
    current_version_query = select(PackingPlanVersion).where(
        PackingPlanVersion.plan_id == plan_id,
        PackingPlanVersion.version == current_version
    )
    current_version_result = await db.execute(current_version_query)
    current_version_record = current_version_result.scalar_one_or_none()
    
    if not current_version_record:
        # 创建当前版本的快照
        current_snapshot = await create_plan_snapshot(db, plan_id)
        current_version_record = PackingPlanVersion(
            plan_id=plan_id,
            version=current_version,
            status=VersionStatus.PUBLISHED,
            snapshot_data=current_snapshot,
            created_by=plan.created_by
        )
        db.add(current_version_record)
    
    # 更新方案到新版本（草稿状态）
    plan.version = new_version
    plan.status = PlanStatus.DRAFT  # 新版本为草稿状态
    
    # 创建新版本记录
    new_version_record = PackingPlanVersion(
        plan_id=plan_id,
        version=new_version,
        status=VersionStatus.DRAFT,
        upgrade_remark=upgrade_data.get("remark", ""),
        created_by=current_user.id
    )
    db.add(new_version_record)
    
    await db.commit()
    
    return {
        "message": "版本升级成功",
        "plan_id": plan_id,
        "old_version": current_version,
        "new_version": new_version,
        "remark": upgrade_data.get("remark", "")
    }

async def create_plan_snapshot(db: AsyncSession, plan_id: int):
    """创建装箱方案的快照数据"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"开始创建方案快照: plan_id={plan_id}")
        
        # 获取容器和物料分配数据
        from app.models.container import Container
        from app.models.material_assignment import MaterialAssignment
        
        # 获取容器数据
        containers_query = select(Container).where(Container.plan_id == plan_id)
        containers_result = await db.execute(containers_query)
        containers = containers_result.scalars().all()
        logger.info(f"找到 {len(containers)} 个容器")
        
        # 获取物料分配数据
        materials_query = select(MaterialAssignment).where(MaterialAssignment.plan_id == plan_id)
        materials_result = await db.execute(materials_query)
        materials = materials_result.scalars().all()
        logger.info(f"找到 {len(materials)} 个物料分配")
    except Exception as e:
        logger.error(f"获取快照数据失败: {str(e)}")
        raise
    
    def safe_float(value):
        """安全的float转换"""
        try:
            return float(value) if value is not None else None
        except (ValueError, TypeError):
            logger.warning(f"无法转换为float: {value}")
            return None
    
    try:
        snapshot = {
            "containers": [
                {
                    "id": c.id,
                    "container_code": c.container_code,
                    "container_type": getattr(c, 'container_type', None),
                    "max_weight": safe_float(getattr(c, 'max_weight', None)),
                    "max_volume": safe_float(getattr(c, 'max_volume', None)),
                    "current_weight": safe_float(getattr(c, 'current_weight', None)),
                    "current_volume": safe_float(getattr(c, 'current_volume', None)),
                } for c in containers
            ],
            "materials": [
                {
                    "id": m.id,
                    "material_id": m.material_id,
                    "container_id": m.container_id,
                    "assigned_quantity": safe_float(getattr(m, 'assigned_quantity', None)),
                } for m in materials
            ]
        }
        
        logger.info(f"快照创建成功，包含 {len(snapshot['containers'])} 个容器和 {len(snapshot['materials'])} 个物料")
        return snapshot
        
    except Exception as e:
        logger.error(f"创建快照失败: {str(e)}")
        raise

@router.get("/{plan_id}/versions/{version}/snapshot")
async def get_version_snapshot(
    plan_id: int,
    version: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取特定版本的快照数据"""
    version_query = select(PackingPlanVersion).where(
        PackingPlanVersion.plan_id == plan_id,
        PackingPlanVersion.version == version
    )
    version_result = await db.execute(version_query)
    version_record = version_result.scalar_one_or_none()
    
    if not version_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="版本不存在"
        )
    
    return {
        "plan_id": plan_id,
        "version": version,
        "status": version_record.status.value,
        "snapshot_data": version_record.snapshot_data,
        "upgrade_remark": version_record.upgrade_remark,
        "created_at": version_record.created_at.isoformat() if version_record.created_at else None
    }