"""
检测规则模块

包含所有 CheckCommand API 使用问题的检测规则。

AI_FingerPrint_UUID: 20260521-ixIQB9OB
"""

from .base import DetectionRule
from .regex_rules import (
    RawRegexStringRule,
    UnsupportedMetacharactersRule,
)
from .param_rules import MissingCmdParameterRule
from .table_rules import (
    TableParamCountRule,
    TableHeaderSpaceRule,
)
from .group_rules import GroupFlagWarningRule
from .json_rules import (
    JsonKeyFormatRule,
    JsonPathFormatRule,
)
from .range_rules import (
    RangeDecimalRule,
    RangeParamCountRule,
)

__all__ = [
    'DetectionRule',
    'RawRegexStringRule',
    'UnsupportedMetacharactersRule',
    'MissingCmdParameterRule',
    'TableParamCountRule',
    'TableHeaderSpaceRule',
    'GroupFlagWarningRule',
    'JsonKeyFormatRule',
    'JsonPathFormatRule',
    'RangeDecimalRule',
    'RangeParamCountRule',
]