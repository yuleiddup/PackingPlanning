"""
初始化箱号编码规则脚本

用于确保数据库中存在所有必要的箱号编码规则
"""

import sys
import os

# 添加项目根目录到 Python 路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.excel_import_service import SyncSessionLocal
from app.services.box_code_service import BoxCodeService
from app.models.box_code_rule import BoxCodeRule

def main():
    """初始化箱号编码规则"""
    print("=" * 50)
    print("开始初始化箱号编码规则")
    print("=" * 50)

    with SyncSessionLocal() as db:
        service = BoxCodeService(db)

        # 检查现有规则
        existing_rules = db.query(BoxCodeRule).all()
        print(f"\n当前数据库中已有 {len(existing_rules)} 条编码规则:")
        for rule in existing_rules:
            print(f"  - {rule.prefix_code}: {rule.rule_name} ({'启用' if rule.is_active else '禁用'})")

        # 初始化默认规则
        print("\n开始初始化默认规则...")
        service.initialize_default_rules()

        # 再次检查
        updated_rules = db.query(BoxCodeRule).all()
        print(f"\n初始化完成！现在共有 {len(updated_rules)} 条编码规则:")
        for rule in updated_rules:
            print(f"  - {rule.prefix_code}: {rule.rule_name}")
            print(f"    模式: {rule.pattern}")
            print(f"    描述: {rule.description}")
            print(f"    状态: {'启用' if rule.is_active else '禁用'}")
            print()

        # 测试 BS 规则
        print("\n测试 BS 编码规则:")
        bs_rule = db.query(BoxCodeRule).filter(
            BoxCodeRule.prefix_code == 'BS',
            BoxCodeRule.is_active == True
        ).first()

        if bs_rule:
            print(f"✅ BS 规则存在: {bs_rule.rule_name}")
            print(f"   模式: {bs_rule.pattern}")

            # 测试生成箱号
            try:
                test_codes = service.generate_box_code(
                    prefix_code='BS',
                    total_count=1,
                    sub_box_count=1
                )
                print(f"✅ 成功生成测试箱号: {test_codes}")
            except Exception as e:
                print(f"❌ 生成箱号失败: {e}")
        else:
            print("❌ BS 规则不存在或未启用")

    print("\n" + "=" * 50)
    print("初始化完成！")
    print("=" * 50)

if __name__ == "__main__":
    main()
