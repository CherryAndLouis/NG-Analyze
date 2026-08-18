"""
CheckCommand API 校验系统 - 数据模型

定义系统中使用的所有数据结构。

AI_FingerPrint_UUID: 20260521-uKPF3hCv
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum


class IssueSeverity(Enum):
    """问题严重级别"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Issue:
    """
    检测到的问题

    Attributes:
        type: 问题类型标识
        severity: 严重级别
        auto_fixable: 是否可以自动修复
        line_number: 所在行号
        message: 问题描述
        suggestion: 修复建议
        code_snippet: 相关代码片段
        before: 修复前的值（用于显示）
        after: 修复后的值（用于显示）
        extra: 额外信息（特定规则需要）
    """
    type: str
    severity: IssueSeverity
    auto_fixable: bool
    line_number: int
    message: str
    suggestion: Optional[str] = None
    code_snippet: Optional[str] = None
    before: Optional[str] = None
    after: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FixRecord:
    """
    修复记录

    Attributes:
        issue_type: 问题类型
        line_number: 所在行号
        message: 修复描述
        before: 修复前的代码（用于显示）
        after: 修复后的完整内容
        success: 是否修复成功
        display_after: 修复后的代码片段（用于显示）
    """
    issue_type: str
    line_number: int
    message: str
    before: str
    after: str
    success: bool = True
    display_after: Optional[str] = None


@dataclass
class ClassificationResult:
    """
    分类结果

    Attributes:
        auto_fixable: 可以自动修复的问题
        need_manual: 需要手动处理的问题
        warnings: 警告信息
        by_type: 按类型分组的问题
    """
    auto_fixable: List[Issue] = field(default_factory=list)
    need_manual: List[Issue] = field(default_factory=list)
    warnings: List[Issue] = field(default_factory=list)
    by_type: Dict[str, List[Issue]] = field(default_factory=dict)


@dataclass
class FixResult:
    """
    修复结果

    Attributes:
        original_content: 原始内容
        fixed_content: 修复后的内容
        fix_records: 修复记录列表
    """
    original_content: str
    fixed_content: str
    fix_records: List[FixRecord] = field(default_factory=list)


@dataclass
class SyntaxError:
    """语法错误"""
    line: int
    offset: int
    message: str


@dataclass
class ValidationResult:
    """
    验证结果

    Attributes:
        is_valid: 是否通过验证
        syntax_errors: 语法错误列表
        remaining_issues: 修复后剩余的问题
    """
    is_valid: bool
    syntax_errors: List[SyntaxError] = field(default_factory=list)
    remaining_issues: List[Issue] = field(default_factory=list)


@dataclass
class ProcessingResult:
    """
    处理结果（完整的校验和修复结果）

    Attributes:
        success: 是否成功处理
        message: 结果消息
        original_content: 原始内容
        fixed_content: 修复后的内容
        issues: 检测到的所有问题
        fix_records: 修复记录
        classification: 分类结果
        validation: 验证结果
    """
    success: bool
    message: str
    original_content: str
    fixed_content: str
    issues: List[Issue] = field(default_factory=list)
    fix_records: List[FixRecord] = field(default_factory=list)
    classification: Optional[ClassificationResult] = None
    validation: Optional[ValidationResult] = None

    @property
    def is_modified(self) -> bool:
        """是否发生了修改"""
        return self.original_content != self.fixed_content

    @property
    def has_errors(self) -> bool:
        """是否有未修复的错误"""
        if self.validation and not self.validation.is_valid:
            return True
        return any(i.severity == IssueSeverity.ERROR and not i.auto_fixable for i in self.issues)
