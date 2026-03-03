"""
数据验证API端点
提供数据验证的HTTP接口
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.validation import (
    ValidateImportDataRequest,
    ValidateFieldRequest,
    ValidateRecordRequest,
    ValidateBatchRequest,
    FieldValidationResponse,
    RecordValidationResponse,
    BatchValidationResponse,
    ValidationRulesResponse,
    ImportTypeRulesResponse,
    QuantityLimitValidationRequest,
    VersionIncrementValidationRequest,
    BusinessRuleValidationResponse
)
from app.services.validation_service import ValidationService

router = APIRouter()


# ==================== 基础验证接口 ====================

@router.post(
    "/validate/field",
    response_model=FieldValidationResponse,
    summary="验证单个字段",
    description="验证单个字段的值是否符合规则"
)
async def validate_field(
    request: ValidateFieldRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证单个字段"""
    service = ValidationService(db)

    result = await service.validate_field(
        request.field_name,
        request.value,
        request.entity_type
    )

    return result


@router.post(
    "/validate/record",
    response_model=RecordValidationResponse,
    summary="验证单条记录",
    description="验证单条记录的所有字段"
)
async def validate_record(
    request: ValidateRecordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证单条记录"""
    service = ValidationService(db)

    result = await service.validate_record(
        request.record,
        request.entity_type
    )

    return result


@router.post(
    "/validate/batch",
    response_model=BatchValidationResponse,
    summary="批量验证记录",
    description="批量验证多条记录"
)
async def validate_batch(
    request: ValidateBatchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量验证记录"""
    service = ValidationService(db)

    result = await service.validate_batch(
        request.records,
        request.entity_type
    )

    return result


# ==================== 导入数据验证 ====================

@router.post(
    "/validate/import-data",
    response_model=BatchValidationResponse,
    summary="验证导入数据",
    description="验证Excel导入的数据是否符合要求"
)
async def validate_import_data(
    request: ValidateImportDataRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证导入数据"""
    service = ValidationService(db)

    result = await service.validate_import_data(
        request.data,
        request.import_type
    )

    return result


# ==================== 唯一性验证 ====================

@router.get(
    "/validate/unique/material-code/{material_code}",
    response_model=dict,
    summary="验证物料编号唯一性",
    description="检查物料编号在指定方案中是否唯一"
)
async def validate_unique_material_code(
    material_code: str,
    packing_plan_id: int,
    exclude_id: int = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证物料编号唯一性"""
    service = ValidationService(db)

    is_unique = await service.validate_unique_material_code(
        material_code,
        packing_plan_id,
        exclude_id
    )

    return {
        'unique': is_unique,
        'message': '物料编号可用' if is_unique else '物料编号已存在'
    }


@router.get(
    "/validate/unique/container-code/{container_code}",
    response_model=dict,
    summary="验证容器编号唯一性",
    description="检查容器编号在指定方案中是否唯一"
)
async def validate_unique_container_code(
    container_code: str,
    packing_plan_id: int,
    exclude_id: int = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证容器编号唯一性"""
    service = ValidationService(db)

    is_unique = await service.validate_unique_container_code(
        container_code,
        packing_plan_id,
        exclude_id
    )

    return {
        'unique': is_unique,
        'message': '容器编号可用' if is_unique else '容器编号已存在'
    }


# ==================== 业务规则验证 ====================

@router.post(
    "/validate/business-rule/quantity-limit",
    response_model=BusinessRuleValidationResponse,
    summary="验证数量限制",
    description="验证分配数量是否超过物料总数量"
)
async def validate_quantity_limit(
    material_id: int,
    request: QuantityLimitValidationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """验证数量限制"""
    service = ValidationService(db)

    result = await service.validate_quantity_limit(
        material_id,
        request.assigned_quantity
    )

    return result


@router.post(
    "/validate/business-rule/version-increment",
    response_model=BusinessRuleValidationResponse,
    summary="验证版本递增",
    description="验证新版本号是否大于当前版本"
)
async def validate_version_increment(
    request: VersionIncrementValidationRequest,
    current_user: User = Depends(get_current_user)
):
    """验证版本递增"""
    service = ValidationService()

    result = await service.validate_version_increment(
        request.current_version,
        request.new_version
    )

    return result


# ==================== 验证规则查询 ====================

@router.get(
    "/validate/rules/{entity_type}",
    response_model=ValidationRulesResponse,
    summary="获取验证规则",
    description="获取指定实体类型的所有验证规则"
)
async def get_validation_rules(
    entity_type: str,
    current_user: User = Depends(get_current_user)
):
    """获取验证规则"""
    service = ValidationService()

    result = await service.get_validation_rules(entity_type)

    return result


@router.get(
    "/validate/rules/import/{import_type}",
    response_model=ImportTypeRulesResponse,
    summary="获取导入类型验证规则",
    description="获取指定导入类型的验证规则"
)
async def get_import_validation_rules(
    import_type: str,
    current_user: User = Depends(get_current_user)
):
    """获取导入类型验证规则"""
    service = ValidationService()

    result = await service.get_import_validation_rules(import_type)

    return result


@router.get(
    "/validate/required-fields/{entity_type}",
    response_model=dict,
    summary="获取必填字段",
    description="获取指定实体类型的必填字段列表"
)
async def get_required_fields(
    entity_type: str,
    current_user: User = Depends(get_current_user)
):
    """获取必填字段列表"""
    service = ValidationService()

    fields = await service.get_required_fields(entity_type)

    return {
        'entity_type': entity_type,
        'required_fields': fields
    }


# ==================== 批量验证快捷接口 ====================

@router.post(
    "/validate/materials",
    response_model=BatchValidationResponse,
    summary="批量验证物料",
    description="批量验证物料数据"
)
async def validate_materials(
    materials: List[dict],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量验证物料"""
    service = ValidationService(db)

    result = await service.validate_batch(materials, 'material')

    return result


@router.post(
    "/validate/containers",
    response_model=BatchValidationResponse,
    summary="批量验证容器",
    description="批量验证容器数据"
)
async def validate_containers(
    containers: List[dict],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量验证容器"""
    service = ValidationService(db)

    result = await service.validate_batch(containers, 'container')

    return result


# ==================== 健康检查 ====================

@router.get(
    "/validate/health",
    response_model=dict,
    summary="验证服务健康检查",
    description="检查验证服务是否正常运行"
)
async def validation_health_check():
    """验证服务健康检查"""
    from app.core.validation_rules import VALIDATION_RULES_REGISTRY

    return {
        'status': 'healthy',
        'service': 'validation',
        'available_entity_types': list(VALIDATION_RULES_REGISTRY.keys()),
        'validation_rules_loaded': len(VALIDATION_RULES_REGISTRY) > 0
    }
