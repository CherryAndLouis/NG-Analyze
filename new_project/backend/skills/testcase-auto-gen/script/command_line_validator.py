#!/usr/bin/env python3
"""
Command Line Validator

功能：
1. 验证H3C设备命令行的正确性
2. 检查命令语法和参数
3. 提供命令修正建议

作者：Claude
日期：2025-04-12

AI_FingerPrint_UUID: 20260412-3oS9BrjJ
"""

import re
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class CommandLineValidator:
    """
    命令行验证器

    验证H3C设备命令的正确性
    """

    def __init__(self, cmd_ke_db_path: Optional[str] = None):
        """
        初始化验证器

        Args:
            cmd_ke_db_path: cmd_ke数据库路径（可选）
                           如果不提供，将使用简化的规则验证
        """
        self.cmd_ke_db_path = cmd_ke_db_path
        self.cmd_ke_db = self._load_cmd_ke_db() if cmd_ke_db_path else None

        # 内置基本命令规则（用于快速验证）
        self._init_builtin_rules()

    def _init_builtin_rules(self):
        """初始化内置命令规则"""
        self.builtin_rules = {
            # BGP命令
            "bgp": r"bgp\s+(\d+)$",
            "peer": r"peer\s+[\d\.]+\s+as-number\s+(\d+)$",

            # OSPF命令
            "ospf": r"ospf\s+(\d+)(\s+vpn-instance\s+\w+)?$",

            # IS-IS命令
            "isis": r"isis\s+(\d+)$",

            # 接口命令
            "interface": r"interface\s+(\S+)$",
            "ip address": r"ip\s+address\s+[\d\.]+\s+([\d\.]+|mask)$",

            # VLAN命令
            "vlan": r"vlan\s+(\d+|vlan-id)$",
            "port trunk": r"port trunk permit vlan\s+(.+$)",

            # 链路聚合命令
            "interface bridge-aggregation": r"interface bridge-aggregation\s+(\d+)$",
            "port link-aggregation group": r"port link-aggregation group\s+(\d+)$",

            # ACL命令
            "acl number": r"acl (number\s+)?(\d+|advanced\s+\d+|basic\s+\d+)$",

            # NAT命令
            "nat outbound": r"nat outbound\s+(\d+)(\s+\d+)?$",
            "nat server": r"nat server\s+(global|protocol)\s+",

            # DHCP命令
            "dhcp enable": r"dhcp enable$",
            "dhcp server ip-pool": r"dhcp server ip-pool\s+(\d+|name)$",
            "network": r"network\s+[\d\.]+\s+mask\s+[\d\.]+$",
            "gateway-list": r"gateway-list\s+[\d\.]+$",
            "dns-list": r"dns-list\s+[\d\.]+(\s+[\d\.]+)*$",

            # QoS命令
            "qos car": r"qos car\s+(.+$)",
            "traffic classifier": r"traffic classifier\s+(\w+)$",

            # 802.1X命令
            "dot1x": r"dot1x\s+(enable|interface\s+\S+)$",
        }

    def _load_cmd_ke_db(self) -> Optional[Dict]:
        """
        加载cmd_ke数据库

        Returns:
            命令数据库字典，如果加载失败返回None
        """
        if not self.cmd_ke_db_path:
            return None

        try:
            db_path = Path(self.cmd_ke_db_path)
            if not db_path.exists():
                print(f"警告: cmd_ke数据库不存在: {self.cmd_ke_db_path}")
                return None

            with open(db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"错误: 加载cmd_ke数据库失败: {e}")
            return None

    def validate_command(self, command: str) -> Tuple[bool, Optional[str], List[str]]:
        """
        验证单个命令

        Args:
            command: 待验证的命令

        Returns:
            (is_valid, error_message, suggestions)
            - is_valid: 命令是否有效
            - error_message: 错误信息（如果无效）
            - suggestions: 修正建议列表
        """
        if not command or not command.strip():
            return False, "命令为空", []

        command = command.strip()

        # 1. 如果有cmd_ke数据库，使用数据库验证
        if self.cmd_ke_db:
            return self._validate_with_db(command)

        # 2. 否则使用内置规则验证
        return self._validate_with_builtin_rules(command)

    def _validate_with_db(self, command: str) -> Tuple[bool, Optional[str], List[str]]:
        """
        使用cmd_ke数据库验证命令

        Args:
            command: 待验证的命令

        Returns:
            验证结果元组
        """
        # TODO: 实现基于cmd_ke数据库的验证逻辑
        # 这里需要根据实际的cmd_ke数据库结构来实现
        # 目前返回默认值
        return True, None, []

    def _validate_with_builtin_rules(self, command: str) -> Tuple[bool, Optional[str], List[str]]:
        """
        使用内置规则验证命令

        Args:
            command: 待验证的命令

        Returns:
            验证结果元组
        """
        # 提取命令关键字
        cmd_key = self._extract_command_key(command)

        if not cmd_key:
            # 无法识别的命令，返回无法验证（不一定是错误）
            return True, None, []

        # 检查是否有对应的规则
        if cmd_key in self.builtin_rules:
            pattern = self.builtin_rules[cmd_key]
            if re.match(pattern, command, re.IGNORECASE):
                return True, None, []
            else:
                # 命令格式不匹配
                error = f"命令格式可能不正确，预期格式: {pattern}"
                suggestions = self._generate_suggestions(cmd_key, command)
                return False, error, suggestions

        # 未知命令，返回无法验证
        return True, None, []

    def _extract_command_key(self, command: str) -> Optional[str]:
        """
        提取命令关键字

        Args:
            command: 命令字符串

        Returns:
            命令关键字，如果无法提取返回None
        """
        # 转小写
        cmd_lower = command.lower().strip()

        # 移除行号和多余空格
        cmd_lower = re.sub(r'^\s*\d+->', '', cmd_lower)
        cmd_lower = ' '.join(cmd_lower.split())

        # 尝试匹配关键字
        for key in sorted(self.builtin_rules.keys(), key=len, reverse=True):
            if cmd_lower.startswith(key.lower()):
                return key

        return None

    def _generate_suggestions(self, cmd_key: str, command: str) -> List[str]:
        """
        生成命令修正建议

        Args:
            cmd_key: 命令关键字
            command: 原始命令

        Returns:
            建议列表
        """
        suggestions = []

        # 根据命令类型生成建议
        if cmd_key == "bgp":
            suggestions.append("示例: bgp 100")
            suggestions.append("说明: bgp后应跟进程号(1-65535)")

        elif cmd_key == "peer":
            suggestions.append("示例: peer 10.1.1.2 as-number 200")
            suggestions.append("说明: peer命令需要指定IP地址和对端AS号")

        elif cmd_key == "ospf":
            suggestions.append("示例: ospf 1")
            suggestions.append("示例: ospf 100 vpn-instance vpna")

        elif cmd_key == "dhcp server ip-pool":
            suggestions.append("示例: dhcp server ip-pool 1")
            suggestions.append("示例: dhcp server ip-pool pool1")

        elif cmd_key == "interface":
            suggestions.append("示例: interface gigabitethernet 1/0/1")
            suggestions.append("示例: interface vlan-interface 1")

        # 通用建议
        suggestions.append("提示: 使用system-view进入配置视图")
        suggestions.append("提示: 确保命令在正确的视图下执行")

        return suggestions

    def validate_commands_in_testcase(self, testcase: Dict) -> Tuple[bool, List[Dict]]:
        """
        验证测试用例中的所有命令

        Args:
            testcase: 测试用例字典

        Returns:
            (all_valid, validation_results)
            - all_valid: 所有命令是否都有效
            - validation_results: 验证结果列表，每项包含：
              {
                "step": 步骤编号,
                "command": 命令内容,
                "is_valid": 是否有效,
                "error": 错误信息,
                "suggestions": 建议
              }
        """
        results = []
        all_valid = True

        # 遍历所有步骤
        for i, step in enumerate(testcase.get("steps", []), 1):
            action = step.get("action", "")

            # 提取命令
            commands = self._extract_commands_from_action(action)

            # 验证每个命令
            for cmd in commands:
                is_valid, error, suggestions = self.validate_command(cmd)

                results.append({
                    "step": i,
                    "command": cmd,
                    "is_valid": is_valid,
                    "error": error,
                    "suggestions": suggestions
                })

                if not is_valid:
                    all_valid = False

        return all_valid, results

    def _extract_commands_from_action(self, action: str) -> List[str]:
        """
        从action文本中提取命令

        Args:
            action: 步骤操作文本

        Returns:
            命令列表
        """
        commands = []

        # 查找所有"命令："后的内容
        cmd_match = re.search(r'命令[:：]\s*(.+?)(?:\.|；|$)', action)
        if cmd_match:
            cmd_text = cmd_match.group(1).strip()

            # 分割多个命令（-> 或 ; 分隔）
            cmd_parts = re.split(r'\s*->\s*|;', cmd_text)

            for part in cmd_parts:
                part = part.strip()
                if part:
                    commands.append(part)

        return commands

    def generate_validation_report(
        self,
        testcase: Dict,
        validation_results: List[Dict]
    ) -> str:
        """
        生成验证报告

        Args:
            testcase: 测试用例字典
            validation_results: 验证结果列表

        Returns:
            格式化的验证报告字符串
        """
        lines = []
        lines.append(f"# 命令行验证报告")
        lines.append(f"")
        lines.append(f"测试用例ID: {testcase.get('id', 'N/A')}")
        lines.append(f"")

        # 统计
        total = len(validation_results)
        valid = sum(1 for r in validation_results if r["is_valid"])
        invalid = total - valid

        lines.append(f"## 验证统计")
        lines.append(f"- 总命令数: {total}")
        lines.append(f"- 有效命令: {valid}")
        lines.append(f"- 无效命令: {invalid}")
        lines.append(f"")

        # 详细结果
        if invalid > 0:
            lines.append(f"## 问题详情")
            lines.append(f"")

            for result in validation_results:
                if not result["is_valid"]:
                    lines.append(f"### 步骤{result['step']}")
                    lines.append(f"**命令**: {result['command']}")
                    lines.append(f"**错误**: {result['error']}")
                    lines.append(f"**建议**:")
                    for suggestion in result["suggestions"]:
                        lines.append(f"  - {suggestion}")
                    lines.append(f"")

        return "\n".join(lines)


