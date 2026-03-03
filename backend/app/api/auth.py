from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.services.auth_service import AuthService
from app.models.user import User

router = APIRouter()

@router.post("/register", response_model=UserResponse)
async def register(
    user_create: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """用户注册"""
    user = await AuthService.create_user(db, user_create)
    return user

@router.post("/login", response_model=dict)
async def login(
    user_login: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """用户登录"""
    result = await AuthService.login(db, user_login)
    return {
        "access_token": result["access_token"],
        "token_type": result["token_type"],
        "user": UserResponse.from_orm(result["user"])
    }

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户信息"""
    return current_user

@router.post("/logout")
async def logout():
    """用户登出（客户端删除token）"""
    return {"message": "Successfully logged out"}