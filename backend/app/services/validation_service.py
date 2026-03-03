"""
数据验证服务
提供数据验证的业务逻辑
"""

from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.utils.validators import DataValidator, BatchValidationResult
from app.core.validation_rules import (
    get_validation_rules,
    get_import_validation_rules,
    get_required_fields
)
from app.models.material import Material
from app.models.container import Container


class ValidationService:
    """验证服务类"""

    def __init__(self, db: AsyncSession = None):
        self.db = db
        self.validator = DataValidator()
        self._register_custom_validators()

    def _register_custom_validators(self):
        """注册自定义验证器"""
        # 注册物料自定义验证
        self.validator.register_validator('material', self._validate_material_custom)

        # 注册容器自定义验证
        self.validator.register_validator('container', self._validate_container_custom)

    def _validate_material_custom(self, record: Dict[str, Any]):
        """物料自定义验证"""
        from app.utils.validators import ValidationResult

        # 示例：检查物料编号和名称不能相同
        material_code = record.get('material_code', '')
        material_name = record.get('material_name', '')

        if material_code and material_name and material_code == material_name:
            return ValidationResult(False, "物料编号和名称不能相同")

        return ValidationResult(True)

    def _validate_container_custom(self, record: Dict[str, Any]):
        """容器自定义验证"""
        from app.utils.validators import ValidationResult

        # 示例：检查尺寸合理性
        length = record.get('length', 0)
        width = record.get('width', 0)
        height = record.get('height', 0)

        if length and width and height:
            if length < width or length < height:
                return ValidationResult(False, "长度应该是最大的尺寸")

        return ValidationResult(True)

    # ==================== 字段验证 ====================

    async def validate_field(
        self,
        field_name: str,
        value: Any,
        entity_type: str
    ):
        """验证单个字段"""
        logger.debug(f"验证字段: {field_name}={value}, 类型={entity_type}")

        rules = get_validation_rules(entity_type)
        field_rules = rules.get(field_name)

        if not field_rules:
            logger.warning(f"未找到字段验证规则: {field_name}")
            return {'valid': True, 'message': None}

        result = self.validator.validate_field(value, field_rules)

        return {
            'valid': result.valid,
            'message': result.message if not result.valid else None
        }

    # ==================== 记录验证 ====================

    async def validate_record(
        self,
        record: Dict[str, Any],
        entity_type: str,
        row_index: int = 0
    ):
        """验证单条记录"""
        logger.debug(f"验证记录: 类型={entity_type}, 索引={row_index}")

        result = self.validator.validate_record(record, entity_type, row_index)

        return {
            'row_index': result.row_index,
            'status': result.status,
            'valid': result.valid,
            'errors': result.errors,
            'warnings': result.warnings,
            'messages': result.messages
        }

    # ==================== 批量验证 ====================

    async def validate_batch(
        self,
        records: List[Dict[str, Any]],
        entity_type: str
    ) -> Dict[str, Any]:
        """批量验证记录"""
        logger.info(f"批量验证: 类型={entity_type}, 数量={len(records)}")

        result = self.validator.validate_batch(records, entity_type)

        return self._format_batch_result(result)

    async def validate_import_data(
        self,
        records: List[Dict[str, Any]],
        import_type: str
    ) -> Dict[str, Any]:
        """验证导入数据"""
        logger.info(f"验证导入数据: 类型={import_type}, 数量={len(records)}")

        result = self.validator.validate_import_data(records, import_type)

        return self._format_batch_result(result)

    def _format_batch_result(self, result: BatchValidationResult) -> Dict[str, Any]:
        """格式化批量验证结果"""
        return {
            'valid': result.valid,
            'summary': result.get_summary(),
            'details': [
                {
                    'row_index': detail.row_index,
                    'status': detail.status,
                    'valid': detail.valid,
                    'errors': detail.errors,
                    'warnings': detail.warnings,
                    'messages': detail.messages
                }
                for detail in result.details
            ]
        }

    # ==================== 唯一性验证 ====================

    async def validate_unique_material_code(
        self,
        material_code: str,
        packing_plan_id: int,
        exclude_id: int = None
    ) -> bool:
        """验证物料编号唯一性"""
        if not self.db:
            logger.warning("数据库会话未提供，跳过唯一性验证")
            return True

        query = select(Material).where(
            Material.packing_plan_id == packing_plan_id,
            Material.material_code == material_code
        )

        if exclude_id:
            query = query.where(Material.id != exclude_id)

        result = await self.db.execute(query)
        existing = result.scalar_one_or_none()

        return existing is None

    async def validate_unique_container_code(
        self,
        container_code: str,
        packing_plan_id: int,
        exclude_id: int = None
    ) -> bool:
        """验证容器编号唯一性"""
        if not self.db:
            logger.warning("数据库会话未提供，跳过唯一性验证")
            return True

        query = select(Container).where(
            Container.packing_plan_id == packing_plan_id,
            Container.container_code == container_code
        )

        if exclude_id:
            query = query.where(Container.id != exclude_id)

        result = await self.db.execute(query)
        existing = result.scalar_one_or_none()

        return existing is None

    # ==================== 业务规则验证 ====================

    async def validate_quantity_limit(
        self,
        material_id: int,
        assigned_quantity: float
    ) -> Dict[str, Any]:
        """验证分配数量限制"""
        if not self.db:
            return {'valid': True, 'message': '无法验证数量限制（数据库未连接）'}

        # 查询物料总数量
        result = await self.db.execute(
            select(Material.quantity).where(Material.id == material_id)
        )
        total_quantity = result.scalar_one_or_none()

        if total_quantity is None:
            return {'valid': False, 'message': f'物料ID {material_id} 不存在'}

        # 验证分配数量
        validation_result = self.validator.validate_quantity_limit(
            assigned_quantity, total_quantity
        )

        return {
            'rule_name': 'quantity_limit',
            'valid': validation_result.valid,
            'message': validation_result.message
        }

    async def validate_version_increment(
        self,
        current_version: str,
        new_version: str
    ) -> Dict[str, Any]:
        """验证版本递增"""
        validation_result = self.validator.validate_version_increment(
            current_version, new_version
        )

        return {
            'rule_name': 'version_increment',
            'valid': validation_result.valid,
            'message': validation_result.message
        }

    # ==================== 验证规则查询 ====================

    async def get_validation_rules(self, entity_type: str) -> Dict[str, Any]:
        """获取验证规则"""
        rules = get_validation_rules(entity_type)

        # 转换为响应格式
        rule_list = []
        for field_name, field_rules in rules.items():
            rule_info = {
                'field_name': field_name,
                'required': field_rules.get('required', False),
                'type': field_rules.get('type'),
                'min_length': field_rules.get('min_length'),
                'max_length': field_rules.get('max_length'),
                'min': field_rules.get('min'),
                'max': field_rules.get('max'),
                'pattern': field_rules.get('pattern'),
                'allowed_values': field_rules.get('allowed_values'),
                'message': field_rules.get('message')
            }
            rule_list.append(rule_info)

        return {
            'entity_type': entity_type,
            'rules': rule_list
        }

    async def get_import_validation_rules(self, import_type: str) -> Dict[str, Any]:
        """获取导入类型验证规则"""
        rules = get_import_validation_rules(import_type)

        if not rules:
            return {
                'import_type': import_type,
                'required_fields': [],
                'field_rules': {}
            }

        return {
            'import_type': import_type,
            'required_fields': rules.get('required_fields', []),
            'field_rules': rules.get('field_rules', {})
        }

    async def get_required_fields(self, entity_type: str) -> List[str]:
        """获取必填字段列表"""
        return get_required_fields(entity_type)


# ==================== 快捷函数 ====================

async def validate_materials_batch(
    records: List[Dict[str, Any]],
    db: AsyncSession = None
) -> Dict[str, Any]:
    """快捷函数：批量验证物料"""
    service = ValidationService(db)
    return await service.validate_batch(records, 'material')


async def validate_containers_batch(
    records: List[Dict[str, Any]],
    db: AsyncSession = None
) -> Dict[str, Any]:
    """快捷函数：批量验证容器"""
    service = ValidationService(db)
    return await service.validate_batch(records, 'container')


async def validate_import(
    records: List[Dict[str, Any]],
    import_type: str,
    db: AsyncSession = None
) -> Dict[str, Any]:
    """快捷函数：验证导入数据"""
    service = ValidationService(db)
    return await service.validate_import_data(records, import_type)
