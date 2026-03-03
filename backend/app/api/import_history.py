"""
导入历史 API 端点
提供导入历史记录的 RESTful API
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime
import math

from app.core.database import get_db
from app.services.import_history_service import ImportHistoryService
from app.schemas.import_history import (
    ImportHistoryCreate,
    ImportHistoryUpdate,
    ImportHistoryResponse,
    ImportHistoryDetailResponse,
    ImportHistoryListResponse,
    ImportHistoryQuery,
    ImportStatistics,
    UserImportStatistics,
    ProjectImportStatistics,
    ImportProgressUpdate,
    BatchDeleteImportHistory,
    BatchDeleteResponse,
    ImportErrorSummary,
    ImportErrorDetail
)
from app.models.import_history import ImportStatus

router = APIRouter()


# ==================== 基础 CRUD 端点 ====================

@router.post("", response_model=ImportHistoryResponse, status_code=201)
async def create_import_history(
    data: ImportHistoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建导入历史记录

    用于在开始导入操作时创建记录，记录导入的元数据
    """
    service = ImportHistoryService(db)
    import_history = await service.create(data)

    return ImportHistoryResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing
    )


@router.get("/{import_id}", response_model=ImportHistoryDetailResponse)
async def get_import_history(
    import_id: int = Path(..., description="导入历史ID"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取导入历史详情

    返回完整的导入历史信息，包括错误详情和数据预览
    """
    service = ImportHistoryService(db)
    import_history = await service.get_with_relations(import_id)

    if not import_history:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")

    return ImportHistoryDetailResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing,
        error_details=import_history.error_details,
        import_data_preview=import_history.import_data_preview,
        import_config=import_history.import_config
    )


@router.put("/{import_id}", response_model=ImportHistoryResponse)
async def update_import_history(
    import_id: int,
    data: ImportHistoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新导入历史记录

    用于更新导入进度、结果统计等信息
    """
    service = ImportHistoryService(db)
    import_history = await service.update(import_id, data)

    if not import_history:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")

    return ImportHistoryResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing
    )


@router.delete("/{import_id}", status_code=204)
async def delete_import_history(
    import_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除导入历史记录
    """
    service = ImportHistoryService(db)
    success = await service.delete(import_id)

    if not success:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")


# ==================== 查询端点 ====================

@router.get("", response_model=ImportHistoryListResponse)
async def list_import_histories(
    user_id: Optional[int] = Query(None, description="用户ID"),
    project_id: Optional[int] = Query(None, description="项目ID"),
    packing_plan_id: Optional[int] = Query(None, description="装箱方案ID"),
    import_type: Optional[str] = Query(None, description="导入类型"),
    status: Optional[str] = Query(None, description="状态"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    filename_keyword: Optional[str] = Query(None, max_length=100, description="文件名关键字"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    sort_by: str = Query("created_at", description="排序字段"),
    sort_order: str = Query("desc", description="排序方向"),
    db: AsyncSession = Depends(get_db)
):
    """
    查询导入历史列表

    支持多条件筛选、分页和排序
    """
    # 构建查询对象
    query = ImportHistoryQuery(
        user_id=user_id,
        project_id=project_id,
        packing_plan_id=packing_plan_id,
        import_type=import_type,
        status=status,
        start_date=start_date,
        end_date=end_date,
        filename_keyword=filename_keyword,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order
    )

    service = ImportHistoryService(db)
    items, total = await service.list_with_filters(query)

    # 转换为响应模型
    response_items = [
        ImportHistoryResponse(
            **item.to_dict(),
            success_rate=item.success_rate,
            is_completed=item.is_completed,
            is_processing=item.is_processing
        )
        for item in items
    ]

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return ImportHistoryListResponse(
        items=response_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/recent", response_model=List[ImportHistoryResponse])
async def get_recent_imports(
    user_id: Optional[int] = Query(None, description="用户ID"),
    limit: int = Query(10, ge=1, le=50, description="数量限制"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取最近的导入记录
    """
    service = ImportHistoryService(db)
    items = await service.get_recent_imports(user_id=user_id, limit=limit)

    return [
        ImportHistoryResponse(
            **item.to_dict(),
            success_rate=item.success_rate,
            is_completed=item.is_completed,
            is_processing=item.is_processing
        )
        for item in items
    ]


# ==================== 进度管理端点 ====================

@router.post("/{import_id}/start", response_model=ImportHistoryResponse)
async def start_import(
    import_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    开始导入（更新状态为processing）
    """
    service = ImportHistoryService(db)
    import_history = await service.start_import(import_id)

    if not import_history:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")

    return ImportHistoryResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing
    )


@router.post("/{import_id}/progress", response_model=ImportHistoryResponse)
async def update_progress(
    import_id: int,
    progress: ImportProgressUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新导入进度
    """
    service = ImportHistoryService(db)
    import_history = await service.update_progress(
        import_id=progress.import_history_id,
        percentage=progress.progress_percentage,
        message=progress.progress_message
    )

    if not import_history:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")

    return ImportHistoryResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing
    )


@router.post("/{import_id}/complete", response_model=ImportHistoryResponse)
async def complete_import(
    import_id: int,
    success: bool = Query(..., description="是否成功"),
    db: AsyncSession = Depends(get_db)
):
    """
    完成导入（更新状态为completed/failed）
    """
    service = ImportHistoryService(db)
    import_history = await service.complete_import(
        import_id=import_id,
        success=success
    )

    if not import_history:
        raise HTTPException(status_code=404, detail=f"导入历史记录不存在: ID={import_id}")

    return ImportHistoryResponse(
        **import_history.to_dict(),
        success_rate=import_history.success_rate,
        is_completed=import_history.is_completed,
        is_processing=import_history.is_processing
    )


# ==================== 统计分析端点 ====================

@router.get("/statistics/overall", response_model=ImportStatistics)
async def get_overall_statistics(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取总体导入统计

    返回指定时间范围内的导入统计信息
    """
    service = ImportHistoryService(db)
    return await service.get_statistics(start_date=start_date, end_date=end_date)


@router.get("/statistics/by-user", response_model=List[UserImportStatistics])
async def get_user_statistics(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户导入统计

    返回各用户的导入统计信息
    """
    service = ImportHistoryService(db)
    return await service.get_user_statistics(start_date=start_date, limit=limit)


@router.get("/statistics/by-project", response_model=List[ProjectImportStatistics])
async def get_project_statistics(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取项目导入统计

    返回各项目的导入统计信息
    """
    service = ImportHistoryService(db)
    return await service.get_project_statistics(start_date=start_date, limit=limit)


# ==================== 批量操作端点 ====================

@router.post("/batch-delete", response_model=BatchDeleteResponse)
async def batch_delete_import_histories(
    data: BatchDeleteImportHistory,
    db: AsyncSession = Depends(get_db)
):
    """
    批量删除导入历史记录
    """
    service = ImportHistoryService(db)
    deleted_count, failed_ids = await service.batch_delete(data.ids)

    return BatchDeleteResponse(
        success=len(failed_ids) == 0,
        deleted_count=deleted_count,
        failed_ids=failed_ids,
        error_message=f"部分记录删除失败" if failed_ids else None
    )


@router.post("/cleanup-old", response_model=dict)
async def cleanup_old_records(
    days: int = Query(90, ge=7, le=365, description="保留天数"),
    db: AsyncSession = Depends(get_db)
):
    """
    清理旧的导入历史记录

    删除指定天数之前的已完成或失败的导入记录
    """
    service = ImportHistoryService(db)
    deleted_count = await service.cleanup_old_records(days=days)

    return {
        "success": True,
        "deleted_count": deleted_count,
        "message": f"成功清理 {deleted_count} 条记录（{days}天前）"
    }


# ==================== 健康检查端点 ====================

@router.get("/health", response_model=dict)
async def health_check():
    """
    健康检查端点

    返回服务状态
    """
    return {
        "status": "healthy",
        "service": "import_history",
        "timestamp": datetime.now().isoformat()
    }
