#!/usr/bin/env python3
"""
H3C网络设备测试点生成工具（带迭代审计优化功能 + 增量开发支持）

功能：
1. 从产品配置手册（press文档）生成测试点文件（testCase.md和testCase.json）
2. 🆕 支持多轮迭代生成+审计优化模式：每轮生成后立即审计，审计结果反馈给下一轮
3. 🆕🔥 支持增量开发：自动检测已生成的模块，跳过已存在的测试用例，避免重复生成
4. 基于NeTestLLM论文的测试用例审计功能（Test Case Verification）
5. 自动去重合并，最终输出高质量的测试用例集

工作流程（迭代审计优化模式）：
┌─────────────────────────────────────────────────────────────┐
│  第1轮：生成测试用例                                          │
│    ↓                                                         │
│  审计第1轮结果（覆盖度、深度、正确性等5维度）                   │
│    ↓                                                         │
│  第2轮：基于第1轮审计反馈 → 生成改进的测试用例                   │
│    ↓                                                         │
│  审计第2轮结果                                                │
│    ↓                                                         │
│  第3轮：基于第2轮审计反馈 → 生成进一步改进的测试用例              │
│    ↓                                                         │
│  审计第3轮结果                                                │
│    ↓                                                         │
│  汇总所有轮次 → 去重 → 输出最终结果                             │
└─────────────────────────────────────────────────────────────┘

增量开发机制：
┌─────────────────────────────────────────────────────────────┐
│  检测模块目录下是否同时存在：                                  │
│  - testCase.json                                             │
│  - testCase.md                                               │
│    ↓                                                         │
│  若同时存在 → 跳过该模块，标记为"已存在"                        │
│  若不存在 → 正常生成流程                                      │
└─────────────────────────────────────────────────────────────┘

优势：
- ✅ 每轮都基于前一轮的审计反馈改进，质量逐轮提升
- ✅ 避免重复生成相同类型的测试用例
- ✅ 自动发现并补充缺失的测试场景
- ✅ 最终输出质量更高、覆盖更全面的测试用例集
- 🔥 支持断点续传，程序中断后可继续执行未完成的模块
- 🔥 节省时间和API调用成本，只处理未完成的模块

审计方法参考论文：
- arXiv:2510.13248v1 [cs.NI] - "Automated Network Protocol Testing with LLM Agents"
- 评估维度：覆盖广度、覆盖深度、正确性、完整性、可执行性

作者：基于main.py改造，专注测试点生成与迭代审计优化
版本：v2.0 (增量开发版)



AI_FingerPrint_UUID: 20260511-sduqqUp7
"""

import json
import sys
import os
import asyncio
import shutil
import glob
import re
from typing import Optional, List, Dict, Tuple
from difflib import SequenceMatcher
from collections import OrderedDict
from datetime import datetime
# from test_sirch import get_sirch_response  # 注释掉，因为模块不存在且只在注释代码中使用
# 导入现有模块
from read_json import read_json_file, split_module_name
# from prompt_judge_need_gen_testCase import judge_need_gen_test_case  # 已替换为规则引擎v3
from judge_need_gen_test_case_rule import judge_need_gen_test_case_rule as judge_need_gen_test_case
from prompt_gen_testCase import gen_testCase
# from claude_code_agent import stream_generate_testcase_response  # 已禁用（skill调用失败：Fatal error in message reader）

# 回退到方案3/5之前（2024-04-13）- 使用简单的包装函数
from generate_testcase_wrapper import stream_generate_testcase_response
from display_files import display_testcase_files
from read_gen_testCase import read_testCase

# 🆕 导入增强功能（方案C集成）
from main_testcase_enhanced import enhance_gen_test_case_prompt

# 🆕 导入命令行校验功能（2024-04-13）
try:
    from command_validator import TestCaseValidator
    COMMAND_VALIDATION_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  命令行校验模块导入失败: {e}")
    print(f"   命令行校验功能将不可用")
    COMMAND_VALIDATION_AVAILABLE = False

# ===== Display 字段修复配置（2026-05-14 Fix Round） =====
ENABLE_DISPLAY_FIELD_FIX = True  # 是否启用 display 字段修复（Fix Round）
# ====================================================

# ===== v2.2命令验证集成开始 =====
# 导入v2.2命令验证器
try:
    from command_validator_v2_2 import CommandValidator
    V2_2_COMMAND_VALIDATOR_AVAILABLE = True
    v2_2_command_validator = CommandValidator()
    print("✅ v2.2命令验证器已加载")
except ImportError as e:
    print(f"⚠️  v2.2命令验证器导入失败: {e}")
    V2_2_COMMAND_VALIDATOR_AVAILABLE = False
    v2_2_command_validator = None
# ===== v2.2命令验证集成结束 =====

# 清除代理环境变量
proxy_vars = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]
for var in proxy_vars:
    os.environ.pop(var, None)

# ⭐ 设置Anthropic相关环境变量（与main_yaml_to_script.py保持一致）
os.environ["ANTHROPIC_BASE_URL"] = "http://10.144.41.149:4000/"
os.environ["ANTHROPIC_AUTH_TOKEN"] = "xx"

# ⭐ 多轮迭代策略配置（2026-04-29新增）
ROUND_STRATEGY = {
    1: {
        "name": "核心功能测试",
        "target_count": "6-8个",
        "type": "正向测试",
        "focus": [
            "基本功能配置",
            "主要参数配置（如cost-offset、max、not-advertise）",
            "基础验证（配置 + 协议状态 + 路由表）"
        ],
        "exclude": [
            "配置删除",
            "配置冲突",
            "参数遍历",
            "边界值测试"
        ]
    },
    2: {
        "name": "参数遍历和组合测试",
        "target_count": "5-6个",
        "type": "正向测试 + 参数遍历",
        "focus": [
            "其他参数配置（如instance、tag、type）",
            "参数组合测试",
            "完整验证（LSDB + 路由表 + FIB + 流量/ping）"
        ],
        "exclude": [
            "与第1轮重复的测试用例",
            "配置删除",
            "边界值测试"
        ]
    },
    3: {
        "name": "负向和边界测试",
        "target_count": "3-4个",
        "type": "负向测试 + 边界测试",
        "focus": [
            "配置删除",
            "配置冲突",
            "异常输入",
            "边界值验证（在步骤中验证，不是单独用例）"
        ],
        "exclude": [
            "与第1、2轮重复的测试用例",
            "基础功能测试（已在第1轮覆盖）"
        ]
    }
}


