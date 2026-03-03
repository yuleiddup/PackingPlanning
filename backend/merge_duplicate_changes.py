"""
合并重复的变更记录

对于同一个 plan_id + entity_type + entity_id 的多条变更记录：
1. 保留最早的一条记录
2. 将最早记录的 old_data 保持不变
3. 将最早记录的 new_data 更新为最新记录的 new_data
4. 重新生成 description
5. 删除其他重复记录
"""
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, func
from app.core.config import settings
from app.models.draft_change import DraftChange, DraftChangeType
from app.services.draft_change_service import DraftChangeService


async def merge_duplicate_changes():
    """合并重复的变更记录"""

    # 创建异步引擎和会话
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        try:
            # 查询所有变更记录，按 plan_id, entity_type, entity_id 分组
            # 只查询 CREATED 和 UPDATED 类型的记录（这些需要合并）
            query = select(DraftChange).where(
                DraftChange.change_type.in_([
                    DraftChangeType.CONTAINER_CREATED,
                    DraftChangeType.CONTAINER_UPDATED,
                    DraftChangeType.MATERIAL_CREATED,
                    DraftChangeType.MATERIAL_UPDATED,
                    DraftChangeType.ASSIGNMENT_CREATED,
                    DraftChangeType.ASSIGNMENT_UPDATED,
                ])
            ).order_by(
                DraftChange.plan_id,
                DraftChange.entity_type,
                DraftChange.entity_id,
                DraftChange.created_at
            )

            result = await db.execute(query)
            all_changes = result.scalars().all()

            print(f"[INFO] Total found {len(all_changes)} change records")

            # 按 (plan_id, entity_type, entity_id) 分组
            groups = {}
            for change in all_changes:
                key = (change.plan_id, change.entity_type, change.entity_id)
                if key not in groups:
                    groups[key] = []
                groups[key].append(change)

            print(f"[INFO] Grouped into {len(groups)} entities")

            # 统计
            total_groups = len(groups)
            duplicate_groups = 0
            merged_count = 0
            deleted_count = 0

            # 创建 DraftChangeService 实例用于重新生成描述
            change_service = DraftChangeService(db)

            # 处理每个组
            for key, changes in groups.items():
                if len(changes) <= 1:
                    # 只有一条记录，不需要合并
                    continue

                duplicate_groups += 1
                plan_id, entity_type, entity_id = key

                # 按创建时间排序（应该已经排序了）
                changes.sort(key=lambda x: x.created_at)

                # 保留第一条记录（最早的）
                first_change = changes[0]
                last_change = changes[-1]

                print(f"\n[MERGE] {entity_type} ID={entity_id} (plan_id={plan_id})")
                print(f"   Total {len(changes)} records, keeping ID={first_change.id}, deleting {len(changes)-1} records")

                # 更新第一条记录
                # old_data 保持不变（第一次修改前的状态）
                # new_data 更新为最后一条记录的 new_data（最新状态）
                first_change.new_data = last_change.new_data
                first_change.created_by = last_change.created_by  # 更新为最后操作人

                # 重新生成描述
                first_change.description = change_service._generate_description(
                    first_change.change_type,
                    entity_type,
                    first_change.old_data,
                    last_change.new_data
                )

                print(f"   [OK] Updated first record's new_data and description")

                # 删除其他记录
                for change in changes[1:]:
                    await db.delete(change)
                    deleted_count += 1
                    print(f"   [DELETE] Record ID={change.id}")

                merged_count += 1

            # 提交所有更改
            await db.commit()

            print(f"\n" + "="*60)
            print(f"[SUCCESS] Merge completed!")
            print(f"[STATS] Statistics:")
            print(f"   - Total entities: {total_groups}")
            print(f"   - Entities with duplicates: {duplicate_groups}")
            print(f"   - Merged groups: {merged_count}")
            print(f"   - Deleted records: {deleted_count}")
            print(f"   - Remaining records: {len(all_changes) - deleted_count}")
            print("="*60)

        except Exception as e:
            await db.rollback()
            print(f"[ERROR] Failed: {e}")
            raise
        finally:
            await engine.dispose()


if __name__ == "__main__":
    print("Starting to merge duplicate change records...")
    print("="*60)
    asyncio.run(merge_duplicate_changes())
    print("\nCompleted!")
