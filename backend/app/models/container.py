from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.types import Numeric
from sqlalchemy.orm import relationship
from app.core.database import Base

class Container(Base):
    __tablename__ = "containers"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), index=True)
    sequence_number = Column(Integer)  # 序号
    batch_number = Column(String(50))  # 批次
    container_code = Column(String(100), index=True)  # 箱号
    container_name = Column(String(200))  # 箱名称
    packing_drawing = Column(String(100))  # 装箱图图号
    packaging_supplier = Column(String(200))  # 包装供方
    packaging_method = Column(String(100))  # 包装方式
    length = Column(Numeric(10, 2))  # 长
    width = Column(Numeric(10, 2))  # 宽
    height = Column(Numeric(10, 2))  # 高
    dimension_unit = Column(String(10), server_default='mm')  # 尺寸单位 (mm/cm/m)
    net_weight = Column(Numeric(12, 3))  # 净重
    gross_weight = Column(Numeric(12, 3))  # 毛重
    weight_unit = Column(String(10), server_default='kg')  # 重量单位 (kg/t)
    notes = Column(Text)  # 备注
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 复合唯一约束：同一方案内箱号唯一
    __table_args__ = (
        UniqueConstraint('plan_id', 'container_code', name='uq_container_plan_code'),
    )

    # 关联关系
    packing_plan = relationship("PackingPlan", back_populates="containers")
    material_assignments = relationship("MaterialAssignment", back_populates="container")