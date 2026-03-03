from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, text
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.settings import Setting, ContainerSortRule, ContainerCodeRule, SettingType
from app.schemas.settings import (
    SettingCreate, SettingUpdate, SettingResponse,
    ContainerSortRuleCreate, ContainerSortRuleUpdate, ContainerSortRuleResponse,
    ContainerCodeRuleCreate, ContainerCodeRuleUpdate, ContainerCodeRuleResponse
)
from app.utils.logger import logger
import json

router = APIRouter()

async def create_default_packaging_settings(db: AsyncSession, setting_enum: SettingType, user_id: int):
    """创建默认的包装设置"""
    try:
        if setting_enum == SettingType.PACKAGING_METHOD:
            # 创建默认包装方式
            packaging_methods = ["木箱", "铁木箱", "盖板", "纸箱", "裸装"]
            for i, method in enumerate(packaging_methods):
                setting = Setting(
                    key=f"packaging_method_{i+1}",
                    value=method,
                    description=f"包装方式选项: {method}",
                    setting_type=SettingType.PACKAGING_METHOD,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(packaging_methods)} 个默认包装方式设置")

        elif setting_enum == SettingType.PACKAGING_SUPPLIER:
            # 创建默认包装供方
            packaging_suppliers = ["封闭装箱", "厂内装箱"]
            for i, supplier in enumerate(packaging_suppliers):
                setting = Setting(
                    key=f"packaging_supplier_{i+1}",
                    value=supplier,
                    description=f"包装供方选项: {supplier}",
                    setting_type=SettingType.PACKAGING_SUPPLIER,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(packaging_suppliers)} 个默认包装供方设置")

        elif setting_enum == SettingType.UNIT:
            # 创建默认单位
            default_units = ["PCS", "SET", "KG", "M", "M2", "M3", "L", "BOX", "PACK"]
            for i, unit in enumerate(default_units):
                setting = Setting(
                    key=f"unit_{i+1}",
                    value=unit,
                    description=f"单位选项: {unit}",
                    setting_type=SettingType.UNIT,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(default_units)} 个默认单位设置")

        elif setting_enum == SettingType.CHINESE_UNIT:
            # 创建默认中文单位
            default_chinese_units = ["个", "套", "台", "件", "只", "张", "箱", "包", "米", "公斤"]
            for i, unit in enumerate(default_chinese_units):
                setting = Setting(
                    key=f"chinese_unit_{i+1}",
                    value=unit,
                    description=f"中文单位选项: {unit}",
                    setting_type=SettingType.CHINESE_UNIT,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(default_chinese_units)} 个默认中文单位设置")

        elif setting_enum == SettingType.UNIT_MAPPING:
            # 创建默认单位对照（英文-中文配对）
            default_unit_mappings = [
                {"english": "PCS", "chinese": "个"},
                {"english": "SET", "chinese": "套"},
                {"english": "UNIT", "chinese": "台"},
                {"english": "PC", "chinese": "件"},
                {"english": "EA", "chinese": "只"},
                {"english": "SHEET", "chinese": "张"},
                {"english": "BOX", "chinese": "箱"},
                {"english": "PACK", "chinese": "包"},
                {"english": "KG", "chinese": "公斤"},
                {"english": "kg", "chinese": "千克"},
                {"english": "M", "chinese": "米"},
                {"english": "m", "chinese": "米"},
                {"english": "mm", "chinese": "毫米"},
                {"english": "cm", "chinese": "厘米"},
                {"english": "M2", "chinese": "平方米"},
                {"english": "m²", "chinese": "平方米"},
                {"english": "M3", "chinese": "立方米"},
                {"english": "m³", "chinese": "立方米"},
                {"english": "L", "chinese": "升"},
                {"english": "T", "chinese": "吨"}
            ]
            for i, mapping in enumerate(default_unit_mappings):
                setting = Setting(
                    key=f"unit_mapping_{i+1}",
                    value=json.dumps(mapping, ensure_ascii=False),  # 存储为JSON字符串
                    description=f"单位对照: {mapping['english']} - {mapping['chinese']}",
                    setting_type=SettingType.UNIT_MAPPING,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(default_unit_mappings)} 个默认单位对照设置")

        elif setting_enum == SettingType.FACTORY:
            # 创建默认工厂列表
            default_factories = ["1307", "1308", "1309", "1310"]
            for i, factory in enumerate(default_factories):
                setting = Setting(
                    key=f"factory_{i+1}",
                    value=factory,
                    description=f"工厂选项: {factory}",
                    setting_type=SettingType.FACTORY,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(default_factories)} 个默认工厂设置")

        elif setting_enum == SettingType.PACKING_PLAN_CONFIG:
            # 创建默认装箱方案设置
            default_packing_plan_configs = [
                {
                    "key": "compare_default_decision_added",
                    "value": "use_target",
                    "description": "物料对比-仅目标方案有时的默认决策"
                },
                {
                    "key": "compare_default_decision_removed",
                    "value": "use_target",
                    "description": "物料对比-仅原始方案有时的默认决策"
                },
                {
                    "key": "compare_default_decision_modified",
                    "value": "use_target_qty",
                    "description": "物料对比-数量不同时的默认决策"
                },
                {
                    "key": "freeze_published_container_codes",
                    "value": "true",
                    "description": "是否冻结已发布方案的箱号（重编号时不更新已发布方案的箱号）"
                }
            ]
            for config in default_packing_plan_configs:
                setting = Setting(
                    key=config["key"],
                    value=config["value"],
                    description=config["description"],
                    setting_type=SettingType.PACKING_PLAN_CONFIG,
                    is_active=True,
                    created_by=user_id
                )
                db.add(setting)
            logger.info(f"创建了 {len(default_packing_plan_configs)} 个默认装箱方案设置")

        await db.commit()
        logger.info(f"默认设置创建成功: {setting_enum}")

    except Exception as e:
        await db.rollback()
        logger.error(f"创建默认设置失败: {str(e)}")
        raise

