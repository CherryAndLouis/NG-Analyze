#!/usr/bin/env python3
"""
H3C网络设备测试点生成工具 - 通用输入版 V2
支持多种输入格式：JSON、TXT、MD、直接文本
支持参考资料融合

输出格式与原版 main_testcase.py 保持一致：
- testCase.json
- testCase.md
- generation_summary.md

【核心约束 - 必须严格遵守】
1. --input_file（或--input_text）指定的内容是生成测试用例的【唯一输入源】
2. --reference_dir 指定的参考资料【仅供风格参考】，绝对不能直接生成测试用例
3. --merge_folder 只能融合 --input_file 指定的内容，不能融合参考资料
4. 参考资料的目的是了解组网情况、功能特性、命令行配置方法，而非复制测试用例

使用方法：
    # 从JSON文件生成
    python main_universal.py --input_file config.json --user h1654006

    # 从TXT文件生成
    python main_universal.py --input_file feature.txt --user h1654006

    # 从直接文本生成
    python main_universal.py --input_text "配置OSPF..." --user h1654006

    # 带参考资料生成（参考资料仅供参考风格，不会直接生成测试用例）
    python main_universal.py --input_file feature.txt --reference_dir ./refs --user h1654006


AI_FingerPrint_UUID: 20260408-91wEyU8R
"""

import sys
import os
import asyncio
import json
import time
import argparse
from datetime import datetime
from typing import Optional, List, Dict
from collections import Counter

# 确保能找到同目录下的模块
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

# 导入模块
try:
    from input_parser import InputParser, validate_input
    from reference_manager import ReferenceManager
    from judge_need_gen_test_case_rule import judge_need_gen_test_case_rule
    from prompt_gen_testCase import gen_testCase, gen_testCase_json, gen_testCase_with_reference
    from read_gen_testCase import read_testCase, parse_testcase_from_md
    from multi_file_merger import MultiFileMerger, merge_folder_inputs
except ImportError as e:
    print(f"导入模块失败: {e}")
    print(f"请确保以下文件存在于 {script_dir}:")
    print("  - input_parser.py")
    print("  - reference_manager.py")
    print("  - judge_need_gen_test_case_rule.py")
    print("  - prompt_gen_testCase.py")
    print("  - read_gen_testCase.py")
    print("  - multi_file_merger.py")
    sys.exit(1)


class TestCaseAuditor:
    """测试用例审计器（简化版）"""

    def audit_test_cases(self, test_cases: List[Dict], source_content: str) -> Dict:
        """审计测试用例质量"""
        if not test_cases:
            return {"score": 0, "issues": ["无测试用例"]}

        issues = []
        scores = []

        # 1. 检查测试用例数量
        if len(test_cases) < 1:
            issues.append("测试用例数量过少")
            scores.append(0)
        elif len(test_cases) < 3:
            scores.append(60)
        else:
            scores.append(100)

        # 2. 检查步骤完整性
        cases_with_steps = sum(1 for tc in test_cases if tc.get("steps") and len(tc["steps"]) > 0)
        step_ratio = cases_with_steps / len(test_cases) if test_cases else 0
        scores.append(step_ratio * 100)
        if step_ratio < 0.8:
            issues.append(f"仅有 {cases_with_steps}/{len(test_cases)} 的测试用例包含步骤")

        # 3. 检查预期结果
        cases_with_expected = sum(
            1 for tc in test_cases
            if any(step.get("expected") for step in tc.get("steps", []))
        )
        expected_ratio = cases_with_expected / len(test_cases) if test_cases else 0
        scores.append(expected_ratio * 100)
        if expected_ratio < 0.8:
            issues.append(f"仅有 {cases_with_expected}/{len(test_cases)} 的测试用例包含预期结果")

        # 4. 检查前置条件
        cases_with_precond = sum(1 for tc in test_cases if tc.get("preconditions"))
        precond_ratio = cases_with_precond / len(test_cases) if test_cases else 0
        scores.append(precond_ratio * 100)

        # 计算总分
        total_score = sum(scores) / len(scores) if scores else 0

        return {
            "score": round(total_score, 1),
            "issues": issues,
            "details": {
                "total_cases": len(test_cases),
                "cases_with_steps": cases_with_steps,
                "cases_with_expected": cases_with_expected,
                "cases_with_preconditions": cases_with_precond
            }
        }


