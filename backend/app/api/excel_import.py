"""
Excel导入相关API
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.services.excel_import_service import ExcelImportService, SyncSessionLocal
import tempfile
import os
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/packing-list")
async def import_packing_list(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    导入装箱清单Excel文件
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件格式不支持，请上传Excel文件"
        )
    
    # 保存临时文件
    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, file.filename)
    
    try:
        with open(temp_file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # 使用同步数据库会话执行导入
        with SyncSessionLocal() as db:
            import_service = ExcelImportService(db)
            result = import_service.import_packing_list(temp_file_path, current_user.id)
        
        return {
            "success": result["success"],
            "message": "导入完成" if result["success"] else result["message"],
            "data": result
        }
        
    except Exception as e:
        logger.error(f"导入装箱清单失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入失败: {str(e)}"
        )
    finally:
        # 清理临时文件
        try:
            os.remove(temp_file_path)
            os.rmdir(temp_dir)
        except:
            pass

@router.post("/container-list")
async def import_container_list(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    导入箱件清单Excel文件
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件格式不支持，请上传Excel文件"
        )
    
    # 保存临时文件
    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, file.filename)
    
    try:
        with open(temp_file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # 使用同步数据库会话执行导入
        with SyncSessionLocal() as db:
            import_service = ExcelImportService(db)
            result = import_service.import_container_list(temp_file_path)
        
        return {
            "success": result["success"],
            "message": result["message"],
            "data": result
        }
        
    except Exception as e:
        logger.error(f"导入箱件清单失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入失败: {str(e)}"
        )
    finally:
        # 清理临时文件
        try:
            os.remove(temp_file_path)
            os.rmdir(temp_dir)
        except:
            pass

@router.get("/template/packing-list")
async def download_packing_list_template():
    """
    下载装箱清单模板
    """
    # 这里可以返回模板文件或模板结构说明
    return {
        "message": "装箱清单模板结构",
        "description": "系统只读取分箱数量作为物料数量，忽略数量和已装箱数量列",
        "required_columns": [
            "工厂", "制造令", "箱号", "组件图号", "零件图号", "品名规格", "分箱数量"
        ],
        "optional_columns": [
            "序号", "部套", "零件序号", "物料英文描述", "单位", "中文单位",
            "备注", "清单版本备注", "参考箱号SAP", "小箱数量", 
            "类别(0正常2直发)", "来源", "单重"
        ],
        "ignored_columns": [
            "数量", "已装箱数量"
        ],
        "column_descriptions": {
            "分箱数量": "物料在该容器中的数量，系统将此作为物料的计划数量和分箱数量",
            "数量": "此列将被忽略，不参与计算",
            "已装箱数量": "此列将被忽略，导入时已装箱数量默认为0"
        },
        "example_data": {
            "工厂": "1307",
            "制造令": "Z-1307B0500H30J002", 
            "箱号": "YMJ-01/04-1/1",
            "序号": 1,
            "部套": "主机",
            "组件图号": "B0500H30J002-01",
            "零件图号": "B0500H30J002-01-001",
            "品名规格": "发电机定子",
            "分箱数量": 2
        }
    }

@router.get("/template/container-list") 
async def download_container_list_template():
    """
    下载箱件清单模板
    """
    return {
        "message": "箱件清单模板结构",
        "required_columns": [
            "序号", "批次", "箱号", "箱名称", "装箱图图号",
            "包装供方", "包装方式", "长(cm)", "宽(cm)", "高(cm)",
            "净重(kg)", "毛重(kg)", "备注"
        ],
        "example_data": {
            "序号": 1,
            "箱号": "YMJ-01/04-1/1",
            "箱名称": "励磁机箱",
            "包装方式": "木箱包装",
            "长(cm)": 200,
            "宽(cm)": 150,
            "高(cm)": 100,
            "净重(kg)": 3000,
            "毛重(kg)": 3650
        }
    }