# 通用设置相关接口
@router.get("/settings", response_model=List[SettingResponse])
async def get_settings(
    setting_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取设置列表"""
    try:
        logger.info(f"获取设置列表，setting_type参数: {setting_type}")
        
        # Use raw SQL query to completely bypass ORM enum issues
        if setting_type:
            try:
                # Try to find enum by name first (e.g., 'PACKAGING_METHOD')
                setting_enum = None
                if hasattr(SettingType, setting_type):
                    setting_enum = getattr(SettingType, setting_type)
                    logger.info(f"Found enum by name: {setting_type} -> {setting_enum}")
                else:
                    # Try by enum value (e.g., 'packaging_method')
                    try:
                        setting_enum = SettingType(setting_type)
                        logger.info(f"Found enum by value: {setting_type} -> {setting_enum}")
                    except ValueError:
                        logger.warning(f"Invalid setting_type: {setting_type}")
                        return []
                
                if setting_enum:
                    # Use raw SQL to bypass SQLAlchemy enum validation issues
                    from sqlalchemy import text
                    raw_sql = text("""
                        SELECT id, `key`, value, description, setting_type, is_active, created_by, created_at, updated_at
                        FROM settings 
                        WHERE setting_type = :setting_type AND is_active = true
                    """)
                    
                    result = await db.execute(raw_sql, {"setting_type": setting_enum.value})
                    raw_rows = result.fetchall()
                    
                    logger.info(f"Found {len(raw_rows)} settings for type: {setting_enum.value}")
                    
                    # Convert raw results to dictionaries
                    settings = []
                    for row in raw_rows:
                        # Convert enum name to enum value for Pydantic validation
                        raw_setting_type = row[4]
                        try:
                            # If it's an enum name (e.g., 'PACKAGING_METHOD'), get the enum and extract its value
                            if hasattr(SettingType, raw_setting_type):
                                enum_obj = getattr(SettingType, raw_setting_type)
                                setting_type_value = enum_obj.value
                            else:
                                # If it's already the enum value, use it as is
                                setting_type_value = raw_setting_type
                        except:
                            # Fallback to raw value
                            setting_type_value = raw_setting_type

                        setting_dict = {
                            'id': row[0],
                            'key': row[1],
                            'value': row[2],
                            'description': row[3],
                            'setting_type': setting_type_value,
                            'is_active': row[5],
                            'created_by': row[6],
                            'created_at': row[7],
                            'updated_at': row[8]
                        }
                        settings.append(setting_dict)
                    
                    # 如果没有找到设置并且是包装相关类型，创建默认设置
                    if len(settings) == 0 and setting_enum in [SettingType.PACKAGING_METHOD, SettingType.PACKAGING_SUPPLIER, SettingType.UNIT, SettingType.CHINESE_UNIT, SettingType.UNIT_MAPPING, SettingType.FACTORY, SettingType.PACKING_PLAN_CONFIG]:
                        logger.info(f"未找到设置记录，尝试创建默认设置: {setting_enum}")
                        await create_default_packaging_settings(db, setting_enum, current_user.id)
                        
                        # 重新查询
                        result = await db.execute(raw_sql, {"setting_type": setting_enum.value})
                        raw_rows = result.fetchall()
                        
                        settings = []
                        for row in raw_rows:
                            # Convert enum name to enum value for Pydantic validation
                            raw_setting_type = row[4]
                            try:
                                # If it's an enum name (e.g., 'PACKAGING_METHOD'), get the enum and extract its value
                                if hasattr(SettingType, raw_setting_type):
                                    enum_obj = getattr(SettingType, raw_setting_type)
                                    setting_type_value = enum_obj.value
                                else:
                                    # If it's already the enum value, use it as is
                                    setting_type_value = raw_setting_type
                            except:
                                # Fallback to raw value
                                setting_type_value = raw_setting_type

                            setting_dict = {
                                'id': row[0],
                                'key': row[1],
                                'value': row[2],
                                'description': row[3],
                                'setting_type': setting_type_value,
                                'is_active': row[5],
                                'created_by': row[6],
                                'created_at': row[7],
                                'updated_at': row[8]
                            }
                            settings.append(setting_dict)
                        
                        logger.info(f"创建默认设置后，找到 {len(settings)} 个设置")
                        
                    return settings
                    
                else:
                    return []
                    
            except (ValueError, AttributeError) as e:
                logger.error(f"Setting type conversion error: {str(e)}")
                return []
        
        # For queries without setting_type filter, use normal ORM
        query = select(Setting).where(Setting.is_active == True)
        result = await db.execute(query)
        settings = result.scalars().all()
        
        logger.info(f"Found {len(settings)} settings")
        
        
        return settings
    except Exception as e:
        logger.error(f"Failed to get settings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get settings: {str(e)}"
        )

@router.post("/settings", response_model=SettingResponse)
async def create_setting(
    setting: SettingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建设置"""
    try:
        # Use raw SQL to avoid ORM enum validation issues
        from sqlalchemy import text

        # Check if key already exists
        check_sql = text("SELECT id FROM settings WHERE `key` = :key AND is_active = true")
        existing_result = await db.execute(check_sql, {"key": setting.key})
        if existing_result.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Setting key already exists"
            )

        # Insert new setting using raw SQL
        insert_sql = text("""
            INSERT INTO settings (`key`, value, description, setting_type, is_active, created_by, created_at, updated_at)
            VALUES (:key, :value, :description, :setting_type, :is_active, :created_by, NOW(), NOW())
        """)

        await db.execute(insert_sql, {
            "key": setting.key,
            "value": setting.value,
            "description": setting.description,
            "setting_type": setting.setting_type.value if hasattr(setting.setting_type, 'value') else setting.setting_type,
            "is_active": True,
            "created_by": current_user.id
        })
        await db.commit()

        # Get the created setting to return
        get_sql = text("SELECT id, `key`, value, description, setting_type, is_active, created_by, created_at, updated_at FROM settings WHERE `key` = :key ORDER BY id DESC LIMIT 1")
        result = await db.execute(get_sql, {"key": setting.key})
        created_setting = result.fetchone()

        if created_setting:
            # Convert enum name to enum value for Pydantic validation
            raw_setting_type = created_setting[4]
            try:
                # If it's an enum name (e.g., 'PACKAGING_METHOD'), get the enum and extract its value
                if hasattr(SettingType, raw_setting_type):
                    enum_obj = getattr(SettingType, raw_setting_type)
                    setting_type_value = enum_obj.value
                else:
                    # If it's already the enum value, use it as is
                    setting_type_value = raw_setting_type
            except:
                # Fallback to raw value
                setting_type_value = raw_setting_type

            setting_dict = {
                'id': created_setting[0],
                'key': created_setting[1],
                'value': created_setting[2],
                'description': created_setting[3],
                'setting_type': setting_type_value,
                'is_active': created_setting[5],
                'created_by': created_setting[6],
                'created_at': created_setting[7],
                'updated_at': created_setting[8]
            }

            logger.info(f"用户 {current_user.username} 创建设置: {setting.key}")
            return setting_dict
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve created setting"
            )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"创建设置失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create setting: {str(e)}"
        )

