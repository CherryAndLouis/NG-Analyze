"""
Range 格式相关修复策略

AI_FingerPrint_UUID: 20260521-PW6yCAUB
"""

import re
from typing import Optional

from .base import FixStrategy
from ..models import Issue, FixRecord


class RangeDecimalFixStrategy(FixStrategy):
    """
    修复 _range() 包含小数

    转换为整数
    """

    def get_strategy_name(self) -> str:
        return "range_decimal_fix"

    def can_fix(self, issue: Issue) -> bool:
        return issue.type == 'range_decimal' and issue.auto_fixable

    def fix(self, script_content: str, issue: Issue) -> Optional[FixRecord]:
        """
        修复小数问题

        Args:
            script_content: 脚本内容
            issue: 问题对象

        Returns:
            Optional[FixRecord]: 修复记录
        """
        original_value = issue.extra.get('original_value')
        fixed_value = issue.extra.get('fixed_value')

        if not original_value or not fixed_value:
            return None

        # 替换小数值
        new_content = script_content.replace(original_value, fixed_value)

        if new_content != script_content:
            return FixRecord(
                issue_type=issue.type,
                line_number=issue.line_number,
                message=f'将小数 {original_value} 转换为整数 {fixed_value}',
                before=original_value,
                after=new_content,
                display_after=fixed_value,
                success=True
            )

        return None