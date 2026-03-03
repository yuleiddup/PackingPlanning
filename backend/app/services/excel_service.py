import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from typing import Dict, List
from io import BytesIO
from app.models.material import Material
from app.models.packing_plan import PackingPlan
from app.models.container import Container
from app.models.material_assignment import MaterialAssignment
from app.schemas.material import MaterialCreate
from app.utils.logger import logger

class ExcelService:
    @staticmethod
    async def import_materials(db: AsyncSession, df: pd.DataFrame, project_id: int = None) -> Dict:
        """导入物料Excel数据

        Args:
            db: 数据库会话
            df: Excel数据DataFrame
            project_id: 可选的项目ID，如果提供则覆盖Excel中的项目信息
        """
        success_count = 0
        failed_count = 0
        errors = []
        
        # 列名映射（中文到英文）
        column_mapping = {
            "物料号": "material_code",
            "物料编码": "material_code",
            "零件图号": "part_drawing",
            "产品图号": "part_drawing",
            "组件图号": "component_drawing",
            "零件序号": "part_sequence",
            "描述": "description",
            "品名规格": "description",
            "物料英文描述": "english_description",
            "规格": "specification",
            "单位": "unit",
            "中文单位": "chinese_unit",
            "分类": "category",
            "部套": "category",
            "重量": "weight",
            "单重": "weight",
            "尺寸": "dimensions",
            "SAP参考": "sap_reference",
            "工厂": "factory",
            "数量": "total_quantity",
            "总数量": "total_quantity",
            "制造令": "manufacturing_order",
            "项目名称": "project_name"
        }
        
        # 重命名列
        df = df.rename(columns=column_mapping)
        
        # 辅助函数：安全转换字符串，空值保持为None
        def safe_str(value):
            return str(value) if pd.notna(value) and str(value).strip() != '' and str(value).lower() != 'nan' else None

        # 用于缓存已创建/查找的项目，避免重复查询
        project_cache = {}

        for index, row in df.iterrows():
            try:
                # 数据清洗和验证
                material_data = {}
                manufacturing_order = None
                project_name_from_excel = None

                for field in column_mapping.values():
                    value = row.get(field)
                    if pd.notna(value) and str(value).strip() != '' and str(value).lower() != 'nan':
                        if field == "manufacturing_order":
                            # 制造令用于项目关联，不存储到物料表
                            manufacturing_order = safe_str(value)
                        elif field == "project_name":
                            # 项目名称用于项目创建，不存储到物料表
                            project_name_from_excel = safe_str(value)
                        elif field == "weight" and value:
                            try:
                                material_data[field] = float(value)
                            except (ValueError, TypeError):
                                material_data[field] = None
                        elif field == "total_quantity" and value:
                            try:
                                material_data[field] = int(float(value))
                            except (ValueError, TypeError):
                                material_data[field] = 0
                        else:
                            material_data[field] = safe_str(value)
                    # else: 空值不设置到material_data中
                
                # 验证必填字段
                if not material_data.get("material_code"):
                    errors.append(f"第{index+1}行: 物料号不能为空")
                    failed_count += 1
                    continue
                
                # 检查是否已存在
                query = select(Material).where(Material.material_code == material_data["material_code"])
                result = await db.execute(query)
                if result.scalar_one_or_none():
                    errors.append(f"第{index+1}行: 物料号{material_data['material_code']}已存在")
                    failed_count += 1
                    continue

                # 项目关联逻辑：
                # 1. 如果UI指定了项目ID，优先使用（覆盖Excel中的制造令）
                # 2. 如果没有UI项目ID，但Excel有制造令，则查找或创建项目
                # 3. 如果都没有，物料不关联项目
                if project_id is not None:
                    # UI指定了项目，优先使用
                    material_data["project_id"] = project_id
                elif manufacturing_order:
                    # Excel中有制造令，查找或创建项目
                    if manufacturing_order in project_cache:
                        # 从缓存获取项目ID
                        material_data["project_id"] = project_cache[manufacturing_order]
                    else:
                        # 查找或创建项目
                        from app.models.project import Project
                        project_query = select(Project).where(Project.project_code == manufacturing_order)
                        project_result = await db.execute(project_query)
                        existing_project = project_result.scalar_one_or_none()

                        if existing_project:
                            # 项目已存在
                            project_cache[manufacturing_order] = existing_project.id
                            material_data["project_id"] = existing_project.id
                        else:
                            # 创建新项目
                            new_project = Project(
                                project_code=manufacturing_order,
                                project_name=project_name_from_excel or f"项目_{manufacturing_order}",
                                factory=material_data.get("factory", ""),
                                status="ACTIVE"
                            )
                            db.add(new_project)
                            await db.flush()  # 立即flush以获取ID
                            project_cache[manufacturing_order] = new_project.id
                            material_data["project_id"] = new_project.id
                            logger.info(f"自动创建项目: {manufacturing_order} ({new_project.project_name})")
                # else: 既没有UI项目ID，Excel也没有制造令，物料不关联项目（project_id保持None）

                # 创建物料
                material = Material(**material_data)
                db.add(material)
                success_count += 1
                
            except Exception as e:
                errors.append(f"第{index+1}行: {str(e)}")
                failed_count += 1
        
        try:
            await db.commit()
            logger.info(f"材料导入完成: 成功{success_count}条, 失败{failed_count}条")
        except Exception as e:
            await db.rollback()
            logger.error(f"材料导入提交失败: {str(e)}")
            return {
                "total": len(df),
                "success": 0,
                "failed": len(df),
                "errors": [f"提交失败: {str(e)}"]
            }
        
        return {
            "total": len(df),
            "success": success_count,
            "failed": failed_count,
            "errors": errors
        }

    @staticmethod
    async def export_packing_list_with_changes(db: AsyncSession, plan_id: int) -> BytesIO:
        """导出装箱清单（包含升版变更信息）"""
        try:
            # 使用版本管理API获取包含变更信息的数据
            from app.api.version_management import get_export_data_with_changes
            from app.core.dependencies import get_current_user_id
            
            # 查询包含升版变更信息的装箱清单数据
            query = text("""
            SELECT 
                COALESCE(p.project_code, '未知项目') as '制造令',
                COALESCE(pp.plan_name, '未命名方案') as '装箱方案',
                COALESCE(c.container_name, c.container_code) as '箱名',
                COALESCE(c.container_code, '未知箱号') as '箱号',
                COALESCE(m.part_drawing, SUBSTRING_INDEX(m.material_code, '|', 1), '未知零件') as '零件图号',
                COALESCE(m.component_drawing, '') as '组件图号',
                COALESCE(m.description, '') as '品名规格',
                COALESCE(ma.packed_quantity, 0) as '分箱数量',
                COALESCE(m.unit, '') as '单位',
                COALESCE(m.weight, 0) as '单重',
                COALESCE(m.dimensions, '') as '尺寸',
                CASE 
                    WHEN vc.change_type IS NOT NULL THEN 
                        CONCAT(
                            COALESCE(ma.notes, ''),
                            CASE 
                                WHEN ma.notes IS NOT NULL AND ma.notes != '' THEN '; ' 
                                ELSE '' 
                            END,
                            '升版信息: ',
                            CASE vc.change_type
                                WHEN 'material_added' THEN '新增物料'
                                WHEN 'material_deleted' THEN '删除物料'
                                WHEN 'material_moved' THEN CONCAT('从 ', vc.old_container_code, ' 移至 ', vc.new_container_code)
                                WHEN 'material_updated' THEN '物料信息更新'
                                ELSE vc.change_type
                            END,
                            CASE 
                                WHEN vc.description IS NOT NULL AND vc.description != '' THEN CONCAT(' - ', vc.description)
                                ELSE ''
                            END
                        )
                    ELSE COALESCE(ma.notes, '')
                END as '备注',
                CASE 
                    WHEN vc.change_type = 'material_deleted' THEN 1
                    ELSE 0
                END as is_deleted
            FROM material_assignments ma
            JOIN materials m ON ma.material_id = m.id
            JOIN containers c ON ma.container_id = c.id
            JOIN packing_plans pp ON ma.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN version_changes vc ON vc.plan_id = pp.id 
                AND vc.material_id = m.id 
                AND vc.to_version = pp.version
            WHERE ma.plan_id = :plan_id
            
            UNION ALL

            -- 已删除的物料（仅在变更记录中存在）
            -- 优先使用快照字段(vc.material_code, vc.material_description)，其次使用材料表关联
            SELECT
                COALESCE(p.project_code, '未知项目') as '制造令',
                COALESCE(pp.plan_name, '未命名方案') as '装箱方案',
                COALESCE(vc.old_container_code, '已删除') as '箱名',
                COALESCE(vc.old_container_code, '已删除') as '箱号',
                COALESCE(
                    m.part_drawing,
                    SUBSTRING_INDEX(COALESCE(vc.material_code, m.material_code), '|', 1),
                    '未知零件'
                ) as '零件图号',
                COALESCE(m.component_drawing, '') as '组件图号',
                COALESCE(vc.material_description, m.description, '') as '品名规格',
                COALESCE(vc.old_quantity, 0) as '分箱数量',
                COALESCE(m.unit, '') as '单位',
                COALESCE(m.weight, 0) as '单重',
                COALESCE(m.dimensions, '') as '尺寸',
                CONCAT('升版信息: 已删除物料',
                    CASE
                        WHEN vc.description IS NOT NULL AND vc.description != '' THEN CONCAT(' - ', vc.description)
                        ELSE ''
                    END
                ) as '备注',
                1 as is_deleted
            FROM version_changes vc
            JOIN packing_plans pp ON vc.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN materials m ON vc.material_id = m.id
            WHERE vc.plan_id = :plan_id
                AND vc.change_type = 'material_deleted'
                AND vc.to_version = pp.version
                AND NOT EXISTS (
                    SELECT 1 FROM material_assignments ma2
                    WHERE ma2.material_id = vc.material_id
                    AND ma2.plan_id = :plan_id
                )
            
            ORDER BY '箱号', '零件图号'
            """)
            
            result = await db.execute(query, {"plan_id": plan_id})
            data = result.fetchall()
            
            if not data:
                raise ValueError("No data found for the packing plan")
            
            # 获取列名
            columns = result.keys()
            
            # 转换为DataFrame
            df = pd.DataFrame(data, columns=columns)

            # 填充NaN值为空字符串（确保不显示nan）
            df = df.fillna('')

            # 替换字符串'nan'和'NaN'为空字符串
            df = df.replace(['nan', 'NaN', 'None', 'none'], '')

            # 创建Excel文件
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='装箱清单', index=False)
                
                # 格式化工作表
                worksheet = writer.sheets['装箱清单']
                
                # 设置列宽
                for idx, column in enumerate(df.columns):
                    max_length = max(
                        df[column].astype(str).map(len).max(),
                        len(column)
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 50)
                
                # 为删除的行添加删除线样式
                from openpyxl.styles import Font
                strikethrough_font = Font(strikethrough=True, color="999999")
                
                for row_idx, (_, row) in enumerate(df.iterrows(), start=2):  # 从第2行开始（第1行是标题）
                    if row.get('is_deleted', 0) == 1:
                        for col_idx in range(1, len(df.columns)):  # 跳过is_deleted列
                            cell = worksheet.cell(row=row_idx, column=col_idx)
                            cell.font = strikethrough_font
                
                # 隐藏is_deleted列
                if 'is_deleted' in df.columns:
                    deleted_col_idx = list(df.columns).index('is_deleted') + 1
                    worksheet.column_dimensions[chr(64 + deleted_col_idx)].hidden = True
            
            output.seek(0)
            logger.info(f"装箱清单（含升版信息）导出成功: 方案ID {plan_id}, 记录数 {len(df)}")
            return output
            
        except Exception as e:
            logger.error(f"装箱清单导出失败: {str(e)}")
            raise

    @staticmethod
    async def export_packing_list(db: AsyncSession, plan_id: int) -> BytesIO:
        """导出装箱清单"""
        try:
            # 首先获取方案版本信息，用于判断是否为初始版本(v00)
            plan_version_query = select(PackingPlan).where(PackingPlan.id == plan_id)
            plan_version_result = await db.execute(plan_version_query)
            plan_for_version = plan_version_result.scalar_one_or_none()

            if not plan_for_version:
                raise ValueError(f"Cannot find plan with ID: {plan_id}")

            # 判断是否为初始版本(v00)
            is_initial_version = plan_for_version.version == '00'
            logger.info(f"导出装箱清单: 方案ID={plan_id}, 版本={plan_for_version.version}, 是否初始版本={is_initial_version}")

            # 查询装箱清单数据，包含版本变更信息
            # 版本备注逻辑：变更的条目显示当前版本备注，未变更的显示上一版本备注
            # 注意：v00版本不显示变更标记（删除线、橙色背景）
            query = text("""
            SELECT
                COALESCE(m.factory, '1307') as '工厂',
                COALESCE(p.project_code, '未知项目') as '制造令',
                COALESCE(c.container_code, '未知箱号') as '箱号',
                ROW_NUMBER() OVER (PARTITION BY c.container_code ORDER BY ma.id) as '序号',
                COALESCE(m.category, '') as '部套',
                COALESCE(m.component_drawing, '') as '组件图号',
                COALESCE(m.part_drawing, SUBSTRING_INDEX(m.material_code, '|', 1), '未知零件') as '零件图号',
                COALESCE(m.part_sequence, '') as '零件序号',
                COALESCE(m.total_quantity, 0) as '数量',
                COALESCE(ma.packed_quantity, 0) as '分箱数量',
                0 as '已装箱数量',
                COALESCE(m.description, '') as '品名规格',
                COALESCE(m.english_description, '') as '物料英文描述',
                COALESCE(m.unit, '') as '单位',
                COALESCE(m.chinese_unit, m.unit, '') as '中文单位',
                COALESCE(m.notes, ma.notes, '') as '备注',
                -- 版本备注：显示该物料最后一次变更的版本（变更的显示当前版本，未变更的显示最后变更版本或V00）
                CASE
                    WHEN dc.id IS NOT NULL THEN
                        -- 当前版本有变更记录，使用当前版本备注
                        CONCAT('V', COALESCE(pp.version, '00'), ', ', COALESCE(ppv.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv.created_at, '%Y-%m-%d'), ''))
                    ELSE
                        -- 无当前版本变更记录，查找该物料最后一次变更的版本
                        COALESCE(
                            (SELECT CONCAT('V', dc_prev.archived_at_version, ', ', COALESCE(ppv_prev.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv_prev.created_at, '%Y-%m-%d'), ''))
                             FROM draft_changes dc_prev
                             LEFT JOIN packing_plan_versions ppv_prev ON ppv_prev.plan_id = dc_prev.plan_id AND ppv_prev.version = dc_prev.archived_at_version
                             WHERE dc_prev.plan_id = pp.id
                             AND dc_prev.entity_type = 'assignment'
                             AND dc_prev.entity_id = m.id
                             AND dc_prev.is_archived = 1
                             AND dc_prev.archived_at_version IS NOT NULL
                             ORDER BY dc_prev.archived_at_version DESC
                             LIMIT 1),
                            -- 如果从未变更过，使用V00（首版）
                            CONCAT('V00, ', COALESCE((SELECT ppv_first.upgrade_remark FROM packing_plan_versions ppv_first WHERE ppv_first.plan_id = pp.id AND ppv_first.version = '00' LIMIT 1), ''), ', ', COALESCE((SELECT DATE_FORMAT(ppv_first.created_at, '%Y-%m-%d') FROM packing_plan_versions ppv_first WHERE ppv_first.plan_id = pp.id AND ppv_first.version = '00' LIMIT 1), ''))
                        )
                END as '清单版本备注',
                COALESCE(m.sap_reference, '') as '参考箱号SAP',
                '' as '小箱数量',
                '' as '类别(0正常2直发)',
                '' as 'Unnamed: 20',
                '' as '来源',
                COALESCE(m.weight, 0) as '单重',
                dc.change_type as 'change_type',
                dc.old_data as 'old_data',
                dc.new_data as 'new_data',
                CASE
                    WHEN dc.change_type IN ('MATERIAL_DELETED', 'ASSIGNMENT_DELETED') THEN 1
                    ELSE 0
                END as 'is_deleted'
            FROM material_assignments ma
            JOIN materials m ON ma.material_id = m.id
            JOIN containers c ON ma.container_id = c.id
            JOIN packing_plans pp ON ma.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
            LEFT JOIN draft_changes dc ON dc.plan_id = pp.id
                AND dc.entity_type = 'assignment'
                AND dc.entity_id = m.id
                AND ((pp.status = 'published' AND dc.is_archived = 1 AND dc.archived_at_version = pp.version) OR (pp.status != 'published' AND dc.is_archived = 0))
            WHERE ma.plan_id = :plan_id

            UNION ALL

            -- 已删除的物料分配（仅在变更记录中存在,不在material_assignments表中）
            -- 注意：v00版本不显示删除的物料，因为初始版本没有可比较的前一版本
            -- entity_id 存储的是 material_id，old_data 存储完整的物料信息
            SELECT
                COALESCE(m.factory, '1307') as '工厂',
                COALESCE(p.project_code, '未知项目') as '制造令',
                COALESCE(NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.container_code')), 'null'), '已删除') as '箱号',
                0 as '序号',
                COALESCE(m.category, '') as '部套',
                COALESCE(m.component_drawing, '') as '组件图号',
                -- 优先使用old_data中保存的material_code（使用SUBSTRING_INDEX提取|前的部分），然后是materials表中的数据
                COALESCE(
                    SUBSTRING_INDEX(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.material_code')), '|', 1),
                    m.part_drawing,
                    SUBSTRING_INDEX(m.material_code, '|', 1),
                    '未知零件'
                ) as '零件图号',
                COALESCE(m.part_sequence, '') as '零件序号',
                COALESCE(m.total_quantity, 0) as '数量',
                COALESCE(
                    CAST(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.packed_quantity')) AS UNSIGNED),
                    0
                ) as '分箱数量',
                0 as '已装箱数量',
                COALESCE(m.description, '') as '品名规格',
                COALESCE(m.english_description, '') as '物料英文描述',
                COALESCE(m.unit, '') as '单位',
                COALESCE(m.chinese_unit, m.unit, '') as '中文单位',
                '已删除' as '备注',
                -- 删除的物料使用当前版本的备注
                CONCAT('V', COALESCE(pp.version, '00'), ', ', COALESCE(ppv.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv.created_at, '%Y-%m-%d'), '')) as '清单版本备注',
                COALESCE(m.sap_reference, '') as '参考箱号SAP',
                '' as '小箱数量',
                '' as '类别(0正常2直发)',
                '' as 'Unnamed: 20',
                '' as '来源',
                COALESCE(m.weight, 0) as '单重',
                'ASSIGNMENT_DELETED' as 'change_type',
                dc.old_data as 'old_data',
                dc.new_data as 'new_data',
                1 as 'is_deleted'
            FROM draft_changes dc
            JOIN packing_plans pp ON dc.plan_id = pp.id
            LEFT JOIN projects p ON pp.project_id = p.id
            LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
            -- entity_id 现在存储的是 material_id
            LEFT JOIN materials m ON m.id = dc.entity_id
            WHERE dc.plan_id = :plan_id
                AND dc.change_type = 'ASSIGNMENT_DELETED'
                AND dc.entity_type = 'assignment'
                AND pp.version != '00'  -- v00初始版本不显示删除的物料
                AND ((pp.status = 'published' AND dc.is_archived = 1 AND dc.archived_at_version = pp.version) OR (pp.status != 'published' AND dc.is_archived = 0))
                -- 确保该物料没有其他有效的分配记录（已经完全被删除）
                AND NOT EXISTS (
                    SELECT 1 FROM material_assignments ma2
                    WHERE ma2.material_id = dc.entity_id
                    AND ma2.plan_id = :plan_id
                    AND ma2.container_id IS NOT NULL
                )

            ORDER BY '箱号', '序号', '零件图号'
            """)
            
            result = await db.execute(query, {"plan_id": plan_id})
            data = result.fetchall()
            
            if not data:
                raise ValueError("No data found for the packing plan")
            
            # 获取列名
            columns = result.keys()
            
            # 转换为DataFrame
            df = pd.DataFrame(data, columns=columns)

            # 填充NaN值为空字符串（确保不显示nan）
            df = df.fillna('')

            # 替换字符串'nan'和'NaN'为空字符串
            df = df.replace(['nan', 'NaN', 'None', 'none'], '')

            # 分离删除标记和变更类型列（这些列不需要在最终Excel中显示）
            is_deleted_series = df.get('is_deleted', pd.Series([0] * len(df)))
            change_type_series = df.get('change_type', pd.Series([None] * len(df)))
            old_data_series = df.get('old_data', pd.Series([None] * len(df)))
            new_data_series = df.get('new_data', pd.Series([None] * len(df)))

            # 移除辅助列
            display_columns = [col for col in df.columns if col not in ['is_deleted', 'change_type', 'old_data', 'new_data']]
            display_df = df[display_columns]
            
            # 创建Excel文件
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                display_df.to_excel(writer, sheet_name='装箱清单', index=False)

                # 格式化工作表
                worksheet = writer.sheets['装箱清单']

                # 设置列宽
                for idx, column in enumerate(display_df.columns):
                    max_length = max(
                        display_df[column].astype(str).map(len).max(),
                        len(column)
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 50)

                # 导入格式化样式
                from openpyxl.styles import Font, PatternFill, Border, Side
                deleted_font = Font(strike=True)
                orange_fill = PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')

                # 定义边框样式
                thin_border = Border(
                    left=Side(style='thin', color='000000'),
                    right=Side(style='thin', color='000000'),
                    top=Side(style='thin', color='000000'),
                    bottom=Side(style='thin', color='000000')
                )

                # 为所有数据单元格添加边框（包括表头）
                for row_idx in range(1, len(df) + 2):  # +2 因为有表头行且Excel从1开始
                    for col_idx in range(1, len(display_df.columns) + 1):
                        cell = worksheet.cell(row=row_idx, column=col_idx)
                        cell.border = thin_border

                # 为删除的行添加删除线样式，为数量变更添加橙色背景
                # 注意：v00版本（初始版本）不显示变更标记，因为没有上一版本可比较
                import json
                for row_idx in range(len(df)):
                    excel_row = row_idx + 2  # +2 因为Excel从1开始，且有表头行

                    # 跳过v00版本的变更标记
                    if is_initial_version:
                        continue

                    # 处理删除标记（删除线）
                    if is_deleted_series.iloc[row_idx] == 1:
                        for col_idx in range(len(display_df.columns)):
                            cell = worksheet.cell(row=excel_row, column=col_idx + 1)
                            cell.font = deleted_font

                    # 处理数量变更（橙色背景）
                    change_type = change_type_series.iloc[row_idx]
                    if change_type == 'ASSIGNMENT_UPDATED':
                        try:
                            old_data = old_data_series.iloc[row_idx]
                            new_data = new_data_series.iloc[row_idx]

                            if old_data and new_data:
                                old_dict = json.loads(old_data) if isinstance(old_data, str) else old_data
                                new_dict = json.loads(new_data) if isinstance(new_data, str) else new_data

                                # 检查数量是否变更
                                old_qty = old_dict.get('packed_quantity')
                                new_qty = new_dict.get('packed_quantity')

                                if old_qty is not None and new_qty is not None and old_qty != new_qty:
                                    # 找到分箱数量列的索引并应用橙色背景
                                    if '分箱数量' in display_df.columns:
                                        qty_col_idx = display_df.columns.get_loc('分箱数量') + 1
                                        cell = worksheet.cell(row=excel_row, column=qty_col_idx)
                                        cell.fill = orange_fill
                        except Exception as e:
                            logger.warning(f"处理数量变更格式化时出错: {str(e)}")
            
            output.seek(0)
            logger.info(f"装箱清单导出成功: 方案ID {plan_id}, 记录数 {len(df)}")
            return output
            
        except Exception as e:
            logger.error(f"装箱清单导出失败: {str(e)}")
            raise

    @staticmethod
    async def export_container_list(db: AsyncSession, plan_id: int) -> BytesIO:
        """导出箱件清单"""
        try:
            # 首先获取方案信息（用于首行标题和末行工作流人员）
            plan_query = select(PackingPlan).where(PackingPlan.id == plan_id)
            plan_result = await db.execute(plan_query)
            plan = plan_result.scalar_one_or_none()

            if not plan:
                raise ValueError(f"找不到方案ID: {plan_id}")

            # 判断是否为初始版本(v00)
            is_initial_version = plan.version == '00'
            logger.info(f"导出箱件清单: 方案ID={plan_id}, 版本={plan.version}, 是否初始版本={is_initial_version}")

            # 查询箱件清单数据，包含版本变更信息
            # 按用户排序的sequence_number排序，然后按容器ID排序
            # 注意：v00版本不显示变更标记（删除线、橙色背景）
            query = text("""
            SELECT
                COALESCE(c.sequence_number, 0) as sort_order,
                c.id as container_id,
                COALESCE(c.sequence_number, ROW_NUMBER() OVER (ORDER BY c.id)) as '序号',
                COALESCE(c.batch_number, '') as '批次',
                COALESCE(c.container_code, '未知箱号') as '箱号',
                COALESCE(c.container_name, '') as '箱名称',
                COALESCE(c.packing_drawing, '') as '装箱图图号',
                COALESCE(c.packaging_supplier, '') as '包装供方',
                COALESCE(c.packaging_method, '') as '包装方式',
                c.length as '长(cm)',
                c.width as '宽(cm)',
                c.height as '高(cm)',
                c.net_weight as '净重(kg)',
                c.gross_weight as '毛重(kg)',
                COALESCE(c.notes, '') as '备注',
                -- 版本备注：显示该箱件最后一次变更的版本
                CASE
                    WHEN dc.id IS NOT NULL THEN
                        -- 当前版本有变更记录，使用当前版本备注
                        CONCAT('V', COALESCE(pp.version, '00'), ', ', COALESCE(ppv.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv.created_at, '%Y-%m-%d'), ''))
                    ELSE
                        -- 无当前版本变更记录，查找该箱件最后一次变更的版本
                        COALESCE(
                            (SELECT CONCAT('V', dc_prev.archived_at_version, ', ', COALESCE(ppv_prev.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv_prev.created_at, '%Y-%m-%d'), ''))
                             FROM draft_changes dc_prev
                             LEFT JOIN packing_plan_versions ppv_prev ON ppv_prev.plan_id = dc_prev.plan_id AND ppv_prev.version = dc_prev.archived_at_version
                             WHERE dc_prev.plan_id = pp.id
                             AND dc_prev.entity_type = 'container'
                             AND dc_prev.entity_id = c.id
                             AND dc_prev.is_archived = 1
                             AND dc_prev.archived_at_version IS NOT NULL
                             ORDER BY dc_prev.archived_at_version DESC
                             LIMIT 1),
                            -- 如果从未变更过，使用V00（首版）
                            CONCAT('V00, ', COALESCE((SELECT ppv_first.upgrade_remark FROM packing_plan_versions ppv_first WHERE ppv_first.plan_id = pp.id AND ppv_first.version = '00' LIMIT 1), ''), ', ', COALESCE((SELECT DATE_FORMAT(ppv_first.created_at, '%Y-%m-%d') FROM packing_plan_versions ppv_first WHERE ppv_first.plan_id = pp.id AND ppv_first.version = '00' LIMIT 1), ''))
                        )
                END as '清单版本备注',
                dc.change_type as 'change_type',
                dc.old_data as 'old_data',
                dc.new_data as 'new_data',
                CASE
                    WHEN dc.change_type = 'CONTAINER_DELETED' THEN 1
                    ELSE 0
                END as 'is_deleted'
            FROM containers c
            JOIN packing_plans pp ON c.plan_id = pp.id
            LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
            LEFT JOIN draft_changes dc ON dc.plan_id = pp.id
                AND dc.entity_type = 'container'
                AND dc.entity_id = c.id
                AND ((pp.status = 'published' AND dc.is_archived = 1 AND dc.archived_at_version = pp.version) OR (pp.status != 'published' AND dc.is_archived = 0))
            WHERE c.plan_id = :plan_id

            UNION ALL

            -- 已删除的容器（仅在变更记录中存在,不在containers表中）
            -- 注意：v00版本不显示删除的容器，因为初始版本没有可比较的前一版本
            SELECT
                9999 as sort_order,
                0 as container_id,
                0 as '序号',
                '' as '批次',
                COALESCE(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.container_code')), '') as '箱号',
                COALESCE(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.container_name')), '') as '箱名称',
                COALESCE(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.packing_drawing')), '') as '装箱图图号',
                COALESCE(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.packaging_supplier')), '') as '包装供方',
                COALESCE(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.packaging_method')), '') as '包装方式',
                NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.length')), 'null') as '长(cm)',
                NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.width')), 'null') as '宽(cm)',
                NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.height')), 'null') as '高(cm)',
                NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.net_weight')), 'null') as '净重(kg)',
                NULLIF(JSON_UNQUOTE(JSON_EXTRACT(dc.old_data, '$.gross_weight')), 'null') as '毛重(kg)',
                '已删除' as '备注',
                -- 删除的箱件使用当前版本备注（因为删除是当前版本的变更）
                CONCAT('V', COALESCE(pp.version, '00'), ', ', COALESCE(ppv.upgrade_remark, ''), ', ', COALESCE(DATE_FORMAT(ppv.created_at, '%Y-%m-%d'), '')) as '清单版本备注',
                'CONTAINER_DELETED' as 'change_type',
                dc.old_data as 'old_data',
                dc.new_data as 'new_data',
                1 as 'is_deleted'
            FROM draft_changes dc
            JOIN packing_plans pp ON dc.plan_id = pp.id
            LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
            WHERE dc.plan_id = :plan_id
                AND dc.change_type = 'CONTAINER_DELETED'
                AND dc.entity_type = 'container'
                AND pp.version != '00'  -- v00初始版本不显示删除的容器
                AND ((pp.status = 'published' AND dc.is_archived = 1 AND dc.archived_at_version = pp.version) OR (pp.status != 'published' AND dc.is_archived = 0))
                AND NOT EXISTS (
                    SELECT 1 FROM containers c2
                    WHERE c2.id = dc.entity_id
                    AND c2.plan_id = :plan_id
                )

            ORDER BY sort_order, container_id
            """)

            result = await db.execute(query, {"plan_id": plan_id})
            data = result.fetchall()

            if not data:
                raise ValueError("No container data found for the packing plan")

            # 获取列名
            columns = result.keys()

            # 转换为DataFrame
            df = pd.DataFrame(data, columns=columns)

            # 分离删除标记和变更类型列
            is_deleted_series = df.get('is_deleted', pd.Series([0] * len(df)))
            change_type_series = df.get('change_type', pd.Series([None] * len(df)))
            old_data_series = df.get('old_data', pd.Series([None] * len(df)))
            new_data_series = df.get('new_data', pd.Series([None] * len(df)))

            # 移除辅助列（包括排序列sort_order和container_id）
            display_columns = [col for col in df.columns if col not in ['is_deleted', 'change_type', 'old_data', 'new_data', 'sort_order', 'container_id']]
            display_df = df[display_columns].copy()

            # 处理数值列：保留实际小数位数，去除尾随零
            numeric_columns = ['长(cm)', '宽(cm)', '高(cm)', '净重(kg)', '毛重(kg)']
            for col in numeric_columns:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(
                        lambda x: ExcelService._format_number(x) if pd.notna(x) and x != '' else ''
                    )

            # 填充NaN值为空字符串（确保不显示nan）
            display_df = display_df.fillna('')

            # 替换字符串'nan'和'NaN'为空字符串
            display_df = display_df.replace(['nan', 'NaN', 'None', 'none'], '')

            # 创建Excel文件
            output = BytesIO()
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
            from openpyxl.utils.dataframe import dataframe_to_rows

            wb = Workbook()
            ws = wb.active
            ws.title = '箱件清单'

            # 定义边框样式
            thin_border = Border(
                left=Side(style='thin', color='000000'),
                right=Side(style='thin', color='000000'),
                top=Side(style='thin', color='000000'),
                bottom=Side(style='thin', color='000000')
            )

            # 定义首行标题样式：宋体，大小28，加粗
            title_font = Font(name='宋体', bold=True, size=28)
            title_alignment = Alignment(horizontal='center', vertical='center')

            # 定义表头样式
            header_font = Font(bold=True)
            header_alignment = Alignment(horizontal='center', vertical='center')

            # 定义末行工作流人员样式：宋体，大小12，加粗
            footer_font = Font(name='宋体', bold=True, size=12)

            # 计算列数 (A-M = 13列，但根据实际数据列数)
            num_cols = len(display_columns)
            last_col_letter = chr(64 + num_cols)  # A=65, 所以 64+1=A

            # 写入首行标题（方案名称）
            plan_title = plan.plan_name or '未命名方案'
            ws.cell(row=1, column=1, value=plan_title)
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
            title_cell = ws.cell(row=1, column=1)
            title_cell.font = title_font
            title_cell.alignment = title_alignment
            title_cell.border = thin_border
            ws.row_dimensions[1].height = 42  # 设置首行高度以适应28号字体

            # 写入表头（第2行）
            for col_idx, col_name in enumerate(display_columns, 1):
                cell = ws.cell(row=2, column=col_idx, value=col_name)
                cell.font = header_font
                cell.alignment = header_alignment
                cell.border = thin_border

            # 写入数据（从第3行开始）
            deleted_font = Font(strike=True)
            orange_fill = PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')

            for row_idx, row_data in enumerate(display_df.itertuples(index=False), 3):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = thin_border

                    # 跳过v00版本的变更标记
                    if is_initial_version:
                        continue

                    # 处理删除标记（删除线）
                    df_row_idx = row_idx - 3  # 转换回DataFrame索引
                    if df_row_idx < len(is_deleted_series) and is_deleted_series.iloc[df_row_idx] == 1:
                        cell.font = deleted_font

                    # 处理容器字段变更（橙色背景）
                    if df_row_idx < len(change_type_series):
                        change_type = change_type_series.iloc[df_row_idx]
                        if change_type == 'CONTAINER_UPDATED':
                            try:
                                import json
                                old_data = old_data_series.iloc[df_row_idx]
                                new_data = new_data_series.iloc[df_row_idx]

                                if old_data and new_data:
                                    old_dict = json.loads(old_data) if isinstance(old_data, str) else old_data
                                    new_dict = json.loads(new_data) if isinstance(new_data, str) else new_data

                                    # 定义需要检查变更的字段及其在Excel中的列名映射
                                    field_mapping = {
                                        'length': '长(cm)',
                                        'width': '宽(cm)',
                                        'height': '高(cm)',
                                        'net_weight': '净重(kg)',
                                        'gross_weight': '毛重(kg)'
                                    }

                                    # 检查当前列是否有变更
                                    col_name = display_columns[col_idx - 1]
                                    for field_key, excel_col_name in field_mapping.items():
                                        if col_name == excel_col_name:
                                            old_val = old_dict.get(field_key)
                                            new_val = new_dict.get(field_key)
                                            if old_val is not None and new_val is not None and old_val != new_val:
                                                cell.fill = orange_fill
                                            break
                            except Exception as e:
                                logger.warning(f"处理容器字段变更格式化时出错: {str(e)}")

            # 写入末行（工作流人员信息）
            footer_row = len(display_df) + 3  # 数据从第3行开始，所以末行是 数据行数+3

            # 构建工作流人员信息字符串，始终显示所有标签（即使值为空）
            # 使用约20个空格分隔，使其分布更均匀美观
            workflow_text = f"编制：{plan.preparer or ''}                    校对：{plan.checker or ''}                    审核：{plan.reviewer or ''}                    批准：{plan.approver_name or ''}"

            ws.cell(row=footer_row, column=1, value=workflow_text)
            ws.merge_cells(start_row=footer_row, start_column=1, end_row=footer_row, end_column=num_cols)
            footer_cell = ws.cell(row=footer_row, column=1)
            footer_cell.font = footer_font  # 应用宋体、12号、加粗
            footer_cell.alignment = Alignment(horizontal='left', vertical='center')
            footer_cell.border = thin_border

            # 设置列宽
            for col_idx, column in enumerate(display_columns, 1):
                max_length = max(
                    display_df[column].astype(str).map(len).max() if len(display_df) > 0 else 0,
                    len(column)
                )
                col_letter = chr(64 + col_idx)
                ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

            # 保存到BytesIO
            wb.save(output)
            output.seek(0)
            logger.info(f"箱件清单导出成功: 方案ID {plan_id}, 记录数 {len(df)}")
            return output

        except Exception as e:
            logger.error(f"箱件清单导出失败: {str(e)}")
            raise

    @staticmethod
    def _format_number(value):
        """格式化数值，保留实际小数位数，去除尾随零"""
        try:
            if value is None or value == '':
                return ''
            # 转换为浮点数
            num = float(value)
            # 如果是整数，直接返回整数
            if num == int(num):
                return int(num)
            # 否则返回浮点数（Python会自动去除尾随零）
            return num
        except (ValueError, TypeError):
            return value

    @staticmethod
    def validate_excel_file(file_content: bytes, expected_columns: List[str]) -> bool:
        """验证Excel文件格式"""
        try:
            df = pd.read_excel(BytesIO(file_content))
            
            # 物料编码的多种可能列名（与import_materials方法中的column_mapping保持一致）
            material_code_columns = ["物料号", "物料编码", "material_code"]
            
            # 检查必要的列是否存在
            has_material_code = any(col in df.columns for col in material_code_columns)
            
            if not has_material_code:
                logger.warning(f"Excel文件缺少物料编码列，支持的列名: {material_code_columns}")
                logger.warning(f"文件中实际存在的列: {list(df.columns)}")
                return False
            
            # 检查是否有数据
            if len(df) == 0:
                logger.warning("Excel文件没有数据行")
                return False
                
            # 检查是否有有效的物料编码数据
            valid_material_codes = 0
            for col in material_code_columns:
                if col in df.columns:
                    # 统计非空的物料编码
                    valid_codes = df[col].dropna()
                    valid_codes = valid_codes[valid_codes.astype(str).str.strip() != '']
                    valid_material_codes += len(valid_codes)
                    break
            
            if valid_material_codes == 0:
                logger.warning("Excel文件中没有有效的物料编码数据")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Excel文件验证失败: {str(e)}")
            return False