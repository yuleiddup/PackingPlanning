"""Check default encoding rule pattern_data order"""
import asyncio
from sqlalchemy import select
from app.core.database import async_session
from app.models.settings import ContainerCodeRule

async def check_rule():
    async with async_session() as db:
        query = select(ContainerCodeRule).where(
            ContainerCodeRule.is_default == True,
            ContainerCodeRule.is_active == True
        )
        result = await db.execute(query)
        rule = result.scalar_one_or_none()

        if rule:
            print(f"[Default Rule]")
            print(f"  ID: {rule.id}")
            print(f"  Name: {rule.name}")
            print(f"  Pattern Data:")
            if rule.pattern_data:
                for i, item in enumerate(rule.pattern_data):
                    print(f"    [{i}] type={item.get('type')}, id={item.get('id')}, label={item.get('label', '')}, value={item.get('value', 'N/A')}")
            else:
                print("    (EMPTY)")

if __name__ == "__main__":
    asyncio.run(check_rule())