@router.put("/settings/upsert", response_model=SettingResponse)
async def upsert_setting(
    setting: SettingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建或更新设置（通过key）- 如果key存在则更新，不存在则创建"""
    try:
        from sqlalchemy import text

        # Check if key already exists
        check_sql = text("SELECT id FROM settings WHERE `key` = :key AND is_active = true")
        existing_result = await db.execute(check_sql, {"key": setting.key})
        existing_row = existing_result.fetchone()

        setting_type_value = setting.setting_type.value if hasattr(setting.setting_type, 'value') else setting.setting_type

        if existing_row:
            # Update existing setting
            setting_id = existing_row[0]
            update_sql = text("""
                UPDATE settings
                SET value = :value, description = :description, setting_type = :setting_type, updated_at = NOW()
                WHERE id = :setting_id
            """)
            await db.execute(update_sql, {
                "setting_id": setting_id,
                "value": setting.value,
                "description": setting.description,
                "setting_type": setting_type_value
            })
            await db.commit()
            logger.info(f"用户 {current_user.username} 更新设置: {setting.key}")
        else:
            # Insert new setting
            insert_sql = text("""
                INSERT INTO settings (`key`, value, description, setting_type, is_active, created_by, created_at, updated_at)
                VALUES (:key, :value, :description, :setting_type, :is_active, :created_by, NOW(), NOW())
            """)
            await db.execute(insert_sql, {
                "key": setting.key,
                "value": setting.value,
                "description": setting.description,
                "setting_type": setting_type_value,
                "is_active": True,
                "created_by": current_user.id
            })
            await db.commit()
            logger.info(f"用户 {current_user.username} 创建设置: {setting.key}")

        # Get the setting to return
        get_sql = text("SELECT id, `key`, value, description, setting_type, is_active, created_by, created_at, updated_at FROM settings WHERE `key` = :key AND is_active = true ORDER BY id DESC LIMIT 1")
        result = await db.execute(get_sql, {"key": setting.key})
        result_setting = result.fetchone()

        if result_setting:
            raw_setting_type = result_setting[4]
            try:
                if hasattr(SettingType, raw_setting_type):
                    enum_obj = getattr(SettingType, raw_setting_type)
                    setting_type_value = enum_obj.value
                else:
                    setting_type_value = raw_setting_type
            except:
                setting_type_value = raw_setting_type

            return {
                'id': result_setting[0],
                'key': result_setting[1],
                'value': result_setting[2],
                'description': result_setting[3],
                'setting_type': setting_type_value,
                'is_active': result_setting[5],
                'created_by': result_setting[6],
                'created_at': result_setting[7],
                'updated_at': result_setting[8]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve setting"
            )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Upsert设置失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upsert setting: {str(e)}"
        )

# 箱件排序规则相关接口
@router.get("/settings/container-sort-rules", response_model=List[ContainerSortRuleResponse])
async def get_container_sort_rules(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取箱件排序规则列表"""
    try:
        query = select(ContainerSortRule).where(
            ContainerSortRule.is_active == True
        ).order_by(ContainerSortRule.priority.asc())
        
        result = await db.execute(query)
        rules = result.scalars().all()
        
        return rules
    except Exception as e:
        logger.error(f"获取箱件排序规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get container sort rules: {str(e)}"
        )

@router.post("/settings/container-sort-rules", response_model=ContainerSortRuleResponse)
async def create_container_sort_rule(
    rule: ContainerSortRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建箱件排序规则"""
    try:
        db_rule = ContainerSortRule(
            **rule.dict(),
            created_by=current_user.id
        )
        db.add(db_rule)
        await db.commit()
        await db.refresh(db_rule)
        
        logger.info(f"用户 {current_user.username} 创建箱件排序规则: {rule.name}")
        return db_rule
        
    except Exception as e:
        await db.rollback()
        logger.error(f"创建箱件排序规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create container sort rule: {str(e)}"
        )

@router.put("/settings/container-sort-rules/{rule_id}", response_model=ContainerSortRuleResponse)
async def update_container_sort_rule(
    rule_id: int,
    rule: ContainerSortRuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新箱件排序规则"""
    try:
        query = select(ContainerSortRule).where(ContainerSortRule.id == rule_id)
        result = await db.execute(query)
        db_rule = result.scalar_one_or_none()
        
        if not db_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container sort rule not found"
            )
        
        # 更新字段
        for field, value in rule.dict(exclude_unset=True).items():
            setattr(db_rule, field, value)
        
        await db.commit()
        await db.refresh(db_rule)
        
        logger.info(f"用户 {current_user.username} 更新箱件排序规则: {rule_id}")
        return db_rule
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"更新箱件排序规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update container sort rule: {str(e)}"
        )

