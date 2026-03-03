"""
Excel导入服务
支持装箱清单和箱件清单的批量导入
"""
import pandas as pd
from openpyxl import load_workbook
import xlrd
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Any, Tuple, Set
from app.models.project import Project
from app.models.material import Material
from app.models.container import Container
from app.models.packing_plan import PackingPlan, PlanStatus
from app.models.material_assignment import MaterialAssignment, AssignmentStatus
from app.models.packing_plan_version import PackingPlanVersion, VersionStatus
from datetime import datetime
from app.core.config import settings
import logging
import os
import hashlib  # Move to module level for performance
import time  # Move to module level for performance

logger = logging.getLogger(__name__)

# 创建同步数据库引擎和会话工厂
# 添加连接池配置以处理长时间操作
sync_database_url = settings.DATABASE_URL.replace("mysql+aiomysql", "mysql+pymysql")
sync_engine = create_engine(
    sync_database_url,
    echo=False,
    pool_pre_ping=True,  # 在使用连接前检查连接是否有效
    pool_recycle=3600,   # 每小时回收连接
    pool_size=5,         # 连接池大小
    max_overflow=10      # 超出连接池大小时最多创建的连接数
)
SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)


def _is_xlsx_file(file_path: str) -> bool:
    """判断文件是否为xlsx格式"""
    return file_path.lower().endswith('.xlsx')


def _get_strikethrough_rows_xlsx(file_path: str, sheet_index: int = 0, header_row: int = 1) -> Set[int]:
    """
    检测xlsx文件中带有删除线格式的行号（使用openpyxl）
    优化：使用 read_only 模式减少内存使用，提高速度
    """
    strikethrough_rows = set()
    try:
        # 使用 read_only=True 大幅提升性能，但需要用不同方式处理
        wb = load_workbook(file_path, data_only=False, read_only=False)
        ws = wb.worksheets[sheet_index]

        # 只检测前几列（通常删除线在主要数据列上），减少检测时间
        max_cols_to_check = min(ws.max_column or 10, 15)

        # 遍历数据行（标题行之后）
        for row_idx, row in enumerate(ws.iter_rows(min_row=header_row + 1, max_col=max_cols_to_check), start=0):
            for cell in row:
                if cell.font and cell.font.strike:
                    strikethrough_rows.add(row_idx)
                    break

        wb.close()
    except Exception as e:
        logger.warning(f"xlsx删除线检测出错: {str(e)}")

    return strikethrough_rows


def _get_strikethrough_rows_xls(file_path: str, sheet_index: int = 0, header_row: int = 0) -> Set[int]:
    """
    检测xls文件中带有删除线格式的行号（使用xlrd）
    优化：限制检测列数，减少处理时间

    Args:
        header_row: 标题行索引（0-indexed，在xlrd中）
    """
    strikethrough_rows = set()
    try:
        # xlrd需要formatting_info=True来获取格式信息
        wb = xlrd.open_workbook(file_path, formatting_info=True)
        ws = wb.sheet_by_index(sheet_index)

        # 获取所有字体格式
        font_list = wb.font_list

        # 只检测前15列（通常删除线在主要数据列上），减少检测时间
        max_cols_to_check = min(ws.ncols, 15)

        # 遍历数据行（标题行之后）
        for row_idx in range(header_row + 1, ws.nrows):
            for col_idx in range(max_cols_to_check):
                try:
                    xf_index = ws.cell_xf_index(row_idx, col_idx)
                    xf = wb.xf_list[xf_index]
                    font = font_list[xf.font_index]
                    if font.struck_out:
                        # row_idx是Excel行号，需要转换为pandas的DataFrame行索引
                        pandas_row_idx = row_idx - header_row - 1
                        strikethrough_rows.add(pandas_row_idx)
                        break
                except Exception:
                    continue

    except Exception as e:
        logger.warning(f"xls删除线检测出错: {str(e)}")

    return strikethrough_rows


def get_strikethrough_rows(file_path: str, sheet_index: int = 0) -> Set[int]:
    """
    检测Excel文件中带有删除线格式的行号

    Args:
        file_path: Excel文件路径
        sheet_index: 工作表索引（默认0）

    Returns:
        带有删除线的行号集合（0-indexed，对应pandas的行索引）
    """
    strikethrough_rows = set()

    if _is_xlsx_file(file_path):
        strikethrough_rows = _get_strikethrough_rows_xlsx(file_path, sheet_index, header_row=1)
    else:
        strikethrough_rows = _get_strikethrough_rows_xls(file_path, sheet_index, header_row=0)

    if strikethrough_rows:
        logger.info(f"检测到 {len(strikethrough_rows)} 行带有删除线格式")
        logger.debug(f"删除线行号: {sorted(strikethrough_rows)[:20]}...")

    return strikethrough_rows


def get_strikethrough_rows_smart(file_path: str) -> Set[int]:
    """
    智能检测Excel文件中带有删除线格式的行号
    会自动检测标题行位置

    Args:
        file_path: Excel文件路径

    Returns:
        带有删除线的行号集合（0-indexed，对应pandas DataFrame的行索引）
    """
    strikethrough_rows = set()

    # 先用pandas检测标题行位置
    expected_headers = ['序号', '批次', '箱号', '箱名称', '箱件名称', '装箱图图号', '制造令', '零件图号']
    header_row_pandas = 0  # pandas中的header参数

    try:
        # 读取前10行来检测标题行
        df_raw = pd.read_excel(file_path, header=None, nrows=10)
        for i in range(min(10, len(df_raw))):
            row_values = [str(v) if pd.notna(v) else '' for v in df_raw.iloc[i].tolist()]
            if any(header in row_values for header in expected_headers):
                header_row_pandas = i
                logger.debug(f"智能检测到标题行在第 {i+1} 行")
                break
    except Exception as e:
        logger.warning(f"检测标题行时出错: {str(e)}")

    if _is_xlsx_file(file_path):
        # xlsx: openpyxl的行号从1开始
        strikethrough_rows = _get_strikethrough_rows_xlsx(file_path, 0, header_row=header_row_pandas + 1)
    else:
        # xls: xlrd的行号从0开始
        strikethrough_rows = _get_strikethrough_rows_xls(file_path, 0, header_row=header_row_pandas)

    if strikethrough_rows:
        logger.info(f"智能检测到 {len(strikethrough_rows)} 行带有删除线格式")

    return strikethrough_rows

