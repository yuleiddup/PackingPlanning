from sqlalchemy import create_engine, text
from app.core.config import settings

# Create engine with pymysql
engine = create_engine(settings.DATABASE_URL.replace('aiomysql', 'pymysql'))

with engine.connect() as conn:
    # Check container dimensions
    result = conn.execute(text('''
        SELECT id, container_code, container_name, length, width, height, net_weight, gross_weight
        FROM containers
        LIMIT 10
    '''))

    print("箱件尺寸数据检查：")
    print("=" * 100)
    for row in result:
        print(f"ID: {row.id}, 编号: {row.container_code}, 名称: {row.container_name}")
        print(f"  尺寸: 长={row.length}, 宽={row.width}, 高={row.height}")
        print(f"  重量: 净重={row.net_weight}, 毛重={row.gross_weight}")
        print("-" * 100)
