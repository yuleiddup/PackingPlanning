from sqlalchemy import Column, Integer, String, Text, DateTime, func, ForeignKey, UniqueConstraint
from sqlalchemy.types import Numeric
from sqlalchemy.orm import relationship
from app.core.database import Base

class Material(Base):
    __tablename__ = "materials"
    __table_args__ = (
        UniqueConstraint('material_code', 'project_id', name='uq_material_code_project'),
    )

    id = Column(Integer, primary_key=True, index=True)
    material_code = Column(String(100), index=True, nullable=False)  # 物料号
    part_drawing = Column(String(100))  # 零件图号
    component_drawing = Column(String(100))  # 组件图号
    part_sequence = Column(String(50))  # 零件序号
    description = Column(Text)  # 物料描述
    english_description = Column(Text)  # 物料英文描述
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)  # 所属项目
    specification = Column(String(500))
    unit = Column(String(20))  # 单位
    chinese_unit = Column(String(20))  # 中文单位
    category = Column(String(100), index=True)  # 部套
    weight = Column(Numeric(10, 3))  # 单重
    dimensions = Column(String(100))
    sap_reference = Column(String(100))
    factory = Column(String(50))  # 工厂
    total_quantity = Column(Integer, default=0)  # 数量
    notes = Column(Text)  # 物料备注信息
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    project = relationship("Project", back_populates="materials")
    material_assignments = relationship("MaterialAssignment", back_populates="material")