async def process_single_module(
    module_name: str,
    module_name_full: str,
    module_content: str,
    module_workspace: str,
    reference_manager: Optional[ReferenceManager] = None,
    rounds: int = 3,
    enable_audit: bool = True,
    verbose: bool = True
) -> Dict:
    """
    处理单个模块

    Args:
        module_name: 模块名称
        module_name_full: 完整模块路径
        module_content: 模块内容
        module_workspace: 模块工作目录
        reference_manager: 参考资料管理器
        rounds: 生成轮次
        enable_audit: 是否启用审计
        verbose: 是否详细输出

    Returns:
        Dict: 处理结果
    """
    result = {
        "module_name": module_name,
        "module_name_full": module_name_full,
        "success": False,
        "test_cases": [],
        "audit_score": 0,
        "skipped": False,
        "error": None
    }

    print(f"\n{'='*60}")
    print(f"处理模块: {module_name}")
    print(f"完整路径: {module_name_full}")
    print(f"{'='*60}")

    # 判断是否需要生成测试用例
    need_gen = judge_need_gen_test_case_rule(module_name_full, module_content)

    if need_gen == "不需要":
        print(f"跳过（规则判断为不需要生成）: {module_name}")

        # 写入跳过标记文件
        skip_file = os.path.join(module_workspace, "noNeedGenTestCase.txt")
        os.makedirs(module_workspace, exist_ok=True)
        with open(skip_file, 'w', encoding='utf-8') as f:
            f.write(f"模块 {module_name} 根据规则判断不需要生成测试用例\n")
            f.write(f"判断时间: {datetime.now().isoformat()}\n")
            f.write(f"模块路径: {module_name_full}\n")

        result["skipped"] = True
        return result

    # 创建工作目录
    os.makedirs(module_workspace, exist_ok=True)

    # 获取增强内容（如果有参考资料）
    # 【重要约束】参考资料仅用于了解测试风格，绝不会直接生成测试用例
    enhanced_content = module_content
    reference_context = ""
    if reference_manager:
        print(f"\n【参考资料提示】")
        print(f"  - 正在查找相关参考资料用于风格参考...")
        enhanced_content, matched_refs = reference_manager.get_enhanced_context(module_content, module_name)
        if matched_refs:
            print(f"  - 找到 {len(matched_refs)} 个相关参考资料模块")
            print(f"  - 【约束】这些资料仅用于了解测试风格，不会直接生成测试用例")
            print(f"  - 【约束】测试用例将完全基于输入内容生成，不受参考资料内容影响")
            reference_context = enhanced_content
        else:
            print(f"  - 未找到相关参考资料，将直接基于输入内容生成测试用例")

    # 生成测试用例
    all_test_cases = []
    round_results = []
    auditor = TestCaseAuditor() if enable_audit else None

    for round_num in range(1, rounds + 1):
        print(f"\n{'─'*60}")
        print(f"第 {round_num}/{rounds} 轮生成")
        print(f"{'─'*60}")

        # 生成测试用例
        device_map = ""  # 设备映射，可以根据需要扩展

        # 选择生成方式
        if reference_context:
            chat_result = gen_testCase_with_reference(module_name_full, enhanced_content, device_map, reference_context)
        else:
            chat_result = gen_testCase(module_name_full, module_content, device_map)

        if not chat_result:
            print(f"第 {round_num} 轮生成失败")
            round_results.append({
                "round": round_num,
                "success": False,
                "error": "生成失败"
            })
            continue

        # 解析测试用例
        # 首先尝试解析JSON
        test_cases = None
        try:
            json_match = __import__('re').search(r'\{[\s\S]*"test_cases"[\s\S]*\}', chat_result)
            if json_match:
                json_data = json.loads(json_match.group(0))
                test_cases = json_data.get("test_cases", [])
        except:
            pass

        # 如果JSON解析失败，尝试Markdown解析
        if not test_cases:
            test_cases = parse_testcase_from_md(chat_result)

        if not test_cases:
            print(f"第 {round_num} 轮解析失败，跳过")
            round_results.append({
                "round": round_num,
                "success": False,
                "error": "解析失败"
            })
            continue

        print(f"第 {round_num} 轮生成 {len(test_cases)} 个测试用例")

        # 审计测试用例
        if auditor:
            audit_result = auditor.audit_test_cases(test_cases, module_content)
            print(f"审计得分: {audit_result['score']}/100")
            if audit_result['issues']:
                print(f"发现问题: {', '.join(audit_result['issues'])}")
        else:
            audit_result = {"score": 0, "issues": []}

        round_results.append({
            "round": round_num,
            "success": True,
            "test_cases_count": len(test_cases),
            "audit_score": audit_result["score"]
        })

        # 添加到总列表
        all_test_cases.extend(test_cases)

        # 轮次间延迟
        if round_num < rounds:
            print("等待2秒...")
            time.sleep(2)

    if not all_test_cases:
        print(f"未生成任何测试用例")

        # 写入失败标记文件
        fail_file = os.path.join(module_workspace, "failGenTestCase.txt")
        with open(fail_file, 'w', encoding='utf-8') as f:
            f.write(f"模块 {module_name} 生成测试用例失败\n")
            f.write(f"失败时间: {datetime.now().isoformat()}\n")
            f.write(f"模块路径: {module_name_full}\n")
            f.write(f"尝试轮次: {rounds}\n")

        result["error"] = "未生成任何测试用例"
        return result

    # 去重
    print(f"\n去重前: {len(all_test_cases)} 个测试用例")
    unique_test_cases = deduplicate_test_cases(all_test_cases)
    print(f"去重后: {len(unique_test_cases)} 个测试用例")

    # 标准化测试用例格式
    standardized_cases = standardize_test_cases(unique_test_cases)

    # 最终审计
    if auditor:
        final_audit = auditor.audit_test_cases(standardized_cases, module_content)
        result["audit_score"] = final_audit["score"]

    # 提取测试背景
    test_background = extract_test_background(standardized_cases, module_name)

    # 保存测试用例（与原版格式一致）
    save_test_cases(
        module_workspace=module_workspace,
        module_name=module_name,
        test_cases=standardized_cases,
        test_background=test_background,
        module_content=module_content,
        round_results=round_results
    )

    result["success"] = True
    result["test_cases"] = standardized_cases
    print(f"\n成功生成 {len(standardized_cases)} 个测试用例")

    return result


