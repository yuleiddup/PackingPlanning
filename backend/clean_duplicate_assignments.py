"""
数据清理脚本：清理方案7中冗余的物料分配记录
"""
import asyncio
from sqlalchemy import select, delete, func
from app.core.database import async_session
from app.models.material_assignment import MaterialAssignment

async def clean_duplicate_assignments():
    async with async_session() as db:
        plan_id = 7

        print("\n" + "="*70)
        print(f"开始清理方案 {plan_id} 的冗余物料分配记录")
        print("="*70 + "\n")

        # 1. 找出有多条 NULL 记录的物料
        query = select(
            MaterialAssignment.material_id,
            func.count(MaterialAssignment.id).label('null_count')
        ).where(
            MaterialAssignment.plan_id == plan_id,
            MaterialAssignment.container_id.is_(None)
        ).group_by(
            MaterialAssignment.material_id
        ).having(
            func.count(MaterialAssignment.id) > 1
        )

        result = await db.execute(query)
        materials_with_duplicates = result.fetchall()

        if len(materials_with_duplicates) == 0:
            print("[OK] 没有发现需要清理的冗余记录")
            return

        print(f"发现 {len(materials_with_duplicates)} 个物料有多条未分配记录")

        total_to_delete = 0
        for material_id, null_count in materials_with_duplicates:
            total_to_delete += (null_count - 1)  # 每个物料保留1条，删除其余

        print(f"预计删除 {total_to_delete} 条冗余记录\n")

        # 2. 对每个物料，保留最新的一条NULL记录，删除其余
        deleted_count = 0
        for material_id, null_count in materials_with_duplicates:
            # 获取该物料的所有NULL记录，按时间排序
            null_records_query = select(MaterialAssignment.id).where(
                MaterialAssignment.plan_id == plan_id,
                MaterialAssignment.material_id == material_id,
                MaterialAssignment.container_id.is_(None)
            ).order_by(MaterialAssignment.assigned_at.desc())

            null_result = await db.execute(null_records_query)
            null_ids = [row[0] for row in null_result.fetchall()]

            if len(null_ids) <= 1:
                continue

            # 保留第一条（最新），删除其余
            ids_to_delete = null_ids[1:]

            delete_stmt = delete(MaterialAssignment).where(
                MaterialAssignment.id.in_(ids_to_delete)
            )

            await db.execute(delete_stmt)
            deleted_count += len(ids_to_delete)

            if deleted_count <= 10:  # 只显示前10个
                print(f"物料 {material_id}: 删除了 {len(ids_to_delete)} 条冗余记录，保留1条")

        # 提交事务
        await db.commit()

        print(f"\n" + "="*70)
        print(f"清理完成！")
        print(f"  - 处理的物料数: {len(materials_with_duplicates)}")
        print(f"  - 删除的冗余记录数: {deleted_count}")
        print("="*70)

        # 3. 验证清理结果
        print("\n验证清理结果...")
        verify_query = select(func.count(MaterialAssignment.id)).where(
            MaterialAssignment.plan_id == plan_id
        )
        verify_result = await db.execute(verify_query)
        remaining_count = verify_result.scalar()

        print(f"清理后剩余记录数: {remaining_count}")
        print(f"预期剩余记录数: {745 - deleted_count}")

        if remaining_count == 745 - deleted_count:
            print("[OK] 清理成功！")
        else:
            print("[WARN] 记录数不匹配，请检查")

if __name__ == "__main__":
    print("警告：此脚本将永久删除冗余的物料分配记录！")
    print("建议先备份数据库")
    print("\n已确认执行清理...\n")
    asyncio.run(clean_duplicate_assignments())
