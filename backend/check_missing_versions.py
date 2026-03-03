"""检查并修复缺少版本记录的装箱方案"""
import asyncio
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session
from app.models.packing_plan import PackingPlan
from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
from app.utils.logger import logger


async def check_and_fix_missing_versions():
    """检查所有方案并为缺少版本记录的方案创建初始版本"""
    async with async_session() as db:
        try:
            # 查询所有版本号为00的方案
            query = select(PackingPlan).where(PackingPlan.version == "00")
            result = await db.execute(query)
            plans = result.scalars().all()

            logger.info(f"找到 {len(plans)} 个版本号为00的方案")

            fixed_count = 0
            already_has_version = 0

            for plan in plans:
                # 检查是否已有版本记录
                version_query = select(func.count(PackingPlanVersion.id)).where(
                    PackingPlanVersion.plan_id == plan.id
                )
                version_count_result = await db.execute(version_query)
                version_count = version_count_result.scalar()

                if version_count == 0:
                    # 缺少版本记录，创建初始版本
                    logger.info(f"方案 {plan.id} ({plan.plan_code}) 缺少版本记录，正在创建...")

                    initial_version = PackingPlanVersion(
                        plan_id=plan.id,
                        version=plan.version or "00",
                        status=VersionStatus.DRAFT if plan.status.value == "draft" else VersionStatus.PUBLISHED,
                        upgrade_remark="系统自动创建的初始版本记录",
                        created_by=plan.created_by
                    )
                    db.add(initial_version)
                    fixed_count += 1

                    logger.info(f"  ✓ 已为方案 {plan.plan_code} 创建版本记录")
                else:
                    already_has_version += 1

            # 提交所有更改
            if fixed_count > 0:
                await db.commit()
                logger.info(f"\n总结:")
                logger.info(f"  - 已修复: {fixed_count} 个方案")
                logger.info(f"  - 已有版本记录: {already_has_version} 个方案")
                logger.info(f"  - 总计: {len(plans)} 个方案")
            else:
                logger.info(f"\n所有方案都已有版本记录，无需修复")

        except Exception as e:
            logger.error(f"检查和修复过程出错: {str(e)}")
            await db.rollback()
            raise


if __name__ == "__main__":
    print("开始检查缺少版本记录的装箱方案...")
    asyncio.run(check_and_fix_missing_versions())
    print("\n检查和修复完成！")
