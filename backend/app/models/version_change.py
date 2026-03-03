from sqlalchemy import Column, Integer, String, Text, DateTime, func, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class ChangeType(enum.Enum):
    MATERIAL_ADDED = "material_added"      # 物料新增
    MATERIAL_DELETED = "material_deleted"  # 物料删除
    MATERIAL_MOVED = "material_moved"      # 物料移动
    MATERIAL_UPDATED = "material_updated"  # 物料更新
    CONTAINER_ADDED = "container_added"    # 箱件新增
    CONTAINER_DELETED = "container_deleted" # 箱件删除
    CONTAINER_UPDATED = "container_updated" # 箱件更新

class VersionChange(Base):
    __tablename__ = "version_changes"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), nullable=False)  # 装箱方案ID
    from_version = Column(Integer, nullable=False)  # 源版本
    to_version = Column(Integer, nullable=False)    # 目标版本
    change_type = Column(Enum(ChangeType), nullable=False)  # 变更类型
    
    # 变更对象信息
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=True)  # 物料ID
    container_id = Column(Integer, ForeignKey("containers.id"), nullable=True)  # 箱件ID

    # 物料快照信息（用于物料删除后仍能显示物料信息）
    material_code = Column(String(100), nullable=True, comment='Material code snapshot')
    material_description = Column(String(500), nullable=True, comment='Material description snapshot')

    # 变更详情
    old_container_code = Column(String(100))  # 原箱件编号
    new_container_code = Column(String(100))  # 新箱件编号
    old_quantity = Column(Integer)            # 原数量
    new_quantity = Column(Integer)            # 新数量
    
    # 变更描述
    description = Column(Text)  # 变更描述
    remark = Column(Text)       # 备注信息
    
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())

    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="version_changes")
    material = relationship("Material")
    container = relationship("Container") 
    creator = relationship("User", back_populates="version_changes")

class PlanVersionHistory(Base):
    __tablename__ = "plan_version_history"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), nullable=False)
    version = Column(Integer, nullable=False)  # 版本号
    upgrade_reason = Column(Text)  # 升版原因
    upgrade_summary = Column(Text)  # 升版摘要
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())

    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="version_histories")
    creator = relationship("User", back_populates="version_histories")