class ExcelImportService:
    def __init__(self, db: Session):
        self.db = db

    def import_packing_list(self, file_path: str, user_id: int, ignore_strikethrough: bool = True) -> Dict[str, Any]:
        """
        导入装箱清单Excel文件

        Args:
            file_path: Excel文件路径
            user_id: 用户ID
            ignore_strikethrough: 是否忽略删除线行（默认True）
        """
        try:
            # 读取Excel文件
            df = pd.read_excel(file_path)

            # 如果需要忽略删除线，检测并过滤
            strikethrough_rows = set()
            if ignore_strikethrough:
                strikethrough_rows = get_strikethrough_rows(file_path)
                if strikethrough_rows:
                    original_count = len(df)
                    df = df.drop(index=list(strikethrough_rows), errors='ignore')
                    df = df.reset_index(drop=True)
                    logger.info(f"忽略删除线: 过滤前 {original_count} 行, 过滤后 {len(df)} 行, 过滤 {len(strikethrough_rows)} 行")
            
            # 数据验证
            # 添加分箱数量为必需列，因为系统只使用分箱数量作为物料数量
            required_columns = ['工厂', '制造令', '箱号', '组件图号', '零件图号', '品名规格', '分箱数量']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                return {
                    "success": False,
                    "message": f"缺少必要列: {', '.join(missing_columns)}"
                }
            
            # 获取制造令(工号) - 过滤掉空值
            all_orders = df['制造令'].unique()
            manufacturing_orders = [order for order in all_orders if pd.notna(order) and str(order).strip() != '' and str(order) != 'nan']

            # 检查是否有被跳过的行（空制造令）
            skipped_rows = df[df['制造令'].isna() | (df['制造令'].astype(str).str.strip() == '') | (df['制造令'].astype(str) == 'nan')]
            if len(skipped_rows) > 0:
                logger.warning(f"发现 {len(skipped_rows)} 行数据没有有效的制造令，将被跳过！")
                for idx, row in skipped_rows.head(5).iterrows():
                    logger.warning(f"  - 行{idx}: 制造令='{row.get('制造令')}', 箱号='{row.get('箱号')}', 品名规格='{row.get('品名规格')}'")

            logger.info(f"导入装箱清单: 总行数={len(df)}, 有效制造令={len(manufacturing_orders)}个, 跳过行数={len(skipped_rows)}")

            results = {
                "success": True,
                "projects_created": 0,
                "plans_created": 0,
                "materials_created": 0,
                "containers_created": 0,
                "assignments_created": 0,
                "unique_materials_count": 0,  # 唯一物料数
                "plan_ids": [],  # 收集创建的方案ID
                "details": [],
                "skipped_rows_no_order": len(skipped_rows),  # 无制造令被跳过的行数
                "total_rows": len(df)  # 总行数
            }

            for order in manufacturing_orders:
                project_result = self._process_manufacturing_order(df, order, user_id)
                results["projects_created"] += project_result.get("projects_created", 0)
                results["plans_created"] += project_result.get("plans_created", 0)
                results["materials_created"] += project_result.get("materials_created", 0)
                results["containers_created"] += project_result.get("containers_created", 0)
                results["assignments_created"] += project_result.get("assignments_created", 0)
                results["unique_materials_count"] += project_result.get("unique_materials_count", 0)
                if project_result.get("plan_id"):
                    results["plan_ids"].append(project_result["plan_id"])
                results["details"].append(project_result)
            
            # Don't commit here, let parent method handle commit
            return results
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"导入装箱清单失败: {str(e)}")
            return {
                "success": False,
                "message": f"导入失败: {str(e)}"
            }

    def _process_manufacturing_order(self, df: pd.DataFrame, order: str, user_id: int) -> Dict[str, Any]:
        """处理单个制造令的数据 - 优化版：批量处理减少数据库操作"""
        start_time = time.time()

        order_data = df[df['制造令'] == order]
        total_rows = len(order_data)
        logger.info(f"处理制造令 {order}: 共 {total_rows} 行数据")

        # 创建或获取项目
        project = self._get_or_create_project(order_data.iloc[0], order)

        # 创建装箱方案
        plan = self._create_packing_plan(project, f"{order}_方案1", user_id)

        # 辅助函数：安全获取箱号字符串
        def safe_container_code(value):
            if pd.isna(value) or str(value).strip() == '' or str(value) == 'nan':
                return None
            return str(value).strip()

        # 辅助函数：安全转换字符串
        def safe_str(value):
            return str(value) if pd.notna(value) and str(value).strip() != '' and str(value) != 'nan' else None

        # ========== 批量创建容器 ==========
        container_codes = order_data['箱号'].unique()
        valid_container_codes = [safe_container_code(c) for c in container_codes if safe_container_code(c)]

        # 一次性查询已存在的容器
        existing_containers = self.db.query(Container).filter(
            Container.container_code.in_(valid_container_codes),
            Container.plan_id == plan.id
        ).all()
        existing_container_codes = {c.container_code for c in existing_containers}
        containers = {c.container_code: c for c in existing_containers}

        # 批量创建新容器
        new_containers = []
        for code in valid_container_codes:
            if code not in existing_container_codes:
                container = Container(
                    plan_id=plan.id,
                    container_code=code,
                    container_name=f"箱子_{code}"
                )
                new_containers.append(container)
                containers[code] = container

        if new_containers:
            self.db.add_all(new_containers)
            self.db.flush()  # 一次flush获取所有ID

        logger.info(f"容器处理完成: 已存在={len(existing_container_codes)}, 新建={len(new_containers)}, 耗时={time.time()-start_time:.2f}s")

        # ========== 批量收集物料数据 ==========
        material_data_list = []  # 收集所有需要处理的物料数据
        unique_keys_to_check = set()  # 需要检查是否存在的唯一标识
        # 物料数量汇总（用于计算 total_quantity）
        # 使用 unique_key 作为唯一标识（零件图号+组件图号+备注组合，内部使用）
        material_quantity_sum = {}  # unique_key -> total quantity

        for idx, row in order_data.iterrows():
            part_drawing = safe_str(row.get('零件图号'))
            component_drawing = safe_str(row.get('组件图号'))
            description = safe_str(row.get('品名规格'))
            notes = safe_str(row.get('备注'))  # 备注也参与唯一性判断

            # 物料唯一性：零件图号 + 组件图号 + 品名规格 + 备注 组合（内部使用）
            # 例如1：10008017 在 Q5.022.0588 下，但备注不同（每件100x160 vs 每件245x300）应为两个物料
            # 例如2：同一零件图号的安装文件，品名规格分"电子版"和"纸质版"，应为两个物料
            if part_drawing or component_drawing:
                # 有零件图号或组件图号，组合作为唯一标识（品名规格和备注也参与）
                unique_key = f"{part_drawing or ''}|{component_drawing or ''}|{description or ''}|{notes or ''}"
            else:
                # 都没有，用品名规格+备注生成（保持与有图号物料一致，备注也参与唯一性）
                if description:
                    # 备注也参与唯一性计算，与有图号物料保持一致
                    key_content = f"{description}|{notes or ''}"
                    hash_suffix = hashlib.md5(key_content.encode('utf-8')).hexdigest()[:8]
                    unique_key = f"AUTO_{hash_suffix}"
                else:
                    continue  # 跳过无效行

            # material_code 只存储零件图号（显示用），不包含组件图号
            material_code = part_drawing or component_drawing or unique_key

            # 汇总物料数量（按唯一标识）
            qty = int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0
            if unique_key in material_quantity_sum:
                material_quantity_sum[unique_key] += qty
            else:
                material_quantity_sum[unique_key] = qty

            unique_keys_to_check.add(unique_key)
            material_data_list.append({
                'idx': idx,
                'row': row,
                'unique_key': unique_key,  # 内部唯一标识（用于查找和去重）
                'material_code': material_code,  # 显示用的编码（只是零件图号）
                'part_drawing': part_drawing,
                'component_drawing': component_drawing,
                'description': description,
                'notes': notes,  # 备注
                'container_code': safe_container_code(row['箱号'])
            })

        # 调试日志：显示物料唯一性识别结果
        logger.info(f"物料数据收集完成: 数据行={len(material_data_list)}, 唯一物料={len(unique_keys_to_check)}")
        if len(material_quantity_sum) <= 10:
            for key, qty in material_quantity_sum.items():
                logger.debug(f"  物料汇总: {key} -> 总数量={qty}")

        # ========== 一次性查询已存在的物料 ==========
        # 通过 part_drawing + component_drawing + notes + project_id 来确保物料唯一性
        existing_materials = {}
        if unique_keys_to_check:
            # 查询该项目下所有可能匹配的物料
            existing_material_objs = self.db.query(Material).filter(
                Material.project_id == project.id
            ).all()
            # 用 unique_key 格式作为字典键（part_drawing|component_drawing|description|notes）
            for m in existing_material_objs:
                if m.part_drawing or m.component_drawing:
                    # 包含品名规格和备注的唯一标识
                    key = f"{m.part_drawing or ''}|{m.component_drawing or ''}|{m.description or ''}|{m.notes or ''}"
                else:
                    key = m.material_code
                existing_materials[key] = m

        logger.info(f"物料预查询完成: 待处理={len(material_data_list)}, 项目已有物料={len(existing_materials)}, 耗时={time.time()-start_time:.2f}s")

        # ========== 批量创建新物料 / 更新已存在物料的total_quantity ==========
        new_materials = []
        updated_materials = []
        material_map = dict(existing_materials)  # 复制已存在的
        processed_unique_keys = set()  # 已处理的唯一标识

        for data in material_data_list:
            unique_key = data['unique_key']
            if unique_key in processed_unique_keys:
                continue  # 同一个唯一标识只处理一次
            processed_unique_keys.add(unique_key)

            # 使用汇总的数量作为 total_quantity
            total_qty = material_quantity_sum.get(unique_key, 0)

            if unique_key in material_map:
                # 物料已存在，更新 total_quantity
                existing_mat = material_map[unique_key]
                if existing_mat.total_quantity != total_qty:
                    existing_mat.total_quantity = total_qty
                    updated_materials.append(existing_mat)
                continue

            row = data['row']
            # material_code 存储唯一标识（用于数据库唯一性约束）
            # 如果有组件图号和零件图号，使用 | 分隔符组合
            # 前端显示时应使用 part_drawing 字段

            material = Material(
                material_code=unique_key,  # 唯一标识（用于数据库唯一性约束）
                part_drawing=data.get('part_drawing'),  # 零件图号
                component_drawing=data.get('component_drawing'),  # 组件图号
                part_sequence=safe_str(row.get('零件序号')),
                description=data.get('description'),  # 使用已解析的值
                english_description=safe_str(row.get('物料英文描述')),
                project_id=project.id,
                unit=safe_str(row.get('单位')),
                chinese_unit=safe_str(row.get('中文单位')),
                category=safe_str(row.get('部套')),
                factory=safe_str(row.get('工厂')),
                sap_reference=safe_str(row.get('参考箱号SAP')),
                dimensions=safe_str(row.get('尺寸')),
                specification=safe_str(row.get('规格')),
                notes=safe_str(row.get('备注')),
                total_quantity=total_qty,  # 使用汇总的数量
                weight=float(row.get('单重', 0)) if pd.notna(row.get('单重')) else None
            )
            new_materials.append(material)
            material_map[unique_key] = material

        if new_materials:
            self.db.add_all(new_materials)
            self.db.flush()  # 一次flush获取所有ID

        # 调试日志：显示物料唯一性处理详情
        logger.info(f"物料处理完成: 新建={len(new_materials)}, 更新={len(updated_materials)}, 已存在={len(existing_materials)}, 耗时={time.time()-start_time:.2f}s")
        if len(new_materials) <= 10:
            for m in new_materials:
                logger.debug(f"  新建物料: code={m.material_code}, part={m.part_drawing}, comp={m.component_drawing}, qty={m.total_quantity}")
        if len(updated_materials) <= 10:
            for m in updated_materials:
                logger.debug(f"  更新物料: code={m.material_code}, qty={m.total_quantity}")

        # ========== 批量创建分配记录 ==========
        new_assignments = []
        skipped_no_material = 0
        skipped_no_container = 0

        for data in material_data_list:
            # 使用 unique_key 查找物料
            material = material_map.get(data['unique_key'])
            if not material:
                skipped_no_material += 1
                continue

            container = containers.get(data['container_code'])
            if not container:
                skipped_no_container += 1
                continue

            row = data['row']
            assignment = MaterialAssignment(
                plan_id=plan.id,
                container_id=container.id,
                material_id=material.id,
                sequence_number=int(row.get('序号', 0)) if pd.notna(row.get('序号')) else 0,
                planned_quantity=int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0,
                packed_quantity=int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0,
                actually_packed=0,
                small_box_quantity=int(row.get('小箱数量', 0)) if pd.notna(row.get('小箱数量')) else 0,
                category_type=str(row.get('类别(0正常2直发)', '')),
                source=str(row.get('来源', '')),
                sap_reference_box=str(row.get('参考箱号SAP', '')),
                list_version_notes=str(row.get('清单版本备注', '')),
                status=AssignmentStatus.ACTIVE,
                assigned_by=user_id,
                notes=str(row.get('备注', ''))
            )
            new_assignments.append(assignment)

        if new_assignments:
            self.db.add_all(new_assignments)
            self.db.flush()  # 一次flush

        total_time = time.time() - start_time
        # 统计唯一物料数（新创建 + 已存在但被引用）
        unique_materials_count = len(material_map)  # material_map包含所有被引用的物料

        logger.info(f"制造令 {order} 导入完成: 总行数={total_rows}, 唯一物料={unique_materials_count}, 新建物料={len(new_materials)}, "
                   f"分配={len(new_assignments)}, 跳过(无物料)={skipped_no_material}, 跳过(无容器)={skipped_no_container}, "
                   f"总耗时={total_time:.2f}s")

        return {
            "order": order,
            "plan_id": plan.id,
            "projects_created": 1,
            "plans_created": 1,
            "materials_created": len(new_materials),
            "unique_materials_count": unique_materials_count,  # 唯一物料数（用于与预览对比）
            "containers_created": len(new_containers),
            "assignments_created": len(new_assignments),
            "skipped_no_material": skipped_no_material,
            "skipped_no_container": skipped_no_container
        }

    def _get_or_create_project(self, row: pd.Series, order: str) -> Project:
        """获取或创建项目"""
        existing_project = self.db.query(Project).filter(Project.project_code == order).first()
        if existing_project:
            return existing_project
        
        project = Project(
            project_code=order,
            project_name=f"项目_{order}",
            factory=str(row.get('工厂', '')),
            status="active"
        )
        self.db.add(project)
        self.db.flush()
        return project

    def _create_packing_plan(self, project: Project, plan_name: str, user_id: int) -> PackingPlan:
        """创建装箱方案 - Excel导入时自动发布为v00版"""
        plan_code = f"{project.project_code}_{int(time.time())}"

        # 创建装箱方案，直接设为已发布状态
        plan = PackingPlan(
            project_id=project.id,
            plan_code=plan_code,
            plan_name=plan_name,
            version="00",
            status=PlanStatus.PUBLISHED,  # Excel导入直接发布
            published_at=datetime.now(),  # 设置发布时间
            created_by=user_id
        )
        self.db.add(plan)
        self.db.flush()

        # 创建版本记录，标记为已发布，备注"首次发布"
        version_record = PackingPlanVersion(
            plan_id=plan.id,
            version="00",
            status=VersionStatus.PUBLISHED,
            upgrade_remark="首次发布",
            created_by=user_id
        )
        self.db.add(version_record)
        self.db.flush()

        logger.info(f"创建装箱方案并自动发布: plan_id={plan.id}, version=00, remark=首次发布")

        return plan

    def _create_container(self, plan: PackingPlan, container_code: str) -> Container:
        """创建容器"""
        # 检查同一方案下是否已存在相同编码的容器
        existing_container = self.db.query(Container).filter(
            Container.container_code == container_code,
            Container.plan_id == plan.id  # 必须同时检查方案ID
        ).first()
        if existing_container:
            return existing_container
            
        container = Container(
            plan_id=plan.id,
            container_code=container_code,
            container_name=f"箱子_{container_code}"
        )
        self.db.add(container)
        self.db.flush()
        return container

    def _get_or_create_material(self, row: pd.Series, project_id: int = None) -> Material:
        """获取或创建物料"""
        # 辅助函数：安全转换字符串，空值保持为None
        def safe_str(value):
            return str(value) if pd.notna(value) and str(value).strip() != '' and str(value) != 'nan' else None

        # 使用零件图号作为物料编码
        material_code = safe_str(row.get('零件图号'))
        if not material_code:
            # 如果没有零件图号，使用组件图号
            material_code = safe_str(row.get('组件图号'))

        description = safe_str(row.get('品名规格'))

        # 如果没有物料编码但有品名规格，使用品名规格生成编码
        if not material_code:
            if description:
                # 使用品名规格的哈希作为唯一编码
                hash_suffix = hashlib.md5(description.encode('utf-8')).hexdigest()[:8]
                material_code = f"AUTO_{hash_suffix}"
            else:
                # 既没有物料编码也没有品名规格，跳过并记录
                logger.debug(f"跳过物料: 零件图号='{row.get('零件图号')}', 组件图号='{row.get('组件图号')}', 品名规格='{row.get('品名规格')}'")
                return None

        # 检查物料是否已存在
        existing_material = self.db.query(Material).filter(
            Material.material_code == material_code
        ).first()
        if existing_material:
            return existing_material

        material = Material(
            material_code=material_code,
            part_drawing=safe_str(row.get('零件图号')),
            component_drawing=safe_str(row.get('组件图号')),
            part_sequence=safe_str(row.get('零件序号')),
            description=safe_str(row.get('品名规格')),
            english_description=safe_str(row.get('物料英文描述')),
            project_id=project_id,
            unit=safe_str(row.get('单位')),
            chinese_unit=safe_str(row.get('中文单位')),
            category=safe_str(row.get('部套')),
            factory=safe_str(row.get('工厂')),
            sap_reference=safe_str(row.get('参考箱号SAP')),
            dimensions=safe_str(row.get('尺寸')),
            specification=safe_str(row.get('规格')),
            notes=safe_str(row.get('备注')),
            # 使用分箱数量作为物料总数量，不读取数量列
            total_quantity=int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0,
            weight=float(row.get('单重', 0)) if pd.notna(row.get('单重')) else None
        )
        self.db.add(material)
        self.db.flush()
        return material

    def _create_material_assignment(self, plan: PackingPlan, container: Container, 
                                  material: Material, row: pd.Series, user_id: int) -> MaterialAssignment:
        """创建物料分配"""
        assignment = MaterialAssignment(
            plan_id=plan.id,
            container_id=container.id,
            material_id=material.id,
            sequence_number=int(row.get('序号', 0)) if pd.notna(row.get('序号')) else 0,
            # 只使用分箱数量作为物料数量，忽略数量和已装箱数量列
            planned_quantity=int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0,
            packed_quantity=int(row.get('分箱数量', 0)) if pd.notna(row.get('分箱数量')) else 0,
            actually_packed=0,  # 导入时已装箱数量设为0
            small_box_quantity=int(row.get('小箱数量', 0)) if pd.notna(row.get('小箱数量')) else 0,
            category_type=str(row.get('类别(0正常2直发)', '')),
            source=str(row.get('来源', '')),
            sap_reference_box=str(row.get('参考箱号SAP', '')),
            list_version_notes=str(row.get('清单版本备注', '')),
            status=AssignmentStatus.ACTIVE,
            assigned_by=user_id,
            notes=str(row.get('备注', ''))
        )
        self.db.add(assignment)
        self.db.flush()
        return assignment

    def import_container_list(self, file_path: str, plan_ids: List[int] = None, ignore_strikethrough: bool = True) -> Dict[str, Any]:
        """
        导入箱件清单Excel文件，更新容器属性

        Args:
            file_path: 箱件清单Excel文件路径
            plan_ids: 可选的方案ID列表，如果提供则只更新这些方案中的容器
            ignore_strikethrough: 是否忽略删除线行（默认True）
        """
        try:
            # 智能检测标题行：先读取查看列名是否有效
            df = pd.read_excel(file_path)
            original_columns = list(df.columns)
            logger.info(f"箱件清单Excel初始列名: {original_columns}")

            # 检查是否大部分列名为Unnamed，说明第一行是标题行
            unnamed_count = sum(1 for col in original_columns if str(col).startswith('Unnamed'))
            expected_headers = ['序号', '批次', '箱号', '箱名称', '箱件名称', '装箱图图号']
            has_expected_header = any(col in original_columns for col in expected_headers)

            header_row_index = None  # 用于跟踪实际的标题行位置

            if unnamed_count > len(original_columns) / 2 and not has_expected_header:
                # 大部分列是Unnamed且没有期望的列名，说明第一行是标题行
                logger.info("箱件清单导入 - 检测到标题行，尝试查找实际列名行...")

                # 读取不带header来查看前几行
                df_raw = pd.read_excel(file_path, header=None)

                # 查找包含'箱号'或其他期望列名的行作为header
                for i in range(min(10, len(df_raw))):
                    row_values = [str(v) for v in df_raw.iloc[i].tolist()]
                    if any(expected in row_values for expected in expected_headers):
                        header_row_index = i
                        logger.info(f"箱件清单导入 - 在第{i+1}行找到列名: {row_values[:8]}")
                        break

                if header_row_index is not None:
                    # 使用找到的行作为header重新读取
                    df = pd.read_excel(file_path, header=header_row_index)
                    original_columns = list(df.columns)
                    logger.info(f"箱件清单导入 - 重新读取后的列名: {original_columns}")
                else:
                    logger.warning("箱件清单导入 - 未找到有效的列名行")

            logger.info(f"箱件清单Excel最终列名: {original_columns}")

            # 如果需要忽略删除线，检测并过滤
            if ignore_strikethrough:
                strikethrough_rows = get_strikethrough_rows_smart(file_path)
                if strikethrough_rows:
                    original_count = len(df)
                    df = df.drop(index=list(strikethrough_rows), errors='ignore')
                    df = df.reset_index(drop=True)
                    logger.info(f"箱件清单忽略删除线: 过滤前 {original_count} 行, 过滤后 {len(df)} 行, 过滤 {len(strikethrough_rows)} 行")

            # 辅助函数：安全转换字符串，空值保持为None
            def safe_str(value):
                if pd.isna(value) or str(value).strip() == '' or str(value) == 'nan':
                    return None
                return str(value).strip()

            # 辅助函数：安全转换数字
            def safe_float(value):
                if pd.isna(value) or str(value) == 'nan':
                    return None
                try:
                    return float(value)
                except (ValueError, TypeError):
                    return None

            def safe_int(value):
                if pd.isna(value) or str(value) == 'nan':
                    return None
                try:
                    return int(float(value))  # 先转float再转int，处理1.0这种情况
                except (ValueError, TypeError):
                    return None

            # 标准化列名：去除空格，统一全角/半角括号
            def normalize_column_name(name):
                if not isinstance(name, str):
                    return str(name)
                name = name.strip()
                name = name.replace('（', '(').replace('）', ')')
                return name

            # 创建列名映射
            column_mapping = {normalize_column_name(col): col for col in df.columns}
            logger.info(f"箱件清单导入 - 标准化列名映射: {column_mapping}")

            # 智能获取列值的辅助函数
            def get_column_value(row, *possible_names):
                for name in possible_names:
                    if name in row.index:
                        return row.get(name)
                    normalized = normalize_column_name(name)
                    if normalized in column_mapping:
                        return row.get(column_mapping[normalized])
                return None

            updated_count = 0
            not_found_count = 0
            update_details = []

            # ========== 优化：批量预取容器 ==========
            start_time = time.time()

            # 先收集所有需要查找的箱号
            container_codes_to_find = []
            container_data_map = {}  # 箱号 -> 行数据

            for index, row in df.iterrows():
                container_code = safe_str(get_column_value(row, '箱号'))
                if container_code:
                    container_codes_to_find.append(container_code)
                    container_data_map[container_code] = row

            logger.info(f"箱件清单导入 - 需要更新 {len(container_codes_to_find)} 个容器")

            # 一次性查询所有匹配的容器
            if container_codes_to_find:
                query = self.db.query(Container).filter(
                    Container.container_code.in_(container_codes_to_find)
                )
                if plan_ids:
                    query = query.filter(Container.plan_id.in_(plan_ids))

                all_containers = query.all()
                # 按箱号分组，每个箱号取最新的容器（ID最大）
                containers_by_code = {}
                for c in all_containers:
                    if c.container_code not in containers_by_code or c.id > containers_by_code[c.container_code].id:
                        containers_by_code[c.container_code] = c

                logger.info(f"箱件清单导入 - 预取到 {len(containers_by_code)} 个容器, 耗时={time.time()-start_time:.2f}s")

                # 批量更新容器
                for container_code, row in container_data_map.items():
                    container = containers_by_code.get(container_code)

                    if container:
                        # 更新前记录原值
                        old_values = {
                            'container_name': container.container_name,
                            'packaging_supplier': container.packaging_supplier,
                            'packaging_method': container.packaging_method
                        }

                        # 更新容器属性（使用智能列名匹配）
                        container.sequence_number = safe_int(get_column_value(row, '序号'))
                        container.batch_number = safe_str(get_column_value(row, '批次'))
                        container.container_name = safe_str(get_column_value(row, '箱名称', '箱件名称'))
                        container.packing_drawing = safe_str(get_column_value(row, '装箱图图号'))
                        container.packaging_supplier = safe_str(get_column_value(row, '包装供方'))
                        container.packaging_method = safe_str(get_column_value(row, '包装方式'))
                        container.length = safe_float(get_column_value(row, '长(cm)', '长（cm）', '长'))
                        container.width = safe_float(get_column_value(row, '宽(cm)', '宽（cm）', '宽'))
                        container.height = safe_float(get_column_value(row, '高(cm)', '高（cm）', '高'))
                        # 根据Excel列名设置尺寸单位 - Excel中是cm
                        container.dimension_unit = 'cm'
                        container.net_weight = safe_float(get_column_value(row, '净重(kg)', '净重（kg）', '净重'))
                        container.gross_weight = safe_float(get_column_value(row, '毛重(kg)', '毛重（kg）', '毛重'))
                        container.notes = safe_str(get_column_value(row, '备注'))

                        # 记录更新详情
                        new_values = {
                            'container_name': container.container_name,
                            'packaging_supplier': container.packaging_supplier,
                            'packaging_method': container.packaging_method
                        }

                        update_details.append({
                            'container_code': container_code,
                            'old_values': old_values,
                            'new_values': new_values
                        })

                        updated_count += 1
                    else:
                        not_found_count += 1

                # 一次性flush所有更新
                self.db.flush()

            logger.info(f"箱件清单导入完成: 更新{updated_count}个，未找到{not_found_count}个, 总耗时={time.time()-start_time:.2f}s")
            
            return {
                "success": True,
                "updated_count": updated_count,
                "not_found_count": not_found_count,
                "update_details": update_details,
                "message": f"更新了{updated_count}个容器，{not_found_count}个容器未找到"
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"导入箱件清单失败: {str(e)}")
            return {
                "success": False,
                "message": f"导入失败: {str(e)}"
            }

    def import_packing_plan(self, packing_list_file_path: str, container_list_file_path: str = None, user_id: int = None, ignore_strikethrough: bool = True) -> Dict[str, Any]:
        """
        导入装箱方案 - 支持装箱清单和箱件清单两个文件

        Args:
            packing_list_file_path: 装箱清单Excel文件路径
            container_list_file_path: 箱件清单Excel文件路径（可选）
            user_id: 用户ID
            ignore_strikethrough: 是否忽略删除线行（默认True）

        Returns:
            导入结果字典
        """
        try:
            # 首先导入装箱清单（必须）
            packing_result = self.import_packing_list(packing_list_file_path, user_id, ignore_strikethrough=ignore_strikethrough)

            if not packing_result.get("success"):
                return packing_result

            # 如果提供了箱件清单文件，则导入箱件清单
            container_result = None
            if container_list_file_path:
                # 获取刚才导入创建的方案ID列表
                plan_ids = packing_result.get("plan_ids", [])
                # 确保在同一个事务中更新容器信息，传入plan_ids以精确匹配容器
                container_result = self.import_container_list(container_list_file_path, plan_ids, ignore_strikethrough=ignore_strikethrough)

                # 如果容器更新失败，不影响整体导入结果，但记录警告
                if not container_result.get("success"):
                    logger.warning(f"容器信息更新失败: {container_result.get('message')}")
            
            # 汇总结果
            total_material_count = packing_result.get("materials_created", 0)
            total_container_count = packing_result.get("containers_created", 0)
            total_assignments_count = packing_result.get("assignments_created", 0)
            total_unique_materials = packing_result.get("unique_materials_count", 0)
            container_updated_count = 0

            if container_result and container_result.get("success"):
                container_updated_count = container_result.get("updated_count", 0)

            success_message = f"装箱方案导入成功"
            if total_unique_materials > 0:
                success_message += f"，唯一物料 {total_unique_materials} 种"
            if total_assignments_count > 0:
                success_message += f"，分配记录 {total_assignments_count} 条"
            if total_container_count > 0:
                success_message += f"，创建容器 {total_container_count} 个"
            if container_updated_count > 0:
                success_message += f"，更新容器属性 {container_updated_count} 个"

            # 提交事务
            self.db.commit()

            return {
                "success": True,
                "message": success_message,
                "success_count": total_material_count + total_container_count,
                "material_count": total_material_count,  # 新创建的物料数（可能小于唯一物料数，因为有些物料已存在）
                "unique_materials": total_unique_materials,  # 唯一物料总数（用于与预览对比）
                "assignments_created": total_assignments_count,  # 分配记录数（用于与预览的物料行数对比）
                "container_count": total_container_count,
                "container_updated_count": container_updated_count,
                "projects_created": packing_result.get("projects_created", 0),
                "plans_created": packing_result.get("plans_created", 0),
                "packing_list_result": packing_result,
                "container_list_result": container_result
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"导入装箱方案失败: {str(e)}")
            return {
                "success": False,
                "message": f"导入装箱方案失败: {str(e)}"
            }

    def preview_packing_plan(self, packing_list_file_path: str, container_list_file_path: str = None, ignore_strikethrough: bool = True) -> Dict[str, Any]:
        """
        预览装箱方案 - 解析Excel文件但不提交到数据库

        Args:
            packing_list_file_path: 装箱清单Excel文件路径
            container_list_file_path: 箱件清单Excel文件路径（可选）
            ignore_strikethrough: 是否忽略删除线行（默认True）

        Returns:
            预览数据字典，包含箱件信息和每个箱内的物料统计
        """
        try:
            preview_data = {
                "success": True,
                "containers": [],  # 箱件信息列表
                "materials_summary": [],  # 每个箱内物料数量汇总
                "total_containers": 0,
                "total_materials": 0,
                "projects": [],  # 涉及的项目
                "strikethrough_filtered": 0  # 被过滤的删除线行数
            }

            # 辅助函数：安全转换字符串
            def safe_str(value):
                if pd.isna(value) or str(value).strip() == '' or str(value) == 'nan':
                    return None
                return str(value).strip()

            def safe_float(value):
                if pd.isna(value) or str(value) == 'nan':
                    return None
                try:
                    return float(value)
                except (ValueError, TypeError):
                    return None

            def safe_int(value):
                if pd.isna(value) or str(value) == 'nan':
                    return None
                try:
                    return int(float(value))
                except (ValueError, TypeError):
                    return None

            # 1. 解析装箱清单（必须）
            packing_df = pd.read_excel(packing_list_file_path)
            logger.info(f"装箱清单预览 - 列名: {list(packing_df.columns)}")
            logger.info(f"装箱清单预览 - Excel总行数: {len(packing_df)}")

            # 如果需要忽略删除线，检测并过滤
            packing_strikethrough_count = 0
            if ignore_strikethrough:
                strikethrough_rows = get_strikethrough_rows(packing_list_file_path)
                if strikethrough_rows:
                    packing_strikethrough_count = len(strikethrough_rows)
                    packing_df = packing_df.drop(index=list(strikethrough_rows), errors='ignore')
                    packing_df = packing_df.reset_index(drop=True)
                    logger.info(f"装箱清单预览 - 忽略删除线: 过滤 {packing_strikethrough_count} 行")

            # 验证必需列
            required_columns = ['工厂', '制造令', '箱号', '组件图号', '零件图号', '品名规格', '分箱数量']
            missing_columns = [col for col in required_columns if col not in packing_df.columns]
            if missing_columns:
                return {
                    "success": False,
                    "message": f"装箱清单缺少必要列: {', '.join(missing_columns)}"
                }

            # 获取制造令（项目）列表
            projects = packing_df['制造令'].unique()
            preview_data["projects"] = [safe_str(p) for p in projects if safe_str(p)]

            # 检查没有制造令的行数（这些行导入时会被跳过）
            rows_without_order = packing_df[packing_df['制造令'].isna() | (packing_df['制造令'].astype(str).str.strip() == '') | (packing_df['制造令'].astype(str) == 'nan')]
            preview_data["skipped_rows_no_order"] = len(rows_without_order)
            if len(rows_without_order) > 0:
                logger.warning(f"预览警告: {len(rows_without_order)} 行数据没有有效的制造令，导入时将被跳过！")

            # 过滤出有效制造令的数据（与导入逻辑保持一致）
            valid_packing_df = packing_df[~(packing_df['制造令'].isna() | (packing_df['制造令'].astype(str).str.strip() == '') | (packing_df['制造令'].astype(str) == 'nan'))]
            logger.info(f"装箱清单预览 - 有效数据行数: {len(valid_packing_df)} (过滤掉 {len(rows_without_order)} 行无制造令数据)")

            # 按箱号分组统计物料（只统计有效制造令的数据）
            container_codes = valid_packing_df['箱号'].unique()
            materials_by_container = {}

            # 用于统计唯一物料（组件图号+零件图号+备注 组合作为唯一标识）
            unique_materials_set = set()
            unique_materials_list = []  # 详细的唯一物料列表（用于前端显示）
            unique_materials_map = {}  # 用于去重：unique_key -> material_info
            total_assignment_rows = 0  # 总分配行数（物料行数）

            for container_code in container_codes:
                container_code_str = safe_str(container_code)
                if not container_code_str:
                    continue

                container_data = valid_packing_df[valid_packing_df['箱号'] == container_code]
                materials_list = []
                total_qty = 0
                skipped_rows = 0  # 跳过的行数

                for _, row in container_data.iterrows():
                    part_drawing = safe_str(row.get('零件图号'))
                    component_drawing = safe_str(row.get('组件图号'))
                    description = safe_str(row.get('品名规格'))
                    notes = safe_str(row.get('备注'))  # 备注也参与唯一性判断
                    quantity = safe_int(row.get('分箱数量')) or 0

                    # 物料唯一性：组件图号 + 零件图号 + 品名规格 + 备注 组合
                    # 与导入逻辑保持一致，品名规格也参与唯一性判断
                    if part_drawing or component_drawing:
                        # 有零件图号或组件图号，组合作为唯一标识（包含品名规格和备注）
                        material_unique_key = f"{part_drawing or ''}|{component_drawing or ''}|{description or ''}|{notes or ''}"
                    else:
                        material_unique_key = None

                    # 与导入逻辑一致：必须有品名规格或物料编码
                    if description or material_unique_key:
                        materials_list.append({
                            "material_code": part_drawing or component_drawing or "",  # 显示用的编码
                            "part_drawing": part_drawing,
                            "component_drawing": component_drawing,
                            "description": description,
                            "notes": notes,  # 备注
                            "quantity": quantity
                        })
                        total_qty += quantity
                        total_assignment_rows += 1

                        # 统计唯一物料（包含备注）
                        if material_unique_key:
                            unique_materials_set.add(material_unique_key)
                            # 收集唯一物料详细信息（用于前端显示）
                            if material_unique_key not in unique_materials_map:
                                unique_materials_map[material_unique_key] = {
                                    "part_drawing": part_drawing or "",
                                    "component_drawing": component_drawing or "",
                                    "description": description or "",
                                    "notes": notes or "",
                                    "total_quantity": quantity
                                }
                            else:
                                # 累加数量
                                unique_materials_map[material_unique_key]["total_quantity"] += quantity
                        elif description:
                            # 如果没有图号但有品名规格，用品名规格+备注的hash作为标识
                            # 备注也参与唯一性计算，与有图号物料保持一致
                            key_content = f"{description}|{notes or ''}"
                            hash_suffix = hashlib.md5(key_content.encode('utf-8')).hexdigest()[:8]
                            auto_key = f"AUTO_{hash_suffix}"
                            unique_materials_set.add(auto_key)
                            # 也添加到详细列表（修复：之前漏掉了这部分）
                            if auto_key not in unique_materials_map:
                                unique_materials_map[auto_key] = {
                                    "part_drawing": "",
                                    "component_drawing": "",
                                    "description": description or "",
                                    "notes": notes or "",
                                    "total_quantity": quantity
                                }
                            else:
                                unique_materials_map[auto_key]["total_quantity"] += quantity
                    else:
                        skipped_rows += 1

                # 调试：如果箱号有数据行但没有物料，输出详细信息
                if len(container_data) > 0 and len(materials_list) == 0:
                    logger.warning(f"箱号 {container_code_str} 有 {len(container_data)} 行数据但没有有效物料!")
                    for idx, row in container_data.head(3).iterrows():
                        logger.warning(f"  - 行{idx}: 零件图号='{row.get('零件图号')}', 组件图号='{row.get('组件图号')}', 品名规格='{row.get('品名规格')}'")

                materials_by_container[container_code_str] = {
                    "materials": materials_list,
                    "material_count": len(materials_list),
                    "total_quantity": total_qty
                }

            # 统计结果
            preview_data["total_materials"] = total_assignment_rows  # 物料行数（分配记录数）
            preview_data["unique_materials"] = len(unique_materials_set)  # 唯一物料数
            preview_data["unique_materials_list"] = list(unique_materials_map.values())  # 唯一物料详细列表（用于前端查看）
            preview_data["excel_row_count"] = len(packing_df)  # Excel原始行数
            preview_data["valid_row_count"] = len(valid_packing_df)  # 有效数据行数

            logger.info(f"装箱清单预览 - 统计完成: Excel行数={len(packing_df)}, 有效行数={len(valid_packing_df)}, "
                       f"箱件数={len(materials_by_container)}, 物料行数={total_assignment_rows}, 唯一物料数={len(unique_materials_set)}")

            # 2. 解析箱件清单（可选）
            container_info_map = {}
            container_list_box_codes = []  # 用于调试
            if container_list_file_path:
                try:
                    # 智能检测标题行：先读取查看列名是否有效
                    container_df = pd.read_excel(container_list_file_path)
                    original_columns = list(container_df.columns)
                    logger.info(f"箱件清单预览 - 初始列名: {original_columns}")

                    # 检查是否大部分列名为Unnamed，说明第一行是标题行
                    unnamed_count = sum(1 for col in original_columns if str(col).startswith('Unnamed'))
                    expected_headers = ['序号', '批次', '箱号', '箱名称', '箱件名称', '装箱图图号']
                    has_expected_header = any(col in original_columns for col in expected_headers)

                    if unnamed_count > len(original_columns) / 2 and not has_expected_header:
                        # 大部分列是Unnamed且没有期望的列名，说明第一行是标题行
                        # 在第一行数据中查找实际的列名行
                        logger.info("箱件清单预览 - 检测到标题行，尝试查找实际列名行...")

                        # 读取不带header来查看前几行
                        df_raw = pd.read_excel(container_list_file_path, header=None)
                        header_row = None

                        # 查找包含'箱号'或其他期望列名的行作为header
                        for i in range(min(10, len(df_raw))):
                            row_values = [str(v) for v in df_raw.iloc[i].tolist()]
                            if any(expected in row_values for expected in expected_headers):
                                header_row = i
                                logger.info(f"箱件清单预览 - 在第{i+1}行找到列名: {row_values[:8]}")
                                break

                        if header_row is not None:
                            # 使用找到的行作为header重新读取
                            container_df = pd.read_excel(container_list_file_path, header=header_row)
                            original_columns = list(container_df.columns)
                            logger.info(f"箱件清单预览 - 重新读取后的列名: {original_columns}")
                        else:
                            logger.warning("箱件清单预览 - 未找到有效的列名行")

                    logger.info(f"箱件清单预览 - 最终列名: {original_columns}")
                    logger.info(f"箱件清单预览 - 数据行数: {len(container_df)}")

                    # 如果需要忽略删除线，检测并过滤
                    container_strikethrough_count = 0
                    if ignore_strikethrough:
                        container_strikethrough_rows = get_strikethrough_rows_smart(container_list_file_path)
                        if container_strikethrough_rows:
                            container_strikethrough_count = len(container_strikethrough_rows)
                            container_df = container_df.drop(index=list(container_strikethrough_rows), errors='ignore')
                            container_df = container_df.reset_index(drop=True)
                            logger.info(f"箱件清单预览 - 忽略删除线: 过滤 {container_strikethrough_count} 行")
                            packing_strikethrough_count += container_strikethrough_count

                    # 标准化列名：去除空格，统一全角/半角括号
                    def normalize_column_name(name):
                        if not isinstance(name, str):
                            return str(name)
                        # 去除首尾空格
                        name = name.strip()
                        # 全角括号转半角
                        name = name.replace('（', '(').replace('）', ')')
                        return name

                    # 创建列名映射
                    column_mapping = {normalize_column_name(col): col for col in container_df.columns}
                    logger.info(f"箱件清单预览 - 标准化列名映射: {column_mapping}")

                    # 查找箱号列 - 尝试多种可能的列名
                    box_code_column = None
                    possible_box_code_names = ['箱号', '箱件号', '箱子号', '容器编号', '编号']
                    for name in possible_box_code_names:
                        if name in container_df.columns:
                            box_code_column = name
                            break
                        normalized = normalize_column_name(name)
                        if normalized in column_mapping:
                            box_code_column = column_mapping[normalized]
                            break

                    if box_code_column:
                        logger.info(f"箱件清单预览 - 找到箱号列: '{box_code_column}'")
                    else:
                        logger.warning(f"箱件清单预览 - 未找到箱号列! 尝试过的列名: {possible_box_code_names}")
                        logger.warning(f"箱件清单预览 - Excel实际列名: {original_columns}")

                    # 智能获取列值的辅助函数
                    def get_column_value(row, *possible_names):
                        for name in possible_names:
                            # 先尝试直接获取
                            if name in row.index:
                                return row.get(name)
                            # 再尝试标准化后的名称
                            normalized = normalize_column_name(name)
                            if normalized in column_mapping:
                                return row.get(column_mapping[normalized])
                        return None

                    for idx, row in container_df.iterrows():
                        container_code = safe_str(get_column_value(row, '箱号', '箱件号', '箱子号', '容器编号', '编号'))

                        # 调试：显示前3行的箱号读取情况
                        if idx < 3:
                            raw_value = row.get('箱号') if '箱号' in row.index else f"列不存在(实际列: {list(row.index)[:5]}...)"
                            logger.info(f"箱件清单预览 - 第{idx+1}行箱号: raw='{raw_value}', parsed='{container_code}'")

                        if not container_code:
                            continue

                        container_list_box_codes.append(container_code)

                        container_info_map[container_code] = {
                            "sequence_number": safe_int(get_column_value(row, '序号')),
                            "batch_number": safe_str(get_column_value(row, '批次')),
                            "container_name": safe_str(get_column_value(row, '箱名称', '箱件名称')),
                            "packing_drawing": safe_str(get_column_value(row, '装箱图图号')),
                            "packaging_supplier": safe_str(get_column_value(row, '包装供方')),
                            "packaging_method": safe_str(get_column_value(row, '包装方式')),
                            "length": safe_float(get_column_value(row, '长(cm)', '长（cm）', '长')),
                            "width": safe_float(get_column_value(row, '宽(cm)', '宽（cm）', '宽')),
                            "height": safe_float(get_column_value(row, '高(cm)', '高（cm）', '高')),
                            "dimension_unit": "cm",  # Excel中尺寸单位是cm
                            "net_weight": safe_float(get_column_value(row, '净重(kg)', '净重（kg）', '净重')),
                            "gross_weight": safe_float(get_column_value(row, '毛重(kg)', '毛重（kg）', '毛重')),
                            "notes": safe_str(get_column_value(row, '备注'))
                        }

                    logger.info(f"箱件清单预览 - 解析到 {len(container_info_map)} 个容器")
                    logger.info(f"箱件清单预览 - 箱号列表(前10个): {container_list_box_codes[:10]}")

                except Exception as e:
                    logger.warning(f"箱件清单预览失败: {str(e)}")
                    import traceback
                    logger.warning(f"详细错误: {traceback.format_exc()}")

            # 调试信息：检查箱号匹配情况
            packing_list_box_codes = list(materials_by_container.keys())
            container_list_keys = list(container_info_map.keys())
            matched_codes = set(packing_list_box_codes) & set(container_list_keys)
            unmatched_packing = set(packing_list_box_codes) - set(container_list_keys)
            unmatched_container = set(container_list_keys) - set(packing_list_box_codes)

            logger.info(f"箱号匹配情况: 装箱清单={len(packing_list_box_codes)}个, 箱件清单={len(container_list_keys)}个, 匹配={len(matched_codes)}个")
            logger.info(f"装箱清单所有箱号: {packing_list_box_codes}")
            logger.info(f"箱件清单所有箱号: {container_list_keys}")
            if unmatched_packing:
                # 显示未匹配箱号的详细信息，帮助排查问题
                logger.warning(f"装箱清单中未匹配的箱号({len(unmatched_packing)}个): {list(unmatched_packing)}")
            if unmatched_container:
                logger.warning(f"箱件清单中未匹配的箱号({len(unmatched_container)}个): {list(unmatched_container)}")

            # 将调试信息添加到预览结果
            preview_data["debug_info"] = {
                "packing_list_box_codes": packing_list_box_codes,  # 装箱清单所有箱号
                "container_list_box_codes": container_list_keys,  # 箱件清单所有箱号
                "matched_count": len(matched_codes),
                "unmatched_packing_count": len(unmatched_packing),
                "unmatched_container_count": len(unmatched_container),
                "unmatched_packing_codes": list(unmatched_packing),  # 装箱清单中未匹配的箱号
                "unmatched_container_codes": list(unmatched_container)  # 箱件清单中未匹配的箱号
            }

            # 3. 合并箱件信息和物料统计
            for container_code in materials_by_container.keys():
                container_info = container_info_map.get(container_code, {})
                material_summary = materials_by_container[container_code]

                preview_data["containers"].append({
                    "container_code": container_code,
                    "container_name": container_info.get("container_name"),
                    "sequence_number": container_info.get("sequence_number"),
                    "batch_number": container_info.get("batch_number"),
                    "packing_drawing": container_info.get("packing_drawing"),
                    "packaging_supplier": container_info.get("packaging_supplier"),
                    "packaging_method": container_info.get("packaging_method"),
                    "length": container_info.get("length"),
                    "width": container_info.get("width"),
                    "height": container_info.get("height"),
                    "dimension_unit": container_info.get("dimension_unit", "cm"),  # 尺寸单位
                    "net_weight": container_info.get("net_weight"),
                    "gross_weight": container_info.get("gross_weight"),
                    "notes": container_info.get("notes"),
                    "material_count": material_summary["material_count"],
                    "total_quantity": material_summary["total_quantity"],
                    "materials": material_summary["materials"]
                })

            # 不排序，保持Excel原始顺序
            # 用户可以在导入后根据设置的规则自行调整顺序
            preview_data["total_containers"] = len(preview_data["containers"])
            preview_data["strikethrough_filtered"] = packing_strikethrough_count

            return preview_data

        except Exception as e:
            logger.error(f"预览装箱方案失败: {str(e)}")
            return {
                "success": False,
                "message": f"预览失败: {str(e)}"
            }

    def detect_projects_from_excel(self, file_path: str) -> Dict[str, Any]:
        """
        检测Excel文件中的项目信息，返回待创建的项目列表
        """
        try:
            # 读取Excel文件
            df = pd.read_excel(file_path)
            
            # 数据验证
            if '制造令' not in df.columns:
                return {
                    "success": False,
                    "message": "Excel文件中缺少'制造令'列"
                }
            
            # 获取制造令(工号)
            manufacturing_orders = df['制造令'].unique()
            detected_projects = []
            
            for order in manufacturing_orders:
                if pd.isna(order) or str(order).strip() == '':
                    continue
                    
                order_str = str(order).strip()
                
                # 检查项目是否已存在
                existing_project = self.db.query(Project).filter(
                    Project.project_code == order_str
                ).first()
                
                if not existing_project:
                    # 获取该制造令的第一行数据来提取工厂信息
                    order_data = df[df['制造令'] == order]
                    first_row = order_data.iloc[0]
                    
                    detected_projects.append({
                        "project_code": order_str,
                        "project_name": f"项目_{order_str}",
                        "factory": str(first_row.get('工厂', '')),
                        "material_count": len(order_data),
                        "existing": False
                    })
                else:
                    # 项目已存在
                    order_data = df[df['制造令'] == order]
                    detected_projects.append({
                        "project_code": order_str,
                        "project_name": existing_project.project_name,
                        "factory": existing_project.factory,
                        "material_count": len(order_data),
                        "existing": True
                    })
            
            return {
                "success": True,
                "detected_projects": detected_projects,
                "total_projects": len(detected_projects),
                "new_projects": len([p for p in detected_projects if not p["existing"]])
            }
            
        except Exception as e:
            logger.error(f"检测项目失败: {str(e)}")
            return {
                "success": False,
                "message": f"检测项目失败: {str(e)}"
            }