class TestCaseAuditor:
    """
    测试用例审计器（最终优化版）

    评估优先级：
    【最高优先级】
    1. 正确性（Correctness）：测试逻辑和步骤的正确性
    2. 可执行性（Reproducibility）：测试点的可执行性和可复现性

    【核心优先级】
    3. 需求覆盖率（Requirement Coverage）：JSON资料中每句话的覆盖情况
    4. 负向测试覆盖（Negative Testing）：配置删除、配置冲突等负向测试

    【次要优先级】
    5. 边界值覆盖（Boundary Coverage）：边界值在测试步骤中覆盖，而非新增测试用例

    核心原则：
    - 避免过度复杂的测试用例（如配置IS-IS链路开销）
    - 避免过于简单的测试用例（如配置IS-IS路由聚合）
    - 每轮迭代基于上一轮的结果进行改进
    - 审计报告清晰明确，给出具体改进方向
    """

    def __init__(self, threshold: float = 0.85):
        """
        初始化审计器

        Args:
            threshold: 相似度阈值，用于去重和相似度判断
        """
        self.threshold = threshold

    def audit_test_cases(
        self,
        test_cases: List[Dict],
        module_name: str,
        module_content: str = ""
    ) -> Dict:
        """
        审计测试点

        Args:
            test_cases: 测试点列表
            module_name: 模块名称
            module_content: 模块内容（用于评估覆盖广度）

        Returns:
            dict: 审计结果，包含各项评分和建议
        """
        audit_result = {
            "module_name": module_name,
            "total_test_cases": len(test_cases),
            "timestamp": datetime.now().isoformat(),
            "scores": {},
            "details": {},
            "suggestions": []
        }

        # ===== 最高优先级：正确性和可执行性 =====

        # 1. 正确性评估（最高优先级）
        correctness_score = self._evaluate_correctness(test_cases)
        audit_result["scores"]["correctness"] = correctness_score

        # 2. 可执行性评估（最高优先级）
        reproducibility_score = self._evaluate_reproducibility(test_cases)
        audit_result["scores"]["reproducibility"] = reproducibility_score

        # ===== 核心优先级：需求覆盖率和负向测试 =====

        # 3. 需求覆盖率评估（核心优先级）
        requirement_coverage_score = self._evaluate_requirement_coverage(test_cases, module_content)
        audit_result["scores"]["requirement_coverage"] = requirement_coverage_score

        # 4. 负向测试覆盖评估（核心优先级）
        negative_testing_score = self._evaluate_negative_testing(test_cases)
        audit_result["scores"]["negative_testing"] = negative_testing_score

        # ===== 次要优先级：边界值覆盖 =====

        # 5. 边界值覆盖评估（次要优先级 - 在步骤中覆盖）
        boundary_coverage_score = self._evaluate_boundary_coverage_in_steps(test_cases)
        audit_result["scores"]["boundary_coverage"] = boundary_coverage_score

        # 6. 复杂度评估（新增：避免过度复杂或过于简单）
        complexity_score = self._evaluate_complexity(test_cases)
        audit_result["scores"]["complexity"] = complexity_score

        # 7. 综合评分（0-10分制）
        overall_score = self._calculate_overall_score(audit_result["scores"])
        audit_result["scores"]["overall"] = overall_score

        # 8. 生成改进建议（基于上一轮结果）
        suggestions = self._generate_suggestions(test_cases, audit_result["scores"], module_content)
        audit_result["suggestions"] = suggestions

        # 9. 生成详细的审计报告
        audit_result["details"] = self._generate_detailed_report(test_cases, audit_result)

        return audit_result

    def _evaluate_functional_coverage(self, test_cases: List[Dict], module_content: str) -> Dict:
        """
        评估功能覆盖度

        核心要求：多加功能测试用例
        """
        # 提取所有测试点的描述
        all_text = " ".join([
            tc.get("description", "") + " " + tc.get("from_input", "")
            for tc in test_cases
        ])

        # 定义功能测试关键词类别（重点）
        functional_keywords = {
            "配置功能": ["配置", "设置", "开启", "关闭", "启用", "禁用"],
            "状态验证": ["验证", "检查", "确认", "测试", "查看", "显示"],
            "功能实现": ["实现", "支持", "能够", "可以", "允许"],
            "协议相关": ["路由", "交换", "VLAN", "MAC", "IP", "ARP", "BGP", "OSPF"],
            "拓扑相关": ["拓扑", "组网", "连接", "链路", "接口", "端口"],
            "配置验证": ["生效", "保存", "应用", "刷新"]
        }

        coverage = {}
        total_keywords = 0
        covered_keywords = 0

        for category, keywords in functional_keywords.items():
            category_count = 0
            category_covered = 0

            for keyword in keywords:
                total_keywords += 1
                category_count += 1
                if keyword in all_text:
                    covered_keywords += 1
                    category_covered += 1

            coverage[category] = {
                "total": category_count,
                "covered": category_covered,
                "rate": category_covered / category_count if category_count > 0 else 0
            }

        # 计算总体覆盖率
        overall_rate = covered_keywords / total_keywords if total_keywords > 0 else 0
        score = min(10, overall_rate * 10)  # 转换为10分制

        # 统计功能测试用例数量
        functional_test_count = 0
        for tc in test_cases:
            desc = tc.get("description", "").lower()
            if any(kw in desc for kw in ["配置", "验证", "测试", "功能", "实现"]):
                functional_test_count += 1

        return {
            "score": round(score, 2),
            "coverage_details": coverage,
            "overall_coverage_rate": round(overall_rate * 100, 2),
            "functional_test_count": functional_test_count,
            "functional_test_ratio": round(functional_test_count / len(test_cases) * 100, 2) if test_cases else 0
        }

    def _evaluate_negative_testing(self, test_cases: List[Dict]) -> Dict:
        """
        评估负向测试覆盖

        核心要求：增加配置删除、配置冲突等负向测试场景
        """
        negative_test_count = 0
        negative_types = {
            "配置删除": ["删除", "移除", "undo", "取消", "清除"],
            "配置冲突": ["冲突", "矛盾", "重复", "覆盖"],
            "异常输入": ["无效", "非法", "错误", "异常", "超出", "不足"],
            "错误处理": ["失败", "故障", "恢复", "回滚"],
            "权限问题": ["拒绝", "禁止", "权限", "认证"]
        }

        found_negative_types = set()

        for tc in test_cases:
            description = tc.get("description", "").lower()
            steps = tc.get("steps", [])

            # 检查是否包含负向测试关键词
            is_negative = False
            for neg_type, keywords in negative_types.items():
                if any(kw in description for kw in keywords):
                    is_negative = True
                    found_negative_types.add(neg_type)
                    break

            # 也检查步骤中是否包含负向测试
            if not is_negative:
                for step in steps:
                    step_text = step.get("action", "").lower()
                    for neg_type, keywords in negative_types.items():
                        if any(kw in step_text for kw in keywords):
                            is_negative = True
                            found_negative_types.add(neg_type)
                            break
                    if is_negative:
                        break

            if is_negative:
                negative_test_count += 1

        # 计算评分
        total = len(test_cases)
        negative_ratio = negative_test_count / total if total > 0 else 0

        # 负向测试应该占总测试用例的20%-40%
        if negative_ratio >= 0.3:
            score = 10
        elif negative_ratio >= 0.2:
            score = 8
        elif negative_ratio >= 0.1:
            score = 6
        elif negative_ratio >= 0.05:
            score = 4
        else:
            score = max(1, negative_ratio * 50)  # 至少1分

        return {
            "score": round(score, 2),
            "negative_test_count": negative_test_count,
            "negative_test_ratio": round(negative_ratio * 100, 2),
            "found_negative_types": list(found_negative_types),
            "missing_negative_types": [k for k in negative_types.keys() if k not in found_negative_types]
        }

    def _evaluate_boundary_coverage_in_steps(self, test_cases: List[Dict]) -> Dict:
        """
        评估边界值覆盖（次要优先级）

        新要求：边界值应该在测试步骤中覆盖，而不是新增测试用例
        """
        boundary_keywords = {
            "边界值": ["边界", "最大值", "最小值", "上限", "下限", "极限"],
            "数量限制": ["最大", "最小", "超出", "不足", "限制", "上限"],
            "长度限制": ["最长", "最短", "超出长度", "长度限制"],
            "范围限制": ["范围", "区间", "超出范围", "合法范围", "非法范围"]
        }

        total_test_cases = len(test_cases)
        cases_with_boundary_in_steps = 0
        found_boundary_types = set()

        for tc in test_cases:
            steps = tc.get("steps", [])
            has_boundary_in_steps = False

            # 检查步骤中是否包含边界值测试
            for step in steps:
                step_text = step.get("action", "").lower() + " " + step.get("expected", "").lower()
                for bound_type, keywords in boundary_keywords.items():
                    if any(kw in step_text for kw in keywords):
                        has_boundary_in_steps = True
                        found_boundary_types.add(bound_type)
                        break
                if has_boundary_in_steps:
                    break

            if has_boundary_in_steps:
                cases_with_boundary_in_steps += 1

        # 计算评分
        boundary_ratio = cases_with_boundary_in_steps / total_test_cases if total_test_cases > 0 else 0

        # 边界值覆盖建议：30%-50%的测试用例在步骤中包含边界值验证
        if boundary_ratio >= 0.5:
            score = 10
        elif boundary_ratio >= 0.4:
            score = 9
        elif boundary_ratio >= 0.3:
            score = 8
        elif boundary_ratio >= 0.2:
            score = 6
        elif boundary_ratio >= 0.1:
            score = 4
        else:
            score = max(1, boundary_ratio * 50)

        return {
            "score": round(score, 2),
            "cases_with_boundary_in_steps": cases_with_boundary_in_steps,
            "coverage_ratio": round(boundary_ratio * 100, 2),
            "found_boundary_types": list(found_boundary_types),
            "recommendation": "边界值应该在测试步骤中验证，而不是单独的测试用例"
        }

    def _evaluate_complexity(self, test_cases: List[Dict]) -> Dict:
        """
        评估测试用例复杂度（新增）

        目标：避免过于复杂或过于简单的测试用例
        """
        if not test_cases:
            # ⭐ 修复：返回完整的字典结构，避免KeyError
            return {
                "score": 0,
                "avg_steps": 0,
                "max_steps": 0,
                "min_steps": 0,
                "too_complex_count": 0,
                "too_simple_count": 0,
                "complexity_issues": ["⚠️ 没有测试用例，无法评估复杂度"]
            }

        complexity_issues = []
        total_steps = 0
        max_steps = 0
        min_steps = float('inf')
        too_complex_cases = []
        too_simple_cases = []

        for tc in test_cases:
            steps = tc.get("steps", [])
            step_count = len(steps)
            total_steps += step_count

            if step_count > max_steps:
                max_steps = step_count
            if step_count < min_steps:
                min_steps = step_count

            # 判断复杂度
            description = tc.get("description", "")
            tc_id = tc.get("id", "")

            # 过于复杂：步骤超过10个
            if step_count > 10:
                too_complex_cases.append({
                    "id": tc_id,
                    "description": description[:50],
                    "steps": step_count
                })
                complexity_issues.append(f"测试用例 {tc_id} 过于复杂：{step_count}个步骤（建议≤10步）")

            # 过于简单：步骤少于3个
            elif step_count < 3:
                too_simple_cases.append({
                    "id": tc_id,
                    "description": description[:50],
                    "steps": step_count
                })
                complexity_issues.append(f"测试用例 {tc_id} 过于简单：{step_count}个步骤（建议≥3步）")

        avg_steps = total_steps / len(test_cases)

        # 计算评分
        score = 10

        # 惩罚过于复杂的测试用例
        if len(too_complex_cases) > 0:
            score -= min(3, len(too_complex_cases) * 0.5)
            complexity_issues.insert(0, f"⚠️ 有{len(too_complex_cases)}个测试用例过于复杂，建议简化")

        # 惩罚过于简单的测试用例
        if len(too_simple_cases) > 0:
            score -= min(3, len(too_simple_cases) * 0.5)
            complexity_issues.insert(0, f"⚠️ 有{len(too_simple_cases)}个测试用例过于简单，建议补充验证点")

        # 检查平均步骤数
        if avg_steps > 8:
            score -= 2
            complexity_issues.append(f"⚠️ 平均步骤数过多：{avg_steps:.1f}步（建议5-7步）")
        elif avg_steps < 4:
            score -= 2
            complexity_issues.append(f"⚠️ 平均步骤数过少：{avg_steps:.1f}步（建议5-7步）")

        score = max(1, round(score, 2))

        return {
            "score": score,
            "avg_steps": round(avg_steps, 1),
            "max_steps": max_steps,
            "min_steps": min_steps,
            "too_complex_count": len(too_complex_cases),
            "too_simple_count": len(too_simple_cases),
            "complexity_issues": complexity_issues[:10],  # 最多返回10个问题
            "recommendation": "建议测试用例步骤数在5-7步之间，既不过于复杂也不过于简单"
        }

    def _evaluate_requirement_coverage(self, test_cases: List[Dict], module_content: str) -> Dict:
        """
        评估需求覆盖率（核心新增）

        核心要求：确保JSON文件中每句话都有测试用例覆盖

        注意事项：
        - 区分前置条件（进入视图的命令）和配置命令（实际功能配置）
        - 前置条件不需要单独的测试用例覆盖
        - 功能简介章节是理解功能的重要依据，需要重点关注
        """
        import re

        # 将模块内容按句子分割
        sentences = re.split(r'[。！？\n]', module_content)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]

        # 定义前置条件模式（这些不应该作为未覆盖的功能点）
        # 这些只是进入视图的命令或文档描述，不是实际的功能配置
        # 基于多种协议分析得出：BGP、MAC地址表、端口安全、静态路由、IS-IS等
        precondition_keywords = [
            # ===== 视图进入命令 =====
            'system-view',                    # 进入系统视图
            'system-view ',                   # 进入系统视图（带空格）
            '进入系统视图',                   # 中文描述
            '进入BGP视图',                    # BGP视图
            '进入IS-IS',                      # IS-IS相关视图
            '进入IS-IS IPv4单播地址族视图',  # IS-IS IPv4地址族视图
            '进入IS-IS IPv6地址族视图',      # IS-IS IPv6地址族视图
            'isis ',                          # IS-IS进程视图
            'address-family',                 # 地址族视图
            'ospf ',                          # OSPF视图
            'rip ',                           # RIP视图

            # ===== 视图进入模式（通用模式）=====
            # 这些模式表示"进入XXX视图"，而非实际配置
            '进入二层以太网接口视图',
            '进入二层聚合接口视图',
            '进入三层以太网接口',
            '进入三层聚合接口',
            '进入IRF物理端口视图',
            '进入VLAN接口视图',
            '进入接口视图',
            ' 进入',                          # "进入"视图的通用模式（前面有空格避免误匹配）

            # ===== 步骤编号和格式 =====
            '(1)',                            # 步骤编号
            '(2)',
            '(3)',
            '(4)',
            '(5)',
            '步骤',                           # 步骤标记
            '配置步骤',                       # 配置步骤章节
            '编号',                           # 编号说明

            # ===== 命令格式描述（非实际配置）=====
            '格式:',                          # 命令格式说明
            '参数:',                          # 参数说明
            '说明:',                          # 字段说明
            '**',                             # Markdown粗体（命令格式）

            # ===== 参考文档和交叉引用（非实际配置）=====
            '有关',                           # "有关XXX的详细介绍"
            '请参见',                         # "请参见XXX配置指导"
            '详细介绍',                       # "详细介绍"
            '参见',                           # 交叉引用
            '有关...的详细介绍',              # 完整引用模式

            # ===== 文档结构元素（非实际配置）=====
            '#### 功能简介',                  # 章节标题
            '#### 配置准备',
            '#### 配置限制和指导',
            '#### 配置步骤',
            '![注意]',                        # 注意图标
            '![提示]',                        # 提示图标

            # ===== 列表和分隔符（非实际配置）=====
            '、',                             # 列表分隔符
            '['                               # 可能是markdown链接或参数说明（在非配置上下文中）
        ]

        # 定义配置命令模式（这些才是真正的功能配置）
        # 关键配置命令 - 通用关键词，适用于所有网络设备特性
        # 基于多种协议分析得出：BGP、MAC地址表、端口安全、静态路由、IS-IS等
        config_keywords = [
            # ===== 动作类：通用配置动作 =====
            '配置',           # configure - 最通用的配置动作
            '开启',           # enable/turn on
            '关闭',           # disable/turn off
            '使能',           # enable
            '禁用',           # disable
            '设置',           # set
            '指定',           # specify
            '删除',           # delete (负向测试)
            '取消',           # cancel (负向测试)
            'undo ',          # undo command (带空格避免部分匹配)

            # ===== 功能/特性类 =====
            '功能',           # function/feature
            '特性',           # feature/characteristic
            '支持',           # support

            # ===== 配置对象类：通用配置对象 =====
            '地址',           # address (IP地址、MAC地址等)
            '路由',           # route
            '策略',           # policy
            '模式',           # mode
            '优先级',         # priority
            '检测',           # detection
            '更新',           # update
            '匹配',           # match
            '认证',           # authentication
            'vlan',           # VLAN (不区分大小写)
            '接口',           # interface
            '表项',           # table entry
            '表',             # table

            # ===== 限制/指导类 =====
            '配置限制',       # configuration limitation
            '指导',           # guidance
            '注意',           # note
            '提示',           # tip
            '限制',           # limitation

            # ===== 缺省行为类 =====
            '缺省情况下',     # default case (重要：测试缺省行为)
            '缺省情况下，',   # default case with comma
        ]

        # 过滤掉前置条件相关的句子
        filtered_sentences = []
        preconditions_filtered = []

        # 定义前置条件的正则模式
        # 匹配 "(数字) 进入XXX视图" 或 "进入XXX视图" 的模式
        precondition_patterns = [
            r'^\(\d+\)\s*进入.+视图',           # (1) 进入XXX视图 (使用 .+ 匹配任意字符)
            r'^\(\d+\)\s*[^。！？]*视图',       # (2) 视图相关 (匹配到句子结束前的视图)
            r'^进入.+视图$',                    # 进入XXX视图（完整的句子）
            r'^\(\d+\)\s*(system-view|interface)',  # (1) system-view
        ]

        for sentence in sentences:
            # 检查是否主要是前置条件（视图进入命令）
            is_mainly_precondition = False
            sentence_lower = sentence.lower()
            sentence_stripped = sentence.strip()

            # 方法1：使用正则表达式匹配典型的前置条件模式
            for pattern in precondition_patterns:
                if re.match(pattern, sentence_stripped):
                    is_mainly_precondition = True
                    preconditions_filtered.append(sentence)
                    break

            # 方法2：如果句子较短且只包含前置条件关键词（不包含配置关键词）
            if not is_mainly_precondition and len(sentence) < 150:
                # 统计前置条件关键词数量
                precond_count = sum(1 for kw in precondition_keywords if kw in sentence_lower)
                # 统计配置命令关键词数量
                config_count = sum(1 for kw in config_keywords if kw in sentence_lower)

                # 如果包含前置条件关键词且不包含配置关键词，标记为前置条件
                if precond_count > 0 and config_count == 0:
                    is_mainly_precondition = True
                    preconditions_filtered.append(sentence)

            # 只保留不是纯前置条件的句子
            if not is_mainly_precondition:
                filtered_sentences.append(sentence)

        total_sentences = len(filtered_sentences)
        covered_sentences = 0
        uncovered_sentences = []

        # 提取所有测试点的关键词
        test_keywords = set()
        for tc in test_cases:
            description = tc.get("description", "")
            from_input = tc.get("from_input", "")
            steps = tc.get("steps", [])

            # 从描述中提取关键词
            words = re.findall(r'[\u4e00-\u9fa5]{2,}', description + from_input)
            test_keywords.update(words)

            # 从步骤中提取关键词
            for step in steps:
                step_words = re.findall(r'[\u4e00-\u9fa5]{2,}', step.get("action", ""))
                test_keywords.update(step_words)

        # 检查每个句子是否被覆盖
        for sentence in filtered_sentences:
            # 简单的覆盖判断：句子中至少有一个关键词出现在测试关键词中
            sentence_words = set(re.findall(r'[\u4e00-\u9fa5]{2,}', sentence))
            if sentence_words & test_keywords:  # 交集不为空
                covered_sentences += 1
            else:
                uncovered_sentences.append(sentence)

        coverage_rate = covered_sentences / total_sentences if total_sentences > 0 else 0

        # 计算评分（覆盖率要求高）
        if coverage_rate >= 0.9:
            score = 10
        elif coverage_rate >= 0.8:
            score = 9
        elif coverage_rate >= 0.7:
            score = 7
        elif coverage_rate >= 0.6:
            score = 5
        elif coverage_rate >= 0.5:
            score = 3
        else:
            score = max(1, coverage_rate * 10)

        return {
            "score": round(score, 2),
            "total_sentences": total_sentences,
            "covered_sentences": covered_sentences,
            "coverage_rate": round(coverage_rate * 100, 2),
            "uncovered_sentences": uncovered_sentences,  # 返回所有未覆盖的句子（不限制数量）
            "uncovered_count": len(uncovered_sentences),
            "preconditions_filtered": len(preconditions_filtered),  # 过滤掉的前置条件句子数量
            "note": "已过滤前置条件（视图进入命令），只评估实际功能配置的覆盖情况"
        }

    def _evaluate_correctness(self, test_cases: List[Dict]) -> Dict:
        """
        评估正确性

        检查：
        1. 步骤的逻辑性
        2. 预期结果的合理性
        3. 命令格式的正确性
        """
        total_score = 0
        max_score = len(test_cases) * 3  # 每个测试点最多3分

        issues = []

        for tc in test_cases:
            tc_score = 0
            steps = tc.get("steps", [])

            # 检查1：步骤是否为空
            if not steps:
                issues.append(f"测试点 {tc.get('id', 'Unknown')} 没有测试步骤")
                continue

            # 检查2：每个步骤是否有动作
            has_action = any(step.get("action", "").strip() for step in steps)
            if has_action:
                tc_score += 1

            # 检查3：每个步骤是否有预期结果
            has_expected = any(step.get("expected", "").strip() for step in steps)
            if has_expected:
                tc_score += 1

            # 检查4：命令格式检查（简单检查）
            for step in steps:
                action = step.get("action", "")
                if action:
                    # 检查是否包含似命令的内容（粗略检查）
                    if any(cmd in action for cmd in ["display ", "show ", "configure ", "set ", "interface ", "ip "]):
                        tc_score += 1
                        break

            total_score += tc_score

        # 转换为10分制
        score = (total_score / max_score) * 10 if max_score > 0 else 0

        return {
            "score": round(score, 2),
            "total_checks": max_score,
            "passed_checks": total_score,
            "issues": issues[:5]  # 只保留前5个问题
        }

    def _evaluate_completeness(self, test_cases: List[Dict]) -> Dict:
        """
        评估完整性

        检查：
        1. 描述是否清晰
        2. 来源是否标注
        3. 步骤是否详细
        4. 预期结果是否明确
        """
        total_score = 0
        max_score = len(test_cases) * 4  # 每个测试点最多4分

        for tc in test_cases:
            tc_score = 0

            # 检查1：描述是否清晰（非空且长度合理）
            description = tc.get("description", "")
            if 10 <= len(description) <= 200:
                tc_score += 1

            # 检查2：来源是否标注
            from_input = tc.get("from_input", "")
            if from_input and len(from_input) > 10:
                tc_score += 1

            # 检查3：步骤是否详细
            steps = tc.get("steps", [])
            if steps:
                detailed_steps = sum(
                    1 for step in steps
                    if len(step.get("action", "")) > 20 or len(step.get("expected", "")) > 10
                )
                if detailed_steps >= len(steps) * 0.7:  # 70%的步骤是详细的
                    tc_score += 1

            # 检查4：预期结果是否明确
            clear_expected = sum(
                1 for step in steps
                if len(step.get("expected", "")) > 15
            )
            if clear_expected >= len(steps) * 0.7:
                tc_score += 1

            total_score += tc_score

        score = (total_score / max_score) * 10 if max_score > 0 else 0

        return {
            "score": round(score, 2),
            "total_checks": max_score,
            "passed_checks": total_score
        }

    def _evaluate_reproducibility(self, test_cases: List[Dict]) -> Dict:
        """
        评估可执行性和可复现性

        检查：
        1. 是否包含具体的命令
        2. 参数是否具体（不是xxx等占位符）
        3. 是否有明确的验证点
        """
        total_score = 0
        max_score = len(test_cases) * 3

        for tc in test_cases:
            tc_score = 0
            steps = tc.get("steps", [])

            # 检查1：是否包含具体命令
            has_commands = False
            for step in steps:
                action = step.get("action", "")
                # 检查是否包含网络设备命令
                if any(pattern in action.lower() for pattern in [
                    "display ", "show ", "configure ", "interface ", "ip address",
                    "mac-address ", "vlan ", "route ", "ping ", "traceroute "
                ]):
                    has_commands = True
                    break

            if has_commands:
                tc_score += 1

            # 检查2：参数是否具体
            has_specific_params = True
            for step in steps:
                action = step.get("action", "")
                expected = step.get("expected", "")
                # 检查是否包含占位符
                if any(ph in action or ph in expected for ph in ["xxx", "XXX", "<", "...", "等", "例如"]):
                    has_specific_params = False
                    break

            if has_specific_params:
                tc_score += 1

            # 检查3：是否有明确的验证点
            has_verification = False
            for step in steps:
                expected = step.get("expected", "")
                if any(kw in expected.lower() for kw in [
                    "验证", "检查", "确认", "成功", "失败", "显示", "包含", "存在"
                ]):
                    has_verification = True
                    break

            if has_verification:
                tc_score += 1

            total_score += tc_score

        score = (total_score / max_score) * 10 if max_score > 0 else 0

        return {
            "score": round(score, 2),
            "total_checks": max_score,
            "passed_checks": total_score
        }

    def _calculate_overall_score(self, scores: Dict) -> float:
        """
        计算综合评分

        权重分配（基于最终优先级）：
        【最高优先级】
        - 正确性（Correctness）：30% - 测试逻辑和步骤的正确性
        - 可执行性（Reproducibility）：25% - 测试点的可执行性和可复现性

        【核心优先级】
        - 需求覆盖率（Requirement Coverage）：20% - 确保每句话都有覆盖
        - 负向测试覆盖（Negative Testing）：15% - 增加配置删除等负向测试

        【次要优先级】
        - 边界值覆盖（Boundary Coverage）：5% - 在步骤中覆盖边界值
        - 复杂度（Complexity）：5% - 避免过于复杂或过于简单
        """
        weights = {
            "correctness": 0.30,          # 最高优先级
            "reproducibility": 0.25,      # 最高优先级
            "requirement_coverage": 0.20, # 核心优先级
            "negative_testing": 0.15,     # 核心优先级
            "boundary_coverage": 0.05,    # 次要优先级
            "complexity": 0.05            # 次要优先级
        }

        overall = 0
        for dimension, weight in weights.items():
            if dimension in scores:
                overall += scores[dimension].get("score", 0) * weight

        return round(overall, 2)

    def _generate_suggestions(self, test_cases: List[Dict], scores: Dict, module_content: str = "") -> List[str]:
        """生成改进建议（清晰明确，基于上一轮结果）"""
        suggestions = []

        # ===== 最高优先级：正确性和可执行性 =====

        correctness_score = scores.get("correctness", {}).get("score", 0)
        reproducibility_score = scores.get("reproducibility", {}).get("score", 0)

        if correctness_score < 8 or reproducibility_score < 8:
            suggestions.append("================================================================================")
            suggestions.append("【最高优先级】正确性和可执行性问题")
            suggestions.append("================================================================================")
            suggestions.append("")

        # 正确性问题
        if correctness_score < 8:
            issues = scores.get("correctness", {}).get("issues", [])
            if issues:
                suggestions.append(f"🔴 **正确性问题**（评分：{correctness_score}/10）")
                suggestions.append("")
                suggestions.append("发现以下问题需要修复：")
                for i, issue in enumerate(issues[:5], 1):
                    suggestions.append(f"  {i}. {issue}")
                if len(issues) > 5:
                    suggestions.append(f"  ... 还有 {len(issues) - 5} 个问题")
                suggestions.append("")
                suggestions.append("→ 请修复上述问题，确保测试逻辑正确")
                suggestions.append("")

        # 可执行性问题
        if reproducibility_score < 8:
            suggestions.append(f"🔴 **可执行性问题**（评分：{reproducibility_score}/10）")
            suggestions.append("")
            suggestions.append("测试用例可能存在以下可执行性问题：")
            suggestions.append("  - 使用了占位符而非具体命令")
            suggestions.append("  - 缺少具体的参数值")
            suggestions.append("  - 验证点不够明确")
            suggestions.append("")
            suggestions.append("→ 请补充具体命令和参数，确保测试可以实际执行")
            suggestions.append("")

        # ===== 核心优先级：需求覆盖率 =====

        req_coverage = scores.get("requirement_coverage", {})
        req_score = req_coverage.get("score", 0)
        req_rate = req_coverage.get("coverage_rate", 0)

        if req_score < 8:
            suggestions.append("================================================================================")
            suggestions.append("【核心优先级】需求覆盖率问题")
            suggestions.append("================================================================================")
            suggestions.append("")
            uncovered_count = req_coverage.get("uncovered_count", 0)
            uncovered_sentences = req_coverage.get("uncovered_sentences", [])

            suggestions.append(f"🔴 **需求覆盖率不足**（当前：{req_rate}%，目标：≥90%）")
            suggestions.append("")
            suggestions.append(f"有 {uncovered_count} 个功能点未被测试用例覆盖：")

            # 显示所有未覆盖的功能点（不限制数量）
            for i, sentence in enumerate(uncovered_sentences, 1):
                suggestions.append(f"  {i}. {sentence}")

            suggestions.append("")
            suggestions.append("→ 请为上述未覆盖的功能点补充测试用例")
            suggestions.append("")

        # ===== 核心优先级：负向测试覆盖 =====

        neg_testing = scores.get("negative_testing", {})
        neg_score = neg_testing.get("score", 0)
        neg_ratio = neg_testing.get("negative_test_ratio", 0)
        missing_neg_types = neg_testing.get("missing_negative_types", [])

        if neg_score < 7:
            suggestions.append("================================================================================")
            suggestions.append("【核心优先级】负向测试覆盖问题")
            suggestions.append("================================================================================")
            suggestions.append("")

            suggestions.append(f"🔴 **负向测试用例不足**（当前：{neg_ratio}%，建议：20%-30%）")
            suggestions.append("")

            if missing_neg_types:
                suggestions.append("缺少以下类型的负向测试：")
                for neg_type in missing_neg_types:
                    if neg_type == "配置删除":
                        suggestions.append(f"  - {neg_type}：undo命令、删除配置、恢复默认值等")
                    elif neg_type == "配置冲突":
                        suggestions.append(f"  - {neg_type}：重复配置、矛盾配置、覆盖配置等")
                    elif neg_type == "异常输入":
                        suggestions.append(f"  - {neg_type}：无效参数、非法值、超出范围等")
                    elif neg_type == "错误处理":
                        suggestions.append(f"  - {neg_type}：故障恢复、错误提示、异常处理等")
                    elif neg_type == "权限问题":
                        suggestions.append(f"  - {neg_type}：未授权访问、权限拒绝、权限验证等")
                    else:
                        suggestions.append(f"  - {neg_type}")
                suggestions.append("")
                suggestions.append("→ 请增加上述负向测试场景")
                suggestions.append("")

        # ===== 次要优先级：复杂度问题 =====

        complexity = scores.get("complexity", {})
        complexity_score = complexity.get("score", 0)

        if complexity_score < 7:
            suggestions.append("================================================================================")
            suggestions.append("【次要优先级】复杂度问题")
            suggestions.append("================================================================================")
            suggestions.append("")

            too_complex = complexity.get("too_complex_count", 0)
            too_simple = complexity.get("too_simple_count", 0)
            avg_steps = complexity.get("avg_steps", 0)

            suggestions.append(f"⚠️ **复杂度问题**（评分：{complexity_score}/10）")
            suggestions.append("")
            suggestions.append(f"当前测试用例平均步骤数：{avg_steps}步（建议：5-7步）")

            if too_complex > 0:
                suggestions.append(f"  - 过于复杂的测试用例：{too_complex}个（>10步）")
                suggestions.append("    → 建议拆分为多个测试用例")

            if too_simple > 0:
                suggestions.append(f"  - 过于简单的测试用例：{too_simple}个（<3步）")
                suggestions.append("    → 建议增加验证点或补充步骤")

            suggestions.append("")

        # ===== 次要优先级：边界值覆盖 =====

        boundary_coverage = scores.get("boundary_coverage", {})
        boundary_score = boundary_coverage.get("score", 0)
        boundary_ratio = boundary_coverage.get("coverage_ratio", 0)

        if boundary_score < 7:
            suggestions.append("================================================================================")
            suggestions.append("【次要优先级】边界值覆盖问题")
            suggestions.append("================================================================================")
            suggestions.append("")

            suggestions.append(f"⚠️ **边界值覆盖不足**（当前：{boundary_ratio}%的测试用例包含边界值验证）")
            suggestions.append("")
            suggestions.append("建议在测试步骤中增加以下边界值验证：")
            suggestions.append("  - 最大值、最小值验证")
            suggestions.append("  - 数量限制验证（如：表项上限、接口数量）")
            suggestions.append("  - 长度限制验证（如：名称长度、字符串长度）")
            suggestions.append("  - 范围限制验证（如：合法范围、超出范围）")
            suggestions.append("")
            suggestions.append("→ 注意：边界值应该在测试步骤中验证，而不是新增单独的测试用例")
            suggestions.append("")

        # ===== 总结与优先级 =====

        if len(suggestions) > 0:
            suggestions.append("================================================================================")
            suggestions.append("【改进优先级总结】")
            suggestions.append("================================================================================")
            suggestions.append("")
            suggestions.append("1. **最高优先级**：修复正确性和可执行性问题（确保测试用例可用）")
            suggestions.append("2. **核心优先级**：补充未覆盖的功能点（提高需求覆盖率）")
            suggestions.append("3. **核心优先级**：增加负向测试用例（配置删除、配置冲突等）")
            suggestions.append("4. **次要优先级**：调整复杂度（避免过于复杂或过于简单）")
            suggestions.append("5. **次要优先级**：在测试步骤中增加边界值验证")
            suggestions.append("")
            suggestions.append("【本轮审计完成，请基于上述反馈进行下一轮改进】")
            suggestions.append("")

        return suggestions

    def _generate_detailed_report(self, test_cases: List[Dict], audit_result: Dict) -> str:
        """生成详细的审计报告"""
        report = []
        report.append("# 测试用例审计报告\n")
        report.append(f"**生成时间**: {audit_result['timestamp']}\n")
        report.append(f"**模块名称**: {audit_result['module_name']}\n")
        report.append(f"**测试点总数**: {audit_result['total_test_cases']}\n")

        report.append("\n## 评分详情\n\n")

        # 1. 正确性（最高优先级）
        correctness = audit_result["scores"]["correctness"]
        report.append(f"### 1. 正确性 (Correctness) - 【最高优先级】\n")
        report.append(f"- **评分**: {correctness['score']}/10")
        report.append(f"- **通过检查**: {correctness.get('passed_checks', 0)}/{correctness.get('total_checks', 0)}\n")
        if correctness.get("issues"):
            report.append("**发现的问题**:\n")
            for issue in correctness["issues"][:5]:
                report.append(f"- {issue}\n")
        report.append("\n")

        # 2. 可执行性（最高优先级）
        reproducibility = audit_result["scores"]["reproducibility"]
        report.append(f"### 2. 可执行性 (Reproducibility) - 【最高优先级】\n")
        report.append(f"- **评分**: {reproducibility['score']}/10")
        report.append(f"- **通过检查**: {reproducibility.get('passed_checks', 0)}/{reproducibility.get('total_checks', 0)}\n")
        if reproducibility.get("issues"):
            report.append("**发现的问题**:\n")
            for issue in reproducibility["issues"][:5]:
                report.append(f"- {issue}\n")
        report.append("\n")

        # 3. 需求覆盖率（核心优先级）
        req_coverage = audit_result["scores"]["requirement_coverage"]
        report.append(f"### 3. 需求覆盖率 (Requirement Coverage) - 【核心优先级】\n")
        report.append(f"- **评分**: {req_coverage['score']}/10\n")
        report.append(f"- **覆盖率**: {req_coverage['coverage_rate']}% "
                   f"({req_coverage['covered_sentences']}/{req_coverage['total_sentences']} 个功能点)\n")
        if req_coverage.get('uncovered_count', 0) > 0:
            report.append(f"- **未覆盖功能点**: {req_coverage['uncovered_count']} 个\n")
            uncovered = req_coverage.get("uncovered_sentences", [])
            if uncovered:
                report.append("\n**未覆盖的功能点（全部列表）**:\n")
                for i, sentence in enumerate(uncovered, 1):
                    report.append(f"{i}. {sentence}\n")
        report.append("\n")

        # 4. 负向测试覆盖（核心优先级）
        neg_testing = audit_result["scores"]["negative_testing"]
        report.append(f"### 4. 负向测试覆盖 (Negative Testing) - 【核心优先级】\n")
        report.append(f"- **评分**: {neg_testing['score']}/10\n")
        report.append(f"- **负向测试数量**: {neg_testing['negative_test_count']} 个\n")
        report.append(f"- **负向测试占比**: {neg_testing['negative_test_ratio']}% (建议: 20%-30%)\n")
        found_types = neg_testing.get('found_negative_types', [])
        if found_types:
            report.append(f"- **已覆盖类型**: {', '.join(found_types)}\n")
        missing_types = neg_testing.get('missing_negative_types', [])
        if missing_types:
            report.append(f"- **缺失类型**: {', '.join(missing_types)}\n")
        report.append("\n")

        # 5. 复杂度（次要优先级）
        complexity = audit_result["scores"]["complexity"]
        report.append(f"### 5. 复杂度 (Complexity) - 【次要优先级】\n")
        report.append(f"- **评分**: {complexity.get('score', 0)}/10\n")
        report.append(f"- **平均步骤数**: {complexity.get('avg_steps', 0)} 步 (建议: 5-7步)\n")
        report.append(f"- **最多步骤**: {complexity.get('max_steps', 0)} 步\n")
        report.append(f"- **最少步骤**: {complexity.get('min_steps', 0)} 步\n")
        if complexity.get('too_complex_count', 0) > 0:
            report.append(f"- **过于复杂的用例**: {complexity['too_complex_count']} 个 (>10步)\n")
        if complexity.get('too_simple_count', 0) > 0:
            report.append(f"- **过于简单的用例**: {complexity['too_simple_count']} 个 (<3步)\n")
        if complexity.get('complexity_issues'):
            report.append("\n**复杂度问题**:\n")
            for issue in complexity['complexity_issues'][:5]:
                report.append(f"- {issue}\n")
        report.append("\n")

        # 6. 边界值覆盖（次要优先级）
        boundary_coverage = audit_result["scores"]["boundary_coverage"]
        report.append(f"### 6. 边界值覆盖 (Boundary Coverage) - 【次要优先级】\n")
        report.append(f"- **评分**: {boundary_coverage['score']}/10\n")
        report.append(f"- **包含边界值验证的用例**: {boundary_coverage['cases_with_boundary_in_steps']} 个\n")
        report.append(f"- **覆盖比例**: {boundary_coverage['coverage_ratio']}% (建议: ≥30%)\n")
        found_types = boundary_coverage.get('found_boundary_types', [])
        if found_types:
            report.append(f"- **已覆盖类型**: {', '.join(found_types)}\n")
        report.append(f"- **说明**: {boundary_coverage.get('recommendation', '')}\n")
        report.append("\n")

        # 综合评分
        overall = audit_result["scores"]["overall"]
        report.append(f"### 7. 综合评分 (Overall Score)\n")
        report.append(f"- **评分**: {overall}/10\n\n")

        # 评分等级
        if overall >= 9:
            grade = "优秀 (Excellent) ⭐⭐⭐⭐⭐"
            comment = "测试用例质量优秀，可以直接使用"
        elif overall >= 8:
            grade = "良好 (Good) ⭐⭐⭐⭐"
            comment = "测试用例质量良好，轻微改进后可使用"
        elif overall >= 6:
            grade = "中等 (Fair) ⭐⭐⭐"
            comment = "测试用例质量一般，需要重点改进"
        elif overall >= 4:
            grade = "需改进 (Poor) ⭐⭐"
            comment = "测试用例质量较差，需要大幅改进"
        else:
            grade = "不可用 (Very Poor) ⭐"
            comment = "测试用例不可用，需要重新生成"

        report.append(f"**等级**: {grade}\n")
        report.append(f"**评价**: {comment}\n\n")

        # 改进建议
        suggestions = audit_result.get("suggestions", [])
        if suggestions:
            report.append("## 改进建议\n\n")
            for suggestion in suggestions:
                report.append(f"{suggestion}\n")

        # 测试点详细评分（简化版）
        report.append("## 测试点详细评分\n\n")
        report.append("| 序号 | 测试点ID | 描述 | 步骤数 | 类型 | 复杂度 |\n")
        report.append("|------|----------|------|--------|------|--------|\n")

        for idx, tc in enumerate(test_cases[:30], 1):  # 显示前30个
            tc_id = tc.get('id', f'TC_{idx:03d}')
            description = tc.get('description', '')[:30]
            steps_count = len(tc.get('steps', []))

            # 判断测试类型
            desc_lower = tc.get('description', '').lower()
            if any(kw in desc_lower for kw in ["删除", "undo", "冲突", "异常", "错误", "无效"]):
                test_type = "负向"
            elif any(kw in desc_lower for kw in ["边界", "最大", "最小", "极限"]):
                test_type = "边界"
            else:
                test_type = "功能"

            # 判断复杂度
            if steps_count > 10:
                complexity_level = "过高"
            elif steps_count < 3:
                complexity_level = "过低"
            elif 5 <= steps_count <= 7:
                complexity_level = "适中"
            else:
                complexity_level = "一般"

            report.append(f"| {idx} | {tc_id} | {description} | {steps_count} | {test_type} | {complexity_level} |\n")

        report.append("\n")

        return "".join(report)


