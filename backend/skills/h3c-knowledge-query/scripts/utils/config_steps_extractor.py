"""
Press 配置步骤提取器

从 press_config_des 知识库搜索结果中提取结构化的配置步骤。

数据格式示例：
{
    "title": "ARP攻击防御/配置ARP自动扫描、固化功能/配置ARP固化功能",
    "content": "(1) 进入系统视图。\n**system-view**\n(2) 将设备上的动态ARP表项转化成静态ARP表项。\n**arp fixup**\n"
}


AI_FingerPrint_UUID: 20260428-mK8nT3wX
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class ConfigStep:
    """
    配置步骤数据类

    Attributes:
        step_number: 步骤编号（从 1 开始）
        action: 步骤描述（动作说明）
        command: 命令内容
        is_optional: 是否为可选步骤（包含"可选"标记）
        has_default: 是否包含缺省情况说明
        default_info: 缺省情况说明（如果有）
        note: 注意事项（如果有）
    """
    step_number: int
    action: str
    command: str
    is_optional: bool = False
    has_default: bool = False
    default_info: str = ""
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "step_number": self.step_number,
            "action": self.action,
            "command": self.command,
            "is_optional": self.is_optional,
            "has_default": self.has_default,
            "default_info": self.default_info,
            "note": self.note
        }


@dataclass
class ConfigStepsResult:
    """
    配置步骤提取结果

    Attributes:
        title: 配置标题（完整路径）
        category: 分类（从 title 中提取的第一部分）
        subcategory: 子分类（从 title 中提取的第二部分）
        function: 功能名称（从 title 中提取的第三部分）
        steps: 配置步骤列表
        total_steps: 总步骤数
        required_steps: 必需步骤数
        optional_steps: 可选步骤数
        has_notes: 是否包含注意事项
        raw_content: 原始内容
    """
    title: str
    steps: List[ConfigStep] = field(default_factory=list)
    category: str = ""
    subcategory: str = ""
    function: str = ""
    total_steps: int = 0
    required_steps: int = 0
    optional_steps: int = 0
    has_notes: bool = False
    raw_content: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "title": self.title,
            "category": self.category,
            "subcategory": self.subcategory,
            "function": self.function,
            "steps": [step.to_dict() for step in self.steps],
            "total_steps": self.total_steps,
            "required_steps": self.required_steps,
            "optional_steps": self.optional_steps,
            "has_notes": self.has_notes,
            "raw_content": self.raw_content
        }


class PressConfigStepsExtractor:
    """
    Press 配置步骤提取器

    从 press_config_des 知识库的搜索结果中提取结构化的配置步骤。
    """

    # 步骤格式：`(1) 描述\n**命令**`
    STEP_PATTERN = re.compile(
        r'\((\d+)\)\s*([^\n]+?)\n'  # (1) 描述
        r'\*\*([^*]+?)\*\*',  # **命令**
        re.MULTILINE
    )

    # 缺省情况模式
    DEFAULT_PATTERN = re.compile(
        r'缺省情况[^，。；；]*?[，。；；]?\s*([^。，；；]*?)[。，；；]?',
        re.IGNORECASE
    )

    # 注意事项模式（图片标记或文本）
    NOTE_PATTERN = re.compile(
        r'!\[注意\]\([^)]+\)|'
        r'注意[：:]\s*([^\n]+)'
    )

    @staticmethod
    def parse_title(title: str) -> Tuple[str, str, str]:
        """
        解析配置标题，提取分类、子分类和功能

        Args:
            title: 配置标题，格式为 "分类/子分类/功能"

        Returns:
            (category, subcategory, function) 元组
        """
        parts = title.split('/')
        if len(parts) >= 3:
            return parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            return parts[0], parts[1], ""
        elif len(parts) == 1:
            return parts[0], "", ""
        else:
            return "", "", ""

    @staticmethod
    def extract_steps(content: str) -> List[ConfigStep]:
        """
        从 content 字段中提取配置步骤

        Args:
            content: 配置内容，格式为 "(1) 描述\n**命令**"

        Returns:
            ConfigStep 对象列表
        """
        steps = []

        # 查找所有步骤
        matches = PressConfigStepsExtractor.STEP_PATTERN.findall(content)

        for step_num_str, action, command in matches:
            step_number = int(step_num_str)

            # 清理动作描述
            action = action.strip()

            # 检查是否为可选步骤
            is_optional = '可选' in action or '（可选）' in action or '(可选)' in action

            # 清理动作描述中的可选标记
            action_clean = re.sub(r'[（(]可选[）)]', '', action).strip()

            # 提取缺省情况和注意事项
            has_default, default_info, note = PressConfigStepsExtractor._extract_additional_info(
                content, step_number
            )

            step = ConfigStep(
                step_number=step_number,
                action=action_clean,
                command=command.strip(),
                is_optional=is_optional,
                has_default=has_default,
                default_info=default_info,
                note=note
            )
            steps.append(step)

        return steps

    @staticmethod
    def _extract_additional_info(content: str, step_number: int) -> Tuple[bool, str, str]:
        """
        提取步骤的附加信息（缺省情况和注意事项）

        Args:
            content: 完整内容
            step_number: 步骤编号

        Returns:
            (has_default, default_info, note) 元组
        """
        # 查找该步骤之后到下一个步骤之间的内容
        step_marker = f"({step_number})"
        next_step_marker = f"({step_number + 1})"

        step_start = content.find(step_marker)
        if step_start == -1:
            return False, "", ""

        step_end = content.find(next_step_marker, step_start)
        if step_end == -1:
            step_section = content[step_start:]
        else:
            step_section = content[step_start:step_end]

        # 提取缺省情况
        default_match = PressConfigStepsExtractor.DEFAULT_PATTERN.search(step_section)
        has_default = default_match is not None
        default_info = default_match.group(1).strip() if has_default else ""

        # 提取注意事项
        note_match = PressConfigStepsExtractor.NOTE_PATTERN.search(step_section)
        note = ""
        if note_match:
            # 如果是图片标记，返回标记；如果是文本，返回文本
            if note_match.group(0).startswith('!['):
                note = "image"
            else:
                note = note_match.group(1).strip()

        return has_default, default_info, note

    @staticmethod
    def extract_all(content: str, title: str = "") -> ConfigStepsResult:
        """
        提取所有配置步骤信息

        Args:
            content: 配置内容
            title: 配置标题（可选）

        Returns:
            ConfigStepsResult 对象
        """
        # 解析标题
        category, subcategory, function = PressConfigStepsExtractor.parse_title(title)

        # 提取步骤
        steps = PressConfigStepsExtractor.extract_steps(content)

        # 统计信息
        total_steps = len(steps)
        required_steps = sum(1 for s in steps if not s.is_optional)
        optional_steps = sum(1 for s in steps if s.is_optional)
        has_notes = any(s.note for s in steps)

        result = ConfigStepsResult(
            title=title,
            steps=steps,
            category=category,
            subcategory=subcategory,
            function=function,
            total_steps=total_steps,
            required_steps=required_steps,
            optional_steps=optional_steps,
            has_notes=has_notes,
            raw_content=content
        )

        return result

    @staticmethod
    def extract_commands_only(content: str) -> List[str]:
        """
        仅提取命令列表（不包含步骤描述）

        Args:
            content: 配置内容

        Returns:
            命令字符串列表
        """
        result = PressConfigStepsExtractor.extract_all(content)
        return [step.command for step in result.steps]

    @staticmethod
    def extract_commands_with_actions(content: str) -> List[Dict[str, str]]:
        """
        提取命令及对应的动作描述

        Args:
            content: 配置内容

        Returns:
            [{"action": "...", "command": "..."}] 列表
        """
        result = PressConfigStepsExtractor.extract_all(content)
        return [
            {"action": step.action, "command": step.command}
            for step in result.steps
        ]

    @staticmethod
    def format_steps_for_execution(result: ConfigStepsResult) -> str:
        """
        格式化步骤为可执行脚本格式

        Args:
            result: ConfigStepsResult 对象

        Returns:
            格式化的脚本字符串
        """
        lines = []
        lines.append(f"# {result.title}")
        lines.append("#" + "=" * 60)
        lines.append("")

        for step in result.steps:
            lines.append(f"# 步骤 {step.step_number}: {step.action}")
            if step.is_optional:
                lines.append("# (可选步骤)")
            if step.has_default:
                lines.append(f"# 缺省: {step.default_info}")
            lines.append(step.command)
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def extract_verification_commands(content: str) -> List[str]:
        """
        从配置步骤中提取验证命令（display 命令）

        Args:
            content: 配置内容

        Returns:
            display 命令列表
        """
        # 查找所有 display 开头的命令
        display_pattern = re.compile(r'\*\*(display\s+[^*]+?)\*\*')
        matches = display_pattern.findall(content)
        return matches


# 便捷函数
def extract_config_steps(content: str, title: str = "") -> Dict[str, Any]:
    """
    从 press_config_des 内容中提取配置步骤（便捷函数）

    Args:
        content: 配置内容
        title: 配置标题（可选）

    Returns:
        包含所有提取信息的字典
    """
    result = PressConfigStepsExtractor.extract_all(content, title)
    return result.to_dict()


def extract_commands_only(content: str) -> List[str]:
    """
    仅提取命令列表（便捷函数）

    Args:
        content: 配置内容

    Returns:
        命令字符串列表
    """
    return PressConfigStepsExtractor.extract_commands_only(content)


# 导出
__all__ = [
    "PressConfigStepsExtractor",
    "ConfigStep",
    "ConfigStepsResult",
    "extract_config_steps",
    "extract_commands_only"
]
