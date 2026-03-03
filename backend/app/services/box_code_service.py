"""
箱号编码规则服务
根据需求文档实现箱号自动生成功能
"""
from sqlalchemy.orm import Session
from typing import Dict, List, Optional
from app.models import BoxCodeRule, Container
import re
import logging

logger = logging.getLogger(__name__)

class BoxCodeService:
    def __init__(self, db: Session):
        self.db = db

    def get_available_prefixes(self) -> List[Dict]:
        """获取可用的箱号前缀代码"""
        rules = self.db.query(BoxCodeRule).filter(BoxCodeRule.is_active == True).all()
        return [
            {
                "id": rule.id,
                "prefix_code": rule.prefix_code,
                "rule_name": rule.rule_name,
                "description": rule.description,
                "pattern": rule.pattern
            }
            for rule in rules
        ]

    def generate_box_code(self, prefix_code: str, total_count: int = 1, 
                         sub_box_count: int = 1, custom_params: Dict = None) -> List[str]:
        """
        生成箱号序列
        
        Args:
            prefix_code: 前缀代码，如 'YMJ', 'ZJ', 'QXT' 等
            total_count: 该模块的大箱总数
            sub_box_count: 每个大箱分箱数量
            custom_params: 自定义参数
            
        Returns:
            生成的箱号列表
        """
        rule = self.db.query(BoxCodeRule).filter(
            BoxCodeRule.prefix_code == prefix_code,
            BoxCodeRule.is_active == True
        ).first()
        
        if not rule:
            raise ValueError(f"未找到前缀代码 {prefix_code} 对应的编码规则")
        
        pattern = rule.pattern or self._get_default_pattern(prefix_code)
        box_codes = []
        
        # 获取该模块已有的大箱总数
        total_big_boxes = self._get_module_big_box_count(prefix_code)
        
        for big_box_seq in range(1, total_count + 1):
            # 计算实际的大箱序号（累计序号）
            actual_big_box_seq = total_big_boxes + big_box_seq
            
            for sub_box_seq in range(1, sub_box_count + 1):
                params = {
                    'prefix': prefix_code,
                    'big_box_sequence': actual_big_box_seq,
                    'total_big_boxes': total_big_boxes + total_count,
                    'sub_box_sequence': sub_box_seq,
                    'sub_box_count': sub_box_count,
                    **(custom_params or {})
                }
                
                try:
                    box_code = pattern.format(**params)
                    box_codes.append(box_code)
                except KeyError as e:
                    logger.error(f"箱号模式参数错误: {e}")
                    # 使用默认模式: YMJ-01/10-1/2
                    box_code = f"{prefix_code}-{actual_big_box_seq:02d}/{total_big_boxes + total_count:02d}-{sub_box_seq}/{sub_box_count}"
                    box_codes.append(box_code)
        
        return box_codes

    def validate_box_code(self, box_code: str) -> Dict:
        """
        验证箱号格式是否符合规则
        
        Returns:
            {
                "valid": bool,
                "prefix": str,
                "message": str,
                "parsed_info": dict
            }
        """
        # 通用箱号格式检查
        patterns = [
            r'^([A-Z]+)-(\d+)/(\d+)-(\d+)/(\d+)$',  # YMJ-01/04-1/1
            r'^([A-Z]+)-(\d+)/(\d+)$',              # QXT-01/12
            r'^([A-Z]+)-(\d+)/(\d+)$',              # PTJ-01/07
        ]
        
        for pattern in patterns:
            match = re.match(pattern, box_code)
            if match:
                groups = match.groups()
                prefix = groups[0]
                
                # 检查前缀是否有对应规则
                rule = self.db.query(BoxCodeRule).filter(
                    BoxCodeRule.prefix_code == prefix,
                    BoxCodeRule.is_active == True
                ).first()
                
                parsed_info = {
                    "prefix": prefix,
                    "sequence": groups[1] if len(groups) > 1 else None,
                    "total": groups[2] if len(groups) > 2 else None,
                    "batch": groups[3] if len(groups) > 3 else None,
                    "count": groups[4] if len(groups) > 4 else None
                }
                
                return {
                    "valid": True,
                    "prefix": prefix,
                    "message": "箱号格式正确",
                    "parsed_info": parsed_info,
                    "rule_exists": rule is not None
                }
        
        return {
            "valid": False,
            "prefix": None,
            "message": "箱号格式不符合规则",
            "parsed_info": None,
            "rule_exists": False
        }

    def check_box_code_exists(self, box_code: str) -> bool:
        """检查箱号是否已存在"""
        existing = self.db.query(Container).filter(
            Container.container_code == box_code
        ).first()
        return existing is not None

    def get_next_sequence_number(self, prefix_code: str, batch: str = "1") -> int:
        """获取指定前缀和批次的下一个序号"""
        # 查找相同前缀和批次的最大序号
        existing_codes = self.db.query(Container.container_code).filter(
            Container.container_code.like(f"{prefix_code}-%")
        ).all()
        
        max_sequence = 0
        pattern = rf'^{prefix_code}-(\d+)/\d+-{batch}/\d+$'
        
        for code_tuple in existing_codes:
            code = code_tuple[0]
            match = re.match(pattern, code)
            if match:
                sequence = int(match.group(1))
                max_sequence = max(max_sequence, sequence)
        
        return max_sequence + 1

    def _get_module_big_box_count(self, prefix_code: str) -> int:
        """获取指定模块已有的大箱总数"""
        # 查找相同前缀的所有箱号
        existing_codes = self.db.query(Container.container_code).filter(
            Container.container_code.like(f"{prefix_code}-%")
        ).all()
        
        max_big_box = 0
        # 匹配新格式: YMJ-01/10-1/2
        pattern = rf'^{prefix_code}-(\d+)/(\d+)-(\d+)/(\d+)$'
        
        for code_tuple in existing_codes:
            code = code_tuple[0]
            match = re.match(pattern, code)
            if match:
                big_box_seq = int(match.group(1))  # 大箱序号
                total_big_boxes = int(match.group(2))  # 大箱总数
                max_big_box = max(max_big_box, total_big_boxes)
        
        return max_big_box

    def create_box_code_rule(self, rule_data: Dict) -> BoxCodeRule:
        """创建新的箱号编码规则"""
        rule = BoxCodeRule(
            rule_name=rule_data["rule_name"],
            prefix_code=rule_data["prefix_code"],
            description=rule_data.get("description", ""),
            pattern=rule_data.get("pattern", self._get_default_pattern(rule_data["prefix_code"])),
            is_active=rule_data.get("is_active", True)
        )
        
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        
        return rule

    def update_box_code_rule(self, rule_id: int, rule_data: Dict) -> Optional[BoxCodeRule]:
        """更新箱号编码规则"""
        rule = self.db.query(BoxCodeRule).filter(BoxCodeRule.id == rule_id).first()
        
        if not rule:
            return None
            
        # 更新提供的字段
        for key, value in rule_data.items():
            if hasattr(rule, key):
                setattr(rule, key, value)
        
        self.db.commit()
        self.db.refresh(rule)
        
        return rule

    def delete_box_code_rule(self, rule_id: int) -> bool:
        """删除箱号编码规则"""
        rule = self.db.query(BoxCodeRule).filter(BoxCodeRule.id == rule_id).first()
        
        if not rule:
            return False
            
        self.db.delete(rule)
        self.db.commit()
        
        return True

    def _get_default_pattern(self, prefix_code: str) -> str:
        """获取默认的箱号模式"""
        # 根据前缀代码返回相应的默认模式
        # 新格式: YMJ-01/10-1/2 (模块-大箱序号/大箱总数-小箱序号/小箱总数)
        default_patterns = {
            'YMJ': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'ZJ': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'QXT': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'PTJ': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'BS': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'FS': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
            'JDH': '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}',
        }
        
        return default_patterns.get(prefix_code, '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}')

    def initialize_default_rules(self):
        """初始化默认的箱号编码规则"""
        # 根据TC三期编码规范更新的默认规则
        default_rules = [
            # 发电机主要模块
            {
                "rule_name": "预埋件",
                "prefix_code": "YMJ",
                "description": "发电机预埋件装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "主机",
                "prefix_code": "ZJ",
                "description": "发电机主机装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "配套件",
                "prefix_code": "PTJ",
                "description": "配套件装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "备件",
                "prefix_code": "BS",
                "description": "备件装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "工具",
                "prefix_code": "FS",
                "description": "工具装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "文件",
                "prefix_code": "WJ",
                "description": "文件装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "消耗材料",
                "prefix_code": "GH",
                "description": "消耗材料装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "主出线",
                "prefix_code": "ZCX",
                "description": "主出线装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "补发",
                "prefix_code": "RE",
                "description": "补发装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            # 励磁机/集电环
            {
                "rule_name": "励磁机",
                "prefix_code": "LCJ",
                "description": "励磁机装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "集电环",
                "prefix_code": "JDH",
                "description": "集电环装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            # 氢油水系统
            {
                "rule_name": "油系统",
                "prefix_code": "YXT",
                "description": "油系统装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "水系统",
                "prefix_code": "SXT",
                "description": "水系统装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "氢系统",
                "prefix_code": "QXT",
                "description": "氢系统装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "氢油水管道",
                "prefix_code": "QGD",
                "description": "氢油水管道装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            {
                "rule_name": "氢油水预埋件",
                "prefix_code": "QYM",
                "description": "氢油水预埋件装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            },
            # 电气系统
            {
                "rule_name": "励磁系统",
                "prefix_code": "LC",
                "description": "励磁系统装箱",
                "pattern": "{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}"
            }
        ]
        
        for rule_data in default_rules:
            existing = self.db.query(BoxCodeRule).filter(
                BoxCodeRule.prefix_code == rule_data["prefix_code"]
            ).first()
            
            if not existing:
                self.create_box_code_rule(rule_data)
        
        logger.info("默认箱号编码规则初始化完成")