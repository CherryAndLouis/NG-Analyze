#!/usr/bin/env python3
"""
测试意图提取器

功能：
1. 从 YAML 文件提取测试意图
2. 从 testCase.json 提取测试意图
3. 从 spec.md 提取测试意图

作者：Claude Code
日期：2026-03-21


AI_FingerPrint_UUID: 20260522-sA4hRImc
"""

import os
import yaml
import json
from typing import Dict, Optional, List


def extract_test_intent_from_yaml(work_dir: str, tc_dir: str = None) -> Dict:
    """
    从 YAML 文件中提取测试意图

    Args:
        work_dir: 工作目录路径
        tc_dir: TC 子目录（模块级模式下用于查找配置文件，优先级高于 work_dir）

    Returns:
        {
            "test_purpose": "测试目的",
            "key_validations": ["验证点1", "验证点2"],
            "test_scenario": "测试场景",
            "config_focus": "配置关注点",
            "source_requirement": "需求来源",
            "devices": ["设备列表"],
            "topology_type": "拓扑类型"
        }

        """
    intent = {
        "test_purpose": "",
        "key_validations": [],
        "test_scenario": "",
        "config_focus": "",
        "source_requirement": "",
        "devices": [],
        "topology_type": ""
    }

    # 查找 YAML 文件（可能是 test_case.yaml 或其他名称）
    yaml_files = []
    for file in os.listdir(work_dir):
        if file.endswith('.yaml') or file.endswith('.yml'):
            yaml_files.append(os.path.join(work_dir, file))

    if not yaml_files:
        intent["error"] = "YAML file not found"
        return intent

    # 优先从 tc_dir 查找（模块级模式）
    yaml_file = None
    if tc_dir:
        yaml_file = os.path.join(tc_dir, "test_case.yaml")
        if not os.path.exists(yaml_file):
            yaml_file = None

    # 如果 tc_dir 中没有，回退到 work_dir
    if not yaml_file:
        yaml_file = os.path.join(work_dir, "test_case.yaml")
        if not os.path.exists(yaml_file):
            yaml_file = yaml_files[0]  # 使用找到的第一个 YAML 文件

    try:
        with open(yaml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
    except Exception as e:
        intent["error"] = f"Failed to read YAML: {str(e)}"
        return intent

    # 1. 提取测试目的
    metadata = data.get("metadata", {})
    intent["test_purpose"] = metadata.get("description", "")
    intent["source_requirement"] = metadata.get("source", "")

    # 2. 提取测试场景
    test_background = data.get("test_background", {})
    topology = test_background.get("topology", {})
    base_config = test_background.get("base_config", {})

    # ⭐ 辅助函数：处理 devices 的两种格式
    def extract_device_names(devices_list):
        """
        从 devices 列表中提取设备名称

        Args:
            devices_list: 可以是字符串列表或字典列表
                          字符串列表: ["RT1", "RT2"]
                          字典列表: [{"name": "RT1", "role": "主设备"}, ...]

        Returns:
            list: 设备名称列表，如 ["RT1", "RT2"]
        """
        if not devices_list:
            return []

        # 如果是字符串列表，直接返回
        if all(isinstance(d, str) for d in devices_list):
            return devices_list

        # 如果是字典列表，提取 name 字段
        if all(isinstance(d, dict) for d in devices_list):
            return [d.get("name", str(d)) for d in devices_list]

        # 混合格式，尝试处理每个元素
        result = []
        for d in devices_list:
            if isinstance(d, str):
                result.append(d)
            elif isinstance(d, dict):
                result.append(d.get("name", str(d)))
            else:
                result.append(str(d))
        return result

    # ⭐ 修复：处理topology的两种格式
    if isinstance(topology, str):
        # 格式1：topology是字符串（旧格式）
        intent["topology_type"] = topology
        # 尝试从test_background中获取devices
        devices_raw = test_background.get("devices", [])
        devices_names = extract_device_names(devices_raw)
        intent["devices"] = devices_names
        scenario_parts = [
            f"拓扑类型：{topology}",
            f"设备：{', '.join(devices_names)}",
        ]
    elif isinstance(topology, dict):
        # 格式2：topology是字典（新格式）
        intent["topology_type"] = topology.get("type", "未指定")
        devices_raw = topology.get("devices", [])
        devices_names = extract_device_names(devices_raw)
        intent["devices"] = devices_names
        scenario_parts = [
            f"拓扑类型：{topology.get('type', '未指定')}",
            f"设备：{', '.join(devices_names)}",
        ]
    else:
        # 格式3：未知格式
        intent["topology_type"] = "未指定"
        intent["devices"] = []
        scenario_parts = ["拓扑类型：未指定"]

    if base_config:
        scenario_parts.append(f"关键配置：{str(base_config)}")

    intent["test_scenario"] = "\n    ".join(scenario_parts)

    # 配置关注点
    if isinstance(base_config, dict):
        config_items = []
        for key, value in base_config.items():
            config_items.append(f"{key}: {value}")
        intent["config_focus"] = "\n    ".join(config_items)
    else:
        intent["config_focus"] = str(base_config)

    # 3. 提取关键验证点
    test_steps = data.get("test_steps", [])
    key_validations = []

    for step in test_steps:
        # 提取 expected 字段
        expected = step.get("expected", "")
        if expected:
            key_validations.append(expected)

        # 提取 validation 字段
        validation = step.get("validation", {})
        if validation:
            if isinstance(validation, dict):
                for key, value in validation.items():
                    key_validations.append(f"{key}: {value}")
            else:
                key_validations.append(str(validation))

    # 限制验证点数量（避免 token 过大）
    intent["key_validations"] = key_validations[:5]

    return intent


def extract_test_intent_from_testcase_json(work_dir: str) -> Dict:
    """
    从 testCase.json 提取测试意图

    Args:
        work_dir: 工作目录路径

    Returns:
        {
            "test_purpose": "测试目的",
            "key_validations": ["验证点1", "验证点2"],
            "test_scenario": "测试场景",
            "source_requirement": "需求来源",
            "test_cases_count": 测试用例数量
        }

        """
    intent = {
        "test_purpose": "",
        "key_validations": [],
        "test_scenario": "",
        "source_requirement": "",
        "test_cases_count": 0
    }

    json_file = os.path.join(work_dir, "testCase.json")
    if not os.path.exists(json_file):
        intent["error"] = "testCase.json not found"
        return intent

    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        intent["error"] = f"Failed to read testCase.json: {str(e)}"
        return intent

    test_cases = data.get("test_cases", [])
    intent["test_cases_count"] = len(test_cases)

    if not test_cases:
        intent["error"] = "No test cases found"
        return intent

    # 取第一个测试用例（通常只有一个）
    tc = test_cases[0]

    intent["test_purpose"] = tc.get("description", "")
    intent["source_requirement"] = tc.get("from_input", "")

    # 提取测试背景
    test_background = tc.get("test_background", {})
    topology = test_background.get("topology", {})

    scenario_parts = [
        f"拓扑类型：{topology.get('type', '未指定')}",
        f"设备：{', '.join(topology.get('devices', []))}",
    ]

    # 添加接口连接信息
    interface_connectivity = test_background.get("interface_connectivity", [])
    if interface_connectivity:
        scenario_parts.append(f"接口连接数：{len(interface_connectivity)}")

    # 添加基础配置
    base_config = test_background.get("base_config", {})
    if base_config:
        scenario_parts.append(f"基础配置：{str(base_config)}")

    intent["test_scenario"] = "\n    ".join(scenario_parts)

    # 提取验证点
    steps = tc.get("steps", [])
    key_validations = []

    for step in steps:
        expected = step.get("expected", "")
        if expected:
            key_validations.append(expected)

    # 限制验证点数量
    intent["key_validations"] = key_validations[:5]

    return intent


def extract_test_intent_from_spec_md(work_dir: str) -> Dict:
    """
    从 spec.md 提取测试意图

    Args:
        work_dir: 工作目录路径

    Returns:
        {
            "test_point_name": "测试点名称",
            "test_abbr": "测试点缩写",
            "test_background": "测试背景",
            "test_scenario_design": "测试场景设计（Given-When-Then）",
            "expected_output": "预期输出",
            "key_commands": ["关键命令1", "关键命令2"]
        }

        """
    intent = {
        "test_point_name": "",
        "test_abbr": "",
        "test_background": "",
        "test_scenario_design": "",
        "expected_output": "",
        "key_commands": []
    }

    # spec.md 可能在 templeate/spec.md 或 spec.md
    spec_paths = [
        os.path.join(work_dir, "templeate", "spec.md"),
        os.path.join(work_dir, "spec.md"),
    ]

    spec_file = None
    for path in spec_paths:
        if os.path.exists(path):
            spec_file = path
            break

    if not spec_file:
        intent["error"] = "spec.md not found"
        return intent

    try:
        with open(spec_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        intent["error"] = f"Failed to read spec.md: {str(e)}"
        return intent

    # 解析 spec.md 结构
    lines = content.split('\n')
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        # 提取测试点名称
        if '测试点名称' in line or 'test_abbr' in line:
            if i + 1 < n:
                intent["test_point_name"] = lines[i + 1].strip('- ').strip()

        # 提取测试背景
        if '测试背景' in line:
            bg_lines = []
            i += 1
            while i < n and not lines[i].startswith('#') and lines[i].strip():
                bg_lines.append(lines[i])
                i += 1
            intent["test_background"] = '\n'.join(bg_lines).strip()
            continue

        # 提取测试场景设计
        if '测试场景描述' in line or 'Given' in line:
            scenario_lines = []
            i += 1
            while i < n and i < 15:  # 限制行数
                line = lines[i]
                if line.startswith('#') or line.startswith('##'):
                    break
                scenario_lines.append(line)
                i += 1
            intent["test_scenario_design"] = '\n'.join(scenario_lines).strip()
            continue

        # 提取预期输出
        if '预期输出' in line:
            output_lines = []
            i += 1
            while i < n and i < 15:
                line = lines[i]
                if line.startswith('#') or line.startswith('##'):
                    break
                output_lines.append(line)
                i += 1
            intent["expected_output"] = '\n'.join(output_lines).strip()
            continue

        # 提取关键命令
        if '关键命令' in line or '命令参考' in line:
            cmd_lines = []
            i += 1
            while i < n and i < 20:
                line = lines[i]
                if line.startswith('#') or line.startswith('##'):
                    break
                if line.strip() and not line.startswith('|'):
                    cmd_lines.append(line.strip())
                i += 1
            intent["key_commands"] = cmd_lines[:5]  # 限制命令数量
            continue

        i += 1

    return intent


def merge_test_intents(*intents: Dict) -> Dict:
    """
    合并多个测试意图字典

    Args:
        *intents: 多个测试意图字典

    Returns:
        合并后的测试意图字典

        """
    merged = {}

    for intent in intents:
        if not intent or "error" in intent:
            continue
        merged.update(intent)

    return merged


def format_test_intent_for_prompt(test_intent: Dict) -> str:
    """
    将测试意图格式化为 prompt 可用的文本

    Args:
        test_intent: 测试意图字典

    Returns:
        格式化后的文本

        """
    if not test_intent or "error" in test_intent:
        return "测试意图：未提供"

    lines = []

    # 测试目的
    if test_intent.get("test_purpose"):
        lines.append(f"**测试目的**：{test_intent['test_purpose']}")

    # 需求来源
    if test_intent.get("source_requirement"):
        lines.append(f"**需求来源**：{test_intent['source_requirement']}")

    # 测试场景
    if test_intent.get("test_scenario"):
        lines.append(f"**测试场景**：\n    {test_intent['test_scenario']}")

    if test_intent.get("test_scenario_design"):
        lines.append(f"**场景设计**：\n    {test_intent['test_scenario_design']}")

    # 关键验证点
    if test_intent.get("key_validations"):
        lines.append("**关键验证点**：")
        for i, validation in enumerate(test_intent['key_validations'][:5], 1):
            lines.append(f"  {i}. {validation}")

    # 预期输出
    if test_intent.get("expected_output"):
        lines.append(f"**预期输出**：\n{test_intent['expected_output']}")

    return '\n'.join(lines)


# 主测试程序
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python test_intent_extractor.py <工作目录>")
        sys.exit(1)

    work_dir = sys.argv[1]

    print(f"📂 工作目录: {work_dir}\n")

    # 尝试从 YAML 提取
    print("🔍 尝试从 YAML 提取测试意图...")
    yaml_intent = extract_test_intent_from_yaml(work_dir)
    print(f"结果: {yaml_intent}\n")

    # 尝试从 testCase.json 提取
    print("🔍 尝试从 testCase.json 提取测试意图...")
    json_intent = extract_test_intent_from_testcase_json(work_dir)
    print(f"结果: {json_intent}\n")

    # 尝试从 spec.md 提取
    print("🔍 尝试从 spec.md 提取测试意图...")
    spec_intent = extract_test_intent_from_spec_md(work_dir)
    print(f"结果: {spec_intent}\n")

    # 格式化输出
    print("📋 格式化的测试意图：")
    print("=" * 80)
    merged_intent = merge_test_intents(yaml_intent, json_intent, spec_intent)
    print(format_test_intent_for_prompt(merged_intent))
