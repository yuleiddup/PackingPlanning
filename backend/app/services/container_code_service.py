from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.settings import ContainerCodeRule
from app.models.container_prefix import ContainerPrefix
import re

class ContainerCodeService:
    """箱件编码生成服务"""

    @staticmethod
    def _cleanup_separators(code: str) -> str:
        """
        智能清理分隔符：移除尾部和连续的分隔符

        Args:
            code: 原始箱号

        Returns:
            清理后的箱号
        """
        # 常见分隔符字符
        separators = ['-', '/', '_', '.', ' ']

        # 移除尾部的分隔符
        cleaned = code
        changed = True
        while changed:
            changed = False
            for sep in separators:
                if cleaned.endswith(sep):
                    cleaned = cleaned[:-1]
                    changed = True

        # 移除连续的相同分隔符（例如：-- 或 //）
        for sep in separators:
            double_sep = sep + sep
            while double_sep in cleaned:
                cleaned = cleaned.replace(double_sep, sep)

        return cleaned

    @staticmethod
    async def generate_container_code(
        prefix: str,
        main_box_number: int,
        main_box_total: int,
        sub_box_number: Optional[int] = None,
        sub_box_total: Optional[int] = None,
        db: AsyncSession = None,
        rule_id: Optional[int] = None
    ) -> str:
        """
        生成箱件编码

        Args:
            prefix: 箱件模块代码，如 "YMJ", "ZJ"
            main_box_number: 大箱序号
            main_box_total: 大箱总数
            sub_box_number: 小箱序号（可选）
            sub_box_total: 小箱总数（可选）
            db: 数据库会话
            rule_id: 编码规则ID，如果不提供则使用默认规则

        Returns:
            生成的箱件编码，如 "YMJ-07/11-1/2"
        """
        if db is None:
            raise ValueError("数据库会话不能为空")

        # 获取编码规则
        if rule_id:
            query = select(ContainerCodeRule).where(
                ContainerCodeRule.id == rule_id,
                ContainerCodeRule.is_active == True
            )
        else:
            query = select(ContainerCodeRule).where(
                ContainerCodeRule.is_default == True,
                ContainerCodeRule.is_active == True
            )

        result = await db.execute(query)
        rule = result.scalar_one_or_none()

        if not rule or not rule.pattern_data:
            # 如果没有找到规则或没有 pattern_data，使用默认格式
            return f"{prefix.upper()}-{main_box_number:02d}/{main_box_total:02d}" + \
                   (f"-{sub_box_number}/{sub_box_total}" if sub_box_number is not None else "")

        # 使用 pattern_data 生成编码
        code_parts = []
        for item in rule.pattern_data:
            if item['type'] == 'variable':
                var_id = item['id']
                if var_id == 'prefix':
                    code_parts.append(prefix.upper())
                elif var_id == 'main_box_number':
                    code_parts.append(f"{main_box_number:02d}")
                elif var_id == 'main_box_total':
                    code_parts.append(f"{main_box_total:02d}")
                elif var_id == 'sub_box_number' and sub_box_number is not None:
                    code_parts.append(str(sub_box_number))
                elif var_id == 'sub_box_total' and sub_box_total is not None:
                    code_parts.append(str(sub_box_total))
                elif var_id == 'year':
                    from datetime import datetime
                    code_parts.append(str(datetime.now().year))
                elif var_id == 'month':
                    from datetime import datetime
                    code_parts.append(f"{datetime.now().month:02d}")
            elif item['type'] == 'separator':
                code_parts.append(item['value'])

        code = ''.join(code_parts)

        # 智能清理：移除尾部的分隔符和连续的分隔符
        code = ContainerCodeService._cleanup_separators(code)

        return code

    @staticmethod
    async def get_available_prefixes(db: AsyncSession) -> List[Dict]:
        """
        获取可用的箱件模块代码列表

        Args:
            db: 数据库会话

        Returns:
            模块代码列表，包含模块代码、名称和描述
        """
        query = select(ContainerPrefix).where(
            ContainerPrefix.is_active == True
        ).order_by(ContainerPrefix.sort_order.asc())

        result = await db.execute(query)
        prefixes = result.scalars().all()

        return [
            {
                'id': prefix.id,
                'prefix': prefix.prefix,
                'name': prefix.name,
                'description': prefix.description,
                'sort_order': prefix.sort_order
            }
            for prefix in prefixes
        ]

    @staticmethod
    async def get_coding_rules(db: AsyncSession) -> List[Dict]:
        """
        获取可用的编码规则列表

        Args:
            db: 数据库会话

        Returns:
            编码规则列表
        """
        query = select(ContainerCodeRule).where(
            ContainerCodeRule.is_active == True
        ).order_by(ContainerCodeRule.is_default.desc(), ContainerCodeRule.created_at.asc())

        result = await db.execute(query)
        rules = result.scalars().all()

        return [
            {
                'id': rule.id,
                'name': rule.name,
                'pattern_data': rule.pattern_data,
                'description': rule.description,
                'is_default': rule.is_default,
                'example': ContainerCodeService._generate_example(rule)
            }
            for rule in rules
        ]

    @staticmethod
    def _generate_example(rule: ContainerCodeRule) -> str:
        """生成编码规则示例"""
        if not rule.pattern_data:
            return "YMJ-07/11-1/2"

        # 使用 pattern_data 生成示例
        code_parts = []
        for item in rule.pattern_data:
            if item['type'] == 'variable':
                # 使用预设的示例值
                code_parts.append(item.get('example', ''))
            elif item['type'] == 'separator':
                code_parts.append(item['value'])

        return ''.join(code_parts)