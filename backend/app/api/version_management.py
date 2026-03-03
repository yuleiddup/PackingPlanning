from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.version_change import VersionChange, PlanVersionHistory, ChangeType
from app.models.packing_plan import PackingPlan
from app.schemas.version_management import (
    VersionChangeCreate, VersionChangeResponse,
    PlanVersionHistoryCreate, PlanVersionHistoryResponse,
    UpgradeRequest
)
from app.utils.logger import logger

router = APIRouter()

@router.post("/plans/{plan_id}/upgrade", response_model=dict)
async def upgrade_plan_version(
    plan_id: int,
    upgrade_request: UpgradeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """升级装箱方案版本"""
    try:
        # 获取当前方案
        plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
        result = await db.execute(plan_query)
        current_plan = result.scalar_one_or_none()
        
        if not current_plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Packing plan not found"
            )
        
        # 检查权限
        if current_plan.created_by != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied"
            )
        
        old_version = current_plan.version or 1
        new_version = old_version + 1
        
        # 记录版本历史
        version_history = PlanVersionHistory(
            plan_id=plan_id,
            version=new_version,
            upgrade_reason=upgrade_request.reason,
            upgrade_summary=upgrade_request.summary,
            created_by=current_user.id
        )
        db.add(version_history)
        
        # 更新方案版本和状态
        current_plan.version = new_version
        current_plan.status = 'draft'  # 升版后重置为草稿状态
        
        # 记录变更详情（从升版请求中解析）
        for change in upgrade_request.changes:
            version_change = VersionChange(
                plan_id=plan_id,
                from_version=old_version,
                to_version=new_version,
                change_type=ChangeType(change.change_type),
                material_id=change.material_id,
                container_id=change.container_id,
                old_container_code=change.old_container_code,
                new_container_code=change.new_container_code,
                old_quantity=change.old_quantity,
                new_quantity=change.new_quantity,
                description=change.description,
                remark=change.remark,
                created_by=current_user.id
            )
            db.add(version_change)
        
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 升级方案版本: 方案ID {plan_id}, {old_version} -> {new_version}")
        
        return {
            "message": "Plan version upgraded successfully",
            "old_version": old_version,
            "new_version": new_version,
            "plan_id": plan_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"升级方案版本失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upgrade plan version: {str(e)}"
        )

