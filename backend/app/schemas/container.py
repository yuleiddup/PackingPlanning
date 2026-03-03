from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ContainerBase(BaseModel):
    plan_id: int
    container_code: str
    container_name: Optional[str] = None
    sequence_number: Optional[int] = None
    batch_number: Optional[str] = None
    packing_drawing: Optional[str] = None
    packaging_supplier: Optional[str] = None
    packaging_method: Optional[str] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    dimension_unit: Optional[str] = 'mm'  # 尺寸单位 (mm/cm/m)
    net_weight: Optional[float] = None
    gross_weight: Optional[float] = None
    weight_unit: Optional[str] = 'kg'  # 重量单位 (kg/t)
    notes: Optional[str] = None

class ContainerCreate(ContainerBase):
    pass

class ContainerUpdate(BaseModel):
    container_code: Optional[str] = None
    container_name: Optional[str] = None
    sequence_number: Optional[int] = None
    batch_number: Optional[str] = None
    packing_drawing: Optional[str] = None
    packaging_supplier: Optional[str] = None
    packaging_method: Optional[str] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    dimension_unit: Optional[str] = None
    net_weight: Optional[float] = None
    gross_weight: Optional[float] = None
    weight_unit: Optional[str] = None
    notes: Optional[str] = None

class ContainerResponse(ContainerBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ContainerBatchUpdate(BaseModel):
    """批量更新容器的schema - 包含ID和要更新的字段"""
    id: int
    container_code: Optional[str] = None
    container_name: Optional[str] = None
    sequence_number: Optional[int] = None
    batch_number: Optional[str] = None
    packing_drawing: Optional[str] = None
    packaging_supplier: Optional[str] = None
    packaging_method: Optional[str] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    dimension_unit: Optional[str] = None
    net_weight: Optional[float] = None
    gross_weight: Optional[float] = None
    weight_unit: Optional[str] = None
    notes: Optional[str] = None