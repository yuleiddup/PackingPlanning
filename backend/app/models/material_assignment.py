from sqlalchemy import Column, Integer, Text, Enum, DateTime, ForeignKey, func, String
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class AssignmentStatus(enum.Enum):
    ACTIVE = "active"
    DELETED = "deleted"

class MaterialAssignment(Base):
    __tablename__ = "material_assignments"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), index=True)
    container_id = Column(Integer, ForeignKey("containers.id"), index=True, nullable=True)
    material_id = Column(Integer, ForeignKey("materials.id"), index=True)
    sequence_number = Column(Integer)  # 序号
    planned_quantity = Column(Integer, default=0)  # 数量(原始BOM数量)
    packed_quantity = Column(Integer, default=0)  # 分箱数量
    actually_packed = Column(Integer, default=0)  # 已装箱数量
    small_box_quantity = Column(Integer, default=0)  # 小箱数量
    category_type = Column(String(50))  # 类别(0正常2直发)
    source = Column(String(100))  # 来源
    sap_reference_box = Column(String(100))  # 参考箱号SAP
    list_version_notes = Column(Text)  # 清单版本备注
    status = Column(Enum(AssignmentStatus), default=AssignmentStatus.ACTIVE)
    assigned_by = Column(Integer, ForeignKey("users.id"))
    assigned_at = Column(DateTime, server_default=func.now())
    notes = Column(Text)

    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="material_assignments")
    container = relationship("Container", back_populates="material_assignments")
    material = relationship("Material", back_populates="material_assignments")
    assigner = relationship("User", back_populates="material_assignments")