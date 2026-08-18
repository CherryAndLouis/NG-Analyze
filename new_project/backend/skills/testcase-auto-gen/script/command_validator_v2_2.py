#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令验证器 v2.2

检查生成的测试用例中的命令是否都在H3C手册中

AI_FingerPrint_UUID: 20260415-tyE1XmGU
"""

import re
from verification_command_retriever import VerificationCommandRetriever

class CommandValidator:
    """命令验证器"""

    def __init__(self):
        self.retriever = VerificationCommandRetriever()
        self.all_valid_commands = self._load_all_valid_commands()
        self.common_commands = self._load_common_commands()

    def _load_all_valid_commands(self):
        """加载所有有效的验证命令"""
        # 从映射表中提取所有命令
        mapping_data = self.retriever.mapping_data
        pattern = r'- `([^`]+)`'
        commands = re.findall(pattern, mapping_data)
        return set(commands)

    def _load_common_commands(self):
        """加载通用命令（在典型验证流程中常用）"""
        return {
            'display fib',
            'display ipv6 fib',
            'display fib vpn-instance',
            'display ip routing-table',
            'display ipv6 routing-table',
            'display interface',
            'display interface brief',
            'display current-configuration',
            'display saved-configuration'
        }

    def validate_testcase(self, testcase_text):
        """
        验证测试用例中的命令

        Args:
            testcase_text: 测试用例文本

        Returns:
            dict: {
                'valid': True/False,
                'invalid_commands': ['command1', 'command2'],
                'suggestions': {'command1': 'suggested_command'},
                'total_commands': int,
                'invalid_count': int
            }
        """
        # 提取测试用例中的所有display命令
        display_commands = self._extract_display_commands(testcase_text)

        # 验证每个命令
        invalid_commands = []
        for cmd in display_commands:
            if not self._is_command_valid(cmd):
                invalid_commands.append(cmd)

        # 生成建议
        suggestions = {}
        for cmd in invalid_commands:
            suggestions[cmd] = self._suggest_alternative(cmd)

        return {
            'valid': len(invalid_commands) == 0,
            'invalid_commands': invalid_commands,
            'suggestions': suggestions,
            'total_commands': len(display_commands),
            'invalid_count': len(invalid_commands)
        }

    def _extract_display_commands(self, text):
        """提取文本中的display命令"""
        # 匹配display开头的命令
        pattern = r'display\s+[^\n\`]+'
        commands = re.findall(pattern, text, re.IGNORECASE)
        return [cmd.strip() for cmd in commands]

    def _is_command_valid(self, command):
        """检查命令是否有效"""
        # 标准化命令
        normalized_cmd = self._normalize_command(command)

        # 首先检查是否是通用命令
        for common_cmd in self.common_commands:
            if self._commands_match(normalized_cmd, common_cmd):
                return True

        # 然后检查是否在有效命令列表中
        for valid_cmd in self.all_valid_commands:
            if self._commands_match(normalized_cmd, valid_cmd):
                return True

        return False

    def _normalize_command(self, command):
        """标准化命令"""
        # 移除多余的空格
        command = re.sub(r'\s+', ' ', command)
        # 转换为小写
        command = command.lower()
        return command.strip()

    def _commands_match(self, cmd1, cmd2):
        """比较两个命令是否匹配"""
        # 标准化
        cmd1 = self._normalize_command(cmd1)
        cmd2 = self._normalize_command(cmd2)

        # 移除参数（保留命令结构）
        cmd1_base = re.sub(r'\s*[<\[].*?[\]\>]', '', cmd1)
        cmd2_base = re.sub(r'\s*[<\[].*?[\]\>]', '', cmd2)

        return cmd1_base == cmd2_base

    def _suggest_alternative(self, invalid_command):
        """为无效命令建议替代命令"""
        # 简化建议逻辑
        invalid_base = self._normalize_command(invalid_command)
        invalid_base = re.sub(r'\s*[<\[].*?[\]\>]', '', invalid_base)

        # 查找相似的命令
        for valid_cmd in self.all_valid_commands:
            valid_base = self._normalize_command(valid_cmd)
            valid_base = re.sub(r'\s*[<\[].*?[\]\>]', '', valid_base)

            if invalid_base in valid_base or valid_base in invalid_base:
                return valid_cmd

        return "请参考ACCURATE_VERIFICATION_COMMANDS_MAPPING.md查找正确的命令"

    def get_valid_commands_for_module(self, module_name):
        """
        获取特定模块的有效命令列表

        Args:
            module_name: 模块名称

        Returns:
            list: 有效命令列表
        """
        module_info = self.retriever.get_module_info(module_name)
        if module_info:
            return module_info['commands']
        return []


# 使用示例
if __name__ == "__main__":
    validator = CommandValidator()

    # 示例测试用例
    testcase = """
    ### 验证步骤
    1. display bgp peer
    2. display bgp routing-table
    3. display fib
    4. display invalid command
    """

    result = validator.validate_testcase(testcase)

    print(f"验证结果: {'通过' if result['valid'] else '失败'}")
    print(f"总命令数: {result['total_commands']}")
    print(f"无效命令数: {result['invalid_count']}")
    if result['invalid_commands']:
        print(f"无效命令: {result['invalid_commands']}")
        print(f"建议: {result['suggestions']}")

    # 获取BGP基础配置的有效命令
    bgp_commands = validator.get_valid_commands_for_module("BGP基础配置")
    print(f"\nBGP基础配置的有效命令数量: {len(bgp_commands)}")
    print(f"前5个命令: {bgp_commands[:5]}")