def deduplicate_test_cases(test_cases: List[Dict]) -> List[Dict]:
    """去重测试用例"""
    seen_descriptions = set()
    unique_cases = []

    for tc in test_cases:
        # 使用描述作为去重键
        desc = tc.get("description", "") or tc.get("title", "") or tc.get("purpose", "")
        desc_key = desc.lower().strip()[:100]

        if desc_key and desc_key not in seen_descriptions:
            seen_descriptions.add(desc_key)
            unique_cases.append(tc)

    return unique_cases


def standardize_test_case_background(test_background: Dict) -> Dict:
    """
    标准化单个测试用例的 test_background 字段

    确保格式符合 main_testcase.py 标准：
    {
        "topology": {"type": "拓扑类型", "devices": ["Device1", "Device2"]},
        "interface_connectivity": [
            {"device": "DUT1", "interface": "GE1/0/1", "ip": "10.1.1.1",
             "peer_device": "DUT2", "peer_interface": "GE1/0/1", "peer_ip": "10.1.1.2"}
        ],
        "base_config": {"key": "value"}
    }
    """
    if not test_background:
        return {
            "topology": {"type": "未指定", "devices": []},
            "interface_connectivity": [],
            "base_config": {}
        }

    standardized_bg = {}

    # 1. 标准化 topology（必须是字典，包含 type 和 devices）
    topology = test_background.get("topology", {})
    if isinstance(topology, dict):
        standardized_bg["topology"] = {
            "type": topology.get("type", "未指定"),
            "devices": topology.get("devices", [])
        }
    else:
        # topology 是字符串，转换为标准格式
        topology_str = str(topology) if topology else "未指定"
        standardized_bg["topology"] = {
            "type": topology_str,
            "devices": []
        }

    # 2. 标准化 interface_connectivity（必须是列表）
    interfaces = test_background.get("interface_connectivity", [])
    if isinstance(interfaces, list):
        standardized_bg["interface_connectivity"] = interfaces
    else:
        standardized_bg["interface_connectivity"] = []

    # 3. 标准化 base_config（必须是字典），合并各种可能的配置字段
    base_config = {}

    # 收集所有可能的配置相关字段
    config_fields = ["base_config", "config", "configuration", "configurations", "基础配置", "配置"]
    for field in config_fields:
        field_value = test_background.get(field, {})
        if isinstance(field_value, dict):
            base_config.update(field_value)
        elif isinstance(field_value, str) and field_value:
            base_config[field] = field_value

    # 处理 device_roles 字段（映射到 base_config）
    device_roles = test_background.get("device_roles", test_background.get("设备角色", {}))
    if isinstance(device_roles, dict):
        base_config["设备角色"] = device_roles
    elif isinstance(device_roles, str):
        base_config["设备角色"] = device_roles

    # 处理 test_objective 字段（映射到 base_config）
    test_objective = test_background.get("test_objective", test_background.get("测试目的", ""))
    if test_objective:
        base_config["测试目的"] = test_objective

    standardized_bg["base_config"] = base_config

    return standardized_bg


