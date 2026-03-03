from sqlalchemy import Column, Integer, String, Text, Enum, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class ProjectStatus(enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    COMPLETED = "COMPLETED"

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    project_code = Column(String(100), unique=True, index=True, nullable=False)  # 制造令/工号
    project_name = Column(String(200))
    description = Column(Text)
    factory = Column(String(50))  # 工厂
    status = Column(Enum(ProjectStatus), default=ProjectStatus.ACTIVE)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # 创建者
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    packing_plans = relationship("PackingPlan", back_populates="project")
    materials = relationship("Material", back_populates="project")
    import_histories = relationship("ImportHistory", back_populates="project")
    creator = relationship("User", foreign_keys=[created_by])