@router.get("/plans/{plan_id}/version-history", response_model=List[PlanVersionHistoryResponse])
async def get_plan_version_history(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取装箱方案版本历史"""
    try:
        query = select(PlanVersionHistory).where(
            PlanVersionHistory.plan_id == plan_id
        ).order_by(PlanVersionHistory.version.desc())
        
        result = await db.execute(query)
        history = result.scalars().all()
        
        return history
        
    except Exception as e:
        logger.error(f"获取版本历史失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get version history: {str(e)}"
        )

@router.get("/plans/{plan_id}/version-changes", response_model=List[VersionChangeResponse])
async def get_plan_version_changes(
    plan_id: int,
    from_version: int = None,
    to_version: int = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取装箱方案版本变更记录"""
    try:
        query = select(VersionChange).where(VersionChange.plan_id == plan_id)
        
        if from_version is not None:
            query = query.where(VersionChange.from_version == from_version)
        if to_version is not None:
            query = query.where(VersionChange.to_version == to_version)
        
        query = query.order_by(VersionChange.created_at.desc())
        
        result = await db.execute(query)
        changes = result.scalars().all()
        
        return changes
        
    except Exception as e:
        logger.error(f"获取版本变更记录失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get version changes: {str(e)}"
        )

@router.get("/plans/{plan_id}/export-with-changes")
async def get_export_data_with_changes(
    plan_id: int,
    export_type: str = "packing",  # packing 或 container
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取包含升版变更信息的导出数据"""
    try:
        from sqlalchemy import text
        
        if export_type == "packing":
            # 装箱清单 - 包含变更信息
            query = text("""
            SELECT 
                COALESCE(p.project_code, '未知项目') as project_code,
                COALESCE(pp.plan_name, '未命名方案') as plan_name,
                COALESCE(c.container_name, c.container_code) as container_name,
                COALESCE(c.container_code, '未知箱号') as container_code,
                COALESCE(m.part_drawing, m.material_code, '未知零件') as part_drawing,
                COALESCE(m.component_drawing, '') as component_drawing,
                COALESCE(m.description, '') as description,
                COALESCE(ma.packed_quantity, 0) as packed_quantity,
                COALESCE(m.unit, '') as unit,
                COALESCE(m.weight, 0) as weight,
                COALESCE(m.dimensions, '') as dimensions,
                COALESCE(ma.remark, '') as original_remark,
                -- 升版变更信息
                vc.change_type,
                vc.old_container_code,
                vc.new_container_code,
                vc.description as change_description,
                vc.remark as version_remark,
                CASE 
                    WHEN vc.change_type = 'material_deleted' THEN 1
                    ELSE 0
                END as is_deleted
            FROM material_assignments ma
            JOIN materials m ON ma.material_id = m.id
            JOIN containers c ON ma.container_id = c.id
            JOIN packing_plans pp ON ma.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN version_changes vc ON vc.plan_id = pp.id 
                AND vc.material_id = m.id 
                AND vc.to_version = pp.version
            WHERE ma.plan_id = :plan_id
            
            UNION ALL
            
            -- 已删除的物料（仅在变更记录中存在）
            SELECT 
                COALESCE(p.project_code, '未知项目') as project_code,
                COALESCE(pp.plan_name, '未命名方案') as plan_name,
                COALESCE(vc.old_container_code, '已删除') as container_name,
                COALESCE(vc.old_container_code, '已删除') as container_code,
                COALESCE(m.part_drawing, m.material_code, '未知零件') as part_drawing,
                COALESCE(m.component_drawing, '') as component_drawing,
                COALESCE(m.description, '') as description,
                COALESCE(vc.old_quantity, 0) as packed_quantity,
                COALESCE(m.unit, '') as unit,
                COALESCE(m.weight, 0) as weight,
                COALESCE(m.dimensions, '') as dimensions,
                '' as original_remark,
                vc.change_type,
                vc.old_container_code,
                vc.new_container_code,
                vc.description as change_description,
                vc.remark as version_remark,
                1 as is_deleted
            FROM version_changes vc
            JOIN packing_plans pp ON vc.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN materials m ON vc.material_id = m.id
            WHERE vc.plan_id = :plan_id 
                AND vc.change_type = 'material_deleted'
                AND vc.to_version = pp.version
                AND NOT EXISTS (
                    SELECT 1 FROM material_assignments ma2 
                    WHERE ma2.material_id = vc.material_id 
                    AND ma2.plan_id = :plan_id
                )
            
            ORDER BY container_code, part_drawing
            """)
        else:
            # 箱件清单 - 包含变更信息
            query = text("""
            SELECT 
                COALESCE(c.container_code, '未知箱号') as container_code,
                COALESCE(c.container_name, c.container_code) as container_name,
                COALESCE(c.packaging_method, '') as packaging_method,
                CASE 
                    WHEN c.length IS NOT NULL AND c.width IS NOT NULL AND c.height IS NOT NULL 
                    THEN CONCAT(c.length, '×', c.width, '×', c.height)
                    ELSE ''
                END as dimensions,
                COALESCE(c.gross_weight, 0) as gross_weight,
                COALESCE(c.net_weight, 0) as net_weight,
                COUNT(ma.id) as material_count,
                COALESCE(SUM(ma.packed_quantity), 0) as total_quantity,
                COALESCE(SUM(COALESCE(m.weight, 0) * COALESCE(ma.packed_quantity, 0)), 0) as total_weight,
                COALESCE(c.notes, '') as original_notes,
                -- 升版变更信息
                vc.change_type,
                vc.description as change_description,
                vc.remark as version_remark,
                CASE 
                    WHEN vc.change_type = 'container_deleted' THEN 1
                    ELSE 0
                END as is_deleted
            FROM containers c
            LEFT JOIN material_assignments ma ON c.id = ma.container_id
            LEFT JOIN materials m ON ma.material_id = m.id
            LEFT JOIN version_changes vc ON vc.plan_id = c.plan_id 
                AND vc.container_id = c.id 
                AND vc.to_version = (SELECT version FROM packing_plans WHERE id = c.plan_id)
            WHERE c.plan_id = :plan_id
            GROUP BY c.id, c.container_code, c.container_name, c.packaging_method, 
                     c.length, c.width, c.height, c.gross_weight, c.net_weight, 
                     c.notes, vc.change_type, vc.description, vc.remark
            
            UNION ALL
            
            -- 已删除的箱件
            SELECT 
                COALESCE(vc.old_container_code, '已删除') as container_code,
                COALESCE(vc.old_container_code, '已删除') as container_name,
                '' as packaging_method,
                '' as dimensions,
                0 as gross_weight,
                0 as net_weight,
                0 as material_count,
                0 as total_quantity,
                0 as total_weight,
                '' as original_notes,
                vc.change_type,
                vc.description as change_description,
                vc.remark as version_remark,
                1 as is_deleted
            FROM version_changes vc
            WHERE vc.plan_id = :plan_id 
                AND vc.change_type = 'container_deleted'
                AND vc.to_version = (SELECT version FROM packing_plans WHERE id = :plan_id)
                AND NOT EXISTS (
                    SELECT 1 FROM containers c2 
                    WHERE c2.id = vc.container_id 
                    AND c2.plan_id = :plan_id
                )
            
            ORDER BY container_code
            """)
        
        result = await db.execute(query, {"plan_id": plan_id})
        data = result.fetchall()
        
        # 转换为字典列表
        columns = result.keys()
        export_data = [dict(zip(columns, row)) for row in data]
        
        return {
            "data": export_data,
            "columns": list(columns)
        }
        
    except Exception as e:
        logger.error(f"获取导出数据失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get export data: {str(e)}"
        )