# 测试代码
if __name__ == "__main__":
    # 测试CommandLineValidator
    validator = CommandLineValidator()

    # 测试1：验证单个命令
    print("测试1: 验证单个命令")
    test_commands = [
        "bgp 100",
        "bgp",  # 缺少进程号
        "peer 10.1.1.2 as-number 200",
        "dhcp server ip-pool 1",
        "interface gigabitethernet 1/0/1",
    ]

    for cmd in test_commands:
        is_valid, error, suggestions = validator.validate_command(cmd)
        status = "✓" if is_valid else "✗"
        print(f"  {status} {cmd}")
        if error:
            print(f"    错误: {error}")
        if suggestions:
            print(f"    建议: {suggestions[0]}")

    # 测试2：验证测试用例
    print("\n测试2: 验证测试用例中的命令")
    testcase = {
        "id": "TC_TEST_001",
        "steps": [
            {
                "action": "步骤1【功能下发】: 配置BGP。命令：system-view -> bgp 100 -> peer 10.1.1.2 as-number 200"
            },
            {
                "action": "步骤2【参数修改】: 修改邻居配置。命令：bgp 100 -> peer 10.1.1.2"
            }
        ]
    }

    all_valid, results = validator.validate_commands_in_testcase(testcase)

    for result in results:
        status = "✓" if result["is_valid"] else "✗"
        print(f"  {status} 步骤{result['step']}: {result['command']}")
        if result["error"]:
            print(f"    错误: {result['error']}")

    # 生成报告
    print("\n验证报告:")
    report = validator.generate_validation_report(testcase, results)
    print(report)
