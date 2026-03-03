"""
事务管理器
提供灵活的事务控制和回滚机制
"""

from typing import Optional, Any, Callable, TypeVar, Generic
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from loguru import logger
from datetime import datetime


T = TypeVar('T')


class TransactionError(Exception):
    """事务操作异常"""
    pass


class SavepointError(TransactionError):
    """保存点操作异常"""
    pass


class TransactionResult(Generic[T]):
    """
    事务执行结果

    封装事务执行的结果、错误信息和执行时间
    """

    def __init__(
        self,
        success: bool,
        data: Optional[T] = None,
        error: Optional[Exception] = None,
        error_message: str = "",
        execution_time: float = 0.0,
        rollback_performed: bool = False
    ):
        self.success = success
        self.data = data
        self.error = error
        self.error_message = error_message
        self.execution_time = execution_time
        self.rollback_performed = rollback_performed
        self.timestamp = datetime.now()

    def __repr__(self):
        status = "成功" if self.success else "失败"
        rollback_info = f", 已回滚" if self.rollback_performed else ""
        return (
            f"<TransactionResult {status}{rollback_info}, "
            f"耗时={self.execution_time:.3f}秒>"
        )


class TransactionManager:
    """
    事务管理器

    提供事务上下文管理、保存点支持、自动回滚等功能

    使用示例:
        async with TransactionManager(db) as tm:
            # 创建保存点
            await tm.create_savepoint('sp1')

            # 执行操作
            result = await some_operation()

            if error:
                # 回滚到保存点
                await tm.rollback_to_savepoint('sp1')
            else:
                # 释放保存点
                await tm.release_savepoint('sp1')
    """

    def __init__(self, session: AsyncSession, auto_commit: bool = True):
        """
        初始化事务管理器

        Args:
            session: 数据库会话
            auto_commit: 是否在退出上下文时自动提交
        """
        self.session = session
        self.auto_commit = auto_commit
        self._savepoints: dict[str, Any] = {}
        self._in_transaction = False
        self._committed = False
        self._rolled_back = False

    async def __aenter__(self):
        """进入事务上下文"""
        logger.debug("开始事务")
        self._in_transaction = True
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """退出事务上下文"""
        try:
            if exc_type is not None:
                # 发生异常，执行回滚
                logger.error(f"事务异常: {exc_type.__name__}: {exc_val}")
                await self.rollback()
                return False  # 重新抛出异常

            if self.auto_commit and not self._committed and not self._rolled_back:
                # 自动提交
                await self.commit()

            return True

        finally:
            self._in_transaction = False
            # 清理保存点
            self._savepoints.clear()

    async def commit(self):
        """提交事务"""
        if self._committed:
            logger.warning("事务已提交，忽略重复提交")
            return

        if self._rolled_back:
            raise TransactionError("事务已回滚，无法提交")

        try:
            logger.debug("提交事务")
            await self.session.commit()
            self._committed = True
        except SQLAlchemyError as e:
            logger.error(f"事务提交失败: {e}")
            await self.rollback()
            raise TransactionError(f"事务提交失败: {e}") from e

    async def rollback(self):
        """回滚整个事务"""
        if self._rolled_back:
            logger.warning("事务已回滚，忽略重复回滚")
            return

        try:
            logger.debug("回滚事务")
            await self.session.rollback()
            self._rolled_back = True
        except SQLAlchemyError as e:
            logger.error(f"事务回滚失败: {e}")
            raise TransactionError(f"事务回滚失败: {e}") from e

    async def create_savepoint(self, name: str):
        """
        创建保存点

        Args:
            name: 保存点名称

        Raises:
            SavepointError: 保存点已存在
        """
        if name in self._savepoints:
            raise SavepointError(f"保存点 '{name}' 已存在")

        try:
            logger.debug(f"创建保存点: {name}")
            # 使用嵌套事务（SAVEPOINT）
            savepoint = await self.session.begin_nested()
            self._savepoints[name] = savepoint
        except SQLAlchemyError as e:
            logger.error(f"创建保存点失败: {e}")
            raise SavepointError(f"创建保存点失败: {e}") from e

    async def rollback_to_savepoint(self, name: str):
        """
        回滚到指定保存点

        Args:
            name: 保存点名称

        Raises:
            SavepointError: 保存点不存在
        """
        if name not in self._savepoints:
            raise SavepointError(f"保存点 '{name}' 不存在")

        try:
            logger.debug(f"回滚到保存点: {name}")
            savepoint = self._savepoints[name]
            await savepoint.rollback()
            # 移除该保存点
            del self._savepoints[name]
        except SQLAlchemyError as e:
            logger.error(f"回滚到保存点失败: {e}")
            raise SavepointError(f"回滚到保存点失败: {e}") from e

    async def release_savepoint(self, name: str):
        """
        释放保存点（确认操作）

        Args:
            name: 保存点名称

        Raises:
            SavepointError: 保存点不存在
        """
        if name not in self._savepoints:
            raise SavepointError(f"保存点 '{name}' 不存在")

        try:
            logger.debug(f"释放保存点: {name}")
            savepoint = self._savepoints[name]
            await savepoint.commit()
            # 移除该保存点
            del self._savepoints[name]
        except SQLAlchemyError as e:
            logger.error(f"释放保存点失败: {e}")
            raise SavepointError(f"释放保存点失败: {e}") from e

    def has_savepoint(self, name: str) -> bool:
        """检查保存点是否存在"""
        return name in self._savepoints

    @property
    def is_committed(self) -> bool:
        """事务是否已提交"""
        return self._committed

    @property
    def is_rolled_back(self) -> bool:
        """事务是否已回滚"""
        return self._rolled_back

    @property
    def is_active(self) -> bool:
        """事务是否活跃"""
        return self._in_transaction and not self._committed and not self._rolled_back


