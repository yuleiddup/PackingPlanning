#!/usr/bin/env python3
"""
Initialize container code rules with default data
"""

import asyncio
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from app.core.database import get_db, async_session
from app.models.settings import ContainerCodeRule
from sqlalchemy import select

async def initialize_container_code_rules():
    """Initialize container code rules with default data"""
    
    async with async_session() as db:
        try:
            # Check if there are already rules
            query = select(ContainerCodeRule)
            result = await db.execute(query)
            existing_rules = result.scalars().all()
            
            if existing_rules:
                print(f"已存在 {len(existing_rules)} 个箱件编码规则，跳过初始化")
                return
            
            # Create default container code rules
            default_rules = [
                {
                    "name": "标准项目编码规则",
                    "prefix_pattern": "{project_code}-{category}",
                    "number_format": "001",
                    "separator": "-",
                    "description": "使用项目代码和类别前缀的标准编码规则",
                    "is_default": True,
                    "is_active": True
                },
                {
                    "name": "简单编码规则",
                    "prefix_pattern": "{category}",
                    "number_format": "01",
                    "separator": "",
                    "description": "仅使用类别前缀的简单编码规则",
                    "is_default": False,
                    "is_active": True
                },
                {
                    "name": "带年份编码规则",
                    "prefix_pattern": "{project_code}-{year}-{category}",
                    "number_format": "0001",
                    "separator": "-",
                    "description": "包含年份信息的编码规则",
                    "is_default": False,
                    "is_active": True
                },
                {
                    "name": "详细编码规则",
                    "prefix_pattern": "{project_code}_{year}{month}_{category}",
                    "number_format": "001",
                    "separator": "_",
                    "description": "包含项目、年月、类别的详细编码规则",
                    "is_default": False,
                    "is_active": True
                }
            ]
            
            # Create rules
            for rule_data in default_rules:
                rule = ContainerCodeRule(**rule_data)
                db.add(rule)
            
            await db.commit()
            print(f"成功创建 {len(default_rules)} 个默认箱件编码规则")
            
            # Display created rules
            query = select(ContainerCodeRule).where(ContainerCodeRule.is_active == True)
            result = await db.execute(query)
            rules = result.scalars().all()
            
            print("\n创建的规则列表:")
            for rule in rules:
                default_mark = " (默认)" if rule.is_default else ""
                print(f"- {rule.name}{default_mark}")
                print(f"  前缀模式: {rule.prefix_pattern}")
                print(f"  编号格式: {rule.number_format}")
                print(f"  分隔符: '{rule.separator}' 或 '{rule.separator or '无'}'")
                print(f"  描述: {rule.description}")
                print()
                
        except Exception as e:
            await db.rollback()
            print(f"初始化失败: {str(e)}")
            raise

if __name__ == "__main__":
    asyncio.run(initialize_container_code_rules())