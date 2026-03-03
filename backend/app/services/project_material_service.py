"""
项目物料对比和导出服务
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, Tuple
from io import BytesIO
import pandas as pd
from fastapi import HTTPException, status

from app.models.material import Material
from app.models.project import Project
from app.schemas.project_material import (
    ProjectMaterialComparisonResponse,
    ProjectMaterialDifference,
    ProjectMaterialComparisonSummary,
    ProjectInfo,
    ApplyMaterialSyncRequest,
    ApplyMaterialSyncResponse
)
from app.utils.logger import logger


class ProjectMaterialService:
    """项目物料服务"""

    @staticmethod
    async def compare_projects(
        db: AsyncSession,
        source_project_id: int,
        target_project_id: int
    ) -> ProjectMaterialComparisonResponse:
        """
        对比两个项目的物料

        Args:
            db: 数据库会话
            source_project_id: 源项目ID（作为基准）
            target_project_id: 目标项目ID（将被调整）

        Returns:
            ProjectMaterialComparisonResponse: 对比结果
        """
        logger.info(f"开始对比项目物料: source={source_project_id}, target={target_project_id}")

        # 1. 验证项目存在
        source_project = await db.get(Project, source_project_id)
        target_project = await db.get(Project, target_project_id)

        if not source_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"源项目 {source_project_id} 不存在"
            )
        if not target_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"目标项目 {target_project_id} 不存在"
            )

        # 2. 获取两个项目的物料
        source_query = select(Material).where(Material.project_id == source_project_id)
        source_result = await db.execute(source_query)
        source_materials = {m.material_code: m for m in source_result.scalars().all()}

        target_query = select(Material).where(Material.project_id == target_project_id)
        target_result = await db.execute(target_query)
        target_materials = {m.material_code: m for m in target_result.scalars().all()}

        logger.info(f"源项目物料数: {len(source_materials)}, 目标项目物料数: {len(target_materials)}")

        # 3. 对比物料
        differences = []
        all_codes = set(source_materials.keys()) | set(target_materials.keys())

        for code in sorted(all_codes):
            source_m = source_materials.get(code)
            target_m = target_materials.get(code)

            if source_m and not target_m:
                # 仅源项目有 (removed) - 可添加到目标
                differences.append(ProjectMaterialDifference(
                    material_id=source_m.id,
                    material_code=code,
                    part_drawing=source_m.part_drawing,
                    component_drawing=source_m.component_drawing,
                    description=source_m.description,
                    category=source_m.category,
                    unit=source_m.unit,
                    quantity_source=source_m.total_quantity,
                    weight_source=float(source_m.weight) if source_m.weight else None,
                    notes_source=source_m.notes,
                    quantity_target=None,
                    weight_target=None,
                    notes_target=None,
                    difference_type="removed",
                    changed_fields=None
                ))
            elif target_m and not source_m:
                # 仅目标项目有 (added) - 可从目标删除
                differences.append(ProjectMaterialDifference(
                    material_id=target_m.id,
                    material_code=code,
                    part_drawing=target_m.part_drawing,
                    component_drawing=target_m.component_drawing,
                    description=target_m.description,
                    category=target_m.category,
                    unit=target_m.unit,
                    quantity_source=None,
                    weight_source=None,
                    notes_source=None,
                    quantity_target=target_m.total_quantity,
                    weight_target=float(target_m.weight) if target_m.weight else None,
                    notes_target=target_m.notes,
                    difference_type="added",
                    changed_fields=None
                ))
            else:
                # 两边都有，比较属性
                changed_fields = []
                if source_m.total_quantity != target_m.total_quantity:
                    changed_fields.append("quantity")
                if source_m.weight != target_m.weight:
                    changed_fields.append("weight")
                if source_m.description != target_m.description:
                    changed_fields.append("description")
                if source_m.notes != target_m.notes:
                    changed_fields.append("notes")
                if source_m.category != target_m.category:
                    changed_fields.append("category")

                diff_type = "modified" if changed_fields else "identical"
                differences.append(ProjectMaterialDifference(
                    material_id=target_m.id,
                    material_code=code,
                    part_drawing=target_m.part_drawing,
                    component_drawing=target_m.component_drawing,
                    description=target_m.description,
                    category=target_m.category,
                    unit=target_m.unit,
                    quantity_source=source_m.total_quantity,
                    quantity_target=target_m.total_quantity,
                    weight_source=float(source_m.weight) if source_m.weight else None,
                    weight_target=float(target_m.weight) if target_m.weight else None,
                    notes_source=source_m.notes,
                    notes_target=target_m.notes,
                    difference_type=diff_type,
                    changed_fields=changed_fields if changed_fields else None
                ))

        # 4. 统计摘要
        summary = ProjectMaterialComparisonSummary(
            materials_added=sum(1 for d in differences if d.difference_type == "added"),
            materials_removed=sum(1 for d in differences if d.difference_type == "removed"),
            materials_modified=sum(1 for d in differences if d.difference_type == "modified"),
            materials_identical=sum(1 for d in differences if d.difference_type == "identical")
        )

        logger.info(f"对比完成: added={summary.materials_added}, removed={summary.materials_removed}, "
                   f"modified={summary.materials_modified}, identical={summary.materials_identical}")

        return ProjectMaterialComparisonResponse(
            source_project=ProjectInfo(
                id=source_project.id,
                project_code=source_project.project_code,
                project_name=source_project.project_name,
                material_count=len(source_materials)
            ),
            target_project=ProjectInfo(
                id=target_project.id,
                project_code=target_project.project_code,
                project_name=target_project.project_name,
                material_count=len(target_materials)
            ),
            differences=differences,
            summary=summary
        )

    @staticmethod
    async def apply_sync(
        db: AsyncSession,
        request: ApplyMaterialSyncRequest,
        user_id: int
    ) -> ApplyMaterialSyncResponse:
        """
        应用物料同步决策到目标项目

        Args:
            db: 数据库会话
            request: 同步请求
            user_id: 操作用户ID

        Returns:
            ApplyMaterialSyncResponse: 同步结果
        """
        logger.info(f"开始应用物料同步: source={request.source_project_id}, "
                   f"target={request.target_project_id}, decisions={len(request.decisions)}")

        added = 0
        deleted = 0
        modified = 0

        try:
            # 获取源项目物料映射
            source_query = select(Material).where(Material.project_id == request.source_project_id)
            source_result = await db.execute(source_query)
            source_materials = {m.material_code: m for m in source_result.scalars().all()}

            for decision in request.decisions:
                if decision.decision == "skip":
                    continue

                source_m = source_materials.get(decision.material_code)

                if decision.difference_type == "removed" and decision.decision == "use_source":
                    # 添加物料到目标项目
                    if source_m:
                        new_material = Material(
                            material_code=source_m.material_code,
                            part_drawing=source_m.part_drawing,
                            component_drawing=source_m.component_drawing,
                            part_sequence=source_m.part_sequence,
                            description=source_m.description,
                            english_description=source_m.english_description,
                            project_id=request.target_project_id,
                            specification=source_m.specification,
                            unit=source_m.unit,
                            chinese_unit=source_m.chinese_unit,
                            category=source_m.category,
                            weight=source_m.weight,
                            dimensions=source_m.dimensions,
                            sap_reference=source_m.sap_reference,
                            factory=source_m.factory,
                            total_quantity=source_m.total_quantity,
                            notes=source_m.notes
                        )
                        db.add(new_material)
                        added += 1
                        logger.debug(f"添加物料: {decision.material_code}")

                elif decision.difference_type == "added" and decision.decision == "use_source":
                    # 从目标项目删除物料
                    target_query = select(Material).where(
                        Material.project_id == request.target_project_id,
                        Material.material_code == decision.material_code
                    )
                    result = await db.execute(target_query)
                    target_m = result.scalar_one_or_none()
                    if target_m:
                        await db.delete(target_m)
                        deleted += 1
                        logger.debug(f"删除物料: {decision.material_code}")

                elif decision.difference_type == "modified":
                    # 更新目标项目物料
                    target_query = select(Material).where(
                        Material.project_id == request.target_project_id,
                        Material.material_code == decision.material_code
                    )
                    result = await db.execute(target_query)
                    target_m = result.scalar_one_or_none()

                    if target_m:
                        if decision.decision == "use_source" and source_m:
                            # 使用源数量
                            target_m.total_quantity = source_m.total_quantity
                            modified += 1
                        elif decision.decision == "use_source_qty" and source_m:
                            # 使用源数量
                            target_m.total_quantity = source_m.total_quantity
                            modified += 1
                        elif decision.decision == "custom_qty" and decision.custom_quantity is not None:
                            # 使用自定义数量
                            target_m.total_quantity = decision.custom_quantity
                            modified += 1
                        logger.debug(f"修改物料: {decision.material_code}")

            await db.commit()

            message = f"同步完成: 添加 {added} 个, 删除 {deleted} 个, 修改 {modified} 个"
            logger.info(message)

            return ApplyMaterialSyncResponse(
                success=True,
                materials_added=added,
                materials_deleted=deleted,
                materials_modified=modified,
                message=message
            )

        except Exception as e:
            await db.rollback()
            logger.error(f"物料同步失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"物料同步失败: {str(e)}"
            )

    @staticmethod
    async def export_materials(
        db: AsyncSession,
        project_id: Optional[int],
        format: str = "xlsx"
    ) -> Tuple[BytesIO, str]:
        """
        导出物料为Excel文件

        Args:
            db: 数据库会话
            project_id: 项目ID（可选，不传则导出所有）
            format: 导出格式 xlsx 或 xls

        Returns:
            Tuple[BytesIO, str]: (文件内容, 文件名)
        """
        logger.info(f"开始导出物料: project_id={project_id}, format={format}")

        # 构建查询
        query = select(Material)
        if project_id:
            query = query.where(Material.project_id == project_id)

        result = await db.execute(query)
        materials = result.scalars().all()

        logger.info(f"查询到 {len(materials)} 个物料")

        # 转换为DataFrame
        data = []
        for m in materials:
            data.append({
                "物料号": m.material_code,
                "零件图号": m.part_drawing,
                "组件图号": m.component_drawing,
                "零件序号": m.part_sequence,
                "物料描述": m.description,
                "英文描述": m.english_description,
                "规格": m.specification,
                "单位": m.unit,
                "中文单位": m.chinese_unit,
                "部套": m.category,
                "单重(kg)": float(m.weight) if m.weight else None,
                "尺寸": m.dimensions,
                "数量": m.total_quantity,
                "SAP参考": m.sap_reference,
                "工厂": m.factory,
                "备注": m.notes
            })

        df = pd.DataFrame(data)

        # 生成Excel
        output = BytesIO()

        if format == "xlsx":
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                df.to_excel(writer, sheet_name="物料清单", index=False)
        else:
            # xls 格式
            with pd.ExcelWriter(output, engine="xlwt") as writer:
                df.to_excel(writer, sheet_name="物料清单", index=False)

        output.seek(0)

        # 生成文件名
        if project_id:
            project = await db.get(Project, project_id)
            project_name = project.project_name if project else f"项目{project_id}"
            # 清理文件名中的非法字符
            safe_name = "".join(c for c in project_name if c.isalnum() or c in (' ', '-', '_'))
            filename = f"{safe_name}_物料清单.{format}"
        else:
            filename = f"全部物料清单.{format}"

        logger.info(f"导出完成: {filename}")

        return output, filename

    @staticmethod
    async def copy_materials(
        db: AsyncSession,
        source_project_id: int,
        target_project_id: int,
        overwrite_existing: bool = False
    ):
        """
        将源项目的所有物料复制到目标项目

        Args:
            db: 数据库会话
            source_project_id: 源项目ID
            target_project_id: 目标项目ID
            overwrite_existing: 是否覆盖目标项目中已存在的同名物料

        Returns:
            dict: 复制结果统计
        """
        from app.schemas.project_material import CopyMaterialsResponse

        logger.info(f"开始复制物料: source={source_project_id}, target={target_project_id}, overwrite={overwrite_existing}")

        # 1. 验证项目存在
        source_project = await db.get(Project, source_project_id)
        target_project = await db.get(Project, target_project_id)

        if not source_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"源项目 {source_project_id} 不存在"
            )
        if not target_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"目标项目 {target_project_id} 不存在"
            )

        if source_project_id == target_project_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="源项目和目标项目不能相同"
            )

        # 2. 获取源项目的所有物料
        source_query = select(Material).where(Material.project_id == source_project_id)
        source_result = await db.execute(source_query)
        source_materials = source_result.scalars().all()

        if not source_materials:
            return CopyMaterialsResponse(
                success=True,
                materials_copied=0,
                materials_skipped=0,
                materials_overwritten=0,
                message="源项目没有物料可复制"
            )

        # 3. 获取目标项目已有的物料（用于检查重复）
        target_query = select(Material).where(Material.project_id == target_project_id)
        target_result = await db.execute(target_query)
        target_materials = {m.material_code: m for m in target_result.scalars().all()}

        # 4. 复制物料
        copied = 0
        skipped = 0
        overwritten = 0

        try:
            for source_m in source_materials:
                existing = target_materials.get(source_m.material_code)

                if existing:
                    if overwrite_existing:
                        # 更新已存在的物料
                        existing.part_drawing = source_m.part_drawing
                        existing.component_drawing = source_m.component_drawing
                        existing.part_sequence = source_m.part_sequence
                        existing.description = source_m.description
                        existing.english_description = source_m.english_description
                        existing.specification = source_m.specification
                        existing.unit = source_m.unit
                        existing.chinese_unit = source_m.chinese_unit
                        existing.category = source_m.category
                        existing.weight = source_m.weight
                        existing.dimensions = source_m.dimensions
                        existing.sap_reference = source_m.sap_reference
                        existing.factory = source_m.factory
                        existing.total_quantity = source_m.total_quantity
                        existing.notes = source_m.notes
                        overwritten += 1
                    else:
                        # 跳过已存在的物料
                        skipped += 1
                else:
                    # 创建新物料
                    new_material = Material(
                        material_code=source_m.material_code,
                        part_drawing=source_m.part_drawing,
                        component_drawing=source_m.component_drawing,
                        part_sequence=source_m.part_sequence,
                        description=source_m.description,
                        english_description=source_m.english_description,
                        project_id=target_project_id,
                        specification=source_m.specification,
                        unit=source_m.unit,
                        chinese_unit=source_m.chinese_unit,
                        category=source_m.category,
                        weight=source_m.weight,
                        dimensions=source_m.dimensions,
                        sap_reference=source_m.sap_reference,
                        factory=source_m.factory,
                        total_quantity=source_m.total_quantity,
                        notes=source_m.notes
                    )
                    db.add(new_material)
                    copied += 1

            await db.commit()

            message_parts = []
            if copied > 0:
                message_parts.append(f"复制 {copied} 个")
            if overwritten > 0:
                message_parts.append(f"覆盖 {overwritten} 个")
            if skipped > 0:
                message_parts.append(f"跳过 {skipped} 个已存在物料")

            message = "物料复制完成: " + ", ".join(message_parts) if message_parts else "没有物料被复制"

            logger.info(message)

            return CopyMaterialsResponse(
                success=True,
                materials_copied=copied,
                materials_skipped=skipped,
                materials_overwritten=overwritten,
                message=message
            )

        except Exception as e:
            await db.rollback()
            logger.error(f"物料复制失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"物料复制失败: {str(e)}"
            )
