#!/usr/bin/env python3
"""
YAML 生成辅助脚本

提供关键词提取、质量评分等辅助功能





AI_FingerPrint_UUID: 20260525-fWK3BeSM
"""

import re
import json
import yaml
from typing import List, Dict, Tuple


class YAMLGeneratorHelper:
    """YAML 生成辅助类"""

    # 中文关键词映射表
    CN_KEYWORDS_MAP = {
        "缺省路由": ["default-route", "default-route-advertise"],
        "路由策略": ["route-policy"],
        "访问控制列表": ["acl", "access-list"],
        "IS-IS": ["isis", "intermediate-system-to-intermediate-system"],
        "OSPF": ["ospf", "open-shortest-path-first"],
        "OSPFv3": ["ospfv3", "ospf3", "ipv6 ospf"],
        "BGP": ["bgp", "border-gateway-protocol"],
        "BGP4+": ["bgp4+", "bgp4"],
        "RIP": ["rip", "routing-information-protocol"],
        "RIPng": ["ripng", "ipv6 rip"],
        "VLAN": ["vlan", "virtual-lan"],
        "接口": ["interface", "port"],
        "邻居": ["neighbor", "peer"],
        "发布": ["advertise", "redistribute"],
        "验证": ["verify", "check", "validate"],
        "配置": ["configure", "config", "setup"],
        "查看": ["display", "show", "get"],
        "策略": ["policy", "strategy"],
        "路由": ["route", "routing"],
        "网段": ["network", "subnet", "network-segment"],
        "链路": ["link", "connection"],
        "协议": ["protocol"],
        "进程": ["process"],
        "视图": ["view", "mode"],
    }

    @staticmethod
    def extract_keywords_v2(test_case_data: Dict) -> List[str]:
        """
        改进版关键词提取 - 多策略融合

        策略：
        1. 正则匹配（保留原有）
        2. 中文关键词映射表（新增）
        3. 从 L6_name 提取（保留原有）
        4. 从 steps 提取（保留原有）

        Args:
            test_case_data: 测试用例数据

        Returns:
            关键词列表（最多5个）
        """
        keywords = []

        # 策略1：正则匹配
        description = test_case_data.get("description", "")
        feature_pattern = r'\b[a-z]+(?:-[a-z]+)+\b|\b(?:ospf|isis|bgp|rip|acl|route-policy|vlan|interface|ipv6)\b'
        features = re.findall(feature_pattern, description.lower())
        keywords.extend(features[:3])

        # 策略2：中文关键词映射表
        for cn_word, en_words in YAMLGeneratorHelper.CN_KEYWORDS_MAP.items():
            if cn_word in description:
                keywords.extend(en_words)

        # 策略3：从 L6_name 提取
        l6_names = test_case_data.get("L6_name", [])
        if l6_names:
            keywords.append(l6_names[0])

        # 策略4：从 steps 提取命令关键词
        steps = test_case_data.get("steps", [])
        for step in steps[:2]:
            action = step.get("action", "")
            if "->" in action:
                cmd_part = action.split("->")[-1].strip()
                first_word = cmd_part.split()[0] if cmd_part else ""
                if first_word and len(first_word) > 2:
                    keywords.append(first_word)

        # 去重并限制数量
        keywords = list(dict.fromkeys(keywords))[:5]
        return keywords

    @staticmethod
    def calculate_quality_score(
        yaml_content: str,
        reflection: str,
        test_case_data: Dict
    ) -> float:
        """
        计算 YAML 质量分数 (0.0 - 1.0)

        评分标准：
        - Schema 完整性：0.3分
        - Tasks 覆盖率：0.4分
        - Assertions 充分性：0.2分
        - 反思报告质量：0.1分

        Args:
            yaml_content: YAML 内容
            reflection: 反思报告
            test_case_data: 测试用例数据

        Returns:
            质量分数 (0.0 - 1.0)
        """
        score = 0.0

        try:
            yaml_data = yaml.safe_load(yaml_content)
        except:
            return 0.0  # YAML 格式错误

        # 评分项1：Schema 完整性 (0.3分)
        if 'schema' in yaml_data and 'parameters' in yaml_data['schema']:
            score += 0.3

        # 评分项2：Tasks 覆盖率 (0.4分)
        expected_steps = len(test_case_data.get('steps', []))
        actual_tasks = len(yaml_data.get('tasks', []))
        if expected_steps > 0:
            score += 0.4 * min(actual_tasks / expected_steps, 1.0)
        elif actual_tasks > 0:
            score += 0.3  # 没有预期步骤，但有任务

        # 评分项3：Assertions 充分性 (0.2分)
        # 优先检查独立的assertions段（符合example.yaml标准）
        if 'assertions' in yaml_data and yaml_data['assertions']:
            assertions_count = len(yaml_data['assertions'])
            # 独立assertions段，满分
            score += 0.2
        elif any(task.get('action') == 'check_cmd' for task in yaml_data.get('tasks', [])):
            # check_cmd混在tasks中，扣分
            score += 0.1

        # 评分项4：反思报告质量 (0.1分)
        if '完成' in reflection or '无需改进' in reflection or 'OK' in reflection:
            score += 0.1

        return min(score, 1.0)

    @staticmethod
    def audit_and_reflect(yaml_content: str, test_case_data: Dict) -> str:
        """
        审计反思 - 增强版，包含命令完整性检查

        Args:
            yaml_content: YAML 内容
            test_case_data: 测试用例数据

        Returns:
            反思报告（Markdown 格式）
        """
        reflection = "# 审计报告\n\n"

        try:
            yaml_data = yaml.safe_load(yaml_content)
        except Exception as e:
            reflection += f"## ❌ YAML 格式错误\n\n{str(e)}\n"
            return reflection

        # 1. 提取原始测试步骤中的命令
        steps = test_case_data.get('steps', [])
        original_commands = []

        for step in steps:
            action = step.get('action', '')
            # 提取命令序列
            if '命令：' in action:
                cmd_section = action.split('命令：')[1]
            elif 'command:' in action.lower():
                cmd_section = action.split('command:')[1]
            else:
                cmd_section = action

            # 按 "->" 分割命令序列
            if '->' in cmd_section:
                commands = [c.strip() for c in cmd_section.split('->')]
                # 移除中文标点和描述
                cleaned_commands = []
                for cmd in commands:
                    if '。' in cmd:
                        cmd = cmd.split('。')[0].strip()
                    if '，' in cmd and len(cmd) < 50:
                        pass  # 跳过逗号分隔的参数
                    if cmd and len(cmd) > 2:
                        cleaned_commands.append(cmd)
                original_commands.extend(cleaned_commands)

        # 2. 从 YAML 中提取命令
        yaml_commands = []
        cmd_pattern = re.compile(r'-\s+"([^"]+)"')
        for match in cmd_pattern.finditer(yaml_content):
            cmd = match.group(1)
            # 过滤掉通用命令
            if cmd.lower() not in ['system-view', 'return', '']:
                yaml_commands.append(cmd)

        # 3. 检查命令完整性
        missing_commands = []
        for orig_cmd in original_commands:
            # 简化匹配（取第一个单词）
            cmd_key = orig_cmd.split()[0] if orig_cmd.split() else orig_cmd
            # 检查是否在 YAML 命令中
            found = False
            for yaml_cmd in yaml_commands:
                if cmd_key.lower() in yaml_cmd.lower():
                    found = True
                    break
            if not found:
                missing_commands.append(orig_cmd)

        # 检查 metadata
        reflection += "## 1. Metadata 检查\n\n"
        if 'metadata' in yaml_data:
            reflection += "✅ metadata 存在\n"
            metadata = yaml_data['metadata']
            if 'test_case_id' in metadata:
                reflection += f"  - test_case_id: {metadata['test_case_id']}\n"
            if 'name' in metadata:
                reflection += f"  - name: {metadata['name']}\n"
        else:
            reflection += "⚠️  缺少 metadata\n"

        # 检查 Schema 完整性
        reflection += "\n## 2. Schema 检查\n\n"
        if 'schema' in yaml_data:
            reflection += "✅ schema 存在\n"
            schema = yaml_data['schema']
            if 'parameters' in schema:
                param_count = len(schema['parameters'])
                reflection += f"  - 参数数量: {param_count}\n"
            else:
                reflection += "  ⚠️  缺少 parameters\n"
        else:
            reflection += "❌ 缺少 schema\n"

        # 检查 Tasks 覆盖率
        reflection += "\n## 3. Tasks 检查\n\n"
        expected_steps = len(test_case_data.get('steps', []))
        actual_tasks = len(yaml_data.get('tasks', []))
        coverage = f"{actual_tasks}/{expected_steps}" if expected_steps > 0 else f"{actual_tasks}/?"
        reflection += f"任务覆盖: {coverage}\n"

        if actual_tasks < expected_steps:
            reflection += f"⚠️  需要补充 {expected_steps - actual_tasks} 个测试步骤\n"

        # 检查命令完整性（新增）
        reflection += "\n## 3.1 命令完整性检查（新增）\n\n"
        reflection += f"- 原始命令数: {len(original_commands)}\n"
        reflection += f"- YAML命令数: {len(yaml_commands)}\n"

        if len(original_commands) > 0:
            completeness = len(yaml_commands) / len(original_commands) * 100
            reflection += f"- 完整性: {completeness:.1f}%\n"

        if missing_commands:
            reflection += f"\n❌ 缺少 {len(missing_commands)} 条命令:\n"
            for cmd in missing_commands[:5]:  # 只显示前5条
                reflection += f"  - {cmd}\n"
            if len(missing_commands) > 5:
                reflection += f"  ... 还有 {len(missing_commands) - 5} 条\n"

        # 检查 Assertions - 必须是独立的assertions段
        reflection += "\n## 4. Assertions 检查\n\n"

        # 定义 has_assertions 变量供后续使用
        has_assertions = False

        # 优先检查独立的assertions段（符合example.yaml标准）
        if 'assertions' in yaml_data and yaml_data['assertions']:
            assertions_count = len(yaml_data['assertions'])
            reflection += f"✅ 包含独立的 assertions 段，共 {assertions_count} 个验证步骤\n"
            has_assertions = True

            # 检查assertions中的check_cmd是否有必需字段
            for idx, assertion in enumerate(yaml_data['assertions']):
                if assertion.get('action') == 'check_cmd':
                    # 检查必需字段
                    missing_fields = []
                    if 'cmd' not in assertion:
                        missing_fields.append('cmd')
                    if 'expect_match' not in assertion:
                        missing_fields.append('expect_match')
                    if 'is_strict' not in assertion:
                        missing_fields.append('is_strict')
                    if 'stop_max_attempt' not in assertion:
                        missing_fields.append('stop_max_attempt')
                    if 'wait_fixed' not in assertion:
                        missing_fields.append('wait_fixed')

                    if missing_fields:
                        reflection += f"  ⚠️  assertions[{idx}] 缺少字段: {', '.join(missing_fields)}\n"

                    # 检查命令完整性
                    cmd = assertion.get('cmd', '')
                    if len(cmd) < 10:
                        reflection += f"  ⚠️  assertions[{idx}] cmd命令过短，可能不完整: {cmd}\n"
        elif any(task.get('action') == 'check_cmd' for task in yaml_data.get('tasks', [])):
            reflection += "⚠️  check_cmd混在tasks中，不符合example.yaml标准\n"
            reflection += "   要求：将所有check_cmd移到独立的assertions段\n"
            reflection += "   assertions段必须字段：cmd, expect_match, is_strict, stop_max_attempt, wait_fixed\n"
            has_assertions = True  # 有验证步骤，但不符合标准
        else:
            reflection += "⚠️  缺少验证步骤，建议添加 assertions 段\n"

        # 检查 Teardown
        reflection += "\n## 5. Teardown 检查\n\n"
        if 'teardown' in yaml_data and yaml_data['teardown']:
            teardown_count = len(yaml_data['teardown'])
            reflection += f"✅ 包含 {teardown_count} 个清理步骤\n"
        else:
            reflection += "⚠️  建议添加清理步骤\n"

        # 改进建议
        reflection += "\n## 6. 改进建议\n\n"
        if missing_commands:
            reflection += "### 命令补充\n\n"
            reflection += "建议添加以下缺失的命令：\n\n"
            for cmd in missing_commands[:5]:
                reflection += f"- [ ] `{cmd}`\n"
            if len(missing_commands) > 5:
                reflection += f"- [ ] ... 还有 {len(missing_commands) - 5} 条\n"
            reflection += "\n"

        if actual_tasks < expected_steps:
            reflection += f"- [ ] 补充缺失的 {expected_steps - actual_tasks} 个测试步骤\n"
        if not has_assertions:
            reflection += "- [ ] 添加验证步骤（check_cmd）\n"
        if 'teardown' not in yaml_data or not yaml_data['teardown']:
            reflection += "- [ ] 添加测试环境清理步骤（teardown）\n"

        # 总体评价
        reflection += "\n## 7. 总体评价\n\n"
        quality_score = YAMLGeneratorHelper.calculate_quality_score(
            yaml_content, reflection, test_case_data
        )

        # 计算命令完整性得分
        command_completeness = 0.0
        if len(original_commands) > 0:
            command_completeness = len(yaml_commands) / len(original_commands)

        reflection += f"**质量评分**: {quality_score * 100:.1f}/100\n\n"
        reflection += f"- 命令完整性: {command_completeness * 40:.1f}/40\n"
        reflection += f"- 任务覆盖率: {min(actual_tasks / max(expected_steps, 1), 1.0) * 40:.1f}/40\n"
        reflection += f"- 验证步骤: {20 if has_assertions else 0}/20\n"
        reflection += "\n"

        if quality_score >= 0.9:
            reflection += "✅ 质量优秀，可以完成迭代\n"
        elif quality_score >= 0.7:
            reflection += "⚠️  质量良好，建议继续优化\n"
            if missing_commands:
                reflection += "  **主要问题**: 命令不完整，建议补充缺失的命令\n"
        else:
            reflection += "❌ 质量不足，需要改进\n"
            if missing_commands:
                reflection += "  **主要问题**: 命令严重缺失，必须补充\n"

        return reflection


if __name__ == "__main__":
    # 测试代码
    test_case = {
        "description": "配置IS-IS发布缺省路由",
        "L6_name": ["IS-IS发布缺省路由"],
        "steps": [
            {"action": "system-view -> isis 1 -> default-route-advertise"},
            {"action": "display ip routing-table"}
        ]
    }

    keywords = YAMLGeneratorHelper.extract_keywords_v2(test_case)
    print("提取的关键词:", keywords)
