from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd
from io import BytesIO
from urllib.parse import quote
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.excel_service import ExcelService
from app.services.excel_import_service import ExcelImportService, SyncSessionLocal
from app.utils.logger import logger

router = APIRouter()

@router.post("/materials/import")
async def import_materials(
    file: UploadFile = File(...),
    project_id: int = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """导入物料Excel文件

    Args:
        file: Excel文件 (.xlsx 或 .xls)
        project_id: 可选的项目ID，如果提供则所有导入的物料都会分配到该项目
        db: 数据库会话
        current_user: 当前用户
    """
    # 验证文件类型
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File format not supported. Please upload .xlsx or .xls file"
        )
    
    try:
        # 读取文件内容
        content = await file.read()
        
        # 验证文件格式
        required_columns = ["物料编码"]  # 至少需要物料编码列（也支持物料号）
        if not ExcelService.validate_excel_file(content, required_columns):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Excel file format or missing required columns"
            )
        
        # 读取Excel文件
        df = pd.read_excel(BytesIO(content))

        # 使用ExcelService处理数据，如果提供了project_id则传递
        result = await ExcelService.import_materials(db, df, project_id=project_id)

        log_msg = f"用户 {current_user.username} 导入物料: {result}"
        if project_id:
            log_msg += f", 指定项目ID: {project_id}"
        logger.info(log_msg)
        
        return {
            "message": "Import completed",
            "total": result["total"],
            "success": result["success"],
            "failed": result["failed"],
            "errors": result["errors"][:10] if len(result["errors"]) > 10 else result["errors"]  # 最多返回10个错误
        }
        
    except Exception as e:
        logger.error(f"物料导入失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )

@router.post("/packing-plans/preview")
async def preview_packing_plans(
    packing_list_file: UploadFile = File(...),
    container_list_file: UploadFile = File(None),
    ignore_strikethrough: str = Form("true"),
    current_user: User = Depends(get_current_user)
):
    """预览装箱方案Excel文件，返回箱件信息和物料统计，不提交到数据库

    Args:
        packing_list_file: 装箱清单Excel文件
        container_list_file: 箱件清单Excel文件（可选）
        ignore_strikethrough: 是否忽略删除线物料/箱件（默认true）
    """
    # 转换ignore_strikethrough为布尔值
    ignore_strike = ignore_strikethrough.lower() == 'true'

    # 验证装箱清单文件类型
    if not packing_list_file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Packing list file format not supported. Please upload .xlsx or .xls file"
        )

    # 验证箱件清单文件类型（如果提供）
    if container_list_file and not container_list_file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Container list file format not supported. Please upload .xlsx or .xls file"
        )

    import tempfile
    import os

    packing_list_path = None
    container_list_path = None

    # 获取原始文件扩展名
    packing_ext = os.path.splitext(packing_list_file.filename)[1].lower() or '.xlsx'

    try:
        # 保存装箱清单临时文件（保留原始扩展名）
        packing_list_content = await packing_list_file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=packing_ext) as tmp_file:
            tmp_file.write(packing_list_content)
            packing_list_path = tmp_file.name

        # 保存箱件清单临时文件（如果提供）
        if container_list_file:
            container_ext = os.path.splitext(container_list_file.filename)[1].lower() or '.xlsx'
            container_list_content = await container_list_file.read()
            with tempfile.NamedTemporaryFile(delete=False, suffix=container_ext) as tmp_file:
                tmp_file.write(container_list_content)
                container_list_path = tmp_file.name

        # 使用同步会话预览（不需要数据库操作，但保持一致性）
        with SyncSessionLocal() as db:
            import_service = ExcelImportService(db)
            result = import_service.preview_packing_plan(
                packing_list_path,
                container_list_path,
                ignore_strikethrough=ignore_strike
            )

        logger.info(f"User {current_user.username} previewed packing plan: containers={result.get('total_containers', 0)}, materials={result.get('total_materials', 0)}")

        if result.get("success"):
            return result
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("message", "Preview failed")
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Packing plan preview failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preview failed: {str(e)}"
        )
    finally:
        # 清理临时文件 - 整个清理过程包装在 try-except 中防止影响主流程
        try:
            import gc
            import time

            def safe_delete_file(file_path):
                """安全删除文件，绝不抛出异常"""
                if not file_path:
                    return
                try:
                    gc.collect()  # 尝试释放文件句柄
                    time.sleep(0.1)
                    if os.path.exists(file_path):
                        os.unlink(file_path)
                except Exception:
                    # 完全忽略删除错误，让系统自动清理 temp 目录
                    pass

            safe_delete_file(packing_list_path)
            safe_delete_file(container_list_path)
        except Exception:
            # 确保 finally 块永远不会抛出异常
            pass

