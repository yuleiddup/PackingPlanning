from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List
from pydantic import ValidationError

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.container_prefix import ContainerPrefix
from app.schemas.container_prefix import (
    ContainerPrefixCreate, ContainerPrefixUpdate, ContainerPrefixResponse,
    ContainerPrefixSortUpdate, ContainerPrefixSortItem
)
from app.utils.logger import logger

router = APIRouter()

@router.get("/", response_model=List[ContainerPrefixResponse])
async def get_container_prefixes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取箱件模块代码列表"""
    try:
        query = select(ContainerPrefix).where(
            ContainerPrefix.is_active == True
        ).order_by(ContainerPrefix.sort_order.asc(), ContainerPrefix.created_at.asc())
        
        result = await db.execute(query)
        prefixes = result.scalars().all()
        
        return prefixes
    except Exception as e:
        logger.error(f"获取箱件模块代码列表失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取箱件模块代码列表失败: {str(e)}"
        )

@router.post("/", response_model=ContainerPrefixResponse)
async def create_container_prefix(
    prefix_data: ContainerPrefixCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建箱件模块代码"""
    try:
        # 检查前缀是否已存在
        existing_query = select(ContainerPrefix).where(
            ContainerPrefix.prefix == prefix_data.prefix.upper()
        )
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"前缀 '{prefix_data.prefix}' 已存在"
            )
        
        # 创建新前缀（前缀自动转大写）
        db_prefix = ContainerPrefix(
            prefix=prefix_data.prefix.upper(),
            name=prefix_data.name,
            description=prefix_data.description,
            sort_order=prefix_data.sort_order,
            created_by=current_user.id
        )
        db.add(db_prefix)
        await db.commit()
        await db.refresh(db_prefix)
        
        logger.info(f"用户 {current_user.username} 创建箱件模块代码: {prefix_data.prefix}")
        return db_prefix
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"创建箱件模块代码失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建箱件模块代码失败: {str(e)}"
        )


@router.delete("/{prefix_id}")
async def delete_container_prefix(
    prefix_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除箱件模块代码（软删除）"""
    try:
        query = select(ContainerPrefix).where(ContainerPrefix.id == prefix_id)
        result = await db.execute(query)
        db_prefix = result.scalar_one_or_none()
        
        if not db_prefix:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="箱件模块代码不存在"
            )
        
        # 软删除
        db_prefix.is_active = False
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 删除箱件模块代码: {prefix_id}")
        return {"message": "箱件模块代码删除成功"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"删除箱件模块代码失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除箱件模块代码失败: {str(e)}"
        )

@router.post("/sort-debug")
async def debug_sort_data(request: Request):
    """调试排序数据格式"""
    try:
        body = await request.body()
        import json
        data = json.loads(body)
        logger.info(f"原始请求数据: {data}")
        
        # 尝试验证数据
        try:
            validated = ContainerPrefixSortUpdate(**data)
            logger.info(f"验证成功: {validated}")
            return {"status": "success", "validated_data": validated.dict()}
        except ValidationError as e:
            logger.error(f"验证失败: {e}")
            return {"status": "validation_error", "errors": str(e)}
            
    except Exception as e:
        logger.error(f"调试失败: {e}")
        return {"status": "error", "message": str(e)}

@router.put("/sort", response_model=dict)
async def update_container_prefix_sort(
    sort_data: ContainerPrefixSortUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新箱件模块代码排序"""
    try:
        logger.info(f"接收到排序数据: {sort_data}")
        logger.info(f"排序数据类型: {type(sort_data)}")
        logger.info(f"前缀列表长度: {len(sort_data.prefixes)}")
        
        # 批量更新排序
        updated_count = 0
        for item in sort_data.prefixes:
            logger.info(f"处理排序项: id={item.id}, sort_order={item.sort_order}")
            prefix_id = item.id
            sort_order = item.sort_order
            
            query = select(ContainerPrefix).where(ContainerPrefix.id == prefix_id)
            result = await db.execute(query)
            db_prefix = result.scalar_one_or_none()
            
            if db_prefix:
                logger.info(f"更新前缀 {prefix_id} 的排序为 {sort_order}")
                db_prefix.sort_order = sort_order
                updated_count += 1
            else:
                logger.warning(f"未找到ID为 {prefix_id} 的前缀")
        
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 更新箱件模块代码排序，成功更新 {updated_count} 个")
        return {"message": "排序更新成功", "updated_count": updated_count}
        
    except Exception as e:
        await db.rollback()
        logger.error(f"更新箱件模块代码排序失败: {str(e)}")
        logger.error(f"错误类型: {type(e)}")
        import traceback
        logger.error(f"完整错误堆栈: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新箱件模块代码排序失败: {str(e)}"
        )

@router.post("/sync-sort-rule")
async def sync_container_sort_rule(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """同步箱件模块代码排序到全局排序规则"""
    try:
        from sqlalchemy import text
        
        # 获取当前前缀排序
        query = select(ContainerPrefix).where(
            ContainerPrefix.is_active == True
        ).order_by(ContainerPrefix.sort_order.asc())
        
        result = await db.execute(query)
        prefixes = result.scalars().all()
        
        if not prefixes:
            return {"message": "没有可用的箱件模块代码"}
        
        # 生成新的排序模式
        new_pattern = ",".join([prefix.prefix for prefix in prefixes])
        
        # 更新全局排序规则
        update_query = text("""
            UPDATE container_sort_rules 
            SET pattern = :pattern, updated_at = NOW() 
            WHERE is_global = TRUE AND is_active = TRUE
        """)
        
        await db.execute(update_query, {"pattern": new_pattern})
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 同步箱件排序规则: {new_pattern}")
        return {
            "message": "全局排序规则同步成功", 
            "pattern": new_pattern,
            "prefix_count": len(prefixes)
        }
        
    except Exception as e:
        await db.rollback()
        logger.error(f"同步箱件排序规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"同步箱件排序规则失败: {str(e)}"
        )

@router.put("/{prefix_id}", response_model=ContainerPrefixResponse)
async def update_container_prefix(
    prefix_id: int,
    prefix_data: ContainerPrefixUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新箱件模块代码"""
    try:
        query = select(ContainerPrefix).where(ContainerPrefix.id == prefix_id)
        result = await db.execute(query)
        db_prefix = result.scalar_one_or_none()
        
        if not db_prefix:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="箱件模块代码不存在"
            )
        
        # 更新字段
        update_data = prefix_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_prefix, field, value)
        
        await db.commit()
        await db.refresh(db_prefix)
        
        logger.info(f"用户 {current_user.username} 更新箱件模块代码: {prefix_id}")
        return db_prefix
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"更新箱件模块代码失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新箱件模块代码失败: {str(e)}"
        )