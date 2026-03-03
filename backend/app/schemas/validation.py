"""
数据验证相关的Pydantic schemas
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


# ==================== 验证请求 ====================

class ValidateImportDataRequest(BaseModel):
    """验证导入数据请求"""
    import_type: str = Field(..., description="导入类型: packing_list, container_list, materials_only, full_import")
    data: List[Dict[str, Any]] = Field(..., description="要验证的数据列表")

    class Config:
        json_schema_extra = {
            "example": {
                "import_type": "packing_list",
                "data": [
                    {
                        "container_code": "YMJ-01/10-1/2",
                        "material_code": "MAT001",
                        "material_name": "主轴",
                        "quantity": 1
                    },
                    {
                        "container_code": "INVALID",
                        "material_code": "",
                        "material_name": "无编号物料",
                        "quantity": -1
                    }
                ]
            }
        }


class ValidateFieldRequest(BaseModel):
    """验证单个字段请求"""
    field_name: str = Field(..., description="字段名")
    value: Any = Field(..., description="字段值")
    entity_type: str = Field(..., description="实体类型: material, container等")

    class Config:
        json_schema_extra = {
            "example": {
                "field_name": "material_code",
                "value": "MAT-001",
                "entity_type": "material"
            }
        }


class ValidateRecordRequest(BaseModel):
    """验证单条记录请求"""
    record: Dict[str, Any] = Field(..., description="记录数据")
    entity_type: str = Field(..., description="实体类型")

    class Config:
        json_schema_extra = {
            "example": {
                "record": {
                    "material_code": "MAT001",
                    "material_name": "主轴",
                    "quantity": 1
                },
                "entity_type": "material"
            }
        }


class ValidateBatchRequest(BaseModel):
    """批量验证请求"""
    records: List[Dict[str, Any]] = Field(..., description="记录列表")
    entity_type: str = Field(..., description="实体类型")

    class Config:
        json_schema_extra = {
            "example": {
                "records": [
                    {"material_code": "MAT001", "material_name": "主轴", "quantity": 1},
                    {"material_code": "MAT002", "material_name": "轴承", "quantity": 4}
                ],
                "entity_type": "material"
            }
        }


# ==================== 验证响应 ====================

class ValidationMessage(BaseModel):
    """验证消息"""
    field: str = Field(..., description="字段名")
    message: str = Field(..., description="消息内容")
    type: str = Field(..., description="消息类型: error, warning, info")


class FieldValidationResponse(BaseModel):
    """字段验证响应"""
    valid: bool = Field(..., description="是否有效")
    message: Optional[str] = Field(None, description="验证消息")


class RecordValidationResponse(BaseModel):
    """记录验证响应"""
    row_index: int = Field(..., description="行索引")
    status: str = Field(..., description="验证状态: valid, warning, error")
    valid: bool = Field(..., description="是否有效（无错误）")
    errors: List[ValidationMessage] = Field(default_factory=list, description="错误列表")
    warnings: List[ValidationMessage] = Field(default_factory=list, description="警告列表")
    messages: List[ValidationMessage] = Field(default_factory=list, description="所有消息")


class ValidationSummary(BaseModel):
    """验证摘要"""
    total: int = Field(..., description="总记录数")
    valid: int = Field(..., description="有效记录数")
    warnings: int = Field(..., description="警告数")
    errors: int = Field(..., description="错误数")


class BatchValidationResponse(BaseModel):
    """批量验证响应"""
    valid: bool = Field(..., description="整体是否有效（无错误）")
    summary: ValidationSummary = Field(..., description="验证摘要")
    details: List[RecordValidationResponse] = Field(..., description="详细验证结果")

    class Config:
        json_schema_extra = {
            "example": {
                "valid": False,
                "summary": {
                    "total": 2,
                    "valid": 1,
                    "warnings": 0,
                    "errors": 1
                },
                "details": [
                    {
                        "row_index": 0,
                        "status": "valid",
                        "valid": True,
                        "errors": [],
                        "warnings": [],
                        "messages": []
                    },
                    {
                        "row_index": 1,
                        "status": "error",
                        "valid": False,
                        "errors": [
                            {
                                "field": "container_code",
                                "message": "箱号格式不正确",
                                "type": "error"
                            },
                            {
                                "field": "material_code",
                                "message": "物料编号必填",
                                "type": "error"
                            }
                        ],
                        "warnings": [],
                        "messages": [
                            {
                                "field": "container_code",
                                "message": "箱号格式不正确",
                                "type": "error"
                            }
                        ]
                    }
                ]
            }
        }


# ==================== 验证规则响应 ====================

class ValidationRuleInfo(BaseModel):
    """验证规则信息"""
    field_name: str = Field(..., description="字段名")
    required: bool = Field(False, description="是否必填")
    type: Optional[str] = Field(None, description="数据类型")
    min_length: Optional[int] = Field(None, description="最小长度")
    max_length: Optional[int] = Field(None, description="最大长度")
    min: Optional[float] = Field(None, description="最小值")
    max: Optional[float] = Field(None, description="最大值")
    pattern: Optional[str] = Field(None, description="正则表达式")
    allowed_values: Optional[List[Any]] = Field(None, description="允许的值列表")
    message: Optional[str] = Field(None, description="错误消息")


class ValidationRulesResponse(BaseModel):
    """验证规则响应"""
    entity_type: str = Field(..., description="实体类型")
    rules: List[ValidationRuleInfo] = Field(..., description="验证规则列表")


class ImportTypeRulesResponse(BaseModel):
    """导入类型验证规则响应"""
    import_type: str = Field(..., description="导入类型")
    required_fields: List[str] = Field(..., description="必填字段列表")
    field_rules: Dict[str, Any] = Field(..., description="字段验证规则")


# ==================== 业务规则验证 ====================

class QuantityLimitValidationRequest(BaseModel):
    """数量限制验证请求"""
    assigned_quantity: float = Field(..., description="分配数量")
    total_quantity: float = Field(..., description="总数量")


class VersionIncrementValidationRequest(BaseModel):
    """版本递增验证请求"""
    current_version: str = Field(..., description="当前版本")
    new_version: str = Field(..., description="新版本")


class BusinessRuleValidationResponse(BaseModel):
    """业务规则验证响应"""
    rule_name: str = Field(..., description="规则名称")
    valid: bool = Field(..., description="是否有效")
    message: str = Field(..., description="验证消息")
