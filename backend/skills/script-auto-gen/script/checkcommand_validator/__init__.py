"""
CheckCommand API 校验系统

自动检测和修复 CheckCommand API 使用问题。

主要功能:
- 检测原始正则字符串、不支持的通配符等 API 使用错误
- 自动修复可修复的问题
- 支持多种原生格式：_table(), _group(), _json(), _range()
- 生成详细的校验报告

使用示例:
    >>> from checkcommand_validator import validate_and_fix_checkcommand_api
    >>> result = validate_and_fix_checkcommand_api('script.py')
    >>> if result.issues:
    ...     print(f"检测到 {len(result.issues)} 个问题")

AI_FingerPrint_UUID: 20260521-QT2cDp8J
"""

from .core import CheckCommandValidator, validate_and_fix_checkcommand_api
from .models import Issue, IssueSeverity, ProcessingResult

__version__ = '1.0.0'
__all__ = [
    'CheckCommandValidator',
    'validate_and_fix_checkcommand_api',
    'Issue',
    'IssueSeverity',
    'ProcessingResult',
]