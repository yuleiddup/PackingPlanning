"""
批量操作工具函数
提供高性能的批量数据库操作支持
"""

from typing import List, Dict, Any, TypeVar, Type, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, update, delete
from loguru import logger
import time

T = TypeVar('T')


class BatchOperationResult:
    """批量操作结果"""

    def __init__(self):
        self.created_count = 0
        self.updated_count = 0
        self.deleted_count = 0
        self.created_ids: List[int] = []
        self.errors: List[Dict[str, Any]] = []
        self.execution_time: float = 0.0
        self.success = True

    def add_error(self, index: int, data: Dict, message: str):
        """添加错误记录"""
        self.errors.append({
            'index': index,
            'data': data,
            'message': message
        })
        self.success = False


async def batch_insert(
    db: AsyncSession,
    model: Type[T],
    data_list: List[Dict[str, Any]],
    batch_size: int = 100,
    return_ids: bool = True
) -> BatchOperationResult:
    """
    批量插入数据

    Args:
        db: 数据库会话
        model: SQLAlchemy模型类
        data_list: 要插入的数据列表
        batch_size: 每批次大小，默认100
        return_ids: 是否返回创建的ID列表

    Returns:
        BatchOperationResult: 批量操作结果
    """
    result = BatchOperationResult()
    start_time = time.time()

    try:
        total = len(data_list)
        logger.info(f"开始批量插入 {total} 条 {model.__tablename__} 记录")

        # 分批处理
        for i in range(0, total, batch_size):
            batch = data_list[i:i + batch_size]

            try:
                if return_ids:
                    # MySQL不支持RETURNING，使用ORM方式逐条插入以获取ID
                    # 虽然比原生SQL慢，但兼容性更好
                    for item in batch:
                        obj = model(**item)
                        db.add(obj)
                        await db.flush()  # 立即获取ID
                        result.created_ids.append(obj.id)
                    result.created_count += len(batch)
                else:
                    # 不需要返回ID时，使用批量插入（更快）
                    stmt = insert(model).values(batch)
                    await db.execute(stmt)
                    result.created_count += len(batch)

                logger.debug(f"批次 {i // batch_size + 1}: 插入 {len(batch)} 条记录")

            except Exception as e:
                logger.error(f"批次 {i // batch_size + 1} 插入失败: {str(e)}")
                # 记录错误但继续处理其他批次
                for idx, item in enumerate(batch):
                    result.add_error(i + idx, item, str(e))

        # 提交事务
        await db.commit()

        result.execution_time = time.time() - start_time
        logger.info(
            f"批量插入完成: 成功 {result.created_count} 条, "
            f"错误 {len(result.errors)} 条, "
            f"耗时 {result.execution_time:.3f}秒"
        )

    except Exception as e:
        logger.error(f"批量插入失败: {str(e)}")
        await db.rollback()
        result.success = False
        result.add_error(-1, {}, f"批量插入失败: {str(e)}")

    return result


async def batch_insert_with_validation(
    db: AsyncSession,
    model: Type[T],
    data_list: List[Dict[str, Any]],
    validator_func: Optional[callable] = None,
    batch_size: int = 100
) -> BatchOperationResult:
    """
    批量插入数据（带验证）

    Args:
        db: 数据库会话
        model: SQLAlchemy模型类
        data_list: 要插入的数据列表
        validator_func: 验证函数，接收单条数据，返回(is_valid, error_message)
        batch_size: 每批次大小

    Returns:
        BatchOperationResult: 批量操作结果
    """
    result = BatchOperationResult()
    start_time = time.time()

    # 验证数据
    valid_data = []
    for idx, item in enumerate(data_list):
        if validator_func:
            is_valid, error_msg = validator_func(item)
            if not is_valid:
                result.add_error(idx, item, error_msg)
                continue
        valid_data.append(item)

    if not valid_data:
        logger.warning("没有有效数据可插入")
        result.execution_time = time.time() - start_time
        return result

    # 批量插入有效数据
    insert_result = await batch_insert(db, model, valid_data, batch_size)

    # 合并结果
    result.created_count = insert_result.created_count
    result.created_ids = insert_result.created_ids
    result.errors.extend(insert_result.errors)
    result.execution_time = time.time() - start_time
    result.success = len(result.errors) == 0

    return result


