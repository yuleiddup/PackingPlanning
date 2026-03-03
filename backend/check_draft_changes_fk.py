"""Check FK constraints on draft_changes table"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check():
    async with engine.connect() as conn:
        # Check FK constraint definition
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
            AND tc.TABLE_NAME = 'draft_changes'
            AND tc.CONSTRAINT_TYPE = 'FOREIGN KEY'
        '''))
        rows = result.fetchall()
        print('Foreign Key Constraints on draft_changes:')
        if not rows:
            print('  No FK constraints found!')
        for row in rows:
            print(f'  {row[0]}: {row[1]} -> {row[2]} (ON DELETE {row[3]})')

        # Also check the structure of assignment related draft_changes
        print('\nSample assignment draft_changes:')
        result2 = await conn.execute(text('''
            SELECT id, entity_id, change_type,
                   JSON_EXTRACT(old_data, '$.material_id') as material_id,
                   JSON_EXTRACT(old_data, '$.material_code') as material_code,
                   created_at
            FROM draft_changes
            WHERE entity_type = 'assignment'
            ORDER BY created_at DESC
            LIMIT 5
        '''))
        rows2 = result2.fetchall()
        for row in rows2:
            print(f'  id={row[0]}, entity_id={row[1]}, type={row[2]}, material_id={row[3]}, material_code={row[4]}')

if __name__ == '__main__':
    asyncio.run(check())