# ============================================================================
# 原有的辅助函数
# ============================================================================

def calculate_similarity(text1: str, text2: str) -> float:
    """计算两个文本的相似度（0-1之间）"""
    if not text1 or not text2:
        return 0.0
    return SequenceMatcher(None, text1, text2).ratio()


def are_test_cases_similar(tc1: Dict, tc2: Dict, threshold: float = 0.85) -> bool:
    """判断两个测试点是否相似"""
    # 比较描述
    desc_similarity = calculate_similarity(
        tc1.get('description', ''),
        tc2.get('description', '')
    )

    # 比较步骤
    steps1_text = ' '.join([step.get('action', '') for step in tc1.get('steps', [])])
    steps2_text = ' '.join([step.get('action', '') for step in tc2.get('steps', [])])
    steps_similarity = calculate_similarity(steps1_text, steps2_text)

    # 综合判断
    if desc_similarity >= threshold:
        return True

    if (desc_similarity >= 0.7 and steps_similarity >= 0.7):
        return True

    return False


def deduplicate_test_cases(all_test_cases: List[Dict], rounds_dir: str = "", threshold: float = 0.85) -> tuple:
    """
    去重测试点（改进版 - 智能提取模块级test_background）

    去重策略：
    1. 智能提取模块级 test_background（支持两种结构）
    2. 按ID去重：相同ID的只保留第一个
    3. 按描述去重：描述相似的只保留第一个
    4. 按步骤去重：步骤相似的只保留第一个

    Args:
        all_test_cases: 所有测试用例列表
        rounds_dir: 轮次目录路径（用于从顶层提取test_background）
        threshold: 相似度阈值

    Returns:
        tuple: (去重后的测试用例列表, 模块级test_background)
    """
    if not all_test_cases:
        return [], {}

    import re
    import os
    import json
    from difflib import SequenceMatcher

    def calculate_similarity(str1, str2):
        """计算两个字符串的相似度"""
        return SequenceMatcher(None, str1, str2).ratio()

    def are_similar(tc1: Dict, tc2: Dict) -> bool:
        """判断两个测试用例是否相似"""
        # 比较描述相似度
        desc1 = tc1.get('description', '')
        desc2 = tc2.get('description', '')
        if desc1 and desc2:
            desc_similarity = calculate_similarity(desc1, desc2)
            if desc_similarity >= threshold:
                return True

        # 比较from_input相似度
        from1 = tc1.get('from_input', '')
        from2 = tc2.get('from_input', '')
        if from1 and from2:
            from_similarity = calculate_similarity(from1, from2)
            if from_similarity >= threshold:
                return True

        # 如果有步骤，比较步骤相似度
        steps1 = tc1.get('steps', [])
        steps2 = tc2.get('steps', [])
        if steps1 and steps2:
            # 提取步骤文本
            steps1_text = ' '.join([s.get('action', '') for s in steps1])
            steps2_text = ' '.join([s.get('action', '') for s in steps2])
            if steps1_text and steps2_text:
                steps_similarity = calculate_similarity(steps1_text, steps2_text)
                if steps_similarity >= threshold:
                    return True

        return False

    # ⭐ 智能提取模块级 test_background（支持两种结构）
    module_test_background = {}
    extraction_source = ""

    # 方法1：从第一个测试用例内部提取（旧结构）
    if all_test_cases and "test_background" in all_test_cases[0]:
        module_test_background = all_test_cases[0].get("test_background", {})
        extraction_source = "test_case内部"

    # 方法2：如果方法1失败或为空，尝试从轮次数据的顶层提取（新结构）
    if (not module_test_background or module_test_background == {}) and rounds_dir:
        # ⭐ 改进：查找第一个有数据的round（不限于round_1）
        for round_idx in range(1, 10):  # 最多检查9轮
            round_json = os.path.join(rounds_dir, f"round_{round_idx}", "testCase.json")
            if os.path.exists(round_json):
                try:
                    with open(round_json, 'r', encoding='utf-8') as f:
                        round_data = json.load(f)
                        # 从顶层提取test_background
                        if "test_background" in round_data and round_data.get("test_background"):
                            module_test_background = round_data.get("test_background", {})
                            extraction_source = f"round_{round_idx}顶层"
                            print(f"✅ 从round_{round_idx}顶层提取test_background（模块级结构）")
                            break  # 找到了就退出
                        else:
                            print(f"⚠️  round_{round_idx}存在但test_background为空或不存在")
                except Exception as e:
                    print(f"⚠️  从round_{round_idx}提取test_background失败: {e}")
            else:
                # 如果这个round不存在，继续找下一个
                continue

    # 如果两种方法都失败，记录警告
    if not module_test_background or module_test_background == {}:
        print(f"⚠️  警告：未能提取模块级test_background")
        print(f"   尝试来源：test_case内部={extraction_source == 'test_case内部'}, rounds_dir={bool(rounds_dir)}")
        print(f"   可能原因：AI生成的test_background为空")
    else:
        print(f"✅ 成功提取test_background（来源：{extraction_source}）")
        if module_test_background.get("topology"):
            print(f"   - topology: {module_test_background['topology'].get('type', 'N/A')}")
        if module_test_background.get("interface_connectivity"):
            print(f"   - interfaces: {len(module_test_background['interface_connectivity'])} 条")

    # ⭐ 新增：移除每个测试用例中的 test_background（避免重复）
    cleaned_test_cases = []
    for tc in all_test_cases:
        tc_copy = tc.copy()
        if "test_background" in tc_copy:
            del tc_copy["test_background"]
        cleaned_test_cases.append(tc_copy)

    unique_cases = []
    seen_ids = set()

    # 第一轮去重：按ID
    for tc in cleaned_test_cases:
        tc_id = tc.get('id', '')
        if tc_id and tc_id not in seen_ids:
            unique_cases.append(tc)
            seen_ids.add(tc_id)
        elif not tc_id:
            # 没有ID的测试点，暂时保留
            unique_cases.append(tc)

    # 第二轮去重：按内容相似度（针对没有ID或ID不同但内容相似的）
    truly_unique = []
    seen_contents = set()

    for tc in unique_cases:
        # 生成内容的指纹（描述 + from_input的前50个字符）
        description = tc.get('description', '')
        from_input = tc.get('from_input', '')
        content_fingerprint = (description[:50] + from_input[:50]).strip().lower()

        # 转换为字母数字以便哈希
        content_fingerprint = re.sub(r'[^\w]', '', content_fingerprint)

        if content_fingerprint not in seen_contents:
            truly_unique.append(tc)
            seen_contents.add(content_fingerprint)
        else:
            # 内容相似，检查是否与已存在的测试用例重复
            is_duplicate = False
            for existing_tc in truly_unique:
                if are_similar(tc, existing_tc):
                    is_duplicate = True
                    break
            if not is_duplicate:
                truly_unique.append(tc)

    # ⭐ 返回两个值：去重后的测试用例和模块级test_background
    return truly_unique, module_test_background