async def batch_update(
    db: AsyncSession,
    model: Type[T],
    updates: List[Dict[str, Any]],
    id_field: str = 'id'
) -> BatchOperationResult:
    """
    批量更新数据

    Args:
        db: 数据库会话
        model: SQLAlchemy模型类
        updates: 更新数据列表，每项必须包含id_field
        id_field: ID字段名，默认'id'

    Returns:
        BatchOperationResult: 批量操作结果
    """
    result = BatchOperationResult()
    start_time = time.time()

    try:
        logger.info(f"开始批量更新 {len(updates)} 条 {model.__tablename__} 记录")

        for idx, update_data in enumerate(updates):
            if id_field not in update_data:
                result.add_error(idx, update_data, f"缺少{id_field}字段")
                continue

            try:
                record_id = update_data[id_field]
                # 移除ID字段，避免更新ID
                update_values = {k: v for k, v in update_data.items() if k != id_field}

                stmt = (
                    update(model)
                    .where(getattr(model, id_field) == record_id)
                    .values(**update_values)
                )

                await db.execute(stmt)
                result.updated_count += 1

            except Exception as e:
                logger.error(f"更新记录 {update_data.get(id_field)} 失败: {str(e)}")
                result.add_error(idx, update_data, str(e))

        await db.commit()

        result.execution_time = time.time() - start_time
        logger.info(
            f"批量更新完成: 成功 {result.updated_count} 条, "
            f"错误 {len(result.errors)} 条, "
            f"耗时 {result.execution_time:.3f}秒"
        )

    except Exception as e:
        logger.error(f"批量更新失败: {str(e)}")
        await db.rollback()
        result.success = False
        result.add_error(-1, {}, f"批量更新失败: {str(e)}")

    return result


async def batch_delete(
    db: AsyncSession,
    model: Type[T],
    ids: List[int],
    id_field: str = 'id'
) -> BatchOperationResult:
    """
    批量删除数据

    Args:
        db: 数据库会话
        model: SQLAlchemy模型类
        ids: 要删除的ID列表
        id_field: ID字段名，默认'id'

    Returns:
        BatchOperationResult: 批量操作结果
    """
    result = BatchOperationResult()
    start_time = time.time()

    try:
        logger.info(f"开始批量删除 {len(ids)} 条 {model.__tablename__} 记录")

        stmt = delete(model).where(getattr(model, id_field).in_(ids))
        exec_result = await db.execute(stmt)

        result.deleted_count = exec_result.rowcount
        await db.commit()

        result.execution_time = time.time() - start_time
        logger.info(
            f"批量删除完成: 删除 {result.deleted_count} 条, "
            f"耗时 {result.execution_time:.3f}秒"
        )

    except Exception as e:
        logger.error(f"批量删除失败: {str(e)}")
        await db.rollback()
        result.success = False
        result.add_error(-1, {'ids': ids}, f"批量删除失败: {str(e)}")

    return result


async def batch_upsert(
    db: AsyncSession,
    model: Type[T],
    data_list: List[Dict[str, Any]],
    unique_fields: List[str],
    batch_size: int = 100
) -> BatchOperationResult:
    """
    批量插入或更新（Upsert）

    如果记录存在（根据unique_fields判断）则更新，否则插入

    Args:
        db: 数据库会话
        model: SQLAlchemy模型类
        data_list: 数据列表
        unique_fields: 唯一性字段列表
        batch_size: 每批次大小

    Returns:
        BatchOperationResult: 批量操作结果
    """
    result = BatchOperationResult()
    start_time = time.time()

    try:
        logger.info(f"开始批量Upsert {len(data_list)} 条 {model.__tablename__} 记录")

        # MySQL使用INSERT ... ON DUPLICATE KEY UPDATE
        # PostgreSQL使用INSERT ... ON CONFLICT DO UPDATE

        for i in range(0, len(data_list), batch_size):
            batch = data_list[i:i + batch_size]

            # 这里简化实现，实际应根据数据库类型使用不同的SQL
            # 当前实现：先尝试插入，如果失败则更新
            for idx, item in enumerate(batch):
                try:
                    # 尝试插入
                    stmt = insert(model).values(item)
                    exec_result = await db.execute(stmt)
                    result.created_count += 1

                    if hasattr(exec_result, 'inserted_primary_key'):
                        result.created_ids.append(exec_result.inserted_primary_key[0])

                except Exception:
                    # 插入失败，尝试更新
                    try:
                        # 构建WHERE条件
                        conditions = [
                            getattr(model, field) == item[field]
                            for field in unique_fields
                            if field in item
                        ]

                        if conditions:
                            stmt = update(model).where(*conditions).values(item)
                            await db.execute(stmt)
                            result.updated_count += 1
                        else:
                            result.add_error(
                                i + idx, item,
                                f"缺少唯一性字段: {unique_fields}"
                            )
                    except Exception as e:
                        result.add_error(i + idx, item, str(e))

        await db.commit()

        result.execution_time = time.time() - start_time
        logger.info(
            f"批量Upsert完成: 插入 {result.created_count} 条, "
            f"更新 {result.updated_count} 条, "
            f"错误 {len(result.errors)} 条, "
            f"耗时 {result.execution_time:.3f}秒"
        )

    except Exception as e:
        logger.error(f"批量Upsert失败: {str(e)}")
        await db.rollback()
        result.success = False
        result.add_error(-1, {}, f"批量Upsert失败: {str(e)}")

    return result


def chunk_list(data: List[Any], chunk_size: int) -> List[List[Any]]:
    """
    将列表分块

    Args:
        data: 原始列表
        chunk_size: 每块大小

    Returns:
        分块后的列表
    """
    return [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