def standardize_test_cases(test_cases: List[Dict]) -> List[Dict]:
    """标准化测试用例格式（包括 test_background 字段）"""
    standardized = []

    for i, tc in enumerate(test_cases):
        # 标准化ID
        tc_id = tc.get("id", f"test_case_{i}")
        if not tc_id.startswith("TC") and not tc_id.startswith("test_case"):
            tc_id = f"TC{str(i+1).zfill(3)}"

        # 标准化描述
        description = tc.get("description", "") or tc.get("title", "") or tc.get("purpose", "")

        # 标准化步骤
        steps = tc.get("steps", [])
        standardized_steps = []
        for step in steps:
            if isinstance(step, dict):
                standardized_steps.append({
                    "action": step.get("action", step.get("步骤", "")),
                    "expected": step.get("expected", step.get("预期结果", step.get("预期", "")))
                })
            elif isinstance(step, str):
                standardized_steps.append({
                    "action": step,
                    "expected": ""
                })

        # 标准化 test_background 字段
        raw_test_background = tc.get("test_background", {})
        standardized_test_background = standardize_test_case_background(raw_test_background)

        standardized.append({
            "id": tc_id,
            "description": description,
            "from_input": tc.get("from_input", description),
            "L6_name": tc.get("L6_name", []),
            "preconditions": tc.get("preconditions", tc.get("前置条件", "")),
            "steps": standardized_steps,
            "test_background": standardized_test_background
        })

    return standardized


def extract_test_background(test_cases: List[Dict], module_name: str) -> Dict:
    """
    从测试用例中提取测试背景（与 main_testcase.py 格式一致）

    标准格式：
    {
        "topology": {"type": "拓扑类型", "devices": ["Device1", "Device2"]},
        "interface_connectivity": [
            {"device": "DUT1", "interface": "GE1/0/1", "ip": "10.1.1.1",
             "peer_device": "DUT2", "peer_interface": "GE1/0/1", "peer_ip": "10.1.1.2"}
        ],
        "base_config": {"key": "value"}
    }
    """
    # 默认标准格式
    default_bg = {
        "topology": {"type": "未指定", "devices": []},
        "interface_connectivity": [],
        "base_config": {}
    }

    if not test_cases:
        return default_bg

    # 从第一个测试用例提取背景
    first_case_bg = test_cases[0].get("test_background", {})

    if not first_case_bg:
        return default_bg

    # 构建标准格式的 test_background
    standardized_bg = {}

    # 1. 标准化 topology（必须是字典，包含 type 和 devices）
    topology = first_case_bg.get("topology", {})
    if isinstance(topology, dict):
        # 已经是字典格式，确保有必要的字段
        standardized_bg["topology"] = {
            "type": topology.get("type", "未指定"),
            "devices": topology.get("devices", [])
        }
    else:
        # topology 是字符串，转换为标准格式
        topology_str = str(topology) if topology else "未指定"
        standardized_bg["topology"] = {
            "type": topology_str,
            "devices": []
        }

    # 2. 标准化 interface_connectivity（必须是列表）
    interfaces = first_case_bg.get("interface_connectivity", [])
    if isinstance(interfaces, list):
        standardized_bg["interface_connectivity"] = interfaces
    else:
        standardized_bg["interface_connectivity"] = []

    # 3. 标准化 base_config（必须是字典）
    config = first_case_bg.get("base_config", first_case_bg.get("config", {}))
    if isinstance(config, dict):
        standardized_bg["base_config"] = config
    elif isinstance(config, str) and config:
        # 如果是字符串，包装成字典
        standardized_bg["base_config"] = {"配置说明": config}
    else:
        standardized_bg["base_config"] = {}

    return standardized_bg


