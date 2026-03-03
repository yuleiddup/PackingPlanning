"""
批量操作相关的Pydantic schemas
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Any, Dict
from datetime import datetime


# ==================== 批量操作请求 ====================

class BatchMaterialCreate(BaseModel):
    """批量创建物料请求"""
    packing_plan_id: int = Field(..., description="装箱方案ID")
    materials: List[Dict[str, Any]] = Field(..., description="物料数据列表")

    @validator('materials')
    def validate_materials(cls, v):
        if not v:
            raise ValueError('物料列表不能为空')
        if len(v) > 10000:
            raise ValueError('单次最多创建10000条物料')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "packing_plan_id": 1,
                "materials": [
                    {
                        "material_code": "MAT001",
                        "material_name": "主轴",
                        "quantity": 1,
                        "unit": "件",
                        "weight": 125.5
                    },
                    {
                        "material_code": "MAT002",
                        "material_name": "轴承",
                        "quantity": 4,
                        "unit": "个",
                        "weight": 2.3
                    }
                ]
            }
        }


class BatchContainerCreate(BaseModel):
    """批量创建容器请求"""
    packing_plan_id: int = Field(..., description="装箱方案ID")
    containers: List[Dict[str, Any]] = Field(..., description="容器数据列表")

    @validator('containers')
    def validate_containers(cls, v):
        if not v:
            raise ValueError('容器列表不能为空')
        if len(v) > 1000:
            raise ValueError('单次最多创建1000个容器')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "packing_plan_id": 1,
                "containers": [
                    {
                        "container_code": "YMJ-01/10-1/2",
                        "container_name": "主机箱",
                        "length": 120,
                        "width": 80,
                        "height": 100
                    }
                ]
            }
        }


class BatchMaterialAssignmentCreate(BaseModel):
    """批量创建物料分配请求"""
    packing_plan_id: int = Field(..., description="装箱方案ID")
    assignments: List[Dict[str, Any]] = Field(..., description="分配数据列表")

    @validator('assignments')
    def validate_assignments(cls, v):
        if not v:
            raise ValueError('分配列表不能为空')
        if len(v) > 10000:
            raise ValueError('单次最多创建10000条分配')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "packing_plan_id": 1,
                "assignments": [
                    {
                        "container_id": 1,
                        "material_id": 101,
                        "assigned_quantity": 1
                    },
                    {
                        "container_id": 1,
                        "material_id": 102,
                        "assigned_quantity": 4
                    }
                ]
            }
        }


class BatchUpdate(BaseModel):
    """批量更新请求"""
    updates: List[Dict[str, Any]] = Field(..., description="更新数据列表，每项必须包含id")

    @validator('updates')
    def validate_updates(cls, v):
        if not v:
            raise ValueError('更新列表不能为空')
        for item in v:
            if 'id' not in item:
                raise ValueError('每条更新数据必须包含id字段')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "updates": [
                    {"id": 1, "quantity": 10, "weight": 125.5},
                    {"id": 2, "quantity": 20, "unit": "个"}
                ]
            }
        }


class BatchDelete(BaseModel):
    """批量删除请求"""
    ids: List[int] = Field(..., description="要删除的ID列表")

    @validator('ids')
    def validate_ids(cls, v):
        if not v:
            raise ValueError('ID列表不能为空')
        if len(v) > 1000:
            raise ValueError('单次最多删除1000条记录')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "ids": [1, 2, 3, 4, 5]
            }
        }


# ==================== 批量操作响应 ====================

class BatchOperationError(BaseModel):
    """批量操作错误"""
    index: int = Field(..., description="错误记录的索引位置")
    data: Optional[Dict[str, Any]] = Field(None, description="错误的数据")
    message: str = Field(..., description="错误信息")


class BatchOperationResponse(BaseModel):
    """批量操作响应"""
    success: bool = Field(..., description="操作是否成功")
    created_count: int = Field(0, description="创建的记录数")
    updated_count: int = Field(0, description="更新的记录数")
    deleted_count: int = Field(0, description="删除的记录数")
    created_ids: List[int] = Field(default_factory=list, description="创建的记录ID列表")
    execution_time: float = Field(..., description="执行耗时（秒）")
    errors: List[BatchOperationError] = Field(
        default_factory=list,
        description="错误列表"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "created_count": 100,
                "updated_count": 0,
                "deleted_count": 0,
                "created_ids": [101, 102, 103],
                "execution_time": 0.456,
                "errors": []
            }
        }


# ==================== 批量Upsert ====================

class BatchUpsert(BaseModel):
    """批量插入或更新请求"""
    data: List[Dict[str, Any]] = Field(..., description="数据列表")
    unique_fields: List[str] = Field(..., description="唯一性字段列表")

    @validator('data')
    def validate_data(cls, v):
        if not v:
            raise ValueError('数据列表不能为空')
        return v

    @validator('unique_fields')
    def validate_unique_fields(cls, v):
        if not v:
            raise ValueError('唯一性字段列表不能为空')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "data": [
                    {"material_code": "MAT001", "material_name": "主轴", "quantity": 1},
                    {"material_code": "MAT002", "material_name": "轴承", "quantity": 4}
                ],
                "unique_fields": ["material_code"]
            }
        }


# ==================== 批量操作统计 ====================

class BatchOperationStats(BaseModel):
    """批量操作统计"""
    total_operations: int = Field(..., description="总操作数")
    success_count: int = Field(..., description="成功数")
    error_count: int = Field(..., description="失败数")
    success_rate: float = Field(..., description="成功率")
    avg_execution_time: float = Field(..., description="平均执行时间（秒）")
    total_records_processed: int = Field(..., description="处理的总记录数")

    class Config:
        json_schema_extra = {
            "example": {
                "total_operations": 50,
                "success_count": 48,
                "error_count": 2,
                "success_rate": 0.96,
                "avg_execution_time": 0.352,
                "total_records_processed": 5000
            }
        }
