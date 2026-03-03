#!/usr/bin/env python3
"""
初始化BoxCodeRule表的默认数据
如果表为空或需要重新初始化数据，可以运行此脚本
"""

from app.services.excel_import_service import SyncSessionLocal
from app.services.box_code_service import BoxCodeService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """初始化默认的箱号编码规则"""
    try:
        with SyncSessionLocal() as db:
            service = BoxCodeService(db)
            
            # 检查现有数据
            existing_prefixes = service.get_available_prefixes()
            logger.info(f"现有前缀规则数量: {len(existing_prefixes)}")
            
            if len(existing_prefixes) == 0:
                logger.info("开始初始化默认编码规则...")
                service.initialize_default_rules()
                logger.info("默认编码规则初始化完成")
            else:
                logger.info("已有编码规则数据，跳过初始化")
                
            # 验证数据
            final_prefixes = service.get_available_prefixes()
            logger.info(f"最终前缀规则数量: {len(final_prefixes)}")
            
            for prefix in final_prefixes:
                logger.info(f"  - {prefix['prefix_code']}: {prefix['rule_name']}")
                
    except Exception as e:
        logger.error(f"初始化失败: {e}")
        raise

if __name__ == "__main__":
    main()