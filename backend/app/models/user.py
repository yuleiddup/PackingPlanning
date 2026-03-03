from sqlalchemy import Column, Integer, String, Enum, DateTime, func
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class UserRole(enum.Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    OPERATOR = "operator"
    VIEWER = "viewer"

class UserStatus(enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(Enum(UserRole), default=UserRole.OPERATOR)
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    created_plans = relationship("PackingPlan", foreign_keys="[PackingPlan.created_by]", back_populates="creator")
    approved_plans = relationship("PackingPlan", foreign_keys="[PackingPlan.approved_by]", back_populates="approver")
    material_assignments = relationship("MaterialAssignment", back_populates="assigner")
    created_settings = relationship("Setting", back_populates="creator")
    # 版本管理系统
    created_plan_versions = relationship("PackingPlanVersion", foreign_keys="[PackingPlanVersion.created_by]", back_populates="creator")
    version_changes = relationship("VersionChange", back_populates="creator")
    version_histories = relationship("PlanVersionHistory", back_populates="creator")
    # 导入历史记录
    import_histories = relationship("ImportHistory", back_populates="user")
    # 草稿变更记录
    draft_changes = relationship("DraftChange", back_populates="creator")