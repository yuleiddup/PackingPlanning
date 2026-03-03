from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.material_assignment import MaterialAssignmentCreate, MaterialAssignmentUpdate, MaterialAssignmentResponse
from app.services.material_assignment_service import MaterialAssignmentService

router = APIRouter()


# Request models for batch operations
class BatchDeleteRequest(BaseModel):
    ids: List[int]


class BatchUpdateItem(BaseModel):
    id: int
    container_id: Optional[int] = None
    sequence_number: Optional[int] = None
    planned_quantity: Optional[int] = None
    packed_quantity: Optional[int] = None
    actually_packed: Optional[int] = None
    small_box_quantity: Optional[int] = None
    category_type: Optional[str] = None
    source: Optional[str] = None
    sap_reference_box: Optional[str] = None
    list_version_notes: Optional[str] = None
    notes: Optional[str] = None


class BatchUpdateRequest(BaseModel):
    updates: List[BatchUpdateItem]

@router.get("/", response_model=List[MaterialAssignmentResponse])
async def get_material_assignments(
    plan_id: Optional[int] = None,
    container_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取物料分配列表"""
    return await MaterialAssignmentService.get_material_assignments(
        db, plan_id=plan_id, container_id=container_id
    )

@router.post("/", response_model=MaterialAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def create_material_assignment(
    assignment: MaterialAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建物料分配"""
    try:
        return await MaterialAssignmentService.create_material_assignment(db, assignment, current_user)
    except Exception as e:
        from app.utils.logger import logger
        logger.error(f"创建物料分配失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建物料分配失败: {str(e)}"
        )


@router.delete("/batch")
async def batch_delete_material_assignments(
    request: BatchDeleteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除物料分配"""
    from app.utils.logger import logger

    if not request.ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No assignment IDs provided"
        )

    logger.info(f"批量删除物料分配请求: {len(request.ids)} 条记录")
    logger.info(f"待删除ID列表: {request.ids}")

    try:
        deleted_count = await MaterialAssignmentService.batch_delete_material_assignments(
            db, request.ids, current_user.id
        )

        logger.info(f"成功删除 {deleted_count} 条物料分配记录")

        return {
            "success": True,
            "deleted_count": deleted_count,
            "message": f"成功删除 {deleted_count} 条物料分配记录"
        }
    except Exception as e:
        logger.error(f"批量删除物料分配失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量删除失败: {str(e)}"
        )


@router.put("/batch")
async def batch_update_material_assignments(
    request: BatchUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新物料分配"""
    from app.utils.logger import logger

    if not request.updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No updates provided"
        )

    logger.info(f"批量更新物料分配请求: {len(request.updates)} 条记录")

    try:
        # 转换为字典列表
        updates_list = [update.dict(exclude_unset=True) for update in request.updates]

        updated = await MaterialAssignmentService.batch_update_material_assignments(
            db, updates_list, current_user.id
        )

        logger.info(f"成功更新 {len(updated)} 条物料分配记录")

        return {
            "success": True,
            "updated_count": len(updated),
            "message": f"成功更新 {len(updated)} 条物料分配记录"
        }
    except Exception as e:
        logger.error(f"批量更新物料分配失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量更新失败: {str(e)}"
        )


@router.get("/{assignment_id}", response_model=MaterialAssignmentResponse)
async def get_material_assignment(
    assignment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取物料分配详情"""
    assignment = await MaterialAssignmentService.get_material_assignment(db, assignment_id)
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material assignment not found"
        )
    return assignment

@router.put("/{assignment_id}", response_model=MaterialAssignmentResponse)
async def update_material_assignment(
    assignment_id: int,
    assignment: MaterialAssignmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新物料分配"""
    updated_assignment = await MaterialAssignmentService.update_material_assignment(
        db, assignment_id, assignment
    )
    if not updated_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material assignment not found"
        )
    return updated_assignment

@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_material_assignment(
    assignment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除物料分配"""
    success = await MaterialAssignmentService.delete_material_assignment(db, assignment_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material assignment not found"
        )