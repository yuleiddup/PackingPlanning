"""
Custom exceptions for the packing planning system
"""
from typing import List, Optional, Dict, Any


class UnassignedMaterialsError(Exception):
    """
    Exception raised when trying to publish a packing plan with unassigned materials
    """
    def __init__(
        self,
        material_codes: List[str],
        message: Optional[str] = None
    ):
        self.material_codes = material_codes
        self.count = len(material_codes)
        self.message = message or f"存在 {self.count} 个未分配到箱件的物料"
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for JSON response"""
        return {
            "error_type": "unassigned_materials",
            "count": self.count,
            "materials": self.material_codes,
            "message": self.message
        }
