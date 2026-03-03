from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.project import ProjectStatus

class ProjectBase(BaseModel):
    project_code: str
    project_name: Optional[str] = None
    description: Optional[str] = None
    factory: Optional[str] = None
    status: ProjectStatus = ProjectStatus.ACTIVE

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    project_code: Optional[str] = None
    project_name: Optional[str] = None
    description: Optional[str] = None
    factory: Optional[str] = None
    status: Optional[ProjectStatus] = None

class ProjectResponse(ProjectBase):
    id: int
    created_by: Optional[int] = None
    created_by_name: Optional[str] = None  # 创建者名称
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True  # 使用枚举的值而不是名称

class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    size: int
    pages: int