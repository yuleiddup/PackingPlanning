#!/usr/bin/env python3
"""
Setup container prefix database tables manually
"""

import asyncio
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from app.core.database import async_session
from sqlalchemy import text

async def setup_container_prefix_db():
    """Setup container prefix database tables and initial data"""
    
    async with async_session() as db:
        try:
            # Check if container_prefixes table exists
            result = await db.execute(text("SHOW TABLES LIKE 'container_prefixes'"))
            table_exists = result.fetchone() is not None
            
            if not table_exists:
                print("创建 container_prefixes 表...")
                await db.execute(text("""
                    CREATE TABLE container_prefixes (
                        id INTEGER NOT NULL AUTO_INCREMENT,
                        prefix VARCHAR(10) NOT NULL,
                        name VARCHAR(100) NOT NULL,
                        description VARCHAR(500),
                        is_active BOOLEAN DEFAULT TRUE,
                        sort_order INTEGER DEFAULT 0,
                        created_by INTEGER,
                        created_at DATETIME DEFAULT NOW(),
                        updated_at DATETIME DEFAULT NOW() ON UPDATE NOW(),
                        PRIMARY KEY (id),
                        UNIQUE KEY unique_prefix (prefix),
                        INDEX ix_container_prefixes_id (id),
                        INDEX ix_container_prefixes_prefix (prefix),
                        FOREIGN KEY (created_by) REFERENCES users (id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
                """))
                print("✅ container_prefixes 表创建成功")
            else:
                print("✅ container_prefixes 表已存在")
            
            # Check if we need to add new columns to container_code_rules
            result = await db.execute(text("SHOW COLUMNS FROM container_code_rules LIKE 'format_template'"))
            column_exists = result.fetchone() is not None
            
            if not column_exists:
                print("为 container_code_rules 表添加新字段...")
                await db.execute(text("ALTER TABLE container_code_rules ADD COLUMN format_template VARCHAR(100) DEFAULT '{prefix}-{sequence}'"))
                await db.execute(text("ALTER TABLE container_code_rules ADD COLUMN sequence_format VARCHAR(20) DEFAULT '01'"))
                await db.execute(text("ALTER TABLE container_code_rules ADD COLUMN sequence_separator VARCHAR(5) DEFAULT '/'"))
                print("✅ container_code_rules 表字段添加成功")
            else:
                print("✅ container_code_rules 表字段已存在")
            
            # Check if we need to add new column to container_sort_rules
            result = await db.execute(text("SHOW COLUMNS FROM container_sort_rules LIKE 'is_global'"))
            column_exists = result.fetchone() is not None
            
            if not column_exists:
                print("为 container_sort_rules 表添加 is_global 字段...")
                await db.execute(text("ALTER TABLE container_sort_rules ADD COLUMN is_global BOOLEAN DEFAULT TRUE"))
                print("✅ container_sort_rules 表字段添加成功")
            else:
                print("✅ container_sort_rules 表字段已存在")
            
            await db.commit()
            
            # Get admin user ID
            result = await db.execute(text("SELECT id FROM users WHERE role = 'admin' LIMIT 1"))
            admin_user = result.fetchone()
            admin_id = admin_user[0] if admin_user else 1
            
            # Insert default container prefixes
            result = await db.execute(text("SELECT COUNT(*) FROM container_prefixes"))
            prefix_count = result.scalar()
            
            if prefix_count == 0:
                print("创建默认箱件前缀...")
                default_prefixes = [
                    ('ZJ', '主机', '主要机械设备', 0),
                    ('YMJ', '油门机', '油门控制机械', 1),
                    ('PTJ', '配套件', '配套零部件', 2),
                    ('QXT', '汽轮机', '汽轮机组件', 3),
                    ('XZ', '箱子', '包装箱体', 4),
                    ('BS', '备件', '备用零部件', 5),
                    ('WJ', '外协件', '外协加工件', 6),
                ]
                
                for prefix, name, description, sort_order in default_prefixes:
                    await db.execute(text(f"""
                        INSERT INTO container_prefixes (prefix, name, description, sort_order, is_active, created_by, created_at, updated_at)
                        VALUES ('{prefix}', '{name}', '{description}', {sort_order}, TRUE, {admin_id}, NOW(), NOW())
                    """))
                
                print(f"✅ 成功创建 {len(default_prefixes)} 个默认箱件前缀")
            else:
                print(f"✅ 已存在 {prefix_count} 个箱件前缀")
            
            await db.commit()
            
            # Display current prefixes
            print("\n=== 当前箱件前缀列表 ===")
            result = await db.execute(text("SELECT prefix, name, description, sort_order FROM container_prefixes WHERE is_active = TRUE ORDER BY sort_order ASC"))
            prefixes = result.fetchall()
            for prefix, name, description, sort_order in prefixes:
                print(f"{sort_order + 1}. {prefix} - {name} ({description})")
            
            print("\n✅ 箱件前缀管理系统设置完成！")
                
        except Exception as e:
            await db.rollback()
            print(f"❌ 设置失败: {str(e)}")
            raise

if __name__ == "__main__":
    asyncio.run(setup_container_prefix_db())