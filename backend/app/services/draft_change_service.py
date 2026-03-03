"""
Draft Change Service - 草稿变更记录服务
"""
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from app.models.draft_change import DraftChange, DraftChangeType
from app.models.packing_plan import PackingPlan, PlanStatus
from app.models.user import User
from app.schemas.draft_change import (
    DraftChangeCreate,
    DraftChangeQuery,
    DraftChangeListResponse,
    DraftChangeResponse,
    ChangelogSummary,
    ChangelogResponse
)


class DraftChangeService:
    """草稿变更记录服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def record_change(
        self,
        plan_id: int,
        change_type: DraftChangeType,
        entity_type: str,
        entity_id: Optional[int],
        old_data: Optional[Dict[str, Any]],
        new_data: Optional[Dict[str, Any]],
        user_id: int,
        description: Optional[str] = None
    ) -> Optional[DraftChange]:
        """
        记录单个变更（支持合并同一实体的多次变更）

        Args:
            plan_id: 装箱方案ID
            change_type: 变更类型
            entity_type: 实体类型 (material, assignment, container, batch)
            entity_id: 实体ID
            old_data: 变更前数据
            new_data: 变更后数据
            user_id: 操作用户ID
            description: 变更描述（可选，自动生成）

        Returns:
            创建或更新的变更记录，如果没有实际变化则返回 None
        """
        # 对于更新操作，检查是否有实际的字段变化（排除序号等系统字段）
        if change_type in [DraftChangeType.CONTAINER_UPDATED, DraftChangeType.MATERIAL_UPDATED,
                          DraftChangeType.ASSIGNMENT_UPDATED]:
            if not self._has_meaningful_changes(old_data, new_data, entity_type):
                # 没有实际变化（可能只是调整了顺序），跳过记录
                return None

        # 对于更新操作，查找是否已有该实体的同类型变更记录
        # 注意：只合并同类型记录，不将 UPDATE 合并到 CREATE，以保持变更历史的准确性
        existing_change = None
        if change_type in [DraftChangeType.CONTAINER_UPDATED, DraftChangeType.MATERIAL_UPDATED,
                          DraftChangeType.ASSIGNMENT_UPDATED] and entity_id:
            # 只查询同类型的变更记录（UPDATED 只与 UPDATED 合并）
            # 这样可以保持变更类型的准确性，避免 UPDATE 被合并到 CREATE 导致 old_data 丢失
            query = select(DraftChange).where(
                and_(
                    DraftChange.plan_id == plan_id,
                    DraftChange.entity_type == entity_type,
                    DraftChange.entity_id == entity_id,
                    DraftChange.change_type == change_type  # 只匹配同类型
                )
            ).order_by(DraftChange.created_at.desc()).limit(1)

            result = await self.db.execute(query)
            existing_change = result.scalar_one_or_none()

        if existing_change:
            # 如果找到已有记录，更新它而不是创建新记录
            # 保持原始的 old_data（第一次修改前的状态），更新 new_data（最新状态）
            existing_change.new_data = new_data
            existing_change.created_by = user_id  # 更新最后操作人

            # 重新生成描述（基于原始 old_data 和最新 new_data）
            existing_change.description = self._generate_description(
                existing_change.change_type,
                entity_type,
                existing_change.old_data,
                new_data
            )

            return existing_change
        else:
            # 没有找到已有记录，创建新记录
            # 自动生成描述（如果未提供）
            if not description:
                description = self._generate_description(
                    change_type, entity_type, old_data, new_data
                )

            # 创建变更记录
            change = DraftChange(
                plan_id=plan_id,
                change_type=change_type,
                entity_type=entity_type,
                entity_id=entity_id,
                old_data=old_data,
                new_data=new_data,
                description=description,
                created_by=user_id
            )

            self.db.add(change)
            # 不在这里commit，让调用者控制事务
            # await self.db.commit()
            # await self.db.refresh(change)

            return change

    async def record_batch_changes(
        self,
        plan_id: int,
        changes: List[Dict[str, Any]],
        user_id: int
    ) -> List[DraftChange]:
        """
        批量记录变更

        Args:
            plan_id: 装箱方案ID
            changes: 变更列表
            user_id: 操作用户ID

        Returns:
            创建的变更记录列表
        """
        change_records = []

        for change_data in changes:
            description = change_data.get('description') or self._generate_description(
                change_data['change_type'],
                change_data['entity_type'],
                change_data.get('old_data'),
                change_data.get('new_data')
            )

            change = DraftChange(
                plan_id=plan_id,
                change_type=change_data['change_type'],
                entity_type=change_data['entity_type'],
                entity_id=change_data.get('entity_id'),
                old_data=change_data.get('old_data'),
                new_data=change_data.get('new_data'),
                description=description,
                created_by=user_id
            )
            change_records.append(change)

        # 批量插入
        self.db.add_all(change_records)
        await self.db.commit()

        return change_records

    async def get_changes(
        self,
        query: DraftChangeQuery
    ) -> DraftChangeListResponse:
        """
        查询变更历史

        Args:
            query: 查询参数

        Returns:
            变更记录列表和分页信息
        """
        # 构建查询条件
        conditions = [DraftChange.plan_id == query.plan_id]

        if query.change_type:
            conditions.append(DraftChange.change_type == query.change_type)

        if query.entity_type:
            conditions.append(DraftChange.entity_type == query.entity_type)

        # 处理 operation 筛选（匹配 change_type 的后缀）
        if query.operation:
            # operation 是 created, updated, deleted, moved
            # change_type 格式是 material_created, assignment_moved 等
            # 使用 LIKE 匹配后缀
            from sqlalchemy import or_, cast, String
            conditions.append(cast(DraftChange.change_type, String).like(f'%_{query.operation}'))

        if query.start_date:
            conditions.append(DraftChange.created_at >= query.start_date)

        if query.end_date:
            conditions.append(DraftChange.created_at <= query.end_date)

        if query.is_archived is not None:
            conditions.append(DraftChange.is_archived == query.is_archived)

        # 查询总数
        count_stmt = select(func.count()).select_from(DraftChange).where(and_(*conditions))
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # 查询数据（预加载用户信息）
        offset = (query.page - 1) * query.page_size
        stmt = (
            select(DraftChange)
            .options(selectinload(DraftChange.creator))
            .where(and_(*conditions))
            .order_by(DraftChange.created_at.desc())
            .offset(offset)
            .limit(query.page_size)
        )

        result = await self.db.execute(stmt)
        changes = result.scalars().all()

        # 手动构建响应，添加用户名
        items = []
        for change in changes:
            change_dict = {
                'id': change.id,
                'plan_id': change.plan_id,
                'change_type': change.change_type,
                'entity_type': change.entity_type,
                'entity_id': change.entity_id,
                'old_data': change.old_data,
                'new_data': change.new_data,
                'description': change.description,
                'created_by': change.created_by,
                'created_by_name': (change.creator.full_name or change.creator.username) if change.creator else None,
                'created_at': change.created_at,
                'is_archived': change.is_archived
            }
            items.append(DraftChangeResponse(**change_dict))

        return DraftChangeListResponse(
            total=total,
            page=query.page,
            page_size=query.page_size,
            items=items
        )

    async def get_change_by_id(self, change_id: int) -> Optional[DraftChange]:
        """
        根据ID获取单个变更记录详情

        Args:
            change_id: 变更记录ID

        Returns:
            变更记录，如果不存在返回 None
        """
        stmt = (
            select(DraftChange)
            .options(selectinload(DraftChange.creator))
            .where(DraftChange.id == change_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def generate_changelog(self, plan_id: int) -> ChangelogResponse:
        """
        生成 changelog 摘要

        Args:
            plan_id: 装箱方案ID

        Returns:
            Changelog 摘要
        """
        # 查询所有未归档的变更
        stmt = select(DraftChange).where(
            and_(
                DraftChange.plan_id == plan_id,
                DraftChange.is_archived == 0
            )
        ).order_by(DraftChange.created_at)

        result = await self.db.execute(stmt)
        changes = result.scalars().all()

        # 初始化统计
        summary = ChangelogSummary()

        # 统计各类变更
        for change in changes:
            if change.change_type == DraftChangeType.MATERIAL_CREATED:
                summary.materials["added"] += 1
            elif change.change_type == DraftChangeType.MATERIAL_UPDATED:
                summary.materials["updated"] += 1
            elif change.change_type == DraftChangeType.MATERIAL_DELETED:
                summary.materials["deleted"] += 1
            elif change.change_type == DraftChangeType.CONTAINER_CREATED:
                summary.containers["added"] += 1
            elif change.change_type == DraftChangeType.CONTAINER_UPDATED:
                summary.containers["updated"] += 1
            elif change.change_type == DraftChangeType.CONTAINER_DELETED:
                summary.containers["deleted"] += 1
            elif change.change_type == DraftChangeType.ASSIGNMENT_CREATED:
                summary.assignments["created"] += 1
            elif change.change_type == DraftChangeType.ASSIGNMENT_MOVED:
                summary.assignments["moved"] += 1
            elif change.change_type == DraftChangeType.ASSIGNMENT_UPDATED:
                summary.assignments["updated"] += 1
            elif change.change_type == DraftChangeType.ASSIGNMENT_DELETED:
                summary.assignments["deleted"] += 1

        summary.total_changes = len(changes)

        # 生成变更亮点
        highlights = self._generate_highlights(summary, changes)
        summary.highlights = highlights

        return ChangelogResponse(
            plan_id=plan_id,
            summary=summary,
            generated_at=datetime.now()
        )

    async def archive_changes(self, plan_id: int, version: str = None) -> int:
        """
        归档变更记录（发布后调用）

        Args:
            plan_id: 装箱方案ID
            version: 归档时的版本号（用于区分不同版本的变更）

        Returns:
            归档的记录数
        """
        stmt = select(DraftChange).where(
            and_(
                DraftChange.plan_id == plan_id,
                DraftChange.is_archived == 0
            )
        )

        result = await self.db.execute(stmt)
        changes = result.scalars().all()

        for change in changes:
            change.is_archived = 1
            change.archived_at_version = version  # 记录归档时的版本号

        await self.db.commit()
        return len(changes)

    def _generate_description(
        self,
        change_type: DraftChangeType,
        entity_type: str,
        old_data: Optional[Dict[str, Any]],
        new_data: Optional[Dict[str, Any]]
    ) -> str:
        """生成变更描述 - 使用自然语言描述字段变化"""

        # 辅助函数：获取物料显示编码（优先使用零件图号）
        def get_material_display_code(data: Optional[Dict[str, Any]]) -> str:
            if not data:
                return '未知'
            # 优先使用 part_drawing，如果为空则使用 description，最后才使用 material_code
            return data.get('part_drawing') or data.get('description') or data.get('material_code') or '未知'

        # 物料操作
        if change_type == DraftChangeType.MATERIAL_CREATED:
            code = get_material_display_code(new_data)
            desc = new_data.get('description', '') if new_data else ''
            # 如果 code 和 desc 相同，不重复显示
            if code == desc or not desc:
                return f"新增物料: {code}"
            return f"新增物料: {code} ({desc})"

        elif change_type == DraftChangeType.MATERIAL_UPDATED:
            code = get_material_display_code(new_data)
            changes = self._format_field_changes(old_data, new_data, 'material')
            return f"修改物料 {code}: {changes}"

        elif change_type == DraftChangeType.MATERIAL_DELETED:
            code = get_material_display_code(old_data)
            desc = old_data.get('description', '') if old_data else ''
            # 如果 code 和 desc 相同，不重复显示
            if code == desc or not desc:
                return f"删除物料: {code}"
            return f"删除物料: {code} ({desc})"

        # 箱件操作
        elif change_type == DraftChangeType.CONTAINER_CREATED:
            code = new_data.get('container_code', '未知') if new_data else '未知'
            name = new_data.get('container_name', '') if new_data else ''
            return f"新增箱件: {code} ({name})" if name else f"新增箱件: {code}"

        elif change_type == DraftChangeType.CONTAINER_UPDATED:
            # 使用原始箱号作为标识符（修改前的箱号）
            code = old_data.get('container_code', '未知') if old_data else '未知'
            changes = self._format_field_changes(old_data, new_data, 'container')
            return f"修改箱件 {code}: {changes}"

        elif change_type == DraftChangeType.CONTAINER_DELETED:
            code = old_data.get('container_code', '未知') if old_data else '未知'
            name = old_data.get('container_name', '') if old_data else ''
            return f"删除箱件: {code} ({name})" if name else f"删除箱件: {code}"

        # 分配关系操作
        elif change_type == DraftChangeType.ASSIGNMENT_CREATED:
            material_code = get_material_display_code(new_data)
            container_code = new_data.get('container_code') if new_data else None
            # 处理未分配的情况
            if container_code is None or container_code == '' or str(container_code).lower() == 'none':
                container_display = '未分配（物料库）'
            else:
                container_display = f"箱件 {container_code}"
            quantity = new_data.get('packed_quantity', 0) if new_data else 0
            return f"将物料 {material_code} 分配到{container_display}，数量: {quantity}"

        elif change_type == DraftChangeType.ASSIGNMENT_MOVED:
            material_code = get_material_display_code(new_data)
            old_container = old_data.get('container_code') if old_data else None
            new_container = new_data.get('container_code') if new_data else None
            # 处理未分配的情况
            if old_container is None or old_container == '' or str(old_container).lower() == 'none':
                old_display = '未分配（物料库）'
            else:
                old_display = f"箱件 {old_container}"
            if new_container is None or new_container == '' or str(new_container).lower() == 'none':
                new_display = '未分配（物料库）'
            else:
                new_display = f"箱件 {new_container}"
            quantity = new_data.get('packed_quantity', 0) if new_data else 0
            return f"物料 {material_code} 从{old_display}移动到{new_display}，数量: {quantity}"

        elif change_type == DraftChangeType.ASSIGNMENT_UPDATED:
            material_code = get_material_display_code(new_data)
            container_code = new_data.get('container_code') if new_data else None
            # 处理未分配的情况
            if container_code is None or container_code == '' or str(container_code).lower() == 'none':
                container_display = '未分配（物料库）'
            else:
                container_display = f"箱件 {container_code}"
            changes = self._format_field_changes(old_data, new_data, 'assignment')
            return f"修改物料 {material_code} 在{container_display}的分配: {changes}"

        elif change_type == DraftChangeType.ASSIGNMENT_DELETED:
            material_code = get_material_display_code(old_data)
            container_code = old_data.get('container_code') if old_data else None
            # 处理未分配的情况
            if container_code is None or container_code == '' or str(container_code).lower() == 'none':
                container_display = '未分配（物料库）'
            else:
                container_display = f"箱件 {container_code}"
            quantity = old_data.get('packed_quantity', 0) if old_data else 0
            return f"删除物料 {material_code} 在{container_display}的分配（数量: {quantity}）"

        # 批量操作
        elif change_type == DraftChangeType.BATCH_IMPORT:
            count = len(new_data.get('items', [])) if new_data else 0
            return f"批量导入 {count} 项数据"

        return f"{change_type.value} 操作"

    def _format_field_changes(
        self,
        old_data: Optional[Dict[str, Any]],
        new_data: Optional[Dict[str, Any]],
        entity_type: str
    ) -> str:
        """
        格式化字段变化为自然语言描述

        Args:
            old_data: 变更前数据
            new_data: 变更后数据
            entity_type: 实体类型 (material, container, assignment)

        Returns:
            自然语言描述的字段变化
        """
        if not old_data or not new_data:
            return "无详细变更信息"

        # 字段中文名称映射（简短版本，与前端一致）
        field_labels = {
            # 物料字段
            'material_code': '物料编号',
            'description': '描述',
            'component_drawing': '组件图号',
            'specification': '规格',
            'weight': '重量',
            'unit': '单位',
            'quantity': '数量',
            # 箱件字段
            'container_code': '箱号',
            'container_name': '名称',
            'length': '长',
            'width': '宽',
            'height': '高',
            'net_weight': '净重',
            'gross_weight': '毛重',
            'packaging_method': '装箱方式',
            'packaging_supplier': '供方',
            'packing_drawing': '装箱图号',
            'sequence_number': '序号',
            # 分配关系字段
            'packed_quantity': '已装数量',
            'planned_quantity': '计划数量',
            'actually_packed': '实际装箱数量',
            'small_box_quantity': '小箱数量',
            'notes': '备注'
        }

        changes = []

        # 找出所有变化的字段
        all_keys = set(old_data.keys()) | set(new_data.keys())

        for key in sorted(all_keys):
            # 跳过一些不需要显示的字段（包括单位字段、序号等系统字段）
            if key in ['id', 'created_at', 'updated_at', 'created_by', 'plan_id',
                      'material_id', 'container_id', 'assigned_by', 'assigned_at',
                      'dimension_unit', 'weight_unit', 'sequence_number']:
                continue

            old_value = old_data.get(key)
            new_value = new_data.get(key)

            # 只记录真正变化的字段
            if old_value != new_value:
                label = field_labels.get(key, key)

                # 根据字段类型获取单位
                unit_old = ''
                unit_new = ''

                if key in ['length', 'width', 'height']:
                    # 尺寸字段使用 dimension_unit
                    unit_old = old_data.get('dimension_unit', 'mm')
                    unit_new = new_data.get('dimension_unit', 'mm')
                elif key in ['net_weight', 'gross_weight']:
                    # 重量字段使用 weight_unit
                    unit_old = old_data.get('weight_unit', 'kg')
                    unit_new = new_data.get('weight_unit', 'kg')

                # 格式化值（使用箭头格式，与前端一致）
                old_str = self._format_value_with_unit(old_value, unit_old)
                new_str = self._format_value_with_unit(new_value, unit_new)

                changes.append(f"{label}: {old_str} → {new_str}")

        return '\n'.join(changes) if changes else "无字段变化"

    def _has_meaningful_changes(
        self,
        old_data: Optional[Dict[str, Any]],
        new_data: Optional[Dict[str, Any]],
        entity_type: str
    ) -> bool:
        """
        检查是否有实际的字段变化（排除系统字段如序号等）

        Args:
            old_data: 变更前数据
            new_data: 变更后数据
            entity_type: 实体类型 (material, container, assignment)

        Returns:
            True if there are meaningful changes, False otherwise
        """
        if not old_data or not new_data:
            return True  # 如果缺少数据，认为有变化

        # 需要跳过的系统字段（仅用于排序或内部使用，不作为变更记录）
        skip_fields = [
            'id', 'created_at', 'updated_at', 'created_by', 'plan_id',
            'material_id', 'container_id', 'assigned_by', 'assigned_at',
            'dimension_unit', 'weight_unit', 'sequence_number'  # sequence_number 仅用于排序
        ]

        all_keys = set(old_data.keys()) | set(new_data.keys())

        for key in all_keys:
            if key in skip_fields:
                continue

            old_value = old_data.get(key)
            new_value = new_data.get(key)

            if old_value != new_value:
                return True  # 发现有实际变化

        return False  # 没有实际变化

    def _format_value_with_unit(self, value: Any, unit: str = '') -> str:
        """
        格式化字段值（带单位，使用箭头格式）

        Args:
            value: 字段值
            unit: 单位

        Returns:
            格式化后的字符串
        """
        if value is None or value == '':
            return '空'

        if isinstance(value, bool):
            return '是' if value else '否'

        if isinstance(value, (int, float)):
            # 数值类型，直接拼接单位（不带空格）
            if unit:
                return f"{value}{unit}"
            return str(value)

        if isinstance(value, str):
            # 字符串值不需要引号（与前端保持一致）
            if len(value) > 50:
                return f'{value[:50]}...'
            return value

        return str(value)

    def _format_value(self, value: Any, unit: str = '') -> str:
        """
        格式化字段值

        Args:
            value: 字段值
            unit: 单位

        Returns:
            格式化后的字符串
        """
        if value is None or value == '':
            return '空'

        if isinstance(value, bool):
            return '是' if value else '否'

        if isinstance(value, (int, float)):
            if unit:
                return f"{value}{unit}"
            return str(value)

        if isinstance(value, str):
            # 限制长度，避免描述过长
            if len(value) > 50:
                return f'"{value[:50]}..."'
            return f'"{value}"'

        return str(value)

    def _generate_highlights(
        self,
        summary: ChangelogSummary,
        changes: List[DraftChange]
    ) -> List[str]:
        """生成变更亮点"""
        highlights = []

        # 物料变更亮点
        if summary.materials["added"] > 0:
            highlights.append(f"新增了 {summary.materials['added']} 个物料")

        if summary.materials["deleted"] > 0:
            highlights.append(f"删除了 {summary.materials['deleted']} 个物料")

        if summary.materials["updated"] > 5:
            highlights.append(f"修改了 {summary.materials['updated']} 个物料属性")

        # 箱件变更亮点
        if summary.containers["added"] > 0:
            highlights.append(f"新增了 {summary.containers['added']} 个箱件")

        if summary.containers["deleted"] > 0:
            highlights.append(f"删除了 {summary.containers['deleted']} 个箱件")

        # 分配关系亮点
        if summary.assignments["moved"] > 0:
            highlights.append(f"移动了 {summary.assignments['moved']} 个物料分配")

        if summary.assignments["created"] > 10:
            highlights.append(f"创建了 {summary.assignments['created']} 个物料分配关系")

        # 如果变更很多
        if summary.total_changes > 50:
            highlights.append(f"共计 {summary.total_changes} 项变更")

        # 如果没有亮点，至少显示总数
        if not highlights and summary.total_changes > 0:
            highlights.append(f"进行了 {summary.total_changes} 项修改")

        return highlights[:5]  # 最多返回5个亮点

    async def delete_all_changes(self, plan_id: int) -> int:
        """
        删除指定方案的所有变更历史记录

        Args:
            plan_id: 装箱方案ID

        Returns:
            删除的记录数量
        """
        from sqlalchemy import delete as sql_delete
        import logging
        logger = logging.getLogger(__name__)

        # 先查询有多少条记录
        count_stmt = select(func.count()).select_from(DraftChange).where(DraftChange.plan_id == plan_id)
        count_result = await self.db.execute(count_stmt)
        total_count = count_result.scalar()
        logger.info(f"[清空变更历史] 方案 {plan_id} 共有 {total_count} 条变更记录")

        if total_count == 0:
            logger.warning(f"[清空变更历史] 方案 {plan_id} 没有变更记录")
            return 0

        # 删除所有变更记录
        stmt = sql_delete(DraftChange).where(DraftChange.plan_id == plan_id)
        result = await self.db.execute(stmt)
        await self.db.commit()

        logger.info(f"[清空变更历史] 方案 {plan_id} 删除了 {result.rowcount} 条记录")
        return result.rowcount
