"""
清理孤立的物料分配记录

此脚本用于删除以下两种孤立的物料分配记录：
1. container_id 为 NULL 的记录
2. container_id 指向已被删除的容器的记录

运行方式:
cd backend
venv\\Scripts\\python.exe cleanup_orphan_assignments.py

添加 --yes 参数自动确认删除:
venv\\Scripts\\python.exe cleanup_orphan_assignments.py --yes
"""

import asyncio
import sys
sys.path.insert(0, '.')

# 检查是否有 --yes 参数
AUTO_CONFIRM = '--yes' in sys.argv or '-y' in sys.argv

from sqlalchemy import select, delete, func, and_, not_
from sqlalchemy.orm import selectinload
from app.core.database import async_session
from app.models.material_assignment import MaterialAssignment
from app.models.container import Container
from app.models.material import Material


async def cleanup_orphan_assignments():
    """清理孤立的物料分配记录"""

    async with async_session() as db:
        # 1. 统计 container_id = NULL 的记录
        null_count_stmt = select(func.count()).select_from(MaterialAssignment).where(
            MaterialAssignment.container_id.is_(None)
        )
        null_result = await db.execute(null_count_stmt)
        null_count = null_result.scalar()

        # 2. 获取所有有效的容器ID
        valid_container_stmt = select(Container.id)
        valid_container_result = await db.execute(valid_container_stmt)
        valid_container_ids = set(row[0] for row in valid_container_result.fetchall())

        # 3. 查找 container_id 指向不存在容器的记录
        orphan_stmt = select(MaterialAssignment).options(
            selectinload(MaterialAssignment.material)
        ).where(
            and_(
                MaterialAssignment.container_id.is_not(None),
                MaterialAssignment.container_id.not_in(valid_container_ids) if valid_container_ids else True
            )
        )
        orphan_result = await db.execute(orphan_stmt)
        orphan_records = orphan_result.scalars().all()
        orphan_count = len(orphan_records)

        total_orphan = null_count + orphan_count

        if total_orphan == 0:
            print("没有发现孤立的物料分配记录")
            return 0

        print(f"发现孤立的物料分配记录:")
        print(f"  - container_id = NULL: {null_count} 条")
        print(f"  - container_id 指向已删除容器: {orphan_count} 条")
        print(f"  - 总计: {total_orphan} 条")

        # 显示指向已删除容器的记录详情
        if orphan_count > 0:
            print("\n指向已删除容器的记录详情 (最多显示20条):")
            print("-" * 100)
            for i, record in enumerate(orphan_records[:20]):
                material_code = record.material.material_code if record.material else "未知"
                part_drawing = record.material.part_drawing if record.material else "未知"
                print(f"  ID: {record.id}, Plan: {record.plan_id}, "
                      f"Material: {material_code} ({part_drawing}), "
                      f"Container_ID: {record.container_id} (已删除), "
                      f"Qty: {record.packed_quantity}")
            print("-" * 100)

        # 显示 NULL 容器的记录详情
        if null_count > 0:
            null_detail_stmt = select(MaterialAssignment).options(
                selectinload(MaterialAssignment.material)
            ).where(
                MaterialAssignment.container_id.is_(None)
            ).limit(20)
            null_detail_result = await db.execute(null_detail_stmt)
            null_records = null_detail_result.scalars().all()

            print("\ncontainer_id = NULL 的记录详情 (最多显示20条):")
            print("-" * 100)
            for record in null_records:
                material_code = record.material.material_code if record.material else "未知"
                part_drawing = record.material.part_drawing if record.material else "未知"
                print(f"  ID: {record.id}, Plan: {record.plan_id}, "
                      f"Material: {material_code} ({part_drawing}), "
                      f"Container_ID: NULL, "
                      f"Qty: {record.packed_quantity}")
            print("-" * 100)

        # 确认是否删除
        if AUTO_CONFIRM:
            print(f"\n[--yes] 自动确认删除 {total_orphan} 条孤立记录")
            confirm = 'yes'
        else:
            confirm = input(f"\n确认要删除这 {total_orphan} 条孤立记录吗? (输入 'yes' 确认): ")

        if confirm.lower() != 'yes':
            print("取消删除操作")
            return 0

        deleted_total = 0

        # 删除 container_id = NULL 的记录
        if null_count > 0:
            delete_null_stmt = delete(MaterialAssignment).where(
                MaterialAssignment.container_id.is_(None)
            )
            result = await db.execute(delete_null_stmt)
            deleted_total += result.rowcount
            print(f"已删除 {result.rowcount} 条 container_id = NULL 的记录")

        # 删除指向已删除容器的记录
        if orphan_count > 0:
            orphan_ids = [r.id for r in orphan_records]
            delete_orphan_stmt = delete(MaterialAssignment).where(
                MaterialAssignment.id.in_(orphan_ids)
            )
            result = await db.execute(delete_orphan_stmt)
            deleted_total += result.rowcount
            print(f"已删除 {result.rowcount} 条指向已删除容器的记录")

        await db.commit()

        print(f"\n成功删除 {deleted_total} 条孤立的物料分配记录")

        return deleted_total


async def main():
    print("=" * 60)
    print("清理孤立的物料分配记录")
    print("=" * 60)
    print()

    try:
        deleted = await cleanup_orphan_assignments()
        print(f"\n清理完成，共删除 {deleted} 条记录")
    except Exception as e:
        print(f"错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
