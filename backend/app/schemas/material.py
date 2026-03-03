from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal

class MaterialBase(BaseModel):
    material_code: str  # 物料号
    part_drawing: Optional[str] = None  # 零件图号
    component_drawing: Optional[str] = None  # 组件图号
    part_sequence: Optional[str] = None  # 零件序号
    description: Optional[str] = None  # 物料描述
    english_description: Optional[str] = None  # 物料英文描述
    project_id: Optional[int] = None
    specification: Optional[str] = None
    unit: Optional[str] = None
    chinese_unit: Optional[str] = None
    category: Optional[str] = None
    weight: Optional[Decimal] = None
    dimensions: Optional[str] = None
    sap_reference: Optional[str] = None
    factory: Optional[str] = None
    total_quantity: Optional[int] = None
    notes: Optional[str] = None

class MaterialCreate(MaterialBase):
    pass

class MaterialUpdate(BaseModel):
    part_drawing: Optional[str] = None  # 零件图号
    component_drawing: Optional[str] = None  # 组件图号
    part_sequence: Optional[str] = None  # 零件序号
    description: Optional[str] = None  # 物料描述
    english_description: Optional[str] = None  # 物料英文描述
    project_id: Optional[int] = None
    specification: Optional[str] = None
    unit: Optional[str] = None
    chinese_unit: Optional[str] = None
    category: Optional[str] = None
    weight: Optional[Decimal] = None
    dimensions: Optional[str] = None
    sap_reference: Optional[str] = None
    factory: Optional[str] = None
    total_quantity: Optional[int] = None
    notes: Optional[str] = None

class MaterialResponse(MaterialBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class MaterialListResponse(BaseModel):
    items: list[MaterialResponse]
    total: int
    page: int
    size: int
    pages: int