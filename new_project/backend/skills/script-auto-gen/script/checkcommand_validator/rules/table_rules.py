"""
_table() 格式相关检测规则

检测 _table() 函数使用问题。





AI_FingerPrint_UUID: 20260521-IapF44xT
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class TableParamCountRule(DetectionRule):
    """
    检测 _table() 参数个数错误

    规则：_table() 参数个数必须为偶数且不少于 4 个
    """

    def get_rule_name(self) -> str:
        return "table_param_count"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _table(...)
        pattern = re.compile(r'_table\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)

            # 移除注释和空格
            params = [p.strip() for p in content.split(',')
                     if p.strip() and not p.strip().startswith('#')]

            # 检查参数个数
            if len(params) % 2 != 0:
                line_number = self._get_line_number(script_content, match.start())
                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=False,
                    line_number=line_number,
                    message=f"_table() 参数个数必须为偶数，当前为 {len(params)} 个",
                    suggestion="检查 _table() 参数格式，应为: _table(列1, 列2, 值1, 值2, ...)",
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=match.group(0)
                ))
            elif len(params) < 4:
                line_number = self._get_line_number(script_content, match.start())
                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=False,
                    line_number=line_number,
                    message=f"_table() 参数个数不少于 4 个，当前为 {len(params)} 个",
                    suggestion="_table() 至少需要 4 个参数（2 列 + 2 个值）",
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=match.group(0)
                ))

        return issues


class TableHeaderSpaceRule(DetectionRule):
    """
    检测 _table() 列名包含空格但未使用 table_header

    规则：如果列名包含空格，需要使用 table_header 参数
    """

    def get_rule_name(self) -> str:
        return "table_header_space"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 检查是否有 table_header 参数
        has_table_header = bool(re.search(r'table_header\s*=', script_content))

        # 匹配 _table(...)
        pattern = re.compile(r'_table\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)
            params = [p.strip() for p in content.split(',') if p.strip()]

            if len(params) < 4:
                continue

            # 检查前一半（列名）是否包含空格
            col_count = len(params) // 2
            column_names = params[:col_count]

            for col_name in column_names:
                if ' ' in col_name and not has_table_header:
                    line_number = self._get_line_number(script_content, match.start())
                    issues.append(Issue(
                        type=self.get_rule_name(),
                        severity=IssueSeverity.ERROR,
                        auto_fixable=False,
                        line_number=line_number,
                        message=f'列名 "{col_name}" 包含空格，需要使用 table_header 参数',
                        suggestion=f'添加 table_header 参数或在检查命令中指定包含空格的列名',
                        code_snippet=self._extract_code_snippet(script_content, match.start()),
                        extra={'column_name': col_name}
                    ))

        return issues