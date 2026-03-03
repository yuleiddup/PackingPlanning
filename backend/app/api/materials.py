from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.material import MaterialCreate, MaterialUpdate, MaterialResponse, MaterialListResponse
from app.services.material_service import MaterialService

router = APIRouter()

@router.get("/", response_model=MaterialListResponse)
async def get_materials(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    search: Optional[str] = None,
    project_id: Optional[str] = None,  # Changed to str to support "null" for filtering materials without project
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取物料列表

    Args:
        project_id: 项目ID，可以是:
            - 数字字符串: 筛选指定项目的物料
            - "null": 筛选没有项目的物料
            - 空/不传: 不筛选项目
    """
    return await MaterialService.get_materials(
        db, skip=skip, limit=limit, category=category, search=search, project_id=project_id
    )

@router.post("/", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
async def create_material(
    material: MaterialCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建物料"""
    return await MaterialService.create_material(db, material)

@router.get("/categories", response_model=List[str])
async def get_material_categories(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取物料分类列表"""
    return await MaterialService.get_categories(db)

@router.get("/{material_id}", response_model=MaterialResponse)
async def get_material(
    material_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取物料详情"""
    material = await MaterialService.get_material(db, material_id)
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    return material

@router.put("/{material_id}", response_model=MaterialResponse)
async def update_material(
    material_id: int,
    material: MaterialUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新物料"""
    updated_material = await MaterialService.update_material(db, material_id, material)
    if not updated_material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    return updated_material

@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_material(
    material_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete single material"""
    success = await MaterialService.delete_material(db, material_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )


@router.post("/batch-delete")
async def batch_delete_materials(
    material_ids: List[int],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Batch delete multiple materials
    This is much more efficient than deleting one by one
    """
    if not material_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No material IDs provided"
        )

    result = await MaterialService.batch_delete_materials(db, material_ids)
    return result