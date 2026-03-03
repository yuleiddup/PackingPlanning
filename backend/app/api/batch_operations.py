"""
批量操作API端点
提供高性能的批量数据库操作接口
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.batch_operations import (
    BatchMaterialCreate,
    BatchContainerCreate,
    BatchMaterialAssignmentCreate,
    BatchUpdate,
    BatchDelete,
    BatchUpsert,
    BatchOperationResponse,
    BatchOperationError
)
from app.services.batch_service import BatchService
from app.utils.batch_utils import BatchOperationResult

router = APIRouter()


def convert_batch_result(result: BatchOperationResult) -> BatchOperationResponse:
    """将BatchOperationResult转换为API响应格式"""
    errors = [
        BatchOperationError(
            index=err['index'],
            data=err.get('data'),
            message=err['message']
        )
        for err in result.errors
    ]

    return BatchOperationResponse(
        success=result.success,
        created_count=result.created_count,
        updated_count=result.updated_count,
        deleted_count=result.deleted_count,
        created_ids=result.created_ids,
        execution_time=result.execution_time,
        errors=errors
    )


# ==================== 物料批量操作 ====================

@router.post(
    "/materials/batch",
    response_model=BatchOperationResponse,
    summary="批量创建物料",
    description="批量创建物料，支持最多10000条数据，性能优于逐条创建10倍以上"
)
async def batch_create_materials(
    request: BatchMaterialCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量创建物料"""
    service = BatchService(db)

    result = await service.batch_create_materials(
        packing_plan_id=request.packing_plan_id,
        materials_data=request.materials
    )

    return convert_batch_result(result)


@router.put(
    "/materials/batch",
    response_model=BatchOperationResponse,
    summary="批量更新物料",
    description="批量更新物料属性"
)
async def batch_update_materials(
    request: BatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新物料"""
    service = BatchService(db)

    result = await service.batch_update_materials(request.updates)

    return convert_batch_result(result)


@router.delete(
    "/materials/batch",
    response_model=BatchOperationResponse,
    summary="批量删除物料",
    description="批量删除物料"
)
async def batch_delete_materials(
    request: BatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除物料"""
    service = BatchService(db)

    result = await service.batch_delete_materials(request.ids)

    return convert_batch_result(result)


@router.post(
    "/materials/upsert",
    response_model=BatchOperationResponse,
    summary="批量插入或更新物料",
    description="批量插入或更新物料（Upsert），如果material_code存在则更新，否则插入"
)
async def batch_upsert_materials(
    packing_plan_id: int,
    request: BatchUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量插入或更新物料"""
    service = BatchService(db)

    result = await service.batch_upsert_materials(
        packing_plan_id=packing_plan_id,
        materials_data=request.data
    )

    return convert_batch_result(result)


# ==================== 容器批量操作 ====================

@router.post(
    "/containers/batch",
    response_model=BatchOperationResponse,
    summary="批量创建容器",
    description="批量创建容器，支持最多1000个容器"
)
async def batch_create_containers(
    request: BatchContainerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量创建容器"""
    service = BatchService(db)

    result = await service.batch_create_containers(
        packing_plan_id=request.packing_plan_id,
        containers_data=request.containers
    )

    return convert_batch_result(result)


@router.put(
    "/containers/batch",
    response_model=BatchOperationResponse,
    summary="批量更新容器",
    description="批量更新容器属性"
)
async def batch_update_containers(
    request: BatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新容器"""
    service = BatchService(db)

    result = await service.batch_update_containers(request.updates, user_id=current_user.id)

    return convert_batch_result(result)


@router.delete(
    "/containers/batch",
    response_model=BatchOperationResponse,
    summary="批量删除容器",
    description="批量删除容器"
)
async def batch_delete_containers(
    request: BatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除容器（会记录容器删除和物料分配删除的变更）"""
    service = BatchService(db)

    # 传递user_id以记录变更历史
    result = await service.batch_delete_containers(request.ids, user_id=current_user.id)

    return convert_batch_result(result)


# ==================== 物料分配批量操作 ====================

@router.post(
    "/material-assignments/batch",
    response_model=BatchOperationResponse,
    summary="批量创建物料分配",
    description="批量创建物料分配关系，支持最多10000条"
)
async def batch_create_assignments(
    request: BatchMaterialAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量创建物料分配"""
    service = BatchService(db)

    result = await service.batch_create_assignments(
        packing_plan_id=request.packing_plan_id,
        assignments_data=request.assignments
    )

    return convert_batch_result(result)


@router.put(
    "/material-assignments/batch",
    response_model=BatchOperationResponse,
    summary="批量更新物料分配",
    description="批量更新物料分配数量"
)
async def batch_update_assignments(
    request: BatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新物料分配（会记录变更历史，支持移动操作识别）"""
    service = BatchService(db)

    # 传递user_id以记录变更历史
    result = await service.batch_update_assignments(request.updates, user_id=current_user.id)

    return convert_batch_result(result)


@router.delete(
    "/material-assignments/batch",
    response_model=BatchOperationResponse,
    summary="批量删除物料分配",
    description="批量删除物料分配关系"
)
async def batch_delete_assignments(
    request: BatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除物料分配（会记录变更历史）"""
    print(f"[Backend] Received batch delete request")
    print(f"[Backend] Request type: {type(request)}")
    print(f"[Backend] Request.ids: {request.ids}")
    print(f"[Backend] Request.ids type: {type(request.ids)}")
    print(f"[Backend] Request.ids length: {len(request.ids)}")
    print(f"[Backend] First few IDs: {request.ids[:5] if len(request.ids) > 0 else 'empty'}")
    print(f"[Backend] Current user ID: {current_user.id}")

    service = BatchService(db)

    # 传递user_id以记录变更历史
    result = await service.batch_delete_assignments(request.ids, user_id=current_user.id)

    return convert_batch_result(result)


# ==================== 性能测试端点（仅开发环境） ====================

@router.post(
    "/test/performance",
    response_model=dict,
    summary="性能测试",
    description="性能测试端点，用于测试批量操作性能",
    include_in_schema=False  # 不在生产环境API文档中显示
)
async def test_batch_performance(
    packing_plan_id: int,
    material_count: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    性能测试端点

    测试不同数量级的批量操作性能
    """
    import time

    service = BatchService(db)

    # 生成测试数据
    test_materials = [
        {
            'material_code': f'TEST-MAT-{i:05d}',
            'material_name': f'测试物料{i}',
            'quantity': i,
            'unit': '件',
            'weight': float(i) * 1.5
        }
        for i in range(1, material_count + 1)
    ]

    # 批量插入测试
    start_time = time.time()
    result = await service.batch_create_materials(packing_plan_id, test_materials)
    batch_time = time.time() - start_time

    # 计算性能指标
    records_per_second = material_count / batch_time if batch_time > 0 else 0

    return {
        'test_type': 'batch_insert',
        'material_count': material_count,
        'execution_time': batch_time,
        'records_per_second': records_per_second,
        'success_count': result.created_count,
        'error_count': len(result.errors),
        'created_ids': result.created_ids[:10],  # 只返回前10个ID
        'performance_grade': (
            'excellent' if records_per_second > 5000 else
            'good' if records_per_second > 1000 else
            'fair' if records_per_second > 500 else
            'poor'
        )
    }
