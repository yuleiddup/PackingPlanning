from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from app.models.settings import SettingType

# 通用设置
class SettingBase(BaseModel):
    key: str
    value: str
    description: Optional[str] = None
    setting_type: Union[SettingType, str]

    @field_validator('setting_type', mode='before')
    @classmethod
    def validate_setting_type(cls, v):
        """Convert string to SettingType enum"""
        if isinstance(v, SettingType):
            return v
        if isinstance(v, str):
            # Try to match by value first (e.g., 'system_config')
            for member in SettingType:
                if member.value == v:
                    return member
            # Try to match by name (e.g., 'SYSTEM_CONFIG')
            if hasattr(SettingType, v):
                return getattr(SettingType, v)
            raise ValueError(f"Invalid setting_type: {v}")
        raise ValueError(f"setting_type must be string or SettingType, got {type(v)}")

class SettingCreate(SettingBase):
    pass

class SettingUpdate(BaseModel):
    value: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class SettingResponse(BaseModel):
    id: int
    key: str
    value: str
    description: Optional[str] = None
    setting_type: str  # Return as string for frontend compatibility
    is_active: bool
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @field_validator('setting_type', mode='before')
    @classmethod
    def convert_setting_type(cls, v):
        """Convert SettingType enum to string value"""
        if isinstance(v, SettingType):
            return v.value
        return v

# 箱件排序规则
class ContainerSortRuleBase(BaseModel):
    name: str
    pattern: str
    priority: Optional[int] = 0
    description: Optional[str] = None

class ContainerSortRuleCreate(ContainerSortRuleBase):
    pass

class ContainerSortRuleUpdate(BaseModel):
    name: Optional[str] = None
    pattern: Optional[str] = None
    priority: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class ContainerSortRuleResponse(ContainerSortRuleBase):
    id: int
    is_active: bool
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# 箱件编码规则
class ContainerCodeRuleBase(BaseModel):
    name: str
    pattern_data: Optional[List[Dict[str, Any]]] = None  # 拖拽编辑器生成的模式数据
    description: Optional[str] = None
    is_default: Optional[bool] = False

class ContainerCodeRuleCreate(ContainerCodeRuleBase):
    pass

class ContainerCodeRuleUpdate(BaseModel):
    name: Optional[str] = None
    pattern_data: Optional[List[Dict[str, Any]]] = None
    description: Optional[str] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None

class ContainerCodeRuleResponse(ContainerCodeRuleBase):
    id: int
    is_active: bool
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True