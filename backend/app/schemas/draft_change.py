"""
Draft Change Schemas - 草稿变更记录的 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from app.models.draft_change import DraftChangeType


class DraftChangeBase(BaseModel):
    """草稿变更基础模型"""
    plan_id: int = Field(..., description="装箱方案ID")
    change_type: DraftChangeType = Field(..., description="变更类型")
    entity_type: Optional[str] = Field(None, description="实体类型: material, assignment, container, batch")
    entity_id: Optional[int] = Field(None, description="实体ID")
    old_data: Optional[Dict[str, Any]] = Field(None, description="变更前数据")
    new_data: Optional[Dict[str, Any]] = Field(None, description="变更后数据")
    description: Optional[str] = Field(None, description="变更描述")


class DraftChangeCreate(DraftChangeBase):
    """创建草稿变更记录"""
    pass


class DraftChangeResponse(DraftChangeBase):
    """草稿变更记录响应"""
    id: int
    created_by: Optional[int]
    created_by_name: Optional[str] = None
    created_at: datetime
    is_archived: int

    class Config:
        from_attributes = True


class DraftChangeQuery(BaseModel):
    """草稿变更查询参数"""
    plan_id: int = Field(..., description="装箱方案ID")
    change_type: Optional[DraftChangeType] = Field(None, description="变更类型筛选")
    entity_type: Optional[str] = Field(None, description="实体类型筛选")
    operation: Optional[str] = Field(None, description="操作类型筛选 (created, updated, deleted, moved)")
    start_date: Optional[datetime] = Field(None, description="开始时间")
    end_date: Optional[datetime] = Field(None, description="结束时间")
    is_archived: Optional[int] = Field(None, description="是否已归档")
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(50, ge=1, le=200, description="每页数量")


class DraftChangeListResponse(BaseModel):
    """草稿变更列表响应"""
    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页")
    page_size: int = Field(..., description="每页数量")
    items: List[DraftChangeResponse] = Field(..., description="变更记录列表")


class ChangelogSummary(BaseModel):
    """变更汇总摘要"""
    materials: Dict[str, int] = Field(
        default_factory=lambda: {"added": 0, "updated": 0, "deleted": 0},
        description="物料变更统计"
    )
    containers: Dict[str, int] = Field(
        default_factory=lambda: {"added": 0, "updated": 0, "deleted": 0},
        description="箱件变更统计"
    )
    assignments: Dict[str, int] = Field(
        default_factory=lambda: {"created": 0, "moved": 0, "updated": 0, "deleted": 0},
        description="分配关系变更统计"
    )
    highlights: List[str] = Field(default_factory=list, description="变更亮点")
    total_changes: int = Field(0, description="总变更数")


class ChangelogResponse(BaseModel):
    """Changelog 响应"""
    plan_id: int
    summary: ChangelogSummary
    generated_at: datetime
