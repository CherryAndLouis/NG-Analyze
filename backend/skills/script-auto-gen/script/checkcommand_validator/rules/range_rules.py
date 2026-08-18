"""
_range() 格式相关检测规则

检测 _range() 函数使用问题。

AI_FingerPrint_UUID: 20260521-QdbxOY12
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class RangeDecimalRule(DetectionRule):
    """
    检测 _range() 包含小数

    规则：_range() 括号内只能是整数，不能带小数点
    """

    def get_rule_name(self) -> str:
        return "range_decimal"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _range(...)
        pattern = re.compile(r'_range\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)

            # 检查参数中是否包含小数
            decimal_pattern = re.compile(r'\b\d+\.\d+\b')

            for dec_match in decimal_pattern.finditer(content):
                decimal_value = dec_match.group(0)
                line_number = self._get_line_number(script_content, match.start())
                int_value = str(int(float(decimal_value)))

                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=True,
                    line_number=line_number,
                    message=f'_range() 括号内只能是整数，不能带小数点: {decimal_value}',
                    suggestion=f'转换为整数: {int_value} 或调整范围',
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=decimal_value,
                    after=int_value,
                    extra={'original_value': decimal_value, 'fixed_value': int_value}
                ))

        return issues


class RangeParamCountRule(DetectionRule):
    """
    检测 _range() 参数个数错误

    规则：_range() 必须有且只有 2 个参数
    """

    def get_rule_name(self) -> str:
        return "range_param_count"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _range(...)
        pattern = re.compile(r'_range\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)
            params = [p.strip() for p in content.split(',') if p.strip()]

            if len(params) != 2:
                line_number = self._get_line_number(script_content, match.start())
                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=False,
                    line_number=line_number,
                    message=f'_range() 必须有且只有 2 个参数，当前为 {len(params)} 个',
                    suggestion='检查参数个数，应为 _range(min, max)',
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=match.group(0)
                ))

        return issues