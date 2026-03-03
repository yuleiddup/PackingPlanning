"""
数据清理脚本：清理完全分配物料的冗余未分配记录
对于已经完全分配的物料，删除其container_id=NULL的冗余记录
"""
import asyncio
from sqlalchemy import select, delete
from app.core.database import async_session
from app.models.material_assignment import MaterialAssignment
from app.models.material import Material

async def clean_redundant_unassigned_records():
    async with async_session() as db:
        plan_id = 7

        print("\n" + "="*70)
        print(f"清理方案 {plan_id} 中完全分配物料的冗余未分配记录")
        print("="*70 + "\n")

        # 1. 查询所有记录
        query = select(
            MaterialAssignment.id,
            MaterialAssignment.material_id,
            MaterialAssignment.container_id,
            MaterialAssignment.packed_quantity,
            Material.material_code,
            Material.total_quantity
        ).join(
            Material, MaterialAssignment.material_id == Material.id
        ).where(
            MaterialAssignment.plan_id == plan_id,
            MaterialAssignment.material_id.is_not(None)
        ).order_by(MaterialAssignment.material_id)

        result = await db.execute(query)
        all_records = result.fetchall()

        # 2. 按物料分组并找出需要清理的记录
        materials = {}
        for assign_id, mat_id, container_id, packed_qty, mat_code, total_qty in all_records:
            if mat_id not in materials:
                materials[mat_id] = {
                    'material_code': mat_code,
                    'total_quantity': total_qty or 0,
                    'assigned_records': [],
                    'unassigned_records': []
                }

            if container_id is None:
                materials[mat_id]['unassigned_records'].append({
                    'id': assign_id,
                    'quantity': packed_qty or 0
                })
            else:
                materials[mat_id]['assigned_records'].append({
                    'id': assign_id,
                    'quantity': packed_qty or 0
                })

        # 3. 找出完全分配的物料（已分配数量 >= 总数量）并且有未分配记录
        materials_to_clean = []
        total_records_to_delete = 0

        for mat_id, data in materials.items():
            if not data['unassigned_records']:
                continue  # 没有未分配记录，跳过

            assigned_qty = sum(r['quantity'] for r in data['assigned_records'])

            # 如果已分配数量 >= 总数量，说明完全分配了
            if assigned_qty >= data['total_quantity']:
                materials_to_clean.append({
                    'material_id': mat_id,
                    'material_code': data['material_code'],
                    'total_quantity': data['total_quantity'],
                    'assigned_quantity': assigned_qty,
                    'unassigned_record_ids': [r['id'] for r in data['unassigned_records']]
                })
                total_records_to_delete += len(data['unassigned_records'])

        if len(materials_to_clean) == 0:
            print("[OK] 没有发现需要清理的冗余未分配记录")
            return

        print(f"发现 {len(materials_to_clean)} 个完全分配的物料有冗余未分配记录")
        print(f"预计删除 {total_records_to_delete} 条冗余记录\\n")

        # 显示前10个例子
        print("示例（前10个）:")
        print(f"{'序号':<6} {'物料编号':<20} {'总数量':<10} {'已分配':<10} {'冗余记录数':<12}")
        print("-" * 70)

        for idx, item in enumerate(materials_to_clean[:10], 1):
            print(f"{idx:<6} {item['material_code']:<20} {item['total_quantity']:<10} "
                  f"{item['assigned_quantity']:<10} {len(item['unassigned_record_ids']):<12}")

        if len(materials_to_clean) > 10:
            print(f"\\n... 还有 {len(materials_to_clean) - 10} 个物料（省略显示）")

        # 4. 执行删除
        print(f"\\n开始删除冗余记录...\\n")

        deleted_count = 0
        for idx, item in enumerate(materials_to_clean, 1):
            # 删除该物料的所有未分配记录
            delete_stmt = delete(MaterialAssignment).where(
                MaterialAssignment.id.in_(item['unassigned_record_ids'])
            )

            await db.execute(delete_stmt)
            deleted_count += len(item['unassigned_record_ids'])

            if idx <= 20:  # 显示前20个
                print(f"物料 {item['material_code']}: 删除了 {len(item['unassigned_record_ids'])} 条冗余未分配记录")

        # 5. 提交事务
        await db.commit()

        print(f"\\n" + "="*70)
        print(f"清理完成！")
        print(f"  - 处理的物料数: {len(materials_to_clean)}")
        print(f"  - 删除的冗余记录数: {deleted_count}")
        print("="*70)

        # 6. 验证清理结果
        print("\\n验证清理结果...")

        verify_query = select(MaterialAssignment).where(
            MaterialAssignment.plan_id == plan_id
        )
        verify_result = await db.execute(verify_query)
        remaining_assignments = verify_result.scalars().all()

        print(f"清理后剩余记录数: {len(remaining_assignments)}")
        print(f"预期剩余记录数: {len(all_records) - deleted_count}")

        if len(remaining_assignments) == len(all_records) - deleted_count:
            print("[OK] 清理成功！")
        else:
            print("[WARN] 记录数不匹配，请检查")

        # 检查是否还有混合状态的物料
        print("\\n检查是否还有既有已分配又有未分配记录的物料...")

        # 重新查询
        query2 = select(
            MaterialAssignment.material_id,
            MaterialAssignment.container_id
        ).where(
            MaterialAssignment.plan_id == plan_id,
            MaterialAssignment.material_id.is_not(None)
        )

        result2 = await db.execute(query2)
        check_records = result2.fetchall()

        check_materials = {}
        for mat_id, container_id in check_records:
            if mat_id not in check_materials:
                check_materials[mat_id] = {'assigned': 0, 'unassigned': 0}

            if container_id is None:
                check_materials[mat_id]['unassigned'] += 1
            else:
                check_materials[mat_id]['assigned'] += 1

        mixed_count = sum(1 for data in check_materials.values()
                         if data['assigned'] > 0 and data['unassigned'] > 0)

        print(f"清理后仍有混合状态的物料: {mixed_count} 个")

        if mixed_count == 0:
            print("[OK] 所有物料要么完全已分配，要么完全未分配，状态清晰！")
        else:
            print(f"[INFO] 这 {mixed_count} 个物料可能是部分分配的情况，需要保留未分配记录")

if __name__ == "__main__":
    print("警告：此脚本将删除完全分配物料的冗余未分配记录！")
    print("这些记录是历史遗留数据，删除后不影响功能")
    print("建议先备份数据库")
    print("\\n已确认执行清理...\\n")
    asyncio.run(clean_redundant_unassigned_records())
