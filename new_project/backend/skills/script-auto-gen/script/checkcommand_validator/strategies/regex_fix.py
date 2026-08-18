"""
正则表达式相关修复策略

AI_FingerPrint_UUID: 20260521-pZr19fZS
"""

import re
from typing import Optional, List, Tuple
import dataclasses

from .base import FixStrategy
from ..models import Issue, FixRecord


@dataclasses.dataclass
class PatternDefinition:
    """Pattern 变量定义"""
    var_name: str
    pattern: str
    line_number: int


class RawRegexStringFixStrategy(FixStrategy):
    """
    修复原始正则字符串问题

    将 r'...' 转换为 pattern 变量定义方式
    """

    def get_strategy_name(self) -> str:
        return "raw_regex_string_fix"

    def can_fix(self, issue: Issue) -> bool:
        return issue.type == 'raw_regex_string' and issue.auto_fixable

    def fix(self, script_content: str, issue: Issue) -> Optional[FixRecord]:
        """
        修复原始正则字符串

        Args:
            script_content: 脚本内容
            issue: 问题对象

        Returns:
            Optional[FixRecord]: 修复记录
        """
        raw_pattern = issue.extra.get('raw_pattern')
        if not raw_pattern:
            return None

        # 查找并替换所有该原始正则字符串
        pattern_regex = re.compile(r"r['\"]" + re.escape(raw_pattern) + r"['\"]")

        if not pattern_regex.search(script_content):
            return None

        # 生成一个唯一的 pattern 变量名
        # 我们需要知道当前脚本中已有的 pattern 变量数量
        existing_pattern_count = len(re.findall(r'\bpattern\d+\s*=', script_content))
        pattern_var = f'pattern{existing_pattern_count + 1}'

        # 替换原始正则字符串为变量引用
        new_content = pattern_regex.sub(pattern_var, script_content)

        # 添加 import re（如果不存在）
        if 'import re' not in new_content:
            # 找到第一个 import 语句后添加
            import_pattern = re.compile(r'^(import\s+\w+)', re.MULTILINE)
            match = import_pattern.search(new_content)
            if match:
                new_content = import_pattern.sub(
                    f'import re\n{match.group(1)}',
                    new_content,
                    count=1
                )
            else:
                # 如果没有 import 语句，在文件开头添加
                new_content = f'import re\n\n{new_content}'

        # 在类定义前添加 pattern 定义（模块级别）
        class_pattern = re.compile(r'^class\s+\w+:', re.MULTILINE)
        match = class_pattern.search(new_content)

        if match:
            insert_pos = match.start()

            # 找到插入位置的缩进（应该是模块级别，无缩进）
            lines_before = new_content[:insert_pos].split('\n')
            indent = ''  # 模块级别不需要缩进

            pattern_def = f'\n{indent}{pattern_var} = re.compile(r\'{raw_pattern}\')\n'

            new_content = new_content[:insert_pos] + pattern_def + new_content[insert_pos:]

            return FixRecord(
                issue_type=issue.type,
                line_number=issue.line_number,
                message=f'将原始正则字符串转换为 {pattern_var} 变量',
                before=f"r'{raw_pattern}'",
                after=new_content,
                display_after=pattern_var,
                success=True
            )

        return None


class MetacharacterFixStrategy(FixStrategy):
    """
    修复不支持的通配符

    将 * 和 ? 转换为正则表达式 .*
    """

    def get_strategy_name(self) -> str:
        return "metacharacter_fix"

    def can_fix(self, issue: Issue) -> bool:
        return issue.type == 'unsupported_metacharacters' and issue.auto_fixable

    def fix(self, script_content: str, issue: Issue) -> Optional[FixRecord]:
        """
        修复通配符

        Args:
            script_content: 脚本内容
            issue: 问题对象

        Returns:
            Optional[FixRecord]: 修复记录
        """
        content = issue.extra.get('content')
        if not content:
            return None

        # 转换通配符
        fixed_content = content.replace('*', '.*').replace('?', '.')

        # 替换字符串
        old_string = f"'{content}'"
        new_string = f"'{fixed_content}'"
        if old_string not in script_content:
            old_string = f'"{content}"'
            new_string = f'"{fixed_content}"'

        if old_string in script_content:
            new_content = script_content.replace(old_string, new_string)

            return FixRecord(
                issue_type=issue.type,
                line_number=issue.line_number,
                message=f'将通配符转换为正则表达式',
                before=old_string,
                after=new_content,
                display_after=new_string,
                success=True
            )

        return None