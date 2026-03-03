#!/usr/bin/env python3
"""
初始化包装方式和包装供方设置
"""
import asyncio
from app.core.database import async_session
from app.models.settings import Setting, SettingType
from sqlalchemy import select
import json

async def initialize_packaging_settings():
    """初始化包装方式和包装供方的设置选项"""
    
    # 默认包装方式选项
    packaging_methods = [
        "木箱",
        "铁木箱", 
        "盖板",
        "纸箱",
        "裸装"
    ]
    
    # 默认包装供方选项
    packaging_suppliers = [
        "封闭装箱",
        "厂内装箱"
    ]
    
    async with async_session() as db:
        try:
            # 检查是否已存在包装方式设置
            result = await db.execute(
                select(Setting).where(
                    Setting.setting_type == SettingType.PACKAGING_METHOD,
                    Setting.key == "packaging_method_options"
                )
            )
            existing_method = result.scalar_one_or_none()
            
            if not existing_method:
                # 创建包装方式设置
                method_setting = Setting(
                    key="packaging_method_options",
                    value=json.dumps(packaging_methods, ensure_ascii=False),
                    description="包装方式选项配置",
                    setting_type=SettingType.PACKAGING_METHOD,
                    is_active=True
                )
                db.add(method_setting)
                print(f"创建包装方式设置，包含 {len(packaging_methods)} 个选项")
            else:
                print("包装方式设置已存在，跳过创建")
            
            # 检查是否已存在包装供方设置
            result = await db.execute(
                select(Setting).where(
                    Setting.setting_type == SettingType.PACKAGING_SUPPLIER,
                    Setting.key == "packaging_supplier_options"
                )
            )
            existing_supplier = result.scalar_one_or_none()
            
            if not existing_supplier:
                # 创建包装供方设置
                supplier_setting = Setting(
                    key="packaging_supplier_options",
                    value=json.dumps(packaging_suppliers, ensure_ascii=False),
                    description="包装供方选项配置",
                    setting_type=SettingType.PACKAGING_SUPPLIER,
                    is_active=True
                )
                db.add(supplier_setting)
                print(f"创建包装供方设置，包含 {len(packaging_suppliers)} 个选项")
            else:
                print("包装供方设置已存在，跳过创建")
            
            await db.commit()
            print("包装设置初始化完成!")
            
        except Exception as e:
            await db.rollback()
            print(f"初始化包装设置失败: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(initialize_packaging_settings())