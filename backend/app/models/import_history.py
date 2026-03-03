"""
导入历史记录数据模型
记录Excel导入操作的历史、进度和结果
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Enum, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy import func
from app.core.database import Base
import enum


class ImportStatus(enum.Enum):
    """导入状态枚举"""
    PENDING = "pending"           # 等待处理
    PROCESSING = "processing"     # 处理中
    COMPLETED = "completed"       # 完成
    FAILED = "failed"             # 失败
    CANCELLED = "cancelled"       # 已取消
    PARTIAL = "partial"           # 部分成功


class ImportType(enum.Enum):
    """导入类型枚举"""
    PACKING_LIST = "packing_list"         # 完整装箱清单
    CONTAINER_LIST = "container_list"     # 容器列表
    MATERIALS_ONLY = "materials_only"     # 仅物料
    FULL_IMPORT = "full_import"           # 完整导入（物料+容器+分配）


class ImportHistory(Base):
    """
    导入历史记录表

    记录所有Excel导入操作的完整历史，包括：
    - 导入元数据（用户、时间、文件）
    - 导入结果统计
    - 错误信息
    - 导入数据详情
    """
    __tablename__ = "import_history"

    # 索引定义
    __table_args__ = (
        Index('idx_import_history_user', 'user_id'),
        Index('idx_import_history_project', 'project_id'),
        Index('idx_import_history_status', 'status'),
        Index('idx_import_history_created', 'created_at'),
        Index('idx_import_history_type', 'import_type'),
    )

    # 主键
    id = Column(Integer, primary_key=True, index=True)

    # 导入元数据
    import_type = Column(
        Enum(ImportType),
        nullable=False,
        comment="导入类型"
    )

    status = Column(
        Enum(ImportStatus),
        default=ImportStatus.PENDING,
        nullable=False,
        index=True,
        comment="导入状态"
    )

    # 关联信息
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        comment="执行导入的用户ID"
    )

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=True,
        comment="关联项目ID"
    )

    packing_plan_id = Column(
        Integer,
        ForeignKey("packing_plans.id"),
        nullable=True,
        comment="关联装箱方案ID"
    )

    # 文件信息
    filename = Column(
        String(255),
        nullable=False,
        comment="导入文件名"
    )

    file_path = Column(
        String(500),
        nullable=True,
        comment="文件存储路径"
    )

    file_size = Column(
        Integer,
        nullable=True,
        comment="文件大小（字节）"
    )

    file_hash = Column(
        String(64),
        nullable=True,
        index=True,
        comment="文件MD5哈希值（用于去重）"
    )

    # 导入结果统计
    total_records = Column(
        Integer,
        default=0,
        comment="总记录数"
    )

    success_count = Column(
        Integer,
        default=0,
        comment="成功导入数量"
    )

    failed_count = Column(
        Integer,
        default=0,
        comment="失败数量"
    )

    skipped_count = Column(
        Integer,
        default=0,
        comment="跳过数量"
    )

    # 详细统计（JSON格式）
    statistics = Column(
        JSON,
        nullable=True,
        comment="详细统计信息（材料数、容器数、分配数等）"
    )

    # 示例：
    # {
    #     "materials": {"total": 100, "success": 95, "failed": 5},
    #     "containers": {"total": 20, "success": 20, "failed": 0},
    #     "assignments": {"total": 100, "success": 90, "failed": 10}
    # }

    # 错误信息
    error_message = Column(
        Text,
        nullable=True,
        comment="错误消息"
    )

    error_details = Column(
        JSON,
        nullable=True,
        comment="详细错误列表"
    )

    # 示例：
    # [
    #     {"row": 5, "field": "material_code", "error": "编码格式错误"},
    #     {"row": 10, "field": "quantity", "error": "数量必须为正数"}
    # ]

    # 导入数据详情（可选，用于审计）
    import_data_preview = Column(
        JSON,
        nullable=True,
        comment="导入数据预览（前10条）"
    )

    # 执行信息
    started_at = Column(
        DateTime,
        nullable=True,
        comment="开始时间"
    )

    completed_at = Column(
        DateTime,
        nullable=True,
        comment="完成时间"
    )

    execution_time = Column(
        Integer,
        nullable=True,
        comment="执行时间（毫秒）"
    )

    # 进度信息（用于异步处理）
    progress_percentage = Column(
        Integer,
        default=0,
        comment="进度百分比（0-100）"
    )

    progress_message = Column(
        String(500),
        nullable=True,
        comment="进度消息"
    )

    # 配置信息
    import_config = Column(
        JSON,
        nullable=True,
        comment="导入配置（映射规则、验证选项等）"
    )

    # 示例：
    # {
    #     "skip_duplicates": true,
    #     "auto_create_containers": false,
    #     "validation_strict": true,
    #     "column_mapping": {...}
    # }

    # 备注
    notes = Column(
        Text,
        nullable=True,
        comment="备注信息"
    )

    # 时间戳
    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间"
    )

    # 关联关系
    user = relationship("User", back_populates="import_histories")
    project = relationship("Project", back_populates="import_histories")
    packing_plan = relationship("PackingPlan", back_populates="import_histories")

    def __repr__(self):
        return (
            f"<ImportHistory(id={self.id}, "
            f"type={self.import_type.value}, "
            f"status={self.status.value}, "
            f"user_id={self.user_id})>"
        )

    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_records == 0:
            return 0.0
        return (self.success_count / self.total_records) * 100

    @property
    def is_completed(self) -> bool:
        """是否已完成"""
        return self.status in [ImportStatus.COMPLETED, ImportStatus.FAILED, ImportStatus.PARTIAL]

    @property
    def is_processing(self) -> bool:
        """是否处理中"""
        return self.status == ImportStatus.PROCESSING

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'import_type': self.import_type.value,
            'status': self.status.value,
            'user_id': self.user_id,
            'project_id': self.project_id,
            'packing_plan_id': self.packing_plan_id,
            'filename': self.filename,
            'file_size': self.file_size,
            'total_records': self.total_records,
            'success_count': self.success_count,
            'failed_count': self.failed_count,
            'skipped_count': self.skipped_count,
            'success_rate': self.success_rate,
            'statistics': self.statistics,
            'error_message': self.error_message,
            'progress_percentage': self.progress_percentage,
            'progress_message': self.progress_message,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'execution_time': self.execution_time,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
