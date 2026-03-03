from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class BoxCodeRule(Base):
    """箱号编码规则"""
    __tablename__ = "box_code_rules"

    id = Column(Integer, primary_key=True, index=True)
    rule_name = Column(String(100), nullable=False)  # 规则名称
    prefix_code = Column(String(20), nullable=False)  # 前缀代码
    description = Column(Text)  # 规则描述
    pattern = Column(String(200))  # 编码模式，如：{prefix}-{sequence:02d}/{total:02d}-{batch}/{count}
    is_active = Column(Boolean, default=True)  # 是否启用
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())