@router.post("/packing-plans/import")
async def import_packing_plans(
    packing_list_file: UploadFile = File(...),
    container_list_file: UploadFile = File(None),
    ignore_strikethrough: str = Form("true"),
    current_user: User = Depends(get_current_user)
):
    """导入装箱方案Excel文件，支持装箱清单和箱件清单两个文件

    Args:
        packing_list_file: 装箱清单Excel文件
        container_list_file: 箱件清单Excel文件（可选）
        ignore_strikethrough: 是否忽略删除线物料/箱件（默认true）
    """
    # 转换ignore_strikethrough为布尔值
    ignore_strike = ignore_strikethrough.lower() == 'true'

    # 验证装箱清单文件类型
    if not packing_list_file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Packing list file format not supported. Please upload .xlsx or .xls file"
        )
    
    # 验证箱件清单文件类型（如果提供）
    if container_list_file and not container_list_file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Container list file format not supported. Please upload .xlsx or .xls file"
        )
    
    import tempfile
    import os

    packing_list_path = None
    container_list_path = None

    # 获取原始文件扩展名
    packing_ext = os.path.splitext(packing_list_file.filename)[1].lower() or '.xlsx'

    try:
        # 保存装箱清单临时文件（保留原始扩展名）
        packing_list_content = await packing_list_file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=packing_ext) as tmp_file:
            tmp_file.write(packing_list_content)
            packing_list_path = tmp_file.name

        # 保存箱件清单临时文件（如果提供）
        if container_list_file:
            container_ext = os.path.splitext(container_list_file.filename)[1].lower() or '.xlsx'
            container_list_content = await container_list_file.read()
            with tempfile.NamedTemporaryFile(delete=False, suffix=container_ext) as tmp_file:
                tmp_file.write(container_list_content)
                container_list_path = tmp_file.name
        
        # 使用同步会话导入
        with SyncSessionLocal() as db:
            import_service = ExcelImportService(db)
            result = import_service.import_packing_plan(
                packing_list_path,
                container_list_path,
                current_user.id,
                ignore_strikethrough=ignore_strike
            )
        
        logger.info(f"用户 {current_user.username} 导入装箱方案: {result}")
        
        if result.get("success"):
            return result
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("message", "Import failed")
            )
        
    except Exception as e:
        logger.error(f"装箱方案导入失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {str(e)}"
        )
    finally:
        # 清理临时文件 - 整个清理过程包装在 try-except 中防止影响主流程
        try:
            import gc
            import time

            def safe_delete_file(file_path):
                """安全删除文件，绝不抛出异常"""
                if not file_path:
                    return
                try:
                    gc.collect()  # 尝试释放文件句柄
                    time.sleep(0.1)
                    if os.path.exists(file_path):
                        os.unlink(file_path)
                except Exception:
                    # 完全忽略删除错误，让系统自动清理 temp 目录
                    pass

            safe_delete_file(packing_list_path)
            safe_delete_file(container_list_path)
        except Exception:
            # 确保 finally 块永远不会抛出异常
            pass

