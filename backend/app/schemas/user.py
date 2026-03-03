from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.models.user import UserRole, UserStatus

class UserBase(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: UserRole = UserRole.OPERATOR
    status: UserStatus = UserStatus.ACTIVE

class UserCreate(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    name: Optional[str] = None  # 前端兼容字段
    password: str
    role: UserRole = UserRole.OPERATOR
    is_active: Optional[bool] = True  # 前端兼容字段
    
    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs):
        super().__pydantic_init_subclass__(**kwargs)
        
    def model_dump(self, **kwargs):
        data = super().model_dump(**kwargs)
        # 处理字段映射
        if data.get('name') and not data.get('full_name'):
            data['full_name'] = data.pop('name')
        elif data.get('name'):
            data.pop('name')
        
        # 移除前端字段
        data.pop('is_active', None)
        return data

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    name: Optional[str] = None  # 前端兼容字段
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    is_active: Optional[bool] = None  # 前端兼容字段
    
    def model_dump(self, **kwargs):
        data = super().model_dump(**kwargs)
        # 处理字段映射
        if data.get('name') and not data.get('full_name'):
            data['full_name'] = data.pop('name')
        elif data.get('name'):
            data.pop('name')
        
        # 处理is_active到status的映射
        if data.get('is_active') is not None:
            data['status'] = UserStatus.ACTIVE if data.pop('is_active') else UserStatus.INACTIVE
        
        return data

class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: UserRole
    status: UserStatus
    created_at: datetime
    updated_at: datetime

    # 前端兼容属性
    @property
    def name(self) -> Optional[str]:
        return self.full_name
    
    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE

    class Config:
        from_attributes = True
        
    def model_dump(self, **kwargs):
        data = super().model_dump(**kwargs)
        # 添加前端需要的字段
        data['name'] = self.full_name
        
        # 调试状态转换
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"用户 {self.username}: status={self.status}, 类型={type(self.status)}")
        
        # 确保状态转换正确
        if self.status is None:
            logger.warning(f"用户 {self.username} 的status为None，设置is_active为False")
            data['is_active'] = False
        else:
            is_active = self.status == UserStatus.ACTIVE
            logger.info(f"用户 {self.username}: is_active={is_active}")
            data['is_active'] = is_active
            
        return data

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None