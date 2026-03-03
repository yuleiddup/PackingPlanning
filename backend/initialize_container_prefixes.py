#!/usr/bin/env python3
"""
初始化默认容器前缀数据
"""

import asyncio
import sys
import os
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

# 添加项目根目录到 Python 路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import async_session
from app.models.container_prefix import ContainerPrefix
from app.utils.logger import logger

# 只导入必要的模型

# 默认容器前缀数据（基于文档）
DEFAULT_PREFIXES = [
    {
        "prefix": "YMJ",
        "name": "预埋件",
        "description": "预埋件相关的容器前缀",
        "sort_order": 1
    },
    {
        "prefix": "ZJ",
        "name": "主机",
        "description": "主机相关的容器前缀",
        "sort_order": 2
    },
    {
        "prefix": "PTJ",
        "name": "配套件",
        "description": "配套件相关的容器前缀",
        "sort_order": 3
    },
    {
        "prefix": "BS",
        "name": "备件",
        "description": "备件相关的容器前缀",
        "sort_order": 4
    },
    {
        "prefix": "FS",
        "name": "工具",
        "description": "工具相关的容器前缀",
        "sort_order": 5
    },
    {
        "prefix": "WJ",
        "name": "文件",
        "description": "文件相关的容器前缀",
        "sort_order": 6
    },
    {
        "prefix": "GH",
        "name": "消耗材料",
        "description": "消耗材料相关的容器前缀",
        "sort_order": 7
    },
    {
        "prefix": "ZCX",
        "name": "主出线",
        "description": "主出线相关的容器前缀",
        "sort_order": 8
    },
    {
        "prefix": "RE",
        "name": "补发",
        "description": "补发相关的容器前缀",
        "sort_order": 9
    },
    {
        "prefix": "LCJ",
        "name": "励磁机",
        "description": "励磁机相关的容器前缀",
        "sort_order": 10
    },
    {
        "prefix": "JDH",
        "name": "集电环",
        "description": "集电环相关的容器前缀",
        "sort_order": 11
    },
    {
        "prefix": "YXT",
        "name": "油系统",
        "description": "油系统相关的容器前缀",
        "sort_order": 12
    },
    {
        "prefix": "SXT",
        "name": "水系统",
        "description": "水系统相关的容器前缀",
        "sort_order": 13
    },
    {
        "prefix": "QXT",
        "name": "氢系统",
        "description": "氢系统相关的容器前缀",
        "sort_order": 14
    },
    {
        "prefix": "QGD",
        "name": "氢油水管道",
        "description": "氢油水管道相关的容器前缀",
        "sort_order": 15
    },
    {
        "prefix": "QYM",
        "name": "氢油水预埋件",
        "description": "氢油水预埋件相关的容器前缀",
        "sort_order": 16
    },
    {
        "prefix": "LC",
        "name": "励磁系统",
        "description": "励磁系统相关的容器前缀",
        "sort_order": 17
    }
]

async def clear_existing_prefixes(db: AsyncSession):
    """清除现有的容器前缀数据"""
    try:
        await db.execute(delete(ContainerPrefix))
        await db.commit()
        logger.info("已清除现有的容器前缀数据")
    except Exception as e:
        await db.rollback()
        logger.error(f"清除现有数据失败: {e}")
        raise

async def create_default_prefixes(db: AsyncSession):
    """创建默认的容器前缀数据"""
    try:
        created_count = 0
        for prefix_data in DEFAULT_PREFIXES:
            # 检查是否已存在
            query = select(ContainerPrefix).where(
                ContainerPrefix.prefix == prefix_data["prefix"]
            )
            result = await db.execute(query)
            existing = result.scalar_one_or_none()
            
            if not existing:
                new_prefix = ContainerPrefix(
                    prefix=prefix_data["prefix"],
                    name=prefix_data["name"],
                    description=prefix_data["description"],
                    sort_order=prefix_data["sort_order"],
                    created_by=1,  # 假设管理员用户ID为1
                    is_active=True
                )
                db.add(new_prefix)
                created_count += 1
                logger.info(f"创建容器前缀: {prefix_data['prefix']} - {prefix_data['name']}")
            else:
                logger.info(f"容器前缀已存在: {prefix_data['prefix']} - {prefix_data['name']}")
        
        await db.commit()
        logger.info(f"成功创建 {created_count} 个默认容器前缀")
        return created_count
        
    except Exception as e:
        await db.rollback()
        logger.error(f"创建默认容器前缀失败: {e}")
        raise

async def initialize_prefixes(clear_existing: bool = False):
    """初始化容器前缀数据"""
    logger.info("开始初始化容器前缀数据...")
    
    async with async_session() as db:
        try:
            if clear_existing:
                await clear_existing_prefixes(db)
            
            created_count = await create_default_prefixes(db)
            
            # 验证创建结果
            query = select(ContainerPrefix).order_by(ContainerPrefix.sort_order)
            result = await db.execute(query)
            all_prefixes = result.scalars().all()
            
            logger.info(f"初始化完成！共有 {len(all_prefixes)} 个容器前缀:")
            for prefix in all_prefixes:
                logger.info(f"  {prefix.sort_order}. {prefix.prefix} - {prefix.name}")
            
            return True
            
        except Exception as e:
            logger.error(f"初始化容器前缀数据失败: {e}")
            return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="初始化默认容器前缀数据")
    parser.add_argument("--clear", action="store_true", help="清除现有数据后重新创建")
    args = parser.parse_args()
    
    success = asyncio.run(initialize_prefixes(clear_existing=args.clear))
    
    if success:
        print("✅ 容器前缀数据初始化成功！")
        sys.exit(0)
    else:
        print("❌ 容器前缀数据初始化失败！")
        sys.exit(1)