@router.delete("/settings/container-sort-rules/{rule_id}")
async def delete_container_sort_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除箱件排序规则"""
    try:
        query = select(ContainerSortRule).where(ContainerSortRule.id == rule_id)
        result = await db.execute(query)
        db_rule = result.scalar_one_or_none()
        
        if not db_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container sort rule not found"
            )
        
        # 软删除
        db_rule.is_active = False
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 删除箱件排序规则: {rule_id}")
        return {"message": "Container sort rule deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"删除箱件排序规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete container sort rule: {str(e)}"
        )

# 箱件编码规则相关接口
@router.get("/settings/container-code-rules", response_model=List[ContainerCodeRuleResponse])
async def get_container_code_rules(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取箱件编码规则列表"""
    try:
        query = select(ContainerCodeRule).where(
            ContainerCodeRule.is_active == True
        ).order_by(ContainerCodeRule.is_default.desc(), ContainerCodeRule.created_at.desc())
        
        result = await db.execute(query)
        rules = result.scalars().all()
        
        return rules
    except Exception as e:
        logger.error(f"获取箱件编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get container code rules: {str(e)}"
        )

@router.post("/settings/container-code-rules", response_model=ContainerCodeRuleResponse)
async def create_container_code_rule(
    rule: ContainerCodeRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建箱件编码规则"""
    try:
        # 如果设置为默认规则，先取消其他默认规则
        if rule.is_default:
            update_query = select(ContainerCodeRule).where(
                ContainerCodeRule.is_default == True,
                ContainerCodeRule.is_active == True
            )
            result = await db.execute(update_query)
            existing_defaults = result.scalars().all()
            for existing in existing_defaults:
                existing.is_default = False
        
        db_rule = ContainerCodeRule(
            **rule.dict(),
            created_by=current_user.id
        )
        db.add(db_rule)
        await db.commit()
        await db.refresh(db_rule)
        
        logger.info(f"用户 {current_user.username} 创建箱件编码规则: {rule.name}")
        return db_rule
        
    except Exception as e:
        await db.rollback()
        logger.error(f"创建箱件编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create container code rule: {str(e)}"
        )

@router.put("/settings/{setting_id}", response_model=SettingResponse)
async def update_setting(
    setting_id: int,
    setting: SettingUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新设置"""
    try:
        # Use raw SQL to avoid ORM enum validation issues
        from sqlalchemy import text
        
        # Check if setting exists
        check_sql = text("SELECT id, `key` FROM settings WHERE id = :setting_id AND is_active = true")
        result = await db.execute(check_sql, {"setting_id": setting_id})
        db_setting = result.fetchone()
        
        if not db_setting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Setting not found"
            )
        
        # Build update query dynamically based on provided fields
        update_fields = []
        params = {"setting_id": setting_id}
        
        setting_dict = setting.dict(exclude_unset=True)
        for field, value in setting_dict.items():
            if field == "key":
                update_fields.append("`key` = :key")
            else:
                update_fields.append(f"{field} = :{field}")
            # Handle enum values by extracting the string value
            if field == "setting_type" and hasattr(value, 'value'):
                params[field] = value.value
            else:
                params[field] = value
        
        if update_fields:
            update_fields.append("updated_at = NOW()")
            update_sql = text(f"UPDATE settings SET {', '.join(update_fields)} WHERE id = :setting_id")
            await db.execute(update_sql, params)
            await db.commit()
        
        # Get updated setting to return
        get_sql = text("SELECT id, `key`, value, description, setting_type, is_active, created_by, created_at, updated_at FROM settings WHERE id = :setting_id")
        result = await db.execute(get_sql, {"setting_id": setting_id})
        updated_setting = result.fetchone()
        
        if updated_setting:
            # Convert enum name to enum value for Pydantic validation
            raw_setting_type = updated_setting[4]
            try:
                # If it's an enum name (e.g., 'PACKAGING_METHOD'), get the enum and extract its value
                if hasattr(SettingType, raw_setting_type):
                    enum_obj = getattr(SettingType, raw_setting_type)
                    setting_type_value = enum_obj.value
                else:
                    # If it's already the enum value, use it as is
                    setting_type_value = raw_setting_type
            except:
                # Fallback to raw value
                setting_type_value = raw_setting_type

            setting_dict = {
                'id': updated_setting[0],
                'key': updated_setting[1],
                'value': updated_setting[2],
                'description': updated_setting[3],
                'setting_type': setting_type_value,
                'is_active': updated_setting[5],
                'created_by': updated_setting[6],
                'created_at': updated_setting[7],
                'updated_at': updated_setting[8]
            }
            
            logger.info(f"用户 {current_user.username} 更新设置: {setting_id}")
            return setting_dict
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve updated setting"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"更新设置失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update setting: {str(e)}"
        )