def generate_testcase_markdown_v2(module_data: Dict) -> str:
    """
    生成 testCase.md 的 Markdown 格式内容（支持模块级test_background）

    Args:
        module_data: 模块数据，包含 module_name, test_background, test_cases

    Returns:
        Markdown 格式的内容
    """
    module_name = module_data.get("module_name", "未知模块")
    test_background = module_data.get("test_background", {})
    test_cases = module_data.get("test_cases", [])

    if not test_cases:
        return f"# {module_name} 测试用例\n\n暂无测试用例。\n"

    md_content = f"# {module_name} 测试用例\n\n"

    # ⭐ 新增：测试背景部分
    if test_background:
        md_content += "## 测试背景\n\n"

        # 拓扑信息
        topology = test_background.get("topology", {})
        if topology:
            md_content += "### 拓扑信息\n\n"
            md_content += f"- **类型**: {topology.get('type', '未知')}\n"
            md_content += f"- **设备**: {', '.join(topology.get('devices', []))}\n"
            md_content += "\n"

        # 接口连接
        interface_connectivity = test_background.get("interface_connectivity", [])
        if interface_connectivity:
            md_content += "### 接口连接\n\n"
            md_content += "| 设备 | 接口 | IP地址 | 对端设备 | 对端接口 | 对端IP |\n"
            md_content += "|------|------|--------|----------|----------|-------|\n"
            for conn in interface_connectivity:
                md_content += f"| {conn.get('device', '')} | {conn.get('interface', '')} | {conn.get('ip', '')} | {conn.get('peer_device', '')} | {conn.get('peer_interface', '')} | {conn.get('peer_ip', '')} |\n"
            md_content += "\n"

        # 基础配置
        base_config = test_background.get("base_config", {})
        if base_config:
            md_content += "### 基础配置\n\n"
            for key, value in base_config.items():
                md_content += f"- **{key}**: {value}\n"
            md_content += "\n"

        md_content += "---\n\n"

    # 测试用例列表
    md_content += f"## 测试用例列表（共 {len(test_cases)} 个）\n\n"

    for tc in test_cases:
        tc_id = tc.get('id', '未知')
        description = tc.get('description', '')
        from_input = tc.get('from_input', '')
        l6_name = tc.get('L6_name', [])
        steps = tc.get('steps', [])

        md_content += f"### {tc_id}: {description}\n\n"

        if from_input:
            from_input_short = from_input[:200] + "..." if len(from_input) > 200 else from_input
            md_content += f"**需求来源**: {from_input_short}\n\n"

        if l6_name:
            l6_str = "、".join(l6_name) if isinstance(l6_name, list) else str(l6_name)
            md_content += f"**L6规格**: {l6_str}\n\n"
        else:
            md_content += "**L6规格**: 待定（需要查询specs_tree.txt）\n\n"

        md_content += "**测试步骤**:\n\n"

        for step_idx, step in enumerate(steps, start=1):
            action = step.get('action', '')
            expected = step.get('expected', '')
            md_content += f"{step_idx}. **动作**: {action}\n"
            md_content += f"   **预期**: {expected}\n\n"

        md_content += "---\n\n"

    return md_content


# 保留旧函数以兼容（如果需要）
def generate_testcase_markdown(test_cases: List[Dict], module_name: str) -> str:
    """生成 testCase.md 的 Markdown 格式内容（旧版本，兼容）"""
    if not test_cases:
        return f"# {module_name}测试点\n\n## 测试点列表\n\n暂无测试点。\n"

    md_content = f"# {module_name}测试点\n\n"
    md_content += "## 测试点列表\n\n"

    for idx, tc in enumerate(test_cases, start=1):
        tc_id = tc.get('id', f'TC_{idx:03d}')
        description = tc.get('description', '')
        from_input = tc.get('from_input', '')
        l6_name = tc.get('L6_name', [])
        preconditions = tc.get('preconditions', '')
        steps = tc.get('steps', [])

        md_content += f"### {idx}. {tc_id} - {description}\n\n"
        md_content += f"**描述**：{description}\n\n"

        if from_input:
            from_input_short = from_input[:200] + "..." if len(from_input) > 200 else from_input
            md_content += f"**来源**：功能描述 - {from_input_short}\n\n"

        if l6_name:
            l6_str = "、".join(l6_name) if isinstance(l6_name, list) else str(l6_name)
            md_content += f"**L6规格**：{l6_str}\n\n"
        else:
            md_content += "**L6规格**：待定（需要查询specs_tree.txt）\n\n"

        if preconditions:
            md_content += f"**前置条件**：{preconditions}\n\n"

        md_content += "**测试步骤**：\n"

        for step_idx, step in enumerate(steps, start=1):
            action = step.get('action', '')
            expected = step.get('expected', '')
            md_content += f"{step_idx}. **{action}**\n"
            md_content += f"   - 预期：{expected}\n"

        md_content += "\n---\n\n"

    return md_content


async def audit_test_cases_with_llm(
    test_cases: List[Dict],
    module_name: str,
    module_content: str,
    workspace: str
) -> Dict:
    """
    使用LLM对测试点进行深度审计

    Args:
        test_cases: 测试点列表
        module_name: 模块名称
        module_content: 模块内容
        workspace: 工作区路径

    Returns:
        dict: 审计结果
    """
    from claude_agent_sdk import query, ClaudeAgentOptions

    # 准备审计提示词
    test_cases_summary = "\n\n".join([
        f"测试点 {idx+1} ({tc.get('id', '')}): {tc.get('description', '')}"
        for idx, tc in enumerate(test_cases[:10])  # 只发送前10个给LLM
    ])

    prompt = f"""
你是一个资深的网络协议测试专家，现在需要对以下生成的测试用例进行审计评分。

**模块名称**: {module_name}

**功能描述**:
{module_content[:1000]}...

**生成的测试点**:
{test_cases_summary}

请按照以下维度对测试用例进行评分（每个维度0-10分）：

1. **覆盖度 (Coverage) - 3分**
   - 测试点是否覆盖了主要功能场景
   - 是否包含了基本功能和边界条件测试
   - 测试点的覆盖面是否全面

2. **正确性 (Correctness) - 3分**
   - 测试步骤的逻辑是否正确
   - 预期结果是否合理
   - 命令格式是否正确

3. **完整性 (Completeness) - 2分**
   - 测试步骤描述是否详细
   - 预期结果是否明确
   - 是否包含验证步骤

4. **可执行性 (Reproducibility) - 2分**
   - 是否包含具体的命令和参数
   - 测试步骤是否可以复现
   - 环境要求是否明确

请以JSON格式返回评分结果：
{{
    "overall_score": 总分（0-10）,
    "coverage": {{"score": 覆盖度分数, "comment": "评论"}},
    "correctness": {{"score": 正确性分数, "comment": "评论"}},
    "completeness": {{"score": 完整性分数, "comment": "评论"}},
    "reproducibility": {{"score": 可执行性分数, "comment": "评论"}},
    "suggestions": ["改进建议1", "改进建议2", ...]
}}
"""

    skill_base_dir = "/home/h16540/project/h16540"

    options = ClaudeAgentOptions(
        cwd=skill_base_dir,
        setting_sources=["user"],
        permission_mode="bypassPermissions",
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"]
    )

    llm_result = {}

    try:
        print(f"\n🤖 调用LLM进行深度审计...")
        async for message in query(prompt=prompt, options=options):
            # 尝试从消息中提取JSON结果
            if hasattr(message, 'content'):
                content = message.content
                # 查找JSON模式
                import re
                json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
                if json_match:
                    try:
                        llm_result = json.loads(json_match.group(0))
                        print(f"✅ LLM审计完成")
                    except:
                        print(f"⚠️ LLM返回格式无法解析")
                        llm_result = {
                            "error": "无法解析LLM返回结果"
                        }
                break

    except asyncio.CancelledError:
        print(f"\n⚠️  LLM审计任务被取消")
        raise  # 重新抛出让顶层处理

    except Exception as e:
        print(f"⚠️ LLM审计调用失败: {e}")
        llm_result = {
            "error": str(e)
        }

    return llm_result


