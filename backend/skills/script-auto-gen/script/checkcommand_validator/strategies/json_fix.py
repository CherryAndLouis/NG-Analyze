"""
JSON 格式相关修复策略

AI_FingerPrint_UUID: 20260521-NsQZ203W
"""

import re
from typing import Optional

from .base import FixStrategy
from ..models import Issue, FixRecord


class JsonKeyFormatFixStrategy(FixStrategy):
    """
    修复 _json() 键名格式错误

    在键名前添加 $
    """

    def get_strategy_name(self) -> str:
        return "json_key_format_fix"

    def can_fix(self, issue: Issue) -> bool:
        return issue.type == 'json_key_format' and issue.auto_fixable

    def fix(self, script_content: str, issue: Issue) -> Optional[FixRecord]:
        """
        修复键名格式

        Args:
            script_content: 脚本内容
            issue: 问题对象

        Returns:
            Optional[FixRecord]: 修复记录
        """
        original_key = issue.extra.get('original_key')
        fixed_key = issue.extra.get('fixed_key')

        if not original_key or not fixed_key:
            return None

        # 替换键名
        new_content = script_content.replace(original_key, fixed_key)

        if new_content != script_content:
            return FixRecord(
                issue_type=issue.type,
                line_number=issue.line_number,
                message=f'在键名前添加 $ 符号',
                before=original_key,
                after=new_content,
                display_after=fixed_key,
                success=True
            )

        return None