@router.delete("/settings/{setting_id}")
async def delete_setting(
    setting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除设置"""
    try:
        # Use raw SQL to avoid ORM enum validation issues
        from sqlalchemy import text
        
        # First check if setting exists
        check_sql = text("SELECT id, `key`, setting_type FROM settings WHERE id = :setting_id AND is_active = true")
        result = await db.execute(check_sql, {"setting_id": setting_id})
        db_setting = result.fetchone()
        
        if not db_setting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Setting not found"
            )
        
        # Soft delete using raw SQL
        update_sql = text("UPDATE settings SET is_active = false WHERE id = :setting_id")
        await db.execute(update_sql, {"setting_id": setting_id})
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 删除设置: {setting_id} (key: {db_setting[1]}, type: {db_setting[2]})")
        return {"message": "Setting deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"删除设置失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete setting: {str(e)}"
        )

@router.put("/settings/container-code-rules/{rule_id}", response_model=ContainerCodeRuleResponse)
async def update_container_code_rule(
    rule_id: int,
    rule: ContainerCodeRuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新箱件编码规则"""
    try:
        query = select(ContainerCodeRule).where(ContainerCodeRule.id == rule_id)
        result = await db.execute(query)
        db_rule = result.scalar_one_or_none()
        
        if not db_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container code rule not found"
            )
        
        # 如果要设置为默认规则，先取消其他默认规则
        if rule.is_default:
            update_query = select(ContainerCodeRule).where(
                ContainerCodeRule.is_default == True,
                ContainerCodeRule.is_active == True,
                ContainerCodeRule.id != rule_id
            )
            result = await db.execute(update_query)
            existing_defaults = result.scalars().all()
            for existing in existing_defaults:
                existing.is_default = False
        
        # 更新字段
        for field, value in rule.dict(exclude_unset=True).items():
            setattr(db_rule, field, value)
        
        await db.commit()
        await db.refresh(db_rule)
        
        logger.info(f"用户 {current_user.username} 更新箱件编码规则: {rule_id}")
        return db_rule
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"更新箱件编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update container code rule: {str(e)}"
        )

