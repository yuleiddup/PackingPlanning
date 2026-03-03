"""
导入历史记录 Schemas
定义导入历史的请求和响应数据模型
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List, Any
from datetime import datetime
from enum import Enum


class ImportStatusEnum(str, Enum):
    """导入状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"


class ImportTypeEnum(str, Enum):
    """导入类型枚举"""
    PACKING_LIST = "packing_list"
    CONTAINER_LIST = "container_list"
    MATERIALS_ONLY = "materials_only"
    FULL_IMPORT = "full_import"


# ==================== 基础 Schemas ====================

class ImportHistoryBase(BaseModel):
    """导入历史基础模型"""
    import_type: ImportTypeEnum = Field(..., description="导入类型")
    filename: str = Field(..., max_length=255, description="文件名")
    project_id: Optional[int] = Field(None, description="项目ID")
    packing_plan_id: Optional[int] = Field(None, description="装箱方案ID")
    notes: Optional[str] = Field(None, description="备注")


class ImportHistoryCreate(ImportHistoryBase):
    """创建导入历史记录"""
    user_id: int = Field(..., description="用户ID")
    file_path: Optional[str] = Field(None, max_length=500, description="文件路径")
    file_size: Optional[int] = Field(None, ge=0, description="文件大小")
    file_hash: Optional[str] = Field(None, max_length=64, description="文件哈希")
    import_config: Optional[Dict[str, Any]] = Field(None, description="导入配置")

    @field_validator('filename')
    @classmethod
    def validate_filename(cls, v):
        """验证文件名"""
        if not v or not v.strip():
            raise ValueError("文件名不能为空")
        # 检查文件扩展名
        allowed_extensions = ['.xlsx', '.xls', '.csv']
        if not any(v.lower().endswith(ext) for ext in allowed_extensions):
            raise ValueError(f"不支持的文件类型，仅支持: {', '.join(allowed_extensions)}")
        return v


