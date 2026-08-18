"""
_group() 格式相关检测规则

检测 _group() 函数使用问题。

AI_FingerPrint_UUID: 20260521-Im9F7DAm
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class GroupFlagWarningRule(DetectionRule):
    """
    检测 _group() 缺少 flag 参数

    规则：建议添加 flag 参数（flag=blank_line 或 flag=indent）
    """

    def get_rule_name(self) -> str:
        return "group_flag_warning"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _group(...)
        pattern = re.compile(r'_group\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)
            params = [p.strip() for p in content.split(',') if p.strip()]

            # 检查是否有 flag 参数
            has_flag = any(p.startswith('flag=') for p in params)

            if not has_flag:
                line_number = self._get_line_number(script_content, match.start())
                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.WARNING,
                    auto_fixable=False,
                    line_number=line_number,
                    message='_group() 建议添加 flag 参数',
                    suggestion='添加 flag=blank_line 或 flag=indent 参数以明确分隔方式',
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=match.group(0)
                ))

        return issues