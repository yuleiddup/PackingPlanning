from sqlalchemy import Column, Integer, String, Text, Enum, DateTime, ForeignKey, func, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class PlanStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published" 
    ARCHIVED = "archived"

class PackingPlan(Base):
    __tablename__ = "packing_plans"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), index=True)
    plan_code = Column(String(100), unique=True, index=True, nullable=False)
    plan_name = Column(String(200))
    version = Column(String(20))
    status = Column(Enum(PlanStatus), default=PlanStatus.DRAFT)
    notes = Column(Text)
    # Workflow personnel fields (text fields for names)
    preparer = Column(String(100), nullable=True, comment='编制人员')
    checker = Column(String(100), nullable=True, comment='校对人员')
    reviewer = Column(String(100), nullable=True, comment='审核人员')
    approver_name = Column(String(100), nullable=True, comment='批准人员')
    created_by = Column(Integer, ForeignKey("users.id"))
    approved_by = Column(Integer, ForeignKey("users.id"))
    deleted_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    deleted_at = Column(DateTime)
    published_at = Column(DateTime, nullable=True)
    # 箱号冻结设置：None=继承全局设置，True=冻结，False=不冻结
    freeze_container_codes = Column(Boolean, nullable=True, default=None, comment='箱号冻结设置（null=继承全局，true=冻结，false=不冻结）')

    # 关联关系
    project = relationship("Project", back_populates="packing_plans")
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_plans")
    approver = relationship("User", foreign_keys=[approved_by], back_populates="approved_plans")
    deleter = relationship("User", foreign_keys=[deleted_by])
    containers = relationship("Container", back_populates="packing_plan")
    material_assignments = relationship("MaterialAssignment", back_populates="packing_plan")
    # 旧版本管理系统（保持兼容性）
    plan_versions = relationship("PackingPlanVersion", back_populates="packing_plan")
    # 新版本管理系统
    version_histories = relationship("PlanVersionHistory", back_populates="packing_plan")
    version_changes = relationship("VersionChange", back_populates="packing_plan")
    # 导入历史记录
    import_histories = relationship("ImportHistory", back_populates="packing_plan")
    # 草稿变更记录
    draft_changes = relationship("DraftChange", back_populates="packing_plan")