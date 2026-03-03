from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# 创建异步引擎 - 优化连接池配置以避免连接丢失
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,      # 使用前检查连接是否有效
    pool_recycle=180,        # 每3分钟回收连接（小于MySQL wait_timeout）
    pool_size=10,            # 连接池大小
    max_overflow=20,         # 允许额外连接以处理高峰
    pool_timeout=30,         # 获取连接超时时间
    connect_args={
        "connect_timeout": 60,  # 连接超时60秒
    }
)

# 创建异步会话工厂
async_session = sessionmaker(
    engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# 创建基础模型类
Base = declarative_base()

async def get_db():
    """依赖注入：获取数据库会话"""
    async with async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def create_tables():
    """创建所有数据库表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def drop_tables():
    """删除所有数据库表（仅用于测试）"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)