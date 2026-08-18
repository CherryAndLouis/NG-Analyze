"""
检测引擎

负责运行所有检测规则并收集问题。

AI_FingerPrint_UUID: 20260521-IwJ7c3fX
"""

from typing import List

from .models import Issue
from .rules import (
    DetectionRule,
    RawRegexStringRule,
    UnsupportedMetacharactersRule,
    MissingCmdParameterRule,
    TableParamCountRule,
    TableHeaderSpaceRule,
    GroupFlagWarningRule,
    JsonKeyFormatRule,
    JsonPathFormatRule,
    RangeDecimalRule,
    RangeParamCountRule,
)


class Detector:
    """检测引擎 - 运行所有检测规则"""

    def __init__(self):
        """初始化检测器，加载所有规则"""
        self.rules: List[DetectionRule] = self._load_rules()

    def _load_rules(self) -> List[DetectionRule]:
        """加载所有检测规则"""
        return [
            # 正则相关规则
            RawRegexStringRule(),
            UnsupportedMetacharactersRule(),

            # 参数相关规则
            MissingCmdParameterRule(),

            # _table 格式规则
            TableParamCountRule(),
            TableHeaderSpaceRule(),

            # _group 格式规则
            GroupFlagWarningRule(),

            # _json 格式规则
            JsonKeyFormatRule(),
            JsonPathFormatRule(),

            # _range 格式规则
            RangeDecimalRule(),
            RangeParamCountRule(),
        ]

    def detect(self, script_content: str) -> List[Issue]:
        """
        运行所有检测规则

        Args:
            script_content: 脚本内容

        Returns:
            List[Issue]: 检测到的所有问题
        """
        all_issues = []

        for rule in self.rules:
            try:
                issues = rule.detect(script_content)
                all_issues.extend(issues)
            except Exception as e:
                # 规则执行出错不应中断整个检测流程
                print(f"警告: 规则 {rule.get_rule_name()} 执行失败: {e}")

        return all_issues

    def add_rule(self, rule: DetectionRule) -> None:
        """
        添加自定义检测规则

        Args:
            rule: 检测规则实例
        """
        self.rules.append(rule)

    def remove_rule(self, rule_name: str) -> bool:
        """
        移除指定名称的规则

        Args:
            rule_name: 规则名称

        Returns:
            bool: 是否成功移除
        """
        for i, rule in enumerate(self.rules):
            if rule.get_rule_name() == rule_name:
                self.rules.pop(i)
                return True
        return False