def save_test_cases(
    module_workspace: str,
    module_name: str,
    test_cases: List[Dict],
    test_background: Dict,
    module_content: str,
    round_results: List[Dict]
):
    """
    保存测试用例（与原版格式一致）

    输出文件：
    - testCase.json: 结构化测试用例
    - testCase.md: 人类可读的测试用例文档
    - generation_summary.md: 生成过程汇总
    """
    # 创建目录
    if not os.path.exists(module_workspace):
        os.makedirs(module_workspace)

    # 1. 保存 testCase.json（与原版格式一致）
    json_output = {
        "module_name": module_name,
        "test_background": test_background,
        "test_cases": test_cases
    }

    json_file = os.path.join(module_workspace, "testCase.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(json_output, f, ensure_ascii=False, indent=2)
    print(f"已保存: {json_file}")

    # 2. 保存 testCase.md（与原版格式一致）
    md_content = generate_markdown_document(module_name, test_cases, test_background, module_content)
    md_file = os.path.join(module_workspace, "testCase.md")
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"已保存: {md_file}")

    # 3. 保存 generation_summary.md（与原版格式一致）
    summary_content = generate_summary_document(module_name, test_cases, round_results, test_background)
    summary_file = os.path.join(module_workspace, "generation_summary.md")
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(summary_content)
    print(f"已保存: {summary_file}")


def generate_markdown_document(
    module_name: str,
    test_cases: List[Dict],
    test_background: Dict,
    module_content: str
) -> str:
    """生成Markdown格式的测试用例文档（与原版格式一致）"""
    md = f"# {module_name} 测试用例\n\n"
    md += f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    # 测试背景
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

    # 功能描述（摘要）
    if module_content:
        md += "## 功能描述\n\n"
        preview = module_content[:500] + "..." if len(module_content) > 500 else module_content
        md += f"{preview}\n\n"

    # 测试用例列表
    md += "## 测试用例列表\n\n"
    md += f"**总计**: {len(test_cases)} 个测试用例\n\n"

    for i, tc in enumerate(test_cases, 1):
        tc_id = tc.get("id", f"TC{i:03d}")
        description = tc.get("description", "未命名测试用例")

        md += f"### {tc_id}: {description}\n\n"

        # 来源
        if tc.get("from_input"):
            md += f"**来源**: {tc['from_input']}\n\n"

        # 前置条件
        if tc.get("preconditions"):
            md += f"**前置条件**:\n```\n{tc['preconditions']}\n```\n\n"

        # 测试步骤
        steps = tc.get("steps", [])
        if steps:
            md += "**测试步骤**:\n\n"
            md += "| 序号 | 操作 | 预期结果 |\n"
            md += "|------|------|----------|\n"
            for j, step in enumerate(steps, 1):
                action = step.get("action", "-")
                expected = step.get("expected", "-")
                # 转义表格中的竖线
                action = action.replace("|", "\\|")
                expected = expected.replace("|", "\\|")
                md += f"| {j} | {action} | {expected} |\n"
            md += "\n"

    return md


