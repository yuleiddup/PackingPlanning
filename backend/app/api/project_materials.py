"""
项目物料对比和导出 API 端点
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from urllib.parse import quote

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.project_material import (
    ProjectMaterialComparisonResponse,
    ApplyMaterialSyncRequest,
    ApplyMaterialSyncResponse,
    CopyMaterialsRequest,
    CopyMaterialsResponse
)
from app.services.project_material_service import ProjectMaterialService

router = APIRouter()


# ==================== 项目物料对比 ====================

@router.get("/compare", response_model=ProjectMaterialComparisonResponse)
async def compare_project_materials(
    source_id: int,
    target_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    对比两个项目的物料差异

    - **source_id**: 源项目ID（作为基准）
    - **target_id**: 目标项目ID（将被调整）

    返回差异类型说明:
    - **removed**: 仅在源项目存在（可选择添加到目标项目）
    - **added**: 仅在目标项目存在（可选择从目标项目删除）
    - **modified**: 两边都有但属性不同（可选择同步属性）
    - **identical**: 两边完全相同
    """
    if source_id == target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能对比相同的项目"
        )

    return await ProjectMaterialService.compare_projects(db, source_id, target_id)


@router.post("/apply-sync", response_model=ApplyMaterialSyncResponse)
async def apply_material_sync(
    request: ApplyMaterialSyncRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    应用物料同步决策到目标项目

    决策类型说明:
    - **use_source** + removed: 将源项目的物料添加到目标项目
    - **use_source** + added: 从目标项目删除该物料
    - **use_source** / **use_source_qty** + modified: 使用源项目的数量更新目标
    - **custom_qty** + modified: 使用自定义数量更新目标
    - **skip**: 不做任何操作
    """
    if request.source_project_id == request.target_project_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="源项目和目标项目不能相同"
        )

    return await ProjectMaterialService.apply_sync(db, request, current_user.id)


# ==================== 物料导出 ====================

@router.get("/export/{project_id}")
async def export_project_materials(
    project_id: int,
    format: str = "xlsx",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出指定项目的所有物料为Excel文件

    - **project_id**: 项目ID
    - **format**: 导出格式，支持 xlsx（默认）或 xls
    """
    if format not in ["xlsx", "xls"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不支持的导出格式，请使用 xlsx 或 xls"
        )

    file_content, filename = await ProjectMaterialService.export_materials(
        db, project_id, format
    )

    media_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if format == "xlsx"
        else "application/vnd.ms-excel"
    )

    # 使用 RFC 5987 编码处理中文文件名
    encoded_filename = quote(filename)

    return StreamingResponse(
        file_content,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
        }
    )


@router.get("/export")
async def export_all_materials(
    project_id: Optional[int] = None,
    format: str = "xlsx",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出物料（可选按项目筛选）

    - **project_id**: 可选，项目ID。不传则导出所有物料
    - **format**: 导出格式，支持 xlsx（默认）或 xls
    """
    if format not in ["xlsx", "xls"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不支持的导出格式，请使用 xlsx 或 xls"
        )

    file_content, filename = await ProjectMaterialService.export_materials(
        db, project_id, format
    )

    media_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if format == "xlsx"
        else "application/vnd.ms-excel"
    )

    # 使用 RFC 5987 编码处理中文文件名
    encoded_filename = quote(filename)

    return StreamingResponse(
        file_content,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
        }
    )


# ==================== 物料复制 ====================

@router.post("/copy", response_model=CopyMaterialsResponse)
async def copy_project_materials(
    request: CopyMaterialsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    将源项目的所有物料复制到目标项目

    - **source_project_id**: 源项目ID（复制来源）
    - **target_project_id**: 目标项目ID（复制目标）
    - **overwrite_existing**: 是否覆盖目标项目中已存在的同名物料（默认 false）

    用于不同项目使用相同物料的情况
    """
    return await ProjectMaterialService.copy_materials(
        db,
        request.source_project_id,
        request.target_project_id,
        request.overwrite_existing
    )
