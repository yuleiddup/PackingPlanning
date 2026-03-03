#!/usr/bin/env python3
"""
Simple initialization script for container code rules and sort rules
"""

import asyncio
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from app.core.database import async_session
from sqlalchemy import text

async def initialize_rules():
    """Initialize container code rules and sort rules with default data"""
    
    async with async_session() as db:
        try:
            # Check if container_code_rules table exists and has data
            result = await db.execute(text("SELECT COUNT(*) FROM container_code_rules"))
            code_rules_count = result.scalar()
            
            if code_rules_count == 0:
                print("创建默认箱件编码规则...")
                
                # Insert default container code rules
                code_rules_sql = """
                INSERT INTO container_code_rules (name, prefix_pattern, number_format, `separator`, description, is_default, is_active, created_at, updated_at)
                VALUES 
                ('标准项目编码规则', '{project_code}-{category}', '001', '-', '使用项目代码和类别前缀的标准编码规则', true, true, NOW(), NOW()),
                ('简单编码规则', '{category}', '01', '', '仅使用类别前缀的简单编码规则', false, true, NOW(), NOW()),
                ('带年份编码规则', '{project_code}-{year}-{category}', '0001', '-', '包含年份信息的编码规则', false, true, NOW(), NOW()),
                ('详细编码规则', '{project_code}_{year}{month}_{category}', '001', '_', '包含项目、年月、类别的详细编码规则', false, true, NOW(), NOW())
                """
                await db.execute(text(code_rules_sql))
                print("成功创建 4 个默认箱件编码规则")
            else:
                print(f"已存在 {code_rules_count} 个箱件编码规则，跳过创建")
            
            # Check if container_sort_rules table exists and has data
            result = await db.execute(text("SELECT COUNT(*) FROM container_sort_rules"))
            sort_rules_count = result.scalar()
            
            if sort_rules_count == 0:
                print("创建默认箱件排序规则...")
                
                # Insert default container sort rules
                sort_rules_sql = """
                INSERT INTO container_sort_rules (name, pattern, priority, description, is_active, created_at, updated_at)
                VALUES 
                ('标准排序规则', 'ZJ,YMJ,PTJ,QXT,XZ,BS', 1, '按照主机(ZJ)、油门机(YMJ)、配套件(PTJ)、汽轮机(QXT)、箱子(XZ)、备件(BS)的标准顺序排序', true, NOW(), NOW()),
                ('字母顺序排序', 'BS,PTJ,QXT,XZ,YMJ,ZJ', 2, '按照首字母顺序排序', true, NOW(), NOW()),
                ('重要性排序', 'ZJ,YMJ,QXT,PTJ,XZ,BS', 3, '按照设备重要性排序，主要设备优先', true, NOW(), NOW()),
                ('自定义排序规则', 'YMJ,ZJ,QXT,PTJ,BS,XZ', 4, '用户自定义的排序规则，可根据项目需求调整', false, NOW(), NOW())
                """
                await db.execute(text(sort_rules_sql))
                print("成功创建 4 个默认箱件排序规则")
            else:
                print(f"已存在 {sort_rules_count} 个箱件排序规则，跳过创建")
            
            await db.commit()
            
            # Display created rules
            print("\n=== 箱件编码规则列表 ===")
            result = await db.execute(text("SELECT name, prefix_pattern, number_format, `separator`, is_default FROM container_code_rules WHERE is_active = 1"))
            code_rules = result.fetchall()
            for rule in code_rules:
                default_mark = " (默认)" if rule[4] else ""
                print(f"- {rule[0]}{default_mark}")
                print(f"  前缀模式: {rule[1]}")
                print(f"  编号格式: {rule[2]}")
                print(f"  分隔符: '{rule[3] or '无'}'")
                print()
            
            print("=== 箱件排序规则列表 ===")
            result = await db.execute(text("SELECT name, pattern, priority, is_active FROM container_sort_rules ORDER BY priority ASC"))
            sort_rules = result.fetchall()
            for rule in sort_rules:
                status = "启用" if rule[3] else "禁用"
                print(f"- {rule[0]} (优先级: {rule[2]}, 状态: {status})")
                print(f"  排序模式: {rule[1]}")
                print()
                
        except Exception as e:
            await db.rollback()
            print(f"初始化失败: {str(e)}")
            raise

if __name__ == "__main__":
    asyncio.run(initialize_rules())