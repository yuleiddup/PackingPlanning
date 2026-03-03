"""
Draft Changes API - 草稿变更记录接口
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User, UserRole
from app.models.draft_change import DraftChangeType
from app.schemas.draft_change import (
    DraftChangeQuery,
    DraftChangeListResponse,
    DraftChangeResponse,
    ChangelogResponse
)
from app.services.draft_change_service import DraftChangeService

router = APIRouter(prefix="/draft-changes", tags=["draft-changes"])


@router.get("/{plan_id}", response_model=DraftChangeListResponse)
async def get_draft_changes(
    plan_id: int,
    change_type: Optional[DraftChangeType] = Query(None, description="变更类型筛选"),
    entity_type: Optional[str] = Query(None, description="实体类型筛选 (material, container, assignment)"),
    operation: Optional[str] = Query(None, description="操作类型筛选 (created, updated, deleted, moved)"),
    start_date: Optional[datetime] = Query(None, description="开始时间"),
    end_date: Optional[datetime] = Query(None, description="结束时间"),
    is_archived: Optional[int] = Query(None, description="是否已归档: 0-未归档, 1-已归档"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询草稿方案的变更历史

    - **plan_id**: 装箱方案ID
    - **change_type**: 可选，筛选变更类型（完整格式如 material_created）
    - **entity_type**: 可选，筛选实体类型 (material, assignment, container)
    - **operation**: 可选，筛选操作类型 (created, updated, deleted, moved)
    - **start_date**: 可选，开始时间
    - **end_date**: 可选，结束时间
    - **is_archived**: 可选，是否已归档
    - **page**: 页码，默认1
    - **page_size**: 每页数量，默认50，最大200
    """
    query = DraftChangeQuery(
        plan_id=plan_id,
        change_type=change_type,
        entity_type=entity_type,
        operation=operation,
        start_date=start_date,
        end_date=end_date,
        is_archived=is_archived,
        page=page,
        page_size=page_size
    )

    service = DraftChangeService(db)
    return await service.get_changes(query)


@router.get("/{plan_id}/changelog", response_model=ChangelogResponse)
async def get_changelog_preview(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    生成并预览方案的 Changelog 摘要

    用于在发布前查看将要生成的变更汇总

    - **plan_id**: 装箱方案ID
    """
    service = DraftChangeService(db)
    return await service.generate_changelog(plan_id)


@router.get("/detail/{change_id}", response_model=DraftChangeResponse)
async def get_change_detail(
    change_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取单个变更记录的详细信息

    返回完整的 old_data 和 new_data，用于前后对比

    - **change_id**: 变更记录ID
    """
    service = DraftChangeService(db)
    change = await service.get_change_by_id(change_id)

    if not change:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Change record {change_id} not found"
        )

    # 构建响应，添加用户名
    change_dict = {
        'id': change.id,
        'plan_id': change.plan_id,
        'change_type': change.change_type,
        'entity_type': change.entity_type,
        'entity_id': change.entity_id,
        'old_data': change.old_data,
        'new_data': change.new_data,
        'description': change.description,
        'created_by': change.created_by,
        'created_by_name': change.creator.username if change.creator else None,
        'created_at': change.created_at,
        'is_archived': change.is_archived
    }

    return change_dict


@router.post("/{plan_id}/archive")
async def archive_draft_changes(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    归档方案的草稿变更记录

    通常在方案发布后调用，将变更记录标记为已归档

    - **plan_id**: 装箱方案ID
    """
    service = DraftChangeService(db)
    count = await service.archive_changes(plan_id)

    return {
        "message": f"Successfully archived {count} changes",
        "plan_id": plan_id,
        "archived_count": count
    }


@router.delete("/{plan_id}")
async def delete_all_draft_changes(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除指定方案的所有变更历史记录

    注意：此操作不可撤销，请谨慎使用
    权限：只有管理员（ADMIN）可以执行此操作

    - **plan_id**: 装箱方案ID
    """
    # 权限检查：只有管理员可以清空变更历史
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can delete change history"
        )

    service = DraftChangeService(db)
    count = await service.delete_all_changes(plan_id)

    return {
        "message": f"Successfully deleted {count} change records",
        "plan_id": plan_id,
        "deleted_count": count
    }
