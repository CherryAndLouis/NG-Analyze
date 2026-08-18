"""
分类器

将检测到的问题按严重级别和可修复性进行分类。


AI_FingerPrint_UUID: 20260521-p8gaV8e9
"""

from collections import defaultdict
from typing import Dict, List

from .models import Issue, ClassificationResult


class Classifier:
    """问题分类器"""

    def __init__(self):
        pass

    def classify(self, issues: List[Issue]) -> ClassificationResult:
        """
        对问题进行分类

        Args:
            issues: 问题列表

        Returns:
            ClassificationResult: 分类结果
        """
        result = ClassificationResult()

        for issue in issues:
            # 按可修复性分类
            if issue.auto_fixable:
                result.auto_fixable.append(issue)
            else:
                result.need_manual.append(issue)

            # 按严重级别分类（警告单独列出）
            if issue.severity.value == 'warning':
                result.warnings.append(issue)

            # 按类型分组
            if issue.type not in result.by_type:
                result.by_type[issue.type] = []
            result.by_type[issue.type].append(issue)

        return result

    def get_fixable_count(self, issues: List[Issue]) -> int:
        """获取可修复的问题数量"""
        return sum(1 for i in issues if i.auto_fixable)

    def get_error_count(self, issues: List[Issue]) -> int:
        """获取错误数量"""
        return sum(1 for i in issues if i.severity.value == 'error')

    def get_warning_count(self, issues: List[Issue]) -> int:
        """获取警告数量"""
        return sum(1 for i in issues if i.severity.value == 'warning')