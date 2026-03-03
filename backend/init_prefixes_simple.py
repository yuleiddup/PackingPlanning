#!/usr/bin/env python3
"""
使用原生SQL初始化默认容器前缀数据
"""

import asyncio
import sys
import os
from sqlalchemy import text

# 添加项目根目录到 Python 路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import async_session

# 默认容器前缀数据
DEFAULT_PREFIXES = [
    ("YMJ", "预埋件", "预埋件相关的容器前缀", 1),
    ("ZJ", "主机", "主机相关的容器前缀", 2),
    ("PTJ", "配套件", "配套件相关的容器前缀", 3),
    ("BS", "备件", "备件相关的容器前缀", 4),
    ("FS", "工具", "工具相关的容器前缀", 5),
    ("WJ", "文件", "文件相关的容器前缀", 6),
    ("GH", "消耗材料", "消耗材料相关的容器前缀", 7),
    ("ZCX", "主出线", "主出线相关的容器前缀", 8),
    ("RE", "补发", "补发相关的容器前缀", 9),
    ("LCJ", "励磁机", "励磁机相关的容器前缀", 10),
    ("JDH", "集电环", "集电环相关的容器前缀", 11),
    ("YXT", "油系统", "油系统相关的容器前缀", 12),
    ("SXT", "水系统", "水系统相关的容器前缀", 13),
    ("QXT", "氢系统", "氢系统相关的容器前缀", 14),
    ("QGD", "氢油水管道", "氢油水管道相关的容器前缀", 15),
    ("QYM", "氢油水预埋件", "氢油水预埋件相关的容器前缀", 16),
    ("LC", "励磁系统", "励磁系统相关的容器前缀", 17),
]

async def init_container_prefixes():
    """初始化容器前缀数据"""
    async with async_session() as db:
        try:
            # 检查表是否存在
            check_table_query = text("""
                SELECT COUNT(*) as count FROM information_schema.tables 
                WHERE table_schema = DATABASE() AND table_name = 'container_prefixes'
            """)
            result = await db.execute(check_table_query)
            table_exists = result.scalar() > 0
            
            if not table_exists:
                print("❌ container_prefixes 表不存在，请先运行数据库迁移")
                return False
            
            # 清空现有数据
            clear_query = text("DELETE FROM container_prefixes")
            await db.execute(clear_query)
            print("🗑️  已清空现有的容器前缀数据")
            
            # 插入新数据
            insert_query = text("""
                INSERT INTO container_prefixes (prefix, name, description, sort_order, created_by, is_active, created_at, updated_at)
                VALUES (:prefix, :name, :description, :sort_order, 1, 1, NOW(), NOW())
            """)
            
            for prefix, name, description, sort_order in DEFAULT_PREFIXES:
                await db.execute(insert_query, {
                    "prefix": prefix,
                    "name": name,
                    "description": description,
                    "sort_order": sort_order
                })
                print(f"✅ 创建容器前缀: {prefix} - {name}")
            
            await db.commit()
            
            # 验证结果
            count_query = text("SELECT COUNT(*) FROM container_prefixes")
            result = await db.execute(count_query)
            total = result.scalar()
            
            print(f"\n🎉 成功初始化 {total} 个容器前缀!")
            return True
            
        except Exception as e:
            await db.rollback()
            print(f"❌ 初始化失败: {e}")
            return False

if __name__ == "__main__":
    success = asyncio.run(init_container_prefixes())
    sys.exit(0 if success else 1)