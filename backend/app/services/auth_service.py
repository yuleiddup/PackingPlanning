from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from fastapi import HTTPException, status
from app.models.user import User, UserStatus
from app.schemas.user import UserCreate, UserLogin
from app.core.security import verify_password, get_password_hash, create_access_token


class AuthService:
    @staticmethod
    async def authenticate_user(db: AsyncSession, username: str, password: str) -> Optional[User]:
        """验证用户身份"""
        query = select(User).where(User.username == username)
        result = await db.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    @staticmethod
    async def create_user(db: AsyncSession, user_create: UserCreate) -> User:
        """创建新用户"""
        # 检查用户名是否已存在
        query = select(User).where(User.username == user_create.username)
        result = await db.execute(query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )

        # 检查邮箱是否已存在
        if user_create.email:
            query = select(User).where(User.email == user_create.email)
            result = await db.execute(query)
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )

        # 创建用户
        hashed_password = get_password_hash(user_create.password)
        
        # 处理前端字段映射
        full_name = user_create.full_name or user_create.name
        
        db_user = User(
            username=user_create.username,
            email=user_create.email,
            full_name=full_name,
            password_hash=hashed_password,
            role=user_create.role
        )

        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        return db_user

    @staticmethod
    async def login(db: AsyncSession, user_login: UserLogin) -> dict:
        """用户登录"""
        user = await AuthService.authenticate_user(db, user_login.username, user_login.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if user.status != UserStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )

        access_token = create_access_token(data={"sub": user.username})
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user
        }