class ImportHistoryUpdate(BaseModel):
    """更新导入历史记录"""
    status: Optional[ImportStatusEnum] = None
    total_records: Optional[int] = Field(None, ge=0)
    success_count: Optional[int] = Field(None, ge=0)
    failed_count: Optional[int] = Field(None, ge=0)
    skipped_count: Optional[int] = Field(None, ge=0)
    statistics: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[List[Dict[str, Any]]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time: Optional[int] = Field(None, ge=0)
    progress_percentage: Optional[int] = Field(None, ge=0, le=100)
    progress_message: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = None


class ImportHistoryResponse(ImportHistoryBase):
    """导入历史响应模型"""
    id: int
    status: ImportStatusEnum
    user_id: int
    file_size: Optional[int]
    file_hash: Optional[str]

    # 统计信息
    total_records: int
    success_count: int
    failed_count: int
    skipped_count: int
    success_rate: float = Field(..., description="成功率")

    # 详细信息
    statistics: Optional[Dict[str, Any]]
    error_message: Optional[str]

    # 进度信息
    progress_percentage: int
    progress_message: Optional[str]

    # 时间信息
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    execution_time: Optional[int]
    created_at: datetime
    updated_at: datetime

    # 状态标记
    is_completed: bool
    is_processing: bool

    class Config:
        from_attributes = True


class ImportHistoryDetailResponse(ImportHistoryResponse):
    """导入历史详细响应（包含完整错误详情）"""
    error_details: Optional[List[Dict[str, Any]]] = Field(None, description="详细错误列表")
    import_data_preview: Optional[List[Dict[str, Any]]] = Field(None, description="导入数据预览")
    import_config: Optional[Dict[str, Any]] = Field(None, description="导入配置")


# ==================== 统计 Schemas ====================

class ImportStatistics(BaseModel):
    """导入统计信息"""
    total_imports: int = Field(..., description="总导入次数")
    successful_imports: int = Field(..., description="成功导入次数")
    failed_imports: int = Field(..., description="失败导入次数")
    partial_imports: int = Field(..., description="部分成功次数")
    total_records_processed: int = Field(..., description="处理的总记录数")
    success_rate: float = Field(..., description="平均成功率")
    avg_execution_time: Optional[float] = Field(None, description="平均执行时间(秒)")


class UserImportStatistics(BaseModel):
    """用户导入统计"""
    user_id: int
    username: str
    total_imports: int
    successful_imports: int
    failed_imports: int
    total_records: int
    last_import_date: Optional[datetime]


class ProjectImportStatistics(BaseModel):
    """项目导入统计"""
    project_id: int
    project_code: str
    project_name: str
    total_imports: int
    total_records: int
    last_import_date: Optional[datetime]


# ==================== 查询 Schemas ====================

class ImportHistoryQuery(BaseModel):
    """导入历史查询参数"""
    user_id: Optional[int] = Field(None, description="用户ID")
    project_id: Optional[int] = Field(None, description="项目ID")
    packing_plan_id: Optional[int] = Field(None, description="装箱方案ID")
    import_type: Optional[ImportTypeEnum] = Field(None, description="导入类型")
    status: Optional[ImportStatusEnum] = Field(None, description="状态")
    start_date: Optional[datetime] = Field(None, description="开始日期")
    end_date: Optional[datetime] = Field(None, description="结束日期")
    filename_keyword: Optional[str] = Field(None, max_length=100, description="文件名关键字")

    # 分页参数
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(20, ge=1, le=100, description="每页数量")

    # 排序参数
    sort_by: str = Field("created_at", description="排序字段")
    sort_order: str = Field("desc", description="排序方向(asc/desc)")

    @field_validator('sort_order')
    @classmethod
    def validate_sort_order(cls, v):
        """验证排序方向"""
        if v.lower() not in ['asc', 'desc']:
            raise ValueError("排序方向必须是 'asc' 或 'desc'")
        return v.lower()


class ImportHistoryListResponse(BaseModel):
    """导入历史列表响应"""
    items: List[ImportHistoryResponse]
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页")
    page_size: int = Field(..., description="每页数量")
    total_pages: int = Field(..., description="总页数")


# ==================== 进度更新 Schema ====================

class ImportProgressUpdate(BaseModel):
    """导入进度更新"""
    import_history_id: int
    progress_percentage: int = Field(..., ge=0, le=100)
    progress_message: str = Field(..., max_length=500)
    current_records_processed: Optional[int] = Field(None, ge=0)


# ==================== 批量操作 Schema ====================

class BatchDeleteImportHistory(BaseModel):
    """批量删除导入历史"""
    ids: List[int] = Field(..., min_length=1, max_length=100, description="导入历史ID列表")


class BatchDeleteResponse(BaseModel):
    """批量删除响应"""
    success: bool
    deleted_count: int
    failed_ids: List[int] = []
    error_message: Optional[str] = None


# ==================== 导入重试 Schema ====================

class ImportRetryRequest(BaseModel):
    """导入重试请求"""
    import_history_id: int
    retry_failed_only: bool = Field(
        True,
        description="是否仅重试失败的记录"
    )
    import_config: Optional[Dict[str, Any]] = Field(
        None,
        description="新的导入配置（可选）"
    )


# ==================== 错误详情 Schema ====================

class ImportErrorDetail(BaseModel):
    """单个导入错误详情"""
    row: int = Field(..., description="行号")
    field: Optional[str] = Field(None, description="字段名")
    error: str = Field(..., description="错误消息")
    value: Optional[Any] = Field(None, description="错误值")


class ImportErrorSummary(BaseModel):
    """导入错误汇总"""
    import_history_id: int
    total_errors: int
    error_types: Dict[str, int] = Field(..., description="错误类型统计")
    sample_errors: List[ImportErrorDetail] = Field(..., description="错误样本（前10条）")
