from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.version_change import ChangeType

# 版本变更记录
class VersionChangeBase(BaseModel):
    change_type: ChangeType
    material_id: Optional[int] = None
    container_id: Optional[int] = None
    old_container_code: Optional[str] = None
    new_container_code: Optional[str] = None
    old_quantity: Optional[int] = None
    new_quantity: Optional[int] = None
    description: Optional[str] = None
    remark: Optional[str] = None

class VersionChangeCreate(VersionChangeBase):
    plan_id: int
    from_version: int
    to_version: int

class VersionChangeResponse(VersionChangeBase):
    id: int
    plan_id: int
    from_version: int
    to_version: int
    created_by: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# 方案版本历史
class PlanVersionHistoryBase(BaseModel):
    version: int
    upgrade_reason: Optional[str] = None
    upgrade_summary: Optional[str] = None

class PlanVersionHistoryCreate(PlanVersionHistoryBase):
    plan_id: int

class PlanVersionHistoryResponse(PlanVersionHistoryBase):
    id: int
    plan_id: int
    created_by: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# 升版请求
class ChangeRequest(BaseModel):
    change_type: str
    material_id: Optional[int] = None
    container_id: Optional[int] = None
    old_container_code: Optional[str] = None
    new_container_code: Optional[str] = None
    old_quantity: Optional[int] = None
    new_quantity: Optional[int] = None
    description: Optional[str] = None
    remark: Optional[str] = None

class UpgradeRequest(BaseModel):
    reason: str  # 升版原因
    summary: Optional[str] = None  # 升版摘要
    changes: List[ChangeRequest] = []  # 变更详情

# 导出数据响应
class ExportDataResponse(BaseModel):
    data: List[dict]
    columns: List[str]