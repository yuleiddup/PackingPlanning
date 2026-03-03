"""Check draft_changes details"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check():
    async with engine.connect() as conn:
        # Check change_type distribution
        result1 = await conn.execute(text('''
            SELECT change_type, COUNT(*) as cnt
            FROM draft_changes
            GROUP BY change_type
            ORDER BY cnt DESC
        '''))
        rows1 = result1.fetchall()
        print('Draft changes by type:')
        for row in rows1:
            print(f'  {row[0]}: {row[1]}')

        # Check recent draft_changes
        result2 = await conn.execute(text('''
            SELECT id, plan_id, entity_type, entity_id, change_type,
                   LEFT(description, 50) as desc_short, created_at
            FROM draft_changes
            ORDER BY created_at DESC
            LIMIT 10
        '''))
        rows2 = result2.fetchall()
        print(f'\nRecent draft_changes:')
        for row in rows2:
            print(f'  id={row[0]}, plan={row[1]}, type={row[4]}, entity={row[2]}#{row[3]}, {row[6]}')
            print(f'    {row[5]}...')

if __name__ == '__main__':
    asyncio.run(check())
