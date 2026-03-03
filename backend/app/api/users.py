from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import UserResponse, UserCreate, UserUpdate
from app.services.auth_service import AuthService

router = APIRouter()


def _translate_validation_error(error_str: str) -> str:
    """将Pydantic验证错误转换为用户友好的中文消息"""
    error_lower = error_str.lower()

    # 邮箱验证错误
    if 'email' in error_lower:
        if 'not a valid email' in error_lower or 'value is not a valid email' in error_lower:
            if '@-sign' in error_lower or 'after the @' in error_lower:
                return "邮箱格式不正确：@符号后面的域名无效，请输入完整的邮箱地址（如：example@qq.com）"
            elif 'missing' in error_lower or 'required' in error_lower:
                return "请输入邮箱地址"
            else:
                return "邮箱格式不正确，请输入有效的邮箱地址（如：example@qq.com）"

    # 用户名验证错误
    if 'username' in error_lower:
        if 'required' in error_lower or 'missing' in error_lower:
            return "请输入用户名"
        elif 'too short' in error_lower:
            return "用户名太短，请输入至少2个字符"
        elif 'too long' in error_lower:
            return "用户名太长，请输入不超过50个字符"

    # 密码验证错误
    if 'password' in error_lower:
        if 'required' in error_lower or 'missing' in error_lower:
            return "请输入密码"
        elif 'too short' in error_lower:
            return "密码太短，请输入至少6个字符"

    # 姓名验证错误
    if 'full_name' in error_lower or 'name' in error_lower:
        if 'required' in error_lower or 'missing' in error_lower:
            return "请输入姓名"

    # 角色验证错误
    if 'role' in error_lower:
        if 'invalid' in error_lower or 'not a valid' in error_lower:
            return "请选择有效的用户角色"

    # 默认返回简化的错误消息
    return "输入数据格式不正确，请检查后重试"

@router.get("/test")
async def test_users_endpoint():
    """测试端点"""
    return {"message": "用户API正常"}

@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户信息"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "name": current_user.full_name,  # 前端兼容字段
        "role": current_user.role.value if current_user.role else "operator",
        "status": current_user.status.value if current_user.status else "active",
        "is_active": current_user.status == UserStatus.ACTIVE if current_user.status else True,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "updated_at": current_user.updated_at.isoformat() if current_user.updated_at else None
    }

@router.get("/debug/{user_id}")
async def debug_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """调试用户信息"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以调试用户信息"
        )
    
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": str(user.role),
        "status": str(user.status),
        "raw_status": user.status,
        "is_active_computed": user.status == UserStatus.ACTIVE,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.post("/fix-status")
async def fix_all_user_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """修复所有用户的状态字段"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以修复用户状态"
        )
    
    import logging
    logger = logging.getLogger(__name__)
    
    # 获取所有用户
    query = select(User)
    result = await db.execute(query)
    users = result.scalars().all()
    
    fixed_count = 0
    for user in users:
        if user.status is None:
            logger.info(f"修复用户 {user.username} 的status从NULL到ACTIVE")
            user.status = UserStatus.ACTIVE
            fixed_count += 1
        else:
            logger.info(f"用户 {user.username} 的status正常: {user.status}")
    
    if fixed_count > 0:
        await db.commit()
        logger.info(f"修复了 {fixed_count} 个用户的状态")
    
    return {
        "message": f"检查了 {len(users)} 个用户，修复了 {fixed_count} 个用户的状态",
        "fixed_count": fixed_count,
        "total_users": len(users)
    }

