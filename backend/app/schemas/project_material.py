"""
项目物料对比和导出相关的 Schema 定义
"""
from pydantic import BaseModel
from typing import Optional, List


# ==================== 项目物料对比 Schema ====================

class ProjectMaterialDifference(BaseModel):
    """单个物料的对比差异"""
    material_id: Optional[int] = None
    material_code: str
    part_drawing: Optional[str] = None
    component_drawing: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None

    # 源项目数据
    quantity_source: Optional[int] = None
    weight_source: Optional[float] = None
    notes_source: Optional[str] = None

    # 目标项目数据
    quantity_target: Optional[int] = None
    weight_target: Optional[float] = None
    notes_target: Optional[str] = None

    # 差异类型: added, removed, modified, identical
    difference_type: str
    # 变更的字段列表
    changed_fields: Optional[List[str]] = None


class ProjectMaterialComparisonSummary(BaseModel):
    """对比摘要统计"""
    materials_added: int = 0      # 仅在目标项目
    materials_removed: int = 0    # 仅在源项目
    materials_modified: int = 0   # 两边都有但不同
    materials_identical: int = 0  # 完全相同


class ProjectInfo(BaseModel):
    """项目基本信息"""
    id: int
    project_code: str
    project_name: str
    material_count: int


class ProjectMaterialComparisonResponse(BaseModel):
    """项目物料对比响应"""
    source_project: ProjectInfo
    target_project: ProjectInfo
    differences: List[ProjectMaterialDifference]
    summary: ProjectMaterialComparisonSummary


# ==================== 物料同步决策 Schema ====================

class MaterialSyncDecision(BaseModel):
    """单个物料的同步决策"""
    material_code: str
    difference_type: str  # added, removed, modified
    decision: str  # use_source, use_target, use_source_qty, use_target_qty, skip
    custom_quantity: Optional[int] = None


class ApplyMaterialSyncRequest(BaseModel):
    """应用物料同步的请求"""
    source_project_id: int
    target_project_id: int
    decisions: List[MaterialSyncDecision]


class ApplyMaterialSyncResponse(BaseModel):
    """应用物料同步的响应"""
    success: bool
    materials_added: int
    materials_deleted: int
    materials_modified: int
    message: str


# ==================== 物料复制 Schema ====================

class CopyMaterialsRequest(BaseModel):
    """物料复制请求"""
    source_project_id: int
    target_project_id: int
    overwrite_existing: bool = False  # 是否覆盖目标项目中已存在的同名物料


class CopyMaterialsResponse(BaseModel):
    """物料复制响应"""
    success: bool
    materials_copied: int
    materials_skipped: int
    materials_overwritten: int
    message: str


# ==================== 物料导出 Schema ====================

class MaterialExportRequest(BaseModel):
    """物料导出请求"""
    project_id: Optional[int] = None
    include_fields: Optional[List[str]] = None  # 可选：指定导出字段
    format: str = "xlsx"  # xlsx 或 xls
