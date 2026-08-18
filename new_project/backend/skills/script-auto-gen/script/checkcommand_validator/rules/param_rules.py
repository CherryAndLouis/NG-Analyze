"""
参数相关检测规则

检测 CheckCommand 参数缺失或错误问题。

AI_FingerPrint_UUID: 20260521-Qk6haBgj
"""

import re
from typing import List

from .base import DetectionRule
from ..models import Issue, IssueSeverity


class MissingCmdParameterRule(DetectionRule):
    """
    检测缺失 cmd 参数

    规则：CheckCommand 调用必须包含 cmd 参数
    """

    def get_rule_name(self) -> str:
        return "missing_cmd_parameter"

    def detect(self, script_content: str) -> List[Issue]:
        issues = []

        # 查找所有 CheckCommand 调用
        calls = self._find_checkcommand_calls(script_content)

        for call in calls:
            content = call['content']
            line_number = call['line_number']

            # 检查是否包含 cmd 参数
            if 'cmd=' not in content:
                issues.append(Issue(
                    type=self.get_rule_name(),
                    severity=IssueSeverity.ERROR,
                    auto_fixable=False,
                    line_number=line_number,
                    message="CheckCommand 调用缺少 cmd 参数",
                    suggestion="添加 cmd='命令' 参数",
                    code_snippet=self._extract_code_snippet(script_content, call['position']),
                    before=content,
                    after=content[:-1] + ", cmd='<命令>')"
                ))

        return issues