async def process_single_module_multi_round(
    module_name: str,
    module_name_full: str,  # 完整路径（用于显示）
    json_file_name: str,  # ⭐ 新增参数：JSON文件名（用于协议推断）
    module_content: str,
    chapter_workspace: str,
    device_map: str = "",
    tree_path: str = "",
    press_command_json: str = "",  # ⭐ 新增参数：Press资料命令手册JSON文件路径
    rounds: int = 3,
    enable_audit: bool = True,
    design_file: str = ""  # ⭐ 新增：顶层设计文件路径
) -> bool:
    """
    处理单个模块/章节的测试点生成（多轮机制 + 审计）

    Args:
        module_name: 模块/章节名称（简化版，用于显示和目录名）
        module_name_full: 模块/章节完整路径（用于显示）
        json_file_name: JSON文件名（用于协议推断，如"BGP基础配置.json"）
        module_content: 模块内容描述
        chapter_workspace: 章节工作区路径
        device_map: 设备映射关系
        tree_path: 规格树文件路径
        rounds: 生成轮次
        enable_audit: 是否启用审计功能

    Returns:
        bool: 是否成功生成测试点
    """
    print(f"\n{'='*60}")
    print(f"📋 处理章节: {module_name}")
    print(f"🔄 生成轮次: {rounds} 轮")
    print(f"🔍 审计功能: {'启用' if enable_audit else '禁用'}")
    print(f"{'='*60}")

    # 步骤1：判断是否需要生成测试点
    print(f"\n🔍 步骤1: 判断是否需要生成测试点...")
    print(f"📝 完整路径: {module_name_full}")  # 🔥 新增：打印完整路径
    gen_test_case_or_not = judge_need_gen_test_case(module_name_full, module_content)  # 🔥 修改：使用完整路径

    if gen_test_case_or_not == "" or "不需要" in gen_test_case_or_not:
        print(f"❌ {module_name} 不需要生成测试点")
        no_need_file = os.path.join(chapter_workspace, "noNeedGenTestCase.txt")
        with open(no_need_file, "w", encoding="utf-8") as f:
            f.write(f"{module_name}\n{module_content}")
        return False

    # 步骤2：生成测试点（分批生成优化）
    # 注意：gen_test_case现在在每一轮的循环内生成，增强步骤已移除
    print(f"\n📝 步骤2: 准备分批生成测试点（每轮单独生成）...")

    # 步骤3：复制规格树文件（如果提供）
    if tree_path == "":
        specs_tree_file = os.path.join(chapter_workspace, "specs_tres.txt")
        with open(specs_tree_file, 'w', encoding='utf-8') as f:
            pass
    else:
        specs_tree_file = os.path.join(chapter_workspace, "specs_tres.txt")
        shutil.copy2(tree_path, specs_tree_file)

    # 步骤4：多轮生成测试点（每轮后审计，基于审计反馈改进下一轮）
    print(f"\n🔄 步骤3: 多轮迭代生成测试点（共{rounds}轮，每轮后审计优化）...")

    # 创建轮次目录
    rounds_dir = os.path.join(chapter_workspace, "rounds")
    if not os.path.exists(rounds_dir):
        os.makedirs(rounds_dir)

    all_test_cases = []  # 收集所有轮次的测试点
    previous_audit_feedback = ""  # 保存前一轮的审计反馈

    for round_idx in range(1, rounds + 1):
        print(f"\n{'='*60}")
        print(f"🔄 第 {round_idx}/{rounds} 轮生成")
        print(f"{'='*60}")

        # 创建本轮工作区
        round_workspace = os.path.join(rounds_dir, f"round_{round_idx}")
        if not os.path.exists(round_workspace):
            os.makedirs(round_workspace)

        # 步骤2：生成当前轮的测试点（分批生成优化）
        print(f"\n📝 步骤2: 生成第{round_idx}轮测试点...")

        # 🔄 回退到单阶段生成（2024-04-13）
        # 使用原始的 gen_testCase()，保留方案3的后处理验证
        query_tmp = f"{module_name}常用测试方法和检查项"

        # ⚠️ 临时禁用 SirchMunk（2025-04-22）- 服务不可达
        # old_testcase = get_sirch_response(query_tmp)
        old_testcase = ""
        print(f"⚠️ SirchMunk已临时禁用，使用空参考进行生成")

        current_gen_test_case = gen_testCase(
            module_name,
            module_content,
            device_map,
            round_num=round_idx,  # 传递轮次参数
            old_testcase=str(old_testcase),
            module_name_full=module_name_full,  # ⭐ 传递完整路径（用于显示）
            json_file_name=json_file_name,  # ⭐ 传递JSON文件名（用于协议推断）
            press_command_json=press_command_json,  # ⭐ 新增：传递Press资料命令手册JSON文件路径
            round_dir=round_workspace,  # ⭐ 传递轮次目录（用于记录SirchMunk检索日志）
            design_file=design_file  # ⭐ 新增：顶层设计文件路径
        )

        # 根据轮次生成不同的测试点数量要求
        if round_idx == 1:
            print(f"   目标：6-8个核心功能测试用例")
        elif round_idx == 2:
            print(f"   目标：5-6个补充测试用例")
        elif round_idx == 3:
            print(f"   目标：3-4个完善测试用例")
        else:
            print(f"   目标：3-5个测试用例")

        # 如果有上一轮的审计反馈，则追加到当前prompt中
        if round_idx > 1 and previous_audit_feedback:
            print(f"📋 使用上一轮的审计反馈来指导本轮生成")
            print(f"📋 反馈摘要: {previous_audit_feedback[:200]}...")

            # 在当前 prompt 末尾附加审计反馈
            current_gen_test_case = f"""{current_gen_test_case}


----

# 📋 上一轮审计反馈（重要参考）

{previous_audit_feedback}

**请根据以上审计反馈，在生成测试用例时重点改进以下方面：**

1. **补充未覆盖的功能点**（最高优先级）
2. **增加负向测试用例**（配置删除、配置冲突、异常输入等）
3. **调整测试用例复杂度**（建议5-7步，避免过于复杂或过于简单）
4. **边界值验证要求**：
   ⚠️ **重要**：边界值应该在测试步骤中进行验证，不要为边界值创建单独的测试用例
   例如：在验证"配置最大表项数"的测试用例中，步骤应包含：
   - 配置最大值（如：1024个表项）
   - 配置超出最大值（如：1025个表项）
   - 验证配置最大值成功
   - 验证配置超出最大值失败
   所有这些验证应该在同一个测试用例的不同步骤中完成

5. **测试用例字段要求**：
   必须包含以下字段：
   - id: 测试用例ID
   - L6_name: L6规格名称
   - description: 测试用例描述
   - from_input: 需求来源
   - preconditions: 前置条件（新增，测试环境的准备）
   - steps: 测试步骤（每个步骤包含action和expected）

请基于以上反馈，生成更完善的测试用例。
"""


        # 步骤4.1：调用Agent生成测试点（增加重试机制）
        print(f"\n🤖 调用Agent生成测试用例...")
        test_case_gen_done = False
        test_case_error_msg = False
        max_test_case_retries = 3
        test_case_retry_count = 0

        while not test_case_gen_done and test_case_retry_count < max_test_case_retries:
            test_case_retry_count += 1
            if test_case_retry_count > 1:
                print(f"🔄 第 {test_case_retry_count} 次重试生成测试用例...")

            try:
                async for message in stream_generate_testcase_response(
                    test_point=current_gen_test_case,
                    workspace=round_workspace
                ):
                    is_error = getattr(message, 'error', False) if hasattr(message, 'error') else False
                    if is_error:
                        test_case_error_msg = True
                        # 保存详细的调试信息
                        debug_file = os.path.join(round_workspace, "debug_error.txt")
                        try:
                            with open(debug_file, 'w', encoding='utf-8') as f:
                                f.write(f"=== Agent错误信息 ===\n")
                                f.write(f"{message.content}\n\n")
                                f.write(f"=== gen_testCase() 返回内容 ===\n")
                                f.write(f"{current_gen_test_case}\n\n")
                                f.write(f"=== 内容分析 ===\n")
                                f.write(f"总长度: {len(current_gen_test_case)} 字符\n")
                                f.write(f"前500字符: {current_gen_test_case[:500]}\n\n")
                                # 检查是否包含JSON标记
                                if '{' in current_gen_test_case and '}' in current_gen_test_case:
                                    f.write(f"包含花括号 {{}}\n")
                                if '```json' in current_gen_test_case or '```' in current_gen_test_case:
                                    f.write(f"包含markdown代码块标记\n")
                            print(f"⚠️ Agent返回错误: {message.content}")
                            print(f"   详细错误信息已保存到: {debug_file}")
                        except Exception as debug_error:
                            print(f"⚠️ Agent返回错误: {message.content}")
                            print(f"   (无法保存调试信息: {debug_error})")
                    else:
                        test_case_error_msg = False

            except asyncio.CancelledError:
                print(f"\n⚠️  第 {round_idx} 轮任务被取消")
                raise  # 重新抛出让顶层处理

            except Exception as e:
                print(f"⚠️ Agent调用异常: {e}")
                test_case_error_msg = True

            # 检查文件是否成功生成
            round_test_case_json = os.path.join(round_workspace, "testCase.json")
            round_test_case_md = os.path.join(round_workspace, "testCase.md")

            if not os.path.exists(round_test_case_json) and not os.path.exists(round_test_case_md):
                print(f"⚠️ 测试用例文件未生成，将重试...")
                test_case_gen_done = False
            elif test_case_error_msg:
                print(f"⚠️ AI调用出错，将重试...")
                test_case_gen_done = False
            else:
                test_case_gen_done = True
                print(f"✅ 测试用例生成成功")

        if test_case_retry_count >= max_test_case_retries and not test_case_gen_done:
            print(f"❌ 达到最大重试次数，跳过本轮")
            continue

        # 步骤4.2：读取本轮生成的测试点
        round_test_case_json = os.path.join(round_workspace, "testCase.json")
        round_test_case_md = os.path.join(round_workspace, "testCase.md")

        round_test_cases = []
        test_case_found = False

        # 优先从testCase.json读取
        if os.path.exists(round_test_case_json):
            try:
                with open(round_test_case_json, 'r', encoding='utf-8') as f:
                    round_data = json.load(f)
                    round_test_cases = round_data.get("test_cases", [])
                test_case_found = True
                print(f"✅ 第 {round_idx} 轮生成了 {len(round_test_cases)} 个测试点（从JSON读取）")

                # ===== 新增：v2.2命令参考检查 =====
                if V2_2_COMMAND_VALIDATOR_AVAILABLE and v2_2_command_validator:
                    print(f"📚 v2.2参考检查：对比生成的命令与v2.2参考手册...")
                    try:
                        # 读取testCase.md进行命令参考检查
                        if os.path.exists(round_test_case_md):
                            with open(round_test_case_md, 'r', encoding='utf-8') as f:
                                testcase_content = f.read()

                            validation_result = v2_2_command_validator.validate_testcase(testcase_content)

                            total_count = validation_result.get('total_commands', 0)
                            invalid_count = validation_result.get('invalid_count', 0)
                            valid_count = total_count - invalid_count

                            print(f"📊 命令统计: 总计{total_count}条，{valid_count}条在v2.2参考手册中，{invalid_count}条不在参考手册中")

                            if invalid_count > 0:
                                print(f"💡 不在v2.2参考手册中的命令示例（前3条）:")
                                for cmd in validation_result['invalid_commands'][:3]:
                                    print(f"  - {cmd}")
                                print(f"💡 提示: 这些命令可能是有效的H3C命令，只是不在v2.2参考手册中")
                                print(f"💡 v2.2手册是常用命令参考，不是完整命令集")
                            else:
                                print(f"✅ 所有命令都在v2.2参考手册中")

                    except Exception as e:
                        print(f"⚠️  v2.2参考检查失败: {e}")
                # ===== 新增结束 =====

            except json.JSONDecodeError as e:
                print(f"⚠️ 第 {round_idx} 轮testCase.json格式错误: {e}")
                print(f"   请检查AI是否生成了正确的JSON格式")
                print(f"   文件路径: {round_test_case_json}")
            except Exception as e:
                print(f"⚠️ 第 {round_idx} 轮读取testCase.json失败: {e}")

        # 如果JSON不存在或读取失败，尝试从testCase.md读取（AI可能生成JSON格式的md文件）
        if not test_case_found and os.path.exists(round_test_case_md):
            try:
                with open(round_test_case_md, 'r', encoding='utf-8') as f:
                    content = f.read()

                # 尝试从testCase.md中提取JSON（AI可能直接在md文件中输出JSON）
                # 方法1：检查是否以{开头（纯JSON）
                if content.strip().startswith('{'):
                    try:
                        round_data = json.loads(content)
                        round_test_cases = round_data.get("test_cases", [])
                        test_case_found = True
                        print(f"✅ 第 {round_idx} 轮生成了 {len(round_test_cases)} 个测试点（从MD读取纯JSON）")
                    except json.JSONDecodeError as e:
                        print(f"⚠️ testCase.md内容以{{开头但JSON解析失败: {e}")

                # 方法2：尝试提取```json代码块
                if not test_case_found:
                    import re
                    json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                    if json_match:
                        try:
                            json_str = json_match.group(1)
                            round_data = json.loads(json_str)
                            round_test_cases = round_data.get("test_cases", [])
                            test_case_found = True
                            print(f"✅ 第 {round_idx} 轮生成了 {len(round_test_cases)} 个测试点（从MD提取JSON代码块）")
                        except json.JSONDecodeError as e:
                            print(f"⚠️ testCase.md中的JSON代码块解析失败: {e}")

                # 如果仍然失败，说明AI生成了非JSON格式
                if not test_case_found:
                    print(f"❌ 第 {round_idx} 轮testCase.md不是JSON格式")
                    print(f"   AI生成了其他格式（如Markdown表格），无法进行审计")
                    print(f"   请检查Skill定义是否明确要求JSON格式")
                    print(f"   文件路径: {round_test_case_md}")

            except Exception as e:
                print(f"⚠️ 第 {round_idx} 轮读取testCase.md失败: {e}")

        # 如果都没找到，跳过本轮
        if not test_case_found or not round_test_cases:
            print(f"⚠️ 第 {round_idx} 轮未生成有效的测试点（JSON格式），跳过本轮审计")
            print(f"   提示：Skill必须生成testCase.json文件才能进行审计")

        # 复制日志文件
        log_file = os.path.join(round_workspace, "stream_generate_testcase_response_log.json")
        if os.path.exists(log_file):
            shutil.copy2(log_file, os.path.join(rounds_dir, f"round_{round_idx}_log.json"))

        # 步骤4.2.5：命令行校验（新增，2024-04-13）🔥
        if test_case_found and round_test_cases and COMMAND_VALIDATION_AVAILABLE:
            print(f"\n🔍 第 {round_idx} 轮命令行校验中...")

            try:
                # 创建命令校验器
                cmd_validator = TestCaseValidator(
                    cache_file=os.path.join(rounds_dir, "command_validator_cache.pkl")
                )

                # 验证所有测试用例中的命令
                validation_result = cmd_validator.validate_test_cases(round_test_cases)

                # 生成并保存验证报告
                validation_report = cmd_validator.generate_validation_report(validation_result)
                validation_report_path = os.path.join(round_workspace, "command_validation_report.md")
                with open(validation_report_path, 'w', encoding='utf-8') as f:
                    f.write(validation_report)

                # 打印验证结果
                total_cmds = validation_result['total_unique_commands']
                correct_cmds = validation_result['correct_commands']
                warning_cmds = validation_result['warning_commands']
                error_cmds = validation_result['error_commands']

                print(f"✅ 命令行校验完成:")
                print(f"   总命令数: {total_cmds}")
                print(f"   正确: {correct_cmds} ({correct_cmds/total_cmds*100:.1f}%)")
                print(f"   警告: {warning_cmds} ({warning_cmds/total_cmds*100:.1f}%)")
                print(f"   错误: {error_cmds} ({error_cmds/total_cmds*100:.1f}%)")
                print(f"   验证时间: {validation_result['validation_time']:.2f}秒")
                print(f"   报告: command_validation_report.md")

                # 可选：根据验证结果自动修正测试用例
                # 注意：这会修改原始的测试用例数据
                fix_commands = os.environ.get('AUTO_FIX_COMMANDS', 'false').lower() == 'true'
                if fix_commands and (warning_cmds + error_cmds) > 0:
                    print(f"\n🔧 自动修正测试用例中的命令...")

                    # 创建验证结果映射（用于修正）
                    validation_map = validation_result['validation_results']

                    # 修正每个测试用例
                    fixed_cases = []
                    for tc in round_test_cases:
                        fixed_tc = cmd_validator.fix_test_case(tc, validation_map)
                        fixed_cases.append(fixed_tc)

                    # 更新测试用例
                    round_test_cases = fixed_cases

                    # 保存修正后的测试用例
                    with open(round_test_case_json, 'w', encoding='utf-8') as f:
                        json.dump({"test_cases": round_test_cases}, f, ensure_ascii=False, indent=2)

                    print(f"✅ 测试用例已修正并保存")

            except Exception as e:
                print(f"⚠️  命令行校验失败: {e}")
                print(f"   错误详情: {type(e).__name__}")
                import traceback
                traceback.print_exc()

        # 步骤4.3：审计本轮测试点（如果启用审计功能）
        if enable_audit:
            print(f"\n🔍 第 {round_idx} 轮审计中...")

            # 创建审计器
            auditor = TestCaseAuditor(threshold=0.85)

            # 自动审计
            auto_audit_result = auditor.audit_test_cases(round_test_cases, module_name, module_content)

            # 保存本轮审计结果
            round_audit_path = os.path.join(round_workspace, "audit_report.md")
            with open(round_audit_path, 'w', encoding='utf-8') as f:
                f.write(f"# 第 {round_idx} 轮审计报告\n\n")
                f.write(f"**模块**: {module_name}\n")
                f.write(f"**轮次**: {round_idx}/{rounds}\n")
                f.write(f"**测试点数**: {len(round_test_cases)}\n")
                f.write(f"**审计时间**: {datetime.now().isoformat()}\n\n")

                f.write("## 评分详情\n\n")
                f.write(f"| 维度 | 评分 |\n")
                f.write(f"|------|------|\n")
                for dimension in ["breadth", "depth", "correctness", "completeness", "reproducibility"]:
                    score = auto_audit_result["scores"].get(dimension, {}).get("score", 0)
                    f.write(f"| {dimension} | {score}/10 |\n")

                overall = auto_audit_result["scores"].get("overall", 0)
                f.write(f"\n**综合评分**: {overall}/10\n\n")

                f.write("## 改进建议\n\n")
                for suggestion in auto_audit_result.get("suggestions", []):
                    f.write(f"- {suggestion}\n")

            print(f"✅ 第 {round_idx} 轮审计完成，评分: {overall}/10")
            print(f"   覆盖广度: {auto_audit_result['scores'].get('breadth', {}).get('score', 0)}/10")
            print(f"   覆盖深度: {auto_audit_result['scores'].get('depth', {}).get('score', 0)}/10")
            print(f"   正确性: {auto_audit_result['scores'].get('correctness', {}).get('score', 0)}/10")
            print(f"   完整性: {auto_audit_result['scores'].get('completeness', {}).get('score', 0)}/10")
            print(f"   可执行性: {auto_audit_result['scores'].get('reproducibility', {}).get('score', 0)}/10")

            # 准备给下一轮的审计反馈（精简版 - 只传递Top 3-5个核心改进点）
            if round_idx < rounds:  # 如果不是最后一轮
                # 读取审计结果，生成精简反馈
                try:
                    coverage_rate = auto_audit_result['scores'].get('requirement_coverage', {}).get('coverage_rate', 0)
                    overall_score = auto_audit_result['scores'].get('overall', 0)
                    uncovered = auto_audit_result['scores'].get('requirement_coverage', {}).get('uncovered_sentences', [])

                    # 根据轮次动态生成侧重点强调和未覆盖功能点列表
                    if round_idx == 1:
                        # 第1轮：建立质量基准
                        top_n = 5  # 第1轮补充5个

                        previous_audit_feedback = f"""# 📋 第{round_idx}轮审计反馈摘要

✅ 已生成测试用例，综合评分 {overall_score}/10，覆盖率 {coverage_rate}%

⚠️ **【第1轮核心任务】建立质量基准**
- ✅ 确保期望值精确、验证逻辑完整、5步结构
- ✅ 所有测试用例必须可以直接执行
- ⚠️ 第1轮的质量将成为后续轮次的基准

💡 **提示**：不要担心覆盖率，第1轮优先质量！

❌ 需要补充以下Top {min(top_n, len(uncovered))} 个功能点（优先级从高到低）：
"""
                        for i, sentence in enumerate(uncovered[:top_n], 1):
                            previous_audit_feedback += f"  {i}. {sentence}\n"

                        previous_audit_feedback += f"\n📊 第1轮目标：生成 {top_n} 个高质量测试用例（建立基准）\n"
                        previous_audit_feedback += "💡 第1轮策略：优先质量，不要求覆盖率\n"

                    elif round_idx == 2:
                        # 第2轮：在保持质量的前提下，强调覆盖率
                        top_n = 8  # 第2轮补充8个（更多）
                        uncovered_count = len(uncovered)
                        missing_neg = auto_audit_result['scores'].get('negative_testing', {}).get('missing_negative_types', [])

                        previous_audit_feedback = f"""# 📋 第{round_idx}轮审计反馈摘要

✅ 已生成测试用例，综合评分 {overall_score}/10，覆盖率 {coverage_rate}%

⚠️ **【第2轮核心任务】补充未覆盖的功能点**
🔴 **覆盖率目标**：从 {coverage_rate}% 提升到 ≥80%
🔴 **未覆盖功能点**：{uncovered_count}个

⚠️ **质量要求**：
- ✅ 必须保持第1轮的质量标准
- ✅ 参考第1轮的测试用例格式
- ⚠️ 如果不确定如何描述，参考第1轮的测试用例

💡 **策略**：
- 为每个未覆盖的功能点生成独立的测试用例
- 增加配置删除、配置冲突等负向测试
- 不要与第1轮的测试用例重复

❌ 未覆盖功能点（{min(top_n, uncovered_count)}个）：
"""
                        for i, sentence in enumerate(uncovered[:top_n], 1):
                            previous_audit_feedback += f"  {i}. {sentence}\n"

                        if missing_neg:
                            previous_audit_feedback += f"\n⚠️ **缺少的测试类型**：{', '.join(missing_neg)}\n"

                        previous_audit_feedback += f"\n📊 第2轮目标：在保持质量的前提下，补充 {top_n} 个测试用例\n"
                        previous_audit_feedback += "💡 第2轮策略：为每个未覆盖功能点生成独立测试用例\n"

                    elif round_idx == 3:
                        # 第3轮：在保持质量的前提下，强调负向和边界测试
                        top_n = 10  # 第3轮补充10个（最多）
                        uncovered_count = len(uncovered)
                        missing_neg = auto_audit_result['scores'].get('negative_testing', {}).get('missing_negative_types', [])
                        missing_boundary = auto_audit_result['scores'].get('boundary_testing', {}).get('missing_types', [])

                        previous_audit_feedback = f"""# 📋 第{round_idx}轮审计反馈摘要

✅ 已生成测试用例，综合评分 {overall_score}/10，覆盖率 {coverage_rate}%

⚠️ **【第3轮核心任务】补充负向测试和边界测试**
🔴 **覆盖率目标**：从 {coverage_rate}% 提升到 ≥90%

⚠️ **必须补充的测试类型**：
- 配置删除测试
- 配置冲突测试
- 边界值测试（最大值、最小值、范围限制）

⚠️ **质量要求**：
- ✅ 必须保持第1轮的质量标准
- ✅ 参考第1轮的测试用例格式

💡 **策略**：
- 配置删除：验证删除配置后的行为
- 配置冲突：验证配置冲突和覆盖行为
- 边界值：验证最大值、最小值、范围限制

❌ 未覆盖功能点（{min(top_n, uncovered_count)}个）：
"""
                        for i, sentence in enumerate(uncovered[:top_n], 1):
                            previous_audit_feedback += f"  {i}. {sentence}\n"

                        if missing_neg:
                            previous_audit_feedback += f"\n⚠️ **必须补充**：{', '.join(missing_neg)}\n"

                        if missing_boundary:
                            previous_audit_feedback += f"\n⚠️ **必须补充**：{', '.join(missing_boundary)}\n"

                        previous_audit_feedback += f"\n📊 第3轮目标：在保持质量的前提下，补充负向和边界测试\n"
                        previous_audit_feedback += "💡 第3轮策略：配置删除、配置冲突、边界值、异常输入\n"

                    else:
                        # 其他轮次（第4轮及以后）
                        top_n = 10
                        previous_audit_feedback = f"""# 📋 第{round_idx}轮审计反馈摘要

✅ 已生成测试用例，综合评分 {overall_score}/10，覆盖率 {coverage_rate}%

❌ 未覆盖功能点（{min(top_n, len(uncovered))}个）：
"""
                        for i, sentence in enumerate(uncovered[:top_n], 1):
                            previous_audit_feedback += f"  {i}. {sentence}\n"

                        previous_audit_feedback += f"\n📊 第{round_idx}轮目标：补充 {top_n} 个测试用例\n"

                    # 根据轮次动态调整期望值标准的强调程度
                    if round_idx == 1:
                        # 第1轮：详细说明期望值标准（建立基准）
                        expectation_standard = """
📋 **第1轮：建立期望值标准基准**

**期望值描述标准**：
- ✅ 使用精确描述（明确的值、数量、状态、命令）
- ✅ expected字段≥100字符，包含验证命令和期望输出
- ⚠️ 避免模糊词汇（可能、大概、应该、左右、或显示为）

**参考模板**：
- 见prompt第6条"期望值描述标准模板"

💡 **重要**：第1轮建立的期望值标准将成为后续轮次的基准，请务必确保质量！
"""
                    elif round_idx >= 2:
                        # 第2-3轮：简化提醒（保持基准）
                        expectation_standard = f"""
📋 **保持期望值标准**（第{round_idx}轮）

⚠️ **必须保持**：第1轮建立的期望值标准
- ✅ 继续使用精确描述（明确的值、数量、状态、命令）
- ✅ expected字段≥100字符，包含验证命令和期望输出
- ⚠️ 继续避免模糊词汇

💡 **提示**：如果不确定如何描述，参考第1轮的测试用例格式
"""

                    previous_audit_feedback += expectation_standard

                    print(f"📋 审计反馈已准备（精简版 {len(previous_audit_feedback)} 字符），将用于第 {round_idx + 1} 轮生成")

                    # ===== 新增：验证逻辑准确性检查（2026-04-28） =====
                    # 添加调试日志
                    debug_log_path = '/tmp/verification_logic_debug.log'
                    try:
                        with open(debug_log_path, 'a') as debug_log:
                            debug_log.write(f"\n[{datetime.now()}] 🐛 DEBUG: 准备执行验证逻辑检查\n")
                            debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: round_idx={round_idx}, rounds={rounds}\n")
                            debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: round_test_cases数量={len(round_test_cases)}\n")
                            debug_log.flush()
                    except:
                        pass  # 调试日志失败不影响主流程

                    print(f"\n🔍 第 {round_idx} 轮验证逻辑准确性检查中...")
                    print(f"🔍 开始检查 {len(round_test_cases)} 个测试用例...")

                    try:
                        from verification_logic_checker import VerificationLogicChecker
                        checker = VerificationLogicChecker()

                        # 推断验证领域
                        verification_domain = "route_protocol"  # 默认值
                        try:
                            from prompt_gen_testCase import infer_verification_domain
                            verification_domain = infer_verification_domain(module)
                        except:
                            pass

                        accuracy_result = checker.check_verification_logic(
                            round_test_cases,
                            domain=verification_domain
                        )

                        issues = accuracy_result['issues']

                        # 添加调试日志
                        try:
                            with open(debug_log_path, 'a') as debug_log:
                                debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: 发现{len(issues)}个验证逻辑问题\n")
                                for i, issue in enumerate(issues[:5], 1):  # 只记录前5个
                                    debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: 问题{i}: {issue.get('type', '')} - {issue.get('description', '')[:100]}\n")
                                debug_log.flush()
                        except:
                            pass

                        if issues:
                            print(f"📊 发现{len(issues)}个验证逻辑问题")
                            print(f"📊 问题类型分布：")
                            issue_types = {}
                            for issue in issues:
                                itype = issue.get('type', '未知')
                                issue_types[itype] = issue_types.get(itype, 0) + 1
                            for itype, count in sorted(issue_types.items(), key=lambda x: x[1], reverse=True):
                                print(f"   - {itype}: {count}个")


                            # ===== 新增：按需检索press资料（2026-04-28） =====
                            try:
                                from universal_press_retriever import UniversalPressRetriever
                                retriever = UniversalPressRetriever()

                                # 根据问题严重程度动态调整反馈方式
                                critical_issues = [i for i in issues if i.get('type') in ['计算公式可能错误', '拓扑假设不明确']]
                                minor_issues = [i for i in issues if i.get('type') in ['期望值描述模糊', '验证时机不明确']]

                                verification_feedback = ""

                                if critical_issues:
                                    # 有严重问题，使用强调标记
                                    verification_feedback += f"\n🔴 **关键验证逻辑问题**（共{len(critical_issues)}个）:\n"
                                    for issue in critical_issues:
                                        verification_feedback += f"- {issue['description']}\n"
                                        if 'suggestion' in issue:
                                            verification_feedback += f"  💡 建议：{issue['suggestion']}\n"
                                    verification_feedback += "\n⚠️ 请优先修正这些关键问题！\n"

                                if minor_issues and round_idx == 1:
                                    # 第1轮有轻微问题，使用建议标记
                                    verification_feedback += f"\n💡 **期望值优化建议**（共{len(minor_issues)}个）:\n"
                                    for issue in minor_issues[:5]:  # 列出前5个
                                        verification_feedback += f"- {issue['description']}\n"
                                        if 'suggestion' in issue:
                                            verification_feedback += f"  💡 建议：{issue['suggestion']}\n"
                                    verification_feedback += "\n💡 第2-3轮请注意避免这些问题\n"
                                elif minor_issues and round_idx >= 2:
                                    # 第2-3轮仍有轻微问题，简化提醒
                                    verification_feedback += f"\n💡 **继续优化**：{len(minor_issues)}个地方可优化（参考第1轮）\n"

                                # 如果有其他类型的问题（既不是critical也不是minor）
                                other_issues = [i for i in issues if i not in critical_issues and i not in minor_issues]
                                if other_issues:
                                    verification_feedback += f"\n**其他验证逻辑问题**（共{len(other_issues)}个）:\n"
                                    for issue in other_issues:
                                        verification_feedback += f"- {issue['description']}\n"
                                        # 如果需要检索press资料
                                        if issue.get('need_retrieve', False):
                                            # 根据问题类型，检索相关press资料
                                            press_knowledge = retriever.retrieve_by_issue_type(
                                                issue_type=issue['type'],
                                                module_name=module
                                            )

                                            # 只插入最相关的1条，截取200字符
                                            if press_knowledge:
                                                verification_feedback += f"  说明（来自press资料）：{press_knowledge[0]['content']}\n"

                                        if 'suggestion' in issue:
                                            verification_feedback += f"  建议：{issue['suggestion']}\n"

                                # 追加到审计反馈
                                if verification_feedback:
                                    previous_audit_feedback += verification_feedback
                                    print(f"✅ 验证逻辑反馈已追加到审计反馈（{len(verification_feedback)} 字符）")

                            except ImportError as e:
                                print(f"⚠️  UniversalPressRetriever导入失败: {e}")
                            except Exception as e:
                                print(f"⚠️  press资料检索失败: {e}")

                        else:
                            print(f"✅ 未发现验证逻辑问题")

                            # 添加调试日志
                            try:
                                with open(debug_log_path, 'a') as debug_log:
                                    debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: 未发现验证逻辑问题\n")
                                    debug_log.write(f"[{datetime.now()}] 🐛 DEBUG: 评分={accuracy_result.get('score', 0)}\n")
                                    debug_log.flush()
                            except:
                                pass

                    except ImportError as e:
                        print(f"⚠️  VerificationLogicChecker导入失败: {e}")
                    except Exception as e:
                        print(f"⚠️  验证逻辑检查失败: {e}")
                    # ===== 新增结束 =====

                except Exception as e:
                    print(f"⚠️ 生成审计反馈失败: {e}")
                    previous_audit_feedback = ""

        # 添加到总列表
        all_test_cases.extend(round_test_cases)

        # 轮次间延迟
        if round_idx < rounds:
            delay = 10  # 2024-04-12优化：从5秒增加到10秒，降低API速率限制风险
            print(f"\n⏳ 等待 {delay} 秒后进行下一轮...")
            import time
            time.sleep(delay)


    # 步骤5：汇总和去重
    print(f"\n{'='*60}")
    print(f"📊 步骤4: 汇总和去重")
    print(f"{'='*60}")

    total_before = len(all_test_cases)
    print(f"📈 总共生成: {total_before} 个测试点（包含重复）")

    # 按轮次统计
    for round_idx in range(1, rounds + 1):
        round_workspace = os.path.join(rounds_dir, f"round_{round_idx}")
        round_test_case_json = os.path.join(round_workspace, "testCase.json")
        if os.path.exists(round_test_case_json):
            try:
                with open(round_test_case_json, 'r', encoding='utf-8') as f:
                    round_data = json.load(f)
                    round_count = len(round_data.get("test_cases", []))
                    print(f"   第 {round_idx} 轮: {round_count} 个")
            except:
                pass

    # ⭐ 合并去重（智能提取test_background）
    unique_test_cases, module_test_background = deduplicate_test_cases(all_test_cases, rounds_dir=rounds_dir, threshold=0.85)
    total_after = len(unique_test_cases)

    print(f"📉 去重后: {total_after} 个测试点")
    print(f"🗑️  去除重复: {total_before - total_after} 个")
    print(f"📋 模块级 test_background: {'已提取' if module_test_background else '未提取'}")

    # 步骤6：生成最终文件（模块级结构）
    print(f"\n📝 步骤5: 生成最终文件...")

    # ⭐ 构建模块级输出结构
    final_output = {
        "module_name": module_name,
        "test_background": module_test_background,  # ⭐ 模块级
        "test_cases": unique_test_cases
    }

    # 生成 testCase.json
    final_test_case_json = os.path.join(chapter_workspace, "testCase.json")
    with open(final_test_case_json, 'w', encoding='utf-8') as f:
        json.dump(final_output, f, ensure_ascii=False, indent=2)
    print(f"✅ 生成 testCase.json（模块级结构）: {len(unique_test_cases)} 个测试点")

    # ⭐ 生成 testCase.md（使用新的函数）
    final_test_case_md = os.path.join(chapter_workspace, "testCase.md")
    md_content = generate_testcase_markdown_v2(final_output)  # ⭐ 使用新函数
    with open(final_test_case_md, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"✅ 生成 testCase.md（包含测试背景）")

    # 步骤6：生成汇总报告
    summary_report_path = os.path.join(chapter_workspace, "generation_summary.md")
    with open(summary_report_path, 'w', encoding='utf-8') as f:
        f.write(f"# 测试点生成汇总报告\n\n")
        f.write(f"## 模块信息\n\n")
        f.write(f"- **模块名称**: {module_name}\n")
        f.write(f"- **生成轮次**: {rounds}\n")
        f.write(f"- **审计模式**: {'每轮迭代审计' if enable_audit else '仅生成'}\n")
        f.write(f"- **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write(f"## 生成统计\n\n")
        f.write(f"| 轮次 | 测试点数量 | 审计评分（如启用） |\n")
        f.write(f"|------|-----------|------------------|\n")

        total_before = 0
        for round_idx in range(1, rounds + 1):
            round_workspace = os.path.join(rounds_dir, f"round_{round_idx}")
            round_test_case_json = os.path.join(round_workspace, "testCase.json")
            round_audit_report = os.path.join(round_workspace, "audit_report.md")

            round_count = 0
            audit_score = "N/A"

            if os.path.exists(round_test_case_json):
                try:
                    with open(round_test_case_json, 'r', encoding='utf-8') as f2:
                        round_data = json.load(f2)
                        round_count = len(round_data.get("test_cases", []))
                except:
                    pass

            # 读取本轮审计评分
            if enable_audit and os.path.exists(round_audit_report):
                try:
                    with open(round_audit_report, 'r', encoding='utf-8') as f2:
                        audit_content = f2.read()
                        # 简单提取综合评分
                        import re
                        score_match = re.search(r'综合评分.*?(\d+\.?\d*)/10', audit_content)
                        if score_match:
                            audit_score = f"{score_match.group(1)}/10"
                except:
                    pass

            f.write(f"| 第{round_idx}轮 | {round_count} | {audit_score} |\n")
            total_before += round_count

        f.write(f"| **总计** | **{total_before}** | - |\n")
        f.write(f"| **去重后** | **{total_after}** | - |\n")
        f.write(f"| **去重率** | **{((total_before - total_after) / total_before * 100):.1f}%** | - |\n\n")

        if enable_audit:
            f.write(f"## 迭代审计说明\n\n")
            f.write(f"本任务采用**迭代审计优化模式**：\n")
            f.write(f"- 每轮生成后立即进行自动审计\n")
            f.write(f"- 审计结果反馈给下一轮，指导改进方向\n")
            f.write(f"- 每轮审计报告保存在 `rounds/round_N/audit_report.md`\n\n")
            f.write(f"查看每轮详细审计结果：\n")
            for round_idx in range(1, rounds + 1):
                f.write(f"- [第{round_idx}轮审计报告](rounds/round_{round_idx}/audit_report.md)\n")

        f.write(f"\n## 最终测试点列表\n\n")
        for idx, tc in enumerate(unique_test_cases, start=1):
            tc_id = tc.get('id', '')
            description = tc.get('description', '')
            f.write(f"{idx}. **{tc_id}** - {description}\n")

    print(f"✅ 生成 generation_summary.md")

    # ===== 步骤6.5：Fix Round - 修复最终 testCase.json（v9，双格式输出）🔥 =====
    if ENABLE_DISPLAY_FIELD_FIX:
        print(f"\n{'='*60}")
        print(f"🔧 Fix Round: 修复最终 testCase.json 的 display 命令（v9）")
        print(f"{'='*60}")

        try:
            # 导入 re 和 claude_agent_sdk
            import re
            from claude_agent_sdk import query, ClaudeAgentOptions

            fix_round_workspace = os.path.join(chapter_workspace, "fix_round")
            os.makedirs(fix_round_workspace, exist_ok=True)

            # ===== 第1步：读取最终测试用例文件 =====
            final_test_case_json = os.path.join(chapter_workspace, "testCase.json")

            if not os.path.exists(final_test_case_json):
                print(f"⚠️ {final_test_case_json} 不存在，跳过 Fix Round")
            else:
                try:
                    with open(final_test_case_json, 'r', encoding='utf-8') as f:
                        final_data = json.load(f)
                    final_test_cases = final_data.get("test_cases", [])
                    final_module_name = final_data.get("module_name", "")
                    final_test_background = final_data.get("test_background", {})

                    total_test_cases = len(final_test_cases)
                    print(f"📋 读取到 {total_test_cases} 个测试用例（去重后）")
                    print(f"📋 模块名称: {final_module_name}")

                    if total_test_cases == 0:
                        print(f"⚠️ 没有测试用例，跳过 Fix Round")
                    else:
                        # ===== 第2步：构建 Agent Prompt（v9版：双格式输出） =====
                        prompt = f"""# Fix Round：智能修复 display 命令的 expected_textfsm 字段

## 任务目标
读取最终测试用例文件（去重后），修复/增强 display 命令的 expected_textfsm 字段中的验证结构（expect_structure 或 not_expect_structure）。

## 测试用例文件
文件路径: {final_test_case_json}
总测试用例数: {total_test_cases}
模块名称: {final_module_name}

## 工作流程

### 第1步：读取测试用例
使用 Read 工具读取 `{final_test_case_json}`，理解测试场景和配置参数。
注意：这是去重后的最终测试用例文件，包含模块级的 test_background。

### 第2步：读取 expected_textfsm 字段
分析每个测试用例每个步骤的 expected_textfsm 字段（如果存在）。

**处理逻辑**:
1. 如果测试用例包含 expected_textfsm 字段：
   - 读取 display_checks 数组
   - 对每个 display_checks 条目，检查是否存在 expect_structure 或 not_expect_structure
   - 修复对应的验证结构

2. 如果测试用例不包含 expected_textfsm 字段：
   - 从 expected 字段中提取 display 命令
   - 生成初步的 expected_textfsm 结构
   - 检查是否为否定验证，生成对应的验证结构

**识别规则**:
- 命令以 "display " 开头
- cmd 字段从 expected_textfsm.display_checks 或 expected 字段中获取

### 第3步：判断验证类型（肯定或否定）
在修复之前，先判断该 display_checks 是肯定验证还是否定验证。

**否定验证的特征**（从 expected 文本中检测）：
- 关键词："不存在"、"无"、"无对应"、"不应存在"、"没有"
- 示例："期望：不存在聚合路由"、"RIB中无FC00::/32的路由"、"无对应FIB表项"

**肯定验证的特征**：
- 关键词："存在"、"包含"、"显示"、"期望："
- 示例："期望：存在目的为FC00::/32的路由"、"包含聚合路由FC00::/32"

**判断结果**：
- 如果是否定验证：使用 `not_expect_structure` 字段
- 如果是肯定验证：使用 `expect_structure` 字段

### 第4步：对每个 display_checks 进行修复
对 expected_textfsm.display_checks 数组中的每个条目进行修复：

**需要修复的情况**:
1. 验证结构为空或不存在
2. 验证结构中的字段名不准确
3. 验证结构缺少 must 级别字段
4. 验证结构的值不准确
5. 验证类型判断错误（应该用 not_expect_structure 而用了 expect_structure）

**不需要修复的情况**:
1. 验证结构已包含完整的 must 级别字段
2. 验证结构中的值已准确填充
3. 验证类型判断正确

### 第5步：使用 h3c-knowledge-query Skill 获取命令信息
对于需要修复的命令，使用 Agent Skill 查询命令信息：

**调用方式**:
```
调用 skill: h3c-knowledge-query 查询 "display <命令>"
```

**示例**:
```
调用 skill: h3c-knowledge-query 查询 "display ospfv3 abr-summary"
```

**预期结果**: Skill 会返回命令的 display_info_table 字段信息。

### 第6步：使用 display-field-classifier Skill 获取字段分类和输出格式
对于成功获取命令信息的 display 命令，使用 Agent Skill 进行字段分类：

**调用方式**:
```
调用 skill: display-field-classifier 对 h3c-knowledge-query 返回的 cmd_ke JSON 进行字段分类
```

**注意**: Agent 需要将上一步 h3c-knowledge-query 的结果传递给 display-field-classifier。

**预期结果**: Skill 会返回字段的四级分类（must/recommend/optional/exclude）和输出格式（format_type: table/key_value）。

**重要**: 记录 format_type，用于后续生成 expect_structure。

### 第7步：生成增强的验证结构
基于字段分类结果和验证类型，生成更详细的验证结构。

**字段分类含义**:
- **must（必须）**: 核心验证字段，必须包含在验证结构中
- **recommend（推荐）**: 推荐验证字段，根据测试场景决定是否包含
- **optional（可选）**: 可选验证字段，仅在特殊场景需要
- **exclude（排除）**: 不用于验证的字段

**应包含的内容**:
1. **命令上下文**: 在哪个设备上执行、期望的状态
2. **输出格式**: 表格输出还是键值对输出（来自 format_type）🔥
3. **验证类型**: expect_structure（肯定验证）或 not_expect_structure（否定验证）
4. **关键字段验证**: 根据 must_fields 列出必须验证的字段
5. **具体值验证**: 基于测试用例中的配置参数填充具体值

**值填充规则**:
- DESTINATION/IP: 从命令或配置中提取（如 "10.1.1.0/24"）
- NEXTHOP: 从配置或拓扑中提取（如 "10.1.1.2"）
- MASK: 从命令或配置中提取（如 "24" 或 "32"）
- PROTO: 从命令中提取（如 "OSPF"、"BGP"）
- INTERFACE: 从配置或拓扑中提取（如 "GigabitEthernet1/0/1"）
- AREA_ID: 从配置中提取（如 "1"）
- COST/PREFERENCE: 从配置中提取（如 "100"、"110"）
- 状态: 根据配置判断（如 "Full"、"Established"、"Up"）
- 设备名: 从测试用例上下文中提取（如 DUT1、DUT2、DUT3）

**生成 expect_structure（根据 format_type）**🔥:

如果是 table 格式（format_type="table"）:
- 生成单个 "_table()" 字符串
- 格式: "_table(列名1, 列名2, 值1, 值2)"
- 列名来自 table_header 或提取的字段名
- 多行数据拆分成多个 display_checks
- display_checks 必须包含 format_type="table" 字段

示例:
```json
{{
  "cmd": "display ospfv3 1 asbr-summary",
  "format_type": "table",
  "expect_structure": "_table(Prefix, Status, 2001:DB8::/32, Advertise)"
}}
```

如果是 key_value 格式（format_type="key_value"）:
- 生成字符串数组
- 格式: ["字段1: 值1", "字段2: 值2"]
- 多行数据合并到同一个数组，支持不连续匹配
- display_checks 必须包含 format_type="key_value" 字段

示例:
```json
{{
  "cmd": "display xxx",
  "format_type": "key_value",
  "expect_structure": [
    "Line protocol current state: UP",
    "The Maximum Transmit Unit is 1500"
  ]
}}
```

**多行数据处理规则**🔥:

table 格式多行: 每行数据对应一个独立的 display_checks
```json
"display_checks": [
  {{
    "cmd": "display ospfv3 routing",
    "format_type": "table",
    "expect_structure": "_table(Destination, Type, 2001:DB8::/32, E2)"
  }},
  {{
    "cmd": "display ospfv3 routing",
    "format_type": "table",
    "expect_structure": "_table(Destination, Type, 2001:DB8:1::/64, E2)"
  }}
]
```

key_value 格式多行: 所有行合并到同一个 display_checks 的字符串数组
```json
"display_checks": [
  {{
    "cmd": "display xxx",
    "format_type": "key_value",
    "expect_structure": [
      "Destination: 2001:DB8::/32",
      "Type: E2",
      "Destination: 2001:DB8:1::/64",
      "Type: E2"
    ]
  }}
]
```

**肯定验证（expect_structure）**:
```json
{{
  "cmd": "display ip routing-table 10.1.1.0/24",
  "expect_structure": [
    {{
      "DESTINATION": "10.1.1.0/24",
      "MASK": "24",
      "PROTO": "OSPF",
      "NEXTHOP": "10.1.1.2",
      "INTERFACE": "GigabitEthernet1/0/1"
    }}
  ]
}}
```

**否定验证（not_expect_structure）**:
```json
{{
  "cmd": "display ip routing-table 10.1.1.0/24",
  "not_expect_structure": [
    {{
      "DESTINATION": "10.1.1.0/24",
      "PROTO": "OSPF"
    }}
  ]
}}
```

### 第8步：保留原有逻辑
在增强 expected 时：
1. 保留原有的验证意图（肯定或否定）
2. 保留原有的测试逻辑（如连通性测试）
3. 只在 display 命令验证部分增强字段描述
4. 保留 test_background 字段（模块级测试背景）

### 第9步：处理失败情况
- 如果 h3c-knowledge-query 未找到命令：记录警告，跳过该命令
- 如果 cmd_ke 没有 display_info_table：记录警告，跳过该命令
- 如果 display-field-classifier 分类失败：记录警告，跳过该命令
- 所有失败情况都记录在 fix_round_notes 中

## 注意事项
1. 只修复 display 命令相关的 expected，不要修改其他命令的验证逻辑
2. **每个 display_checks 必须包含 format_type 字段**，值为 "table" 或 "key_value"（来自 classifier）🔥
3. 根据 format_type 生成正确格式的 expect_structure 🔥
   - table 格式: 单个 "_table()" 字符串，多行拆分成多个 display_checks
   - key_value 格式: 字符串数组，多行合并到同一个数组
4. 基于测试用例的实际配置填充值，不要编造值
5. 如果 expected 已经足够详细，不要过度修改
6. 输出必须包含完整的 module_name, test_background, test_cases 结构
7. **重要**：正确识别验证类型，不要把否定验证用 expect_structure 空数组表示

### 🔥 强制要求（必须遵守）：
8. **必须使用 display-field-classifier Skill 获取 format_type**
   - 禁止使用 Python script 或其他替代方法
   - 禁止根据命令名称或字符串模式自行判断 format_type
   - 禁止硬编码 format_type 值
   - 每个需要 format_type 的 display 命令都必须通过 Skill 调用获取

9. **禁止事项**：
   - 禁止编写和执行 Python 脚本生成 format_type
   - 禁止使用 Bash 工具调用 Python 进行 format_type 判断
   - 禁止在输出中描述"使用 Python script"或其他替代方案
   - 禁止跳过 display-field-classifier Skill 调用

## 输出要求（v9）🔥
1. **输出格式**: 完整的 testCase.json（JSON 代码块）
2. **数据结构**:
   ```json
   {{
     "module_name": "模块名称",
     "test_background": {{test_background对象}},
     "test_cases": [
       {{
         "id": "TC001",
         "steps": [
           {{
             "action": "...",
             "expected": "...",
             "expected_textfsm": {{
               "verification_type": "textfsm_structured",
               "display_checks": [...]
             }}
           }}
         ]
       }}
     ]
   }}
   ```
3. **修复标记**: 在文件开头添加 `fix_round_notes` 字段，记录：
   - `fixed_commands`: 成功修复的命令列表
   - `failed_commands`: 失败的命令及其原因
   - `skipped_commands`: 跳过的命令及其原因
   - `timestamp`: 修复时间
4. **格式一致**: 保持原有的 expected 格式风格
5. **expected_textfsm 增强**: 为每个 display_checks 填充准确的验证结构（expect_structure 或 not_expect_structure）

## 输出要求（v8）

### 输出方式变更（重要）
不要在输出流中返回 JSON 代码块。请使用 Write 工具将修复后的 JSON 写入指定文件。

**Write 工具调用要求**：
1. **文件路径**: `{fix_round_workspace}/testCase.json`
2. **写入内容**: 完整的 JSON 对象，包含以下 4 个字段：
   - `fix_round_notes`: 修复笔记（包含 fixed_commands, failed_commands, skipped_commands, timestamp）
   - `module_name`: 模块名称（从原文件复制）
   - `test_background`: 测试背景（从原文件完整复制）
   - `test_cases`: 修复后的测试用例数组
3. **格式要求**:
   - 使用 ensure_ascii=False 确保中文正确编码
   - 使用 indent=2 确保可读性
   - JSON 必须是对象，不能是数组

**display_checks 格式要求（v9）🔥**:
每个 display_checks 必须包含以下字段：
1. **cmd**: display 命令
2. **format_type**: "table" 或 "key_value"（来自 display-field-classifier）
3. **expect_structure** 或 **not_expect_structure**: 根据 format_type 决定格式
   - table 格式: "_table(列名1, 列名2, 值1, 值2)" 字符串
   - key_value 格式: ["字段1: 值1", "字段2: 值2"] 字符串数组

**Write 工具调用示例**：
```
使用 Write 工具将以下 JSON 内容写入文件：
文件路径: {fix_round_workspace}/testCase.json
内容:
{{
  "fix_round_notes": {{
    "fixed_commands": [...],
    "failed_commands": {{...}},
    "skipped_commands": {{...}},
    "timestamp": "..."
  }},
  "module_name": "{module_name}",
  "test_background": {{原有的 test_background 对象，完整复制}},
  "test_cases": [
    {{测试用例1的完整 JSON 对象}},
    {{测试用例2的完整 JSON 对象}},
    ...
  ]
}}
```

### 完成标记
写入文件后，请输出以下标记表示完成：
```
FIX_ROUND_COMPLETE
```

**禁止事项**：
- 不要在输出流中输出 JSON 代码块
- 不要输出任何表格格式的"修复概要"
- 不要输出"修复完成后的完整 testCase.json"等文本总结

开始工作：
"""

                        # 保存 prompt 用于调试
                        prompt_file = os.path.join(fix_round_workspace, "fix_round_prompt.txt")
                        with open(prompt_file, 'w', encoding='utf-8') as f:
                            f.write(prompt)
                        print(f"💾 Fix Round prompt 已保存: {prompt_file}")

                        # ===== 第3步：调用 Agent（v6配置：cwd=skill_base_dir） =====
                        print(f"\n🤖 调用 Claude Agent 进行 Fix Round...")
                        print(f"📏 Prompt 长度: {len(prompt)} 字符")

                        # ⭐ 修复：使用 chapter_workspace 作为 cwd（而非硬编码的 ~/project/scriptgen）
                        # 支持多用户环境：--user h16540 --workspace testcasegen → /home/h16540/project/testcasegen/...
                        # fix_round_workspace 在 line 2630 创建，位于 chapter_workspace 下
                        # cwd 设为 chapter_workspace，AI 可以访问 fix_round 子目录
                        options = ClaudeAgentOptions(
                            cwd=chapter_workspace,
                            setting_sources=["user"],
                            permission_mode="bypassPermissions",
                            allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],  # 与审计功能一致
                        )

                        agent_output = []
                        agent_error = False
                        error_message = ""

                        try:
                            async for message in query(prompt=prompt, options=options):
                                if hasattr(message, 'content'):
                                    content = message.content
                                    # v7.3修复：兼容 content 为 str 或 list 的情况
                                    # 参考审计功能（line 1730-1733）和错误处理（line 1943, 1954）
                                    # 关键发现：content list 中的元素是 TextBlock/ToolUseBlock 等对象，不是 str
                                    if isinstance(content, str):
                                        agent_output.append(content)
                                        # 实时输出
                                        print(content)
                                    elif isinstance(content, list):
                                        for item in content:
                                            # 检查是否有 text 属性（TextBlock 对象）
                                            if hasattr(item, 'text') and isinstance(item.text, str):
                                                agent_output.append(item.text)
                                                # 实时输出
                                                print(item.text)
                                            # 兼容 str 类型的 item（如果有）
                                            elif isinstance(item, str):
                                                agent_output.append(item)
                                                # 实时输出
                                                print(item)

                            full_output = ''.join(agent_output)

                            # ===== 第4步：从文件读取修复结果（v8） =====
                            fixed_data = None
                            error_message = ""

                            # 检查完成标记
                            if "FIX_ROUND_COMPLETE" not in full_output:
                                print(f"⚠️ Fix Round 未检测到完成标记")
                                error_message = "No completion marker found"
                            else:
                                # 从文件读取 JSON
                                fix_round_testcase_json = os.path.join(fix_round_workspace, "testCase.json")

                                if not os.path.exists(fix_round_testcase_json):
                                    print(f"⚠️ 修复后的测试用例文件不存在: {fix_round_testcase_json}")
                                    error_message = f"Output file not found: {fix_round_testcase_json}"
                                else:
                                    try:
                                        with open(fix_round_testcase_json, 'r', encoding='utf-8') as f:
                                            fixed_data = json.load(f)

                                        # 验证数据结构
                                        required_fields = ['fix_round_notes', 'module_name', 'test_background', 'test_cases']
                                        for field in required_fields:
                                            if field not in fixed_data:
                                                print(f"⚠️ 修复后的 JSON 缺少字段: {field}")
                                                error_message = f"Missing required field: {field}"
                                                fixed_data = None
                                                break

                                        if fixed_data:
                                            print(f"✅ 从文件读取修复结果成功")
                                            print(f"📝 修复笔记: {json.dumps(fixed_data.get('fix_round_notes', {}), ensure_ascii=False, indent=2)}")

                                    except json.JSONDecodeError as e:
                                        print(f"⚠️ 修复后的 JSON 解析失败: {e}")
                                        error_message = f"JSON decode error: {e}"
                                        fixed_data = None

                            # 如果读取失败，保存错误日志
                            if fixed_data is None:
                                error_log = {
                                    "timestamp": datetime.now().isoformat(),
                                    "error": error_message or "Unknown error",
                                    "full_output": full_output
                                }
                                error_log_file = os.path.join(fix_round_workspace, "error_log.json")
                                with open(error_log_file, 'w', encoding='utf-8') as f:
                                    json.dump(error_log, f, ensure_ascii=False, indent=2)
                                print(f"💾 错误日志已保存到: {error_log_file}")
                                raise ValueError(f"Fix Round failed: {error_message}")

                            fixed_test_cases = fixed_data.get("test_cases", [])

                            # 验证测试用例结构
                            valid_count = 0
                            for tc in fixed_test_cases:
                                if "steps" in tc and isinstance(tc["steps"], list):
                                    valid_count += 1

                            if valid_count == 0:
                                print(f"⚠️ Fix Round 输出无有效测试用例")
                                raise ValueError("No valid test cases")

                            print(f"✅ Fix Round 完成，生成 {len(fixed_test_cases)} 个修复后的测试用例")

                            # 覆盖最终 testCase.json
                            with open(final_test_case_json, 'w', encoding='utf-8') as f:
                                json.dump(fixed_data, f, ensure_ascii=False, indent=2)
                            print(f"✅ 最终 testCase.json 已被修复: {final_test_case_json}")
                            print(f"ℹ️  testCase.md 保持原样，未修改")

                            # 保存 Agent 输出用于调试
                            output_file = os.path.join(fix_round_workspace, "agent_output.txt")
                            with open(output_file, 'w', encoding='utf-8') as f:
                                f.write(full_output)
                            print(f"💾 Agent 输出已保存到: {output_file}")

                        except ValueError as e:
                            print(f"⚠️ Fix Round 失败: {e}")
                            print(f"⚠️ testCase.json 保持原样，错误日志已保存")
                            agent_error = True
                            error_message = str(e)
                        except Exception as e:
                            print(f"⚠️ Agent 调用异常: {e}")
                            print(f"⚠️ Fix Round 未成功，testCase.json 保持原样")
                            agent_error = True
                            error_message = str(e)
                            import traceback
                            traceback.print_exc()

                        # 错误处理和恢复
                        if agent_error:
                            # 保存错误信息
                            error_log = {
                                "timestamp": datetime.now().isoformat(),
                                "error": error_message,
                                "full_output": ''.join(agent_output)
                            }
                            error_log_file = os.path.join(fix_round_workspace, "error_log.json")
                            with open(error_log_file, 'w', encoding='utf-8') as f:
                                json.dump(error_log, f, ensure_ascii=False, indent=2)
                            print(f"💾 错误日志已保存到: {error_log_file}")

                except Exception as e:
                    print(f"⚠️ 读取最终测试用例失败: {e}")
                    import traceback
                    traceback.print_exc()

        except ImportError as e:
            print(f"⚠️ Fix Round 模块导入失败: {e}")
            print(f"💡 请确保 claude_agent_sdk 已正确安装")
        except Exception as e:
            print(f"⚠️ Fix Round 执行失败: {e}")
            import traceback
            traceback.print_exc()

    # ===== Fix Round v9 代码结束 =====

    # 显示结果
    print(f"\n{'='*60}")
    print(f"📊 处理完成")
    print(f"{'='*60}")
    display_testcase_files(chapter_workspace, show_content_preview=False)

    return True


