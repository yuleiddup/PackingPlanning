from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ContainerPrefixBase(BaseModel):
    prefix: str
    name: str
    description: Optional[str] = None
    sort_order: Optional[int] = 0

class ContainerPrefixCreate(ContainerPrefixBase):
    pass

class ContainerPrefixUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None

class ContainerPrefixResponse(ContainerPrefixBase):
    id: int
    is_active: bool
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ContainerPrefixSortItem(BaseModel):
    """排序项"""
    id: int
    sort_order: int

class ContainerPrefixSortUpdate(BaseModel):
    """批量更新前缀排序"""
    prefixes: list[ContainerPrefixSortItem]