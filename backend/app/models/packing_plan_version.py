from sqlalchemy import Column, Integer, String, Text, Enum, DateTime, ForeignKey, func, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class VersionStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"

class PackingPlanVersion(Base):
    __tablename__ = "packing_plan_versions"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), nullable=False)
    version = Column(String(20), nullable=False)
    status = Column(Enum(VersionStatus), default=VersionStatus.DRAFT)
    upgrade_remark = Column(Text)  # 升版备注
    snapshot_data = Column(JSON)  # 存储该版本的快照数据（容器、物料等）
    changelog_summary = Column(JSON)  # 草稿变更汇总（发布时生成）
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())
    
    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="plan_versions")
    creator = relationship("User", foreign_keys=[created_by], overlaps="created_plan_versions")
    
    # 创建唯一约束：一个方案的版本号必须唯一
    __table_args__ = (
        {"sqlite_autoincrement": True},
    )