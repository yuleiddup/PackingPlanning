"""
箱号编码规则API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.services.box_code_service import BoxCodeService
from app.services.container_code_service import ContainerCodeService
from app.services.excel_import_service import SyncSessionLocal
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class BoxCodeGenerateRequest(BaseModel):
    prefix_code: str
    total_count: int = 1
    sub_box_count: int = 1
    custom_params: Optional[Dict] = None

class BoxCodeRuleCreate(BaseModel):
    rule_name: str
    prefix_code: str
    description: Optional[str] = ""
    pattern: Optional[str] = None
    is_active: bool = True

class BoxCodeRuleUpdate(BaseModel):
    rule_name: Optional[str] = None
    description: Optional[str] = None
    pattern: Optional[str] = None
    is_active: Optional[bool] = None

class BoxCodeValidateRequest(BaseModel):
    box_code: str

@router.get("/prefixes")
async def get_available_prefixes():
    """获取可用的箱号前缀代码"""
    with SyncSessionLocal() as db:
        service = BoxCodeService(db)
        prefixes = service.get_available_prefixes()
        
    return {
        "success": True,
        "data": prefixes
    }

@router.post("/generate")
async def generate_box_codes(
    request: BoxCodeGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """生成箱号序列 - 使用新的 ContainerCodeService 和 pattern_data"""
    try:
        # Extract custom parameters
        custom_params = request.custom_params or {}
        big_box_sequence = custom_params.get('big_box_sequence', 1)
        total_big_boxes = custom_params.get('total_big_boxes', request.total_count)
        sub_box_sequence = custom_params.get('sub_box_sequence', 1)
        sub_box_count = request.sub_box_count

        # Determine if sub-box parameters should be included
        # Include sub-box info if custom_params explicitly provides sub_box_sequence
        # This handles the case where user checks "has sub-boxes" even with count=1
        has_sub_boxes = 'sub_box_sequence' in custom_params and 'sub_box_count' in custom_params

        # Generate single container code using new service
        container_code = await ContainerCodeService.generate_container_code(
            prefix=request.prefix_code,
            main_box_number=big_box_sequence,
            main_box_total=total_big_boxes,
            sub_box_number=sub_box_sequence if has_sub_boxes else None,
            sub_box_total=sub_box_count if has_sub_boxes else None,
            db=db
        )

        logger.info(f"生成箱号请求: prefix={request.prefix_code}, big_box={big_box_sequence}/{total_big_boxes}, sub_box={sub_box_sequence if has_sub_boxes else 'N/A'}/{sub_box_count if has_sub_boxes else 'N/A'}, has_sub_boxes={has_sub_boxes}")

        logger.info(f"生成箱号: {container_code}")

        return {
            "success": True,
            "data": {
                "box_codes": [container_code],
                "count": 1
            }
        }
    except ValueError as e:
        logger.error(f"生成箱号失败(参数错误): {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"生成箱号失败(系统错误): {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成箱号失败: {str(e)}"
        )

@router.post("/validate")
async def validate_box_code(request: BoxCodeValidateRequest):
    """验证箱号格式"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            result = service.validate_box_code(request.box_code)
            
            # 检查箱号是否已存在
            if result["valid"]:
                exists = service.check_box_code_exists(request.box_code)
                result["exists"] = exists
                if exists:
                    result["message"] += "，但箱号已存在"
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        logger.error(f"验证箱号失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="验证箱号失败"
        )

@router.get("/next-sequence/{prefix_code}")
async def get_next_sequence(prefix_code: str):
    """获取指定前缀模块的下一个大箱序号"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            next_big_box_count = service._get_module_big_box_count(prefix_code) + 1
        
        return {
            "success": True,
            "data": {
                "prefix_code": prefix_code,
                "next_big_box_sequence": next_big_box_count,
                "current_total_big_boxes": next_big_box_count - 1
            }
        }
    except Exception as e:
        logger.error(f"获取下一个序号失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取下一个序号失败"
        )

@router.post("/rules")
async def create_box_code_rule(
    rule_data: BoxCodeRuleCreate,
    current_user: User = Depends(get_current_user)
):
    """创建箱号编码规则"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            rule = service.create_box_code_rule(rule_data.dict())
        
        return {
            "success": True,
            "data": {
                "id": rule.id,
                "rule_name": rule.rule_name,
                "prefix_code": rule.prefix_code,
                "pattern": rule.pattern
            },
            "message": "编码规则创建成功"
        }
    except Exception as e:
        logger.error(f"创建编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建编码规则失败"
        )

@router.post("/rules/initialize")
async def initialize_default_rules(
    current_user: User = Depends(get_current_user)
):
    """初始化默认箱号编码规则"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            service.initialize_default_rules()
        
        return {
            "success": True,
            "message": "默认编码规则初始化完成"
        }
    except Exception as e:
        logger.error(f"初始化默认规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="初始化默认规则失败"
        )

@router.put("/rules/{rule_id}")
async def update_box_code_rule(
    rule_id: int,
    rule_data: BoxCodeRuleUpdate,
    current_user: User = Depends(get_current_user)
):
    """更新箱号编码规则"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            rule = service.update_box_code_rule(rule_id, rule_data.dict(exclude_unset=True))
            
            if not rule:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="编码规则不存在"
                )
        
        return {
            "success": True,
            "data": {
                "id": rule.id,
                "rule_name": rule.rule_name,
                "prefix_code": rule.prefix_code,
                "description": rule.description,
                "pattern": rule.pattern,
                "is_active": rule.is_active
            },
            "message": "编码规则更新成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新编码规则失败"
        )

@router.delete("/rules/{rule_id}")
async def delete_box_code_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user)
):
    """删除箱号编码规则"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            success = service.delete_box_code_rule(rule_id)
            
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="编码规则不存在"
                )
        
        return {
            "success": True,
            "message": "编码规则删除成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除编码规则失败"
        )

@router.get("/demo")
async def demo_box_codes():
    """演示箱号生成"""
    examples = [
        {
            "prefix": "YMJ",
            "description": "预埋件箱",
            "pattern": "YMJ-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}",
            "examples": ["YMJ-01/10-1/2", "YMJ-01/10-2/2", "YMJ-02/10-1/2", "YMJ-02/10-2/2"]
        },
        {
            "prefix": "ZJ",
            "description": "主机箱",
            "pattern": "ZJ-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}",
            "examples": ["ZJ-01/20-1/3", "ZJ-01/20-2/3", "ZJ-01/20-3/3"]
        },
        {
            "prefix": "QXT",
            "description": "氢系统箱",
            "pattern": "QXT-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}",
            "examples": ["QXT-01/12-1/1", "QXT-02/12-1/1", "QXT-03/12-1/1"]
        },
        {
            "prefix": "PTJ",
            "description": "配套件箱",
            "pattern": "PTJ-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}",
            "examples": ["PTJ-01/07-1/1", "PTJ-02/07-1/1"]
        }
    ]
    
    return {
        "success": True,
        "message": "箱号编码示例（新格式）",
        "data": examples
    }