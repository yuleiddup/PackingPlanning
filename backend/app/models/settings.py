from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, func, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum

class SettingType(enum.Enum):
    CONTAINER_SORT_RULE = "container_sort_rule"
    CONTAINER_CODE_RULE = "container_code_rule"
    SYSTEM_CONFIG = "system_config"
    PACKAGING_METHOD = "packaging_method"
    PACKAGING_SUPPLIER = "packaging_supplier"
    UNIT = "unit"  # 单位（已废弃，使用 UNIT_MAPPING）
    CHINESE_UNIT = "chinese_unit"  # 中文单位（已废弃，使用 UNIT_MAPPING）
    UNIT_MAPPING = "unit_mapping"  # 单位对照（英文-中文）
    FACTORY = "factory"  # 工厂列表
    PACKING_PLAN_CONFIG = "packing_plan_config"  # 装箱方案设置

class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)  # 设置键名
    value = Column(Text)  # 设置值
    description = Column(String(500))  # 设置描述
    setting_type = Column(Enum(SettingType), nullable=False)  # 设置类型
    is_active = Column(Boolean, default=True)  # 是否启用
    created_by = Column(Integer, ForeignKey("users.id"))  # 创建者
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    creator = relationship("User", back_populates="created_settings")

class ContainerSortRule(Base):
    __tablename__ = "container_sort_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # 规则名称
    pattern = Column(String(200), nullable=False)  # 排序模式，如 "ZJ,YMJ,XZ"
    priority = Column(Integer, default=0)  # 优先级，数字越小优先级越高
    description = Column(String(500))  # 规则描述
    is_active = Column(Boolean, default=True)  # 是否启用
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    creator = relationship("User")

class ContainerCodeRule(Base):
    __tablename__ = "container_code_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # 规则名称
    pattern_data = Column(JSON)  # 拖拽编辑器生成的模式数据（JSON数组）
    prefix_pattern = Column(String(50))  # 前缀模式（已废弃，保留兼容）
    number_format = Column(String(20), default="001")  # 编号格式（已废弃，保留兼容）
    separator = Column(String(10), default="-")  # 分隔符（已废弃，保留兼容）
    description = Column(String(500))  # 规则描述
    is_default = Column(Boolean, default=False)  # 是否为默认规则
    is_active = Column(Boolean, default=True)  # 是否启用
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系
    creator = relationship("User")