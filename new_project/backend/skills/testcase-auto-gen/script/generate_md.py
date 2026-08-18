#!/usr/bin/env python3
"""为已存在的 testCase.json 文件生成对应的 testCase.md 文件
AI_FingerPrint_UUID: 20260408-R7hal79O
"""
import json
import os
from datetime import datetime

def generate_md_for_json(json_path: str, md_path: str):
    """从 JSON 文件生成 MD 文件"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    module_name = data.get('module_name', os.path.basename(os.path.dirname(json_path)))
    test_cases = data.get('test_cases', [])
    test_background = data.get('test_background', {})

    md_content = f'# {module_name} 测试用例\n\n'
    md_content += f'> 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n\n'

    # 测试背景
    md_content += '## 测试背景\n\n'

    # 拓扑信息 - 兼容字符串和字典格式
    topology = test_background.get('topology', {})
    if topology:
        md_content += '### 拓扑信息\n\n'
        if isinstance(topology, dict):
            md_content += f"**拓扑类型**: {topology.get('type', '未指定')}\n\n"
            devices = topology.get('devices', [])
            if devices:
                md_content += "**设备列表**:\n"
                for device in devices:
                    md_content += f"- {device}\n"
                md_content += "\n"
        else:
            # topology 是字符串
            md_content += f"**拓扑描述**: {topology}\n\n"

    # 设备角色
    device_role = test_background.get('device_role', {})
    if device_role:
        md_content += '### 设备角色\n\n'
        if isinstance(device_role, dict):
            for k, v in device_role.items():
                md_content += f"- **{k}**: {v}\n"
        else:
            md_content += f"{device_role}\n"
        md_content += "\n"

    # 基础配置 - 兼容字符串和字典格式
    config = test_background.get('config', test_background.get('base_config', {}))
    if config:
        md_content += '### 基础配置\n\n'
        if isinstance(config, dict):
            for k, v in config.items():
                md_content += f"- **{k}**: {v}\n"
        else:
            md_content += f"{config}\n"
        md_content += "\n"

    # 接口连接
    interfaces = test_background.get('interface_connectivity', [])
    if interfaces:
        md_content += '### 接口连接\n\n'
        md_content += "| 设备 | 接口 | IP地址 | 对端设备 | 对端接口 | 对端IP |\n"
        md_content += "|------|------|--------|----------|----------|--------|\n"
        for iface in interfaces:
            md_content += f"| {iface.get('device', '-')} | {iface.get('interface', '-')} | "
            md_content += f"{iface.get('ip', '-')} | {iface.get('peer_device', '-')} | "
            md_content += f"{iface.get('peer_interface', '-')} | {iface.get('peer_ip', '-')} |\n"
        md_content += "\n"

    # 测试用例列表
    md_content += '## 测试用例列表\n\n'
    md_content += f'**总计**: {len(test_cases)} 个测试用例\n\n'

    for i, tc in enumerate(test_cases, 1):
        tc_id = tc.get('id', f'TC{i:03d}')
        desc = tc.get('description', '未命名测试用例')

        md_content += f'### {tc_id}: {desc}\n\n'

        if tc.get('from_input'):
            md_content += f"**来源**: {tc['from_input']}\n\n"

        if tc.get('preconditions'):
            md_content += f"**前置条件**:\n```\n{tc['preconditions']}\n```\n\n"

        steps = tc.get('steps', [])
        if steps:
            md_content += '**测试步骤**:\n\n'
            md_content += '| 序号 | 操作 | 预期结果 |\n'
            md_content += '|------|------|----------|\n'
            for j, step in enumerate(steps, 1):
                action = step.get('action', '-').replace('|', '\\|')
                expected = step.get('expected', '-').replace('|', '\\|')
                md_content += f'| {j} | {action} | {expected} |\n'
            md_content += '\n'

    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)

    return True


def main():
    base_dir = '/home/c22527/project/testcasegen_20260405_224327'

    for module_dir in os.listdir(base_dir):
        module_path = os.path.join(base_dir, module_dir)
        if os.path.isdir(module_path):
            json_path = os.path.join(module_path, 'testCase.json')
            md_path = os.path.join(module_path, 'testCase.md')

            if os.path.exists(json_path) and not os.path.exists(md_path):
                print(f'生成 {module_dir}/testCase.md ...')
                try:
                    generate_md_for_json(json_path, md_path)
                    print(f'  ✓ 成功')
                except Exception as e:
                    print(f'  ✗ 失败: {e}')


if __name__ == '__main__':
    main()