@router.post("/{user_id}/toggle-status")
async def toggle_user_status(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """切换用户状态（激活/禁用）"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以修改用户状态"
        )
    
    import logging
    logger = logging.getLogger(__name__)
    
    # 获取用户
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 记录原始状态
    old_status = user.status
    logger.info(f"用户 {user.username} 原始状态: {old_status}")
    
    # 切换状态
    if user.status == UserStatus.ACTIVE or user.status is None:
        user.status = UserStatus.INACTIVE
        new_is_active = False
    else:
        user.status = UserStatus.ACTIVE
        new_is_active = True
    
    logger.info(f"用户 {user.username} 新状态: {user.status}")
    
    # 保存到数据库
    try:
        await db.commit()
        await db.refresh(user)
        logger.info(f"用户状态更新成功")
        
        return {
            "id": user.id,
            "username": user.username,
            "old_status": str(old_status),
            "new_status": str(user.status),
            "is_active": new_is_active,
            "message": "状态切换成功"
        }
    except Exception as e:
        await db.rollback()
        logger.error(f"状态更新失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"状态更新失败: {str(e)}"
        )

@router.get("/")
async def get_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取用户列表 - 仅管理员可访问"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以查看用户列表"
        )
    
    query = select(User).offset(skip).limit(limit)
    result = await db.execute(query)
    users = result.scalars().all()
    
    # 调试：检查所有用户的原始状态
    import logging
    logger = logging.getLogger(__name__)
    
    # 手动构建响应数据，确保is_active字段正确
    users_data = []
    for user in users:
        logger.info(f"用户 {user.username}: 原始status={user.status}, 类型={type(user.status)}")
        
        # 如果status为空，设置默认值
        if user.status is None:
            logger.warning(f"用户 {user.username} 的status为NULL，设置为ACTIVE")
            user.status = UserStatus.ACTIVE
            db.add(user)
        
        # 手动构建用户数据
        is_active = user.status == UserStatus.ACTIVE
        logger.info(f"用户 {user.username}: is_active={is_active}")
        
        user_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "name": user.full_name,  # 前端兼容字段
            "role": user.role.value if user.role else "operator",
            "status": user.status.value if user.status else "active",
            "is_active": is_active,  # 明确设置is_active字段
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None
        }
        users_data.append(user_data)
    
    await db.commit()
    return users_data

@router.post("/")
async def create_user(
    user_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """创建用户 - 仅管理员可操作"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以创建用户"
        )
    
    # 调试日志
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"接收到的用户数据: {user_data}")
    
    # 处理前端数据映射
    processed_data = dict(user_data)
    if 'name' in processed_data and not processed_data.get('full_name'):
        processed_data['full_name'] = processed_data.pop('name')
    elif 'name' in processed_data:
        processed_data.pop('name')
    
    # 处理is_active字段，但在创建用户时保留以便后续使用
    is_active_value = processed_data.pop('is_active', True)  # 默认为True
    
    logger.info(f"处理后的数据: {processed_data}, is_active: {is_active_value}")
    
    # 验证并创建UserCreate对象
    try:
        validated_data = UserCreate(**processed_data)
    except Exception as e:
        logger.error(f"数据验证失败: {str(e)}")
        # 转换为用户友好的错误消息
        error_msg = _translate_validation_error(str(e))
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=error_msg
        )
    
    # 直接在这里创建用户，避免AuthService的复杂性
    from app.core.security import get_password_hash
    
    # 检查用户名是否已存在
    query = select(User).where(User.username == validated_data.username)
    result = await db.execute(query)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 检查邮箱是否已存在
    if validated_data.email:
        query = select(User).where(User.email == validated_data.email)
        result = await db.execute(query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在"
            )

    # 创建用户
    try:
        hashed_password = get_password_hash(validated_data.password)
        full_name = validated_data.full_name or getattr(validated_data, 'name', None)
        
        logger.info(f"创建用户: username={validated_data.username}, email={validated_data.email}, full_name={full_name}, role={validated_data.role}")
        
        from app.models.user import UserStatus
        
        # 根据前端传来的is_active值设置状态
        user_status = UserStatus.ACTIVE if is_active_value else UserStatus.INACTIVE
        
        db_user = User(
            username=validated_data.username,
            email=validated_data.email,
            full_name=full_name,
            password_hash=hashed_password,
            role=validated_data.role,
            status=user_status
        )

        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        
        logger.info(f"用户创建成功: user_id={db_user.id}")
        
        # 手动构建响应数据
        is_active = db_user.status == UserStatus.ACTIVE
        return {
            "id": db_user.id,
            "username": db_user.username,
            "email": db_user.email,
            "full_name": db_user.full_name,
            "name": db_user.full_name,
            "role": db_user.role.value if db_user.role else "operator",
            "status": db_user.status.value if db_user.status else "active",
            "is_active": is_active,
            "created_at": db_user.created_at.isoformat() if db_user.created_at else None,
            "updated_at": db_user.updated_at.isoformat() if db_user.updated_at else None
        }
        
    except Exception as e:
        await db.rollback()
        logger.error(f"用户创建失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"用户创建失败: {str(e)}"
        )

