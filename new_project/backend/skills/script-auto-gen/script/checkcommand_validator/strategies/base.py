"""
修复策略基类

所有修复策略都需要继承这个基类。


AI_FingerPrint_UUID: 20260521-hPyn5KQM
"""

from abc import ABC, abstractmethod
from typing import Optional

from ..models import Issue, FixRecord


class FixStrategy(ABC):
    """修复策略基类"""

    @abstractmethod
    def get_strategy_name(self) -> str:
        """获取策略名称"""
        pass

    @abstractmethod
    def can_fix(self, issue: Issue) -> bool:
        """
        判断是否可以修复该问题

        Args:
            issue: 问题对象

        Returns:
            bool: 是否可以修复
        """
        pass

    @abstractmethod
    def fix(self, script_content: str, issue: Issue) -> Optional[FixRecord]:
        """
        修复问题

        Args:
            script_content: 脚本内容
            issue: 要修复的问题

        Returns:
            Optional[FixRecord]: 修复记录，如果无法修复则返回 None
        """
        pass

    def _find_line_start(self, content: str, line_number: int) -> int:
        """
        找到指定行的起始位置

        Args:
            content: 脚本内容
            line_number: 行号（从1开始）

        Returns:
            int: 行起始位置
        """
        lines = content.split('\n')
        position = 0
        for i in range(line_number - 1):
            position += len(lines[i]) + 1  # +1 for newline
        return position

    def _find_line_end(self, content: str, line_number: int) -> int:
        """
        找到指定行的结束位置

        Args:
            content: 脚本内容
            line_number: 行号（从1开始）

        Returns:
            int: 行结束位置（不包括换行符）
        """
        lines = content.split('\n')
        position = 0
        for i in range(line_number):
            position += len(lines[i]) + 1
        return position - 1