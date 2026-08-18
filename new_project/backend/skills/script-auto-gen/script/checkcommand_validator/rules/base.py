"""
检测规则基类

所有检测规则都需要继承这个基类。

AI_FingerPrint_UUID: 20260521-VdL3yVa9
AI_FingerPrint_Update: 20260522-Solution1-ParenCounting
"""

from abc import ABC, abstractmethod
from typing import List
import re
import logging

from ..models import Issue

logger = logging.getLogger(__name__)


class DetectionRule(ABC):
    """检测规则基类"""

    @abstractmethod
    def get_rule_name(self) -> str:
        """获取规则名称"""
        pass

    @abstractmethod
    def detect(self, script_content: str) -> List[Issue]:
        """
        检测脚本中的问题

        Args:
            script_content: 脚本内容

        Returns:
            List[Issue]: 检测到的问题列表
        """
        pass

    def _get_line_number(self, script_content: str, position: int) -> int:
        """
        根据字符位置获取行号（优化版，使用缓存）

        Args:
            script_content: 脚本内容
            position: 字符位置

        Returns:
            int: 行号（从1开始）
        """
        if not hasattr(self, '_newline_positions'):
            self._newline_positions = [i for i, c in enumerate(script_content) if c == '\n']

        import bisect
        line_num = bisect.bisect_right(self._newline_positions, position) + 1
        return line_num

    def _extract_code_snippet(self, script_content: str, position: int, context_lines: int = 2) -> str:
        """
        提取代码片段

        Args:
            script_content: 脚本内容
            position: 字符位置
            context_lines: 上下文行数

        Returns:
            str: 代码片段
        """
        lines = script_content.split('\n')
        line_num = self._get_line_number(script_content, position)

        start = max(0, line_num - context_lines - 1)
        end = min(len(lines), line_num + context_lines)

        snippet_lines = []
        for i in range(start, end):
            prefix = ">>> " if i == line_num - 1 else "    "
            snippet_lines.append(f"{prefix}{lines[i]}")

        return '\n'.join(snippet_lines)

    def _find_checkcommand_calls(self, script_content: str) -> List[dict]:
        """
        查找所有 CheckCommand 调用（支持任意层级嵌套括号）

        使用括号计数法，从 CheckCommand( 开始逐字符扫描，
        直到找到匹配的结束括号。

        Args:
            script_content: 脚本内容

        Returns:
            List[dict]: CheckCommand 调用信息列表
            [{
                'position': 起始位置,
                'line_number': 起始行号,
                'content': 完整调用内容
            }, ...]
        """
        calls = []

        # 步骤1: 找到所有 CheckCommand( 的起始位置
        start_pattern = re.compile(r'gl\.\w+\.CheckCommand\s*\(', re.DOTALL)

        for match in start_pattern.finditer(script_content):
            start_pos = match.start()

            # 步骤2: 从 ( 后开始扫描
            pos = match.end()
            paren_count = 1  # 已匹配一个左括号

            # 步骤3: 括号计数扫描
            while pos < len(script_content) and paren_count > 0:
                char = script_content[pos]

                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1

                pos += 1

            # 步骤4: 如果找到了完整的匹配
            if paren_count == 0:
                # 提取完整内容 (从 CheckCommand 开始到最后的 )
                full_match = script_content[start_pos:pos]
                line_number = self._get_line_number(script_content, start_pos)

                calls.append({
                    'position': start_pos,
                    'line_number': line_number,
                    'content': full_match
                })
            else:
                # 未找到匹配的右括号（代码语法错误）
                # 记录警告但不阻塞
                logger.warning(
                    f"未找到匹配的右括号 (Line {self._get_line_number(script_content, start_pos)})"
                )

        return calls