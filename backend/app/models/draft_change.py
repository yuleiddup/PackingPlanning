from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Index, func
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class DraftChangeType(enum.Enum):
    """草稿变更类型枚举"""
    # 物料操作
    MATERIAL_CREATED = "material_created"
    MATERIAL_UPDATED = "material_updated"
    MATERIAL_DELETED = "material_deleted"

    # 分配关系操作
    ASSIGNMENT_CREATED = "assignment_created"
    ASSIGNMENT_UPDATED = "assignment_updated"
    ASSIGNMENT_DELETED = "assignment_deleted"
    ASSIGNMENT_MOVED = "assignment_moved"

    # 箱件操作
    CONTAINER_CREATED = "container_created"
    CONTAINER_UPDATED = "container_updated"
    CONTAINER_DELETED = "container_deleted"

    # 批量操作
    BATCH_IMPORT = "batch_import"

class DraftChange(Base):
    """草稿变更记录模型

    记录装箱方案在草稿状态下的所有变更操作，包括物料、分配关系和箱件的增删改。
    用于生成 changelog 和审计追踪。
    """
    __tablename__ = "draft_changes"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), nullable=False, index=True)

    # 变更类型
    change_type = Column(Enum(DraftChangeType), nullable=False)

    # 变更对象信息
    entity_type = Column(String(50))  # 'material', 'assignment', 'container', 'batch'
    entity_id = Column(Integer)  # 对象ID（可能为null，如已删除或批量操作）

    # 变更数据（JSON格式存储完整的前后状态）
    old_data = Column(JSON)  # 变更前数据
    new_data = Column(JSON)  # 变更后数据

    # 变更描述（自动生成）
    description = Column(Text)  # 人类可读的变更描述

    # 审计信息
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now(), index=True)

    # 是否已归档（发布后标记）
    is_archived = Column(Integer, default=0)  # 0-未归档，1-已归档
    # 归档时的版本号（用于区分不同版本的变更）
    archived_at_version = Column(String(20), nullable=True, comment='归档时的版本号')

    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="draft_changes")
    creator = relationship("User", back_populates="draft_changes")

    # 复合索引：优化查询性能
    __table_args__ = (
        Index('idx_plan_created', 'plan_id', 'created_at'),
        Index('idx_plan_type', 'plan_id', 'change_type'),
    )

    def __repr__(self):
        return f"<DraftChange(id={self.id}, plan_id={self.plan_id}, type={self.change_type.value})>"
