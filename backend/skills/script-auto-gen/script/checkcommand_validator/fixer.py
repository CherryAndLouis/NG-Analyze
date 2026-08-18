"""
修复引擎

应用修复策略来修复检测到的问题。

AI_FingerPrint_UUID: 20260521-u7ZBnDSF
"""

from typing import List, Optional, Dict

from .models import Issue, FixResult, FixRecord
from .strategies import (
    FixStrategy,
    RawRegexStringFixStrategy,
    MetacharacterFixStrategy,
    JsonKeyFormatFixStrategy,
    RangeDecimalFixStrategy,
)


class Fixer:
    """问题修复引擎"""

    def __init__(self, auto_fix_level: str = 'moderate'):
        """
        初始化修复器

        Args:
            auto_fix_level: 自动修复级别
                - 'none': 不自动修复
                - 'conservative': 仅修复 100% 确定的问题
                - 'moderate': 修复简单问题
                - 'aggressive': 尝试修复更多问题
        """
        self.auto_fix_level = auto_fix_level
        self.strategies: Dict[str, FixStrategy] = self._load_strategies()

    def _load_strategies(self) -> Dict[str, FixStrategy]:
        """加载修复策略，建立问题类型到策略的映射"""
        return {
            'raw_regex_string': RawRegexStringFixStrategy(),
            'unsupported_metacharacters': MetacharacterFixStrategy(),
            'json_key_format': JsonKeyFormatFixStrategy(),
            'range_decimal': RangeDecimalFixStrategy(),
        }

    def fix(self, script_content: str, issues: List[Issue]) -> FixResult:
        """
        修复脚本中的问题

        Args:
            script_content: 脚本内容
            issues: 问题列表

        Returns:
            FixResult: 修复结果
        """
        result = FixResult(
            original_content=script_content,
            fixed_content=script_content,
            fix_records=[]
        )

        if not issues:
            return result

        # 按行号倒序处理，避免位置偏移
        sorted_issues = sorted(issues, key=lambda x: x.line_number, reverse=True)

        # 按类型分组，同类问题一起处理
        issues_by_type: Dict[str, List[Issue]] = {}
        for issue in sorted_issues:
            if issue.type not in issues_by_type:
                issues_by_type[issue.type] = []
            issues_by_type[issue.type].append(issue)

        # 逐个类型处理
        for issue_type, type_issues in issues_by_type.items():
            strategy = self.strategies.get(issue_type)

            if not strategy:
                continue

            # 逐个问题修复
            for issue in type_issues:
                if not self._should_fix(issue):
                    continue

                if not strategy.can_fix(issue):
                    continue

                # 应用修复
                fix_record = strategy.fix(result.fixed_content, issue)
                if fix_record and fix_record.success and fix_record.after:
                    # fix_record.after 现在包含修复后的完整内容
                    result.fixed_content = fix_record.after
                    result.fix_records.append(fix_record)

        return result

    def _should_fix(self, issue: Issue) -> bool:
        """
        判断是否应该修复该问题

        Args:
            issue: 问题对象

        Returns:
            bool: 是否应该修复
        """
        if not issue.auto_fixable:
            return False

        if self.auto_fix_level == 'none':
            return False
        elif self.auto_fix_level == 'conservative':
            # 仅修复 100% 确定的问题
            return issue.type in ['raw_regex_string', 'json_key_format', 'range_decimal']
        elif self.auto_fix_level == 'moderate':
            return True
        elif self.auto_fix_level == 'aggressive':
            return True
        else:
            return False

    def add_strategy(self, strategy: FixStrategy) -> None:
        """
        添加自定义修复策略

        Args:
            strategy: 修复策略实例
        """
        self.strategies[strategy.get_strategy_name()] = strategy