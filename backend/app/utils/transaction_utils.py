"""
事务工具函数
提供常用的事务操作辅助函数
"""

from typing import List, Dict, Any, Optional, Callable, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.transaction import (
    TransactionManager,
    TransactionResult,
    MultiStepTransaction,
    execute_in_transaction
)


T = TypeVar('T')


# ==================== 批量操作事务包装 ====================

async def transactional_batch_insert(
    session: AsyncSession,
    model_class: type,
    data_list: List[Dict[str, Any]],
    savepoint_interval: int = 100
) -> TransactionResult:
    """
    事务化的批量插入

    每隔指定数量的记录创建一个保存点，失败时可以恢复

    Args:
        session: 数据库会话
        model_class: 模型类
        data_list: 数据列表
        savepoint_interval: 保存点间隔（每插入多少条创建一个保存点）

    Returns:
        TransactionResult: 执行结果
    """
    logger.info(f"开始事务化批量插入: {len(data_list)} 条记录")

    async def operation():
        async with TransactionManager(session) as tm:
            inserted_count = 0
            failed_items = []

            for i in range(0, len(data_list), savepoint_interval):
                batch = data_list[i:i + savepoint_interval]
                savepoint_name = f"batch_{i}"

                try:
                    # 创建保存点
                    await tm.create_savepoint(savepoint_name)

                    # 批量插入
                    for item_data in batch:
                        obj = model_class(**item_data)
                        session.add(obj)

                    await session.flush()
                    inserted_count += len(batch)

                    # 释放保存点
                    await tm.release_savepoint(savepoint_name)

                except Exception as e:
                    logger.error(f"批次 {i}-{i+savepoint_interval} 插入失败: {e}")

                    # 回滚到保存点
                    if tm.has_savepoint(savepoint_name):
                        await tm.rollback_to_savepoint(savepoint_name)

                    # 记录失败的项
                    failed_items.extend([
                        {'index': i + j, 'data': item, 'error': str(e)}
                        for j, item in enumerate(batch)
                    ])

            return {
                'inserted_count': inserted_count,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

    return await execute_in_transaction(session, operation)


async def transactional_batch_update(
    session: AsyncSession,
    model_class: type,
    updates: List[Dict[str, Any]],
    savepoint_interval: int = 100
) -> TransactionResult:
    """
    事务化的批量更新

    Args:
        session: 数据库会话
        model_class: 模型类
        updates: 更新列表，每项必须包含id
        savepoint_interval: 保存点间隔

    Returns:
        TransactionResult: 执行结果
    """
    from sqlalchemy import select

    logger.info(f"开始事务化批量更新: {len(updates)} 条记录")

    async def operation():
        async with TransactionManager(session) as tm:
            updated_count = 0
            failed_items = []

            for i in range(0, len(updates), savepoint_interval):
                batch = updates[i:i + savepoint_interval]
                savepoint_name = f"update_batch_{i}"

                try:
                    # 创建保存点
                    await tm.create_savepoint(savepoint_name)

                    # 批量更新
                    for update_data in batch:
                        obj_id = update_data.pop('id')
                        stmt = select(model_class).where(model_class.id == obj_id)
                        result = await session.execute(stmt)
                        obj = result.scalar_one_or_none()

                        if obj:
                            for key, value in update_data.items():
                                setattr(obj, key, value)
                            updated_count += 1

                    await session.flush()

                    # 释放保存点
                    await tm.release_savepoint(savepoint_name)

                except Exception as e:
                    logger.error(f"更新批次 {i}-{i+savepoint_interval} 失败: {e}")

                    # 回滚到保存点
                    if tm.has_savepoint(savepoint_name):
                        await tm.rollback_to_savepoint(savepoint_name)

                    # 记录失败的项
                    failed_items.extend([
                        {'index': i + j, 'data': item, 'error': str(e)}
                        for j, item in enumerate(batch)
                    ])

            return {
                'updated_count': updated_count,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

    return await execute_in_transaction(session, operation)


# ==================== 复杂业务流程事务 ====================

async def transactional_import_packing_list(
    session: AsyncSession,
    packing_plan_id: int,
    materials_data: List[Dict],
    containers_data: List[Dict],
    assignments_data: List[Dict]
) -> TransactionResult:
    """
    事务化的装箱清单导入

    分步骤导入：物料 → 容器 → 分配关系
    每个步骤都有独立的保存点

    Args:
        session: 数据库会话
        packing_plan_id: 装箱方案ID
        materials_data: 物料数据
        containers_data: 容器数据
        assignments_data: 分配数据

    Returns:
        TransactionResult: 执行结果
    """
    from app.models.material import Material
    from app.models.container import Container
    from app.models.material_assignment import MaterialAssignment

    logger.info("开始事务化装箱清单导入")

    mst = MultiStepTransaction(session)

    # 步骤1：导入物料
    async def import_materials():
        material_id_map = {}
        for i, material_data in enumerate(materials_data):
            material_data['packing_plan_id'] = packing_plan_id
            material = Material(**material_data)
            session.add(material)
            await session.flush()
            # 保存临时ID映射（用于分配关系）
            material_id_map[material_data.get('material_code')] = material.id
        return material_id_map

    # 步骤2：导入容器
    async def import_containers():
        container_id_map = {}
        for container_data in containers_data:
            container_data['packing_plan_id'] = packing_plan_id
            container = Container(**container_data)
            session.add(container)
            await session.flush()
            # 保存临时ID映射
            container_id_map[container_data.get('container_code')] = container.id
        return container_id_map

    # 步骤3：导入分配关系
    async def import_assignments():
        # 从前面的步骤获取ID映射
        material_id_map = mst.results.get('import_materials', {})
        container_id_map = mst.results.get('import_containers', {})

        for assignment_data in assignments_data:
            # 解析材料和容器编号
            material_code = assignment_data.get('material_code')
            container_code = assignment_data.get('container_code')

            # 查找对应的ID
            material_id = material_id_map.get(material_code)
            container_id = container_id_map.get(container_code)

            if material_id and container_id:
                assignment = MaterialAssignment(
                    packing_plan_id=packing_plan_id,
                    material_id=material_id,
                    container_id=container_id,
                    assigned_quantity=assignment_data.get('assigned_quantity', 0)
                )
                session.add(assignment)

        await session.flush()
        return len(assignments_data)

    # 添加步骤
    mst.add_step('import_materials', import_materials)
    mst.add_step('import_containers', import_containers)
    mst.add_step('import_assignments', import_assignments)

    # 执行所有步骤
    return await mst.execute()


async def transactional_delete_packing_plan(
    session: AsyncSession,
    packing_plan_id: int
) -> TransactionResult:
    """
    事务化删除装箱方案

    按照依赖关系删除：分配关系 → 物料 → 容器 → 方案

    Args:
        session: 数据库会话
        packing_plan_id: 装箱方案ID

    Returns:
        TransactionResult: 执行结果
    """
    from sqlalchemy import delete
    from app.models.material import Material
    from app.models.container import Container
    from app.models.material_assignment import MaterialAssignment
    from app.models.packing_plan import PackingPlan

    logger.info(f"开始事务化删除装箱方案: {packing_plan_id}")

    mst = MultiStepTransaction(session)

    # 步骤1：删除分配关系
    async def delete_assignments():
        stmt = delete(MaterialAssignment).where(
            MaterialAssignment.packing_plan_id == packing_plan_id
        )
        result = await session.execute(stmt)
        return result.rowcount

    # 步骤2：删除物料
    async def delete_materials():
        stmt = delete(Material).where(
            Material.packing_plan_id == packing_plan_id
        )
        result = await session.execute(stmt)
        return result.rowcount

    # 步骤3：删除容器
    async def delete_containers():
        stmt = delete(Container).where(
            Container.packing_plan_id == packing_plan_id
        )
        result = await session.execute(stmt)
        return result.rowcount

    # 步骤4：删除方案
    async def delete_plan():
        stmt = delete(PackingPlan).where(
            PackingPlan.id == packing_plan_id
        )
        result = await session.execute(stmt)
        return result.rowcount

    # 添加步骤
    mst.add_step('delete_assignments', delete_assignments)
    mst.add_step('delete_materials', delete_materials)
    mst.add_step('delete_containers', delete_containers)
    mst.add_step('delete_plan', delete_plan)

    # 执行所有步骤
    return await mst.execute()


# ==================== 错误恢复工具 ====================

async def retry_with_transaction(
    session: AsyncSession,
    operation: Callable,
    max_retries: int = 3,
    retry_delay: float = 1.0
) -> TransactionResult:
    """
    带重试的事务执行

    Args:
        session: 数据库会话
        operation: 要执行的操作
        max_retries: 最大重试次数
        retry_delay: 重试延迟（秒）

    Returns:
        TransactionResult: 执行结果
    """
    import asyncio

    for attempt in range(max_retries):
        logger.info(f"尝试执行事务 (第 {attempt + 1}/{max_retries} 次)")

        result = await execute_in_transaction(session, operation)

        if result.success:
            return result

        if attempt < max_retries - 1:
            logger.warning(f"事务失败，{retry_delay}秒后重试: {result.error_message}")
            await asyncio.sleep(retry_delay)
        else:
            logger.error(f"事务执行失败，已达到最大重试次数")

    return result


async def compensate_transaction(
    session: AsyncSession,
    forward_operation: Callable,
    backward_operation: Callable
) -> TransactionResult:
    """
    补偿事务模式

    尝试执行正向操作，失败时执行补偿操作

    Args:
        session: 数据库会话
        forward_operation: 正向操作
        backward_operation: 补偿操作（回滚）

    Returns:
        TransactionResult: 执行结果
    """
    logger.info("执行补偿事务")

    # 尝试执行正向操作
    result = await execute_in_transaction(session, forward_operation)

    if not result.success:
        logger.warning("正向操作失败，执行补偿操作")
        try:
            await backward_operation()
            logger.info("补偿操作执行成功")
        except Exception as e:
            logger.error(f"补偿操作失败: {e}")
            result.error_message += f"\n补偿操作也失败: {e}"

    return result


# ==================== 事务日志工具 ====================

class TransactionLogger:
    """事务操作日志记录器"""

    def __init__(self, session: AsyncSession, operation_name: str):
        self.session = session
        self.operation_name = operation_name
        self.start_time = None
        self.end_time = None

    async def log_start(self, details: Dict[str, Any] = None):
        """记录事务开始"""
        from datetime import datetime
        from app.models.operation_log import OperationLog

        self.start_time = datetime.now()

        log = OperationLog(
            operation_type='transaction_start',
            operation_name=self.operation_name,
            details=details or {},
            created_at=self.start_time
        )
        self.session.add(log)
        await self.session.flush()

    async def log_end(self, success: bool, result: Any = None, error: str = None):
        """记录事务结束"""
        from datetime import datetime
        from app.models.operation_log import OperationLog

        self.end_time = datetime.now()
        execution_time = (self.end_time - self.start_time).total_seconds()

        log = OperationLog(
            operation_type='transaction_end',
            operation_name=self.operation_name,
            details={
                'success': success,
                'execution_time': execution_time,
                'result': result,
                'error': error
            },
            created_at=self.end_time
        )
        self.session.add(log)
        await self.session.flush()


# ==================== 事务性能监控 ====================

async def monitored_transaction(
    session: AsyncSession,
    operation: Callable,
    operation_name: str = "unnamed",
    performance_threshold: float = 5.0
) -> TransactionResult:
    """
    带性能监控的事务执行

    Args:
        session: 数据库会话
        operation: 要执行的操作
        operation_name: 操作名称
        performance_threshold: 性能阈值（秒），超过将警告

    Returns:
        TransactionResult: 执行结果
    """
    import time

    start_time = time.time()
    result = await execute_in_transaction(session, operation)
    execution_time = time.time() - start_time

    # 性能检查
    if execution_time > performance_threshold:
        logger.warning(
            f"事务 '{operation_name}' 执行时间 {execution_time:.2f}秒 "
            f"超过阈值 {performance_threshold}秒"
        )

    # 记录性能指标
    logger.info(
        f"事务 '{operation_name}' 完成: "
        f"成功={result.success}, 耗时={execution_time:.3f}秒"
    )

    return result


# ==================== 快捷装饰器 ====================

def transactional(auto_commit: bool = True):
    """
    事务装饰器

    使用示例:
        @transactional()
        async def my_operation(session: AsyncSession):
            # ... 操作
            pass

    Args:
        auto_commit: 是否自动提交
    """
    def decorator(func: Callable):
        async def wrapper(session: AsyncSession, *args, **kwargs):
            async with TransactionManager(session, auto_commit=auto_commit) as tm:
                result = await func(session, *args, **kwargs)
                return result
        return wrapper
    return decorator
