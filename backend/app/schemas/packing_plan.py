from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.packing_plan import PlanStatus
from app.schemas.project import ProjectResponse
from app.schemas.user import UserResponse

class PackingPlanBase(BaseModel):
    plan_code: str
    plan_name: Optional[str] = None
    version: Optional[str] = None
    status: PlanStatus = PlanStatus.DRAFT
    notes: Optional[str] = None
    preparer: Optional[str] = None  # 编制人员
    checker: Optional[str] = None   # 校对人员
    reviewer: Optional[str] = None  # 审核人员
    approver_name: Optional[str] = None  # 批准人员
    freeze_container_codes: Optional[bool] = None  # 箱号冻结设置（null=继承全局）

class PackingPlanCreate(PackingPlanBase):
    project_id: int

class PackingPlanUpdate(BaseModel):
    plan_name: Optional[str] = None
    project_id: Optional[int] = None
    version: Optional[str] = None
    status: Optional[PlanStatus] = None
    notes: Optional[str] = None
    preparer: Optional[str] = None  # 编制人员
    checker: Optional[str] = None   # 校对人员
    reviewer: Optional[str] = None  # 审核人员
    approver_name: Optional[str] = None  # 批准人员
    freeze_container_codes: Optional[bool] = None  # 箱号冻结设置（null=继承全局）

class PackingPlanResponse(PackingPlanBase):
    id: int
    project_id: Optional[int] = None
    project: Optional[ProjectResponse] = None
    created_by: Optional[int] = None
    approved_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None  # 发布时间（用于判断箱号是否冻结）
    container_count: Optional[int] = 0
    material_count: Optional[int] = 0
    freeze_container_codes: Optional[bool] = None  # 箱号冻结设置

    class Config:
        from_attributes = True

class PackingPlanDetailResponse(PackingPlanResponse):
    project: Optional[ProjectResponse] = None
    creator: Optional[UserResponse] = None
    approver: Optional[UserResponse] = None

class PackingPlanListResponse(BaseModel):
    items: List[PackingPlanResponse]
    total: int
    page: int
    size: int
    pages: int

# Clone schemas
class PackingPlanCloneRequest(BaseModel):
    new_plan_name: str
    target_project_id: int

class PackingPlanCloneResponse(BaseModel):
    id: int
    plan_code: str
    plan_name: str
    project_id: int
    version: str
    status: PlanStatus
    container_count: int
    material_count: int
    assignment_count: int

    class Config:
        from_attributes = True

# Comparison schemas
class DifferenceType(str):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    IDENTICAL = "identical"

class MaterialDifference(BaseModel):
    material_id: Optional[int] = None
    material_code: Optional[str] = None
    part_drawing: Optional[str] = None  # 零件图号
    component_drawing: Optional[str] = None  # 组件图号
    description: Optional[str] = None
    category: Optional[str] = None
    remark_source: Optional[str] = None  # 原始方案备注
    remark_target: Optional[str] = None  # 目标方案备注
    quantity_source: Optional[int] = None
    quantity_target: Optional[int] = None
    difference_type: str
    changed_fields: Optional[List[str]] = None

class ContainerDifference(BaseModel):
    container_id: Optional[int] = None
    container_code: Optional[str] = None
    container_name: Optional[str] = None
    dimensions_source: Optional[str] = None
    dimensions_target: Optional[str] = None
    weight_source: Optional[float] = None
    weight_target: Optional[float] = None
    difference_type: str
    changed_fields: Optional[List[str]] = None

class ContainerAssignment(BaseModel):
    """Single container assignment for a material"""
    container_code: str
    quantity: int

class MaterialAssignmentDifference(BaseModel):
    """Tracks material-to-container assignment differences (packing logic) - supports multiple containers"""
    material_code: Optional[str] = None
    component_drawing: Optional[str] = None  # 组件图号
    part_drawing: Optional[str] = None  # 零件图号
    material_description: Optional[str] = None
    source_containers: Optional[List[ContainerAssignment]] = []  # List of container assignments in source plan
    target_containers: Optional[List[ContainerAssignment]] = []  # List of container assignments in target plan
    difference_type: str  # added, removed, modified, identical
    changed_fields: Optional[List[str]] = None

class PlanComparisonResponse(BaseModel):
    source_plan: PackingPlanResponse
    target_plan: PackingPlanResponse
    material_differences: List[MaterialDifference]
    container_differences: List[ContainerDifference]
    assignment_differences: List[MaterialAssignmentDifference]  # New: packing logic comparison
    summary: dict


# Save comparison as new plan schemas
class MaterialDecision(BaseModel):
    """Single material decision from comparison"""
    material_code: str
    material_id: Optional[int] = None
    difference_type: str  # 'added', 'removed', 'modified'
    decision: str  # 'use_target', 'use_source', 'use_target_qty', 'use_source_qty', 'custom_qty'
    custom_quantity: Optional[int] = None
    quantity_source: Optional[int] = None
    quantity_target: Optional[int] = None


class SaveComparisonRequest(BaseModel):
    """Request to save comparison as new plan"""
    source_plan_id: int
    target_plan_id: int
    new_plan_name: str
    decisions: List[MaterialDecision]


class PackingPlanPublishResponse(BaseModel):
    """发布装箱方案的响应，包含方案信息和变更汇总"""
    plan: PackingPlanResponse
    changelog: Optional[Dict[str, Any]] = None  # Changelog摘要 (summary + highlights)

    class Config:
        from_attributes = True