@router.put("/{user_id}")
async def update_user(
    user_id: int,
    user_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新用户信息 - 仅管理员可操作"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以修改用户信息"
        )
    
    # 检查用户是否存在
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 处理前端数据映射
    processed_data = dict(user_data)
    if 'name' in processed_data and not processed_data.get('full_name'):
        processed_data['full_name'] = processed_data.pop('name')
    elif 'name' in processed_data:
        processed_data.pop('name')
    
    # 处理is_active字段
    if 'is_active' in processed_data:
        from app.models.user import UserStatus
        is_active = processed_data.pop('is_active')
        processed_data['status'] = UserStatus.ACTIVE if is_active else UserStatus.INACTIVE
    
    # 验证并创建UserUpdate对象
    try:
        validated_data = UserUpdate(**processed_data)
        update_data = validated_data.model_dump(exclude_unset=True)
    except Exception as e:
        # 转换为用户友好的错误消息
        error_msg = _translate_validation_error(str(e))
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=error_msg
        )
    
    # 更新用户信息
    if update_data:
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"更新用户数据: user_id={user_id}, update_data={update_data}")
            
            update_query = update(User).where(User.id == user_id).values(**update_data)
            await db.execute(update_query)
            await db.commit()
            
            # 重新查询更新后的用户
            query = select(User).where(User.id == user_id)
            result = await db.execute(query)
            updated_user = result.scalar_one_or_none()
            
            logger.info(f"用户更新成功: user_id={user_id}")
            
            # 手动构建响应数据
            is_active = updated_user.status == UserStatus.ACTIVE
            return {
                "id": updated_user.id,
                "username": updated_user.username,
                "email": updated_user.email,
                "full_name": updated_user.full_name,
                "name": updated_user.full_name,
                "role": updated_user.role.value if updated_user.role else "operator",
                "status": updated_user.status.value if updated_user.status else "active",
                "is_active": is_active,
                "created_at": updated_user.created_at.isoformat() if updated_user.created_at else None,
                "updated_at": updated_user.updated_at.isoformat() if updated_user.updated_at else None
            }
            
        except Exception as e:
            await db.rollback()
            logger.error(f"用户更新失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"用户更新失败: {str(e)}"
            )
    
    # 如果没有更新数据，返回原用户数据
    is_active = user.status == UserStatus.ACTIVE
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "name": user.full_name,
        "role": user.role.value if user.role else "operator",
        "status": user.status.value if user.status else "active",
        "is_active": is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None
    }

@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """删除用户 - 仅管理员可操作"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以删除用户"
        )
    
    # 不能删除自己
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己的账户"
        )
    
    # 检查用户是否存在
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 删除用户
    delete_query = delete(User).where(User.id == user_id)
    await db.execute(delete_query)
    await db.commit()
    
    return {"message": "用户删除成功"}

@router.put("/{user_id}/status")
async def update_user_status(
    user_id: int,
    status_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新用户状态 - 仅管理员可操作"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员可以修改用户状态"
        )
    
    # 检查用户是否存在
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 更新状态 - 处理前端的is_active字段
    is_active = status_data.get("is_active")
    if is_active is not None:
        from app.models.user import UserStatus
        new_status = UserStatus.ACTIVE if is_active else UserStatus.INACTIVE
        update_query = update(User).where(User.id == user_id).values(status=new_status)
        await db.execute(update_query)
        await db.commit()
    
    return {"message": "用户状态更新成功"}

@router.put("/profile")
async def update_profile(
    profile_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新用户个人信息"""
    try:
        # 处理数据
        update_data = {}
        if 'full_name' in profile_data:
            update_data['full_name'] = profile_data['full_name']
        if 'email' in profile_data:
            # 检查邮箱是否已被其他用户使用
            if profile_data['email'] != current_user.email:
                query = select(User).where(User.email == profile_data['email'])
                result = await db.execute(query)
                if result.scalar_one_or_none():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="邮箱已被使用"
                    )
            update_data['email'] = profile_data['email']
        
        # 更新用户信息
        if update_data:
            update_query = update(User).where(User.id == current_user.id).values(**update_data)
            await db.execute(update_query)
            await db.commit()
            
            # 刷新用户信息
            await db.refresh(current_user)
        
        return {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "role": current_user.role.value if current_user.role else "operator",
            "status": current_user.status.value if current_user.status else "active",
            "message": "个人信息更新成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新个人信息失败: {str(e)}"
        )

@router.put("/change-password")
async def change_password(
    password_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """修改密码"""
    try:
        old_password = password_data.get('old_password')
        new_password = password_data.get('new_password')
        
        if not old_password or not new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请提供旧密码和新密码"
            )
        
        # 验证旧密码
        from app.core.security import verify_password, get_password_hash
        if not verify_password(old_password, current_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="旧密码不正确"
            )
        
        # 更新密码
        new_password_hash = get_password_hash(new_password)
        update_query = update(User).where(User.id == current_user.id).values(password_hash=new_password_hash)
        await db.execute(update_query)
        await db.commit()
        
        return {"message": "密码修改成功"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"密码修改失败: {str(e)}"
        )

@router.get("/stats")
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取用户统计信息"""
    try:
        # 基本统计
        stats = {
            "created_plans": 0,
            "approved_plans": 0,
            "total_materials": 0,
            "total_containers": 0,
            "login_count": 1,  # 简化处理
            "last_login": None
        }
        
        # 查询用户创建的方案数量
        from app.models.packing_plan import PackingPlan
        plan_query = select(PackingPlan).where(PackingPlan.created_by == current_user.id)
        plan_result = await db.execute(plan_query)
        plans = plan_result.scalars().all()
        stats["created_plans"] = len(plans)
        
        # 查询用户审批的方案数量
        approved_query = select(PackingPlan).where(PackingPlan.approved_by == current_user.id)
        approved_result = await db.execute(approved_query)
        approved_plans = approved_result.scalars().all()
        stats["approved_plans"] = len(approved_plans)
        
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户统计信息失败: {str(e)}"
        )