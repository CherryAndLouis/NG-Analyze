#!/usr/bin/env python3
"""重新生成 testCase.md 文件，并验证 JSON 格式
AI_FingerPrint_UUID: 20260408-icTZMd0K
"""
import json
import os
import sys
from datetime import datetime

def standardize_test_case_background(test_background: dict) -> dict:
    """标准化 test_background 字段"""
    if not test_background:
        return {
            "topology": {"type": "未指定", "devices": []},
            "interface_connectivity": [],
            "base_config": {}
        }

    standardized_bg = {}

    # 1. 标准化 topology
    topology = test_background.get("topology", {})
    if isinstance(topology, dict):
        standardized_bg["topology"] = {
            "type": topology.get("type", "未指定"),
            "devices": topology.get("devices", [])
        }
    else:
        topology_str = str(topology) if topology else "未指定"
        standardized_bg["topology"] = {
            "type": topology_str,
            "devices": []
        }

    # 2. 标准化 interface_connectivity
    interfaces = test_background.get("interface_connectivity", [])
    if isinstance(interfaces, list):
        standardized_bg["interface_connectivity"] = interfaces
    else:
        standardized_bg["interface_connectivity"] = []

    # 3. 标准化 base_config
    base_config = {}
    config_fields = ["base_config", "config", "configuration", "configurations", "基础配置", "配置"]
    for field in config_fields:
        field_value = test_background.get(field, {})
        if isinstance(field_value, dict):
            base_config.update(field_value)
        elif isinstance(field_value, str) and field_value:
            base_config[field] = field_value

    device_roles = test_background.get("device_roles", test_background.get("设备角色", {}))
    if isinstance(device_roles, dict):
        base_config["设备角色"] = device_roles
    elif isinstance(device_roles, str):
        base_config["设备角色"] = device_roles

    test_objective = test_background.get("test_objective", test_background.get("测试目的", ""))
    if test_objective:
        base_config["测试目的"] = test_objective

    standardized_bg["base_config"] = base_config

    return standardized_bg


def generate_md(module_name: str, test_cases: list, test_background: dict, module_content: str = "") -> str:
    """生成标准格式的 MD 文档"""
    md = f"# {module_name} 测试用例\n\n"
    md += f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    md += "## 测试背景\n\n"

    # 拓扑信息
    topology = test_background.get("topology", {})
    if topology:
        md += "### 拓扑信息\n\n"
        md += f"**拓扑类型**: {topology.get('type', '未指定')}\n\n"
        devices = topology.get("devices", [])
        if devices:
            md += "**设备列表**:\n"
            for device in devices:
                md += f"- {device}\n"
            md += "\n"

    # 接口连接
    interfaces = test_background.get("interface_connectivity", [])
    if interfaces:
        md += "### 接口连接\n\n"
        md += "| 设备 | 接口 | IP地址 | 对端设备 | 对端接口 | 对端IP |\n"
        md += "|------|------|--------|----------|----------|--------|\n"
        for iface in interfaces:
            md += f"| {iface.get('device', '-')} | {iface.get('interface', '-')} | "
            md += f"{iface.get('ip', '-')} | {iface.get('peer_device', '-')} | "
            md += f"{iface.get('peer_interface', '-')} | {iface.get('peer_ip', '-')} |\n"
        md += "\n"

    # 基础配置
    base_config = test_background.get("base_config", {})
    if base_config:
        md += "### 基础配置\n\n"
        for key, value in base_config.items():
            md += f"- **{key}**: {value}\n"
        md += "\n"

    # 测试用例列表
    md += "## 测试用例列表\n\n"
    md += f"**总计**: {len(test_cases)} 个测试用例\n\n"

    for i, tc in enumerate(test_cases, 1):
        tc_id = tc.get("id", f"TC{i:03d}")
        desc = tc.get("description", "未命名测试用例")

        md += f"### {tc_id}: {desc}\n\n"

        if tc.get("from_input"):
            md += f"**来源**: {tc['from_input']}\n\n"

        if tc.get("preconditions"):
            md += f"**前置条件**:\n```\n{tc['preconditions']}\n```\n\n"

        steps = tc.get("steps", [])
        if steps:
            md += "**测试步骤**:\n\n"
            md += "| 序号 | 操作 | 预期结果 |\n"
            md += "|------|------|----------|\n"
            for j, step in enumerate(steps, 1):
                action = step.get("action", "-").replace("|", "\\|")
                expected = step.get("expected", "-").replace("|", "\\|")
                md += f"| {j} | {action} | {expected} |\n"
            md += "\n"

    return md


def process_directory(base_dir: str):
    """处理目录下的所有 JSON 文件"""
    for module_dir in os.listdir(base_dir):
        module_path = os.path.join(base_dir, module_dir)
        if not os.path.isdir(module_path):
            continue

        json_file = os.path.join(module_path, "testCase.json")
        if not os.path.exists(json_file):
            print(f"跳过 {module_dir}: 没有 testCase.json")
            continue

        print(f"处理: {module_dir}")

        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            module_name = data.get("module_name", module_dir)
            test_cases = data.get("test_cases", [])
            raw_test_background = data.get("test_background", {})

            # 标准化 test_background
            standardized_bg = standardize_test_case_background(raw_test_background)

            # 更新 JSON 文件中的 test_background
            data["test_background"] = standardized_bg

            # 标准化每个测试用例中的 test_background
            for tc in test_cases:
                if "test_background" in tc:
                    tc["test_background"] = standardize_test_case_background(tc["test_background"])

            # 保存更新后的 JSON
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"  ✓ 更新 testCase.json")

            # 生成 MD 文件
            md_content = generate_md(module_name, test_cases, standardized_bg, "")
            md_file = os.path.join(module_path, "testCase.md")
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(md_content)
            print(f"  ✓ 生成 testCase.md")

        except Exception as e:
            print(f"  ✗ 错误: {e}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        base_dir = sys.argv[1]
    else:
        base_dir = "/home/c22527/project/testcasegen_20260405_224327"

    process_directory(base_dir)
    print("\n✅ 处理完成!")