async def process_json_file(json_file_path: str,
                            workspace: str,
                            device_map: str = "",
                            tree_path: str = "",
                            press_command_json: str = "",  # ⭐ 新增：Press资料命令手册JSON文件路径
                            testcase_rounds: int = 3,
                            enable_audit: bool = True,
                            design_file: str = "") -> dict:  # ⭐ 新增：顶层设计文件路径
    """处理单个JSON配置文件"""
    import os

    result = {
        "file": json_file_path,
        "total_modules": 0,
        "success_modules": 0,
        "no_need_modules": 0,
        "fail_modules": 0,
        "modules": []
    }

    print(f"\n{'#'*80}")
    print(f"# 处理文件: {json_file_path}")
    print(f"{'#'*80}")

    # 读取JSON文件
    module_data = read_json_file(json_file_path)
    if not module_data:
        print(f"❌ 无法读取JSON文件: {json_file_path}")
        return result

    # 获取文件名作为章节目录
    file_name = os.path.splitext(os.path.basename(json_file_path))[0]

    # 创建章节工作区
    chapter_workspace = os.path.join(workspace, file_name)
    if not os.path.exists(chapter_workspace):
        os.makedirs(chapter_workspace)
        print(f"📁 创建章节工作区: {chapter_workspace}")
    else:
        print(f"📁 章节工作区已存在: {chapter_workspace}")

    # 遍历处理每个模块
    for module_data_index, module_data_item in enumerate(module_data, start=0):
        # 在每个章节之间添加延迟，避免API速率限制
        if module_data_index > 0:
            delay = 10
            print(f"\n⏳ 等待 {delay} 秒以避免API速率限制...")
            import time
            time.sleep(delay)

        # 跳过example_leafnode
        if "example_leafnode" == module_data_item:
            continue

        # 获取模块名称和内容
        # 🔥 修复：使用完整的模块路径用于判断函数，避免失去父级信息
        input_module_name_full = module_data_item  # 完整路径（如："SRv6 TE Policy的配置/创建SRv6 TE Policy/手工创建SRv6 TE Policy并配置相关属性"）
        input_module_name = split_module_name(module_data_item)  # 简化名称（用于目录名，如："手工创建SRv6 TE Policy并配置相关属性"）
        input_module_content = module_data[module_data_item]["content"]

        # ⭐ 新增：提取JSON文件名（用于协议推断）
        import os
        json_file_name = os.path.basename(json_file_path)  # 如："BGP基础配置.json"

        result["total_modules"] += 1

        # 创建模块工作区
        module_workspace = os.path.join(chapter_workspace, input_module_name)
        if not os.path.exists(module_workspace):
            os.makedirs(module_workspace)

        # 🔥 增量检测：检查是否已生成过该模块
        testcase_json_path = os.path.join(module_workspace, "testCase.json")
        testcase_md_path = os.path.join(module_workspace, "testCase.md")

        if os.path.exists(testcase_json_path) and os.path.exists(testcase_md_path):
            print(f"⏭️  模块已存在，跳过生成: {input_module_name}")
            result["no_need_modules"] += 1
            result["modules"].append({
                "name": input_module_name,
                "success": True,
                "status": "already_exists"
            })
            continue  # 跳过该模块，进入下一个

        # 处理模块
        try:
            success = await process_single_module_multi_round(
                module_name=input_module_name,
                module_name_full=input_module_name_full,  # 完整路径（用于显示）
                json_file_name=json_file_name,  # ⭐ 新增：JSON文件名（用于协议推断）
                module_content=input_module_content,
                chapter_workspace=module_workspace,
                device_map=device_map,
                tree_path=tree_path,
                press_command_json=press_command_json,  # ⭐ 新增：Press资料命令手册JSON文件路径
                rounds=testcase_rounds,
                enable_audit=enable_audit,
                design_file=design_file  # ⭐ 新增：顶层设计文件路径
            )

            module_result = {
                "name": input_module_name,
                "success": success
            }
            result["modules"].append(module_result)

            if success:
                result["success_modules"] += 1
            else:
                result["fail_modules"] += 1

        except asyncio.CancelledError:
            print(f"\n⚠️  处理模块 {input_module_name} 时任务被取消")
            result["fail_modules"] += 1
            result["modules"].append({
                "name": input_module_name,
                "success": False,
                "error": "任务被取消"
            })
            raise  # 重新抛出让顶层处理

        except Exception as e:
            print(f"❌ 处理模块 {input_module_name} 时发生异常: {e}")
            import traceback
            traceback.print_exc()
            result["fail_modules"] += 1
            result["modules"].append({
                "name": input_module_name,
                "success": False,
                "error": str(e)
            })

    return result