@router.get("/packing-plans/{plan_id}/export/packing-list")
async def export_packing_list(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """导出装箱清单"""
    try:
        # 获取方案和项目信息用于文件命名
        from app.models.packing_plan import PackingPlan
        from app.models.project import Project
        from sqlalchemy import select
        
        plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
        result = await db.execute(plan_query)
        plan = result.scalar_one_or_none()
        
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Packing plan not found"
            )
        
        project_name = "未知项目"
        if plan.project_id:
            project_query = select(Project).where(Project.id == plan.project_id)
            project_result = await db.execute(project_query)
            project = project_result.scalar_one_or_none()
            if project:
                project_name = project.project_name or project.project_code or "未知项目"
        
        excel_file = await ExcelService.export_packing_list(db, plan_id)
        
        # 构建文件名：项目名称_方案名_版本_装箱清单
        version = f"v{plan.version or 1}"
        filename = f"{project_name}_{plan.plan_name}_{version}_装箱清单.xlsx"
        # 清理文件名中的非法字符
        filename = filename.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace('"', "_").replace("<", "_").replace(">", "_").replace("|", "_")
        
        logger.info(f"用户 {current_user.username} 导出装箱清单: 方案ID {plan_id}, 文件名 {filename}")
        
        return StreamingResponse(
            BytesIO(excel_file.getvalue()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"装箱清单导出失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}"
        )

@router.get("/packing-plans/{plan_id}/export/container-list")
async def export_container_list(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """导出箱件清单"""
    try:
        # 获取方案和项目信息用于文件命名
        from app.models.packing_plan import PackingPlan
        from app.models.project import Project
        from sqlalchemy import select
        
        plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
        result = await db.execute(plan_query)
        plan = result.scalar_one_or_none()
        
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Packing plan not found"
            )
        
        project_name = "未知项目"
        if plan.project_id:
            project_query = select(Project).where(Project.id == plan.project_id)
            project_result = await db.execute(project_query)
            project = project_result.scalar_one_or_none()
            if project:
                project_name = project.project_name or project.project_code or "未知项目"
        
        excel_file = await ExcelService.export_container_list(db, plan_id)
        
        # 构建文件名：项目名称_方案名_版本_箱件清单
        version = f"v{plan.version or 1}"
        filename = f"{project_name}_{plan.plan_name}_{version}_箱件清单.xlsx"
        # 清理文件名中的非法字符
        filename = filename.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace('"', "_").replace("<", "_").replace(">", "_").replace("|", "_")
        
        logger.info(f"用户 {current_user.username} 导出箱件清单: 方案ID {plan_id}, 文件名 {filename}")
        
        return StreamingResponse(
            BytesIO(excel_file.getvalue()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"箱件清单导出失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}"
        )

@router.get("/materials/template")
async def download_material_template(
    current_user: User = Depends(get_current_user)
):
    """下载物料导入模板"""
    try:
        # 创建模板DataFrame
        template_data = {
            "制造令": ["Z-1307B0500H30J001", "Z-1307B0500H30J001", "Z-1307B0500H30J002"],
            "项目名称": ["发电机项目A", "发电机项目A", "发电机项目B"],
            "工厂": ["1307", "1307", "1307"],
            "物料编码": ["M001", "M002", "M003"],
            "零件图号": ["DWG001", "DWG002", "DWG003"],
            "组件图号": ["COMP001", "COMP002", "COMP003"],
            "零件序号": ["001", "002", "003"],
            "品名规格": ["示例物料1", "示例物料2", "示例物料3"],
            "物料英文描述": ["Material 1", "Material 2", "Material 3"],
            "规格": ["规格1", "规格2", "规格3"],
            "单位": ["个", "套", "件"],
            "中文单位": ["个", "套", "件"],
            "部套": ["主机", "励磁机", "控制屏"],
            "单重": [1.5, 2.0, 0.8],
            "尺寸": ["100x50x30", "200x100x50", "50x25x15"],
            "SAP参考": ["SAP001", "SAP002", "SAP003"],
            "总数量": [10, 5, 20]
        }
        
        df = pd.DataFrame(template_data)
        
        # 创建Excel文件
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='物料导入模板', index=False)
            
            # 格式化工作表
            worksheet = writer.sheets['物料导入模板']
            
            # 设置列宽
            for idx, column in enumerate(df.columns):
                worksheet.column_dimensions[chr(65 + idx)].width = 15
        
        output.seek(0)
        
        logger.info(f"用户 {current_user.username} 下载物料导入模板")
        
        # 使用中文文件名，需要URL编码
        filename = "物料批量导入模板.xlsx"

        return StreamingResponse(
            BytesIO(output.getvalue()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"}
        )
        
    except Exception as e:
        logger.error(f"模板下载失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Template download failed: {str(e)}"
        )

@router.post("/materials/detect-projects")
async def detect_projects_from_excel(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """检测Excel文件中的项目信息"""
    # 验证文件类型
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File format not supported. Please upload .xlsx or .xls file"
        )
    
    try:
        # 读取文件内容
        content = await file.read()
        
        # 保存临时文件
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        try:
            # 使用同步会话检测项目
            with SyncSessionLocal() as db:
                import_service = ExcelImportService(db)
                result = import_service.detect_projects_from_excel(tmp_file_path)
            
            logger.info(f"用户 {current_user.username} 检测Excel项目: {result}")
            
            return result
            
        finally:
            # 清理临时文件
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
        
    except Exception as e:
        logger.error(f"项目检测失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Project detection failed: {str(e)}"
        )