"""
正则表达式相关检测规则

检测 expect/not_expect 中正则表达式使用问题。

AI_FingerPrint_UUID: 20260521-7TBfCi1c
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class RawRegexStringRule(DetectionRule):
    """
    检测原始正则字符串

    规则：expect/not_expect 中包含 r'...' 格式的正则字符串，
          但不是 re.compile 对象
    """

    def get_rule_name(self) -> str:
        return "raw_regex_string"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 expect=[...] 或 not_expect=[...] 中的内容
        param_pattern = re.compile(
            r'(expect|not_expect)\s*=\s*\[(.*?)\]',
            re.DOTALL
        )

        for match in param_pattern.finditer(script_content):
            param_name = match.group(1)
            param_value = match.group(2)

            # 如果已经包含 re.compile，跳过
            if 're.compile' in param_value:
                continue

            # 检测原始正则字符串 r'...' 或 r"..."
            # 标记所有原始字符串，因为它们应该使用 re.compile() 或普通字符串
            raw_regex_pattern = re.compile(r"\br['\"]([^'\"]+)['\"]")

            for regex_match in raw_regex_pattern.finditer(param_value):
                raw_pattern = regex_match.group(1)
                line_number = self._get_line_number(script_content, match.start() + regex_match.start())

                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=True,
                    line_number=line_number,
                    message=f"{param_name} 包含原始正则字符串，应使用 re.compile 对象",
                    suggestion=f"将 r'{raw_pattern}' 转换为 pattern 变量定义",
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=f"r'{raw_pattern}'",
                    after=f"patternX",
                    extra={
                        'param_name': param_name,
                        'raw_pattern': raw_pattern
                    }
                ))

        return issues


class UnsupportedMetacharactersRule(DetectionRule):
    """
    检测不支持的通配符

    规则：expect/not_expect 中包含 * 或 ? 等通配符，
          但不是 re.compile 对象
    """

    def get_rule_name(self) -> str:
        return "unsupported_metacharacters"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 expect=[...] 或 not_expect=[...] 中的内容
        param_pattern = re.compile(
            r'(expect|not_expect)\s*=\s*\[(.*?)\]',
            re.DOTALL
        )

        for match in param_pattern.finditer(script_content):
            param_name = match.group(1)
            param_value = match.group(2)

            # 如果已经包含 re.compile，跳过
            if 're.compile' in param_value:
                continue

            # 提取字符串内容
            string_pattern = re.compile(r"['\"]([^'\"]*[*?][^'\"]*)['\"]")

            for string_match in string_pattern.finditer(param_value):
                content = string_match.group(1)

                # 检查是否包含通配符
                if '*' in content or '?' in content:
                    line_number = self._get_line_number(script_content, match.start())

                    issues.append(Issue(
                        type=self.get_rule_name(),
                        severity=IssueSeverity.ERROR,
                        auto_fixable=True,
                        line_number=line_number,
                        message=f"{param_name} 包含不支持的通配符 (* 或 ?)，应使用正则表达式",
                        suggestion=f"将 * 替换为 .*，? 替换为 .，并使用 re.compile",
                        code_snippet=self._extract_code_snippet(script_content, match.start()),
                        before=f"'{content}'",
                        after=f"re.compile(r'{content.replace('*', '.*').replace('?', '.')}')",
                        extra={
                            'param_name': param_name,
                            'content': content
                        }
                    ))

        return issues