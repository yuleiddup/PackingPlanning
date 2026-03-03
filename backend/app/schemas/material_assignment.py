from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.material_assignment import AssignmentStatus
from app.schemas.material import MaterialResponse
from app.schemas.container import ContainerResponse

class MaterialAssignmentBase(BaseModel):
    plan_id: int
    container_id: Optional[int] = None
    material_id: int
    sequence_number: Optional[int] = None
    planned_quantity: int = 0
    packed_quantity: int = 0
    actually_packed: int = 0
    small_box_quantity: int = 0
    category_type: Optional[str] = None
    source: Optional[str] = None
    sap_reference_box: Optional[str] = None
    list_version_notes: Optional[str] = None
    notes: Optional[str] = None

class MaterialAssignmentCreate(MaterialAssignmentBase):
    pass

class MaterialAssignmentUpdate(BaseModel):
    container_id: Optional[int] = None  # Added to support move operations
    sequence_number: Optional[int] = None
    planned_quantity: Optional[int] = None
    packed_quantity: Optional[int] = None
    actually_packed: Optional[int] = None
    small_box_quantity: Optional[int] = None
    category_type: Optional[str] = None
    source: Optional[str] = None
    sap_reference_box: Optional[str] = None
    list_version_notes: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[AssignmentStatus] = None

class MaterialAssignmentResponse(MaterialAssignmentBase):
    id: int
    status: AssignmentStatus
    assigned_by: Optional[int] = None
    assigned_at: Optional[datetime] = None
    material: Optional[MaterialResponse] = None
    container: Optional[ContainerResponse] = None

    class Config:
        from_attributes = True