def generate_summary_document(
    module_name: str,
    test_cases: List[Dict],
    round_results: List[Dict],
    test_background: Dict
) -> str:
    """生成生成过程汇总文档（与原版格式一致）"""
    md = f"# {module_name} 测试用例生成汇总\n\n"
    md += f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    # 概览
    md += "## 生成概览\n\n"
    md += f"- **模块名称**: {module_name}\n"
    md += f"- **测试用例总数**: {len(test_cases)}\n"
    md += f"- **生成轮次**: {len(round_results)}\n\n"

    # 轮次统计
    if round_results:
        md += "## 轮次统计\n\n"
        md += "| 轮次 | 状态 | 测试用例数 | 审计得分 |\n"
        md += "|------|------|------------|----------|\n"
        for rr in round_results:
            status = "成功" if rr.get("success") else "失败"
            count = rr.get("test_cases_count", 0) if rr.get("success") else "-"
            score = rr.get("audit_score", "-")
            md += f"| {rr.get('round', '-')} | {status} | {count} | {score} |\n"
        md += "\n"

    # 测试用例清单
    md += "## 测试用例清单\n\n"
    for i, tc in enumerate(test_cases, 1):
        tc_id = tc.get("id", f"TC{i:03d}")
        description = tc.get("description", "未命名")
        steps_count = len(tc.get("steps", []))
        md += f"{i}. **{tc_id}**: {description} ({steps_count} 步)\n"

    return md


