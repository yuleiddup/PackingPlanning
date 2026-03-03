#!/usr/bin/env python3
"""
创建测试用户脚本
"""
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import async_session
from app.models.user import User
from app.core.security import get_password_hash

async def create_test_user():
    """创建默认用户"""
    async with async_session() as db:
        try:
            from sqlalchemy import select
            from app.models.user import UserRole, UserStatus
            
            created_users = []
            
            # 默认用户配置
            default_users = [
                {
                    "username": "admin",
                    "email": "admin@example.com",
                    "full_name": "系统管理员",
                    "password": "admin123",
                    "role": UserRole.ADMIN
                },
                {
                    "username": "test",
                    "email": "test@example.com",
                    "full_name": "测试用户",
                    "password": "test123",
                    "role": UserRole.OPERATOR
                }
            ]
            
            # 创建用户
            for user_config in default_users:
                # 检查用户是否已存在
                query = select(User).where(User.username == user_config["username"])
                result = await db.execute(query)
                existing_user = result.scalar_one_or_none()
                
                if existing_user:
                    print(f"WARNING: User {user_config['username']} already exists, skipping")
                    continue
                
                # 创建新用户
                new_user = User(
                    username=user_config["username"],
                    email=user_config["email"],
                    full_name=user_config["full_name"],
                    password_hash=get_password_hash(user_config["password"]),
                    role=user_config["role"],
                    status=UserStatus.ACTIVE
                )
                
                db.add(new_user)
                created_users.append({
                    "username": user_config["username"],
                    "password": user_config["password"],
                    "role": user_config["role"].value
                })
            
            if created_users:
                await db.commit()
                print("SUCCESS: Default users created successfully:")
                for user in created_users:
                    print(f"   Username: {user['username']} | Password: {user['password']} | Role: {user['role']}")
            else:
                print("SUCCESS: All default users already exist")
            
        except Exception as e:
            print(f"ERROR: Failed to create users: {e}")
            await db.rollback()
            raise

if __name__ == "__main__":
    asyncio.run(create_test_user())