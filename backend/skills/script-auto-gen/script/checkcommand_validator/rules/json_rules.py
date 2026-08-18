"""
_json() 格式相关检测规则

检测 _json() 函数使用问题。

AI_FingerPrint_UUID: 20260521-P3fz3PQf
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class JsonKeyFormatRule(DetectionRule):
    """
    检测 _json() 键名格式错误

    规则：键名必须以 $ 开头
    """

    def get_rule_name(self) -> str:
        return "json_key_format"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _json(...)
        pattern = re.compile(r'_json\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)
            params = [p.strip() for p in content.split(',') if p.strip()]

            for param in params:
                if '=' in param:
                    key, _ = param.split('=', 1)
                    key = key.strip()

                    # 检查是否以 $ 开头
                    if not key.startswith('$'):
                        line_number = self._get_line_number(script_content, match.start())
                        fixed_key = f'${key}'

                        issues.append(Issue(
                            type=self.get_rule_name(),
                            severity=IssueSeverity.ERROR,
                            auto_fixable=True,
                            line_number=line_number,
                            message=f'_json() 键名 "{key}" 必须以 $ 开头',
                            suggestion=f'将 {key} 改为 {fixed_key}',
                            code_snippet=self._extract_code_snippet(script_content, match.start()),
                            before=key,
                            after=fixed_key,
                            extra={'original_key': key, 'fixed_key': fixed_key}
                        ))

        return issues


class JsonPathFormatRule(DetectionRule):
    """
    检测 _json() 路径格式错误

    规则：路径应使用点分隔符，不支持中括号格式
    """

    def get_rule_name(self) -> str:
        return "json_path_format"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 匹配 _json(...) 中包含中括号的路径
        pattern = re.compile(r'_json\((.*?)\)', re.DOTALL)

        for match in pattern.finditer(script_content):
            content = match.group(1)

            # 检测中括号格式
            bracket_pattern = re.compile(r'\$\w+\["[^"]+"\]|\$\w+\[[\d]+\]')

            for bracket_match in bracket_pattern.finditer(content):
                line_number = self._get_line_number(script_content, match.start())
                bad_path = bracket_match.group(0)

                # 转换为点分隔符格式
                fixed_path = re.sub(r'\["([^"]+)"\]', r'.\1', bad_path)
                fixed_path = re.sub(r'\[(\d+)\]', r'[\1]', fixed_path)

                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=True,
                    line_number=line_number,
                    message=f'_json() 路径格式错误: "{bad_path}"，应使用点分隔符',
                    suggestion=f'使用点分隔符代替中括号: {fixed_path}',
                    code_snippet=self._extract_code_snippet(script_content, match.start()),
                    before=bad_path,
                    after=fixed_path
                ))

        return issues