async def process_universal_input(
    input_source: str,
    input_type: str,
    workspace: str,
    reference_dir: str = "",
    testcase_rounds: int = 3,
    enable_audit: bool = True,
    verbose: bool = True,
    merge_folder: bool = False,
    merge_strategy: str = "smart",
    merge_threshold: float = 0.6
) -> dict:
    """
    处理通用输入

    Args:
        input_source: 输入源（文件路径或文本）
        input_type: 输入类型
        workspace: 工作目录
        reference_dir: 参考资料目录
        testcase_rounds: 生成轮次
        enable_audit: 是否启用审计
        verbose: 是否详细输出
    """
    result = {
        "success_modules": 0,
        "fail_modules": 0,
        "skipped_modules": 0,
        "modules": [],
        "workspace": workspace
    }

    print(f"\n{'#'*60}")
    print(f"H3C网络设备测试点生成工具 - 通用输入版 V2")
    print(f"{'#'*60}")

    # 【核心约束提示】明确显示输入源和参考资料的角色
    print(f"\n{'='*60}")
    print(f"【核心约束 - 参数角色定义】")
    print(f"{'='*60}")
    print(f"✅ 测试用例输入源: {input_source[:100]}{'...' if len(input_source) > 100 else ''}")
    print(f"   → 所有测试用例将【仅基于此输入】生成")
    print(f"   → 输入类型: {input_type}")
    if reference_dir:
        print(f"\n📖 参考资料: {reference_dir}")
        print(f"   → 【仅供参考】了解组网、功能、命令行配置方法")
        print(f"   → 【严禁】直接使用参考资料生成测试用例")
        print(f"   → 【严禁】将参考资料内容作为测试用例的输入源")
    if merge_folder:
        print(f"\n🔀 融合模式: 已启用")
        print(f"   → 仅融合【输入源】文件夹内的内容")
        print(f"   → 【严禁】融合参考资料目录的内容")
    print(f"{'='*60}\n")

    print(f"工作目录: {workspace}")
    print(f"{'#'*60}\n")

    # 初始化参考资料管理器（仅用于风格参考，不用于生成测试用例）
    reference_manager = None
    if reference_dir and os.path.isdir(reference_dir):
        print(f"\n初始化参考资料管理器...")
        print(f"【提示】参考资料仅供了解测试风格，不会直接生成测试用例")
        reference_manager = ReferenceManager(reference_dir=reference_dir, verbose=verbose)

    # 解析输入（支持多文件融合）
    modules = None
    if merge_folder and input_type == "folder" and os.path.isdir(input_source):
        try:
            print(f"\n启用多文件融合模式...")
            print(f"融合策略: {merge_strategy}")
            print(f"相似度阈值: {merge_threshold}")

            merger = MultiFileMerger(verbose=verbose)
            merged_modules = merger.merge_folder(input_source, merge_strategy, merge_threshold)

            # 转换为普通模块格式
            modules = []
            for mm in merged_modules:
                modules.append({
                    "module_name": mm.module_name,
                    "module_name_full": mm.module_name_full,
                    "content": mm.content,
                    "_source_files": mm.source_files,
                    "_merged_count": len(mm.original_modules)
                })

            print(f"\n融合后得到 {len(modules)} 个模块")
        except Exception as e:
            print(f"多文件融合失败: {e}")
            import traceback
            traceback.print_exc()
            result["error"] = str(e)
            return result
    else:
        # 普通解析模式
        try:
            parser = InputParser(verbose=verbose)
            modules = parser.parse(input_source, input_type)
        except Exception as e:
            print(f"解析输入失败: {e}")
            import traceback
            traceback.print_exc()
            result["error"] = str(e)
            return result

    if not modules:
        print("未提取到任何模块")
        result["error"] = "未提取到任何模块"
        return result

    print(f"\n提取到 {len(modules)} 个模块")

    # 处理每个模块
    for idx, module in enumerate(modules, 1):
        module_name = module["module_name"]
        module_name_full = module["module_name_full"]
        module_content = module["content"]

        print(f"\n{'='*60}")
        print(f"[{idx}/{len(modules)}] 处理模块: {module_name}")
        print(f"{'='*60}")

        # 创建模块工作目录
        module_workspace = os.path.join(workspace, module_name)

        # 检查是否已存在
        testcase_json = os.path.join(module_workspace, "testCase.json")
        testcase_md = os.path.join(module_workspace, "testCase.md")

        if os.path.exists(testcase_json) and os.path.exists(testcase_md):
            print(f"模块已存在，跳过: {module_name}")
            result["success_modules"] += 1
            result["skipped_modules"] += 1
            result["modules"].append({
                "name": module_name,
                "success": True,
                "skipped": True
            })
            continue

        # 处理模块
        try:
            module_result = await process_single_module(
                module_name=module_name,
                module_name_full=module_name_full,
                module_content=module_content,
                module_workspace=module_workspace,
                reference_manager=reference_manager,
                rounds=testcase_rounds,
                enable_audit=enable_audit,
                verbose=verbose
            )

            result["modules"].append({
                "name": module_name,
                "success": module_result["success"],
                "skipped": module_result["skipped"],
                "test_cases_count": len(module_result.get("test_cases", [])),
                "audit_score": module_result.get("audit_score", 0)
            })

            if module_result["skipped"]:
                result["skipped_modules"] += 1
            elif module_result["success"]:
                result["success_modules"] += 1
            else:
                result["fail_modules"] += 1

        except Exception as e:
            print(f"处理模块失败 {module_name}: {e}")
            import traceback
            traceback.print_exc()
            result["fail_modules"] += 1
            result["modules"].append({
                "name": module_name,
                "success": False,
                "error": str(e)
            })

        # 模块间延迟
        if idx < len(modules):
            print("等待5秒后处理下一个模块...")
            time.sleep(5)

    # 保存总体汇总
    save_overall_summary(workspace, result)

    return result