async def process_folder(folder_path: str,
                        workspace: str,
                        device_map: str = "",
                        tree_path: str = "",
                        press_command_json: str = "",  # ⭐ 新增：Press资料命令手册JSON文件路径
                        testcase_rounds: int = 3,
                        enable_audit: bool = True,
                        design_file: str = "") -> list:  # ⭐ 新增：顶层设计文件路径
    """批量处理文件夹中的所有JSON文件"""
    print(f"\n{'#'*80}")
    print(f"# 批量处理模式: {folder_path}")
    print(f"{'#'*80}")

    # 查找所有JSON文件
    json_pattern = os.path.join(folder_path, "*.json")
    json_files = glob.glob(json_pattern)

    if not json_files:
        print(f"❌ 在文件夹 {folder_path} 中未找到JSON文件")
        return []

    print(f"📁 找到 {len(json_files)} 个JSON文件:")
    for idx, f in enumerate(json_files, 1):
        print(f"   {idx}. {os.path.basename(f)}")

    # 按文件名排序
    json_files.sort()

    # 处理每个文件
    results = []
    for idx, json_file in enumerate(json_files, 1):
        print(f"\n{'='*80}")
        print(f"📂 处理进度: {idx}/{len(json_files)}")
        print(f"{'='*80}")

        try:
            result = await process_json_file(
                json_file_path=json_file,
                workspace=workspace,
                device_map=device_map,
                tree_path=tree_path,
                press_command_json=press_command_json,  # ⭐ 新增：Press资料命令手册JSON文件路径
                testcase_rounds=testcase_rounds,
                enable_audit=enable_audit,
                design_file=design_file  # ⭐ 新增：顶层设计文件路径
            )
            results.append(result)

            # 文件间延迟
            if idx < len(json_files):
                delay = 5
                print(f"\n⏳ 等待 {delay} 秒后处理下一个文件...")
                import time
                time.sleep(delay)

        except Exception as e:
            print(f"❌ 处理文件 {json_file} 时发生异常: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                "file": json_file,
                "error": str(e)
            })

    return results


