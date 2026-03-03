"""
数据验证规则配置
定义各种数据类型的验证规则
"""

import re
from typing import Dict, Any, List, Optional

# ==================== 字段类型定义 ====================

FIELD_TYPES = {
    'string': '字符串',
    'number': '数字',
    'integer': '整数',
    'float': '浮点数',
    'boolean': '布尔值',
    'date': '日期',
    'datetime': '日期时间',
    'email': '邮箱',
    'url': 'URL',
    'phone': '电话号码',
    'code': '编码'
}

# ==================== 正则表达式模式 ====================

REGEX_PATTERNS = {
    # 物料编号: 大写字母、数字、连字符
    'material_code': r'^[A-Z0-9\-]+$',

    # 箱号格式: YMJ-01/10-1/2
    'container_code': r'^[A-Z]{2,4}-\d{2}/\d{2}-\d+/\d+$',

    # 箱号前缀: YMJ, FJ, BS等
    'container_prefix': r'^[A-Z]{2,4}$',

    # 邮箱
    'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',

    # 电话号码（中国）
    'phone_cn': r'^1[3-9]\d{9}$',

    # URL
    'url': r'^https?://[^\s]+$',

    # 日期格式 YYYY-MM-DD
    'date': r'^\d{4}-\d{2}-\d{2}$',

    # 日期时间格式 YYYY-MM-DD HH:MM:SS
    'datetime': r'^\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}$',

    # 版本号: v00, v01, v02...
    'version': r'^v\d{2}$'
}

# ==================== 物料验证规则 ====================

MATERIAL_VALIDATION_RULES = {
    'material_code': {
        'required': True,
        'type': 'string',
        'max_length': 50,
        'pattern': REGEX_PATTERNS['material_code'],
        'message': '物料编号必填，只能包含大写字母、数字和连字符，最长50字符'
    },
    'material_name': {
        'required': True,
        'type': 'string',
        'min_length': 1,
        'max_length': 200,
        'message': '物料名称必填，长度1-200字符'
    },
    'quantity': {
        'required': True,
        'type': 'number',
        'min': 0,
        'max': 100000,
        'message': '数量必填，范围0-100000'
    },
    'unit': {
        'required': False,
        'type': 'string',
        'max_length': 20,
        'message': '单位最长20字符'
    },
    'weight': {
        'required': False,
        'type': 'float',
        'min': 0,
        'max': 100000,
        'message': '重量范围0-100000kg'
    },
    'dimensions': {
        'required': False,
        'type': 'string',
        'max_length': 100,
        'message': '尺寸最长100字符'
    },
    'remarks': {
        'required': False,
        'type': 'string',
        'max_length': 500,
        'message': '备注最长500字符'
    }
}

# ==================== 容器验证规则 ====================

CONTAINER_VALIDATION_RULES = {
    'container_code': {
        'required': True,
        'type': 'string',
        'pattern': REGEX_PATTERNS['container_code'],
        'unique': True,
        'message': '箱号必填，格式: YMJ-01/10-1/2'
    },
    'container_name': {
        'required': False,
        'type': 'string',
        'max_length': 200,
        'message': '箱名称最长200字符'
    },
    'prefix_code': {
        'required': False,
        'type': 'string',
        'pattern': REGEX_PATTERNS['container_prefix'],
        'message': '前缀代码格式: 2-4个大写字母'
    },
    'length': {
        'required': False,
        'type': 'number',
        'min': 0,
        'max': 10000,
        'message': '长度范围0-10000cm'
    },
    'width': {
        'required': False,
        'type': 'number',
        'min': 0,
        'max': 10000,
        'message': '宽度范围0-10000cm'
    },
    'height': {
        'required': False,
        'type': 'number',
        'min': 0,
        'max': 10000,
        'message': '高度范围0-10000cm'
    },
    'net_weight': {
        'required': False,
        'type': 'float',
        'min': 0,
        'max': 100000,
        'message': '净重范围0-100000kg'
    },
    'gross_weight': {
        'required': False,
        'type': 'float',
        'min': 0,
        'max': 100000,
        'message': '毛重范围0-100000kg'
    },
    'packaging_method': {
        'required': False,
        'type': 'string',
        'max_length': 100,
        'message': '包装方式最长100字符'
    }
}

# ==================== 物料分配验证规则 ====================

MATERIAL_ASSIGNMENT_VALIDATION_RULES = {
    'container_id': {
        'required': True,
        'type': 'integer',
        'min': 1,
        'message': '容器ID必填，必须大于0'
    },
    'material_id': {
        'required': True,
        'type': 'integer',
        'min': 1,
        'message': '物料ID必填，必须大于0'
    },
    'assigned_quantity': {
        'required': True,
        'type': 'number',
        'min': 0.01,
        'max': 100000,
        'message': '分配数量必填，必须大于0，最大100000'
    }
}

# ==================== 装箱方案验证规则 ====================

PACKING_PLAN_VALIDATION_RULES = {
    'plan_code': {
        'required': True,
        'type': 'string',
        'max_length': 50,
        'unique': True,
        'message': '方案编号必填，最长50字符，不能重复'
    },
    'plan_name': {
        'required': True,
        'type': 'string',
        'min_length': 1,
        'max_length': 200,
        'message': '方案名称必填，长度1-200字符'
    },
    'version': {
        'required': False,
        'type': 'string',
        'pattern': REGEX_PATTERNS['version'],
        'message': '版本号格式: v00, v01, v02...'
    },
    'status': {
        'required': False,
        'type': 'string',
        'allowed_values': ['draft', 'published', 'archived'],
        'message': '状态只能是: draft, published, archived'
    }
}

