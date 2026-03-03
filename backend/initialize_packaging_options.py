#!/usr/bin/env python3
"""
初始化包装方式和包装供方选项（作为独立的设置记录）
"""
import asyncio
from app.core.database import async_session
from app.models.settings import Setting, SettingType
from sqlalchemy import select

async def initialize_packaging_options():
    """初始化包装方式和包装供方选项作为独立的设置记录"""
    
    # 默认包装方式选项
    packaging_methods = [
        {"value": "木箱", "description": "传统木制包装箱，适用于重型设备"},
        {"value": "铁木箱", "description": "铁木混合材质包装箱，强度更高"},
        {"value": "盖板", "description": "简单盖板包装，适用于平整设备"},
        {"value": "纸箱", "description": "纸质包装箱，适用于轻型物品"},
        {"value": "裸装", "description": "不使用包装，直接运输"}
    ]
    
    # 默认包装供方选项
    packaging_suppliers = [
        {"value": "封闭装箱", "description": "密封式装箱服务"},
        {"value": "厂内装箱", "description": "工厂内部装箱服务"},
        {"value": "第三方物流", "description": "外包给专业物流公司"},
        {"value": "客户自提", "description": "客户自行安排装箱运输"}
    ]
    
    async with async_session() as db:
        try:
            # 检查是否已存在包装方式设置
            result = await db.execute(
                select(Setting).where(Setting.setting_type == SettingType.PACKAGING_METHOD)
            )
            existing_methods = result.scalars().all()
            
            if not existing_methods:
                # 创建包装方式设置记录
                for i, method in enumerate(packaging_methods):
                    method_setting = Setting(
                        key=f"packaging_method_{i+1}",
                        value=method["value"],
                        description=method["description"],
                        setting_type=SettingType.PACKAGING_METHOD,
                        is_active=True
                    )
                    db.add(method_setting)
                print(f"创建了 {len(packaging_methods)} 个包装方式选项")
            else:
                print(f"包装方式选项已存在 {len(existing_methods)} 个，跳过创建")
            
            # 检查是否已存在包装供方设置
            result = await db.execute(
                select(Setting).where(Setting.setting_type == SettingType.PACKAGING_SUPPLIER)
            )
            existing_suppliers = result.scalars().all()
            
            if not existing_suppliers:
                # 创建包装供方设置记录
                for i, supplier in enumerate(packaging_suppliers):
                    supplier_setting = Setting(
                        key=f"packaging_supplier_{i+1}",
                        value=supplier["value"],
                        description=supplier["description"],
                        setting_type=SettingType.PACKAGING_SUPPLIER,
                        is_active=True
                    )
                    db.add(supplier_setting)
                print(f"创建了 {len(packaging_suppliers)} 个包装供方选项")
            else:
                print(f"包装供方选项已存在 {len(existing_suppliers)} 个，跳过创建")
            
            await db.commit()
            print("包装选项初始化完成!")
            
        except Exception as e:
            await db.rollback()
            print(f"初始化包装选项失败: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(initialize_packaging_options())