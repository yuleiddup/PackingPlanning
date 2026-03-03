"""
Create performance indexes for the packing planning database
"""
import asyncio
import sys
from sqlalchemy import text
from app.core.database import engine

async def create_indexes():
    """Create all performance indexes"""
    indexes = [
        ("idx_materials_project_id", "materials", "project_id"),
        ("idx_containers_plan_id", "containers", "plan_id"),
        ("idx_assignments_plan_id", "material_assignments", "plan_id"),
        ("idx_assignments_container_id", "material_assignments", "container_id"),
        ("idx_assignments_material_id", "material_assignments", "material_id"),
        ("idx_plans_project_id", "packing_plans", "project_id"),
        ("idx_plans_status", "packing_plans", "status"),
        ("idx_containers_plan_code", "containers", "(plan_id, container_code)"),
    ]

    async with engine.begin() as conn:
        # Get existing indexes
        existing_indexes_result = await conn.execute(text("""
            SELECT DISTINCT INDEX_NAME
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = 'packing_planning'
        """))
        existing_indexes = {row[0] for row in existing_indexes_result}

        for index_name, table_name, columns in indexes:
            if index_name in existing_indexes:
                print(f"Index {index_name} already exists, skipping...")
                continue

            index_sql = f"CREATE INDEX {index_name} ON {table_name}{columns if columns.startswith('(') else f'({columns})'}"
            print(f"Creating index: {index_sql}")
            try:
                await conn.execute(text(index_sql))
                print(f"  OK Success")
            except Exception as e:
                print(f"  X Error: {e}")

        # Verify indexes
        print("\nVerifying indexes...")
        result = await conn.execute(text("""
            SELECT
                TABLE_NAME,
                INDEX_NAME,
                GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) as COLUMNS
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = 'packing_planning'
                AND INDEX_NAME LIKE 'idx_%'
            GROUP BY TABLE_NAME, INDEX_NAME
            ORDER BY TABLE_NAME, INDEX_NAME
        """))

        print("\nExisting indexes:")
        for row in result:
            print(f"  {row.TABLE_NAME}.{row.INDEX_NAME}: {row.COLUMNS}")

if __name__ == "__main__":
    print("Adding performance indexes...")
    asyncio.run(create_indexes())
    print("\nDone!")