@router.delete("/settings/container-code-rules/{rule_id}")
async def delete_container_code_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除箱件编码规则"""
    try:
        query = select(ContainerCodeRule).where(ContainerCodeRule.id == rule_id)
        result = await db.execute(query)
        db_rule = result.scalar_one_or_none()
        
        if not db_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container code rule not found"
            )
        
        # 软删除
        db_rule.is_active = False
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 删除箱件编码规则: {rule_id}")
        return {"message": "Container code rule deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"删除箱件编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete container code rule: {str(e)}"
        )

@router.post("/settings/container-code-rules/{rule_id}/set-default")
async def set_default_container_code_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """设置默认箱件编码规则"""
    try:
        # 先取消所有其他规则的默认状态
        update_query = select(ContainerCodeRule).where(
            ContainerCodeRule.is_default == True,
            ContainerCodeRule.is_active == True
        )
        result = await db.execute(update_query)
        existing_defaults = result.scalars().all()
        for existing in existing_defaults:
            existing.is_default = False
        
        # 设置当前规则为默认
        query = select(ContainerCodeRule).where(ContainerCodeRule.id == rule_id)
        result = await db.execute(query)
        db_rule = result.scalar_one_or_none()
        
        if not db_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Container code rule not found"
            )
        
        db_rule.is_default = True
        await db.commit()
        
        logger.info(f"用户 {current_user.username} 设置默认箱件编码规则: {rule_id}")
        return {"message": "Default container code rule set successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"设置默认箱件编码规则失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to set default container code rule: {str(e)}"
        )