def print_summary(results):
    """打印处理结果摘要"""
    print(f"\n{'='*80}")
    print(f"📊 处理结果摘要")
    print(f"{'='*80}")

    if isinstance(results, list):
        # 批量处理模式
        total_files = len(results)
        total_modules = sum(r.get("total_modules", 0) for r in results)
        success_modules = sum(r.get("success_modules", 0) for r in results)
        fail_modules = sum(r.get("fail_modules", 0) for r in results)
        no_need_modules = sum(r.get("no_need_modules", 0) for r in results)

        print(f"总文件数: {total_files}")
        print(f"总模块数: {total_modules}")
        print(f"成功: {success_modules}")
        print(f"已存在（跳过）: {no_need_modules}")
        print(f"失败: {fail_modules}")

        for idx, result_item in enumerate(results, 1):
            if "error" in result_item:
                print(f"\n{idx}. {os.path.basename(result_item['file'])}: ❌ 错误")
            else:
                status = "✅" if result_item["fail_modules"] == 0 else "⚠️"
                print(f"\n{status} {idx}. {os.path.basename(result_item['file'])}")
                print(f"   模块: {result_item['success_modules']}/{result_item['total_modules']} 成功" +
                      (f", {result_item['no_need_modules']} 已存在" if result_item.get('no_need_modules', 0) > 0 else ""))
    else:
        # 单文件模式
        if results:
            status = "✅" if results["fail_modules"] == 0 else "⚠️"
            print(f"{status} {os.path.basename(results['file'])}")
            print(f"   模块: {results['success_modules']}/{results['total_modules']} 成功" +
                  (f", {results['no_need_modules']} 已存在" if results.get('no_need_modules', 0) > 0 else ""))

async def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description="H3C网络设备测试点生成工具（多轮生成+去重+审计版本）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 处理单个JSON文件（默认3轮生成+审计）
  python main_testcase.py --module_path /path/to/config.json --user h1654006

  # 禁用审计功能
  python main_testcase.py --module_path /path/to/config.json --user h1654006 --no-audit

  # 指定生成轮次
  python main_testcase.py --module_path /path/to/config.json --testcase_rounds 5 --user h1654006

  # 批量处理文件夹
  python main_testcase.py --folder_path /path/to/json_folder --user h1654006
        """
    )

    parser.add_argument("--module_path", default="", help="配置手册JSON文件路径")
    parser.add_argument("--folder_path", default="", help="包含JSON文件的文件夹路径（批量处理）")
    parser.add_argument("--press_command_json", default="", help="⭐ Press资料命令手册JSON文件路径（如: /home/h16540/project/press资料/ROUTE/12-OSPFv3/OSPFv3命令.json）。如果不指定，不会检索命令参数信息")
    parser.add_argument("--user", default="", help="用户标识（用于创建工作区）")
    parser.add_argument("--workspace", default="testcasegen", help="工作区名字")
    #parser.add_argument("--project_path", default="", help="主工程路径（默认: /home/h16540/project/）")
    parser.add_argument("--tree_path", default="", help="规格树文件路径（用于查重）")
    parser.add_argument("--deviceMap", default="", help="设备映射关系")
    parser.add_argument("--testcase_rounds", type=int, default=3, help="测试点生成轮次（默认: 3）")
    parser.add_argument("--no-audit", action="store_true", help="禁用审计功能")
    parser.add_argument("--design", default="", help="⭐ 顶层设计文件路径（如: /home/h16540/project/h16540/Local KE/testcase_design/BFD.md）。用于强制AI遵循顶层设计约束")

    args = parser.parse_args()

    # 验证参数
    if not args.module_path and not args.folder_path:
        print("❌ 错误: 必须指定 --module_path 或 --folder_path 参数")
        parser.print_help()
        sys.exit(1)

    if args.module_path and args.folder_path:
        print("❌ 错误: --module_path 和 --folder_path 不能同时使用")
        sys.exit(1)

    if args.testcase_rounds < 1:
        print("❌ 错误: --testcase_rounds 必须大于等于1")
        sys.exit(1)

    # 设置设备映射
    device_map = args.deviceMap
    if device_map == "":
        device_map = """
    DUT1 -----------------------------------RT1
    10.1.1.1                             10.1.1.2
"""

    # 设置工作区
    user = args.user
    project_path = fr"/home/{user}/project/"
    if not os.path.exists(project_path):
        print(f"{project_path}不存在，请校验用户名是否正确")
        sys.exit(1)
    workspace_tmp = args.workspace

    workspace = os.path.join(project_path, workspace_tmp)
    if not os.path.exists(workspace):
        os.makedirs(workspace)
        print(f"📁 创建工作区: {workspace}")
    else:
        print(f"📁 工作区已存在: {workspace}")

    # 获取规格树路径
    tree_path = args.tree_path

    # 获取生成轮次
    testcase_rounds = args.testcase_rounds
    print(f"🔄 测试点生成轮次: {testcase_rounds}")

    # 是否启用审计
    enable_audit = not args.no_audit
    print(f"🔍 审计功能: {'启用' if enable_audit else '禁用'}")

    # 处理文件或文件夹
    if args.module_path:
        # 单文件模式
        if not os.path.exists(args.module_path):
            print(f"❌ 错误: 文件不存在: {args.module_path}")
            sys.exit(1)

        result = await process_json_file(
            json_file_path=args.module_path,
            workspace=workspace,
            device_map=device_map,
            tree_path=tree_path,
            press_command_json=args.press_command_json,  # ⭐ 新增：Press资料命令手册JSON文件路径
            testcase_rounds=testcase_rounds,
            enable_audit=enable_audit,
            design_file=args.design  # ⭐ 新增：顶层设计文件路径
        )
        print_summary(result)

    elif args.folder_path:
        # 批量处理模式
        if not os.path.exists(args.folder_path):
            print(f"❌ 错误: 文件夹不存在: {args.folder_path}")
            sys.exit(1)

        if not os.path.isdir(args.folder_path):
            print(f"❌ 错误: 路径不是文件夹: {args.folder_path}")
            sys.exit(1)

        results = await process_folder(
            folder_path=args.folder_path,
            workspace=workspace,
            device_map=device_map,
            tree_path=tree_path,
            press_command_json=args.press_command_json,  # ⭐ 新增：Press资料命令手册JSON文件路径
            testcase_rounds=testcase_rounds,
            enable_audit=enable_audit,
            design_file=args.design  # ⭐ 新增：顶层设计文件路径
        )
        print_summary(results)

    print(f"\n{'='*80}")
    print(f"✅ 处理完成！")
    print(f"{'='*80}")
    print(f"📂 结果保存在: {workspace}")


async def main_wrapper():
    """主函数包装器，处理异常和任务取消"""
    try:
        await main()
    except asyncio.CancelledError:
        print(f"\n⚠️  任务已被取消")
        # 重新抛出以确保正确的清理
        raise
    except KeyboardInterrupt:
        print(f"\n⚠️  用户中断执行（Ctrl+C）")
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    try:
        asyncio.run(main_wrapper())
    except KeyboardInterrupt:
        print(f"\n⚠️  程序被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 程序异常退出: {e}")
        sys.exit(1)
