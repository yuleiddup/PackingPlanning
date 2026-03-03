from sqlalchemy import Column, Integer, String, Boolean, DateTime, func, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class ContainerPrefix(Base):
    __tablename__ = "container_prefixes"

    id = Column(Integer, primary_key=True, index=True)
    prefix = Column(String(10), unique=True, index=True, nullable=False)  # 前缀代码，如 YMJ, ZJ, WJ
    name = Column(String(100), nullable=False)  # 前缀名称，如 "油门机", "主机", "外协件"
    description = Column(String(500))  # 描述
    is_active = Column(Boolean, default=True)  # 是否启用
    sort_order = Column(Integer, default=0)  # 排序顺序，数字越小越靠前
    created_by = Column(Integer, ForeignKey("users.id"))  # 创建者
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    creator = relationship("User")