def save_overall_summary(workspace: str, result: dict):
    """保存总体汇总"""
    summary_file = os.path.join(workspace, "overall_summary.md")

    md = f"# 测试用例生成总体汇总\n\n"
    md += f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    md += "## 统计\n\n"
    md += f"- **成功模块**: {result['success_modules']}\n"
    md += f"- **失败模块**: {result['fail_modules']}\n"
    md += f"- **跳过模块**: {result['skipped_modules']}\n"
    md += f"- **工作目录**: {workspace}\n\n"

    md += "## 模块列表\n\n"
    md += "| 模块名称 | 状态 | 测试用例数 | 审计得分 |\n"
    md += "|----------|------|------------|----------|\n"

    for m in result.get("modules", []):
        status = "跳过" if m.get("skipped") else ("成功" if m.get("success") else "失败")
        count = m.get("test_cases_count", "-")
        score = m.get("audit_score", "-")
        md += f"| {m.get('name', '-')} | {status} | {count} | {score} |\n"

    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"\n已保存总体汇总: {summary_file}")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="H3C网络设备测试点生成工具 - 通用输入版 V2",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:

  # 从JSON文件生成（兼容原格式）
  python main_universal.py --input_file config.json --user h1654006

  # 从TXT文件生成
  python main_universal.py --input_file feature.txt --user h1654006

  # 直接文本输入
  python main_universal.py --input_text "配置OSPF基本功能..." --user h1654006

  # 带参考资料生成
  python main_universal.py --input_file feature.txt --reference_dir ./refs --user h1654006

  # 批量处理文件夹
  python main_universal.py --input_file ./json_folder --input_type folder --user h1654006
        """
    )

    # 输入参数
    parser.add_argument(
        '--input_file', '-f',
        type=str,
        help='输入文件路径（支持JSON/TXT/MD）'
    )
    parser.add_argument(
        '--input_text', '-t',
        type=str,
        help='直接输入文本内容'
    )
    parser.add_argument(
        '--input_type',
        type=str,
        default='auto',
        choices=['auto', 'json', 'txt', 'md', 'text', 'folder'],
        help='输入类型（默认auto自动检测）'
    )
    parser.add_argument(
        '--user', '-u',
        type=str,
        required=True,
        help='用户名（用于创建工作目录）'
    )
    parser.add_argument(
        '--workspace', '-w',
        type=str,
        default='',
        help='工作区名称（默认自动生成）'
    )
    parser.add_argument(
        '--reference_dir', '-r',
        type=str,
        default='',
        help='参考资料目录路径（包含相关JSON文件）'
    )
    parser.add_argument(
        '--testcase_rounds',
        type=int,
        default=3,
        help='测试用例生成轮次（默认3）'
    )
    parser.add_argument(
        '--no-audit',
        action='store_true',
        help='禁用审计功能'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )
    parser.add_argument(
        '--merge_folder',
        action='store_true',
        help='融合文件夹下所有文件作为共同输入（多文件相互参考）'
    )
    parser.add_argument(
        '--merge_strategy',
        type=str,
        default='smart',
        choices=['smart', 'group_by_name', 'group_by_keyword', 'none'],
        help='多文件融合策略（仅当--merge_folder时生效）'
    )
    parser.add_argument(
        '--merge_threshold',
        type=float,
        default=0.6,
        help='融合相似度阈值（0.0-1.0，仅当--merge_folder时生效）'
    )

    args = parser.parse_args()

    # 验证输入
    if not args.input_file and not args.input_text:
        parser.error("必须指定 --input_file 或 --input_text 其中之一")

    # 设置工作目录 - 输出到 /home/c22527/project/{username}/ 下
    if args.workspace:
        workspace = args.workspace
    else:
        # 默认输出到 /home/{username}/project/ 目录下
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        workspace = f"/home/{args.user}/project/testcasegen_{timestamp}"

    # 确保目录存在
    os.makedirs(workspace, exist_ok=True)

    # 确定输入源和类型
    if args.input_text:
        input_source = args.input_text
        input_type = "text"
    else:
        input_source = args.input_file
        input_type = args.input_type

    # 处理输入
    result = await process_universal_input(
        input_source=input_source,
        input_type=input_type,
        workspace=workspace,
        reference_dir=args.reference_dir,
        testcase_rounds=args.testcase_rounds,
        enable_audit=not args.no_audit,
        verbose=args.verbose,
        merge_folder=args.merge_folder,
        merge_strategy=args.merge_strategy,
        merge_threshold=args.merge_threshold
    )

    # 打印结果
    print(f"\n{'#'*60}")
    print("处理完成")
    print(f"{'#'*60}")
    print(f"成功: {result['success_modules']} 个模块")
    print(f"失败: {result['fail_modules']} 个模块")
    print(f"跳过: {result['skipped_modules']} 个模块")
    print(f"工作目录: {workspace}")

    # 保存结果JSON
    result_file = os.path.join(workspace, "generation_result.json")
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"结果已保存: {result_file}")


def main_wrapper():
    """主函数包装器"""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n程序被中断")


if __name__ == "__main__":
    main_wrapper()
