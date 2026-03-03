"""
导入历史服务
提供导入历史记录的业务逻辑
"""

from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc, delete
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
from loguru import logger

from app.models.import_history import ImportHistory, ImportStatus, ImportType
from app.models.user import User
from app.models.project import Project
from app.models.packing_plan import PackingPlan
from app.schemas.import_history import (
    ImportHistoryCreate,
    ImportHistoryUpdate,
    ImportHistoryQuery,
    ImportStatistics,
    UserImportStatistics,
    ProjectImportStatistics,
    ImportErrorSummary,
    ImportErrorDetail
)


class ImportHistoryService:
    """导入历史服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== 基础 CRUD 操作 ====================

    async def create(self, data: ImportHistoryCreate) -> ImportHistory:
        """
        创建导入历史记录

        Args:
            data: 导入历史创建数据

        Returns:
            ImportHistory: 创建的导入历史记录
        """
        logger.info(f"创建导入历史记录: {data.filename}")

        import_history = ImportHistory(
            **data.model_dump(),
            status=ImportStatus.PENDING
        )

        self.db.add(import_history)
        await self.db.commit()
        await self.db.refresh(import_history)

        logger.info(f"导入历史记录创建成功: ID={import_history.id}")
        return import_history

    async def get_by_id(self, import_id: int) -> Optional[ImportHistory]:
        """
        根据ID获取导入历史

        Args:
            import_id: 导入历史ID

        Returns:
            Optional[ImportHistory]: 导入历史记录
        """
        stmt = select(ImportHistory).where(ImportHistory.id == import_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_relations(self, import_id: int) -> Optional[ImportHistory]:
        """
        获取导入历史（包含关联数据）

        Args:
            import_id: 导入历史ID

        Returns:
            Optional[ImportHistory]: 导入历史记录
        """
        stmt = (
            select(ImportHistory)
            .options(
                selectinload(ImportHistory.user),
                selectinload(ImportHistory.project),
                selectinload(ImportHistory.packing_plan)
            )
            .where(ImportHistory.id == import_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, import_id: int, data: ImportHistoryUpdate) -> Optional[ImportHistory]:
        """
        更新导入历史记录

        Args:
            import_id: 导入历史ID
            data: 更新数据

        Returns:
            Optional[ImportHistory]: 更新后的记录
        """
        import_history = await self.get_by_id(import_id)
        if not import_history:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(import_history, key, value)

        await self.db.commit()
        await self.db.refresh(import_history)

        logger.info(f"导入历史记录更新成功: ID={import_id}")
        return import_history

    async def delete(self, import_id: int) -> bool:
        """
        删除导入历史记录

        Args:
            import_id: 导入历史ID

        Returns:
            bool: 是否删除成功
        """
        import_history = await self.get_by_id(import_id)
        if not import_history:
            return False

        await self.db.delete(import_history)
        await self.db.commit()

        logger.info(f"导入历史记录删除成功: ID={import_id}")
        return True

    # ==================== 查询操作 ====================

    async def list_with_filters(
        self,
        query: ImportHistoryQuery
    ) -> Tuple[List[ImportHistory], int]:
        """
        根据条件查询导入历史列表

        Args:
            query: 查询条件

        Returns:
            Tuple[List[ImportHistory], int]: (记录列表, 总数)
        """
        # 构建基础查询
        stmt = select(ImportHistory)

        # 应用过滤条件
        conditions = []

        if query.user_id:
            conditions.append(ImportHistory.user_id == query.user_id)

        if query.project_id:
            conditions.append(ImportHistory.project_id == query.project_id)

        if query.packing_plan_id:
            conditions.append(ImportHistory.packing_plan_id == query.packing_plan_id)

        if query.import_type:
            conditions.append(ImportHistory.import_type == query.import_type)

        if query.status:
            conditions.append(ImportHistory.status == query.status)

        if query.start_date:
            conditions.append(ImportHistory.created_at >= query.start_date)

        if query.end_date:
            conditions.append(ImportHistory.created_at <= query.end_date)

        if query.filename_keyword:
            conditions.append(
                ImportHistory.filename.like(f"%{query.filename_keyword}%")
            )

        if conditions:
            stmt = stmt.where(and_(*conditions))

        # 统计总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        # 排序
        sort_column = getattr(ImportHistory, query.sort_by, ImportHistory.created_at)
        if query.sort_order == 'desc':
            stmt = stmt.order_by(desc(sort_column))
        else:
            stmt = stmt.order_by(asc(sort_column))

        # 分页
        offset = (query.page - 1) * query.page_size
        stmt = stmt.offset(offset).limit(query.page_size)

        # 执行查询
        result = await self.db.execute(stmt)
        items = result.scalars().all()

        return list(items), total

    async def get_recent_imports(
        self,
        user_id: Optional[int] = None,
        limit: int = 10
    ) -> List[ImportHistory]:
        """
        获取最近的导入记录

        Args:
            user_id: 用户ID（可选）
            limit: 数量限制

        Returns:
            List[ImportHistory]: 导入历史列表
        """
        stmt = select(ImportHistory).order_by(desc(ImportHistory.created_at)).limit(limit)

        if user_id:
            stmt = stmt.where(ImportHistory.user_id == user_id)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    # ==================== 进度管理 ====================

    async def update_progress(
        self,
        import_id: int,
        percentage: int,
        message: str
    ) -> Optional[ImportHistory]:
        """
        更新导入进度

        Args:
            import_id: 导入历史ID
            percentage: 进度百分比
            message: 进度消息

        Returns:
            Optional[ImportHistory]: 更新后的记录
        """
        import_history = await self.get_by_id(import_id)
        if not import_history:
            return None

        import_history.progress_percentage = percentage
        import_history.progress_message = message

        # 如果进度达到100%，设置为processing状态
        if percentage >= 100 and import_history.status == ImportStatus.PENDING:
            import_history.status = ImportStatus.PROCESSING

        await self.db.commit()
        await self.db.refresh(import_history)

        return import_history

    async def start_import(self, import_id: int) -> Optional[ImportHistory]:
        """
        开始导入（更新状态和开始时间）

        Args:
            import_id: 导入历史ID

        Returns:
            Optional[ImportHistory]: 更新后的记录
        """
        import_history = await self.get_by_id(import_id)
        if not import_history:
            return None

        import_history.status = ImportStatus.PROCESSING
        import_history.started_at = datetime.now()
        import_history.progress_percentage = 0

        await self.db.commit()
        await self.db.refresh(import_history)

        logger.info(f"导入开始: ID={import_id}")
        return import_history

    async def complete_import(
        self,
        import_id: int,
        success: bool,
        statistics: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        error_details: Optional[List[Dict]] = None
    ) -> Optional[ImportHistory]:
        """
        完成导入（更新状态、结果和完成时间）

        Args:
            import_id: 导入历史ID
            success: 是否成功
            statistics: 统计信息
            error_message: 错误消息
            error_details: 错误详情

        Returns:
            Optional[ImportHistory]: 更新后的记录
        """
        import_history = await self.get_by_id(import_id)
        if not import_history:
            return None

        # 更新状态
        if success:
            import_history.status = ImportStatus.COMPLETED
        elif import_history.failed_count > 0 and import_history.success_count > 0:
            import_history.status = ImportStatus.PARTIAL
        else:
            import_history.status = ImportStatus.FAILED

        # 更新完成时间和执行时间
        import_history.completed_at = datetime.now()
        if import_history.started_at:
            delta = import_history.completed_at - import_history.started_at
            import_history.execution_time = int(delta.total_seconds() * 1000)

        # 更新统计信息
        if statistics:
            import_history.statistics = statistics

        # 更新错误信息
        if error_message:
            import_history.error_message = error_message
        if error_details:
            import_history.error_details = error_details

        # 设置进度为100%
        import_history.progress_percentage = 100

        await self.db.commit()
        await self.db.refresh(import_history)

        logger.info(
            f"导入完成: ID={import_id}, 状态={import_history.status.value}, "
            f"成功={import_history.success_count}, 失败={import_history.failed_count}"
        )
        return import_history

    # ==================== 统计分析 ====================

    async def get_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> ImportStatistics:
        """
        获取导入统计信息

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            ImportStatistics: 统计信息
        """
        stmt = select(ImportHistory)

        if start_date:
            stmt = stmt.where(ImportHistory.created_at >= start_date)
        if end_date:
            stmt = stmt.where(ImportHistory.created_at <= end_date)

        result = await self.db.execute(stmt)
        records = result.scalars().all()

        total_imports = len(records)
        successful_imports = sum(1 for r in records if r.status == ImportStatus.COMPLETED)
        failed_imports = sum(1 for r in records if r.status == ImportStatus.FAILED)
        partial_imports = sum(1 for r in records if r.status == ImportStatus.PARTIAL)
        total_records_processed = sum(r.total_records for r in records)

        success_rate = (successful_imports / total_imports * 100) if total_imports > 0 else 0

        # 计算平均执行时间
        valid_execution_times = [r.execution_time for r in records if r.execution_time]
        avg_execution_time = (
            sum(valid_execution_times) / len(valid_execution_times) / 1000
            if valid_execution_times else None
        )

        return ImportStatistics(
            total_imports=total_imports,
            successful_imports=successful_imports,
            failed_imports=failed_imports,
            partial_imports=partial_imports,
            total_records_processed=total_records_processed,
            success_rate=success_rate,
            avg_execution_time=avg_execution_time
        )

    async def get_user_statistics(
        self,
        start_date: Optional[datetime] = None,
        limit: int = 10
    ) -> List[UserImportStatistics]:
        """
        获取用户导入统计

        Args:
            start_date: 开始日期
            limit: 返回数量

        Returns:
            List[UserImportStatistics]: 用户统计列表
        """
        stmt = (
            select(
                ImportHistory.user_id,
                User.username,
                func.count(ImportHistory.id).label('total_imports'),
                func.sum(
                    func.if_(ImportHistory.status == ImportStatus.COMPLETED, 1, 0)
                ).label('successful_imports'),
                func.sum(
                    func.if_(ImportHistory.status == ImportStatus.FAILED, 1, 0)
                ).label('failed_imports'),
                func.sum(ImportHistory.total_records).label('total_records'),
                func.max(ImportHistory.created_at).label('last_import_date')
            )
            .join(User, ImportHistory.user_id == User.id)
            .group_by(ImportHistory.user_id, User.username)
            .order_by(desc('total_imports'))
            .limit(limit)
        )

        if start_date:
            stmt = stmt.where(ImportHistory.created_at >= start_date)

        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            UserImportStatistics(
                user_id=row.user_id,
                username=row.username,
                total_imports=row.total_imports,
                successful_imports=row.successful_imports or 0,
                failed_imports=row.failed_imports or 0,
                total_records=row.total_records or 0,
                last_import_date=row.last_import_date
            )
            for row in rows
        ]

    async def get_project_statistics(
        self,
        start_date: Optional[datetime] = None,
        limit: int = 10
    ) -> List[ProjectImportStatistics]:
        """
        获取项目导入统计

        Args:
            start_date: 开始日期
            limit: 返回数量

        Returns:
            List[ProjectImportStatistics]: 项目统计列表
        """
        stmt = (
            select(
                ImportHistory.project_id,
                Project.project_code,
                Project.project_name,
                func.count(ImportHistory.id).label('total_imports'),
                func.sum(ImportHistory.total_records).label('total_records'),
                func.max(ImportHistory.created_at).label('last_import_date')
            )
            .join(Project, ImportHistory.project_id == Project.id)
            .where(ImportHistory.project_id.isnot(None))
            .group_by(ImportHistory.project_id, Project.project_code, Project.project_name)
            .order_by(desc('total_imports'))
            .limit(limit)
        )

        if start_date:
            stmt = stmt.where(ImportHistory.created_at >= start_date)

        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            ProjectImportStatistics(
                project_id=row.project_id,
                project_code=row.project_code,
                project_name=row.project_name or "",
                total_imports=row.total_imports,
                total_records=row.total_records or 0,
                last_import_date=row.last_import_date
            )
            for row in rows
        ]

    # ==================== 批量操作 ====================

    async def batch_delete(self, ids: List[int]) -> Tuple[int, List[int]]:
        """
        批量删除导入历史记录

        Args:
            ids: ID列表

        Returns:
            Tuple[int, List[int]]: (删除数量, 失败的ID列表)
        """
        failed_ids = []
        deleted_count = 0

        for import_id in ids:
            success = await self.delete(import_id)
            if success:
                deleted_count += 1
            else:
                failed_ids.append(import_id)

        logger.info(f"批量删除完成: 成功={deleted_count}, 失败={len(failed_ids)}")
        return deleted_count, failed_ids

    async def cleanup_old_records(self, days: int = 90) -> int:
        """
        清理旧的导入历史记录

        Args:
            days: 保留天数

        Returns:
            int: 删除的记录数
        """
        cutoff_date = datetime.now() - timedelta(days=days)

        stmt = delete(ImportHistory).where(
            and_(
                ImportHistory.created_at < cutoff_date,
                ImportHistory.status.in_([ImportStatus.COMPLETED, ImportStatus.FAILED])
            )
        )

        result = await self.db.execute(stmt)
        await self.db.commit()

        deleted_count = result.rowcount
        logger.info(f"清理旧记录: 删除了 {deleted_count} 条记录（{days}天前）")

        return deleted_count
