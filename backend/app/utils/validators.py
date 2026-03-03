"""
数据验证器工具类
提供灵活的数据验证功能
"""

import re
from typing import Any, Dict, List, Optional, Tuple, Callable
from datetime import datetime
from loguru import logger

from app.core.validation_rules import (
    get_validation_rules,
    get_import_validation_rules,
    REGEX_PATTERNS,
    ERROR_LEVELS
)


class ValidationResult:
    """单个字段验证结果"""

    def __init__(self, valid: bool = True, message: str = ""):
        self.valid = valid
        self.message = message
        self.level = 'error' if not valid else 'info'

    def __bool__(self):
        return self.valid

    def __str__(self):
        return f"ValidationResult(valid={self.valid}, message={self.message})"


class RecordValidationResult:
    """单条记录验证结果"""

    def __init__(self, row_index: int):
        self.row_index = row_index
        self.errors: List[Dict[str, str]] = []
        self.warnings: List[Dict[str, str]] = []
        self.valid = True

    def add_error(self, field: str, message: str):
        """添加错误"""
        self.errors.append({'field': field, 'message': message, 'type': 'error'})
        self.valid = False

    def add_warning(self, field: str, message: str):
        """添加警告"""
        self.warnings.append({'field': field, 'message': message, 'type': 'warning'})

    @property
    def status(self) -> str:
        """获取验证状态"""
        if self.errors:
            return 'error'
        elif self.warnings:
            return 'warning'
        return 'valid'

    @property
    def messages(self) -> List[Dict[str, str]]:
        """获取所有消息"""
        return self.errors + self.warnings


class BatchValidationResult:
    """批量验证结果"""

    def __init__(self):
        self.total = 0
        self.valid_count = 0
        self.warning_count = 0
        self.error_count = 0
        self.details: List[RecordValidationResult] = []

    def add_result(self, result: RecordValidationResult):
        """添加单条记录结果"""
        self.total += 1
        self.details.append(result)

        if result.status == 'valid':
            self.valid_count += 1
        elif result.status == 'warning':
            self.warning_count += 1
        elif result.status == 'error':
            self.error_count += 1

    @property
    def valid(self) -> bool:
        """整体是否有效（无错误）"""
        return self.error_count == 0

    def get_summary(self) -> Dict[str, int]:
        """获取摘要统计"""
        return {
            'total': self.total,
            'valid': self.valid_count,
            'warnings': self.warning_count,
            'errors': self.error_count
        }