# ==================== 项目验证规则 ====================

PROJECT_VALIDATION_RULES = {
    'project_code': {
        'required': True,
        'type': 'string',
        'max_length': 50,
        'unique': True,
        'message': '项目编号必填，最长50字符，不能重复'
    },
    'project_name': {
        'required': True,
        'type': 'string',
        'min_length': 1,
        'max_length': 200,
        'message': '项目名称必填，长度1-200字符'
    },
    'customer_name': {
        'required': False,
        'type': 'string',
        'max_length': 200,
        'message': '客户名称最长200字符'
    }
}

# ==================== 用户验证规则 ====================

USER_VALIDATION_RULES = {
    'username': {
        'required': True,
        'type': 'string',
        'min_length': 3,
        'max_length': 50,
        'pattern': r'^[a-zA-Z0-9_]+$',
        'unique': True,
        'message': '用户名必填，3-50字符，只能包含字母、数字和下划线，不能重复'
    },
    'email': {
        'required': False,
        'type': 'email',
        'pattern': REGEX_PATTERNS['email'],
        'unique': True,
        'message': '邮箱格式不正确或已被使用'
    },
    'password': {
        'required': True,
        'type': 'string',
        'min_length': 6,
        'max_length': 100,
        'message': '密码必填，长度6-100字符'
    },
    'role': {
        'required': True,
        'type': 'string',
        'allowed_values': ['ADMIN', 'OPERATOR'],
        'message': '角色只能是: ADMIN 或 OPERATOR'
    }
}

# ==================== 导入类型验证规则映射 ====================

IMPORT_TYPE_VALIDATION_RULES = {
    'packing_list': {
        'required_fields': ['container_code', 'material_code', 'material_name', 'quantity'],
        'field_rules': {
            **CONTAINER_VALIDATION_RULES,
            **MATERIAL_VALIDATION_RULES
        }
    },
    'container_list': {
        'required_fields': ['container_code'],
        'field_rules': CONTAINER_VALIDATION_RULES
    },
    'materials_only': {
        'required_fields': ['material_code', 'material_name', 'quantity'],
        'field_rules': MATERIAL_VALIDATION_RULES
    },
    'full_import': {
        'required_fields': ['container_code', 'material_code', 'material_name', 'quantity'],
        'field_rules': {
            **CONTAINER_VALIDATION_RULES,
            **MATERIAL_VALIDATION_RULES
        }
    }
}

# ==================== 统一验证规则注册表 ====================

VALIDATION_RULES_REGISTRY = {
    'material': MATERIAL_VALIDATION_RULES,
    'container': CONTAINER_VALIDATION_RULES,
    'material_assignment': MATERIAL_ASSIGNMENT_VALIDATION_RULES,
    'packing_plan': PACKING_PLAN_VALIDATION_RULES,
    'project': PROJECT_VALIDATION_RULES,
    'user': USER_VALIDATION_RULES
}

# ==================== 业务规则验证 ====================

BUSINESS_RULES = {
    # 物料数量不能超过总数量
    'material_quantity_limit': {
        'type': 'quantity_check',
        'message': '分配数量不能超过物料总数量'
    },

    # 容器不能为空
    'container_not_empty': {
        'type': 'existence_check',
        'message': '容器必须包含至少一个物料'
    },

    # 方案版本递增
    'plan_version_increment': {
        'type': 'version_check',
        'message': '方案版本必须递增'
    },

    # 用户名唯一性
    'username_unique': {
        'type': 'uniqueness_check',
        'message': '用户名已存在'
    },

    # 容器编号唯一性
    'container_code_unique': {
        'type': 'uniqueness_check',
        'message': '箱号已存在'
    }
}

# ==================== 错误级别 ====================

ERROR_LEVELS = {
    'critical': {'level': 'error', 'code': 'E001', 'description': '严重错误，必须修复'},
    'error': {'level': 'error', 'code': 'E002', 'description': '错误，需要修复'},
    'warning': {'level': 'warning', 'code': 'W001', 'description': '警告，建议修复'},
    'info': {'level': 'info', 'code': 'I001', 'description': '提示信息'}
}

# ==================== 辅助函数 ====================

def get_validation_rules(entity_type: str) -> Dict[str, Any]:
    """
    获取指定实体类型的验证规则

    Args:
        entity_type: 实体类型 (material, container等)

    Returns:
        验证规则字典
    """
    return VALIDATION_RULES_REGISTRY.get(entity_type, {})


def get_import_validation_rules(import_type: str) -> Dict[str, Any]:
    """
    获取指定导入类型的验证规则

    Args:
        import_type: 导入类型 (packing_list, container_list等)

    Returns:
        验证规则字典
    """
    return IMPORT_TYPE_VALIDATION_RULES.get(import_type, {})


def get_required_fields(entity_type: str) -> List[str]:
    """
    获取必填字段列表

    Args:
        entity_type: 实体类型

    Returns:
        必填字段列表
    """
    rules = get_validation_rules(entity_type)
    return [
        field for field, rule in rules.items()
        if rule.get('required', False)
    ]


def get_field_pattern(field_name: str) -> Optional[str]:
    """
    获取字段的正则表达式模式

    Args:
        field_name: 字段名

    Returns:
        正则表达式模式，如果没有则返回None
    """
    return REGEX_PATTERNS.get(field_name)
