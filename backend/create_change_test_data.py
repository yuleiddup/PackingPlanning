# -*- coding: utf-8 -*-
"""
创建包含各种变更类型的测试数据
Create test data with various change types
"""
import asyncio
import sys
from sqlalchemy import text
from app.core.database import async_session
import json

async def create_test_data():
    """创建包含增删改变更的测试数据"""
    print("\n" + "="*80)
    print("创建变更测试数据")
    print("="*80)

    async with async_session() as db:
        try:
            # 1. 查找或创建测试项目
            query = text("SELECT id FROM projects WHERE project_code = 'TEST_CHANGE' LIMIT 1")
            result = await db.execute(query)
            project = result.fetchone()

            if not project:
                print("\n[创建] 测试项目...")
                query = text("""
                    INSERT INTO projects (project_code, project_name, description, status)
                    VALUES ('TEST_CHANGE', '变更测试项目', '用于测试各种变更类型', 'ACTIVE')
                """)
                await db.execute(query)
                await db.commit()

                result = await db.execute(text("SELECT LAST_INSERT_ID()"))
                project_id = result.scalar()
            else:
                project_id = project[0]

            print(f"[项目] ID={project_id}")

            # 2. 创建装箱方案
            print("\n[创建] 装箱方案...")
            query = text("""
                INSERT INTO packing_plans (project_id, plan_code, plan_name, version, status, published_at)
                VALUES (:project_id, 'PLAN_CHANGE_TEST', '完整变更测试方案', '01', 'published', NOW())
            """)
            await db.execute(query, {"project_id": project_id})
            await db.commit()

            result = await db.execute(text("SELECT LAST_INSERT_ID()"))
            plan_id = result.scalar()
            print(f"[方案] ID={plan_id}")

            # 3. 创建版本记录
            query = text("""
                INSERT INTO packing_plan_versions (plan_id, version, upgrade_remark, created_at)
                VALUES (:plan_id, '01', '测试所有变更类型', NOW())
            """)
            await db.execute(query, {"plan_id": plan_id})
            await db.commit()

            # 4. 创建测试物料
            print("\n[创建] 测试物料...")
            materials = []
            for i in range(1, 6):
                query = text("""
                    INSERT INTO materials (
                        material_code, part_drawing, description,
                        unit, chinese_unit, weight, total_quantity, factory
                    ) VALUES (
                        :code, :drawing, :desc,
                        'PCS', '件', :weight, 100, '1307'
                    )
                """)
                await db.execute(query, {
                    "code": f"MAT-{i:03d}",
                    "drawing": f"DWG-{i:03d}",
                    "desc": f"测试物料{i}",
                    "weight": i * 0.5
                })
                await db.commit()

                result = await db.execute(text("SELECT LAST_INSERT_ID()"))
                material_id = result.scalar()
                materials.append(material_id)
                print(f"  物料 {i}: ID={material_id}")

            # 5. 创建容器
            print("\n[创建] 容器...")
            containers = []
            for i in range(1, 4):
                query = text("""
                    INSERT INTO containers (
                        plan_id, container_code, container_name,
                        length, width, height, net_weight, gross_weight,
                        sequence_number
                    ) VALUES (
                        :plan_id, :code, :name,
                        :length, :width, :height, :net, :gross,
                        :seq
                    )
                """)
                await db.execute(query, {
                    "plan_id": plan_id,
                    "code": f"BOX-{i:02d}",
                    "name": f"测试箱{i}",
                    "length": 100 + i * 10,
                    "width": 80 + i * 5,
                    "height": 60 + i * 5,
                    "net": 50 + i * 10,
                    "gross": 60 + i * 10,
                    "seq": i
                })
                await db.commit()

                result = await db.execute(text("SELECT LAST_INSERT_ID()"))
                container_id = result.scalar()
                containers.append(container_id)
                print(f"  容器 {i}: ID={container_id}")

            # 6. 创建物料分配
            print("\n[创建] 物料分配...")
            assignments = []
            for i, material_id in enumerate(materials[:4], 1):
                container_id = containers[i % len(containers)]
                query = text("""
                    INSERT INTO material_assignments (
                        plan_id, material_id, container_id, packed_quantity
                    ) VALUES (
                        :plan_id, :material_id, :container_id, :qty
                    )
                """)
                await db.execute(query, {
                    "plan_id": plan_id,
                    "material_id": material_id,
                    "container_id": container_id,
                    "qty": 20 + i * 5
                })
                await db.commit()

                result = await db.execute(text("SELECT LAST_INSERT_ID()"))
                assignment_id = result.scalar()
                assignments.append(assignment_id)
                print(f"  分配 {i}: ID={assignment_id}, 数量={20 + i * 5}")

            # 7. 创建变更记录
            print("\n[创建] 变更记录...")

            # 7.1 物料分配数量变更 (ASSIGNMENT_UPDATED)
            old_qty = 25
            new_qty = 35
            old_data = json.dumps({
                "packed_quantity": old_qty,
                "material_id": materials[0],
                "container_id": containers[0],
                "container_code": "BOX-01"
            })
            new_data = json.dumps({
                "packed_quantity": new_qty,
                "material_id": materials[0],
                "container_id": containers[0],
                "container_code": "BOX-01"
            })

            query = text("""
                INSERT INTO draft_changes (
                    plan_id, change_type, entity_type, entity_id,
                    old_data, new_data, description, created_at
                ) VALUES (
                    :plan_id, 'ASSIGNMENT_UPDATED', 'assignment', :entity_id,
                    :old_data, :new_data, '分箱数量从25改为35', NOW()
                )
            """)
            await db.execute(query, {
                "plan_id": plan_id,
                "entity_id": assignments[0],
                "old_data": old_data,
                "new_data": new_data
            })
            print(f"  [变更] 物料分配数量: {old_qty} → {new_qty}")

            # 7.2 物料分配删除 (ASSIGNMENT_DELETED)
            deleted_assignment_id = 99999  # 假的ID,模拟已删除
            old_data_deleted = json.dumps({
                "packed_quantity": 30,
                "material_id": materials[4],
                "container_id": containers[1],
                "container_code": "BOX-02"
            })

            query = text("""
                INSERT INTO draft_changes (
                    plan_id, change_type, entity_type, entity_id,
                    old_data, new_data, description, created_at
                ) VALUES (
                    :plan_id, 'ASSIGNMENT_DELETED', 'assignment', :entity_id,
                    :old_data, NULL, '删除物料分配', NOW()
                )
            """)
            await db.execute(query, {
                "plan_id": plan_id,
                "entity_id": deleted_assignment_id,
                "old_data": old_data_deleted
            })
            print(f"  [变更] 物料分配删除: MAT-005")

            # 7.3 容器更新 (CONTAINER_UPDATED)
            old_container_data = json.dumps({
                "length": 110,
                "width": 85,
                "height": 65,
                "net_weight": 60,
                "gross_weight": 70
            })
            new_container_data = json.dumps({
                "length": 120,
                "width": 90,
                "height": 70,
                "net_weight": 65,
                "gross_weight": 75
            })

            query = text("""
                INSERT INTO draft_changes (
                    plan_id, change_type, entity_type, entity_id,
                    old_data, new_data, description, created_at
                ) VALUES (
                    :plan_id, 'CONTAINER_UPDATED', 'container', :entity_id,
                    :old_data, :new_data, '修改箱件尺寸和重量', NOW()
                )
            """)
            await db.execute(query, {
                "plan_id": plan_id,
                "entity_id": containers[0],
                "old_data": old_container_data,
                "new_data": new_container_data
            })
            print(f"  [变更] 容器尺寸: 110x85x65 → 120x90x70")

            # 7.4 容器删除 (CONTAINER_DELETED)
            deleted_container_id = 88888
            old_container_deleted = json.dumps({
                "container_code": "BOX-99",
                "container_name": "已删除的箱子",
                "length": 100,
                "width": 80,
                "height": 60
            })

            query = text("""
                INSERT INTO draft_changes (
                    plan_id, change_type, entity_type, entity_id,
                    old_data, new_data, description, created_at
                ) VALUES (
                    :plan_id, 'CONTAINER_DELETED', 'container', :entity_id,
                    :old_data, NULL, '删除容器', NOW()
                )
            """)
            await db.execute(query, {
                "plan_id": plan_id,
                "entity_id": deleted_container_id,
                "old_data": old_container_deleted
            })
            print(f"  [变更] 容器删除: BOX-99")

            await db.commit()

            print("\n" + "="*80)
            print("测试数据创建成功!")
            print("="*80)
            print(f"\n方案ID: {plan_id}")
            print(f"方案名称: 完整变更测试方案")
            print(f"版本: v01")
            print("\n包含的变更类型:")
            print("  ✓ 物料分配数量变更 (橙色背景)")
            print("  ✓ 物料分配删除 (删除线)")
            print("  ✓ 容器尺寸/重量变更 (橙色背景)")
            print("  ✓ 容器删除 (删除线)")

            return plan_id

        except Exception as e:
            await db.rollback()
            print(f"\n[错误] {str(e)}")
            import traceback
            traceback.print_exc()
            return None

if __name__ == "__main__":
    # Set UTF-8 encoding for console output
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    asyncio.run(create_test_data())