@asynccontextmanager
async def transaction_scope(
    session: AsyncSession,
    auto_commit: bool = True
):
    """
    事务上下文管理器（装饰器形式）

    使用示例:
        async with transaction_scope(db) as tm:
            await tm.create_savepoint('sp1')
            # ... 操作
            await tm.release_savepoint('sp1')

    Args:
        session: 数据库会话
        auto_commit: 是否自动提交

    Yields:
        TransactionManager: 事务管理器实例
    """
    tm = TransactionManager(session, auto_commit=auto_commit)
    async with tm:
        yield tm


async def execute_in_transaction(
    session: AsyncSession,
    operation: Callable[[], Any],
    auto_rollback: bool = True
) -> TransactionResult:
    """
    在事务中执行操作

    Args:
        session: 数据库会话
        operation: 要执行的异步操作
        auto_rollback: 出错时是否自动回滚

    Returns:
        TransactionResult: 执行结果
    """
    import time
    start_time = time.time()

    try:
        async with TransactionManager(session) as tm:
            result = await operation()
            execution_time = time.time() - start_time

            return TransactionResult(
                success=True,
                data=result,
                execution_time=execution_time,
                rollback_performed=False
            )

    except Exception as e:
        execution_time = time.time() - start_time
        logger.error(f"事务执行失败: {e}")

        rollback_performed = False
        if auto_rollback:
            try:
                await session.rollback()
                rollback_performed = True
            except Exception as rollback_error:
                logger.error(f"回滚失败: {rollback_error}")

        return TransactionResult(
            success=False,
            error=e,
            error_message=str(e),
            execution_time=execution_time,
            rollback_performed=rollback_performed
        )


class MultiStepTransaction:
    """
    多步骤事务管理器

    支持复杂的多步骤操作，每步可以有独立的保存点

    使用示例:
        mst = MultiStepTransaction(db)
        await mst.add_step('step1', operation1)
        await mst.add_step('step2', operation2)
        result = await mst.execute()
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.steps: list[tuple[str, Callable]] = []
        self.results: dict[str, Any] = {}
        self.errors: dict[str, Exception] = {}

    def add_step(self, name: str, operation: Callable):
        """
        添加执行步骤

        Args:
            name: 步骤名称
            operation: 要执行的操作（异步函数）
        """
        self.steps.append((name, operation))

    async def execute(self) -> TransactionResult:
        """
        执行所有步骤

        每个步骤都有独立的保存点，失败时只回滚到上一个保存点

        Returns:
            TransactionResult: 执行结果
        """
        import time
        start_time = time.time()

        try:
            async with TransactionManager(self.session, auto_commit=False) as tm:
                for i, (step_name, operation) in enumerate(self.steps):
                    savepoint_name = f"step_{i}_{step_name}"

                    try:
                        # 创建保存点
                        await tm.create_savepoint(savepoint_name)
                        logger.info(f"执行步骤: {step_name}")

                        # 执行操作
                        result = await operation()
                        self.results[step_name] = result

                        # 释放保存点
                        await tm.release_savepoint(savepoint_name)
                        logger.info(f"步骤 {step_name} 完成")

                    except Exception as e:
                        logger.error(f"步骤 {step_name} 失败: {e}")
                        self.errors[step_name] = e

                        # 回滚到保存点
                        if tm.has_savepoint(savepoint_name):
                            await tm.rollback_to_savepoint(savepoint_name)

                        # 根据策略决定是否继续
                        # 这里选择失败后停止
                        raise TransactionError(
                            f"多步骤事务在步骤 '{step_name}' 失败: {e}"
                        ) from e

                # 所有步骤成功，提交事务
                await tm.commit()
                execution_time = time.time() - start_time

                return TransactionResult(
                    success=True,
                    data=self.results,
                    execution_time=execution_time,
                    rollback_performed=False
                )

        except Exception as e:
            execution_time = time.time() - start_time
            return TransactionResult(
                success=False,
                error=e,
                error_message=str(e),
                execution_time=execution_time,
                rollback_performed=True
            )


# ==================== 快捷函数 ====================

async def with_transaction(
    session: AsyncSession,
    func: Callable,
    *args,
    **kwargs
) -> TransactionResult:
    """
    快捷函数：在事务中执行函数

    Args:
        session: 数据库会话
        func: 要执行的异步函数
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        TransactionResult: 执行结果
    """
    async def operation():
        return await func(*args, **kwargs)

    return await execute_in_transaction(session, operation)
