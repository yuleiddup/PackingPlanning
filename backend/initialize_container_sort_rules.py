#!/usr/bin/env python3
"""
Initialize container sort rules with default data
"""

import asyncio
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from app.core.database import get_db, async_session
from app.models.settings import ContainerSortRule
from sqlalchemy import select

async def initialize_container_sort_rules():
    """Initialize container sort rules with default data"""
    
    async with async_session() as db:
        try:
            # Check if there are already rules
            query = select(ContainerSortRule)
            result = await db.execute(query)
            existing_rules = result.scalars().all()
            
            if existing_rules:
                print(f"已存在 {len(existing_rules)} 个箱件排序规则，跳过初始化")
                return
            
            # Create default container sort rules
            # Based on the categories found in the codebase: YMJ, ZJ, PTJ, QXT, BS, XZ
            default_rules = [
                {
                    "name": "标准排序规则",
                    "pattern": "ZJ,YMJ,PTJ,QXT,XZ,BS",
                    "priority": 1,
                    "description": "按照主机(ZJ)、油门机(YMJ)、配套件(PTJ)、汽轮机(QXT)、箱子(XZ)、备件(BS)的标准顺序排序",
                    "is_active": True
                },
                {
                    "name": "字母顺序排序",
                    "pattern": "BS,PTJ,QXT,XZ,YMJ,ZJ",
                    "priority": 2,
                    "description": "按照首字母顺序排序",
                    "is_active": True
                },
                {
                    "name": "重要性排序",
                    "pattern": "ZJ,YMJ,QXT,PTJ,XZ,BS",
                    "priority": 3,
                    "description": "按照设备重要性排序，主要设备优先",
                    "is_active": True
                },
                {
                    "name": "自定义排序规则",
                    "pattern": "YMJ,ZJ,QXT,PTJ,BS,XZ",
                    "priority": 4,
                    "description": "用户自定义的排序规则，可根据项目需求调整",
                    "is_active": False
                }
            ]
            
            # Create rules
            for rule_data in default_rules:
                rule = ContainerSortRule(**rule_data)
                db.add(rule)
            
            await db.commit()
            print(f"成功创建 {len(default_rules)} 个默认箱件排序规则")
            
            # Display created rules
            query = select(ContainerSortRule).where(ContainerSortRule.is_active == True).order_by(ContainerSortRule.priority.asc())
            result = await db.execute(query)
            rules = result.scalars().all()
            
            print("\n创建的排序规则列表:")
            for rule in rules:
                status = "启用" if rule.is_active else "禁用"
                print(f"- {rule.name} (优先级: {rule.priority}, 状态: {status})")
                print(f"  排序模式: {rule.pattern}")
                print(f"  描述: {rule.description}")
                print()
                
        except Exception as e:
            await db.rollback()
            print(f"初始化失败: {str(e)}")
            raise

if __name__ == "__main__":
    asyncio.run(initialize_container_sort_rules())