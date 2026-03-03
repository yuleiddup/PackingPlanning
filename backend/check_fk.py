"""Check FK constraints on version_changes table - detailed"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check_fk():
    async with engine.connect() as conn:
        # Check FK constraint definition more directly
        result = await conn.execute(text('''
            SELECT
                tc.CONSTRAINT_NAME,
                kcu.COLUMN_NAME,
                kcu.REFERENCED_TABLE_NAME,
                rc.DELETE_RULE,
                rc.UPDATE_RULE
            FROM information_schema.TABLE_CONSTRAINTS tc
            JOIN information_schema.KEY_COLUMN_USAGE kcu
                ON tc.CONSTRAINT_NAME = kcu.CONSTRAINT_NAME
                AND tc.TABLE_SCHEMA = kcu.TABLE_SCHEMA
            LEFT JOIN information_schema.REFERENTIAL_CONSTRAINTS rc
                ON tc.CONSTRAINT_NAME = rc.CONSTRAINT_NAME
                AND tc.TABLE_SCHEMA = rc.CONSTRAINT_SCHEMA
            WHERE tc.TABLE_SCHEMA = 'packing_planning'
            AND tc.TABLE_NAME = 'version_changes'
            AND tc.CONSTRAINT_TYPE = 'FOREIGN KEY'
        '''))
        rows = result.fetchall()
        print('Foreign Key Constraints on version_changes:')
        if not rows:
            print('  No FK constraints found!')
        for row in rows:
            print(f'  {row[0]}: {row[1]} -> {row[2]} (ON DELETE {row[3]})')

        # Count version_changes records
        result2 = await conn.execute(text('SELECT COUNT(*) FROM version_changes'))
        count = result2.fetchone()
        print(f'\nTotal version_changes records: {count[0]}')

        # Check a sample of version_changes with material_id
        result3 = await conn.execute(text('''
            SELECT id, material_id, material_code, material_description
            FROM version_changes
            WHERE material_id IS NOT NULL
            LIMIT 5
        '''))
        rows3 = result3.fetchall()
        print(f'\nSample version_changes with material_id:')
        for row in rows3:
            print(f'  id={row[0]}, material_id={row[1]}, snapshot_code={row[2]}, snapshot_desc={row[3]}')

if __name__ == '__main__':
    asyncio.run(check_fk())