class DataValidator:
    """数据验证器"""

    def __init__(self):
        self.custom_validators: Dict[str, Callable] = {}

    # ==================== 字段级验证 ====================

    def validate_field(self, value: Any, rules: Dict[str, Any]) -> ValidationResult:
        """
        验证单个字段

        Args:
            value: 字段值
            rules: 验证规则

        Returns:
            ValidationResult: 验证结果
        """
        # 必填检查
        if rules.get('required', False):
            if value is None or value == '':
                return ValidationResult(False, rules.get('message', '该字段必填'))

        # 如果值为空且非必填，跳过其他验证
        if value is None or value == '':
            return ValidationResult(True)

        # 类型检查
        field_type = rules.get('type')
        if field_type:
            type_result = self._validate_type(value, field_type)
            if not type_result.valid:
                return ValidationResult(False, type_result.message)

        # 长度检查（字符串）
        if isinstance(value, str):
            min_length = rules.get('min_length')
            if min_length and len(value) < min_length:
                return ValidationResult(
                    False,
                    f"长度不能小于{min_length}字符"
                )

            max_length = rules.get('max_length')
            if max_length and len(value) > max_length:
                return ValidationResult(
                    False,
                    f"长度不能超过{max_length}字符"
                )

        # 范围检查（数字）
        if field_type in ['number', 'integer', 'float']:
            try:
                num_value = float(value)

                min_val = rules.get('min')
                if min_val is not None and num_value < min_val:
                    return ValidationResult(
                        False,
                        f"值不能小于{min_val}"
                    )

                max_val = rules.get('max')
                if max_val is not None and num_value > max_val:
                    return ValidationResult(
                        False,
                        f"值不能大于{max_val}"
                    )
            except (ValueError, TypeError):
                return ValidationResult(False, "数值格式不正确")

        # 正则表达式验证
        pattern = rules.get('pattern')
        if pattern and isinstance(value, str):
            if not re.match(pattern, value):
                return ValidationResult(
                    False,
                    rules.get('message', '格式不正确')
                )

        # 允许值检查
        allowed_values = rules.get('allowed_values')
        if allowed_values and value not in allowed_values:
            return ValidationResult(
                False,
                f"值必须是以下之一: {', '.join(map(str, allowed_values))}"
            )

        return ValidationResult(True)

    def _validate_type(self, value: Any, expected_type: str) -> ValidationResult:
        """验证数据类型"""
        try:
            if expected_type == 'string':
                if not isinstance(value, str):
                    return ValidationResult(False, "必须是字符串")

            elif expected_type == 'number':
                float(value)  # 尝试转换为数字

            elif expected_type == 'integer':
                int_val = int(value)
                if float(value) != float(int_val):
                    return ValidationResult(False, "必须是整数")

            elif expected_type == 'float':
                float(value)

            elif expected_type == 'boolean':
                if not isinstance(value, bool):
                    if str(value).lower() not in ['true', 'false', '1', '0']:
                        return ValidationResult(False, "必须是布尔值")

            elif expected_type == 'date':
                if isinstance(value, str):
                    datetime.strptime(value, '%Y-%m-%d')

            elif expected_type == 'datetime':
                if isinstance(value, str):
                    datetime.strptime(value, '%Y-%m-%d %H:%M:%S')

            elif expected_type == 'email':
                if not re.match(REGEX_PATTERNS['email'], str(value)):
                    return ValidationResult(False, "邮箱格式不正确")

            return ValidationResult(True)

        except (ValueError, TypeError) as e:
            return ValidationResult(False, f"类型错误: {str(e)}")

    # ==================== 记录级验证 ====================

    def validate_record(
        self,
        record: Dict[str, Any],
        entity_type: str,
        row_index: int = 0
    ) -> RecordValidationResult:
        """
        验证单条记录

        Args:
            record: 记录数据
            entity_type: 实体类型
            row_index: 行索引

        Returns:
            RecordValidationResult: 记录验证结果
        """
        result = RecordValidationResult(row_index)
        rules = get_validation_rules(entity_type)

        # 验证每个字段
        for field, field_rules in rules.items():
            value = record.get(field)
            field_result = self.validate_field(value, field_rules)

            if not field_result.valid:
                result.add_error(field, field_result.message)

        # 自定义验证器
        custom_validator = self.custom_validators.get(entity_type)
        if custom_validator:
            custom_result = custom_validator(record)
            if not custom_result.valid:
                result.add_error('custom', custom_result.message)

        return result

    # ==================== 批量验证 ====================

    def validate_batch(
        self,
        records: List[Dict[str, Any]],
        entity_type: str
    ) -> BatchValidationResult:
        """
        批量验证记录

        Args:
            records: 记录列表
            entity_type: 实体类型

        Returns:
            BatchValidationResult: 批量验证结果
        """
        logger.info(f"开始批量验证: 类型={entity_type}, 数量={len(records)}")

        batch_result = BatchValidationResult()

        for idx, record in enumerate(records):
            record_result = self.validate_record(record, entity_type, idx)
            batch_result.add_result(record_result)

        logger.info(
            f"批量验证完成: 总计={batch_result.total}, "
            f"有效={batch_result.valid_count}, "
            f"警告={batch_result.warning_count}, "
            f"错误={batch_result.error_count}"
        )

        return batch_result

    def validate_import_data(
        self,
        records: List[Dict[str, Any]],
        import_type: str
    ) -> BatchValidationResult:
        """
        验证导入数据

        Args:
            records: 记录列表
            import_type: 导入类型 (packing_list, container_list等)

        Returns:
            BatchValidationResult: 批量验证结果
        """
        logger.info(f"开始验证导入数据: 类型={import_type}, 数量={len(records)}")

        batch_result = BatchValidationResult()
        import_rules = get_import_validation_rules(import_type)

        if not import_rules:
            logger.warning(f"未找到导入类型的验证规则: {import_type}")
            return batch_result

        required_fields = import_rules.get('required_fields', [])
        field_rules = import_rules.get('field_rules', {})

        for idx, record in enumerate(records):
            record_result = RecordValidationResult(idx)

            # 检查必填字段
            for field in required_fields:
                if field not in record or record[field] == '' or record[field] is None:
                    record_result.add_error(
                        field,
                        f"必填字段缺失: {field}"
                    )

            # 验证各字段
            for field, value in record.items():
                if field in field_rules:
                    rules = field_rules[field]
                    field_result = self.validate_field(value, rules)

                    if not field_result.valid:
                        record_result.add_error(field, field_result.message)

            batch_result.add_result(record_result)

        logger.info(
            f"导入数据验证完成: 总计={batch_result.total}, "
            f"有效={batch_result.valid_count}, "
            f"错误={batch_result.error_count}"
        )

        return batch_result

    # ==================== 自定义验证器 ====================

    def register_validator(self, entity_type: str, validator_func: Callable):
        """
        注册自定义验证器

        Args:
            entity_type: 实体类型
            validator_func: 验证函数，接收记录字典，返回ValidationResult
        """
        self.custom_validators[entity_type] = validator_func
        logger.info(f"注册自定义验证器: {entity_type}")

    def unregister_validator(self, entity_type: str):
        """移除自定义验证器"""
        if entity_type in self.custom_validators:
            del self.custom_validators[entity_type]
            logger.info(f"移除自定义验证器: {entity_type}")

    # ==================== 业务规则验证 ====================

    def validate_quantity_limit(
        self,
        assigned_quantity: float,
        total_quantity: float
    ) -> ValidationResult:
        """验证分配数量不超过总数量"""
        if assigned_quantity > total_quantity:
            return ValidationResult(
                False,
                f"分配数量({assigned_quantity})不能超过总数量({total_quantity})"
            )
        return ValidationResult(True)

    def validate_container_not_empty(
        self,
        container_id: int,
        material_count: int
    ) -> ValidationResult:
        """验证容器不为空"""
        if material_count == 0:
            return ValidationResult(
                False,
                f"容器ID {container_id} 必须包含至少一个物料"
            )
        return ValidationResult(True)

    def validate_version_increment(
        self,
        current_version: str,
        new_version: str
    ) -> ValidationResult:
        """验证版本号递增"""
        try:
            current_num = int(current_version.replace('v', ''))
            new_num = int(new_version.replace('v', ''))

            if new_num <= current_num:
                return ValidationResult(
                    False,
                    f"新版本({new_version})必须大于当前版本({current_version})"
                )
            return ValidationResult(True)

        except (ValueError, AttributeError):
            return ValidationResult(False, "版本号格式不正确")


# ==================== 快捷函数 ====================

def validate_material(data: Dict[str, Any]) -> RecordValidationResult:
    """快捷函数：验证物料数据"""
    validator = DataValidator()
    return validator.validate_record(data, 'material')


def validate_container(data: Dict[str, Any]) -> RecordValidationResult:
    """快捷函数：验证容器数据"""
    validator = DataValidator()
    return validator.validate_record(data, 'container')


def validate_batch_materials(data_list: List[Dict[str, Any]]) -> BatchValidationResult:
    """快捷函数：批量验证物料"""
    validator = DataValidator()
    return validator.validate_batch(data_list, 'material')


def validate_batch_containers(data_list: List[Dict[str, Any]]) -> BatchValidationResult:
    """快捷函数：批量验证容器"""
    validator = DataValidator()
    return validator.validate_batch(data_list, 'container')
