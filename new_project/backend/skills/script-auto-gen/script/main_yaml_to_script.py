#!/usr/bin/env python3
"""
主程序：测试用例转YAML再转脚本（流水线式处理）

工作流程：
1. 扫描 testCase.json 文件
2. 对于每个测试用例（TC001, TC002, ...）：
   a. 提取单个测试用例 → 生成临时testCase.json
   b. 调用 testcase-to-yaml-converter skill 生成YAML
   c. 调用 topo-generator skill 生成topox
   d. 调用 network-conftest-generator skill 生成conftest.py
   e. 调用 test-script-generate skill 生成测试脚本
   f. 运行脚本并修复（最多10轮，确保通过）
   g. 移动到最终输出目录
3. 输出总结报告

作者：基于main_yaml_to_script.py改造
日期：2026-03-20

AI_FingerPrint_UUID: 20260320-PL2K8MnX
"""

import json
import sys
import os
import asyncio
import shutil
import glob
import time
import random
import threading
import yaml
import argparse
import re
import signal  # ✅ 新增：信号处理
import atexit  # ✅ 新增：退出时清理
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

# 清除代理环境变量
proxy_vars = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]
for var in proxy_vars:
    os.environ.pop(var, None)

# 导入Claude Agent SDK
from claude_agent_sdk import query, ClaudeAgentOptions
from massage_logger import MessageLogger

# 导入现有模块
from find_script_list import find_script_list
from example_upload_topox import upload_topox_and_deploy
from example_upload_scripts import upload_scripts_and_run
from get_error_msg import extract_error_summary, extract_error_summary_str, extract_deployment_errors
from save_file import create_folder_and_copy_files
from example_undeploy import undeploy_environment
from test_intent_extractor import extract_test_intent_from_yaml, format_test_intent_for_prompt

# 导入语义裁判官
try:
    from semantic_evaluator import SemanticEvaluator, is_script_error, is_device_bug, is_uncertain
    SEMANTIC_EVALUATOR_AVAILABLE = True
except ImportError:
    SemanticEvaluator = None
    is_script_error = is_device_bug = is_uncertain = None
    SEMANTIC_EVALUATOR_AVAILABLE = False
    print("⚠️  语义裁判官模块未找到，将只使用规则检测器")

# 导入知识库管理器
try:
    from ke_manager import search_ke, KnowledgeBaseManager
    KE_MANAGER_AVAILABLE = True
except ImportError:
    search_ke = KnowledgeBaseManager = None
    KE_MANAGER_AVAILABLE = False
    print("⚠️  知识库管理器模块未找到，将不使用本地KE库检索")

# 设置Anthropic相关环境变量
os.environ["ANTHROPIC_BASE_URL"] = "http://10.144.41.149:4000/"
os.environ["ANTHROPIC_AUTH_TOKEN"] = "xx"

# 全局配置
DEFAULT_YAML_ROUNDS = 3
DEFAULT_QUALITY_THRESHOLD = 0.90
DEFAULT_MAX_FIX_ROUNDS = 12


# =====================================================================
# 版本Bug检测器 - 检测设备输出与测试意图明显不一致的场景
# =====================================================================

class MismatchDetector:
    """不匹配检测器基类"""

    def __init__(self, name: str, priority: int = 100):
        self.name = name
        self.priority = priority  # 优先级，数字越小越优先

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测是否不匹配

        Args:
            test_intent: 测试意图 {expect_match, expect_not_match, description}
            device_output: 设备实际输出

        Returns:
            (是否匹配, 详细信息)
            - is_bug: bool，是否为疑似bug
            - detail: str，详细描述
        """
        raise NotImplementedError

    def can_handle(self, test_intent: dict) -> bool:
        """判断该检测器是否能处理这种情况"""
        raise NotImplementedError


class IPAddressMismatchDetector(MismatchDetector):
    """IP地址不匹配检测器"""

    def __init__(self):
        super().__init__("IPAddressMismatch", priority=10)

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match中包含IP地址模式，则可以处理"""
        expect_patterns = test_intent.get('expect_match', [])
        for pattern in expect_patterns:
            if isinstance(pattern, str) and re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', pattern):
                return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测IP地址不匹配

        示例：
        - 预期: 3.3.3.3
        - 实际: 2.2.2.2
        - 判定: Bug（IP地址完全不同）
        """
        expect_patterns = test_intent.get('expect_match', [])

        for pattern in expect_patterns:
            if not isinstance(pattern, str):
                continue

            # 提取预期IP
            expected_ips = re.findall(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', pattern)

            # 提取实际输出中的IP
            actual_ips = re.findall(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', device_output)

            for expected_ip in expected_ips:
                # 如果预期IP在实际输出中完全找不到
                if expected_ip not in actual_ips:
                    # 但实际输出中有其他IP（说明命令执行了）
                    if len(actual_ips) > 0:
                        detail = (
                            f"预期IP地址 {expected_ip} 在设备输出中未找到。\n"
                            f"设备输出中的IP地址: {', '.join(actual_ips[:3])}"
                        )
                        return True, detail

        return False, None


class FieldValueMismatchDetector(MismatchDetector):
    """字段值不匹配检测器"""

    def __init__(self):
        super().__init__("FieldValueMismatch", priority=20)

    @staticmethod
    def _preprocess_pattern(pattern: str) -> str:
        """
        预处理模式字符串，将YAML中的转义序列转换为正则表达式元字符

        YAML中写法: 'Tag:\\\\s*64' (单引号字符串，保留字面量)
        Python读取后: 'Tag:\\s*64' (两个字符: 反斜杠+s)
        转换后: 'Tag: *64' (用于正则匹配)

        Args:
            pattern: 从YAML读取的原始模式字符串

        Returns:
            处理后的模式字符串，可以用于正则匹配
        """
        # 将YAML中的转义序列转换为实际的正则表达式元字符
        # 注意：YAML单引号字符串中 \\s 表示字面的反斜杠+s
        # 我们需要将其转换为正则表达式可以理解的形式

        # 方法：直接在字符串中查找反斜杠+字母的组合，并进行替换
        # 使用转义表：\\s -> 空格, \\d -> [0-9], 等。

        # 构建.replace链式调用
        result = pattern

        # 处理常见的正则转义序列
        # 将字量的 \\s 转换为空格（用于提取字段值）
        result = result.replace(r'\s', ' ')  # \\s -> 空格

        # 其他转义序列可以根据需要添加
        # result = result.replace(r'\d', '[0-9]')  # \\d -> 数字字符类

        return result

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match中包含字段:值模式，则可以处理"""
        expect_patterns = test_intent.get('expect_match', [])
        for pattern in expect_patterns:
            if isinstance(pattern, str):
                # 预处理模式后再匹配
                processed = self._preprocess_pattern(pattern)
                # 匹配多种格式：
                # 1. "Tag: 100" (标准格式)
                # 2. "Tag:\s*100" (正则格式)
                # 3. "Tag: *100" (转义后格式)
                if re.search(r'(\w+):\s*\*?\s*(\d+)', processed):
                    return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测字段值不匹配

        示例：
        - 预期: Tag: 100
        - 实际: Tag: 0
        - 判定: Bug（值完全不同，且0是默认值/空值）
        """
        expect_patterns = test_intent.get('expect_match', [])

        for pattern in expect_patterns:
            if not isinstance(pattern, str):
                continue

            # 预处理模式后再提取字段名和预期值
            processed = self._preprocess_pattern(pattern)
            # 匹配多种格式（同can_handle）
            match = re.search(r'(\w+):\s*\*?\s*(\d+)', processed)
            if not match:
                continue

            field_name = match.group(1)  # Tag
            expected_value = int(match.group(2))  # 100

            # 在设备输出中查找该字段
            output_pattern = rf'{field_name}\s*:\s*(\d+)'
            output_matches = re.findall(output_pattern, device_output, re.IGNORECASE)

            if not output_matches:
                # 字段不存在，交给KeywordMissingDetector处理
                continue

            actual_value = int(output_matches[0])

            # 判断是否为"明显不匹配"
            # 规则1: 预期非0，实际是0（默认值/空值）
            if expected_value != 0 and actual_value == 0:
                detail = (
                    f"字段 '{field_name}' 的值明显不匹配。\n"
                    f"预期值: {expected_value}\n"
                    f"实际值: {actual_value} (默认值/空值)"
                )
                return True, detail

            # 规则2: 预期有值，实际值完全不同（不是简单的格式问题）
            # 阈值降低到20%，提高检测灵敏度
            if expected_value > 0 and actual_value > 0:
                diff_ratio = abs(expected_value - actual_value) / max(expected_value, actual_value)
                if diff_ratio > 0.2:  # 阈值从50%降低到20%
                    detail = (
                        f"字段 '{field_name}' 的值差异过大。\n"
                        f"预期值: {expected_value}\n"
                        f"实际值: {actual_value}\n"
                        f"差异比例: {diff_ratio*100:.1f}%"
                    )
                    return True, detail

            # 规则3: 常见配置值不匹配（即使差异比例不大）
            # 针对网络设备配置中常见的数值（如Tag、Cost、Preference等）
            # 如果预期值和实际值都是常见配置值，但不同，则视为Bug
            common_config_values = [
                0, 1, 2, 3, 4, 5, 10, 16, 32, 64, 100, 128, 255, 256,
                512, 1000, 1024, 1500, 2048, 4096, 8192, 65535
            ]
            if expected_value in common_config_values and actual_value in common_config_values:
                if expected_value != actual_value:
                    detail = (
                        f"字段 '{field_name}' 的常见配置值不匹配。\n"
                        f"预期值: {expected_value}\n"
                        f"实际值: {actual_value}\n"
                        f"说明: 两个值都是网络设备常见配置值，但不相同，疑似配置错误或版本Bug。\n"
                        f"  可能原因:\n"
                        f"  1. YAML中的验证模式错误（如将100误写为64）\n"
                        f"  2. 设备实际配置与预期不符\n"
                        f"  3. 版本Bug导致配置未生效"
                    )
                    return True, detail

        return False, None


class StatusOppositeDetector(MismatchDetector):
    """状态相反检测器"""

    def __init__(self):
        super().__init__("StatusOpposite", priority=5)  # 高优先级
        self.opposite_pairs = {
            'UP': 'DOWN',
            'DOWN': 'UP',
            'UPPER': 'LOWER',
            'ENABLED': 'DISABLED',
            'ACTIVE': 'INACTIVE',
            'ONLINE': 'OFFLINE',
            'FULL': 'DOWN',  # 邻居状态
            'ESTABLISHED': 'IDLE',
        }

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match中包含状态关键字，则可以处理"""
        expect_patterns = test_intent.get('expect_match', [])
        for pattern in expect_patterns:
            if isinstance(pattern, str):
                for status in self.opposite_pairs.keys():
                    if status.lower() in pattern.lower():
                        return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测状态相反

        示例：
        - 预期: UP
        - 实际: DOWN
        - 判定: Bug（状态完全相反）
        """
        expect_patterns = test_intent.get('expect_match', [])

        for pattern in expect_patterns:
            if not isinstance(pattern, str):
                continue

            for expected_status, opposite_status in self.opposite_pairs.items():
                # 检查预期状态
                if expected_status.lower() not in pattern.lower():
                    continue

                # 检查实际输出中是否包含相反状态
                opposite_pattern = rf'\b{opposite_status}\b'
                if re.search(opposite_pattern, device_output, re.IGNORECASE):
                    # 进一步确认：检查预期状态是否不存在
                    expected_pattern = rf'\b{expected_status}\b'
                    if not re.search(expected_pattern, device_output, re.IGNORECASE):
                        detail = (
                            f"状态完全相反。\n"
                            f"预期状态: {expected_status}\n"
                            f"实际状态: {opposite_status}"
                        )
                        return True, detail

        return False, None


class StatusDowngradeDetector(MismatchDetector):
    """状态降级检测器"""

    def __init__(self):
        super().__init__("StatusDowngrade", priority=15)
        # 定义状态层次（从好到坏）
        self.status_hierarchy = {
            'FULL': ['FULL', 'EXCHANGE', 'LOADING', 'INIT', 'DOWN'],
            'EXCHANGE': ['EXCHANGE', 'LOADING', 'INIT', 'DOWN'],
            'LOADING': ['LOADING', 'INIT', 'DOWN'],
            'INIT': ['INIT', 'DOWN'],
            'ESTABLISHED': ['ESTABLISHED', 'OPEN-CONFIRM', 'OPEN-SENT', 'CONNECT', 'IDLE'],
            'UP': ['UP', 'TESTING', 'DOWN'],
        }

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match中包含状态层次中的关键字，则可以处理"""
        expect_patterns = test_intent.get('expect_match', [])
        for pattern in expect_patterns:
            if isinstance(pattern, str):
                for status in self.status_hierarchy.keys():
                    if status.lower() in pattern.lower():
                        return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测状态降级

        示例：
        - 预期: FULL
        - 实际: DOWN
        - 判定: Bug（状态降级）
        """
        expect_patterns = test_intent.get('expect_match', [])

        for pattern in expect_patterns:
            if not isinstance(pattern, str):
                continue

            for expected_status, hierarchy in self.status_hierarchy.items():
                if expected_status.lower() not in pattern.lower():
                    continue

                # 检查实际输出中的状态
                for actual_status in hierarchy[1:]:  # 跳过第一个（最佳状态）
                    actual_pattern = rf'\b{actual_status}\b'
                    if re.search(actual_pattern, device_output, re.IGNORECASE):
                        # 确认预期状态不存在
                        expected_pattern = rf'\b{expected_status}\b'
                        if not re.search(expected_pattern, device_output, re.IGNORECASE):
                            detail = (
                                f"状态降级。\n"
                                f"预期状态: {expected_status}\n"
                                f"实际状态: {actual_status}\n"
                                f"状态层次: {' → '.join(hierarchy)}"
                            )
                            return True, detail

        return False, None


class CountMismatchDetector(MismatchDetector):
    """数量不匹配检测器"""

    def __init__(self):
        super().__init__("CountMismatch", priority=30)

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match或description中包含数量描述，则可以处理"""
        text = str(test_intent.get('expect_match', [])) + test_intent.get('description', '')

        # 检查是否包含数量模式
        count_patterns = [
            r'\d+\s*个',
            r'\d+\s*neighbors?',
            r'\d+\s*peers?',
            r'\d+\s*routes?',
            r'count.*\d+',
            r'数量.*\d+',
        ]

        for pattern in count_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测数量不匹配

        示例：
        - 预期: 3个UP邻居
        - 实际: 只有2个
        - 判定: Bug（数量不一致）
        """
        # 合并所有文本
        text = str(test_intent.get('expect_match', [])) + test_intent.get('description', '')

        # 提取预期数量
        count_match = re.search(r'(\d+)\s*(?:个|neighbors?|peers?|routes?)', text, re.IGNORECASE)
        if not count_match:
            return False, None

        expected_count = int(count_match.group(1))

        # 提取关键词（用于计数）
        keyword_match = re.search(r'\d+\s*(\w+)', text)
        if not keyword_match:
            return False, None

        keyword = keyword_match.group(1)

        # 在设备输出中统计关键词出现次数
        actual_count = len(re.findall(rf'\b{keyword}\b', device_output, re.IGNORECASE))

        # 判断是否为明显不匹配
        # 规则：实际数量 < 预期数量的50%
        if actual_count < expected_count * 0.5:
            detail = (
                f"数量明显不匹配。\n"
                f"预期数量: {expected_count}\n"
                f"实际数量: {actual_count}\n"
                f"统计关键词: {keyword}"
            )
            return True, detail

        return False, None


class KeywordMissingDetector(MismatchDetector):
    """关键字缺失检测器"""

    def __init__(self):
        super().__init__("KeywordMissing", priority=25)

    def can_handle(self, test_intent: dict) -> bool:
        """总是可以处理（兜底检测器）"""
        return True

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测关键字缺失

        示例：
        - 预期: Tag: 100
        - 实际: 输出中完全没有Tag字段
        - 判定: Bug（关键字缺失）
        """
        expect_patterns = test_intent.get('expect_match', [])

        for pattern in expect_patterns:
            if not isinstance(pattern, str):
                continue

            # 提取关键字（非正则部分）
            keywords = re.findall(r'\b[a-zA-Z_]+\b', pattern)

            for keyword in keywords:
                # 跳过常见的非关键字
                if keyword.lower() in ['expect', 'match', 'display', 'verbose',
                                       'destination', 'source', 'should', 'shouldnot',
                                       'address', 'configuration', 'command']:
                    continue

                # 检查关键字是否在设备输出中完全不存在
                if keyword not in device_output and keyword.lower() not in device_output.lower():
                    # 但设备输出有足够的内容（说明命令执行了）
                    if len(device_output.strip()) > 100:
                        detail = (
                            f"关键字 '{keyword}' 在设备输出中完全缺失。\n"
                            f"预期模式: {pattern}\n"
                            f"设备输出长度: {len(device_output)} 字符"
                        )
                        return True, detail

        return False, None


class ProtocolKeywordDetector(MismatchDetector):
    """协议关键字错误检测器"""

    def __init__(self):
        super().__init__("ProtocolKeywordMismatch", priority=8)  # 高优先级
        self.protocol_keywords = {
            'OSPFv3': ['ospfv3', 'ipv6'],
            'OSPF': ['ospf', 'ipv4'],
            'ISIS': ['isis', 'net'],
            'BGP': ['bgp', 'as'],
            'RIP': ['rip'],
        }

    def can_handle(self, test_intent: dict) -> bool:
        """如果expect_match中包含协议关键字，则可以处理"""
        expect_patterns = test_intent.get('expect_match', [])
        text = ' '.join([p for p in expect_patterns if isinstance(p, str)])

        for protocol in self.protocol_keywords.keys():
            if protocol.lower() in text.lower():
                return True
        return False

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        检测协议关键字错误

        示例：
        - 预期: display ospfv3 peer
        - 实际: display ospf peer
        - 判定: Bug（协议版本错误）
        """
        expect_patterns = test_intent.get('expect_match', [])
        text = ' '.join([p for p in expect_patterns if isinstance(p, str)])

        for protocol, keywords in self.protocol_keywords.items():
            if protocol.lower() not in text.lower():
                continue

            # 检查设备输出中是否缺少协议关键字
            for keyword in keywords:
                if keyword.lower() not in device_output.lower():
                    # 检查是否出现了其他协议的关键字
                    for other_protocol, other_keywords in self.protocol_keywords.items():
                        if other_protocol == protocol:
                            continue
                        if any(kw.lower() in device_output.lower() for kw in other_keywords):
                            detail = (
                                f"协议关键字错误。\n"
                                f"预期协议: {protocol}\n"
                                f"预期关键字: {', '.join(keywords)}\n"
                                f"实际出现协议: {other_protocol}"
                            )
                            return True, detail

        return False, None


class VersionBugDetectionEngine:
    """版本Bug检测引擎"""

    def __init__(self):
        # 初始化所有检测器（按优先级排序）
        self.detectors = [
            StatusOppositeDetector(),        # 优先级5
            ProtocolKeywordDetector(),       # 优先级8
            IPAddressMismatchDetector(),     # 优先级10
            StatusDowngradeDetector(),       # 优先级15
            FieldValueMismatchDetector(),    # 优先级20
            KeywordMissingDetector(),        # 优先级25
            CountMismatchDetector(),         # 优先级30
        ]
        # 按优先级排序
        self.detectors.sort(key=lambda d: d.priority)

    def detect(self, test_intent: dict, device_output: str) -> tuple:
        """
        执行检测

        Returns:
            (是否疑似bug, 检测器名称, 详细信息)
        """
        for detector in self.detectors:
            # 检查该检测器是否能处理
            if not detector.can_handle(test_intent):
                continue

            # 执行检测
            is_bug, detail = detector.detect(test_intent, device_output)

            if is_bug:
                return True, detector.name, detail

        return False, None, None

    def add_detector(self, detector: MismatchDetector):
        """添加新的检测器（扩展点）"""
        self.detectors.append(detector)
        self.detectors.sort(key=lambda d: d.priority)


class PipelineYAMLToScriptProcessor:
    """流水线式YAML转脚本处理器"""

    # ✅ 新增：类级别的信号标志（防止多次注册）
    _signal_handler_registered = False

    def __init__(
        self,
        project_all: str,
        workspace_all: str,
        root_dir: str,
        user: str = "",
        yaml_rounds: int = DEFAULT_YAML_ROUNDS,
        enable_run_and_fix: bool = True,
        max_fix_rounds: int = DEFAULT_MAX_FIX_ROUNDS,
        version_path: str = "",
        keep_temp: bool = False,  # ⭐ 新增：是否保留临时目录
        # ⭐ 新增：语义裁判官参数
        enable_semantic_evaluator: bool = True,
        semantic_model: str = "anthropic/glm-5",
        semantic_confidence_threshold: float = 0.6,
        # ⭐ 新增：增量检查模式参数
        force: bool = False,
        check_only: bool = False,
        # ⭐ 新增：并发处理参数
        concurrency: int = 1,
        # ⭐ 新增：重复目录处理参数
        clean_duplicates: bool = False
    ):
        self.project_all = project_all
        self.workspace_all = workspace_all
        self.root_dir = root_dir
        self.user = user
        self.yaml_rounds = yaml_rounds
        self.enable_run_and_fix = enable_run_and_fix
        self.max_fix_rounds = max_fix_rounds
        self.version_path = version_path
        self.keep_temp = keep_temp  # ⭐ 新增：保存用户选择
        self.force = force  # ⭐ 新增：强制重新生成
        self.check_only = check_only  # ⭐ 新增：仅检查不生成
        self.concurrency = concurrency  # ⭐ 新增：并发数
        self.clean_duplicates = clean_duplicates  # ⭐ 新增：清理重复目录

        # ⭐ 新增：保存当前部署的 executor_ip，用于环境清理
        self.current_executor_ip = ""

        # ⭐ 新增：语义裁判官初始化
        self.enable_semantic_evaluator = enable_semantic_evaluator and SEMANTIC_EVALUATOR_AVAILABLE
        if self.enable_semantic_evaluator:
            self.semantic_evaluator = SemanticEvaluator(
                model=semantic_model,
                confidence_threshold=semantic_confidence_threshold,
                user=self.user,
                workspace=self.workspace_all
            )
        else:
            self.semantic_evaluator = None

        # ⭐ 新增：知识库管理器初始化
        self.enable_ke_manager = KE_MANAGER_AVAILABLE
        if self.enable_ke_manager:
            try:
                self.ke_manager = KnowledgeBaseManager()
                print("✅ 知识库管理器已启用")
            except Exception as e:
                print(f"⚠️  知识库管理器初始化失败: {e}")
                self.ke_manager = None
                self.enable_ke_manager = False
        else:
            self.ke_manager = None

        # 统计信息
        self.stats = {
            "total_test_cases": 0,
            "yaml_success": 0,
            "yaml_failed": 0,
            "script_success": 0,
            "script_failed": 0,
            "test_passed": 0,
            "test_failed": 0,
            "skipped": 0,
            "regenerated": 0,
            "conftest_failed": 0,  # ⭐ 新增：conftest.py验证失败计数
            # ⭐ 新增：配置清理错误计数
            "config_cleanup_errors": 0,  # 配置未清除错误次数
            # ⭐ 新增：语义评估相关统计字段
            "semantic_evaluations": 0,  # 语义评估次数
            "semantic_device_bugs": 0,  # 设备bug次数
            "semantic_script_errors": 0,  # 脚本错误次数
            "semantic_uncertain": 0,  # 不确定次数
        }

        # ⭐ 新增：测试用例详细信息列表
        self.test_case_details = []

        # 临时工作目录
        self.temp_work_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            ".temp_pipeline_work"
        )

        # ⭐ 新增：频率控制 - 上次skill调用时间
        self._last_skill_call_time = 0
        self._min_skill_interval = 3.0  # 最小间隔3秒
        self._skill_call_lock = threading.Lock()

        # ✅ 新增：注册清理函数（作为最后保障）
        # 注意：并发模式下不注册，避免信号处理器冲突
        if self.concurrency <= 1:
            atexit.register(self._atexit_cleanup)
            self._register_signal_handlers()
        else:
            print(f"⚠️  并发模式（concurrency={self.concurrency}）：信号处理器已禁用")

    # =====================================================================
    # 知识库检索辅助函数
    # =====================================================================

    def _extract_keywords_from_testcase(self, test_case: dict) -> List[str]:
        """
        从测试用例中提取关键词，用于KE库检索

        Args:
            test_case: 测试用例字典

        Returns:
            关键词列表
        """
        keywords = []

        # 从 description 提取
        description = test_case.get('description', '')
        if 'OSPFv3' in description or 'ospfv3' in description:
            keywords.append('ospfv3')
        elif 'OSPF' in description or 'ospf' in description:
            keywords.append('ospf')
        if 'BGP' in description or 'bgp' in description:
            keywords.append('bgp')
        if 'MAC' in description:
            keywords.append('mac')
        if 'ARP' in description or 'arp' in description:
            keywords.append('arp')

        # from_input 提取
        from_input = test_case.get('from_input', '')
        # 提取 "display xxx" 格式的命令
        import re
        display_cmds = re.findall(r'display\s+(\S+)', from_input, re.IGNORECASE)
        for cmd in display_cmds:
            if cmd not in keywords:
                keywords.append(f"display {cmd}")

        # 从 steps 提取
        steps = test_case.get('steps', [])
        for step in steps:
            action = step.get('action', '')
            # 提取 "display xxx" 格式的命令
            display_cmds = re.findall(r'display\s+(\S+)', action, re.IGNORECASE)
            for cmd in display_cmds:
                if cmd not in keywords:
                    keywords.append(f"display {cmd}")

        # 去重并限制数量
        keywords = list(set(keywords))[:5]  # 最多5个关键词

        return keywords

    def _add_ke_references_to_prompt(self, prompt: str, keywords: List[str]) -> str:
        """
        从 ke_manager 检索相关命令，添加到 prompt 中

        Args:
            prompt: 原始 prompt
            keywords: 关键词列表

        Returns:
            添加了 KE 参考的 prompt
        """
        if not self.enable_ke_manager or not keywords:
            return prompt

        ke_references = "\n## 📚 KE库检索结果（命令参考）\n\n"
        has_results = False

        for keyword in keywords:
            try:
                results = self.ke_manager.search('cmd_ke', keyword, use_local=True, use_backend=False)
                if results:
                    has_results = True
                    ke_references += f"### 关键词: {keyword}\n"
                    for i, result in enumerate(results[:3], 1):  # 取前3条
                        content = result.get('content', '')
                        source = result.get('source', 'unknown')
                        confidence = result.get('confidence', 0)
                        ke_references += f"{i}. [{source}] 置信度:{confidence:.2f} - {content}\n"
                    ke_references += "\n"
            except Exception as e:
                # 检索失败不影响主流程
                print(f"    ⚠️  KE检索失败 ({keyword}): {e}")
                continue

        # 将 KE 参考插入到 prompt 开头
        if has_results:
            # 替换 prompt 中的 "检索 cmd_ke" 指令
            prompt = prompt.replace(
                "3. 检索 cmd_ke 获取命令参考",
                "3. ✅ 已从 cmd_ke 检索到以下命令参考（见上方）"
            )
            prompt = ke_references + "\n" + prompt

        return prompt

    def _wait_for_file_stable(self, yaml_file: str, timeout: float = 5.0) -> bool:
        """等待文件稳定（大小不再变化）

        Args:
            yaml_file: YAML文件路径
            timeout: 超时时间（秒）

        Returns:
            True: 文件已稳定, False: 超时
        """
        import time

        if not os.path.exists(yaml_file):
            return False

        last_size = -1
        start_time = time.monotonic()
        stable_count = 0

        while time.monotonic() - start_time < timeout:
            try:
                current_size = os.path.getsize(yaml_file)

                if current_size == 0:
                    time.sleep(0.1)
                    continue

                # 如果文件大小在连续检查中相同，认为文件已稳定
                if current_size == last_size:
                    stable_count += 1
                    if stable_count >= 2:  # 连续2次大小相同，认为已稳定
                        time.sleep(0.5)  # 再等待0.5秒确保完全写入
                        return True
                else:
                    stable_count = 0
                    last_size = current_size

                time.sleep(0.3)
            except Exception as e:
                time.sleep(0.3)

        return False

    def _load_yaml_with_retry(self, yaml_file: str, max_retries: int = 5, retry_delay: float = 1.0) -> tuple:
        """带重试的YAML加载

        Args:
            yaml_file: YAML文件路径
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）

        Returns:
            (yaml_data, error_message)
        """
        import yaml
        import time

        last_error = None

        for attempt in range(max_retries):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    yaml_data = yaml.safe_load(f)

                if yaml_data is not None and isinstance(yaml_data, dict):
                    return yaml_data, None

                # 如果是None，可能是文件还在写入，等待后重试
                last_error = "yaml.safe_load()返回None（文件可能还在写入）"
                if attempt < max_retries - 1:
                    print(f"    ⏳ 第{attempt + 1}次读取返回None，等待{retry_delay}秒后重试...")
                    time.sleep(retry_delay)
                    continue

            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    print(f"    ⏳ 第{attempt + 1}次读取失败: {e}，等待{retry_delay}秒后重试...")
                    time.sleep(retry_delay)
                    continue

        return None, last_error

    def _validate_yaml_file(self, yaml_file: str) -> bool:
        """验证YAML文件语法是否正确

        Args:
            yaml_file: YAML文件路径

        Returns:
            True: 语法正确且内容有效, False: 语法错误或内容为空
        """
        try:
            import yaml

            # ⭐ 使用带重试的加载方法
            yaml_data, error = self._load_yaml_with_retry(yaml_file)

            if yaml_data is None:
                print(f"    ❌ YAML文件解析失败: {error}")
                print(f"    📄 文件: {yaml_file}")

                # 读取文件内容进行诊断
                try:
                    with open(yaml_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    print(f"    📋 文件内容预览（前300字符）：")
                    print(f"       {content[:300]}")
                except:
                    pass

                return False

            # ⭐ 新增：检查是否为字典
            if not isinstance(yaml_data, dict):
                print(f"    ❌ YAML文件根节点不是字典: {type(yaml_data).__name__}")
                return False

            return True
        except Exception as e:
            print(f"    ❌ YAML语法错误: {e}")
            print(f"    📄 文件: {yaml_file}")
            return False

    def _fix_yaml_syntax(self, yaml_file: str) -> bool:
        """尝试修复常见的YAML语法错误

        修复内容：
        1. "v  parameters:" -> "v2\n  parameters:"

        ⭐ 改进：只修复明确的错误模式，避免误伤正确的内容

        Args:
            yaml_file: YAML文件路径

        Returns:
            True: 已修复, False: 无需修复或修复失败
        """
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                content = f.read()

            original_content = content

            # ⭐ 改进：只修复明确的错误："v  parameters:"
            # 移除了过于宽泛的第2个修复规则，避免破坏正确的内容
            import re
            content = re.sub(r':v\s+parameters:', r':\n  parameters:', content)

            if content != original_content:
                # 备份原文件
                backup_file = yaml_file + ".backup"
                shutil.copy2(yaml_file, backup_file)

                # 写入修复后的内容
                with open(yaml_file, 'w', encoding='utf-8') as f:
                    f.write(content)

                print(f"    🔧 自动修复YAML语法错误")
                print(f"    📄 备份文件: {backup_file}")
                return True

            return False

        except Exception as e:
            print(f"    ⚠️  修复YAML失败: {e}")
            return False

    def _backoff_before_skill_call(self, skill_name: str = "skill"):
        """调用 skill 前退避，避免触发频率限制

        Args:
            skill_name: skill名称，用于日志输出
        """
        with self._skill_call_lock:
            now = time.monotonic()
            elapsed = now - self._last_skill_call_time

            if elapsed < self._min_skill_interval:
                wait_time = self._min_skill_interval - elapsed
                # 添加随机抖动，避免多个请求同时触发
                jitter = random.uniform(0.5, 1.5)
                total_wait = wait_time + jitter
                print(f"    ⏳ [{skill_name}] 退避 {total_wait:.1f}s 避免频率限制...")
                time.sleep(total_wait)

            self._last_skill_call_time = time.monotonic()

    async def process_all(self):
        """处理所有测试用例（流水线式）"""

        # 确定模式标题
        mode_title = "🚀 YAML驱动测试脚本生成器（流水线式处理）"
        if self.check_only:
            mode_title = "🔍 测试脚本完整性检查（仅检查模式）"
        elif self.force:
            mode_title = "🔄 YAML驱动测试脚本生成器（强制重新生成模式）"
        else:
            mode_title = "⚡ YAML驱动测试脚本生成器（增量模式）"

        print(f"\n{'='*80}")
        print(f"{mode_title}")
        print(f"{'='*80}")
        print(f"根目录: {self.root_dir}")
        print(f"用户模式: {self.user if self.user else '原地模式'}")
        print(f"YAML迭代轮次: {self.yaml_rounds}")
        print(f"运行并修复: {'启用' if self.enable_run_and_fix else '禁用'}")
        print(f"最大修复轮次: {self.max_fix_rounds}")

        # ⭐ 新增：显示增量模式状态
        if self.force:
            print(f"模式: 强制重新生成所有测试用例")
        elif self.check_only:
            print(f"模式: 仅检查不生成")
        else:
            print(f"模式: 增量生成（跳过已完整）")

        # ⭐ 新增：显示语义裁判官状态
        if self.enable_semantic_evaluator:
            print(f"语义裁判官: 启用")
        else:
            print(f"语义裁判官: 禁用（仅使用规则检测器）")

        if self.version_path:
            print(f"版本路径: {self.version_path}")
        print(f"{'='*80}\n")

        # 1. 扫描所有testCase.json文件
        testcase_files = self._scan_testcase_files()
        if not testcase_files:
            print("❌ 未找到任何testCase.json文件")
            return

        print(f"✅ 找到 {len(testcase_files)} 个testCase.json文件\n")

        # ⭐ 新增：检查并清理重复目录（如果启用）
        output_base_dir = self._get_output_base_dir()
        if self.clean_duplicates and os.path.exists(output_base_dir):
            print(f"🔍 检查并清理重复目录...")
            self._merge_duplicate_directories(output_base_dir)
            print()
        elif os.path.exists(output_base_dir):
            # 仅检测重复目录并给出警告
            duplicates = self._check_duplicate_directories(output_base_dir)
            if duplicates:
                print(f"⚠️  警告：发现 {len(duplicates)} 组重复目录（大小写不同）")
                print(f"   这可能导致测试用例分散在多个目录中")
                print(f"   建议：使用 --clean-duplicates 参数进行清理")
                print()
                for dup in duplicates[:3]:  # 只显示前3个
                    print(f"   示例：{dup['lower_name']}")
                    for v in dup['variants'][:3]:  # 只显示前3个变体
                        print(f"      - {v['name']}")
                if len(duplicates) > 3:
                    print(f"   ... 还有 {len(duplicates) - 3} 组")
                print()

        # ⭐ 新增：显示并发数
        if self.concurrency > 1:
            print(f"⚡ 并发处理模式（并发数: {self.concurrency}）\n")

        # 2. 处理每个testCase.json（支持并发）
        if self.concurrency > 1:
            # 并发处理
            import asyncio

            # 使用信号量控制并发数
            semaphore = asyncio.Semaphore(self.concurrency)

            async def process_with_limit(tc_file):
                async with semaphore:
                    return await self._process_single_testcase_file(tc_file)

            results = await asyncio.gather(
                *[process_with_limit(tc) for tc in testcase_files],
                return_exceptions=True
            )

            # 统计结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    print(f"❌ 处理 {testcase_files[i]} 失败: {result}")
                    import traceback
                    traceback.print_exception(type(result), result, result.__traceback__)
        else:
            # 顺序处理
            for tc_file_idx, testcase_file in enumerate(testcase_files, 1):
                print(f"\n{'='*80}")
                print(f"📁 处理测试用例文件: {tc_file_idx}/{len(testcase_files)}")
                print(f"📄 文件路径: {testcase_file}")
                print(f"{'='*80}\n")

                try:
                    await self.process_testcase_file(testcase_file)
                except Exception as e:
                    print(f"❌ 处理testCase.json失败: {e}")
                    import traceback
                    traceback.print_exc()
                    continue

        # 3. 清理临时目录（根据用户设置决定是否清理）
        failed_count = self.stats["yaml_failed"] + self.stats["script_failed"]

        if self.keep_temp:
            # ⭐ 用户明确要求保留临时目录
            print(f"\n📁 保留临时工作目录（--keep-temp）")
            print(f"📁 临时目录位置: {self.temp_work_dir}")
        elif failed_count > 0:
            # ⭐ 存在失败的测试用例，保留临时目录用于调试
            print(f"\n⚠️  存在 {failed_count} 个失败的测试用例，保留临时工作目录用于调试")
            print(f"📁 临时目录位置: {self.temp_work_dir}")
        elif os.path.exists(self.temp_work_dir):
            # ⭐ 所有测试用例都成功，且用户没有要求保留，则清理临时目录
            print(f"\n🧹 清理临时工作目录（所有测试用例成功，且未使用 --keep-temp）")
            print(f"💡 提示：使用 --keep-temp 参数可以保留临时目录用于调试")
            shutil.rmtree(self.temp_work_dir)

        # 4. 输出总结
        self._print_summary()

    def _scan_testcase_files(self) -> List[str]:
        """扫描所有testCase.json文件"""

        testcase_files = []

        # 转换为绝对路径
        abs_root_dir = os.path.abspath(self.root_dir)

        # 遍历所有子目录，查找testCase.json
        for root, dirs, files in os.walk(abs_root_dir):
            # 排除rounds目录、fix_round目录和临时目录
            if "rounds" in root or "fix_round" in root or ".temp" in root or "__pycache__" in root:
                continue

            # 查找testCase.json
            if "testCase.json" in files:
                testcase_files.append(os.path.join(root, "testCase.json"))

        return sorted(testcase_files)

    def _get_output_base_dir(self) -> str:
        """获取输出基础目录（修复路径计算问题）"""
        project_root = self.project_all
        workspace = os.path.join(self.project_all, self.workspace_all)
        if not os.path.exists(workspace):
            os.makedirs(workspace)
            print(f"📁 创建工作区: {workspace}")
        else:
            print(f"📁 工作区已存在: {workspace}")

        # 返回 workspace
        output_dir = workspace
        print(f"    📁 输出基础目录: {output_dir}")
        return output_dir

    async def _process_single_testcase_file(self, testcase_file: str):
        """处理单个testCase.json文件（用于并发处理）"""
        tc_file_idx = testcase_file  # 占位符
        print(f"\n{'='*80}")
        print(f"📁 处理测试用例文件: {os.path.basename(os.path.dirname(testcase_file))}")
        print(f"📄 文件路径: {testcase_file}")
        print(f"{'='*80}\n")

        try:
            await self.process_testcase_file(testcase_file)
        except Exception as e:
            print(f"❌ 处理testCase.json失败: {e}")
            import traceback
            traceback.print_exc()
            raise

    def _detect_module_level_structure(self, data: Dict) -> bool:
        """
        检测 testCase.json 是否为模块级结构

        Args:
            data: testCase.json 的数据

        Returns:
            True 如果是模块级结构（包含 test_background 和 test_cases）
        """
        return "test_background" in data and "test_cases" in data

    async def process_testcase_file(self, testcase_file: str):
        """处理单个testCase.json文件（支持模块级和TC级两种模式）"""

        # 读取testCase.json
        with open(testcase_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # ⭐ 检测是否为模块级结构
        is_module_level = self._detect_module_level_structure(data)

        if is_module_level:
            print(f"  ✅ 检测到模块级结构（共享 test_background）")
            await self._process_module_level(testcase_file, data)
        else:
            print(f"  ℹ️  检测到TC级结构（每个TC独立）")
            await self._process_tc_level(testcase_file, data)

    async def _process_module_level(self, testcase_file: str, data: Dict):
        """
        处理模块级 testCase.json

        结构：
        {
          "module_name": "...",
          "test_background": {...},
          "test_cases": [...]
        }
        """
        module_name = data.get("module_name", "unknown")
        test_background = data.get("test_background", {})
        test_cases = data.get("test_cases", [])

        if not test_cases:
            print(f"  ⚠️  testCase.json中没有测试用例")
            return

        print(f"  📋 模块: {module_name}")
        print(f"  📋 测试用例数: {len(test_cases)}")

        # 获取输出目录
        output_base_dir = self._get_output_base_dir()
        abs_root_dir = os.path.abspath(self.root_dir)
        testcase_dir = os.path.dirname(testcase_file)
        rel_path = os.path.relpath(testcase_dir, abs_root_dir)

        # 最终输出目录（模块级目录）
        final_output_dir = os.path.normpath(os.path.join(output_base_dir, rel_path))
        os.makedirs(final_output_dir, exist_ok=True)

        print(f"  📁 输出目录: {final_output_dir}")

        # ⭐ 步骤1: 检查模块级配置是否已存在且验证通过
        conftest_file = os.path.join(final_output_dir, "conftest.py")
        topo_file = os.path.join(final_output_dir, "default.topox")

        if not self.force and os.path.exists(conftest_file) and os.path.exists(topo_file):
            print(f"\n  🔄 步骤1: 检查模块级配置...")
            config_validated = self._check_module_config_validated_v2(final_output_dir)

            if config_validated:
                print(f"  ✅ 模块级配置已存在且验证通过，跳过生成")
            else:
                print(f"  ⚠️  模块级配置存在但未验证通过，重新生成...")
                # 重新生成 topox
                print(f"\n  🔄 步骤1.1: 生成 topox...")
                topo_file = await self._generate_topo_from_background(
                    test_background, final_output_dir, module_name
                )
                if topo_file and os.path.exists(topo_file):
                    print(f"  ✅ topox 生成成功")
                else:
                    print(f"  ⚠️  topox 生成失败")

                # 重新生成 conftest.py
                print(f"\n  🔄 步骤1.2: 生成 conftest.py...")
                conftest_file = await self._generate_conftest_from_background(
                    test_background, final_output_dir, module_name
                )
                if conftest_file and os.path.exists(conftest_file):
                    print(f"  ✅ conftest.py 生成成功")
                else:
                    print(f"  ⚠️  conftest.py 生成失败")

                # 验证模块级配置
                if self.enable_run_and_fix:
                    print(f"\n  🔄 步骤1.3: 验证模块级conftest.py和topox...")
                    conftest_valid = await self._validate_module_conftest(
                        final_output_dir,
                        topo_file
                    )
                else:
                    print(f"\n  ⏭️  步骤1.3: 跳过conftest.py验证（--disable-run-and-fix）")
                    conftest_valid = True  # 假设通过，继续处理

                if not conftest_valid:
                    print(f"  ❌ 模块级conftest.py验证失败，停止处理此模块")
                    self.stats["conftest_failed"] += 1
                    return

                print(f"  ✅ 模块级conftest.py验证通过")
        else:
            # 正常生成流程
            print(f"\n  🔄 步骤1: 生成 topox...")
            topo_file = await self._generate_topo_from_background(
                test_background, final_output_dir, module_name
            )
            if topo_file and os.path.exists(topo_file):
                print(f"  ✅ topox 生成成功")
            else:
                print(f"  ⚠️  topox 生成失败")

            print(f"\n  🔄 步骤2: 生成 conftest.py...")
            conftest_file = await self._generate_conftest_from_background(
                test_background, final_output_dir, module_name
            )
            if conftest_file and os.path.exists(conftest_file):
                print(f"  ✅ conftest.py 生成成功")
            else:
                print(f"  ⚠️  conftest.py 生成失败")

            # ⭐ 步骤3: 创建 __init__.py
            init_file = os.path.join(final_output_dir, "__init__.py")
            with open(init_file, 'w', encoding='utf-8') as f:
                f.write("")
            print(f"  ✅ __init__.py 创建成功")

            # ⭐ 新增：步骤3.5：验证模块级conftest.py和topox
            if self.enable_run_and_fix:
                print(f"\n  🔄 步骤3.5: 验证模块级conftest.py和topox...")
                conftest_valid = await self._validate_module_conftest(
                    final_output_dir,
                    topo_file
                )
            else:
                print(f"\n  ⏭️  步骤3.5: 跳过conftest.py验证（--disable-run-and-fix）")
                conftest_valid = True  # 假设通过，继续处理

            if not conftest_valid:
                print(f"  ❌ 模块级conftest.py验证失败，停止处理此模块")
                self.stats["conftest_failed"] += 1
                return

            print(f"  ✅ 模块级conftest.py验证通过")

        # ⭐ 步骤4: 为每个测试用例生成测试脚本
        print(f"\n  🔄 步骤3: 生成测试脚本...")
        for tc_idx, tc_data in enumerate(test_cases, 1):
            tc_id = tc_data.get("id", f"TC{tc_idx:03d}")
            tc_desc = tc_data.get("description", "")

            print(f"\n  {'='*60}")
            print(f"  🔄 处理测试用例: {tc_id} ({tc_idx}/{len(test_cases)})")
            print(f"  📄 描述: {tc_desc}")
            print(f"  {'='*60}\n")

            self.stats["total_test_cases"] += 1

            # ⭐ 创建用例独立子目录（如TC001, TC002）
            tc_output_dir = os.path.join(final_output_dir, tc_id)
            os.makedirs(tc_output_dir, exist_ok=True)

            # ⭐ 创建用例子目录的 __init__.py
            tc_init_file = os.path.join(tc_output_dir, "__init__.py")
            with open(tc_init_file, 'w', encoding='utf-8') as f:
                f.write("")

            # ⭐ 增量检查：检查脚本是否已运行通过
            if not self.force:
                tc_result = self._check_tc_passed(tc_output_dir)

                if tc_result['passed']:
                    print(f"  ⏭️  跳过 {tc_id}（已运行通过，第{tc_result['final_round']}轮）")
                    self.stats["skipped"] += 1
                    continue
                elif tc_result['has_result']:
                    print(f"  ⚠️  {tc_id} 上次运行失败（第{tc_result['final_round']}轮），清理并重新生成...")
                    # 清理旧的轮次目录
                    try:
                        shutil.rmtree(tc_output_dir)
                        os.makedirs(tc_output_dir, exist_ok=True)
                        # 重新创建 __init__.py
                        with open(tc_init_file, 'w', encoding='utf-8') as f:
                            f.write("")
                        print(f"  🧹 已清理旧的轮次目录")
                    except Exception as e:
                        print(f"  ⚠️  清理失败: {e}")
                    # 继续生成流程
                else:
                    # 没有运行结果，正常生成
                    pass

            try:
                # ⭐ 步骤4.1: 创建临时工作目录（包含模块级test_background）
                print(f"  🔄 步骤3.1: 创建临时工作目录...")
                temp_dir = self._create_temp_testcase_for_module_level(
                    tc_data,
                    test_background,
                    module_name
                )
                print(f"  📁 临时工作目录: {temp_dir}")

                # ⭐ 步骤4.2: 生成YAML（多轮迭代+审计）
                print(f"\n  🔄 步骤3.2: 生成YAML（多轮迭代+审计）...")
                yaml_file = await self.convert_to_yaml(temp_dir)

                if not yaml_file or not os.path.exists(yaml_file):
                    print(f"  ❌ YAML生成失败，跳过此测试用例")
                    self.stats["yaml_failed"] += 1
                    continue

                print(f"  ✅ YAML生成成功: {os.path.basename(yaml_file)}")
                self.stats["yaml_success"] += 1

                # ⭐ 新增：复制配置文件到 TC 子目录
                print(f"\n  📋 复制配置文件到 TC 子目录...")
                self._copy_config_files_to_tc_dir(temp_dir, tc_output_dir)

                # ⭐ 步骤4.3: 生成测试脚本（输出到用例子目录，使用模块级 topox 和 conftest.py）
                print(f"\n  🔄 步骤3.3: 生成测试脚本...")
                script_file = await self.call_script_generator_skill(
                    yaml_file,
                    tc_output_dir,  # ⭐ 输出到用例子目录（而不是模块级目录）
                    skip_topo_conftest=True,  # ⭐ 跳过topo和conftest生成（已有模块级的）
                    script_name=f"test_{tc_id.lower()}.py"
                )

                if script_file and os.path.exists(script_file):
                    print(f"  ✅ 测试脚本生成成功: {os.path.basename(script_file)}")

                    # ⭐ 新增：CheckCommand API 校验（非阻塞）
                    print(f"\n  🔍 校验 CheckCommand API 使用...")
                    self._validate_and_fix_checkcommand_api(script_file)

                    self.stats["script_success"] += 1

                    # ⭐ 步骤4.4: 运行并修复（如果启用）
                    # 注意：运行时使用模块级目录的conftest.py和topox，但轮次目录在用例子目录下
                    if self.enable_run_and_fix:
                        print(f"\n  🔄 步骤4: 运行并修复脚本...")
                        success = await self.run_and_fix_until_pass(
                            script_file,
                            final_output_dir,  # ⭐ 工作目录使用模块级目录（包含共享的conftest.py和topox）
                            topo_file,
                            tc_output_dir=tc_output_dir,  # ⭐ 轮次目录使用用例子目录
                            tc_id=tc_id,  # ⭐ 传递tc_id用于同步修复后的脚本
                            tc_dir=tc_output_dir,  # ⭐ TC子目录，用于查找配置文件
                            max_rounds=self.max_fix_rounds
                        )

                        if success:
                            print(f"\n  ✅ {tc_id} 运行通过！")
                            self.stats["test_passed"] += 1
                        else:
                            print(f"\n  ⚠️  {tc_id} 未能完全通过")
                            self.stats["test_failed"] += 1
                else:
                    print(f"  ❌ 测试脚本生成失败")
                    self.stats["script_failed"] += 1

            except Exception as e:
                print(f"  ❌ 处理 {tc_id} 时发生异常: {e}")
                import traceback
                traceback.print_exc()
                self.stats["script_failed"] += 1

        print(f"\n  ✅ 模块处理完成: {module_name}")

        # ⭐ 新增：复制所有测试脚本到根目录（方便查看和运行）
        print(f"\n  📋 复制测试脚本到根目录...")
        copied_count = 0
        skipped_count = 0
        for tc_data in test_cases:
            tc_id = tc_data.get("id", "")
            if not tc_id:
                continue

            # 源文件：TCxxx/test_tcxxx.py
            tc_script = os.path.join(final_output_dir, tc_id, f"test_{tc_id.lower()}.py")
            # 目标文件：根目录/test_tcxxx.py
            final_script = os.path.join(final_output_dir, f"test_{tc_id.lower()}.py")

            if os.path.exists(tc_script):
                try:
                    shutil.copy2(tc_script, final_script)
                    file_size = os.path.getsize(final_script)
                    print(f"  ✅ 复制: {tc_id}/test_{tc_id.lower()}.py -> 根目录 ({file_size} 字节)")
                    copied_count += 1
                except Exception as e:
                    print(f"  ⚠️  复制失败: {tc_id}/test_{tc_id.lower()}.py - {e}")
            else:
                print(f"  ⏭️  跳过: {tc_id}/test_{tc_id.lower()}.py (文件不存在)")
                skipped_count += 1

        print(f"  📊 复制完成: {copied_count} 个成功, {skipped_count} 个跳过")

        # ⭐ 新增：生成模块级 module_generation_summary.md 汇总报告
        print(f"\n  📊 生成模块级测试报告...")
        self._generate_module_level_report(final_output_dir, module_name, test_cases)

    def _copy_config_files_to_tc_dir(self, temp_dir: str, tc_output_dir: str) -> None:
        """
        将配置文件从临时目录复制到 TC 子目录

        Args:
            temp_dir: 临时工作目录（包含 test_case.yaml 和 testCase.json）
            tc_output_dir: TC 子目录（如 jiaoben_0520_ospfv3_2/TC004/）

        说明：
            - 只复制 test_case.yaml 和 testCase.json
            - conftest.py 和 default.topox 在模块级目录，共享给所有测试用例
            - 此方法在 YAML 生成成功后调用，确保 TC 目录和配置文件都已存在
        """
        files_to_copy = [
            'test_case.yaml',
            'testCase.json'
        ]

        for filename in files_to_copy:
            src_file = os.path.join(temp_dir, filename)
            dst_file = os.path.join(tc_output_dir, filename)

            if os.path.exists(src_file):
                try:
                    shutil.copy2(src_file, dst_file)
                    file_size = os.path.getsize(dst_file)
                    print(f"    ✅ 复制: {filename} ({file_size} bytes)")
                except Exception as e:
                    print(f"    ⚠️  复制失败: {filename} - {e}")
            else:
                print(f"    ⚠️  源文件不存在: {filename}")

    def _create_test_demo_file(self, file_path: str):
        """生成test_demo.py文件（用于验证conftest.py）

        Args:
            file_path: 目标文件路径

        说明：
        - 动态生成test_demo.py，不依赖外部文件
        - 内容与用户提供的test_demo.py完全一致
        - 确保所有人都能使用，不受工程路径限制
        """
        content = """# *-* encoding: utf-8 *-*

# 如下库必须导入，可根据需要导入其它库
import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

# 脚本对应用例的信息，case_no 必须与用例编号对应
module = ''
case_no = ''

# 脚本标识，每个标识必须使用 "pytest.mark." 声明，可选
pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestClass:
    '''
    测试标题：

    测试背景：

    测试目标：

    作者：AIGC Generated V3

    开发时间：

    修改记录：

    维护人：


AI_FingerPrint_UUID: 20260403-NJxklNlr
'''

    @classmethod
    def setup_class(cls):
        '''
        脚本初始配置
        '''
        pass

    @classmethod
    def teardown_class(cls):
        '''
        清除脚本初始配置
        '''
        pass

    def test_step_1(self):
        '''
        测试xxxx
        '''
        pass


"""

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

    async def _validate_module_conftest(
        self,
        work_dir: str,
        topo_file: str,
        max_validate_rounds: int = 8  # ⭐ 验证轮次独立，默认8轮，不计入max_fix_rounds
    ) -> bool:
        """验证模块级conftest.py和topox

        Args:
            work_dir: 模块级工作目录（包含conftest.py和topox）
            topo_file: 拓扑文件路径
            max_validate_rounds: 最大验证轮次（默认8轮，独立于测试脚本的max_fix_rounds）

        Returns:
            True（验证通过），False（验证失败）

        说明：
        - 使用test_demo.py（空脚本）验证conftest.py
        - test_demo.py是空运行的，任何错误都是conftest.py的错误
        - 验证失败时使用现有的script_fix skill修复conftest.py
        """
        # 1. 检查conftest.py是否存在
        conftest_path = os.path.join(work_dir, "conftest.py")
        if not os.path.exists(conftest_path):
            print(f"    ⚠️  conftest.py不存在，跳过验证")
            return True  # 不存在conftest.py，不需要验证

        # 2. ⭐ 动态生成test_demo.py（不依赖外部文件）
        test_demo_dst = os.path.join(work_dir, "test_demo.py")
        self._create_test_demo_file(test_demo_dst)
        print(f"    📄 生成test_demo.py到工作目录")

        # 3. ⭐ 在循环外部署环境（只部署一次，所有验证轮次复用）
        print(f"\n    🚀 部署测试环境（所有验证轮次将复用此环境）...")
        deploy_success = self._deploy_environment(topo_file)
        if not deploy_success:
            print(f"    ❌ 环境部署失败，无法验证conftest.py")
            return False

        print(f"    ✅ 环境部署成功，executor_ip: {self.current_executor_ip}")
        print(f"    💡 后续所有验证轮次将复用此环境\n")

        # ⭐ 新增：在验证开始前，检查并解除遗留的只读权限
        # 理由：上次运行可能遗留了只读权限问题，导致后续操作失败
        conftest_path = os.path.join(work_dir, "conftest.py")
        if os.path.exists(conftest_path):
            try:
                stat_info = os.stat(conftest_path)
                file_mode = stat_info.st_mode
                is_readonly = not (file_mode & 0o200)  # 检查写权限

                if is_readonly:
                    print(f"    🔓 检测到 conftest.py 是只读的（遗留问题），解除只读...")
                    os.chmod(conftest_path, 0o644)
                    print(f"    ✅ 已解除 conftest.py 的只读权限\n")
            except Exception as e:
                print(f"    ⚠️  检查/解除只读权限失败: {e}\n")

        # ⭐ 改进：清理旧的 conftest_validate 轮次目录（不备份，直接删除）
        # 理由：每次验证都是独立的，旧轮次没有保留价值，直接删除即可
        conftest_validate_base = os.path.join(work_dir, "conftest_validate")
        if os.path.exists(conftest_validate_base):
            try:
                shutil.rmtree(conftest_validate_base)
                print(f"    🗑️  已清理旧的 conftest_validate 目录")

                # 创建新的 conftest_validate 目录
                os.makedirs(conftest_validate_base, exist_ok=True)
                print(f"    📁 创建新的 conftest_validate 目录，开始验证\n")
            except Exception as e:
                print(f"    ⚠️  清理旧轮次目录失败: {e}")
                # 如果清理失败，确保目录存在
                os.makedirs(conftest_validate_base, exist_ok=True)
                print(f"    💡 继续使用现有的 conftest_validate 目录\n")
        else:
            os.makedirs(conftest_validate_base, exist_ok=True)

        try:
            # 4. 验证循环（最多max_validate_rounds轮）
            for round_num in range(1, max_validate_rounds + 1):
                print(f"\n    🎯 第 {round_num}/{max_validate_rounds} 轮验证conftest.py...")

                # ⭐ 新增：创建轮次目录（与脚本运行修复流程保持一致）
                conftest_validate_base = os.path.join(work_dir, "conftest_validate")
                os.makedirs(conftest_validate_base, exist_ok=True)
                round_dir = os.path.join(conftest_validate_base, str(round_num - 1))
                os.makedirs(round_dir, exist_ok=True)
                print(f"      📁 创建轮次目录: conftest_validate/{round_num - 1}/")

                # ⭐ 新增：复制必要文件到round_dir（与脚本运行修复流程保持一致）
                required_files = ['test_demo.py', 'conftest.py', 'default.topox']
                for file_name in required_files:
                    src_file = os.path.join(work_dir, file_name)
                    dst_file = os.path.join(round_dir, file_name)
                    if os.path.exists(src_file) and not os.path.exists(dst_file):
                        shutil.copy2(src_file, dst_file)
                        file_size = os.path.getsize(dst_file)
                        print(f"      📋 复制必要文件到round_dir: {file_name} ({file_size} 字节)")

                # ⭐ 新增：每轮验证前回滚配置（与脚本运行修复流程保持一致）
                print(f"      🧹 验证前回滚配置...")
                rollback_success = self._rollback_config(self.current_executor_ip)
                if not rollback_success:
                    print(f"      ⚠️  回滚失败，但继续验证")

                # 4.1 运行test_demo.py验证conftest.py
                print(f"      📤 运行test_demo.py...")

                # 运行test_demo.py
                try:
                    result = self._run_script_with_executor(
                        test_demo_dst,
                        work_dir,        # ⭐ 仍然是work_dir（因为test_demo.py在work_dir）
                        self.current_executor_ip,
                        round_dir        # ⭐ 改为round_dir（日志保存在round_dir）
                    )

                    # 检查结果
                    # ⭐ 修改：使用 _is_test_passed 方法统一判断逻辑（与脚本运行修复流程保持一致）
                    if self._is_test_passed(result):
                        print(f"      ✅ test_demo.py运行成功")

                        # ⭐ 修复：检查实际的测试结果（参考_is_test_passed的逻辑）
                        data = result.get("data", {})
                        inner_data = data.get("data", {})
                        return_info_str = inner_data.get("return_info", "")

                        test_actually_passed = True  # 默认认为通过
                        if return_info_str and isinstance(return_info_str, str):
                            try:
                                return_info = json.loads(return_info_str)
                                top_result = return_info.get("Result", "")

                                if top_result == "FAIL":
                                    test_actually_passed = False
                                    print(f"      ❌ test_demo.py实际运行失败（Result: FAIL）")
                                elif top_result == "PASS":
                                    test_actually_passed = True
                                    print(f"      ✅ test_demo.py实际运行成功（Result: PASS）")

                                    # ⭐ 新增：检查 return_info 和 output.log 中是否有 RuntimeError
                                    # （因为 pytest 使用 --ignoreconftesterror true，setup 错误不会反映在 Result 中）

                                    # 1. 检查 return_info 字符串中是否有 RuntimeError
                                    if "RuntimeError" in return_info_str:
                                        test_actually_passed = False
                                        print(f"      ❌ 检测到 RuntimeError（setup 失败）")
                                        print(f"      💡 pytest 使用 --ignoreconftesterror true，setup 错误不会反映在 Result 中")

                                    # 2. 检查 output.log 中是否有错误（RuntimeError、AttributeError、CheckCommand 失败、pytest ERROR）
                                    output_log_path = os.path.join(round_dir, "output_log", "output.log")
                                    if os.path.exists(output_log_path):
                                        try:
                                            with open(output_log_path, 'r', encoding='utf-8', errors='ignore') as f:
                                                log_content = f.read()

                                            # ⭐ 新增：检查各种异常和错误
                                            error_patterns = [
                                                ("RuntimeError", "RuntimeError"),
                                                ("AttributeError", "AttributeError"),
                                                ("expect校验失败", "CheckCommand 失败"),
                                            ]

                                            detected_errors = []
                                            for pattern, error_type in error_patterns:
                                                if pattern in log_content:
                                                    if error_type not in detected_errors:
                                                        detected_errors.append(error_type)

                                            # ⭐ 新增：检查 CheckCommand.*失败（使用正则表达式）
                                            if re.search(r"CheckCommand.*失败", log_content, re.IGNORECASE):
                                                if "CheckCommand 失败" not in detected_errors:
                                                    detected_errors.append("CheckCommand 失败")

                                            # ⭐ 新增：检查字符串匹配采集失败
                                            if "字符串匹配采集失败" in log_content:
                                                if "CheckCommand 失败" not in detected_errors:
                                                    detected_errors.append("CheckCommand 失败")

                                            # ⭐ 新增：检查 pytest ERROR（teardown 阶段的错误）
                                            if "ERROR at teardown" in log_content:
                                                if "pytest ERROR" not in detected_errors:
                                                    detected_errors.append("pytest ERROR")

                                            if detected_errors:
                                                test_actually_passed = False
                                                error_list = "、".join(detected_errors)
                                                print(f"      ❌ output.log 中检测到错误: {error_list}")
                                        except Exception as e:
                                            print(f"      ⚠️  读取 output.log 检查错误失败: {e}")
                            except (json.JSONDecodeError, TypeError):
                                # 解析失败，使用fallback逻辑
                                pass

                        # ⭐ 只有测试实际通过时，才检查配置下发错误
                        if test_actually_passed:
                            # 分析配置下发错误
                            print(f"\n      🔍 分析配置下发错误...")
                            output_log_path = os.path.join(round_dir, "output_log", "output.log")

                            if os.path.exists(output_log_path):
                                try:
                                    deployment_errors = extract_deployment_errors(output_log_path)

                                    if deployment_errors.get("has_critical_errors"):
                                        # 有严重错误，标记验证失败
                                        print(f"      ❌ {deployment_errors['summary']}")

                                        # 显示错误详情
                                        for error in deployment_errors.get("errors", []):
                                            # 修正：使用正确的字段路径
                                            error_cmd = error.get('overrun_command') or \
                                                       error.get('evidence', {}).get('command', 'unknown')
                                            print(f"         - {error['error_category']}: {error_cmd}")

                                        # 读取conftest.py内容用于修复
                                        with open(conftest_path, 'r', encoding='utf-8') as f:
                                            conftest_content = f.read()

                                        # 构建修复提示词
                                        fix_prompt = self._build_deployment_error_fix_prompt(
                                            deployment_errors.get("errors", []),
                                            conftest_content
                                        )

                                        # 尝试修复
                                        print(f"\n      🔧 尝试自动修复配置错误...")
                                        fix_success = await self._fix_deployment_errors(
                                            fix_prompt,
                                            work_dir,
                                            conftest_path
                                        )

                                        if fix_success:
                                            print(f"      ✅ 配置错误修复成功，重新验证...")
                                            # 回滚配置
                                            rollback_success = self._rollback_config(self.current_executor_ip)
                                            if not rollback_success:
                                                print(f"      ⚠️  回滚失败，但继续验证")
                                            # 继续下一轮验证
                                            continue
                                        else:
                                            print(f"      ❌ 配置错误修复失败")
                                            # 继续尝试下一轮验证
                                            continue
                                    else:
                                        print(f"      ✅ {deployment_errors['summary']}")
                                except Exception as e:
                                    print(f"      ⚠️  配置错误分析失败: {str(e)}")
                                    import traceback
                                    traceback.print_exc()
                                    # 分析失败但不影响验证结果，继续通过
                            else:
                                print(f"      ⚠️  output.log不存在，跳过配置错误分析")

                            # ⭐ 配置未清除检查：扫描pytestlog.json中的Custom_check
                            config_cleanup_result = self._check_config_cleanup(round_dir)
                            if config_cleanup_result:
                                cleanup_error_msg = self._format_config_cleanup_error(config_cleanup_result)
                                print(f"      ❌ conftest配置未清除！")
                                print(cleanup_error_msg)
                                # 标记验证失败，由外层循环触发重试
                                print(f"      ⚠️  请在conftest.teardown()中补充缺失的undo/恢复命令")
                                # 不return True，让外层循环继续
                                # 读取conftest内容用于修复
                                try:
                                    with open(conftest_path, 'r', encoding='utf-8') as f:
                                        conftest_content = f.read()
                                    fix_prompt = (
                                        f"conftest.py的teardown函数中配置未完全清除，以下设备存在配置残留/缺失：\n"
                                        f"{config_cleanup_result}\n"
                                        f"请分析conftest.py的teardown函数，补充缺失的undo/恢复命令。\n"
                                        f"当前conftest.py内容：\n{conftest_content}\n"
                                    )
                                    fix_success = await self._fix_deployment_errors(
                                        fix_prompt,
                                        work_dir,
                                        conftest_path
                                    )
                                    if fix_success:
                                        print(f"      ✅ 配置清理修复成功，重新验证...")
                                        rollback_success = self._rollback_config(self.current_executor_ip)
                                        continue
                                    else:
                                        print(f"      ❌ 配置清理修复失败，继续下一轮")
                                        continue
                                except Exception as e:
                                    print(f"      ⚠️  配置清理修复异常: {e}")
                                    continue

                            print(f"      ✅ conftest.py验证通过")
                            return True
                        else:
                            # ⭐ 检测到 RuntimeError 或 CheckCommand 失败，进入修复流程
                            print(f"      ❌ conftest.py验证失败：test_demo.py运行失败")
                            print(f"      💡 提示：请检查conftest.py中的CheckCommand或配置命令是否正确")

                            # ⭐ 步骤1: 修复前回滚配置（确保环境干净）
                            print(f"\n      🧹 修复前回滚配置...")
                            rollback_before_fix = self._rollback_config(self.current_executor_ip)
                            if not rollback_before_fix:
                                print(f"      ⚠️  回滚失败，但继续尝试修复")

                            # ⭐ 步骤2: 构建错误摘要
                            error_summary = "检测到以下错误：\n\n"
                            error_summary += "1. RuntimeError 或 CheckCommand 失败（在 setup 阶段）\n"
                            error_summary += "2. 可能原因：conftest.py 中的配置命令不正确\n\n"
                            error_summary += "请检查：\n"
                            error_summary += "- CheckCommand 的 expect 参数是否正确\n"
                            error_summary += "- 配置命令的参数是否正确\n"
                            error_summary += "- 是否有命令视图错误或语法错误"

                            # ⭐ 步骤3: 调用 script_fix 修复 conftest.py
                            print(f"\n      🔧 尝试修复 conftest.py...")
                            fix_success = await self._call_script_fix_skill(
                                "conftest.py",  # ← 目标文件是 conftest.py
                                error_summary,
                                work_dir,
                                round_dir  # ← 包含必要文件，script_fix 能找到
                            )

                            # ⭐ 步骤4: 修复后回滚配置（确保下一次运行是干净的环境）
                            print(f"\n      🧹 修复后回滚配置...")
                            rollback_after_fix = self._rollback_config(self.current_executor_ip)
                            if not rollback_after_fix:
                                print(f"      ⚠️  回滚失败，但继续验证")

                            # ⭐ 步骤5: 判断修复结果，继续下一轮验证
                            if fix_success:
                                print(f"      ✅ conftest.py修复成功，继续验证...")
                            else:
                                print(f"      ❌ conftest.py修复失败，继续尝试...")

                            # ⭐ 继续下一轮验证（不管修复成功还是失败）
                            continue
                    else:
                        print(f"      ❌ test_demo.py运行失败")

                        # 提取错误信息
                        error_summary = result.get("error", "未知错误")
                        print(f"      📄 错误信息: {error_summary[:200]}")

                        # ⭐ 新增：无论成功失败，都分析配置下发错误
                        print(f"\n      🔍 分析配置下发错误...")
                        output_log_path = os.path.join(round_dir, "output_log", "output.log")

                        deployment_errors = None
                        if os.path.exists(output_log_path):
                            try:
                                deployment_errors = extract_deployment_errors(output_log_path)

                                if deployment_errors.get("has_critical_errors"):
                                    # 有严重错误，优先处理配置错误
                                    print(f"      ❌ {deployment_errors['summary']}")

                                    # 显示错误详情
                                    for error in deployment_errors.get("errors", []):
                                        error_cmd = error.get('overrun_command') or \
                                                   error.get('evidence', {}).get('command', 'unknown')
                                        print(f"         - {error['error_category']}: {error_cmd}")

                                    # 读取conftest.py内容用于修复
                                    with open(conftest_path, 'r', encoding='utf-8') as f:
                                        conftest_content = f.read()

                                    # 构建修复提示词
                                    fix_prompt = self._build_deployment_error_fix_prompt(
                                        deployment_errors.get("errors", []),
                                        conftest_content
                                    )

                                    # 尝试修复
                                    print(f"\n      🔧 尝试自动修复配置错误...")
                                    fix_success = await self._fix_deployment_errors(
                                        fix_prompt,
                                        work_dir,
                                        conftest_path
                                    )

                                    if fix_success:
                                        print(f"      ✅ 配置错误修复成功，重新验证...")
                                        # 回滚配置
                                        rollback_success = self._rollback_config(self.current_executor_ip)
                                        if not rollback_success:
                                            print(f"      ⚠️  回滚失败，但继续验证")
                                        # 继续下一轮验证
                                        continue
                                    else:
                                        print(f"      ❌ 配置错误修复失败")
                                        # 继续处理其他错误
                                else:
                                    print(f"      ✅ {deployment_errors['summary']}")
                            except Exception as e:
                                print(f"      ⚠️  配置错误分析失败: {str(e)}")
                                import traceback
                                traceback.print_exc()
                        else:
                            print(f"      ⚠️  output.log不存在，跳过配置错误分析")

                        # ⭐ 如果没有配置错误或配置错误修复失败，处理其他错误
                        if not deployment_errors or not deployment_errors.get("has_critical_errors"):
                            print(f"      🔧 检测到conftest.py其他错误，尝试修复...")

                            # ⭐ 不再创建validate_dir，直接使用round_dir
                            # round_dir已经在步骤1中创建了

                            # ⭐ 使用现有的script_fix skill修复conftest.py
                            fix_success = await self._call_script_fix_skill(
                                "conftest.py",  # ⭐ 目标文件是conftest.py
                                error_summary,
                                work_dir,
                                round_dir  # ⭐ 改为round_dir（包含必要文件，script_fix能找到）
                            )

                        if not fix_success:
                            print(f"      ❌ conftest.py修复失败")
                            continue

                        print(f"      ✅ conftest.py修复成功，继续验证...")

                        # 回滚配置（为下一轮验证准备干净环境）
                        print(f"      🧹 回滚配置...")
                        rollback_success = self._rollback_config(self.current_executor_ip)
                        if not rollback_success:
                            print(f"      ⚠️  回滚失败，但继续验证")

                        # ⭐ 修复：添加continue语句，确保继续下一轮验证
                        continue

                except Exception as e:
                    print(f"      ❌ 验证过程异常: {e}")
                    import traceback
                    traceback.print_exc()
                    continue

        finally:
            # 清理环境
            if self.current_executor_ip:
                await self._cleanup_environment_with_retry()

        print(f"\n    ❌ 已达到最大验证轮次 {max_validate_rounds}")
        return False

    def _build_deployment_error_fix_prompt(self, errors: list, conftest_content: str) -> str:
        """构建配置错误修复提示词

        Args:
            errors: 错误列表
            conftest_content: conftest.py 内容

        Returns:
            修复提示词
        """
        prompt = f"""
# 配置下发错误修复请求

## 检测到的错误

共发现 {len(errors)} 个配置下发错误：

"""
        for i, error in enumerate(errors, 1):
            # 修正：使用正确的字段路径
            error_type = error.get('error_type', error.get('error_category', 'UNKNOWN'))
            device = error.get('device', 'UNKNOWN')

            # 获取 evidence
            evidence = error.get('evidence', {})
            command = evidence.get('command', 'unknown')
            prompt_line = evidence.get('prompt_line', 'N/A')
            context = evidence.get('context', 'N/A')

            # 获取 fix_suggestion
            fix_suggestion = error.get('fix_suggestion', {})
            description = fix_suggestion.get('description', 'N/A')
            code_example = fix_suggestion.get('code_example', 'N/A')

            prompt += f"""
### 错误 {i}: {error_type}

**设备**: {device}

**错误信息**:
```
{prompt_line}
```

**相关命令**: `{command}`

**上下文**:
```
{context[:500]}...
```

**修复建议**: {description}

**代码示例**:
```python
{code_example}
```

---

"""

        prompt += f"""
## 当前 conftest.py 内容

```python
{conftest_content}
```

## 修复要求

1. 根据上述错误信息，修复 conftest.py 中的配置命令
2. 确保每个需要确认的命令后都有适当的确认输入（如 `y`）
3. 避免使用设备视为注释的字符（如 `#`）作为命令分隔符
4. 确保命令在正确的视图下执行

请修复 conftest.py。
"""

        return prompt

    async def _fix_deployment_errors(
        self,
        fix_prompt: str,
        work_dir: str,
        conftest_path: str
    ) -> bool:
        """修复配置下发错误

        Args:
            fix_prompt: 修复提示词
            work_dir: 工作目录
            conftest_path: conftest.py 路径

        Returns:
            修复是否成功
        """
        import tempfile
        import subprocess

        try:
            # ⭐ 新增：方案 0 - 尝试简单的自动修复（针对 MISSING_CONFIRMATION）
            auto_fix_success = self._auto_fix_simple_errors(conftest_path)
            if auto_fix_success:
                print(f"      ✅ 自动修复成功")
                return True

            # 方案 1: 尝试使用现有的 script_fix skill
            if hasattr(self, '_call_script_fix_skill'):
                # 创建验证目录
                validate_dir = os.path.join(work_dir, ".conftest_validate")
                os.makedirs(validate_dir, exist_ok=True)

                fix_success = await self._call_script_fix_skill(
                    "conftest.py",
                    fix_prompt,
                    work_dir,
                    validate_dir
                )

                if fix_success:
                    return True

            # 方案 2: 使用 subprocess 调用 script_fix CLI
            # 创建临时文件保存修复提示词
            with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
                f.write(fix_prompt)
                prompt_file = f.name

            try:
                # 调用 script_fix CLI
                result = subprocess.run(
                    ['python', '-m', 'claude_agent_sdk.cli', 'script_fix',
                     '--fix-prompt-file', prompt_file,
                     '--target-file', conftest_path],
                    capture_output=True,
                    text=True,
                    timeout=300,
                    cwd=work_dir
                )

                if result.returncode == 0:
                    print(f"      ✅ script_fix CLI 执行成功")
                    return True
                else:
                    print(f"      ⚠️  script_fix CLI 执行失败: {result.stderr[:200]}")
                    return False

            finally:
                # 清理临时文件
                try:
                    os.unlink(prompt_file)
                except:
                    pass

        except subprocess.TimeoutExpired:
            print(f"      ❌ script_fix 执行超时")
            return False
        except Exception as e:
            print(f"      ❌ 调用 script_fix 失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    def _auto_fix_simple_errors(self, conftest_path: str) -> bool:
        """自动修复简单的配置错误

        Args:
            conftest_path: conftest.py 文件路径

        Returns:
            是否成功修复
        """
        import re

        try:
            # 读取 conftest.py
            with open(conftest_path, 'r', encoding='utf-8') as f:
                content = f.read()

            original_content = content
            modified = False

            # ⭐ 简单修复规则1：如果某行包含 [Y/N] 提示，且下一行不是 y/yes，则在下一行插入 y
            lines = content.split('\n')
            new_lines = []

            i = 0
            while i < len(lines):
                line = lines[i]
                new_lines.append(line)

                # 检查是否包含设备输出中的 [Y/N] 提示
                if '[Y/N]' in line and ('实际信息' in line or 'CLI' in line):
                    # 检查下一行是否已经有 y 或 yes
                    if i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        # 如果下一行不是 y/yes，添加一行 y
                        if not re.match(r'^[yY](?:es)?$', next_line):
                            # 检查是否需要添加（避免重复添加）
                            # 只在实际的命令行之后添加
                            if i > 0 and lines[i-1].strip() and not lines[i-1].strip().startswith('#'):
                                new_lines.append('y')
                                modified = True
                                print(f"      🔧 自动修复: 在第 {i+1} 行后添加 'y'")

                i += 1

            if modified:
                # 写回文件
                new_content = '\n'.join(new_lines)
                with open(conftest_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                return True
            else:
                return False

        except Exception as e:
            print(f"      ⚠️  自动修复失败: {e}")
            return False

    async def _process_tc_level(self, testcase_file: str, data: Dict):
        """
        处理TC级 testCase.json（原有逻辑，兼容旧格式）

        结构：
        {
          "test_cases": [
            {
              "id": "TC001",
              "test_background": {...},
              "steps": [...]
            }
          ]
        }
        """
        test_cases = data.get("test_cases", [])
        if not test_cases:
            print(f"  ⚠️  testCase.json中没有测试用例")
            return

        print(f"  📋 包含 {len(test_cases)} 个测试用例\n")

        # 获取输出基础目录
        output_base_dir = self._get_output_base_dir()

        # 计算相对路径（保持原有的目录结构）
        abs_root_dir = os.path.abspath(self.root_dir)
        testcase_dir = os.path.dirname(testcase_file)
        rel_path = os.path.relpath(testcase_dir, abs_root_dir)

        # 最终输出目录
        final_output_dir = os.path.normpath(os.path.join(output_base_dir, rel_path))
        os.makedirs(final_output_dir, exist_ok=True)

        # 逐个处理每个测试用例（TC001, TC002, ...）
        for tc_idx, tc_data in enumerate(test_cases, 1):
            tc_id = tc_data.get("id", f"TC{tc_idx:03d}")
            tc_desc = tc_data.get("description", "")

            print(f"\n{'='*80}")
            print(f"🔄 处理测试用例: {tc_id} ({tc_idx}/{len(test_cases)})")
            print(f"📄 描述: {tc_desc}")
            print(f"{'='*80}\n")

            self.stats["total_test_cases"] += 1

            # ⭐ 新增：增量检查（检查是否已完整）
            tc_output_dir = os.path.join(final_output_dir, tc_id)

            if not self.force and os.path.exists(tc_output_dir):
                status = self._check_tc_completeness(tc_output_dir)

                if status['complete']:
                    # 已完整，跳过
                    print(f"  ⏭️  跳过 {tc_id}（已完整）")
                    self.stats["skipped"] += 1

                    # 仅检查模式：继续下一个
                    if self.check_only:
                        continue
                    else:
                        # 增量模式：跳过已完整的
                        continue
                else:
                    # 不完整，需要重新生成
                    print(f"  ⚠️  文件不完整，需要重新生成")
                    self._print_tc_status(tc_output_dir, status)
                    print(f"  🧹 清理旧目录...")
                    shutil.rmtree(tc_output_dir)
                    self.stats["regenerated"] += 1

            # 仅检查模式：检查是否存在且完整
            if self.check_only:
                if not os.path.exists(tc_output_dir):
                    print(f"  ❌ {tc_id} 不存在")
                    self.stats["yaml_failed"] += 1
                    # ⭐ 新增：记录测试用例详情
                    self._record_test_case_detail(
                        folder_path=rel_path,
                        tc_id=tc_id,
                        tc_data=tc_data,
                        yaml_status='failed',
                        script_status='not_run',
                        test_status='not_run',
                        failure_info={'error_type': 'not_found', 'error_message': '测试用例目录不存在'}
                    )
                else:
                    status = self._check_tc_completeness(tc_output_dir)
                    if status['complete']:
                        print(f"  ✅ {tc_id} 完整")
                        self.stats["yaml_success"] += 1
                        # ⭐ 新增：记录测试用例详情（已完整的测试用例）
                        self._record_test_case_detail(
                            folder_path=rel_path,
                            tc_id=tc_id,
                            tc_data=tc_data,
                            yaml_status='success',
                            script_status='success',
                            test_status='passed' if status.get('test_passed') else 'not_run'
                        )
                    else:
                        print(f"  ❌ {tc_id} 不完整")
                        self.stats["yaml_failed"] += 1
                        # ⭐ 新增：记录测试用例详情
                        self._record_test_case_detail(
                            folder_path=rel_path,
                            tc_id=tc_id,
                            tc_data=tc_data,
                            yaml_status='failed',
                            script_status='not_run',
                            test_status='not_run',
                            failure_info={'error_type': 'incomplete', 'error_message': '测试用例不完整'}
                        )
                continue

            try:
                # 步骤1: 提取单个测试用例 → 创建临时目录
                temp_dir = self._create_temp_testcase(testcase_file, tc_data)
                print(f"  📁 临时工作目录: {temp_dir}")

                # 步骤2: 生成YAML（只处理这一个测试用例）
                print(f"\n  🔄 步骤1: 生成YAML")
                yaml_file = await self.convert_to_yaml(temp_dir)

                if not yaml_file or not os.path.exists(yaml_file):
                    print(f"  ❌ YAML生成失败，跳过此测试用例")
                    self.stats["yaml_failed"] += 1
                    # ⭐ 新增：记录测试用例详情
                    self._record_test_case_detail(
                        folder_path=rel_path,
                        tc_id=tc_id,
                        tc_data=tc_data,
                        yaml_status='failed',
                        script_status='not_run',
                        test_status='not_run',
                        failure_info={'error_type': 'yaml_generation', 'error_message': 'YAML文件未生成'}
                    )
                    continue

                # ⭐ 方案B：预校验YAML的协议一致性
                print(f"\n  🔍 预校验YAML协议一致性...")
                yaml_valid, yaml_errors = self._pre_validate_yaml_protocol(yaml_file)

                if not yaml_valid:
                    print(f"  ❌ YAML协议一致性校验失败：")
                    for error in yaml_errors:
                        print(f"     {error}")
                    print(f"  ⚠️  请修复testCase.json或testCase.md后重试")
                    print(f"  📄 YAML文件: {yaml_file}")
                    self.stats["yaml_failed"] += 1
                    # ⭐ 新增：记录测试用例详情
                    self._record_test_case_detail(
                        folder_path=rel_path,
                        tc_id=tc_id,
                        tc_data=tc_data,
                        yaml_status='failed',
                        script_status='not_run',
                        test_status='not_run',
                        failure_info={'error_type': 'yaml_protocol', 'error_message': 'YAML协议一致性校验失败', 'error_details': '\n'.join(yaml_errors)}
                    )
                    continue

                print(f"  ✅ YAML协议一致性校验通过")
                print(f"  ✅ YAML生成成功: {os.path.basename(yaml_file)}")
                self.stats["yaml_success"] += 1

                # ⭐ 新增：生成testCase.md
                print(f"\n  📝 生成testCase.md")
                testcase_md = os.path.join(temp_dir, "testCase.md")
                self._generate_testcase_md(tc_data, testcase_md, yaml_file)

                # 步骤3: 生成topox
                print(f"\n  🔄 步骤2: 生成网络拓扑")
                await self.call_topo_generator_skill(yaml_file, temp_dir)
                topo_file = os.path.join(temp_dir, "default.topox")
                if os.path.exists(topo_file):
                    print(f"  ✅ 拓扑文件生成成功: default.topox")
                else:
                    print(f"  ⚠️  拓扑文件未生成")

                # 步骤4: 生成conftest.py
                print(f"\n  🔄 步骤3: 生成conftest.py")
                await self.call_conftest_generator_skill(yaml_file, temp_dir)
                conftest_file = os.path.join(temp_dir, "conftest.py")
                if os.path.exists(conftest_file):
                    print(f"  ✅ conftest.py生成成功")
                else:
                    print(f"  ⚠️  conftest.py未生成")

                # 步骤5: 生成测试脚本
                print(f"\n  🔄 步骤4: 生成测试脚本")
                script_file = await self.call_script_generator_skill(yaml_file, temp_dir)

                if script_file and os.path.exists(script_file):
                    print(f"  ✅ 测试脚本生成成功: {os.path.basename(script_file)}")

                    # ⭐ 新增：CheckCommand API 校验（非阻塞）
                    print(f"\n  🔍 校验 CheckCommand API 使用...")
                    self._validate_and_fix_checkcommand_api(script_file)

                    # ⭐ 方案C：校验生成代码与YAML的一致性
                    print(f"\n  🔍 校验生成代码与YAML的一致性...")
                    code_valid, code_errors = self._validate_generated_code_consistency(
                        yaml_file,
                        script_file,
                        conftest_file if os.path.exists(conftest_file) else None
                    )

                    if not code_valid:
                        print(f"  ❌ 生成代码一致性校验失败：")
                        for error in code_errors:
                            print(f"     {error}")
                        print(f"  ⚠️  这可能是skill理解YAML时出现了偏差")
                        print(f"  💡 建议：检查YAML的metadata中是否明确声明了协议版本")
                        # 不停止流程，继续运行（修复阶段可能会修复）
                    else:
                        print(f"  ✅ 生成代码一致性校验通过")

                    self.stats["script_success"] += 1
                else:
                    print(f"  ❌ 测试脚本生成失败")
                    print(f"  📁 临时目录: {temp_dir}")
                    print(f"  📄 查看日志: cat {temp_dir}/stream_test_script_response_log.json")
                    print(f"  📄 查看YAML: cat {temp_dir}/test_case.yaml")
                    self.stats["script_failed"] += 1
                    # ⭐ 新增：记录测试用例详情
                    self._record_test_case_detail(
                        folder_path=rel_path,
                        tc_id=tc_id,
                        tc_data=tc_data,
                        yaml_status='success',
                        script_status='failed',
                        test_status='not_run',
                        failure_info={'error_type': 'script_generation', 'error_message': '测试脚本生成失败'}
                    )
                    continue

                # 步骤6: 运行并修复（必须！）
                if self.enable_run_and_fix:
                    print(f"\n  🔄 步骤5: 运行并修复脚本（最多{self.max_fix_rounds}轮）")

                    # ⭐ 新增：创建临时列表来记录轮次历史
                    rounds_history = []

                    success = await self.run_and_fix_until_pass(
                        script_file,
                        temp_dir,
                        topo_file,
                        max_rounds=self.max_fix_rounds,
                        rounds_history=rounds_history,  # ⭐ 传递轮次历史记录
                        tc_id=tc_id,  # ⭐ 传递tc_id用于同步修复后的脚本
                        tc_output_dir=None  # ⭐ TC级处理，tc_output_dir为None
                    )

                    if success:
                        print(f"\n  ✅ {tc_id} 运行通过！")
                        self.stats["test_passed"] += 1
                        # ⭐ 新增：记录测试用例详情（通过）
                        self._record_test_case_detail(
                            folder_path=rel_path,
                            tc_id=tc_id,
                            tc_data=tc_data,
                            yaml_status='success',
                            script_status='success',
                            test_status='passed',
                            total_rounds=len(rounds_history),
                            final_round_dir=str(len(rounds_history) - 1) if rounds_history else None,
                            rounds_history=rounds_history
                        )
                    else:
                        print(f"\n  ⚠️  {tc_id} 未能完全通过")
                        self.stats["test_failed"] += 1

                        # ⭐ 新增：构建失败信息
                        last_round_info = {}
                        if rounds_history:
                            # 找到最后一个失败的轮次
                            for round_info in reversed(rounds_history):
                                if round_info['status'] == 'failed':
                                    last_round_info = round_info
                                    break

                        failure_info = {
                            'error_type': last_round_info.get('error_type', 'test_failed'),
                            'error_message': last_round_info.get('error', '测试未能完全通过'),
                        }
                        if last_round_info.get('error_details'):
                            failure_info['error_details'] = last_round_info['error_details']

                        self._record_test_case_detail(
                            folder_path=rel_path,
                            tc_id=tc_id,
                            tc_data=tc_data,
                            yaml_status='success',
                            script_status='success',
                            test_status='failed',
                            total_rounds=len(rounds_history),
                            failure_info=failure_info,
                            rounds_history=rounds_history
                        )
                else:
                    print(f"\n  ⏭️  跳过运行和修复")
                    # ⭐ 新增：记录测试用例详情（未运行）
                    self._record_test_case_detail(
                        folder_path=rel_path,
                        tc_id=tc_id,
                        tc_data=tc_data,
                        yaml_status='success',
                        script_status='success',
                        test_status='not_run'
                    )

                # 步骤7: 移动到最终输出目录
                print(f"\n  📦 移动到最终输出目录")
                self._move_to_final_output(temp_dir, final_output_dir, tc_id)
                print(f"  ✅ 已保存到: {final_output_dir}")

            except Exception as e:
                print(f"\n  ❌ {tc_id} 处理失败: {e}")
                import traceback
                traceback.print_exc()
                self.stats["yaml_failed"] += 1
                continue

    # =====================================================================
    # ⭐ 新增：移动文件到最终输出目录
    # =====================================================================

    def _move_to_final_output(self, temp_dir: str, final_output_dir: str, tc_id: str) -> None:
        """
        将临时工作目录的关键文件复制到最终输出目录

        Args:
            temp_dir: 临时工作目录（.temp_pipeline_work/TCxxx_YYYYMMDD_XXXXXX）
            final_output_dir: 最终输出目录的父目录
            tc_id: 测试用例ID（如: TC008）

        注意：
            - 最终目录为 final_output_dir/tc_id
            - 复制而非移动，保留临时目录用于调试
            - 只复制关键文件，忽略轮次目录和日志
        """
        # 构建最终目录路径
        final_tc_dir = os.path.join(final_output_dir, tc_id)
        os.makedirs(final_tc_dir, exist_ok=True)

        # 定义需要复制的文件（按优先级排序）
        files_to_copy = {
            'must': [
                'test_case.yaml',    # 语义评估器的核心数据源
                'testCase.json',     # 原始需求
            ],
            'important': [
                'test_case_0.py',    # 测试脚本（注意：可能是test_tcxxx.py）
                'conftest.py',       # 测试配置
                'default.topox',     # 拓扑配置
            ],
            'optional': [
                'testCase.md',       # 测试用例文档
            ]
        }

        # 复制文件
        copied_files = []
        missing_files = []

        for priority, files in files_to_copy.items():
            for filename in files:
                src_file = os.path.join(temp_dir, filename)

                # 特殊处理：test_case_0.py 可能重命名为 test_tcxxx.py
                if filename == 'test_case_0.py':
                    # 查找实际的脚本文件
                    import glob
                    script_files = glob.glob(os.path.join(temp_dir, "test_*.py"))
                    if script_files:
                        # 使用找到的第一个脚本文件
                        src_file = script_files[0]
                        filename = os.path.basename(src_file)

                if os.path.exists(src_file):
                    dst_file = os.path.join(final_tc_dir, filename)
                    try:
                        shutil.copy2(src_file, dst_file)
                        file_size = os.path.getsize(dst_file)
                        copied_files.append(filename)
                        print(f"  ✅ 复制: {filename} ({file_size} bytes)")
                    except Exception as e:
                        print(f"  ⚠️  复制失败: {filename} - {e}")
                else:
                    missing_files.append(filename)
                    print(f"  ⚠️  文件不存在: {filename}")

        # 复制 __init__.py
        init_file = os.path.join(temp_dir, "__init__.py")
        if os.path.exists(init_file):
            shutil.copy2(init_file, os.path.join(final_tc_dir, "__init__.py"))
            print(f"  ✅ 复制: __init__.py")

        # 总结
        print(f"  📊 复制统计: {len(copied_files)} 个文件成功，{len(missing_files)} 个文件缺失")

        if missing_files:
            print(f"  ⚠️  缺失文件: {', '.join(missing_files)}")

    # =====================================================================
    # ⭐ 结束：移动文件到最终输出目录
    # =====================================================================

    def _create_temp_testcase(self, original_file: str, tc_data: Dict) -> str:
        """提取单个测试用例，创建临时testCase.json"""

        tc_id = tc_data.get("id", "UNKNOWN")

        # 生成唯一的临时目录名，避免并发冲突
        # 使用格式: {tc_id}_{timestamp}_{random}
        import time
        import random
        import string

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        unique_tc_id = f"{tc_id}_{timestamp}_{random_suffix}"

        # 创建临时工作目录
        temp_dir = os.path.join(self.temp_work_dir, unique_tc_id)
        os.makedirs(temp_dir, exist_ok=True)

        # ⭐ 新增：创建空的 __init__.py 使目录成为Python包
        # 这对于支持相对导入 "from .conftest import ..." 是必需的
        init_file = os.path.join(temp_dir, "__init__.py")
        with open(init_file, 'w', encoding='utf-8') as f:
            # 创建空文件（只有换行符）
            f.write('\n')

        # 创建只包含该测试用例的testCase.json
        single_tc = {
            "test_cases": [tc_data]
        }

        temp_testcase_file = os.path.join(temp_dir, "testCase.json")
        with open(temp_testcase_file, "w", encoding='utf-8') as f:
            json.dump(single_tc, f, ensure_ascii=False, indent=2)

        # 复制testCase.md（如果存在）
        original_md = os.path.splitext(original_file)[0] + ".md"
        if os.path.exists(original_md):
            shutil.copy(original_md, os.path.join(temp_dir, "testCase.md"))

        return temp_dir

    def _create_temp_testcase_for_module_level(
        self,
        tc_data: Dict,
        test_background: Dict,
        module_name: str
    ) -> str:
        """
        为模块级模式创建临时TC目录（包含模块级test_background）

        Args:
            tc_data: 单个测试用例数据
            test_background: 模块级test_background
            module_name: 模块名称

        Returns:
            临时工作目录路径
        """
        tc_id = tc_data.get("id", "UNKNOWN")

        # 生成唯一的临时目录名
        import time
        import random
        import string

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        unique_tc_id = f"{tc_id}_{timestamp}_{random_suffix}"

        # 创建临时工作目录
        temp_dir = os.path.join(self.temp_work_dir, unique_tc_id)
        os.makedirs(temp_dir, exist_ok=True)

        # 创建 __init__.py
        init_file = os.path.join(temp_dir, "__init__.py")
        with open(init_file, 'w', encoding='utf-8') as f:
            f.write('\n')

        # ⭐ 创建包含模块级test_background的testCase.json（过滤掉fix_round_notes等非核心字段）
        tc_data_filtered = {k: v for k, v in tc_data.items() if k not in ['fix_round_notes', 'fix_notes']}

        single_tc = {
            "module_name": module_name,
            "test_background": test_background,  # ⭐ 模块级test_background
            "test_cases": [tc_data_filtered]
        }

        temp_testcase_file = os.path.join(temp_dir, "testCase.json")
        with open(temp_testcase_file, 'w', encoding='utf-8') as f:
            json.dump(single_tc, f, ensure_ascii=False, indent=2)

        return temp_dir

    def _generate_module_level_report(
        self,
        output_dir: str,
        module_name: str,
        test_cases: List[Dict]
    ):
        """
        生成模块级 generation_summary.md 报告

        Args:
            output_dir: 模块输出目录
            module_name: 模块名称
            test_cases: 测试用例列表
        """
        from datetime import datetime

        # ⭐ 修改：生成 module_generation_summary.md（避免与总体报告冲突）
        report_file = os.path.join(output_dir, "module_generation_summary.md")

        # ⭐ 修改：收集每个测试用例的运行结果（遍历每个测试用例目录）
        tc_results = {}
        for tc in test_cases:
            tc_id = tc.get("id", "")
            tc_results[tc_id] = {
                "description": tc.get("description", ""),
                "status": "not_run",
                "total_rounds": 0,
                "final_round": None,
                "pass_time": None,
                "execution_time": None,
                "failure_reason": None,
                "rounds_info": []
            }

        # ⭐ 修改：扫描每个测试用例的轮次目录
        for tc in test_cases:
            tc_id = tc.get("id", "")
            if not tc_id:
                continue

            tc_dir = os.path.join(output_dir, tc_id)
            if not os.path.exists(tc_dir):
                continue

            # 查找所有轮次目录（0, 1, 2, ...）
            round_dirs = []
            for i in range(100):  # 最多100轮
                round_dir = os.path.join(tc_dir, str(i))
                if os.path.exists(round_dir) and os.path.isdir(round_dir):
                    round_dirs.append(round_dir)
                else:
                    break

            if not round_dirs:
                continue

            tc_results[tc_id]["total_rounds"] = len(round_dirs)
            tc_results[tc_id]["final_round"] = len(round_dirs) - 1

            # ⭐ 新增：检查是否为设备Bug（优先检查，因为这是语义裁判的最终判定）
            semantic_bug_file = os.path.join(tc_dir, "SEMANTIC_BUG_WARNING.md")
            if os.path.exists(semantic_bug_file):
                tc_results[tc_id]["status"] = "device_bug"

            # 检查最后一轮的结果（仅在非设备Bug时检查）
            final_round_dir = round_dirs[-1]
            result_json = os.path.join(final_round_dir, "result.json")
            run_result_md = os.path.join(final_round_dir, "run_result.md")

            # 读取 result.json（设备Bug也可能有此文件，用于提取执行时间）
            if os.path.exists(result_json):
                try:
                    with open(result_json, 'r', encoding='utf-8') as f:
                        result_data = json.load(f)

                    # ⭐ 修改：仅更新非设备Bug的状态（使用与 _is_test_passed 相同的判断逻辑）
                    if tc_results[tc_id]["status"] != "device_bug":
                        # ✅ 修复：使用完整的判断逻辑（与 _is_test_passed 方法保持一致）

                        # 1. 检查 HTTP 请求是否成功
                        if not result_data.get("success"):
                            tc_results[tc_id]["status"] = "failed"
                            tc_results[tc_id]["failure_reason"] = "HTTP请求失败"
                        else:
                            # 2. 检查测试执行状态
                            data = result_data.get("data", {})
                            if data.get("status") == "error":
                                tc_results[tc_id]["status"] = "failed"
                                tc_results[tc_id]["failure_reason"] = "测试执行状态为error"
                            else:
                                # 3. ⭐ 关键修复：检查 return_info.Result（测试结果）
                                inner_data = data.get("data", {})
                                return_info_str = inner_data.get("return_info", "")

                                is_test_passed = False
                                if return_info_str and isinstance(return_info_str, str):
                                    try:
                                        return_info = json.loads(return_info_str)
                                        top_result = return_info.get("Result", "")

                                        # 只检查顶层结果，避免匹配到重试历史中的 FAIL
                                        if top_result == "FAIL":
                                            is_test_passed = False
                                        elif top_result == "PASS":
                                            is_test_passed = True
                                        else:
                                            # Result 字段不存在或为空，保守判定为失败
                                            is_test_passed = False
                                    except (json.JSONDecodeError, TypeError) as e:
                                        # 解析失败，保守判定为失败
                                        is_test_passed = False

                                # 4. 根据完整检查结果设置状态
                                if is_test_passed:
                                    # ⭐ 配置未清除检查：扫描pytestlog.json中的Custom_check
                                    config_cleanup_result = self._check_config_cleanup(final_round_dir)
                                    if config_cleanup_result:
                                        cleanup_error_msg = self._format_config_cleanup_error(config_cleanup_result)
                                        tc_results[tc_id]["status"] = "failed"
                                        tc_results[tc_id]["failure_reason"] = f"配置未清除:\n{cleanup_error_msg}"
                                    else:
                                        tc_results[tc_id]["status"] = "passed"
                                else:
                                    tc_results[tc_id]["status"] = "failed"
                                    tc_results[tc_id]["failure_reason"] = "测试结果为FAIL或无法解析"

                    # 提取执行时间（设备Bug也需要）
                    data = result_data.get("data", {})
                    if isinstance(data, dict):
                        time_info = data.get("time")
                        if time_info and isinstance(time_info, (int, float)):
                            tc_results[tc_id]["execution_time"] = f"{time_info:.1f}秒"

                except Exception as e:
                    # ⭐ 修改：仅更新非设备Bug的状态
                    if tc_results[tc_id]["status"] != "device_bug":
                        tc_results[tc_id]["status"] = "unknown"
                        tc_results[tc_id]["failure_reason"] = f"读取result.json失败: {str(e)}"

            # 读取 run_result.md 提取通过时间
            if os.path.exists(run_result_md):
                try:
                    with open(run_result_md, 'r', encoding='utf-8') as f:
                        content = f.read()
                    # 提取生成时间
                    for line in content.split('\n'):
                        if '生成时间' in line or 'Pass Time' in line:
                            # 提取时间部分
                            parts = line.split(':')
                            if len(parts) >= 3:
                                tc_results[tc_id]["pass_time"] = ':'.join(parts[1:]).strip()
                                break

                    # ⭐ 修改：仅在状态未知时才从 run_result.md 提取状态（避免覆盖 result.json 的正确判断）
                    if tc_results[tc_id]["status"] != "device_bug" and tc_results[tc_id]["status"] == "unknown":
                        # 检查是否通过（仅作为 fallback）
                        if '✅ PASS' in content or '**测试结果**: ✅ PASS' in content:
                            tc_results[tc_id]["status"] = "passed"
                        elif '❌ FAIL' in content or '**测试结果**: ❌ FAIL' in content:
                            tc_results[tc_id]["status"] = "failed"
                except Exception as e:
                    pass

        # 生成 Markdown 报告
        md_content = f"""# {module_name} - 测试脚本生成报告

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**测试用例数量**: {len(test_cases)}

---

## 总体统计

"""

        # 统计各状态数量
        total_count = len(test_cases)
        passed_count = sum(1 for r in tc_results.values() if r["status"] == "passed")
        failed_count = sum(1 for r in tc_results.values() if r["status"] == "failed")
        device_bug_count = sum(1 for r in tc_results.values() if r["status"] == "device_bug")
        not_run_count = sum(1 for r in tc_results.values() if r["status"] == "not_run")
        unknown_count = sum(1 for r in tc_results.values() if r["status"] == "unknown")

        # 写入统计信息
        md_content += f"- **总测试用例**: {total_count}\n"
        md_content += f"- **脚本生成成功**: {total_count - not_run_count}\n"
        md_content += f"- **脚本运行成功**: {passed_count}\n"
        md_content += f"- **脚本运行失败**: {failed_count}\n"
        md_content += f"- **设备Bug**: {device_bug_count}\n"
        md_content += f"- **未运行**: {not_run_count}\n"
        md_content += f"- **状态未知**: {unknown_count}\n"
        if total_count > 0:
            md_content += f"- **通过率**: {passed_count / total_count * 100:.1f}%\n"

        md_content += "\n---\n\n"

        # 按状态分组
        passed_cases = []
        failed_cases = []
        device_bug_cases = []
        not_run_cases = []
        unknown_cases = []

        for tc_id, result in tc_results.items():
            description = result["description"]
            if result["status"] == "passed":
                passed_cases.append((tc_id, result))
            elif result["status"] == "failed":
                failed_cases.append((tc_id, result))
            elif result["status"] == "device_bug":
                device_bug_cases.append((tc_id, result))
            elif result["status"] == "not_run":
                not_run_cases.append((tc_id, result))
            else:
                unknown_cases.append((tc_id, result))

        # 添加通过的测试用例
        if passed_cases:
            md_content += "## ✅ 通过的测试用例\n\n"
            md_content += f"**通过数量**: {len(passed_cases)}\n\n"
            for idx, (tc_id, result) in enumerate(passed_cases, 1):
                md_content += f"### {idx}. {tc_id} - {result['description']}\n\n"
                md_content += "**状态**: ✅ 通过\n\n"
                if result['total_rounds'] > 0:
                    md_content += f"**修复轮次**: {result['total_rounds']}轮\n\n"
                if result['pass_time']:
                    md_content += f"**通过时间**: {result['pass_time']}\n\n"
                if result['execution_time']:
                    md_content += f"**执行时间**: {result['execution_time']}\n\n"
                md_content += f"**最终脚本**: test_{tc_id.lower()}.py\n\n"
                md_content += "---\n\n"

        # 添加失败的测试用例
        if failed_cases:
            md_content += "## ❌ 失败的测试用例\n\n"
            md_content += f"**失败数量**: {len(failed_cases)}\n\n"
            for idx, (tc_id, result) in enumerate(failed_cases, 1):
                md_content += f"### {idx}. {tc_id} - {result['description']}\n\n"
                md_content += "**状态**: ❌ 失败\n\n"
                if result['total_rounds'] > 0:
                    md_content += f"**修复轮次**: {result['total_rounds']}轮 (达到上限)\n\n"
                if result['failure_reason']:
                    md_content += f"**失败原因**: {result['failure_reason']}\n\n"
                md_content += f"**最终脚本**: test_{tc_id.lower()}.py (最后一次尝试)\n\n"
                md_content += "---\n\n"

        # ⭐ 新增：添加设备Bug的测试用例
        if device_bug_cases:
            md_content += "## ⚠️ 设备Bug\n\n"
            md_content += f"**数量**: {len(device_bug_cases)}\n\n"
            for idx, (tc_id, result) in enumerate(device_bug_cases, 1):
                md_content += f"### {idx}. {tc_id} - {result['description']}\n\n"
                md_content += "**状态**: ⚠️ 设备Bug\n\n"
                md_content += "**说明**: 语义裁判判定为设备Bug，建议人工介入\n\n"
                if result['total_rounds'] > 0:
                    md_content += f"**修复轮次**: {result['total_rounds']}轮\n\n"
                if result['execution_time']:
                    md_content += f"**执行时间**: {result['execution_time']}\n\n"
                md_content += f"**最终脚本**: test_{tc_id.lower()}.py\n\n"
                md_content += f"**详细报告**: {tc_id}/SEMANTIC_BUG_WARNING.md\n\n"
                md_content += "---\n\n"

        # 添加未运行的测试用例
        if not_run_cases:
            md_content += "## ⏭️ 未运行的测试用例\n\n"
            md_content += f"**未运行数量**: {len(not_run_cases)}\n\n"
            for idx, (tc_id, result) in enumerate(not_run_cases, 1):
                md_content += f"{idx}. **{tc_id}**: {result['description']}\n\n"

        # 添加状态未知的测试用例
        if unknown_cases:
            md_content += "## ⚠️ 状态未知的测试用例\n\n"
            md_content += f"**未知数量**: {len(unknown_cases)}\n\n"
            for idx, (tc_id, result) in enumerate(unknown_cases, 1):
                md_content += f"{idx}. **{tc_id}**: {result['description']}\n\n"
                if result['failure_reason']:
                    md_content += f"   **原因**: {result['failure_reason']}\n\n"

        # 添加目录结构说明
        md_content += "---\n\n"
        md_content += "## 目录结构说明\n\n"
        md_content += "```\n"
        md_content += "模块目录/\n"
        md_content += f"├── generation_summary.md          ← 本报告\n"
        md_content += "├── conftest.py                    ← 模块级配置\n"
        md_content += "├── default.topox                  ← 模块级拓扑\n"
        md_content += "├── test_tc001.py                  ← TC001的脚本（已复制到根目录）\n"
        md_content += "├── test_tc002.py                  ← TC002的脚本（已复制到根目录）\n"
        md_content += "├── TC001/                         ← TC001用例子目录\n"
        md_content += "│   ├── 0/                         ← 第1轮\n"
        md_content += "│   │   ├── test_case_0.py\n"
        md_content += "│   │   ├── result.json\n"
        md_content += "│   │   └── run_result.md\n"
        md_content += "│   ├── 1/                         ← 第2轮（修复）\n"
        md_content += "│   └── 2/                         ← 第3轮（通过）\n"
        md_content += "└── TC002/                         ← TC002用例子目录\n"
        md_content += "    ├── 0/\n"
        md_content += "    └── 1/\n"
        md_content += "```\n"

        # 保存报告
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(md_content)

        print(f"  ✅ 模块级 module_generation_summary.md 已生成: {report_file}")

    # ========================================================================
    # YAML多轮审计相关方法
    # ========================================================================

    async def _audit_yaml_quality(
        self,
        yaml_file: str,
        work_dir: str,
        round_num: int
    ) -> dict:
        """
        审计YAML质量

        Args:
            yaml_file: YAML文件路径
            work_dir: 工作目录
            round_num: 当前轮次

        Returns:
            审计结果字典
        """
        # 读取YAML文件
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                yaml_data = yaml.safe_load(f)
        except Exception as e:
            return {
                "round": round_num,
                "quality_score": 0.0,
                "issues": [f"无法解析YAML: {e}"],
                "suggestions": [],
                "feedback": f"YAML解析失败: {e}"
            }

        issues = []
        suggestions = []

        # ⭐ 审计点1: 检查 tasks 结构
        tasks = yaml_data.get('tasks', [])
        if not tasks:
            issues.append("缺少 tasks 字段")
            suggestions.append("补充测试任务列表")
        else:
            for idx, task in enumerate(tasks):
                # 检查 verify
                verifies = task.get('verify', [])
                if not verifies:
                    issues.append(f"任务 {idx+1} 缺少 verify 字段")
                    suggestions.append(f"为任务 {idx+1} 添加验证点")
                else:
                    for v_idx, verify in enumerate(verifies):
                        # 检查 cmd
                        if not verify.get('cmd'):
                            issues.append(f"任务 {idx+1} 验证点 {v_idx+1} 缺少 cmd 字段")
                            suggestions.append(f"补充完整的命令，如: display isis peer")

                        # 检查 expect_match
                        if not verify.get('expect_match'):
                            issues.append(f"任务 {idx+1} 验证点 {v_idx+1} 缺少 expect_match")
                            suggestions.append(f"添加期望匹配的模式")

        # ⭐ 审计点2: 检查设备一致性
        topox_file = os.path.join(work_dir, "default.topox")
        if os.path.exists(topox_file):
            topox_devices = self._extract_devices_from_topox(topox_file)
            yaml_devices = self._extract_devices_from_yaml(yaml_data)

            for device in yaml_devices:
                if device not in topox_devices and topox_devices:
                    issues.append(f"YAML中引用的设备 {device} 在topox中不存在")
                    suggestions.append(f"使用topox中定义的设备: {', '.join(topox_devices)}")

        # ⭐ 审计点3: 检查命令完整性
        all_cmds_complete = True
        for task in tasks:
            for verify in task.get('verify', []):
                cmd = verify.get('cmd', '')
                if not cmd or len(cmd) < 5:
                    all_cmds_complete = False
                    break

        if not all_cmds_complete:
            issues.append("部分命令过短或不完整")
            suggestions.append("确保命令完整，如: display isis peer")

        # ⭐ 审计点4: 检查测试意图清晰度
        intent_clear = True
        for task in tasks:
            description = task.get('description', '')
            if len(description) < 10:
                intent_clear = False
                break

        if not intent_clear:
            issues.append("部分任务描述过短，测试意图不清晰")
            suggestions.append("补充详细的任务描述")

        # 计算质量分数
        quality_score = max(0.0, 1.0 - len(issues) * 0.15)

        # 构造反馈
        feedback = f"""# 第 {round_num} 轮审计反馈

## 质量评分
{quality_score:.2f} / 1.00

## 发现的问题 ({len(issues)}个)
"""
        for i, issue in enumerate(issues, 1):
            feedback += f"{i}. {issue}\n"

        feedback += f"\n## 改进建议\n"
        for i, suggestion in enumerate(suggestions, 1):
            feedback += f"{i}. {suggestion}\n"

        return {
            "round": round_num,
            "quality_score": quality_score,
            "issues": issues,
            "suggestions": suggestions,
            "feedback": feedback
        }

    def _generate_improvement_feedback(self, audit_result: dict, round_num: int) -> str:
        """生成改进建议"""
        feedback = f"""# 第 {round_num} 轮改进建议

请根据以下反馈改进YAML文件：

## 质量评分
当前: {audit_result['quality_score']:.2f}

## 需要修复的问题
"""
        for issue in audit_result['issues']:
            feedback += f"- {issue}\n"

        feedback += "\n## 具体建议\n"
        for suggestion in audit_result['suggestions']:
            feedback += f"- {suggestion}\n"

        return feedback

    def _generate_yaml_audit_report(
        self,
        yaml_audit_dir: str,
        audit_log: list,
        best_round: int,
        best_quality: float
    ):
        """生成YAML审计报告"""
        report_file = os.path.join(yaml_audit_dir, "yaml_audit_report.md")

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# YAML生成审计报告\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"总迭代轮次: {len(audit_log)}\n")
            f.write(f"最佳版本: 第{best_round}轮\n")
            f.write(f"最佳质量分数: {best_quality:.2f}\n\n")

            f.write("---\n\n")

            for audit in audit_log:
                f.write(f"## 第{audit['round']}轮\n\n")
                f.write(f"**质量评分**: {audit['quality_score']:.2f}\n\n")
                f.write(f"**问题数量**: {len(audit['issues'])}\n\n")

                if audit['issues']:
                    f.write("### 发现的问题\n\n")
                    for issue in audit['issues']:
                        f.write(f"- {issue}\n")
                    f.write("\n")

                if audit['suggestions']:
                    f.write("### 改进建议\n\n")
                    for suggestion in audit['suggestions']:
                        f.write(f"- {suggestion}\n")
                    f.write("\n")

                f.write("---\n\n")

    def _extract_devices_from_topox(self, topox_file: str) -> List[str]:
        """从topox文件中提取设备列表"""
        devices = []
        try:
            with open(topox_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # 提取设备名称
            matches = re.findall(r'<device\s+name="(\w+)"', content)
            devices = matches
        except Exception as e:
            print(f"      ⚠️  解析topox失败: {e}")

        return devices

    def _extract_devices_from_yaml(self, yaml_data: dict) -> List[str]:
        """从YAML中提取设备引用"""
        devices = set()
        tasks = yaml_data.get('tasks', [])

        for task in tasks:
            # 从 setup 中提取
            setup = task.get('setup', '')
            if isinstance(setup, str):
                matches = re.findall(r'gl\.(\w+)', setup)
                devices.update(matches)

            # 从 verify 中提取
            for verify in task.get('verify', []):
                cmd = verify.get('cmd', '')
                if isinstance(cmd, str):
                    matches = re.findall(r'gl\.(\w+)', cmd)
                    devices.update(matches)

                action = verify.get('action', '')
                if isinstance(action, str):
                    matches = re.findall(r'gl\.(\w+)', action)
                    devices.update(matches)

        return list(devices)

    def _generate_testcase_md(self, tc_data: dict, output_md: str, yaml_file: str = None):
        """
        生成 testCase.md 文件

        Args:
            tc_data: 测试用例数据
            output_md: 输出的markdown文件路径
            yaml_file: YAML文件路径（可选，用于提取更多信息）
        """
        try:
            with open(output_md, 'w', encoding='utf-8') as f:
                # 标题
                f.write(f"# 测试用例：{tc_data.get('id', 'UNKNOWN')}\n\n")

                # 基本信息
                f.write(f"**描述**: {tc_data.get('description', '')}\n\n")
                f.write(f"**输入来源**: {tc_data.get('from_input', '')}\n\n")

                # 分隔线
                f.write("---\n\n")

                # 测试背景
                f.write("## 测试背景\n\n")

                # 从YAML提取详细信息（如果存在）
                if yaml_file and os.path.exists(yaml_file):
                    try:
                        with open(yaml_file, 'r', encoding='utf-8') as f2:
                            yaml_data = yaml.safe_load(f2)

                        # 提取拓扑信息
                        test_bg = yaml_data.get('test_background', {})

                        # 拓扑类型
                        topology = test_bg.get('topology', {})
                        if topology:
                            if isinstance(topology, dict):
                                topology_type = topology.get('type', 'N/A')
                            elif isinstance(topology, str):
                                topology_type = topology
                            else:
                                topology_type = 'N/A'
                            f.write(f"**拓扑类型**: {topology_type}\n\n")

                        # 邻居状态
                        neighbor_status = test_bg.get('neighbor_status', {})
                        if neighbor_status:
                            f.write(f"**邻居状态**: {neighbor_status.get('description', '')}\n\n")

                        # 接口连接
                        interfaces = test_bg.get('interface_connectivity', [])
                        if interfaces:
                            f.write("**接口连接**:\n\n")
                            for conn in interfaces[:5]:  # 只显示前5个
                                device = conn.get('device', 'Unknown')
                                interface = conn.get('interface', 'Unknown')
                                peer_device = conn.get('peer_device', 'Unknown')
                                peer_interface = conn.get('peer_interface', 'Unknown')

                                # 三层IP连接
                                if 'ip' in conn and 'peer_ip' in conn:
                                    f.write(f"- {device} {interface} ({conn['ip']}) <-> {peer_device} {peer_interface} ({conn['peer_ip']})\n")
                                # 二层VLAN连接
                                elif 'vlan' in conn or 'peer_vlan' in conn:
                                    vlan_info = []
                                    if 'vlan' in conn:
                                        vlan_info.append(f"VLAN {conn['vlan']}")
                                    if 'peer_vlan' in conn:
                                        vlan_info.append(f"Peer VLAN {conn['peer_vlan']}")
                                    f.write(f"- {device} {interface} ({', '.join(vlan_info)}) <-> {peer_device} {peer_interface}\n")
                                # 纯接口连接
                                else:
                                    f.write(f"- {device} {interface} <-> {peer_device} {peer_interface}\n")
                            f.write("\n")

                        # 基础配置
                        base_config = test_bg.get('base_config', {})
                        if base_config:
                            f.write("**基础配置**:\n\n")
                            for key, value in base_config.items():
                                if value:
                                    f.write(f"- {key}: {value}\n")
                            f.write("\n")

                    except Exception as e:
                        print(f"      ⚠️  读取YAML失败: {e}")

                # 如果没有YAML，使用testCase.json的信息
                if not yaml_file or not os.path.exists(yaml_file):
                    steps = tc_data.get('steps', [])
                    if steps:
                        f.write("**测试步骤**:\n\n")
                        for i, step in enumerate(steps, 1):
                            action = step.get('action', '')
                            expected = step.get('expected', '')
                            f.write(f"{i}. **动作**: {action}\n")
                            f.write(f"   **预期**: {expected}\n\n")

                # 分隔线
                f.write("---\n\n")

                # 测试目标
                f.write("## 测试目标\n\n")
                f.write(f"{tc_data.get('from_input', tc_data.get('description', ''))}\n\n")

                # 元数据
                f.write("---\n\n")
                f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"**生成工具**: AIGC V3\n")

            print(f"    ✅ testCase.md 已生成: {output_md}")

        except Exception as e:
            print(f"    ⚠️  生成testCase.md失败: {e}")

    async def convert_to_yaml(self, work_dir: str) -> Optional[str]:
        """调用skill转换为YAML（带多轮审计）"""

        # 使用不同的目录名，避免与skill生成的文件冲突
        yaml_audit_dir = os.path.join(work_dir, ".yaml_audit")
        os.makedirs(yaml_audit_dir, exist_ok=True)

        # 清理可能存在的旧 test_case.yaml 文件
        yaml_file = os.path.join(work_dir, "test_case.yaml")
        if os.path.isfile(yaml_file):
            try:
                os.remove(yaml_file)
            except:
                pass

        audit_log = []
        best_quality = 0.0
        best_round = 0

        for round_num in range(1, self.yaml_rounds + 1):
            print(f"    🔄 第 {round_num}/{self.yaml_rounds} 轮...")

            # 清理旧的YAML文件（避免与skill生成的文件冲突）
            old_yaml = os.path.join(work_dir, "test_case.yaml")
            if os.path.exists(old_yaml):
                try:
                    os.remove(old_yaml)
                except:
                    pass

            # 构造 prompt
            if round_num == 1:
                # 第一轮：基于原始文件
                prompt = f"""调用 skill: testcase-to-yaml-converter

测试用例目录: {work_dir}
工作目录: {work_dir}
YAML迭代轮次: {self.yaml_rounds}

⚠️ 强制要求：

## 1. neighbor_status必须使用结构化格式（最高优先级）

**禁止使用纯文本描述**，必须使用以下格式：

```yaml
test_background:
  neighbor_status:
    description: "预期邻居状态验证（用于生成conftest.py）"
    expected:
      - name: "验证DUT1与RT1的OSPFv3邻居状态为Full"
        action: check_cmd
        device: "DUT1"
        cmd: "display ospfv3 {{ ospfv3_process_id }} peer"
        expect_match:
          - "{{ rt1_router_id }}.*Full/|Full/.*{{ rt1_router_id }}"
        is_strict: false
        stop_max_attempt: 3
        wait_fixed: 2
```

## 2. neighbor_status生成规则

1. **必须从tasks.verify中提取验证点**：
   - 检查所有tasks中的verify字段
   - 将与邻居状态相关的验证点复制到neighbor_status.expected
   - 使用相同的cmd、expect_match格式

2. **如果没有相关的verify**：
   - 根据测试场景推断验证命令
   - 使用正确的协议版本（OSPFv2 vs OSPFv3）
   - 使用正确的验证格式（State: Full vs Full/DR）

3. **验证点选择标准**：
   - 优先选择验证邻居状态的verify项
   - 包含关键字：peer、neighbor、邻居

4. **禁止格式**：
   ❌ 禁止：`neighbor_status: "DUT1与RT1的邻居状态为Full"`
   ✅ 正确：使用上述结构化格式

## 3. 协议版本识别

- 如果包含"OSPFv3"、"ospfv3"、"IPv6" → 使用OSPFv3命令和格式
- 如果只包含"OSPF"、"IPv4" → 使用OSPFv2命令和格式
- 邻居状态验证格式必须正确：
  - OSPFv2：`State\\s*:\\s*Full`
  - OSPFv3：`Full/DR|Full/BDR`

## 4. expected_textfsm字段处理（支持多种格式）

**优先级规则**:
1. 如果步骤中存在 `expected_textfsm` 字段，**必须**使用其结构化信息生成verify
2. `expected_textfsm` 中的 `display_checks` → YAML中的verify字段
3. 如果步骤中不存在 `expected_textfsm`，则只使用 `expected` 文本推断verify
4. `expected` 文本始终用于补充description和辅助说明

**转换规则（支持多种格式）**:

| 字段 | 支持的格式 | 转换规则 |
|------|-----------|---------|
| `format_type` | r"key_value" \\| r"table" \\| (默认key_value) | 确定输出格式类型 |
| `expect_structure` | 1. 数组字典 `[{{"Key": "Val"}}]`<br>2. 数组字符串 `["Key: Val"]`<br>3. _table格式 `"_table(col1, ..., val1, ...)"` | 均转换为 `expect_match` 正则 |
| `not_expect_structure` | 1. 数组字典 `[{{"Key": "Val"}}]`<br>2. 数组字符串 `["Key: Val"]` | 均转换为 `not_expect_match` 正则 |

**格式1: 数组字典 → verify**:
```json
{{
  "cmd": "display ospfv3 abr-summary",
  "expect_structure": [{{"Prefix": "FC00::/48"}}]
}}
```
输出:
```yaml
expect_match:
  - "Prefix\\s*:\\s*FC00::/48"
```

**格式2: 数组字符串 → verify**:
```json
{{
  "cmd": "display ospfv3 abr-summary",
  "expect_structure": ["Area: 0.0.0.1", "Prefix: FC00::/32"]
}}
```
输出:
```yaml
expect_match:
  - "Area\\s*:\\s*0\\.0\\.0\\.1"
  - "Prefix\\s*:\\s*FC00::/32"
```

**格式3: _table格式 → verify (重点支持)**:
```json
{{
  "cmd": "display ospfv3 peer",
  "format_type": "table",
  "expect_structure": "_table(Router ID, Pri, State, Dead-Time, InstID, Interface, 1.1.1.1, *, Full, *, 0, *)"
}}
```
解析规则:
- 前N个是列名: `Router ID, Pri, State, Dead-Time, InstID, Interface` (7列)
- 后面是数据: `1.1.1.1, *, Full, *, 0, *`
- `*` 表示该列不检查
- 对每个非`*`的列生成: `列名\\s*.*数据`

输出:
```yaml
expect_match:
  - "Router\\s*ID.*1\\.1\\.1\\.1"
  - "State.*Full"
  - "InstID.*0"
description: "验证Router ID为1.1.1.1，State为Full，InstID为0"
```

**特殊字符转义**: `:` → `\\:`, `.` → `\\.`, `*` → `\\*` (但在_table中`*`不转义)

**示例**:
输入:
```json
"expected_textfsm": {{
  "display_checks": [{{
    "cmd": "display ospfv3 peer",
    "format_type": "table",
    "expect_structure": "_table(Router ID, State, 1.1.1.1, Full)"
  }}]
}}
```
输出:
```yaml
verify:
  - name: "验证display ospfv3 peer表格"
    action: check_cmd
    cmd: "display ospfv3 peer"
    expect_match:
      - "Router\\s*ID.*1\\.1\\.1\\.1"
      - "State.*Full"
    is_strict: false
    stop_max_attempt: 3
    wait_fixed: 2
```

请完成以下任务：
1. 读取 testCase.json 和 testCase.md
2. ⚠️ **只处理这一个测试用例**（testCase.json中只有一个）
3. 检索 cmd_ke 获取命令参考
4. 进行 {self.yaml_rounds} 轮迭代生成YAML
5. 每轮进行审计反思
6. 输出最终的 test_case.yaml

要求：
- **强制使用结构化的neighbor_status格式**
- **优先处理expected_textfsm字段（如果存在）**
- 严格遵循SKILL.md中的工作流程
- 确保tasks和assertions正确分离
- 确保display命令完整
- 质量分数目标: {DEFAULT_QUALITY_THRESHOLD}
"""
            else:
                # 后续轮次：基于上一轮的反思
                # 检查是否有上一轮的审计结果
                if not audit_log:
                    print(f"    ⚠️  上一轮失败，跳过第{round_num}轮")
                    break

                previous_audit = audit_log[-1]

                prompt = f"""调用 skill: testcase-to-yaml-converter

工作目录: {work_dir}

上一轮的审计反馈（请根据这些反馈改进YAML）:

{previous_audit['feedback']}

请基于上一轮的审计反馈，生成改进后的YAML文件。如果上一轮生成的YAML文件存在，请读取并改进它。
"""

            # 调用 skill
            log_file = os.path.join(yaml_audit_dir, f"round_{round_num}_skill_log.json")

            try:
                success = await self._call_skill_for_yaml(
                    prompt=prompt,
                    work_dir=work_dir,
                    log_file=log_file
                )
            except Exception as e:
                print(f"    ❌ 第{round_num}轮skill调用异常: {e}")
                continue

            if not success:
                print(f"    ❌ 第{round_num}轮skill调用失败，请查看日志: {log_file}")
                continue

            # 等待文件稳定（等待skill完成写入）
            import time
            await asyncio.sleep(2)  # 等待2秒，确保文件写入完成

            # 查找生成的YAML文件（递归搜索子目录）
            yaml_files = []
            max_wait = 10  # 最多等待10秒
            wait_start = time.monotonic()

            while time.monotonic() - wait_start < max_wait:
                try:
                    # 递归查找所有YAML文件，但排除 .yaml_audit/ 目录
                    for root, dirs, files in os.walk(work_dir):
                        # 排除 .yaml_audit/ 目录，避免重复扫描
                        if '.yaml_audit' in dirs:
                            dirs.remove('.yaml_audit')

                        for f in files:
                            if f.endswith('.yaml') and f != 'test_case.yaml':
                                # 获取相对路径
                                full_path = os.path.join(root, f)
                                rel_path = os.path.relpath(full_path, work_dir)
                                yaml_files.append(rel_path)

                    if yaml_files:
                        break
                except:
                    pass
                await asyncio.sleep(1)

            if not yaml_files:
                print(f"    ⚠️  第{round_num}轮未生成YAML文件")
                continue

            # 找到最新的YAML文件
            yaml_files_with_path = [
                (f, os.path.getmtime(os.path.join(work_dir, f)))
                for f in yaml_files
            ]
            yaml_files_with_path.sort(key=lambda x: x[1])
            round_yaml = os.path.join(work_dir, yaml_files_with_path[-1][0])

            print(f"    📄 找到YAML文件: {yaml_files_with_path[-1][0]}")

            # 保存本轮YAML
            saved_yaml = os.path.join(yaml_audit_dir, f"yaml_round_{round_num}.yaml")

            # 检查路径冲突：如果源文件和目标文件相同，跳过复制
            try:
                if os.path.samefile(round_yaml, saved_yaml):
                    print(f"    ℹ️  文件已在目标位置，跳过复制")
                else:
                    shutil.copy2(round_yaml, saved_yaml)
            except (OSError, AttributeError):
                # 如果路径不存在或无法比较，直接尝试复制
                try:
                    shutil.copy2(round_yaml, saved_yaml)
                except shutil.SameFileError:
                    print(f"    ℹ️  源文件和目标文件相同，跳过复制")
                except Exception as e:
                    print(f"    ⚠️  复制文件失败: {e}")
                    # 继续执行，不中断流程

            # 审计YAML质量
            audit_result = await self._audit_yaml_quality(
                yaml_file=saved_yaml,
                work_dir=work_dir,
                round_num=round_num
            )

            audit_log.append(audit_result)
            quality_score = audit_result['quality_score']

            print(f"    📊 质量评分: {quality_score:.2f}")

            # 更新最佳版本
            if quality_score > best_quality:
                best_quality = quality_score
                best_round = round_num

            # 提前退出检查
            if quality_score >= DEFAULT_QUALITY_THRESHOLD:
                print(f"    ✅ 质量达标，提前结束迭代")
                break

            # 生成下一轮的改进建议
            if round_num < self.yaml_rounds:
                audit_result['feedback'] = self._generate_improvement_feedback(
                    audit_result, round_num
                )

        # 检查是否有成功的轮次
        if best_round == 0:
            print(f"    ❌ 所有轮次均失败")
            return None

        # 选择最佳版本作为最终版本
        best_yaml = os.path.join(yaml_audit_dir, f"yaml_round_{best_round}.yaml")

        # 复制到审计目录（用于记录）
        audit_final_yaml = os.path.join(yaml_audit_dir, "test_case.yaml")
        shutil.copy2(best_yaml, audit_final_yaml)

        # 复制到工作目录根目录（供后续skill使用）
        work_dir_yaml = os.path.join(work_dir, "test_case.yaml")
        shutil.copy2(best_yaml, work_dir_yaml)
        print(f"    ✅ 最终YAML已保存: {work_dir_yaml}")

        # 生成审计报告
        self._generate_yaml_audit_report(
            yaml_audit_dir=yaml_audit_dir,
            audit_log=audit_log,
            best_round=best_round,
            best_quality=best_quality
        )

        print(f"    ✅ YAML生成完成，最佳版本: 第{best_round}轮 (质量: {best_quality:.2f})")
        return work_dir_yaml

    async def _call_skill_for_yaml(
        self,
        prompt: str,
        work_dir: str,
        log_file: str
    ) -> bool:
        """
        调用 skill 生成YAML

        Args:
            prompt: 提示词
            work_dir: 工作目录
            log_file: 日志文件

        Returns:
            bool: 是否成功
        """
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

        logger = MessageLogger(log_file)

        options = ClaudeAgentOptions(
            cwd=work_dir,
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        # ⭐ 频率控制：调用前退避
        self._backoff_before_skill_call("testcase-to-yaml-converter")

        try:
            # 记录调用开始
            logger.append_message({"type": "info", "content": f"开始调用 testcase-to-yaml-converter"})

            print(f"    📤 调用 testcase-to-yaml-converter skill...")

            async for message in query(prompt=prompt, options=options):
                logger.append_message(message)

                # 打印关键信息
                if hasattr(message, 'content'):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            text = block.text
                            # 只打印重要信息，避免刷屏
                            if "轮" in text or "质量分数" in text or "✅" in text or "❌" in text:
                                lines = text.split('\n')
                                for line in lines[:3]:  # 只打印前3行
                                    if line.strip():
                                        print(f"    {line.strip()[:100]}")
                                        break
                elif hasattr(message, 'subtype'):
                    if message.subtype == "success":
                        print(f"    ✅ Skill执行成功")

            # 记录调用成功
            logger.append_message({"type": "info", "content": f"testcase-to-yaml-converter 调用完成"})

            return True

        except Exception as e:
            error_msg = f"调用 testcase-to-yaml-converter 失败: {e}"
            print(f"    ❌ {error_msg}")

            # 记录错误
            try:
                logger.append_message({"type": "error", "content": error_msg})
                logger.append_message({"type": "error", "content": str(traceback.format_exc())})
            except:
                pass

            return False

    async def _generate_topo_from_background(
        self,
        test_background: Dict,
        output_dir: str,
        module_name: str
    ) -> str:
        """
        基于 test_background 生成 topox

        Args:
            test_background: 模块级测试背景
            output_dir: 输出目录
            module_name: 模块名称

        Returns:
            topox 文件路径
        """
        topology = test_background.get("topology", {})
        interface_connectivity = test_background.get("interface_connectivity", [])

        # 创建临时 YAML 文件用于生成 topox
        temp_yaml_data = {
            "metadata": {
                "name": module_name,
                "description": f"{module_name} 拓扑配置"
            },
            "test_background": {
                "topology": topology,
                "interface_connectivity": interface_connectivity
            }
        }

        # 保存临时 YAML
        temp_yaml_file = os.path.join(output_dir, "temp_topo.yaml")
        with open(temp_yaml_file, 'w', encoding='utf-8') as f:
            yaml.dump(temp_yaml_data, f, allow_unicode=True)

        # 调用 topo-generator skill
        await self.call_topo_generator_skill(temp_yaml_file, output_dir)

        # 清理临时 YAML
        if os.path.exists(temp_yaml_file):
            os.remove(temp_yaml_file)

        # 返回生成的 topox 文件路径
        topo_file = os.path.join(output_dir, "default.topox")
        return topo_file if os.path.exists(topo_file) else None

    async def _generate_conftest_from_background(
        self,
        test_background: Dict,
        output_dir: str,
        module_name: str
    ) -> str:
        """
        基于 test_background 生成 conftest.py

        Args:
            test_background: 模块级测试背景
            output_dir: 输出目录
            module_name: 模块名称

        Returns:
            conftest.py 文件路径
        """
        base_config = test_background.get("base_config", {})
        interface_connectivity = test_background.get("interface_connectivity", [])
        topology = test_background.get("topology", {})

        # 创建临时 YAML 文件用于生成 conftest.py
        temp_yaml_data = {
            "metadata": {
                "name": module_name,
                "description": f"{module_name} 测试背景配置"
            },
            "test_background": {
                "topology": topology,
                "interface_connectivity": interface_connectivity,
                "base_config": base_config
            }
        }

        # 保存临时 YAML
        temp_yaml_file = os.path.join(output_dir, "temp_conftest.yaml")
        with open(temp_yaml_file, 'w', encoding='utf-8') as f:
            yaml.dump(temp_yaml_data, f, allow_unicode=True)

        # 调用 network-conftest-generator skill
        await self.call_conftest_generator_skill(temp_yaml_file, output_dir)

        # 清理临时 YAML
        if os.path.exists(temp_yaml_file):
            os.remove(temp_yaml_file)

        # 返回生成的 conftest.py 文件路径
        conftest_file = os.path.join(output_dir, "conftest.py")
        return conftest_file if os.path.exists(conftest_file) else None

    async def call_topo_generator_skill(self, yaml_file: str, work_dir: str):
        """调用topo-generator skill"""

        # ⭐ 新增：验证YAML语法
        if not self._validate_yaml_file(yaml_file):
            print(f"    ⚠️  YAML文件语法错误，跳过拓扑生成")
            return

        # 读取YAML获取测试点信息
        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)

        test_point = yaml_data.get('metadata', {}).get('name', '')
        test_background = yaml_data.get('metadata', {}).get('description', '')

        # ⭐ 新增：提取设备信息和接口连接信息
        devices = yaml_data.get('metadata', {}).get('devices', [])
        test_bg = yaml_data.get('test_background', {})
        interfaces = test_bg.get('interface_connectivity', [])

        # ⭐ 新增：构建设备信息字符串
        devices_info = ""
        if devices:
            devices_info = f"设备列表: {', '.join(devices)}"
        else:
            devices_info = "设备列表: 未在YAML中定义，请根据测试背景推断"

        # ⭐ 新增：构建接口连接信息字符串（兼容二层/三层连接）
        interfaces_info = ""
        if interfaces:
            interfaces_info = "\n接口连接信息:\n"
            for conn in interfaces:
                # 提取设备信息
                device = conn.get('device', 'Unknown')
                interface = conn.get('interface', 'Unknown')
                peer_device = conn.get('peer_device', 'Unknown')
                peer_interface = conn.get('peer_interface', 'Unknown')

                # 根据连接类型构建描述（三层IP / 二层VLAN / 纯接口）
                conn_desc = ""

                # 三层连接（有IP地址）
                if 'ip' in conn and 'peer_ip' in conn:
                    conn_desc = f"- {device} {interface} ({conn['ip']}) <-> {peer_device} {peer_interface} ({conn['peer_ip']})\n"
                # 二层连接（有VLAN）
                elif 'vlan' in conn or 'peer_vlan' in conn:
                    vlan_info = []
                    if 'vlan' in conn:
                        vlan_info.append(f"VLAN {conn['vlan']}")
                    if 'peer_vlan' in conn:
                        vlan_info.append(f"Peer VLAN {conn['peer_vlan']}")
                    vlan_str = ', '.join(vlan_info)
                    conn_desc = f"- {device} {interface} ({vlan_str}) <-> {peer_device} {peer_interface}\n"
                # 纯接口连接（无IP无VLAN）
                else:
                    conn_desc = f"- {device} {interface} <-> {peer_device} {peer_interface}\n"

                interfaces_info += conn_desc

        log_file = os.path.join(work_dir, "stream_generate_topo_response_log.json")
        message_logger = MessageLogger(log_file)

        # ⭐ 修改prompt，包含设备信息
        prompt = f"""调用 skill: topo-generator

YAML文件: {yaml_file}
测试点: {test_point}
测试背景: {test_background}
工作区: {work_dir}

⚠️ 强制要求：

## 1. 设备命名（最高优先级）
{devices_info}

**必须严格使用YAML中定义的设备名称**：
- 如果YAML中定义了 ["DUT1", "RT1", "RT2"]，则topox中必须使用DUT1、RT1、RT2
- **禁止使用DUT2、DUT3等自动生成的名称**
- 设备名称必须与YAML完全一致，包括大小写

## 2. 接口连接
{interfaces_info}

**必须使用YAML中定义的接口连接信息**：
- IP地址必须与YAML一致
- 接口名称必须使用PORT1、PORT2等格式（禁止使用GigabitEthernet1/0/1）
- 连接关系必须与YAML一致

## 3. 设备类型
- 所有设备类型统一为CmwDevice

请生成 default.topox 文件。
"""

        options = ClaudeAgentOptions(
            cwd=work_dir,
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        # ⭐ 频率控制：调用前退避
        self._backoff_before_skill_call("topo-generator")

        try:
            async for message in query(prompt=prompt, options=options):
                message_logger.append_message(message)
        except Exception as e:
            print(f"    ❌ topo-generator skill执行失败: {e}")

    async def call_conftest_generator_skill(self, yaml_file: str, work_dir: str):
        """调用network-conftest-generator skill"""

        # 读取YAML获取测试点信息
        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)

        test_point = yaml_data.get('metadata', {}).get('name', '')
        test_background = yaml_data.get('metadata', {}).get('description', '')

        # ⭐ 新增：提取协议类型和验证示例
        protocol_type = self._identify_protocol_from_yaml(yaml_data)
        verify_examples = self._extract_verify_from_yaml(yaml_data)

        # ===== ⭐ 新增：步骤0 - 加载Local KE（最高优先级）=====
        # 读取background/*.md文件作为顶层设计约束
        local_ke_path = os.path.expanduser("~/project/localke/background/")
        background_files_content = ""
        background_files_read = []

        # 智能模块匹配：如果测试模块名匹配文件名，优先读取
        test_point_lower = test_point.lower()
        priority_files = []

        # 查找所有.md文件
        if os.path.exists(local_ke_path):
            md_files = [f for f in os.listdir(local_ke_path) if f.endswith('.md')]
            for md_file in md_files:
                file_name = md_file.replace('.md', '').lower()
                # 检查模块名匹配（包含关系）
                if file_name in test_point_lower or test_point_lower in file_name:
                    priority_files.append(md_file)

            # 优先读取匹配的文件
            all_files = priority_files + [f for f in md_files if f not in priority_files]

            for md_file in all_files:
                file_path = os.path.join(local_ke_path, md_file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        background_files_content += f"\n{'='*60}\n"
                        background_files_content += f"## 文件: {md_file} (顶层设计约束)\n"
                        background_files_content += f"{'='*60}\n"
                        background_files_content += content
                        background_files_content += "\n"
                        background_files_read.append(md_file)
                        print(f"    📖 已读取background文件: {md_file}")
                except Exception as e:
                    print(f"    ⚠️  读取{md_file}失败: {e}")

            # 读取background/conftest.py作为参考
            conftest_path = os.path.join(local_ke_path, "conftest.py")
            if os.path.exists(conftest_path):
                try:
                    with open(conftest_path, 'r', encoding='utf-8') as f:
                        conftest_content = f.read()
                        background_files_content += f"\n{'='*60}\n"
                        background_files_content += f"## 文件: background/conftest.py (参考代码，非强制)\n"
                        background_files_content += f"{'='*60}\n"
                        background_files_content += conftest_content
                        background_files_content += "\n"
                        background_files_read.append("conftest.py")
                        print(f"    📖 已读取background/conftest.py (参考)")
                except Exception as e:
                    print(f"    ⚠️  读取background/conftest.py失败: {e}")

        # 构建background文件信息字符串
        background_info = ""
        if background_files_read:
            background_info = f"""
## ⭐⭐⭐ 步骤0：Local KE背景文件（最高优先级，强制遵守）

已读取以下background文件（共{len(background_files_read)}个）：
"""
            for file_name in background_files_read:
                marker = " [优先匹配]" if file_name in priority_files else ""
                if file_name == "conftest.py":
                    marker = " [参考代码，非强制]"
                background_info += f"  - {file_name}{marker}\n"

            background_info += f"""
⚠️⚠️⚠️ 以下为background/*.md文件的内容，是顶层设计约束，**必须严格遵守**：
{background_files_content}

⚠️⚠️⚠️ 强制遵守原则：
- background/*.md 中的内容是**顶层设计约束**，必须严格遵守
- 如果 background/*.md 文档中的要求与云端 KE 或 YAML 配置冲突，以 background/*.md 为准
- background/conftest.py 仅作为参考代码，不强制遵守
"""
        else:
            background_info = f"""
## ⚠️ 警告：未找到任何background文件

未在 {local_ke_path} 目录下找到任何.md文件或conftest.py。
请检查路径是否正确。
"""
        # ===== Local KE加载代码结束 =====

        log_file = os.path.join(work_dir, "stream_generate_conftest_response_log.json")
        message_logger = MessageLogger(log_file)

        prompt = f"""调用 skill: network-conftest-generator

YAML文件: {yaml_file}
测试点: {test_point}
测试背景: {test_background}
工作区: {work_dir}

{background_info}

⚠️ 强制要求：

## 1. ⭐ 导入语句格式要求（最高优先级）

生成的 conftest.py **必须**以以下导入语句开始：

```python
from pytest import fixture
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import decorator_for_user_log
```

**禁止事项**：
- 禁止在导入语句之前放置任何代码（包括注释）
- 禁止使用 `from atf_log.logger import *`，必须明确导入 `decorator_for_user_log`

## 2. 协议版本识别（最高优先级）
{protocol_type}

**必须遵守**：
- conftest.py中的所有命令必须使用上述协议类型
- 禁止从历史代码检索时混用不同协议版本的命令

## 3. neighbor_status验证点生成规则

YAML中的test_background.neighbor_status可能不够明确，**必须按以下优先级生成验证点**：

### 优先级1：如果neighbor_status.expected包含完整验证信息
```yaml
expected:
  - name: "验证..."
    cmd: "display ospfv3 peer"
    expect_match: [...]
```
→ 直接使用这些验证点

### 优先级2：如果neighbor_status.expected只有描述性文本
```yaml
expected:
  - "DUT1与RT1在Area 1的邻居状态为Full"
```
→ **必须**从YAML的tasks.verify部分提取对应命令和验证规则

**提取规则**：
1. 读取YAML的所有tasks[].verify字段
2. 根据neighbor_status的描述匹配对应的verify项
3. 使用verify中的cmd、expect_match生成验证代码

**参考示例**（从当前YAML提取）：
{verify_examples}

### 优先级3：如果tasks.verify也不存在
→ 检索cmd_ke获取正确命令
→ **禁止**从background_ke或example_ke直接复制代码

## 4. 强制校验清单

生成conftest.py后必须校验：
- [ ] 所有命令前缀是否符合协议类型（display ospf vs display ospfv3）
- [ ] 所有配置命令是否符合协议类型（ospf vs ospfv3）
- [ ] 验证点是否与YAML的tasks.verify一致
- [ ] expect参数是否使用了正确的格式（OSPFv2: State: Full vs OSPFv3: Full/DR）

请生成 conftest.py 文件。
"""

        options = ClaudeAgentOptions(
            cwd=work_dir,
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        # ⭐ 频率控制：调用前退避
        self._backoff_before_skill_call("network-conftest-generator")

        try:
            async for message in query(prompt=prompt, options=options):
                message_logger.append_message(message)
        except Exception as e:
            print(f"    ❌ network-conftest-generator skill执行失败: {e}")

    def _replace_unicode_symbols(self, file_path: str) -> None:
        """
        替换文件中的 Unicode 特殊符号为 ASCII 兼容字符
        解决 GBK 编码环境下的非法 multibyte sequence 错误

        Args:
            file_path: 文件路径
        """
        # Unicode 符号到 ASCII 的映射
        symbol_map = {
            '\u2194': '<->',      # ↔ 双向箭头
            '\u2192': '->',       # → 单向箭头
            '\u2190': '<-',       # ← 反向箭头
            '\u00b7': '.',        # · 中点
            '\u00d7': 'x',        # × 乘号
            '\u2014': '--',       # — 破折号
            '\u2013': '-',        # – 短破折号
            '\u2026': '...',      # … 省略号
        }

        try:
            # 读取文件（UTF-8 编码）
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            original_content = content
            replacements = {}

            # 替换符号
            for unicode_char, ascii_char in symbol_map.items():
                if unicode_char in content:
                    count = content.count(unicode_char)
                    content = content.replace(unicode_char, ascii_char)
                    replacements[unicode_char] = (ascii_char, count)

            # 如果有替换，写回文件
            if content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)

                # 打印替换统计
                if replacements:
                    print(f"    🔄 Unicode 符号替换:")
                    for u_char, (a_char, count) in replacements.items():
                        print(f"       '{u_char}' (U+{ord(u_char):04X}) → '{a_char}' ({count} 次)")
            else:
                print(f"    ℹ️  文件中未发现需要替换的 Unicode 符号")

        except Exception as e:
            print(f"    ⚠️  替换 Unicode 符号失败: {e}")

    async def call_script_generator_skill(
        self,
        yaml_file: str,
        work_dir: str,
        skip_topo_conftest: bool = False,
        script_name: str = None
    ) -> Optional[str]:
        """
        调用test-script-generate skill

        Args:
            yaml_file: YAML文件路径
            work_dir: 工作目录
            skip_topo_conftest: 是否跳过topox和conftest生成（模块级模式下使用）
            script_name: 指定脚本名称（如 test_tc001.py）

        Returns:
            生成的脚本文件路径
        """

        # 🔧 确保工作目录存在
        if not os.path.exists(work_dir):
            print(f"    ❌ 工作目录不存在: {work_dir}")
            return None

        log_file = os.path.join(work_dir, "stream_test_script_response_log.json")
        message_logger = MessageLogger(log_file)

        # 🔍 调试信息：检查YAML文件
        if not os.path.exists(yaml_file):
            print(f"    ❌ YAML文件不存在: {yaml_file}")
            return None
        print(f"    ✅ YAML文件存在: {os.path.basename(yaml_file)} ({os.path.getsize(yaml_file)} bytes)")

        # ⭐ 新增：读取YAML识别协议类型
        protocol_info = ""
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                yaml_data = yaml.safe_load(f)
                protocol_info = self._identify_protocol_from_yaml(yaml_data)
        except Exception as e:
            print(f"      ⚠️  读取YAML失败: {e}")
            yaml_data = {}

        # ⭐ 新增：从 testCase.json 提取用例信息
        case_no = ""
        description = ""
        from_input = ""
        dev_time = datetime.now().strftime('%Y-%m-%d')

        try:
            testcase_json = os.path.join(work_dir, "testCase.json")
            if os.path.exists(testcase_json):
                with open(testcase_json, 'r', encoding='utf-8') as f:
                    tc_data = json.load(f)
                    test_cases = tc_data.get('test_cases', [])
                    if test_cases:
                        tc = test_cases[0]
                        case_no = tc.get('id', '')
                        description = tc.get('description', '')
                        from_input = tc.get('from_input', '')
        except Exception as e:
            print(f"      ⚠️  读取testCase.json失败: {e}")

        # ⭐ 新增：生成测试背景字符串
        test_background_str = ""
        test_objective = ""

        # ⭐ 安全地提取拓扑类型和基础配置（用于 prompt）
        safe_topology_type = "N/A"
        safe_base_config = "N/A"
        try:
            if yaml_data:
                test_bg = yaml_data.get('test_background', {})

                # 提取拓扑类型
                topology = test_bg.get('topology', {})
                if isinstance(topology, dict):
                    topology_type = topology.get('type', 'N/A')
                    safe_topology_type = topology_type
                elif isinstance(topology, str):
                    topology_type = topology  # 如果是字符串，直接使用
                    safe_topology_type = topology
                else:
                    topology_type = 'N/A'
                    safe_topology_type = 'N/A'

                # 提取邻居状态
                neighbor_status = test_bg.get('neighbor_status', {})
                if neighbor_status:
                    neighbor_desc = neighbor_status.get('description', '')
                    if neighbor_desc:
                        test_background_str += f"邻居状态: {neighbor_desc}\n"

                # 提取基础配置
                base_config = test_bg.get('base_config', {})
                if isinstance(base_config, dict):
                    # 提取 isis 进程信息（如果存在）
                    safe_base_config = base_config.get('isis', 'N/A')
                elif isinstance(base_config, str):
                    safe_base_config = 'N/A'
                else:
                    safe_base_config = 'N/A'

                if base_config:
                    config_lines = []
                    for key, value in base_config.items():
                        if value:
                            config_lines.append(f"{key}: {value}")
                    if config_lines:
                        test_background_str += f"基础配置: {'; '.join(config_lines[:3])}\n"

                # 推断测试目标
                if not test_objective:
                    if from_input:
                        test_objective = from_input
                    elif description:
                        test_objective = description
                    else:
                        test_objective = "验证网络设备配置和功能"
        except Exception as e:
            print(f"      ⚠️  生成测试背景字符串失败: {e}")

        # 构建增强的 prompt
        # ⭐ 模块级模式提示
        module_level_hint = ""
        if skip_topo_conftest:
            module_level_hint = """
## ⭐ 模块级测试套件模式

当前测试用例属于模块级测试套件：
- 模块已有共享的 default.topox（拓扑文件）
- 模块已有共享的 conftest.py（测试背景配置）
- 请只生成测试脚本（test_*.py），不要生成 topox 和 conftest.py
- 测试脚本应该：
  1. 使用 pytest 框架
  2. 包含测试类和测试方法
  3. 可以包含 setup_class 和 teardown_class 用于特定用例的配置
  4. 测试方法命名：test_step_1_xxx, test_step_2_xxx, ...
  5. 不要在脚本中重复 conftest.py 中已有的配置
"""

        prompt = f"""调用 skill: test-script-generate

YAML文件: {yaml_file}
工作区: {work_dir}
{module_level_hint}
⚠️ 强制要求：

## 0. ⭐ 路径处理约束（最高优先级，必须遵守）

**工作目录已明确提供，禁止任何形式的路径修改操作：**

1. **禁止修改工作目录路径**
   - 直接使用提供的工作目录：`{work_dir}`
   - 禁止使用字符串拼接添加后缀（如 `dir + "f"`）
   - 禁止使用 f-string 格式化路径（如 `f"{{dir}}f"`）
   - 禁止模仿示例中的设备名替换模式处理路径

2. **禁止创建新的目录层级**
   - 不要在当前工作目录外创建新目录
   - 所有输出必须在当前工作目录内

3. **正确做法**
   - 使用当前工作目录的绝对路径
   - 使用 `os.getcwd()` 获取当前目录（如需要）
   - 直接在当前目录下创建文件

## 1. 协议版本识别
{protocol_info}

**必须遵守**：
- 生成脚本时必须使用上述协议类型对应的命令
- 禁止从历史代码检索时混用不同协议版本的命令

## 2. ⭐ 脚本头部格式要求（必须严格遵守）

生成的脚本**必须**严格遵循以下格式和顺序，不得省略任何字段：

```python
# ⭐ 导入语句（必须在最前面，任何代码之前）
import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

# ⭐ 脚本对应用例的信息，case_no 必须与用例编号对应，author必须包含姓名和工号
module = ''
case_no = '{case_no}'
author = 'AIGC Generated V3'

# ⭐ 脚本标识，每个标识必须使用 "pytest.mark." 声明，可选
pytestmark = [pytest.mark.FUN, pytest.mark.weight6]

class TestClassName:
    '''
    测试标题：{description}

    测试背景：
    {test_background_str}

    测试目标：
    {test_objective}

    作者：AIGC Generated V3

    开发时间：{dev_time}

    AIGC_VER ： AIGC Generated V3

    用例UUID ：    #用例UUID必须和测试用例的用例UUID一致，用于在获取case_no之前，建立用例和脚本的映射关系

    项目流水号 ：   #项目生成脚本必须填写NVID,举例：NV202510150023

    项目名称 ：     2026规格补齐

    修改记录：

    维护人：
    '''

    @classmethod
    def setup_class(cls):
        \"\"\"
        脚本初始配置
        依赖conftest.py中的基础配置
        \"\"\"
        # TODO: 添加必要的初始化检查

    @classmethod
    def teardown_class(cls):
        \"\"\"
        清理测试配置
        \"\"\"
        # TODO: 清理测试过程中的配置

    def test_step_1_xxx(self):
        \"\"\"测试步骤描述\"\"\"
        # 测试逻辑
```

**禁止事项**：
- 禁止在导入语句之前放置任何代码（包括注释和模块级变量）
- 禁止缺少 `from atf_log.logger import logger`
- 禁止修改导入语句的格式和顺序（必须严格按照示例）

## 3. 📌 用例信息（供参考）

- **用例编号**: {case_no}
- **用例描述**: {description}
- **输入来源**: {from_input}
- **测试拓扑**: {safe_topology_type if yaml_data else 'N/A'}
- **基础配置**: {safe_base_config if yaml_data else 'N/A'}

## 4. ✅ 生成要求

1. **导入顺序**（最高优先级）：
   - 第1-5行必须是导入语句
   - 禁止在导入语句之前放置任何代码（包括注释和模块级变量）

2. **必需的导入**：
   ```python
   import pytest
   from pytest_atf import *
   from pytest_atf.atf_globalvar import globalVar as gl
   from atf_log.logger import logger
   from conftest import *
   ```

3. **模块级变量**（必须在导入语句之后）：
   ```python
   module = ''
   case_no = '{case_no}'
   author = 'AIGC Generated V3'
   pytestmark = [pytest.mark.FUN, pytest.mark.weight6]
   ```

4. **头部信息**：必须包含 module、case_no、author 三个字段
5. **pytestmark**：必须包含 pytest.mark.FUN 和 pytest.mark.weight6
6. **文档字符串**：必须包含测试标题、测试背景、测试目标、作者、开发时间、修改记录、维护人
7. **case_no**：必须与用例编号完全一致（"{case_no}"）
8. **author**：必须为 "AIGC Generated V3"
9. **开发时间**：必须为当前日期（{dev_time}）
10. **测试标题**：使用用例的 description 字段
11. **测试背景**：从 test_background 提取关键信息
12. **测试目标**：从 from_input 或 description 提取核心目标

## 5. 命令一致性强制校验
生成脚本后必须校验：
- [ ] 所有命令前缀是否与YAML中的tasks.verify.cmd一致
- [ ] 如果YAML中是"display ospfv3 peer"，脚本中必须是"display ospfv3 peer"，禁止改为"display ospf peer"
- [ ] 如果YAML中是"ospfv3 1"，配置中必须是"ospfv3 1"，禁止改为"ospf 1"

## 6. IP地址类型校验
- 如果YAML中出现IPv6地址（2001:db8::/32等）→ 必须使用OSPFv3
- 如果YAML中出现IPv4地址 → 使用OSPFv2

## 7. 验证点格式校验
- OSPFv3邻居状态验证格式：Full/DR、Full/BDR、Full/Other
- OSPFv2邻居状态验证格式：State: Full
- 禁止混用！

## 8. ⭐ 编码约束（重要）

**禁止使用 Unicode 特殊符号，确保脚本在 GBK 环境下能正常运行**

- **禁止使用的符号**：
  - `↔` (U+2194) - 请使用 `<->` 或 `连接` 替代
  - `→` (U+2192) - 请使用 `->` 替代
  - `←` (U+2190) - 请使用 `<-` 替代
  - `·` (U+00B7) - 请使用 `.` 替代
  - `×` (U+00D7) - 请使用 `x` 或 `*` 替代

- **测试背景描述要求**：
  - 设备连接关系：使用 "DUT1 <-> DUT2" 或 "DUT1与DUT2直连"
  - 邻居状态：使用 "DUT1与DUT2 Full" 而不是 "DUT1↔DUT2 Full"
  - 拓扑描述：使用 "3设备线性组网：DUT1-DUT2-DUT3"

- **所有字符串必须兼容 GBK 编码**

请严格按照上述格式生成脚本，确保头部信息完整且格式正确。
"""

        options = ClaudeAgentOptions(
            cwd=work_dir,
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        # ⭐ 频率控制：调用前退避
        self._backoff_before_skill_call("test-script-generate")

        try:
            async for message in query(prompt=prompt, options=options):
                message_logger.append_message(message)
                # 打印关键信息
                if hasattr(message, 'content'):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            text = block.text
                            # 打印包含关键信息的行
                            if any(keyword in text for keyword in ['生成', '完成', '错误', '失败', '成功', 'error', 'Error']):
                                lines = text.split('\n')[:5]  # 只打印前5行
                                for line in lines:
                                    if line.strip():
                                        print(f"    📝 {line.strip()[:100]}")
                                        break
                elif hasattr(message, 'subtype'):
                    if message.subtype == "success":
                        print(f"    ✅ Skill执行完成")
        except Exception as e:
            print(f"    ❌ test-script-generate skill执行失败: {e}")
            import traceback
            print(f"    📋 错误堆栈: {traceback.format_exc()}")
            print(f"    📄 日志文件: {log_file}")
            return None

        # 🔍 调试信息：列出工作目录内容
        print(f"    📁 工作目录内容:")
        try:
            for item in os.listdir(work_dir):
                item_path = os.path.join(work_dir, item)
                if os.path.isfile(item_path):
                    size = os.path.getsize(item_path)
                    print(f"      - {item} ({size} bytes)")
                else:
                    print(f"      - {item}/ (目录)")
        except Exception as e:
            print(f"      ⚠️  无法列出目录: {e}")

        # 查找生成的脚本文件
        script_files = glob.glob(os.path.join(work_dir, "test_*.py"))
        if script_files:
            script_file = script_files[0]
            print(f"    ✅ 找到脚本文件: {script_file}")

            # ⭐ 方案一：替换 Unicode 特殊符号为 ASCII 兼容字符
            self._replace_unicode_symbols(script_file)

            # ⭐ 如果指定了脚本名称，重命名生成的脚本
            if script_name and os.path.exists(script_file):
                final_script_path = os.path.join(work_dir, script_name)
                shutil.move(script_file, final_script_path)
                print(f"    ✅ 脚本重命名: {os.path.basename(script_file)} -> {script_name}")
                return final_script_path

            return script_file
        else:
            print(f"    ❌ 未找到生成的脚本文件 (test_*.py)")
            print(f"    📄 日志文件: {log_file}")
            return None

    # =====================================================================
    # 版本Bug检测辅助方法
    # =====================================================================

    def _extract_device_output_from_step(self, step: dict) -> str:
        """从步骤数据中提取设备输出（完整版）

        Args:
            step: 步骤数据（从return_info中提取）

        Returns:
            设备输出字符串
        """
        import base64

        try:
            step_lists = step.get('stepLists', [])
            if not isinstance(step_lists, list):
                return ""

            # 收集所有设备输出
            outputs = []

            for idx, operation in enumerate(step_lists):
                if not isinstance(operation, dict):
                    continue

                # 只处理失败的操作
                op_result = operation.get('Result', '')
                if op_result != 'FAIL':
                    continue

                # ⭐ 方法1: 从 CheckCommand 列表中提取（新格式）
                check_command_data = operation.get('CheckCommand', [])
                if isinstance(check_command_data, list) and len(check_command_data) > 0:
                    # CheckCommand 是一个列表，遍历每个元素
                    for cmd_item in check_command_data:
                        if isinstance(cmd_item, dict):
                            # 查找包含 send_xxx 或 response 字段的项
                            for key, value in cmd_item.items():
                                if isinstance(value, dict):
                                    # 检查是否有 all_cmds_response 或 last_cmd_response
                                    all_cmds = value.get('all_cmds_response', '')
                                    if all_cmds and isinstance(all_cmds, str) and all_cmds.startswith('_CMD:b'):
                                        try:
                                            b64_data = all_cmds.split('b', 1)[1].rstrip("'")
                                            decoded = base64.b64decode(b64_data).decode('utf-8')
                                            outputs.append(decoded)
                                        except:
                                            pass

                                    last_cmd = value.get('last_cmd_response', '')
                                    if last_cmd and isinstance(last_cmd, str) and last_cmd.startswith('_CMD:b'):
                                        try:
                                            b64_data = last_cmd.split('b', 1)[1].rstrip("'")
                                            decoded = base64.b64decode(b64_data).decode('utf-8')
                                            if decoded not in outputs:
                                                outputs.append(decoded)
                                        except:
                                            pass

                # ⭐ 方法2: 从 all_cmds_response 字段提取（旧格式，直接在operation层）
                all_cmds_response = operation.get('all_cmds_response', '')
                if all_cmds_response and isinstance(all_cmds_response, str) and all_cmds_response.startswith('_CMD:b'):
                    try:
                        b64_data = all_cmds_response.split('b', 1)[1].rstrip("'")
                        decoded = base64.b64decode(b64_data).decode('utf-8')
                        if decoded not in outputs:
                            outputs.append(decoded)
                    except:
                        pass

                # ⭐ 方法3: 从 last_cmd_response 字段提取
                last_cmd_response = operation.get('last_cmd_response', '')
                if last_cmd_response and isinstance(last_cmd_response, str) and last_cmd_response.startswith('_CMD:b'):
                    try:
                        b64_data = last_cmd_response.split('b', 1)[1].rstrip("'")
                        decoded = base64.b64decode(b64_data).decode('utf-8')
                        if decoded not in outputs:
                            outputs.append(decoded)
                    except:
                        pass

            # 合并所有输出
            if outputs:
                return '\n\n'.join(outputs)

        except Exception as e:
            print(f"      ⚠️  提取设备输出失败: {e}")

        return ""

    def _extract_failures_from_result(self, run_result: Dict) -> list:
        """从运行结果中提取失败项（完整版，包含设备输出）"""

        failures = []

        try:
            # ⭐ 关键：从 return_info 中提取失败项
            data = run_result.get('data', {})
            if not isinstance(data, dict):
                return failures

            inner_data = data.get('data', {})
            if not isinstance(inner_data, dict):
                return failures

            # 获取 return_info（JSON 字符串）
            return_info_str = inner_data.get('return_info', '{}')
            return_info_obj = json.loads(return_info_str)

            # 检查整体结果
            if return_info_obj.get('Result') != 'FAIL':
                return failures  # 测试通过，没有失败项

            # ⭐ 遍历测试类，找到失败的步骤
            # return_info 结构: { "TestXXX": { "steps": [...] } }
            for test_class_name, test_class_data in return_info_obj.items():
                if not isinstance(test_class_data, dict):
                    continue

                steps = test_class_data.get('steps', [])
                if not isinstance(steps, list):
                    continue

                # 遍历每个步骤
                for step in steps:
                    if not isinstance(step, dict):
                        continue

                    # 检查步骤结果
                    step_result = step.get('Result', '')
                    if step_result != 'FAIL':
                        continue

                    # ⭐ 提取失败步骤信息
                    step_name = 'Unknown'

                    # 从 Title 中提取步骤名（支持 base64 解码）
                    # ⭐ 优先级：base64 编码 > 普通字符串
                    title_list = step.get('Title', [])
                    if title_list and len(title_list) > 0:
                        # Title 格式: ["STEPS", "_HTML:b'base64...'", ...]
                        import base64

                        # 第一步：查找并解码 base64 元素（优先级高）
                        for title_item in title_list:
                            if isinstance(title_item, str) and title_item.startswith('_HTML:b'):
                                try:
                                    b64_data = title_item.split('b', 1)[1].rstrip("'")
                                    decoded = base64.b64decode(b64_data).decode('utf-8')
                                    # base64 中可能包含完整信息，提取步骤名
                                    # 格式可能是 "test_step_x:描述" 或纯描述
                                    if ':' in decoded:
                                        step_name = decoded.split(':', 1)[0]
                                    else:
                                        step_name = decoded
                                    break  # 找到 base64 就 break
                                except:
                                    pass

                        # 第二步：如果没有找到 base64，使用普通字符串
                        if step_name == 'Unknown':
                            for title_item in title_list:
                                if isinstance(title_item, str) and not title_item.startswith('_HTML:'):
                                    step_name = title_item
                                    break

                    # ⭐ 提取设备输出（从 stepLists 中）
                    actual_output = self._extract_device_output_from_step(step)

                    # 提取检查命令名称和描述
                    check_command = 'Unknown'
                    check_description = ''
                    step_lists = step.get('stepLists', [])

                    if isinstance(step_lists, list):
                        for operation in step_lists:
                            if not isinstance(operation, dict):
                                continue

                            # 检查是否是 CheckCommand 操作
                            op_result = operation.get('Result', '')
                            if op_result != 'FAIL':
                                continue  # 只关注失败的操作

                            # 从 Title 中提取操作描述（支持 base64 解码）
                            # ⭐ 优先级：base64 编码 > 普通字符串
                            op_title = operation.get('Title', [])
                            if op_title and len(op_title) > 0:
                                import base64

                                # 第一步：查找并解码 base64 元素（优先级高）
                                for title_item in op_title:
                                    if isinstance(title_item, str) and title_item.startswith('_HTML:b'):
                                        try:
                                            b64_data = title_item.split('b', 1)[1].rstrip("'")
                                            decoded = base64.b64decode(b64_data).decode('utf-8')
                                            # 解码后通常包含完整的检查描述
                                            check_command = decoded
                                            if '检查项描述：' in decoded:
                                                parts = decoded.split('检查项描述：')
                                                if len(parts) > 1:
                                                    check_description = parts[1].strip()
                                            break  # 找到 base64 就 break
                                        except:
                                            pass

                                # 第二步：如果没有找到 base64，使用普通字符串
                                if check_command == 'Unknown':
                                    for title_item in op_title:
                                        if isinstance(title_item, str) and not title_item.startswith('_HTML:'):
                                            # 普通字符串
                                            if 'CheckCommand' in title_item or '检查' in title_item:
                                                check_command = title_item
                                                if '检查项描述：' in title_item:
                                                    parts = title_item.split('检查项描述：')
                                                    if len(parts) > 1:
                                                        check_description = parts[1].strip()
                                                break

                    failures.append({
                        'step_name': step_name,
                        'check_command': check_command,
                        'check_description': check_description,  # 添加检查项描述
                        'actual_output': actual_output,
                        'step_data': step  # 保存完整步骤数据供后续使用
                    })

        except (json.JSONDecodeError, TypeError, KeyError) as e:
            # 如果解析失败，尝试备用方法
            print(f"      ⚠️  解析 return_info 失败: {e}，尝试备用方法")
            return self._extract_failures_from_result_fallback(run_result)

        return failures

    def _extract_failures_from_result_fallback(self, run_result: Dict) -> list:
        """备用方法：从消息中提取失败项（当解析return_info失败时使用）"""

        failures = []

        if not run_result.get('success'):
            data = run_result.get('data', {})
            message = str(data.get('message', run_result.get('message', '')))

            import re

            # 模式1: CheckCommand 失败
            checkcommand_pattern = r'CheckCommand\s*[\'"](.*?)[\'"]\s*.*?\n.*?失败'
            for match in re.finditer(checkcommand_pattern, message):
                check_name = match.group(1)
                failures.append({
                    'step_name': 'Unknown',
                    'check_command': check_name,
                    'actual_output': self._extract_actual_output_from_message(message, check_name)
                })

            # 模式2: FAILED 关键字
            failed_pattern = r'FAILED\s+(test_\w+|def\s+(\w+))'
            for match in re.finditer(failed_pattern, message):
                step_name = match.group(1) or match.group(2)
                failures.append({
                    'step_name': step_name,
                    'check_command': 'Unknown',
                    'actual_output': self._extract_actual_output_from_message(message, step_name)
                })

            # 如果没有提取到具体的失败项，但整体失败，添加一个通用的失败项
            if not failures and 'FAIL' in message.upper():
                failures.append({
                    'step_name': 'Unknown',
                    'check_command': 'Unknown',
                    'actual_output': message[:1000]
                })

        return failures

    def _extract_actual_output_from_message(self, message: str, keyword: str) -> str:
        """从错误消息中提取实际设备输出"""

        import re

        # 尝试找到包含设备输出的部分
        # 通常在 "Expected:" 之后，或在 "Actual:" 之后
        patterns = [
            r'Actual:.*?\n(.*?)(?=\n\n|\nExpected|AssertionError|$)',
            r'实际输出:.*?\n(.*?)(?=\n\n|\n期望|AssertionError|$)',
            r'expect.*?\n.*?\n(.*?)(?=\n\n|AssertionError|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.DOTALL | re.IGNORECASE)
            if match:
                output = match.group(1).strip()
                if len(output) > 20:  # 确保输出有实质内容
                    return output[:2000]  # 限制长度

        # 如果没有找到，返回包含关键字的上下文
        if keyword in message:
            idx = message.find(keyword)
            start = max(0, idx - 200)
            end = min(len(message), idx + 800)
            return message[start:end]

        return message[:1000] if len(message) > 100 else message

    def _extract_test_intent(self, work_dir: str, failure: dict) -> dict:
        """提取测试意图"""

        yaml_file = os.path.join(work_dir, "test_case.yaml")
        if not os.path.exists(yaml_file):
            return {'is_clear': False}

        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                yaml_data = yaml.safe_load(f)
        except Exception as e:
            print(f"      ⚠️  读取YAML文件失败: {e}")
            return {'is_clear': False}

        # 查找匹配的verify项
        check_name = failure.get('check_command', '')

        tasks = yaml_data.get('tasks', [])
        for task in tasks:
            for verify in task.get('verify', []):
                verify_name = verify.get('name', '')
                # 精确匹配
                if check_name and check_name in verify_name:
                    return {
                        'is_clear': True,
                        'source': 'YAML',
                        'expect_match': verify.get('expect_match', []),
                        'expect_not_match': verify.get('expect_not_match', []),
                        'description': verify.get('description', '')
                    }

        # 如果没有找到精确匹配，尝试模糊匹配
        for task in tasks:
            for verify in task.get('verify', []):
                verify_name = verify.get('name', '')
                if verify_name:
                    # 提取verify_name中的关键字
                    keywords = re.findall(r'\w+', verify_name)
                    for kw in keywords:
                        if kw.lower() in str(check_name).lower():
                            return {
                                'is_clear': True,
                                'source': 'YAML (fuzzy match)',
                                'expect_match': verify.get('expect_match', []),
                                'expect_not_match': verify.get('expect_not_match', []),
                                'description': verify.get('description', '')
                            }

        return {'is_clear': False}

    def _check_potential_version_bug(self, work_dir: str, run_result: Dict) -> tuple:
        """
        检测是否为疑似版本bug

        Returns:
            (是否疑似bug, bug详细信息)
        """

        # 1. 提取失败项
        failures = self._extract_failures_from_result(run_result)

        if not failures:
            return False, None

        # 2. 初始化检测引擎
        engine = VersionBugDetectionEngine()

        # 3. 对每个失败项进行分析
        for failure in failures:
            # 3.1 提取测试意图
            test_intent = self._extract_test_intent(work_dir, failure)

            # 如果测试意图不明确，跳过检测
            if not test_intent['is_clear']:
                continue

            # 3.2 提取设备实际输出
            device_output = failure.get('actual_output', '')

            if not device_output or len(device_output.strip()) < 20:
                # 输出太少，可能是命令执行失败，跳过
                continue

            # 3.3 执行检测
            is_bug, detector_name, detail = engine.detect(test_intent, device_output)

            if is_bug:
                # 构造bug信息
                bug_info = {
                    'test_case': self._get_current_tc_id(work_dir),
                    'failure_step': failure.get('step_name', 'Unknown'),
                    'check_name': failure.get('check_command', 'Unknown'),
                    'detector_name': detector_name,
                    'test_intent': test_intent,
                    'device_output': device_output,
                    'detail': detail
                }
                return True, bug_info

        return False, None

    def _get_current_tc_id(self, work_dir: str) -> str:
        """从工作目录获取当前测试用例ID"""
        # 尝试从YAML中读取
        yaml_file = os.path.join(work_dir, "test_case.yaml")
        if os.path.exists(yaml_file):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    yaml_data = yaml.safe_load(f)
                return yaml_data.get('metadata', {}).get('test_case_id', 'Unknown')
            except:
                pass
        return 'Unknown'

    def _save_bug_report(self, work_dir: str, bug_info: dict):
        """保存bug报告"""

        report_file = os.path.join(work_dir, "VERSION_BUG_WARNING.md")

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write("# ⚠️ 疑似版本Bug警告\n\n")
                f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")

                f.write("## 📋 基本信息\n\n")
                f.write(f"- **测试用例**: {bug_info['test_case']}\n")
                f.write(f"- **失败步骤**: {bug_info['failure_step']}\n")
                f.write(f"- **验证点**: {bug_info['check_name']}\n")
                f.write(f"- **检测器**: {bug_info['detector_name']}\n\n")

                f.write("## 🎯 测试意图\n\n")
                intent = bug_info['test_intent']
                if intent.get('expect_match'):
                    f.write("**期望匹配**:\n")
                    for pattern in intent['expect_match']:
                        f.write(f"  - `{pattern}`\n")
                    f.write("\n")

                if intent.get('description'):
                    f.write(f"**描述**: {intent['description']}\n\n")

                f.write("## 📱 设备实际输出\n\n")
                f.write("```\n")
                output = bug_info['device_output']
                if len(output) > 500:
                    f.write(output[:500])
                    f.write("\n... (已截断)")
                else:
                    f.write(output)
                f.write("\n```\n\n")

                f.write("## 🔍 不匹配分析\n\n")
                f.write(f"{bug_info['detail']}\n\n")

                f.write("## 💡 结论\n\n")
                f.write("**设备输出与测试意图明显不一致，疑似被测版本存在Bug。**\n\n")
                f.write("### 建议\n\n")
                f.write("1. 人工确认测试意图是否正确\n")
                f.write("2. 确认被测版本是否支持该特性\n")
                f.write("3. 如确认是版本Bug，请记录到缺陷管理系统\n")
                f.write("4. 如确认是测试意图错误，请修改YAML后重新生成\n\n")

                f.write("**处理**: 脚本已保留原始测试意图，未进行自动修复。\n\n")

            print(f"\n    📄 Bug报告已保存: {report_file}")

        except Exception as e:
            print(f"    ⚠️  保存Bug报告失败: {e}")

    # ========================================================================
    # 语义评估相关方法
    # ========================================================================

    async def _semantic_evaluate(self, work_dir: str, run_result: dict, round_dir: str, tc_dir: str = None) -> dict:
        """
        使用语义裁判官评估失败原因

        Args:
            work_dir: 工作目录
            run_result: 运行结果
            round_dir: 轮次目录
            tc_dir: TC 子目录（模块级模式下用于查找配置文件）

        Returns:
            {
                "classification": "SCRIPT_ERROR" | "DEVICE_BUG" | "UNCERTAIN",
                "confidence": 0.0-1.0,
                "reasoning": "详细推理过程",
                "suggested_fix": "修复建议",
                "failure_step": "失败步骤名称"
            }
        """
        print(f"      🤖 调用语义裁判官进行分析...")

        # 1. 提取失败项
        failures = self._extract_failures_from_result(run_result)

        if not failures:
            # 没有失败项，返回UNCERTAIN
            return {
                "classification": "UNCERTAIN",
                "confidence": 0.0,
                "reasoning": "无法提取失败项",
                "suggested_fix": "",
                "failure_step": "Unknown"
            }

        # 2. 对第一个失败项进行评估（通常只有一个失败项）
        failure = failures[0]
        print(f"      📋 分析失败项: {failure.get('step_name', 'Unknown')}")

        # 3. 创建日志文件
        log_file = os.path.join(round_dir, "semantic_eval_log.json")

        # 4. 调用语义裁判
        try:
            evaluation = await self.semantic_evaluator.evaluate(
                work_dir=work_dir,
                tc_dir=tc_dir,
                failure=failure,
                run_result=run_result,
                log_file=log_file
            )

            # 添加失败步骤信息
            evaluation['failure_step'] = failure.get('step_name', 'Unknown')

            # 更新统计
            self.stats["semantic_evaluations"] += 1

            return evaluation

        except Exception as e:
            print(f"      ⚠️  语义评估失败: {e}")
            # 返回UNCERTAIN，让系统降级到规则检测器
            return {
                "classification": "UNCERTAIN",
                "confidence": 0.0,
                "reasoning": f"语义评估异常: {str(e)}",
                "suggested_fix": "",
                "failure_step": failure.get('step_name', 'Unknown'),
                "error": str(e)
            }

    def _parse_semantic_analysis(self, raw_response: str) -> dict:
        """
        从LLM的raw_response中提取结构化信息

        Args:
            raw_response: LLM的完整markdown响应

        Returns:
            {
                'test_purpose': '测试目的',
                'test_expectation': '测试预期',
                'device_output': '设备输出',
                'comparison_table': '对比表格',
                'key_findings': '关键发现'
            }
        """
        import re

        result = {}

        if not raw_response:
            return result

        try:
            # 1. 提取测试目的
            # 匹配格式：**测试目的**: xxx 或 测试目的: xxx
            purpose_patterns = [
                r'(?:\*\*)?测试目的(?:\*\*)?[：:]\s*(.+?)(?=\n\n|\n\*\*|\n- |$)',
                r'测试目的[：:]\s*\n+(.+?)(?=\n\n|\n\*\*|\n- |$)',
            ]
            for pattern in purpose_patterns:
                match = re.search(pattern, raw_response, re.DOTALL)
                if match:
                    purpose_text = match.group(1).strip()
                    # 清理多余的标记
                    purpose_text = re.sub(r'^\*\*|\*\*$', '', purpose_text)
                    if len(purpose_text) > 10 and len(purpose_text) < 500:
                        result['test_purpose'] = purpose_text
                        break

            # 2. 提取原始需求/测试预期（包含动作和预期）
            requirement_patterns = [
                r'(?:\*\*)?原始需求(?:\*\*)?[：:]\s*(.+?)(?=\n\n|\n\*\*验证方式|\n\*\*设备实际|\n### |\n## )',
                r'原始需求[：:]\s*\n+(.+?)(?=\n\n|\n\*\*|\n### |\n## )',
            ]
            for pattern in requirement_patterns:
                match = re.search(pattern, raw_response, re.DOTALL)
                if match:
                    req_text = match.group(1).strip()
                    # 清理多余的标记
                    req_text = re.sub(r'^\*\*|\*\*$', '', req_text)
                    if len(req_text) > 20:
                        result['test_expectation'] = req_text
                        break

            # 3. 提取设备实际回显（代码块）
            # 优先提取标记为"设备实际回显"后的代码块
            device_section_match = re.search(
                r'(?:\*\*)?设备实际回显(?:\*\*)?[：:]\s*(.+?)(?=\n\n|\n\*\*|\n### |\n## )',
                raw_response, re.DOTALL
            )
            if device_section_match:
                section_text = device_section_match.group(1)
                # 从该章节中提取代码块
                code_blocks = re.findall(r'```(?:bash)?\n(.*?)```', section_text, re.DOTALL)
                if code_blocks:
                    result['device_output'] = code_blocks[0].strip()
            else:
                # 如果没有找到专门的章节，提取所有代码块中最长的那个
                all_code_blocks = re.findall(r'```(?:bash)?\n(.*?)```', raw_response, re.DOTALL)
                if all_code_blocks:
                    # 选择最长的代码块（通常是设备输出）
                    longest_block = max(all_code_blocks, key=len)
                    if len(longest_block) > 50:
                        result['device_output'] = longest_block.strip()

            # 4. 提取对比表格（markdown表格）
            # 匹配包含"预期"和"实际"的表格
            table_pattern = r'(\|.+?\|[\n\r]+\|[-:\s|]+\|[\n\r]+(?:\|.+?\|[\n\r]+)+)'
            tables = re.findall(table_pattern, raw_response)

            for table in tables:
                # 检查表格是否包含关键词
                if '预期' in table or '实际' in table or '测试' in table:
                    result['comparison_table'] = table.strip()
                    break

            # 5. 提取关键发现（如果存在）
            findings_match = re.search(
                r'(?:\*\*)?关键发现(?:\*\*)?[：:]\s*(.+?)(?=\n\n|\n\*\*|\n### |\n## |\Z)',
                raw_response, re.DOTALL
            )
            if findings_match:
                findings_text = findings_match.group(1).strip()
                if len(findings_text) > 20:
                    result['key_findings'] = findings_text

        except Exception as e:
            print(f"    ⚠️  解析语义分析内容时出错: {e}")

        return result

    def _save_semantic_bug_report(self, work_dir: str, evaluation: dict):
        """
        保存语义裁判的bug报告（增强版）

        Args:
            work_dir: 工作目录
            evaluation: 语义评估结果（包含raw_response字段）
        """
        report_file = os.path.join(work_dir, "SEMANTIC_BUG_WARNING.md")

        try:
            # 获取raw_response（LLM的完整markdown响应）
            raw_response = evaluation.get('raw_response', '')

            # 解析结构化信息
            parsed_info = {}
            if raw_response:
                parsed_info = self._parse_semantic_analysis(raw_response)

            with open(report_file, 'w', encoding='utf-8') as f:
                f.write("# ⚠️ 语义裁判：设备Bug警告\n\n")
                f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")

                # 基本信息
                f.write("## 📋 基本信息\n\n")
                f.write(f"- **失败步骤**: {evaluation.get('failure_step', 'Unknown')}\n")
                f.write(f"- **分类**: {evaluation.get('classification', 'UNKNOWN')}\n")
                f.write(f"- **置信度**: {evaluation.get('confidence', 0.0):.2f}\n\n")

                # ========== 新增：结构化信息展示 ==========

                # 测试目的
                if parsed_info.get('test_purpose'):
                    f.write("## 🎯 测试目的\n\n")
                    f.write(f"{parsed_info['test_purpose']}\n\n")

                # 测试预期
                if parsed_info.get('test_expectation'):
                    f.write("## 📝 测试预期\n\n")
                    # 将多行文本格式化为markdown
                    expectation_text = parsed_info['test_expectation']
                    # 如果包含列表标记，保持原样；否则添加项目符号
                    if '- 动作' in expectation_text or '- 预期' in expectation_text:
                        f.write(f"{expectation_text}\n\n")
                    else:
                        f.write(f"{expectation_text}\n\n")

                # 设备实际回显
                if parsed_info.get('device_output'):
                    f.write("## 🖥️ 设备实际回显\n\n")
                    f.write("```\n")
                    f.write(f"{parsed_info['device_output']}\n")
                    f.write("```\n\n")

                # 对比表格
                if parsed_info.get('comparison_table'):
                    f.write("## 📊 预期vs实际对比\n\n")
                    f.write(f"{parsed_info['comparison_table']}\n\n")

                # 关键发现（如果存在）
                if parsed_info.get('key_findings'):
                    f.write("## 🔍 关键发现\n\n")
                    f.write(f"{parsed_info['key_findings']}\n\n")

                # ========== 结束：结构化信息展示 ==========

                # 语义分析结论
                f.write("## 🤖 语义分析结论\n\n")
                f.write(f"{evaluation.get('reasoning', '无')}\n\n")

                # 修复建议
                if evaluation.get('suggested_fix'):
                    f.write("## 💡 修复建议\n\n")
                    f.write(f"{evaluation['suggested_fix']}\n\n")

                # 结论和下一步
                f.write("## 📋 下一步\n\n")
                f.write("**语义裁判判定为设备Bug，建议人工介入。**\n\n")
                f.write("1. 检查设备是否真的存在Bug\n")
                f.write("2. 确认测试意图是否正确\n")
                f.write("3. 如确认是Bug，请记录到缺陷管理系统\n")
                f.write("4. 如确认是测试意图错误，请修改YAML后重新生成\n\n")

                f.write("**处理**: 脚本已保留原始测试意图，未进行自动修复。\n\n")

            print(f"\n    📄 语义Bug报告已保存: {report_file}")

            # 调试信息：显示提取的字段
            if parsed_info:
                print(f"    📊 从raw_response中提取到以下信息:")
                for key, value in parsed_info.items():
                    value_preview = (value[:50] + '...') if len(str(value)) > 50 else value
                    print(f"       - {key}: {value_preview}")

        except Exception as e:
            print(f"    ⚠️  保存语义Bug报告失败: {e}")
            import traceback
            traceback.print_exc()

    # ========================================================================
    # 增量检查模式相关方法
    # ========================================================================


    def _check_tc_completeness(self, tc_dir: str) -> dict:
        """
        检查测试用例目录的完整性

        Args:
            tc_dir: 测试用例目录路径

        Returns:
            {
                'complete': bool,           # 是否完整
                'files': dict,              # 文件状态
                'missing': list             # 缺少的文件列表
            }
        """
        # 必需文件列表
        required_files = [
            'conftest.py',
            'default.topox',
            'test_case.yaml',
            'test_case_0.py'
        ]

        file_status = {}
        missing_files = []

        for required_file in required_files:
            file_path = os.path.join(tc_dir, required_file)
            exists = os.path.exists(file_path)
            file_status[required_file] = exists

            if not exists:
                missing_files.append(required_file)

        is_complete = all(file_status.values())

        return {
            'complete': is_complete,
            'files': file_status,
            'missing': missing_files
        }

    def _print_tc_status(self, tc_dir: str, status: dict):
        """打印测试用例文件状态"""
        print(f"      📋 检查已存在文件...")

        for file_name, exists in status['files'].items():
            if exists:
                print(f"         ✅ {file_name} - 存在")
            else:
                print(f"         ❌ {file_name} - 不存在")

        if status['complete']:
            print(f"      ✅ 文件完整")
        else:
            print(f"      ⚠️  缺少文件: {', '.join(status['missing'])}")

    # ========================================================================
    # 重复目录检测和合并相关方法
    # ========================================================================

    def _check_duplicate_directories(self, output_dir: str) -> list:
        """
        检查输出目录中是否存在大小写不同的重复目录

        Returns:
            [
                {
                    "lower_name": "配置is-is发布缺省路由",
                    "variants": [
                        {"name": "配置is-is发布缺省路由", "path": "...", "tc_count": 1},
                        {"name": "配置IS-IS发布缺省路由", "path": "...", "tc_count": 12}
                    ],
                    "recommended": "配置IS-IS发布缺省路由"
                },
                ...
            ]
        """
        if not os.path.exists(output_dir):
            return []

        # 扫描所有目录
        dir_map = {}  # {lower_name: [(path, name), ...]}

        for item in os.listdir(output_dir):
            item_path = os.path.join(output_dir, item)
            if not os.path.isdir(item_path):
                continue

            lower_name = item.lower()
            if lower_name not in dir_map:
                dir_map[lower_name] = []
            dir_map[lower_name].append((item_path, item))

        # 检测重复（同一小写名称有多个变体）
        duplicates = []
        for lower_name, dirs_info in dir_map.items():
            if len(dirs_info) > 1:
                # 统计每个目录包含的测试用例数
                variants = []
                for path, name in dirs_info:
                    tc_count = len([d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))])
                    variants.append({
                        "name": name,
                        "path": path,
                        "tc_count": tc_count
                    })

                # 选择推荐名称（优先包含 "IS-IS" 大写的）
                recommended = self._select_standard_name([v["name"] for v in variants])

                duplicates.append({
                    "lower_name": lower_name,
                    "variants": variants,
                    "recommended": recommended
                })

        return duplicates

    def _select_standard_name(self, names: list) -> str:
        """
        从多个大小写变体中选择标准名称

        选择规则：
        1. 优先选择包含 "IS-IS"（大写）的
        2. 其次选择包含 "IPv4"/"IPv6" 的
        3. 最后按字母序选择第一个

        Args:
            names: 目录名列表

        Returns:
            标准目录名
        """
        # 优先选择包含 IS-IS 的
        for name in names:
            if 'IS-IS' in name:
                return name

        # 其次选择包含 IPv4/IPv6 的
        for name in names:
            if 'IPv' in name:
                return name

        # 默认返回第一个
        return names[0] if names else ""

    def _merge_duplicate_directories(self, output_dir: str) -> bool:
        """
        合并大小写不同的重复目录

        合并策略：
        1. 选择标准名称（通常是包含大写 IS-IS 的）
        2. 将其他变体的子目录移动到标准目录
        3. 删除空目录

        Returns:
            bool: 是否成功完成合并
        """
        duplicates = self._check_duplicate_directories(output_dir)

        if not duplicates:
            print(f"   ✅ 未发现重复目录")
            return True

        print(f"\n{'='*80}")
        print(f"⚠️  发现 {len(duplicates)} 组重复目录（大小写不同）")
        print(f"{'='*80}\n")

        all_success = True

        for dup in duplicates:
            print(f"📁 重复组: {dup['lower_name']}")
            print(f"   变体:")
            for v in dup['variants']:
                print(f"      - {v['name']} (包含 {v['tc_count']} 个测试用例)")
            print(f"   ✅ 推荐使用: {dup['recommended']}\n")

            recommended_path = os.path.join(output_dir, dup['recommended'])

            # 合并其他目录到推荐目录
            for variant in dup['variants']:
                if variant['name'] == dup['recommended']:
                    continue  # 跳过推荐目录本身

                print(f"   🔄 合并 {variant['name']} → {dup['recommended']}")

                # 移动子目录
                for tc_id in os.listdir(variant['path']):
                    src = os.path.join(variant['path'], tc_id)
                    dst = os.path.join(recommended_path, tc_id)

                    if os.path.exists(dst):
                        print(f"      ⚠️  跳过 {tc_id}（目标已存在）")
                    else:
                        try:
                            shutil.move(src, dst)
                            print(f"      ✅ 移动 {tc_id}")
                        except Exception as e:
                            print(f"      ❌ 移动 {tc_id} 失败: {e}")
                            all_success = False

                # 删除空目录
                try:
                    os.rmdir(variant['path'])
                    print(f"      🗑️  删除空目录 {variant['name']}\n")
                except Exception as e:
                    print(f"      ⚠️  无法删除目录 {variant['name']}: {e}\n")

        print(f"{'='*80}")
        if all_success:
            print(f"✅ 合并完成")
        else:
            print(f"⚠️  合并完成，但部分操作失败")
        print(f"{'='*80}\n")

        return all_success

    async def run_and_fix_until_pass(
        self,
        script_file: str,
        work_dir: str,
        topo_file: str,
        max_rounds: int = 10,
        rounds_history: list = None,  # ⭐ 新增：用于记录轮次历史
        tc_output_dir: str = None,  # ⭐ 新增：用例输出目录（用于存放轮次目录）
        tc_id: str = None,  # ⭐ 新增：测试用例ID（用于同步修复后的脚本）
        tc_dir: str = None  # ⭐ 新增：TC 子目录（用于查找配置文件）
    ) -> bool:
        """运行脚本并修复，直到通过或达到最大轮次

        方案2：环境复用模式
        - 在循环外部署一次环境
        - 所有修复轮次复用同一个环境
        - 在finally块中统一释放环境
        """

        # ⭐ 步骤0：保护模块级conftest.py（只读）
        # ⭐ 步骤0：保护模块级conftest.py（只读）
        conftest_path = os.path.join(work_dir, "conftest.py")
        conftest_original_mode = None
        if os.path.exists(conftest_path):
            # 备份原始权限
            conftest_original_mode = os.stat(conftest_path).st_mode

            # 设置为只读
            os.chmod(conftest_path, 0o444)
            print(f"    🔒 设置conftest.py为只读（保护模式）")

        # ⭐ 步骤1：在循环外部署环境（只部署一次）
        print(f"\n    🚀 部署测试环境（所有修复轮次将复用此环境）...")
        deploy_success = self._deploy_environment(topo_file)
        if not deploy_success:
            print(f"    ❌ 环境部署失败，无法继续")
            return False

        print(f"    ✅ 环境部署成功，executor_ip: {self.current_executor_ip}")
        print(f"    💡 后续所有修复轮次将复用此环境\n")

        try:
            # ⭐ 步骤2：修复循环（不复用环境，直接运行脚本）
            for round_num in range(1, max_rounds + 1):
                print(f"\n    🎯 第 {round_num}/{max_rounds} 轮运行测试...")

                # ⭐ 新增：创建轮次目录（0, 1, 2, ...）
                # 如果提供了tc_output_dir，轮次目录直接放在tc_output_dir下（如TC001/0, TC001/1）
                # 否则放在work_dir/.rounds/下（兼容旧逻辑）
                if tc_output_dir:
                    # 模块级模式：轮次目录直接在用例子目录下（0, 1, 2...）
                    round_dir = os.path.join(tc_output_dir, str(round_num - 1))
                else:
                    # 非模块级模式：轮次目录在.rounds子目录下
                    round_base_dir = os.path.join(work_dir, ".rounds")
                    os.makedirs(round_base_dir, exist_ok=True)
                    round_dir = os.path.join(round_base_dir, str(round_num - 1))
                os.makedirs(round_dir, exist_ok=True)

                # ⭐ 新增：创建空的 __init__.py 使轮次目录成为Python包
                round_init = os.path.join(round_dir, "__init__.py")
                if not os.path.exists(round_init):
                    with open(round_init, 'w', encoding='utf-8') as f:
                        f.write('\n')

                # ⭐ 新增：保存脚本快照到轮次目录
                import shutil
                script_snapshot = os.path.join(round_dir, "test_case_0.py")
                conftest_snapshot = os.path.join(round_dir, "conftest.py")

                # ⭐ 修复：先删除旧快照（避免只读文件覆盖失败）
                if os.path.exists(script_file):
                    if os.path.exists(script_snapshot):
                        os.remove(script_snapshot)  # 可删除只读文件
                    shutil.copy2(script_file, script_snapshot)
                    print(f"      📸 保存脚本快照: {os.path.basename(script_snapshot)}")

                conftest_path = os.path.join(work_dir, "conftest.py")
                if os.path.exists(conftest_path):
                    if os.path.exists(conftest_snapshot):
                        os.remove(conftest_snapshot)  # 可删除只读文件
                    shutil.copy2(conftest_path, conftest_snapshot)
                    print(f"      📸 保存conftest快照: {os.path.basename(conftest_snapshot)}")

                # ⭐ 修改：只复制 conftest.py 和 default.topox 到轮次目录
                # 不复制 test_case.yaml，因为配置文件在 TC 目录（tc_dir），不随轮次变化
                required_files = ['conftest.py', 'default.topox']
                for file_name in required_files:
                    src_file = os.path.join(work_dir, file_name)
                    dst_file = os.path.join(round_dir, file_name)
                    if os.path.exists(src_file) and not os.path.exists(dst_file):
                        shutil.copy2(src_file, dst_file)
                        print(f"      📋 复制必要文件到round_dir: {file_name}")

                # ⭐ 修改：运行脚本（不复用环境，传入已有的executor_ip）
                result = self._run_script_with_executor(
                    script_file,
                    work_dir,
                    self.current_executor_ip,
                    round_dir
                )

                # 检查是否通过
                if self._is_test_passed(result):
                    # 测试功能通过后，进一步检查配置是否已清理干净
                    config_cleanup_result = self._check_config_cleanup(round_dir)
                    if config_cleanup_result:
                        cleanup_error_msg = self._format_config_cleanup_error(config_cleanup_result)
                        print(f"    ⚠️  测试通过但配置未清除！")
                        print(cleanup_error_msg)
                        # ⭐ 统计配置清理错误
                        self.stats["config_cleanup_errors"] += 1
                        # 将配置清理错误注入result，使后续修复流程可以识别
                        if 'errors' not in result or not isinstance(result.get('errors'), list):
                            result['errors'] = []
                        result['errors'].append({
                            'type': 'config_cleanup',
                            'message': cleanup_error_msg
                        })
                        # 设置结果为失败，触发修复流程
                        result['return_info'] = result.get('return_info', {})
                        if isinstance(result.get('return_info'), dict):
                            result['return_info']['Result'] = 'FAIL'
                    else:
                        print(f"    ✅ 测试通过！")
                        # ⭐ 记录本轮历史（测试通过）
                        if rounds_history is not None:
                            rounds_history.append({
                                'round': round_num - 1,
                                'status': 'passed',
                                'error': None,
                                'error_type': None,
                            })
                        return True

                # ⭐ 新增：在修复前先回滚配置（清除上一轮的配置残留）
                print(f"    🧹 修复前回滚配置...")
                rollback_before_fix = self._rollback_config(self.current_executor_ip)

                # 分析错误
                print(f"    ⚠️  测试未通过，分析错误...")
                result_json_path = os.path.join(round_dir, "result.json")
                error_summary = self._extract_error_summary(result, result_json_path)

                if not error_summary:
                    print(f"    ⚠️  无法提取错误信息，停止修复")
                    break

                # 确保 error_summary 是字符串类型
                error_str = str(error_summary) if error_summary else "未知错误"
                print(f"    📋 错误摘要: {error_str[:200]}...")

                # 初始化外部错误重试计数器（如果还没有）
                if not hasattr(self, 'external_retry_count'):
                    self.external_retry_count = 0

                # 检查是否是外部错误（需要重试）
                if self._is_external_error(error_str):
                    self.external_retry_count += 1
                    max_external_retries = 5

                    if self.external_retry_count > max_external_retries:
                        print(f"    ❌ 外部错误持续发生（已重试 {max_external_retries} 次），停止修复")
                        print(f"    💡 建议：检查执行机状态或网络连接")
                        break

                    print(f"    ⚠️  外部资源错误（第 {self.external_retry_count}/{max_external_retries} 次）")
                    print(f"    📋 错误详情: {error_str}")

                    # 释放当前执行机并重新申请
                    print(f"    🔄 释放当前执行机并重新申请...")

                    # 1. 释放当前执行机
                    if self.current_executor_ip:
                        print(f"      🧹 释放执行机: {self.current_executor_ip}")
                        try:
                            undeploy_result = undeploy_environment(executor_ip=self.current_executor_ip)
                            if undeploy_result.get("success"):
                                print(f"      ✅ 执行机已释放")
                            else:
                                print(f"      ⚠️  释放执行机失败: {undeploy_result.get('error')}")
                        except Exception as e:
                            print(f"      ⚠️  释放执行机异常: {e}")

                        # 清空当前执行机IP
                        self.current_executor_ip = ""

                    # 2. 重新申请执行机（部署环境）
                    print(f"      📤 重新部署环境...")
                    topo_file = self._find_topo_file(work_dir)
                    if topo_file:
                        redeploy_success = self._deploy_environment(topo_file)
                        if not redeploy_success:
                            print(f"      ❌ 重新部署环境失败，继续尝试...")
                            import time
                            time.sleep(5)
                            # 继续当前轮次（会再次进入外部错误处理）
                            continue
                        print(f"      ✅ 环境已重新部署，executor_ip: {self.current_executor_ip}")
                    else:
                        print(f"      ⚠️  未找到 topox 文件，使用等待重试方式")
                        import time
                        time.sleep(30)

                    # 重置计数器，继续当前轮次
                    continue

                # 重置外部错误计数器（成功进入修复流程）
                self.external_retry_count = 0

                # ⭐ 新增：分析失败原因（优先使用语义裁判官）
                print(f"    🔍 分析失败原因...")

                # 优先使用语义裁判官
                if self.enable_semantic_evaluator:
                    evaluation = await self._semantic_evaluate(work_dir, result, round_dir, tc_dir)

                    if is_device_bug(evaluation):
                        # 确认是设备Bug，停止修复
                        print(f"\n{'='*60}")
                        print(f"    ⚠️  语义裁判：检测到设备Bug，停止自动修复")
                        print(f"{'='*60}")
                        print(f"    📋 失败步骤: {evaluation.get('failure_step', 'Unknown')}")
                        print(f"    🎯 置信度: {evaluation.get('confidence', 0.0):.2f}")
                        print(f"    💡 推理: {evaluation.get('reasoning', '无')[:200]}...")
                        print(f"{'='*60}\n")

                        # 保存语义裁判的bug报告
                        # 优先保存到tc_output_dir（用例子目录），如果为空则保存到work_dir
                        bug_dir = tc_output_dir if tc_output_dir else work_dir
                        self._save_semantic_bug_report(bug_dir, evaluation)
                        self.stats["semantic_device_bugs"] += 1

                        return False

                    elif is_script_error(evaluation):
                        # 脚本问题，继续修复
                        print(f"    ✅ 语义裁判：判定为脚本问题（置信度: {evaluation.get('confidence', 0.0):.2f}）")
                        print(f"    💡 推理: {evaluation.get('reasoning', '无')[:100]}...")

                        # ⭐ 处理语义裁判的建议
                        suggested_fix = evaluation.get('suggested_fix', '')

                        # 1. 打印给人看的建议（描述性文本）
                        if suggested_fix:
                            # 如果suggested_fix是结构化对象（字典），转换为可读文本
                            if isinstance(suggested_fix, dict):
                                fix_text = f"""
{suggested_fix.get('fix_type', 'unknown')}: {suggested_fix.get('target_file', 'unknown')}
位置: {suggested_fix.get('target_location', 'unknown')}
说明: {suggested_fix.get('explanation', '无')}
""".strip()
                                print(f"    🔧 修复建议: {fix_text[:200]}...")

                                # 2. 将建议添加到error_summary中（给人读的）
                                if error_summary:
                                    error_summary = f"{error_summary}\n\n语义裁判建议：\n{fix_text}"
                                else:
                                    error_summary = f"语义裁判建议：\n{fix_text}"
                            else:
                                # 兼容旧格式（suggested_fix是字符串）
                                print(f"    🔧 修复建议: {suggested_fix[:100]}...")
                                if error_summary:
                                    error_summary = f"{error_summary}\n\n语义裁判建议：\n{suggested_fix}"
                                else:
                                    error_summary = f"语义裁判建议：\n{suggested_fix}"

                        self.stats["semantic_script_errors"] += 1

                        # 继续执行修复流程（不return）

                    elif is_uncertain(evaluation):
                        # 不确定，降级到规则检测器
                        print(f"    ⚠️  语义裁判：无法确定（置信度: {evaluation.get('confidence', 0.0):.2f}），降级到规则检测器")
                        self.stats["semantic_uncertain"] += 1

                        # 调用规则检测器
                        is_bug, bug_info = self._check_potential_version_bug(work_dir, result)

                        if is_bug:
                            # 疑似版本bug，停止修复
                            print(f"\n{'='*60}")
                            print(f"    ⚠️  规则检测器：检测到疑似版本Bug，停止自动修复")
                            print(f"{'='*60}")
                            print(f"    📋 失败步骤: {bug_info['failure_step']}")
                            print(f"    🔍 检测器: {bug_info['detector_name']}")
                            print(f"    📝 {bug_info['detail']}")
                            print(f"{'='*60}\n")

                            # 保存bug报告
                            self._save_bug_report(work_dir, bug_info)

                            return False
                        else:
                            # 规则检测器也没有检测到bug，继续修复
                            print(f"    ✅ 规则检测器：未检测到Bug，继续修复")

                else:
                    # 未启用语义裁判，使用规则检测器
                    is_bug, bug_info = self._check_potential_version_bug(work_dir, result)

                    if is_bug:
                        # 疑似版本bug，停止修复
                        print(f"\n{'='*60}")
                        print(f"    ⚠️  检测到疑似版本Bug，停止自动修复")
                        print(f"{'='*60}")
                        print(f"    📋 失败步骤: {bug_info['failure_step']}")
                        print(f"    🔍 检测器: {bug_info['detector_name']}")
                        print(f"    📝 {bug_info['detail']}")
                        print(f"{'='*60}\n")

                        # 保存bug报告
                        self._save_bug_report(work_dir, bug_info)

                        # 返回失败（但不继续修复）
                        return False

                # ⭐ 记录本轮历史（测试失败）
                if rounds_history is not None:
                    error_str = str(error_summary) if error_summary else "未知错误"
                    round_info = {
                        'round': round_num - 1,
                        'status': 'failed',
                        'error': error_str[:100] if error_str else '未知错误',
                        'error_type': 'test_failed',
                    }
                    rounds_history.append(round_info)

                # 调用script-fix skill（传入 round_dir 用于保存日志）
                print(f"    🔧 尝试修复...")
                fix_success = await self._call_script_fix_skill(
                    script_file,
                    error_summary,
                    work_dir,
                    round_dir,  # ⭐ 新增参数
                    tc_id,  # ⭐ 传递tc_id用于同步修复后的脚本
                    tc_output_dir,  # ⭐ 传递tc_output_dir用于构建主脚本路径
                    tc_dir  # ⭐ 传递tc_dir用于查找配置文件
                )

                if not fix_success:
                    print(f"    ❌ 修复失败，但继续尝试...")

                # ⭐ 修改：修复后再次回滚配置（确保下一轮运行时环境干净）
                print(f"    🧹 修复后回滚配置...")
                rollback_after_fix = self._rollback_config(self.current_executor_ip)

                if not rollback_after_fix:
                    print(f"    ⚠️  回滚失败，但继续尝试...")

            print(f"    ❌ 已达到最大轮次 {max_rounds}，停止修复")
            return False

        finally:
            # ⭐ 清理：恢复conftest.py的权限
            if conftest_original_mode is not None and os.path.exists(conftest_path):
                os.chmod(conftest_path, conftest_original_mode)
                print(f"    🔓 恢复conftest.py的权限")

            # ✅ 新增：带重试机制的清理
            if self.current_executor_ip:
                await self._cleanup_environment_with_retry()

    # ✅ 新增：带重试机制的清理方法
    async def _cleanup_environment_with_retry(self):
        """清理测试环境（带重试机制）"""
        if not self.current_executor_ip:
            return

        max_retries = 3  # 最多重试3次
        retry_delay = 5  # 重试延迟5秒

        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"\n    🔄 清理重试 {attempt}/{max_retries - 1}...")
                    await asyncio.sleep(retry_delay)
                else:
                    print(f"\n    🧹 清理测试环境...")

                undeploy_result = undeploy_environment(executor_ip=self.current_executor_ip)

                # 🔍 调试日志：打印返回值
                print(f"    🔍 [DEBUG] undeploy_result keys: {list(undeploy_result.keys())}")
                print(f"    🔍 [DEBUG] undeploy_result['success']: {undeploy_result.get('success')}")
                print(f"    🔍 [DEBUG] undeploy_result type: {type(undeploy_result)}")

                if undeploy_result.get("success"):
                    print(f"    ✅ 环境清理成功")
                    self.current_executor_ip = ""  # 清空IP
                    return  # 成功，直接返回
                else:
                    error_msg = undeploy_result.get('error', 'Unknown error')
                    print(f"    ⚠️  环境清理失败: {error_msg}")

                    # 最后一次尝试仍然失败
                    if attempt == max_retries - 1:
                        print(f"    ❌ 已达到最大重试次数，清理失败")
                        self._log_uncleaned_environment()
                    else:
                        print(f"    ⏳ {retry_delay}秒后重试...")

            except Exception as e:
                print(f"    ⚠️  清理异常: {e}")

                # 最后一次尝试仍然失败
                if attempt == max_retries - 1:
                    print(f"    ❌ 已达到最大重试次数，清理失败")
                    self._log_uncleaned_environment()
                else:
                    print(f"    ⏳ {retry_delay}秒后重试...")

    # ✅ 新增：同步版本的清理方法（带重试机制，用于信号处理器）
    def _cleanup_environment_sync_with_retry(self, context_hint=""):
        """清理测试环境（同步版本，带重试机制，用于信号处理器）

        Args:
            context_hint: 上下文提示（如"[signal]"），用于日志打印
        """
        if not self.current_executor_ip:
            return

        max_retries = 3  # 最多重试3次
        retry_delay = 5  # 重试延迟5秒

        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"\n    🔄 清理重试 {attempt}/{max_retries - 1}...")
                    import time
                    time.sleep(retry_delay)
                else:
                    print(f"\n    🧹 {context_hint}清理测试环境...")

                undeploy_result = undeploy_environment(executor_ip=self.current_executor_ip)

                # 🔍 调试日志：打印返回值
                print(f"    🔍 [DEBUG] undeploy_result keys: {list(undeploy_result.keys())}")
                print(f"    🔍 [DEBUG] undeploy_result['success']: {undeploy_result.get('success')}")
                print(f"    🔍 [DEBUG] undeploy_result type: {type(undeploy_result)}")

                if undeploy_result.get("success"):
                    print(f"    ✅ {context_hint}环境清理成功")
                    self.current_executor_ip = ""  # 清空IP
                    return  # 成功，直接返回
                else:
                    error_msg = undeploy_result.get('error', 'Unknown error')
                    print(f"    ⚠️  {context_hint}环境清理失败: {error_msg}")

                    # 最后一次尝试仍然失败
                    if attempt == max_retries - 1:
                        print(f"    ❌ {context_hint}已达到最大重试次数，清理失败")
                        self._log_uncleaned_environment()
                    else:
                        print(f"    ⏳ {retry_delay}秒后重试...")

            except Exception as e:
                print(f"    ⚠️  {context_hint}清理异常: {e}")

                # 最后一次尝试仍然失败
                if attempt == max_retries - 1:
                    print(f"    ❌ {context_hint}已达到最大重试次数，清理失败")
                    self._log_uncleaned_environment()
                else:
                    print(f"    ⏳ {retry_delay}秒后重试...")

    # ✅ 新增：atexit清理函数（同步版本）
    def _atexit_cleanup(self):
        """程序退出时的清理函数（同步版本）"""
        if self.current_executor_ip:
            # ⭐ 改进：使用带重试机制的清理方法
            self._cleanup_environment_sync_with_retry(context_hint="[atexit]")

    # ✅ 新增：记录未清理的环境
    def _log_uncleaned_environment(self):
        """记录未清理的环境到文件"""
        try:
            log_file = os.path.join(os.path.expanduser("~"), "uncleaned_environments.log")
            timestamp = datetime.now().isoformat()

            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"{timestamp} - executor_ip: {self.current_executor_ip}\n")

            print(f"    📝 已记录到: {log_file}")
            print(f"    💡 请手动清理: python -c \"from example_undeploy import undeploy_environment; undeploy_environment('{self.current_executor_ip}')\"")
        except Exception as e:
            print(f"    ⚠️  记录失败: {e}")

    # ✅ 新增：注册信号处理器
    def _register_signal_handlers(self):
        """注册信号处理器（只注册一次）"""
        # 防止重复注册
        if PipelineYAMLToScriptProcessor._signal_handler_registered:
            return

        def signal_handler(signum, frame):
            """处理中断信号"""
            if not PipelineYAMLToScriptProcessor._signal_handler_registered:
                return

            PipelineYAMLToScriptProcessor._signal_handler_registered = False  # 防止多次触发
            print(f"\n\n⚠️  接收到信号 {signum}，正在清理环境...")

            # ⭐ 改进：使用带重试机制的清理方法
            if self.current_executor_ip:
                print(f"    📍 当前executor_ip: {self.current_executor_ip}")
                self._cleanup_environment_sync_with_retry(context_hint="[signal]")

            sys.exit(1)

        # 注册信号处理器
        try:
            signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
            signal.signal(signal.SIGTERM, signal_handler)  # kill命令
            PipelineYAMLToScriptProcessor._signal_handler_registered = True
        except Exception as e:
            print(f"⚠️  信号处理器注册失败: {e}")

    def _deploy_environment(self, topo_file: str) -> bool:
        """部署测试环境（只部署一次）

        Args:
            topo_file: topox文件路径

        Returns:
            bool: 部署是否成功
        """

        # 检查 version_path
        if not self.version_path:
            print(f"    ⚠️  未配置版本路径（--version-path），无法部署环境")
            return False

        if not os.path.exists(topo_file):
            print(f"    ⚠️  topox文件不存在，无法部署环境")
            return False

        try:
            print(f"      📤 上传topox并部署...")
            topo_env = upload_topox_and_deploy(
                topox_file_path=topo_file,
                version_path=self.version_path,
                device_type="simware9cen"
            )

            # 检查返回值类型
            if not isinstance(topo_env, dict):
                print(f"      ❌ 部署失败：返回值类型错误 {type(topo_env)}")
                return False

            # 检查部署是否成功
            if not topo_env.get("success"):
                error_msg = topo_env.get('error', 'Unknown error')
                print(f"      ❌ 部署失败: {error_msg}")
                return False

            # 按照嵌套层级获取 executor_ip
            itc_env_config = topo_env.get("data", {})

            # 检查 status
            itc_env_config_status = itc_env_config.get("status", "")

            if itc_env_config_status == "error":
                error_msg = itc_env_config.get("message", "")
                print(f"      ❌ 环境部署错误: {error_msg}")
                return False

            # 获取嵌套的 data.data.return_info
            itc_env_config_data = itc_env_config.get("data", {})

            # ⭐ 新增：打印调试信息
            print(f"      🔍 调试信息:")
            print(f"         itc_env_config 类型: {type(itc_env_config)}")
            print(f"         itc_env_config_data 类型: {type(itc_env_config_data)}")
            print(f"         itc_env_config_data 内容: {itc_env_config_data}")
            print(f"         itc_env_config_data 中的键: {list(itc_env_config_data.keys()) if isinstance(itc_env_config_data, dict) else 'N/A'}")

            if not isinstance(itc_env_config_data, dict):
                print(f"      ❌ 部署失败：data.data 不是字典类型")
                return False

            return_info = itc_env_config_data.get("return_info", {})
            if not isinstance(return_info, dict):
                print(f"      ❌ 部署失败：return_info 不是字典类型")
                return False

            # 使用正确的字段名 "executorip"
            executor_ip = return_info.get("executorip", "")

            if not executor_ip:
                print(f"      ❌ 部署失败：未获取到executor_ip")
                print(f"      📋 调试信息:")
                print(f"         itc_env_config: {itc_env_config}")
                print(f"         itc_env_config_data: {itc_env_config_data}")
                print(f"         return_info: {return_info}")
                return False

            # 保存 executor_ip 到实例变量
            self.current_executor_ip = executor_ip
            return True

        except asyncio.CancelledError:  # ✅ 新增：捕获取消异常
            print(f"      ⚠️  部署被取消")

            # ✅ 新增：如果已获取到executor_ip，尝试清理
            if executor_ip:
                print(f"      🧹 尝试清理部分部署的环境...")
                try:
                    undeploy_result = undeploy_environment(executor_ip=executor_ip)
                    if undeploy_result.get("success"):
                        print(f"      ✅ 部分环境已清理")
                    else:
                        print(f"      ⚠️  清理失败: {undeploy_result.get('error')}")
                except Exception as cleanup_error:
                    print(f"      ⚠️  清理异常: {cleanup_error}")

            return False

        except Exception as e:
            print(f"      ❌ 部署异常: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _is_environment_not_ready_error(self, run_result: Dict) -> bool:
        """检测是否是环境未就绪错误

        Args:
            run_result: upload_scripts_and_run 的返回值

        Returns:
            bool: 是否是环境未就绪错误
        """
        if not isinstance(run_result, dict):
            return False

        # 检查是否成功
        if run_result.get("success"):
            return False

        # 获取错误信息
        data = run_result.get("data", {})
        message = str(data.get("message", run_result.get("message", "")))

        # 检测环境未就绪的错误特征

        # 1. 拓扑映射失败（tbdx文件未生成）
        if "拓扑映射" in message and "失败" in message:
            return True

        # 2. 500 Internal Server Error（后端环境未就绪）
        if "500 Internal Server Error" in message:
            return True

        # 3. 环境未部署
        if "环境未部署" in message:
            return True

        # 4. RuntimeError 相关错误
        if "RuntimeError" in message:
            return True

        # 5. 连接错误（可能设备未启动）
        if "ConnectionError" in message or "连接失败" in message:
            return True

        # 6. return_info 中的错误
        inner_data = data.get("data", {})
        return_info = inner_data.get("return_info", "")
        if return_info:
            return_info_str = str(return_info)
            if "拓扑映射" in return_info_str and "失败" in return_info_str:
                return True
            if "RuntimeError" in return_info_str:
                return True

        return False

    def _run_script_with_executor(
        self,
        script_file: str,
        work_dir: str,
        executor_ip: str,
        round_dir: str
    ) -> Dict:
        """运行脚本（不复用环境，使用已有的executor_ip）

        方案3：添加重试机制，处理环境未就绪的情况

        Args:
            script_file: 脚本文件路径
            work_dir: 工作目录
            executor_ip: 执行机IP（已有环境）
            round_dir: 轮次目录

        Returns:
            Dict: 运行结果
        """

        # ⭐ 新增：重试机制参数
        max_retries = 3
        retry_wait_seconds = 30

        try:
            # 构建上传文件列表
            scripts_list = []
            scripts_list.append(script_file)  # test_case_0.py

            # 添加 conftest.py
            conftest_path = os.path.join(work_dir, "conftest.py")
            if os.path.exists(conftest_path):
                scripts_list.append(conftest_path)

            # 添加 topox
            topo_path = os.path.join(work_dir, "default.topox")
            if os.path.exists(topo_path):
                scripts_list.append(topo_path)

            print(f"      📦 上传文件数量: {len(scripts_list)}")
            for i, f in enumerate(scripts_list, 1):
                file_size = os.path.getsize(f) if os.path.exists(f) else 0
                print(f"         {i}. {os.path.basename(f)} ({file_size} 字节)")

            # ⭐ 修改：添加重试循环
            for retry in range(max_retries):
                if retry > 0:
                    print(f"      🔄 第 {retry + 1}/{max_retries} 次尝试...")

                print(f"      ▶️  运行测试脚本...")

                run_result = upload_scripts_and_run(
                    script_files=scripts_list,
                    executor_ip=executor_ip
                )

                # ⭐ 检查是否是环境未就绪错误
                if self._is_environment_not_ready_error(run_result):
                    if retry < max_retries - 1:
                        print(f"      ⚠️  检测到环境未就绪错误")
                        print(f"      ⏳ 等待 {retry_wait_seconds} 秒后重试...")
                        import time
                        time.sleep(retry_wait_seconds)
                        continue
                    else:
                        print(f"      ❌ 已达到最大重试次数 ({max_retries})，环境仍未就绪")
                else:
                    # 不是环境未就绪错误，退出重试循环
                    break

            # 保存结果到轮次目录
            round_result_file = os.path.join(round_dir, "result.json")
            with open(round_result_file, "w", encoding='utf-8') as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)
            print(f"      💾 保存运行结果: {os.path.basename(round_dir)}/result.json")

            # ⭐ 新增：生成人类可读的Markdown报告
            md_file = os.path.join(round_dir, "run_result.md")
            try:
                self._generate_run_result_md(run_result, md_file)
                print(f"      📄 Markdown报告已生成: {os.path.basename(md_file)}")
            except Exception as e:
                print(f"      ⚠️  生成Markdown报告失败: {e}")

            # ⭐ 新增：从SMB共享下载测试日志
            try:
                self._download_logs_from_smb(run_result, round_dir)
            except Exception as e:
                print(f"      ⚠️  日志下载异常: {e}")

            # 保存最新结果到工作区根目录
            workspace_result_file = os.path.join(work_dir, "result.json")
            with open(workspace_result_file, "w", encoding='utf-8') as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)

            return run_result

        except Exception as e:
            print(f"      ❌ 运行失败: {e}")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"运行失败: {e}"}

    def _run_script(self, script_file: str, work_dir: str, topo_file: str, round_dir: str) -> Dict:
        """运行脚本"""

        # 检查 version_path
        if not self.version_path:
            print(f"    ⚠️  未配置版本路径（--version-path），跳过运行")
            return {"success": False, "message": "未配置版本路径"}

        if not os.path.exists(topo_file):
            print(f"    ⚠️  topox文件不存在，跳过运行")
            return {"success": False, "message": "topox文件不存在"}

        try:
            print(f"      🚀 部署测试环境...")
            topo_env = upload_topox_and_deploy(
                topox_file_path=topo_file,
                version_path=self.version_path,
                device_type="simware9cen"
            )

            # 检查返回值类型
            if not isinstance(topo_env, dict):
                print(f"      ❌ 部署失败：返回值类型错误 {type(topo_env)}")
                return {"success": False, "message": f"返回值类型错误: {type(topo_env)}"}

            # 检查部署是否成功
            if not topo_env.get("success"):
                error_msg = topo_env.get('error', 'Unknown error')
                print(f"      ❌ 部署失败: {error_msg}")
                return {"success": False, "message": f"部署失败: {error_msg}"}

            # ⭐ 修复：按照嵌套层级获取 executor_ip（参考 main.py）
            itc_env_config = topo_env.get("data", {})

            # 检查 status
            itc_env_config_status = itc_env_config.get("status", "")

            if itc_env_config_status == "error":
                error_msg = itc_env_config.get("message", "")
                print(f"      ❌ 环境部署错误: {error_msg}")
                return {"success": False, "message": f"环境部署错误: {error_msg}"}

            # ⭐ 关键修复：获取嵌套的 data.data.return_info
            itc_env_config_data = itc_env_config.get("data", {})

            # ⭐ 新增：打印调试信息
            print(f"      🔍 调试信息:")
            print(f"         itc_env_config 类型: {type(itc_env_config)}")
            print(f"         itc_env_config_data 类型: {type(itc_env_config_data)}")
            print(f"         itc_env_config_data 内容: {itc_env_config_data}")
            print(f"         itc_env_config_data 中的键: {list(itc_env_config_data.keys()) if isinstance(itc_env_config_data, dict) else 'N/A'}")

            if not isinstance(itc_env_config_data, dict):
                print(f"      ❌ 部署失败：data.data 不是字典类型")
                return {"success": False, "message": "data.data 不是字典类型"}

            return_info = itc_env_config_data.get("return_info", {})
            if not isinstance(return_info, dict):
                print(f"      ❌ 部署失败：return_info 不是字典类型")
                return {"success": False, "message": "return_info 不是字典类型"}

            # ⭐ 关键修复：使用正确的字段名 "executorip"（不是 "executor_ip"）
            executor_ip = return_info.get("executorip", "")

            if not executor_ip:
                print(f"      ❌ 部署失败：未获取到executor_ip")
                print(f"      📋 调试信息:")
                print(f"         itc_env_config: {itc_env_config}")
                print(f"         itc_env_config_data: {itc_env_config_data}")
                print(f"         return_info: {return_info}")
                return {"success": False, "message": "未获取到executor_ip"}

            print(f"      ✅ 部署成功，executor_ip: {executor_ip}")

            # ⭐ 新增：保存 executor_ip，用于后续环境清理
            self.current_executor_ip = executor_ip

        except Exception as e:
            print(f"      ❌ 部署失败: {e}")
            return {"success": False, "message": f"部署失败: {e}"}

        # 运行脚本
        try:
            print(f"      ▶️  运行测试脚本...")

            # ⭐ 修改：构建上传文件列表（与 main_script.py 保持一致）
            scripts_list = []
            scripts_list.append(script_file)  # test_case_0.py

            # 添加 conftest.py
            conftest_path = os.path.join(work_dir, "conftest.py")
            if os.path.exists(conftest_path):
                scripts_list.append(conftest_path)

            # 添加 topox
            topo_path = os.path.join(work_dir, "default.topox")
            if os.path.exists(topo_path):
                scripts_list.append(topo_path)

            print(f"      📦 上传文件数量: {len(scripts_list)}")
            for i, f in enumerate(scripts_list, 1):
                file_size = os.path.getsize(f) if os.path.exists(f) else 0
                print(f"         {i}. {os.path.basename(f)} ({file_size} 字节)")

            run_result = upload_scripts_and_run(
                script_files=scripts_list,  # ← 修改为 scripts_list（包含所有文件）
                executor_ip=executor_ip
            )

            # ⭐ 修改：保存结果到轮次目录（与 main_script.py 保持一致）
            round_result_file = os.path.join(round_dir, "result.json")
            with open(round_result_file, "w", encoding='utf-8') as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)
            print(f"      💾 保存运行结果: {os.path.basename(round_dir)}/result.json")

            # ⭐ 新增：生成人类可读的Markdown报告
            md_file = os.path.join(round_dir, "run_result.md")
            try:
                self._generate_run_result_md(run_result, md_file)
                print(f"      📄 Markdown报告已生成: {os.path.basename(md_file)}")
            except Exception as e:
                print(f"      ⚠️  生成Markdown报告失败: {e}")

            # ⭐ 新增：从SMB共享下载测试日志
            try:
                self._download_logs_from_smb(run_result, round_dir)
            except Exception as e:
                print(f"      ⚠️  日志下载异常: {e}")

            # ⭐ 新增：保存最新结果到工作区根目录（方便快速查看）
            workspace_result_file = os.path.join(work_dir, "result.json")
            with open(workspace_result_file, "w", encoding='utf-8') as f:
                json.dump(run_result, f, ensure_ascii=False, indent=2)

            return run_result

        except Exception as e:
            print(f"      ❌ 运行失败: {e}")
            return {"success": False, "message": f"运行失败: {e}"}

    def _is_test_passed(self, run_result: Dict) -> bool:
        """判断脚本是否运行成功

        修复说明：
        - 旧逻辑：使用 str(data) 检查是否包含 "FAIL"，会匹配到重试历史中的 FAIL
        - 新逻辑：检查顶层的测试结果（return_info.Result），避免误判重试历史
        """
        if not isinstance(run_result, dict):
            return False

        if not run_result.get("success"):
            return False

        data = run_result.get("data", {})
        if data.get("status") == "error":
            return False

        # ✅ 新增：优先检查顶层的测试结果
        inner_data = data.get("data", {})
        return_info_str = inner_data.get("return_info", "")

        if return_info_str and isinstance(return_info_str, str):
            try:
                return_info = json.loads(return_info_str)
                top_result = return_info.get("Result", "")

                # 只检查顶层结果，避免匹配到重试历史中的 FAIL
                if top_result == "FAIL":
                    return False
                if top_result == "PASS":
                    return True

                # ⭐ 新增：对 UNFINISHED 和其他未知状态，保守判定为失败
                # 理由：UNFINISHED 表示测试未完成，可能是 ERROR、超时或其他异常
                # 只有明确是 PASS 才判定为通过
                if top_result == "UNFINISHED" or top_result not in ["PASS", "FAIL"]:
                    print(f"    ⚠️  测试结果为 {top_result}，保守判定为失败")
                    return False
            except (json.JSONDecodeError, TypeError):
                # 如果解析失败，继续使用 fallback 逻辑
                pass

        # ⚠️ 修改：只在 message 中检查明显的失败关键词
        # 移除了 "FAIL", "ERROR", "failed"，因为它们可能出现在重试历史中
        failure_keywords = ["脚本执行失败", "执行失败 (错误码:"]
        message = str(run_result.get("message", ""))

        for keyword in failure_keywords:
            if keyword in message:
                return False

        return True

    def _check_module_config_validated_v2(self, output_dir: str) -> bool:
        """检查模块级配置是否已验证通过（增强版：支持conftest_validate子目录）

        判断逻辑：
        - 优先读取模块根目录的 run_result.md（test_demo.py 的运行结果）
        - 如果根目录不存在，则查找 conftest_validate/*/run_result.md（找到最新的验证结果）
        - 检查是否包含 ✅ PASS

        Args:
            output_dir: 模块输出目录

        Returns:
            True（配置有效），False（配置无效或未验证）
        """
        # ===== 方案1: 优先检查模块根目录 =====
        run_result_md = os.path.join(output_dir, "run_result.md")

        if os.path.exists(run_result_md):
            try:
                with open(run_result_md, 'r', encoding='utf-8') as f:
                    content = f.read()

                # ⭐ 修复：优先检查最终测试结果，避免将包含"✅ PASS"但最终失败的判定为通过
                # 优先级1: 检查明确的最终测试结果（以"**测试结果**:"开头的行）
                if '**测试结果**: ✅ PASS' in content:
                    # ⭐ 新增：根目录的 run_result.md 显示 PASS 时，还需要检查 conftest_validate/ 中的 output.log
                    # （因为根目录的 run_result.md 是从 conftest_validate/ 复制过来的，没有对应的 output.log）
                    conftest_validate_dir = os.path.join(output_dir, "conftest_validate")
                    output_log_checked = False

                    if os.path.exists(conftest_validate_dir):
                        # 查找最新的 output.log
                        import glob
                        output_log_files = glob.glob(
                            os.path.join(conftest_validate_dir, "*/output_log/output.log")
                        )

                        if output_log_files:
                            # 按修改时间排序，找到最新的
                            output_log_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                            latest_output_log = output_log_files[0]

                            try:
                                with open(latest_output_log, 'r', encoding='utf-8', errors='ignore') as f:
                                    log_content = f.read()

                                # 检查关键错误
                                if "RuntimeError" in log_content:
                                    print(f"    ❌ output.log 中检测到 RuntimeError，验证失败")
                                    print(f"    💡 pytest 使用 --ignoreconftesterror true，setup 错误不会反映在 Result 中")
                                    return False

                                if "AttributeError" in log_content:
                                    print(f"    ❌ output.log 中检测到 AttributeError，验证失败")
                                    print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                                    return False

                                if "ERROR at teardown" in log_content:
                                    print(f"    ❌ output.log 中检测到 pytest teardown ERROR，验证失败")
                                    print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                                    return False

                                if "字符串匹配采集失败" in log_content or "CheckCommand 失败" in log_content or "expect校验失败" in log_content:
                                    print(f"    ❌ output.log 中检测到 CheckCommand 失败，验证失败")
                                    return False

                                # ⭐ 配置未清除检查：扫描pytestlog.json中的Custom_check
                                round_dir = os.path.dirname(os.path.dirname(latest_output_log))
                                config_cleanup_result = self._check_config_cleanup(round_dir)
                                if config_cleanup_result:
                                    cleanup_error_msg = self._format_config_cleanup_error(config_cleanup_result)
                                    print(f"    ❌ conftest配置未清除，验证失败")
                                    print(cleanup_error_msg)
                                    return False

                                output_log_checked = True
                                print(f"    ✅ 模块级配置验证通过（根目录 run_result.md - 最终结果: PASS，output.log 无错误）")
                            except Exception as log_error:
                                print(f"    ⚠️  读取 output.log 失败: {log_error}")
                                print(f"    💾 仅根据 run_result.md 判断为通过（可能不准确）")

                    if not output_log_checked:
                        print(f"    ✅ 模块级配置验证通过（根目录 run_result.md - 最终结果: PASS，无 output.log 可检查）")

                    return True
                elif '**测试结果**: ❌ FAIL' in content or '**状态**: ❌ 错误' in content or '**状态**: ❌ error' in content:
                    print(f"    ❌ 模块级配置验证失败（根目录 run_result.md - 最终结果: FAIL/error）")
                    return False
                elif '**测试结果**: ⚠️' in content or 'UNFINISHED' in content or '**状态**: ⚠️' in content:
                    print(f"    ⚠️  模块级配置验证结果不确定（根目录 run_result.md - 未完成/警告）")
                    return False

                # 优先级2: 如果没有明确的最终结果标记，检查是否包含PASS/FAIL标记
                elif '✅ PASS' in content and '❌ FAIL' not in content:
                    # ⭐ 同样需要检查 output.log
                    conftest_validate_dir = os.path.join(output_dir, "conftest_validate")
                    output_log_checked = False

                    if os.path.exists(conftest_validate_dir):
                        import glob
                        output_log_files = glob.glob(
                            os.path.join(conftest_validate_dir, "*/output_log/output.log")
                        )

                        if output_log_files:
                            output_log_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                            latest_output_log = output_log_files[0]

                            try:
                                with open(latest_output_log, 'r', encoding='utf-8', errors='ignore') as f:
                                    log_content = f.read()

                                if "RuntimeError" in log_content:
                                    print(f"    ❌ output.log 中检测到 RuntimeError，验证失败")
                                    return False

                                if "AttributeError" in log_content:
                                    print(f"    ❌ output.log 中检测到 AttributeError，验证失败")
                                    print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                                    return False

                                if "ERROR at teardown" in log_content:
                                    print(f"    ❌ output.log 中检测到 pytest teardown ERROR，验证失败")
                                    print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                                    return False

                                if "字符串匹配采集失败" in log_content or "CheckCommand 失败" in log_content or "expect校验失败" in log_content:
                                    print(f"    ❌ output.log 中检测到 CheckCommand 失败，验证失败")
                                    return False

                                # ⭐ 配置未清除检查：扫描pytestlog.json中的Custom_check
                                round_dir = os.path.dirname(os.path.dirname(latest_output_log))
                                config_cleanup_result = self._check_config_cleanup(round_dir)
                                if config_cleanup_result:
                                    cleanup_error_msg = self._format_config_cleanup_error(config_cleanup_result)
                                    print(f"    ❌ conftest配置未清除，验证失败")
                                    print(cleanup_error_msg)
                                    return False

                                output_log_checked = True
                                print(f"    ✅ 模块级配置验证通过（根目录 run_result.md - 包含PASS标记，output.log 无错误）")
                            except Exception as log_error:
                                print(f"    ⚠️  读取 output.log 失败: {log_error}")

                    if not output_log_checked:
                        print(f"    ✅ 模块级配置验证通过（根目录 run_result.md - 包含PASS标记，无 output.log 可检查）")

                    return True
                elif '❌ FAIL' in content:
                    # 有FAIL标记，认为失败
                    print(f"    ❌ 模块级配置验证失败（根目录 run_result.md - 包含FAIL标记）")
                    return False
                else:
                    print(f"    ⚠️  模块级配置验证结果未知（根目录 run_result.md - 无明确标记）")
                    return False
            except Exception as e:
                print(f"    ❌ 读取模块根目录验证结果失败: {e}")
                return False

        # ===== 方案2: 根目录无结果，查找 conftest_validate/ 子目录 =====
        conftest_validate_dir = os.path.join(output_dir, "conftest_validate")

        if not os.path.exists(conftest_validate_dir):
            print(f"    ⚠️  模块级配置验证结果不存在（run_result.md 和 conftest_validate/ 均不存在）")
            return False

        print(f"    🔍 根目录无 run_result.md，查找 conftest_validate/ 子目录...")

        # 查找所有子目录的 run_result.md
        import glob
        run_result_files = glob.glob(
            os.path.join(conftest_validate_dir, "*/run_result.md")
        )

        if not run_result_files:
            print(f"    ⚠️  conftest_validate/ 子目录中也无 run_result.md")
            return False

        # 按修改时间排序，找到最新的
        run_result_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        latest_run_result = run_result_files[0]

        # 提取子目录名称
        sub_dir_name = os.path.basename(os.path.dirname(latest_run_result))
        print(f"    📄 找到最新的 run_result.md: {sub_dir_name}/")

        # 检查验证结果
        try:
            with open(latest_run_result, 'r', encoding='utf-8') as f:
                content = f.read()

            # ⭐ 修复：优先检查最终测试结果，避免将包含"✅ PASS"但最终失败的判定为通过
            # 优先级1: 检查明确的最终测试结果（以"**测试结果**:"开头的行）
            if '**测试结果**: ✅ PASS' in content:
                # ⭐ 新增：当 run_result.md 显示 PASS 时，还需要检查 output.log 中是否有 RuntimeError
                # （因为 pytest 使用 --ignoreconftesterror true，setup 错误不会反映在 Result 中）
                output_log_path = os.path.join(os.path.dirname(latest_run_result), "output_log", "output.log")

                if os.path.exists(output_log_path):
                    try:
                        with open(output_log_path, 'r', encoding='utf-8', errors='ignore') as f:
                            log_content = f.read()

                        # 检查关键错误
                        if "RuntimeError" in log_content:
                            print(f"    ❌ output.log 中检测到 RuntimeError，验证失败")
                            print(f"    💡 pytest 使用 --ignoreconftesterror true，setup 错误不会反映在 Result 中")
                            return False

                        if "AttributeError" in log_content:
                            print(f"    ❌ output.log 中检测到 AttributeError，验证失败")
                            print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                            return False

                        if "ERROR at teardown" in log_content:
                            print(f"    ❌ output.log 中检测到 pytest teardown ERROR，验证失败")
                            print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                            return False

                        if "字符串匹配采集失败" in log_content or "CheckCommand 失败" in log_content or "expect校验失败" in log_content:
                            print(f"    ❌ output.log 中检测到 CheckCommand 失败，验证失败")
                            return False

                        # 只有 output.log 也没有错误时，才认为验证通过
                        print(f"    ✅ 模块级配置验证通过（conftest_validate/{sub_dir_name}/ - 最终结果: PASS，output.log 无错误）")
                    except Exception as log_error:
                        print(f"    ⚠️  读取 output.log 失败: {log_error}")
                        print(f"    💾 仅根据 run_result.md 判断为通过（可能不准确）")
                else:
                    print(f"    ✅ 模块级配置验证通过（conftest_validate/{sub_dir_name}/ - 最终结果: PASS，无 output.log）")

                # ⭐ 可选：将最新的 run_result.md 复制到根目录，方便后续查找
                try:
                    import shutil
                    target_run_result = os.path.join(output_dir, "run_result.md")
                    shutil.copy2(latest_run_result, target_run_result)
                    print(f"    💾 已将最新 run_result.md 复制到根目录")
                except Exception as copy_error:
                    print(f"    ⚠️  复制 run_result.md 到根目录失败: {copy_error}")

                return True
            elif '**测试结果**: ❌ FAIL' in content or '**状态**: ❌ 错误' in content or '**状态**: ❌ error' in content:
                print(f"    ❌ 模块级配置验证失败（conftest_validate/{sub_dir_name}/ - 最终结果: FAIL/error）")
                return False
            elif '**测试结果**: ⚠️' in content or 'UNFINISHED' in content or '**状态**: ⚠️' in content:
                print(f"    ⚠️  模块级配置验证结果不确定（conftest_validate/{sub_dir_name}/ - 未完成/警告）")
                return False

            # 优先级2: 如果没有明确的最终结果标记，检查是否包含PASS/FAIL标记
            elif '✅ PASS' in content and '❌ FAIL' not in content:
                # ⭐ 新增：当 run_result.md 显示 PASS 时，还需要检查 output.log 中是否有 RuntimeError
                output_log_path = os.path.join(os.path.dirname(latest_run_result), "output_log", "output.log")

                if os.path.exists(output_log_path):
                    try:
                        with open(output_log_path, 'r', encoding='utf-8', errors='ignore') as f:
                            log_content = f.read()

                        # 检查关键错误
                        if "RuntimeError" in log_content:
                            print(f"    ❌ output.log 中检测到 RuntimeError，验证失败")
                            return False

                        if "AttributeError" in log_content:
                            print(f"    ❌ output.log 中检测到 AttributeError，验证失败")
                            print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                            return False

                        if "ERROR at teardown" in log_content:
                            print(f"    ❌ output.log 中检测到 pytest teardown ERROR，验证失败")
                            print(f"    💡 pytest 使用 --ignoreconftesterror true，teardown 错误不会反映在 Result 中")
                            return False

                        if "字符串匹配采集失败" in log_content or "CheckCommand 失败" in log_content or "expect校验失败" in log_content:
                            print(f"    ❌ output.log 中检测到 CheckCommand 失败，验证失败")
                            return False

                        # 只有 output.log 也没有错误时，才认为验证通过
                        print(f"    ✅ 模块级配置验证通过（conftest_validate/{sub_dir_name}/ - 包含PASS标记，output.log 无错误）")
                    except Exception as log_error:
                        print(f"    ⚠️  读取 output.log 失败: {log_error}")
                        print(f"    💾 仅根据 run_result.md 判断为通过（可能不准确）")
                else:
                    print(f"    ✅ 模块级配置验证通过（conftest_validate/{sub_dir_name}/ - 包含PASS标记，无 output.log）")

                # ⭐ 可选：将最新的 run_result.md 复制到根目录
                try:
                    import shutil
                    target_run_result = os.path.join(output_dir, "run_result.md")
                    shutil.copy2(latest_run_result, target_run_result)
                    print(f"    💾 已将最新 run_result.md 复制到根目录")
                except Exception as copy_error:
                    print(f"    ⚠️  复制 run_result.md 到根目录失败: {copy_error}")

                return True
            elif '❌ FAIL' in content:
                # 有FAIL标记，认为失败
                print(f"    ❌ 模块级配置验证失败（conftest_validate/{sub_dir_name}/ - 包含FAIL标记）")
                return False
            else:
                print(f"    ⚠️  模块级配置验证结果未知（conftest_validate/{sub_dir_name}/ - 无明确标记）")
                return False
        except Exception as e:
            print(f"    ❌ 读取 conftest_validate 验证结果失败: {e}")
            return False

    def _check_tc_passed(self, tc_dir: str) -> dict:
        """检查测试用例是否运行通过

        Args:
            tc_dir: 测试用例目录（如 /path/to/TC_BGP_NETWORK_001）

        Returns:
            {
                'passed': bool,      # 是否通过
                'has_result': bool,  # 是否有运行结果
                'status': str,       # 'passed'/'failed'/'not_run'
                'total_rounds': int, # 总轮次
                'final_round': int   # 最后一轮编号
            }
        """
        result = {
            'passed': False,
            'has_result': False,
            'status': 'not_run',
            'total_rounds': 0,
            'final_round': None
        }

        # 1. 查找所有轮次目录（0, 1, 2, ...）
        round_dirs = []
        for i in range(100):  # 最多100轮
            round_dir = os.path.join(tc_dir, str(i))
            if os.path.exists(round_dir) and os.path.isdir(round_dir):
                round_dirs.append(round_dir)
            else:
                break

        if not round_dirs:
            return result  # 没有轮次目录，未运行

        result['total_rounds'] = len(round_dirs)
        result['final_round'] = len(round_dirs) - 1

        # 2. 检查最后一轮的结果
        final_round_dir = round_dirs[-1]
        result_json = os.path.join(final_round_dir, "result.json")
        run_result_md = os.path.join(final_round_dir, "run_result.md")

        passed = False

        # 3. 读取 result.json（优先检查内层 Result 字段）
        if os.path.exists(result_json):
            try:
                with open(result_json, 'r', encoding='utf-8') as f:
                    result_data = json.load(f)

                # 使用 _is_test_passed 的逻辑
                if self._is_test_passed(result_data):
                    passed = True
                    result['status'] = 'passed'
                else:
                    result['status'] = 'failed'
                result['has_result'] = True
            except Exception as e:
                pass

        # 4. 读取 run_result.md（兜底检查）
        if not result['has_result'] and os.path.exists(run_result_md):
            try:
                with open(run_result_md, 'r', encoding='utf-8') as f:
                    content = f.read()

                result['has_result'] = True

                if '✅ PASS' in content or '**测试结果**: ✅ PASS' in content:
                    passed = True
                    result['status'] = 'passed'
                elif '❌ FAIL' in content or '**测试结果**: ❌ FAIL' in content:
                    result['status'] = 'failed'
            except Exception as e:
                pass

        result['passed'] = passed
        return result

    # ========================================================================
    # 配置未清除检查方法 - config cleanup check
    # ========================================================================

    def _is_physical_interface(self, interface_name: str) -> bool:
        """判断接口是否为物理接口

        Args:
            interface_name: 接口名称，如 'GigabitEthernet0/0/0', 'LoopBack0', 'Vlan-interface1'

        Returns:
            True 表示物理接口，False 表示逻辑接口
        """
        # 物理接口前缀列表
        PHYSICAL_PREFIXES = (
            'GigabitEthernet', 'GE',
            'Ten-GigabitEthernet', 'XGE',
            'Forty-GigabitEthernet', 'Hundred-GigabitEthernet',
            'Ethernet'
        )

        # 逻辑接口前缀列表
        LOGICAL_PREFIXES = (
            'LoopBack', 'NULL0',
            'Vlan-interface', 'Vlanif',
            'Bridge-Aggregation', 'Route-Aggregation',
            'Tunnel', 'Virtual-Template', 'Dialer'
        )

        # 首先检查逻辑接口（逻辑接口优先级更高）
        for prefix in LOGICAL_PREFIXES:
            if interface_name.startswith(prefix):
                return False

        # 然后检查物理接口
        for prefix in PHYSICAL_PREFIXES:
            if interface_name.startswith(prefix):
                return True

        # 其他情况默认为逻辑接口
        return False

    def _parse_topo_map_result(self, pytestlog_data: dict) -> Dict[str, Dict[str, str]]:
        """解析pytestlog.json中的Topo_map_result字段，构建接口到PORT的映射

        Topo_map_result格式: _HTML:b'[base64 encoded content]'
        解码后每行格式: DUT1 PORT1 GigabitEthernet0/0/0 199.41.79.8/16 297B:5CE8:4F39:AD16:2576:C534:7F5B:C79A/64

        Args:
            pytestlog_data: pytestlog.json的完整数据字典

        Returns:
            字典映射: {device_name: {interface_name: port_name}}
            例如: {'DUT1': {'GigabitEthernet0/0/0': 'PORT1', 'GigabitEthernet0/0/1': 'PORT2'}}
        """
        topo_map: Dict[str, Dict[str, str]] = {}

        # 查找Topo_map_result（可能在顶层，也可能嵌套在测试用例中）
        topo_map_str = pytestlog_data.get('Topo_map_result')
        if not topo_map_str:
            for key, value in pytestlog_data.items():
                if isinstance(value, dict) and 'Topo_map_result' in value:
                    topo_map_str = value['Topo_map_result']
                    break

        if not topo_map_str:
            return topo_map

        # 解析 _HTML:b'[base64]' 格式
        import base64
        html_match = re.search(r'_HTML:b\'([^\']+)\'', topo_map_str)
        if not html_match:
            return topo_map

        base64_content = html_match.group(1)
        try:
            decoded_content = base64.b64decode(base64_content).decode('utf-8')
        except Exception as e:
            print(f"      ⚠️  Topo_map_result base64解码失败: {e}")
            return topo_map

        # 解析每一行，格式: DUT1 PORT1 GigabitEthernet0/0/0 199.41.79.8/16 ...
        # 注意: 需要过滤掉包含 <------> 的连线行和标题行
        for line in decoded_content.split('\n'):
            line = line.strip()
            if not line:
                continue

            # 过滤掉包含 < 的行（如 <======> 或 <------> 等连线标记）
            if '<' in line:
                continue

            parts = line.split()
            if len(parts) >= 3:
                device_name = parts[0]
                port_name = parts[1]
                interface_name = parts[2]

                # 构建映射: device -> interface -> port
                if device_name not in topo_map:
                    topo_map[device_name] = {}
                topo_map[device_name][interface_name] = port_name

        return topo_map

    def _convert_config_line(self, config_text: str, interface: Optional[str],
                             device_name: str, device_map: Dict[str, str]) -> str:
        """智能转换配置行，物理接口的IP地址转换为变量引用

        转换规则:
        1. 如果没有接口上下文，直接返回原配置
        2. 如果是逻辑接口，直接返回原配置
        3. 如果接口不在映射表中，直接返回原配置
        4. 如果是物理接口的 'ip address' 配置，转换为 {gl.DUTx.PORTy.ipv4_address}
        5. 如果是物理接口的 'ipv6 address' 配置，转换为 {gl.DUTx.PORTy.ipv6_address}
        6. 其他配置保持原样（包括 port link-mode route, combo enable copper 等）

        Args:
            config_text: 配置行文本，如 'ip address 10.1.1.1 255.255.255.0'
            interface: 接口名称（可能为None）
            device_name: 设备名称，如 'DUT1'
            device_map: 设备的接口到PORT映射，如 {'GigabitEthernet0/0/0': 'PORT1'}

        Returns:
            转换后的配置行
        """
        # 1. 没有接口上下文，直接返回
        if not interface:
            return config_text

        # 2. 逻辑接口，直接返回
        if not self._is_physical_interface(interface):
            return config_text

        # 3. 接口不在映射表中，直接返回
        if interface not in device_map:
            return config_text

        port_name = device_map[interface]

        # 4. 物理接口的 IPv4 地址配置
        if 'ip address ' in config_text:
            return f"  ip address {{gl.{device_name}.{port_name}.ipv4_address}}"

        # 5. 物理接口的 IPv6 地址配置
        if 'ipv6 address ' in config_text:
            return f"  ipv6 address {{gl.{device_name}.{port_name}.ipv6_address}}"

        # 6. 其他配置保持原样
        return config_text

    def _parse_config_compare_html(self, html_path: str) -> Dict[str, List[Dict[str, str]]]:
        """解析config_compare HTML文件，提取残留配置和缺失配置（带接口上下文）

        支持识别配置所属的接口，用于后续智能转换。

        Args:
            html_path: HTML文件路径

        Returns:
            dict: {
                'residue_configs': [  # diff_add: 设备上多余需清理的配置
                    {'text': '配置文本', 'interface': '接口名或None'},
                    ...
                ],
                'missing_configs': [...]    # diff_sub: 设备上缺失需恢复的配置
            }
        """
        result: Dict[str, List[Dict[str, str]]] = {
            'residue_configs': [],
            'missing_configs': []
        }
        try:
            with open(html_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 逐行解析，追踪接口上下文
            current_interface = None
            lines = content.split('\n')

            for line in lines:
                # 检测接口开始: interface&nbsp;name 或 interface name
                # 注意: 需要确保接口名不包含HTML标签（在<之前结束）
                interface_match = re.search(r'interface(?:&nbsp;|\s+)([^<\s]+)', line)
                if interface_match:
                    current_interface = interface_match.group(1)
                    continue

                # 检测接口结束: # 或其他section开始
                if line.strip().startswith('#'):
                    current_interface = None
                    continue

                # 匹配diff_add（绿色，表示设备上多余的配置，需要清理）
                add_pattern = r'<span class="diff_add">(.*?)</span>'
                add_matches = re.findall(add_pattern, line, re.DOTALL)
                for match in add_matches:
                    text = match.strip()
                    # 清理HTML标签和HTML实体
                    text = re.sub(r'<[^>]+>', '', text)
                    text = text.replace('&nbsp;', ' ')
                    text = re.sub(r' +', ' ', text)
                    text = text.strip()
                    if text:
                        result['residue_configs'].append({
                            'text': text,
                            'interface': current_interface
                        })

                # 匹配diff_sub（红色，表示设备上缺失的配置，需要恢复）
                sub_pattern = r'<span class="diff_sub">(.*?)</span>'
                sub_matches = re.findall(sub_pattern, line, re.DOTALL)
                for match in sub_matches:
                    text = match.strip()
                    # 清理HTML标签和HTML实体
                    text = re.sub(r'<[^>]+>', '', text)
                    text = text.replace('&nbsp;', ' ')
                    text = re.sub(r' +', ' ', text)
                    text = text.strip()
                    if text:
                        result['missing_configs'].append({
                            'text': text,
                            'interface': current_interface
                        })

        except Exception as e:
            print(f"      ⚠️  解析config_compare HTML失败 ({html_path}): {e}")

        return result

    def _check_config_cleanup(self, round_dir: str) -> Optional[Dict]:
        """检查Custom_check中配置未清除的错误，返回检查结果（含拓扑映射）

        扫描 round_dir/output_log/log/*.pytestlog.json，
        查找Custom_check.Result="FAIL"的情况，解析Compare_result中的HTML diff文件。
        同时解析Topo_map_result，构建接口到PORT的映射。

        Args:
            round_dir: 运行轮次目录

        Returns:
            检查结果字典:
            {
                'error_details': [...],  # 同原来的error_details格式
                'topo_map': {...}        # 拓扑映射: {device: {interface: port}}
            }
            如果没有错误则返回None
        """
        log_dir = os.path.join(round_dir, 'output_log', 'log')
        if not os.path.isdir(log_dir):
            return None

        # 查找所有pytestlog.json文件
        log_files = glob.glob(os.path.join(log_dir, '*.pytestlog.json'))
        if not log_files:
            return None

        error_details = []
        topo_map: Dict[str, Dict[str, str]] = {}

        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    log_data = json.load(f)
            except Exception as e:
                print(f"      ⚠️  读取pytestlog失败 ({log_file}): {e}")
                continue

            # 解析Topo_map_result（只需要解析一次）
            if not topo_map:
                topo_map = self._parse_topo_map_result(log_data)

            # 遍历顶层key，查找Test开头的测试类
            for top_key, top_value in log_data.items():
                if isinstance(top_value, dict) and 'Custom_check' in top_value:
                    custom_check = top_value['Custom_check']
                    if not isinstance(custom_check, dict):
                        continue

                    # 只处理Result=FAIL的情况
                    if custom_check.get('Result', 'PASS') != 'FAIL':
                        continue

                    # 遍历Check_xxx项
                    device_config_diff = {}
                    for check_key, check_item in custom_check.items():
                        if not check_key.startswith('Check_'):
                            continue
                        if not isinstance(check_item, dict):
                            continue

                        # 遍历设备级别的Check_xxx(DUTx)
                        for device_key, device_item in check_item.items():
                            if not isinstance(device_item, dict):
                                continue
                            if device_item.get('Result', 'PASS') != 'FAIL':
                                continue

                            # 查找子Check_xxx项中的Compare_result
                            for sub_key, sub_item in device_item.items():
                                if not isinstance(sub_item, dict):
                                    continue
                                if 'Compare_result' not in sub_item:
                                    continue

                                # 提取Compare_result中的HTML链接
                                compare_result = sub_item.get('Compare_result', '')
                                if not compare_result:
                                    continue

                                # 格式: "_LINK:[\"描述\",\"文件名.html\"]"
                                # JSON解析后字符串已去除外层引号，故模式无需前后引号
                                html_link_match = re.search(
                                    r'_LINK:\[[^]]*,\s*"([^"]+\.html)"\]',
                                    str(compare_result)
                                )
                                if not html_link_match:
                                    continue

                                html_filename = html_link_match.group(1)

                                # 从HTML文件名中提取设备名称: DUT1_config_compare_...html
                                html_basename = os.path.basename(html_filename)
                                device_name_match = re.search(r'^(\w+)_config_compare_', html_basename)
                                actual_device = device_name_match.group(1) if device_name_match else device_key

                                # 在log_dir下查找对应的HTML文件（文件名可能包含./前缀）
                                html_filename_clean = html_filename.lstrip('./')
                                html_path = os.path.join(log_dir, html_filename_clean)
                                if not os.path.isfile(html_path):
                                    # 尝试查找不同目录
                                    for root, dirs, files in os.walk(round_dir):
                                        for fname in files:
                                            if fname == html_filename_clean:
                                                html_path = os.path.join(root, fname)
                                                break

                                if os.path.isfile(html_path):
                                    diff_data = self._parse_config_compare_html(html_path)
                                    if diff_data['residue_configs'] or diff_data['missing_configs']:
                                        device_config_diff[actual_device] = diff_data

                    if device_config_diff:
                        error_details.append({
                            'test_case': top_key,
                            'devices': device_config_diff
                        })

        if not error_details:
            return None

        return {
            'error_details': error_details,
            'topo_map': topo_map
        }

    def _format_config_cleanup_error(self, check_result: Dict) -> str:
        """格式化配置未清除错误信息，智能转换物理接口IP地址为变量引用

        Args:
            check_result: _check_config_cleanup的返回值，包含error_details和topo_map

        Returns:
            格式化的错误字符串
        """
        error_details = check_result.get('error_details', [])
        topo_map = check_result.get('topo_map', {})

        lines = ['[配置未清除检查] 以下设备存在配置残留/缺失:']
        for detail in error_details:
            lines.append(f'  测试用例: {detail["test_case"]}')
            for device_key, diff_data in detail['devices'].items():
                lines.append(f'    设备 {device_key}:')

                # 获取该设备的接口映射
                device_map = topo_map.get(device_key, {})

                if diff_data['missing_configs']:
                    lines.append(f'      缺失配置 (需恢复):')
                    for cfg in diff_data['missing_configs'][:10]:
                        # 智能转换配置行
                        config_text = cfg['text']
                        interface = cfg['interface']
                        converted = self._convert_config_line(config_text, interface, device_key, device_map)
                        lines.append(f'        + {converted}')
                    if len(diff_data['missing_configs']) > 10:
                        lines.append(f'        ... 还有{len(diff_data["missing_configs"]) - 10}条')

                if diff_data['residue_configs']:
                    lines.append(f'      残留配置 (需清理):')
                    for cfg in diff_data['residue_configs'][:10]:
                        # 智能转换配置行
                        config_text = cfg['text']
                        interface = cfg['interface']
                        converted = self._convert_config_line(config_text, interface, device_key, device_map)
                        lines.append(f'        - {converted}')
                    if len(diff_data['residue_configs']) > 10:
                        lines.append(f'        ... 还有{len(diff_data["residue_configs"]) - 10}条')

        lines.append('  请检查对应teardown函数，补充缺失的undo/恢复命令。')
        return '\n'.join(lines)

    # ========================================================================
    # 增强错误提取 - 同时从 run_result 和 pytestlog.json 提取错误
    # ========================================================================

    def _decode_html_field(self, value) -> str:
        """解码 _HTML:base64 格式的字段（通用解码方法）

        Args:
            value: 可能是 _HTML:b'base64...' 格式的字符串或普通值

        Returns:
            解码后的字符串
        """
        import base64

        if not isinstance(value, str):
            return str(value)

        # 优先使用已存在的 _decode_html_base64 方法
        if value.startswith('_HTML:b'):
            return self._decode_html_base64(value)

        # 尝试解码 _HTML:base64（没有引号包裹的格式）
        if value.startswith('_HTML:'):
            try:
                # 去掉 _HTML: 前缀
                b64_part = value[8:]
                decoded = base64.b64decode(b64_part).decode('utf-8', errors='ignore')
                return decoded
            except Exception:
                pass

        return value

    def _find_checkresults_recursive(self, obj) -> list:
        """递归查找对象中的所有 CheckResult 字段

        Args:
            obj: 要搜索的对象（dict, list 或其他）

        Returns:
            List[str]: 找到的所有 CheckResult 值列表
        """
        checkresults = []

        if isinstance(obj, dict):
            if "CheckResult" in obj:
                checkresults.append(obj["CheckResult"])
            for value in obj.values():
                checkresults.extend(self._find_checkresults_recursive(value))
        elif isinstance(obj, list):
            for item in obj:
                checkresults.extend(self._find_checkresults_recursive(item))

        return checkresults

    def _extract_fail_checkresults(self, pytestlog_data: dict) -> list:
        """从 pytestlog.json 数据中提取所有 FAIL 的 CheckResult

        Args:
            pytestlog_data: pytestlog.json 解析后的字典

        Returns:
            List[Dict]: [
                {"title": "测试标题", "checkresult": "详细的错误原因"},
                ...
            ]
        """
        results = []

        # 遍历测试类（以 Test 开头的键）
        for key, value in pytestlog_data.items():
            if not isinstance(value, dict):
                continue

            # 查找 steps
            steps = value.get('steps', [])
            for step in steps:
                if step.get('Result') != 'FAIL':
                    continue

                # 获取 stepLists（可能为 dict, list, 或 None）
                stepLists = step.get('stepLists')

                # 情况1: stepLists 是 dict
                if isinstance(stepLists, dict):
                    self._extract_from_dict_stepLists(stepLists, results)

                # 情况2: stepLists 是 list
                elif isinstance(stepLists, list):
                    for item in stepLists:
                        if item.get('Result') != 'FAIL':
                            continue

                        # 解码 Title
                        title = self._decode_html_field(item.get('Title'))

                        # 递归查找 CheckResult
                        checkresults = self._find_checkresults_recursive(item)

                        for cr in checkresults:
                            # 解码 CheckResult
                            decoded = self._decode_html_field(cr)

                            results.append({
                                "title": title,
                                "checkresult": decoded
                            })

                # 情况3: stepLists 是 None，跳过

        return results

    def _extract_from_dict_stepLists(self, stepLists: dict, results: list) -> None:
        """从 dict 类型的 stepLists 中提取 FAIL 的 CheckResult

        支持 CheckCommand 为 dict/list 两种情况

        Args:
            stepLists: dict 类型的 stepLists，包含 Title 和 CheckCommand
            results: 结果列表（引用传递）
        """
        # 从 stepLists 本身获取标题
        title = self._decode_html_field(stepLists.get('Title'))

        # 检查 stepLists 本身的 Result
        if stepLists.get('Result') != 'FAIL':
            return

        # 获取 CheckCommand
        check_command = stepLists.get('CheckCommand', {})

        # 情况1: CheckCommand 是 dict（旧数据或 PASS 的情况）
        if isinstance(check_command, dict):
            self._extract_from_dict_checkcommand(check_command, title, results)

        # 情况2: CheckCommand 是 list（新数据 FAIL 的情况）
        elif isinstance(check_command, list):
            self._extract_from_list_checkcommand(check_command, title, results)

    def _extract_from_dict_checkcommand(self, check_command: dict, title: str, results: list) -> None:
        """从 dict 类型的 CheckCommand 中提取 FAIL 的 CheckResult

        Args:
            check_command: dict 类型的 CheckCommand
            title: 测试标题
            results: 结果列表（引用传递）
        """
        for cc_key, cc_value in check_command.items():
            if not isinstance(cc_value, dict):
                continue

            if cc_value.get('Result') == 'FAIL':
                # 递归查找 CheckResult（可能在 cc_value 中）
                checkresults = self._find_checkresults_recursive(cc_value)
                for cr in checkresults:
                    decoded = self._decode_html_field(cr)
                    results.append({
                        "title": title,
                        "checkresult": decoded
                    })

    def _extract_from_list_checkcommand(self, check_command: list, title: str, results: list) -> None:
        """从 list 类型的 CheckCommand 中提取 FAIL 的 CheckResult

        Args:
            check_command: list 类型的 CheckCommand
            title: 测试标题
            results: 结果列表（引用传递）
        """
        for item in check_command:
            if not isinstance(item, dict):
                continue

            # 递归查找 CheckResult（CheckCommand_XXX 在 item 内部）
            checkresults = self._find_checkresults_recursive(item)
            for cr in checkresults:
                decoded = self._decode_html_field(cr)
                results.append({
                    "title": title,
                    "checkresult": decoded
                })

    def _read_pytestlog(self, file_path: str) -> Optional[dict]:
        """读取并解析 pytestlog.json 文件

        Args:
            file_path: pytestlog.json 文件路径

        Returns:
            Dict: 解析后的数据，或 None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError, UnicodeDecodeError) as e:
            print(f"      ⚠️  读取 {file_path} 失败: {e}")
            return None
        except Exception as e:
            print(f"      ⚠️  读取 {file_path} 异常: {e}")
            return None

    def _find_pytestlog_path(self, result_json_path: Optional[str] = None) -> Optional[str]:
        """查找 pytestlog.json 文件路径

        优先级：
        1. 如果提供 result_json_path，使用相对路径推断

        Args:
            result_json_path: result.json 路径

        Returns:
            str: pytestlog.json 文件路径，或 None
        """
        import glob

        if not result_json_path or not os.path.isfile(result_json_path):
            return None

        try:
            # 从 result_json_path 推断
            base_dir = os.path.dirname(result_json_path)
            pytestlog_dir = os.path.join(base_dir, 'output_log', 'log')

            if os.path.isdir(pytestlog_dir):
                pytestlog_files = glob.glob(os.path.join(pytestlog_dir, 'test_*.pytestlog.json'))
                if pytestlog_files:
                    return pytestlog_files[0]
        except Exception as e:
            print(f"      ⚠️  查找 pytestlog.json 失败: {e}")

        return None

    def _extract_from_pytestlog(self, run_result: dict,
                                result_json_path: Optional[str] = None) -> Optional[list]:
        """从 pytestlog.json 提取 FAIL 的 CheckResult

        返回结构化数据（字符串列表），便于后续合并

        Args:
            run_result: 运行结果
            result_json_path: result.json 路径

        Returns:
            List[Dict]: CheckResult 列表，或 None
        """
        # 1. 确定 pytestlog.json 路径
        pytestlog_path = self._find_pytestlog_path(result_json_path)
        if not pytestlog_path:
            return None

        # 2. 读取并解析 pytestlog.json
        pytestlog_data = self._read_pytestlog(pytestlog_path)
        if not pytestlog_data:
            return None

        # 3. 提取所有 FAIL 的 CheckResult
        check_results = self._extract_fail_checkresults(pytestlog_data)

        if not check_results:
            return None

        print(f"      ✅ 从 pytestlog.json 提取到 {len(check_results)} 个 CheckResult")
        return check_results

    def _decode_html_fields_in_dict(self, data):
        """递归解码字典中所有 _HTML:b'...' 格式的字段

        Args:
            data: 字典、列表或原始值

        Returns:
            解码后的数据结构
        """
        if isinstance(data, dict):
            return {k: self._decode_html_fields_in_dict(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._decode_html_fields_in_dict(item) for item in data]
        elif isinstance(data, str) and data.startswith('_HTML:'):
            return self._decode_html_field(data)
        else:
            return data

    def _extract_from_run_result(self, run_result: dict) -> Optional[str]:
        """从 run_result 提取错误摘要（使用现有逻辑）

        增强处理：解码 JSON 中的 HTML 字段以减少字符串长度并提高可读性

        Args:
            run_result: 运行结果

        Returns:
            str: 错误摘要，或 None
        """
        try:
            data = run_result.get("data", {})

            # 检查脚本执行状态
            if data.get("status") != "ok":
                # 脚本执行失败，返回错误信息
                message = data.get("message", "脚本执行失败")
                inner_data = data.get("data", {})
                return_info = inner_data.get("return_info", "")
                return f"脚本执行失败: {message}\n详情: {return_info}"

            # 脚本执行成功，解析 return_info（JSON）
            inner_data = data.get("data", {})
            return_info_str = inner_data.get("return_info", "{}")

            try:
                parsed_return_info = json.loads(return_info_str)
            except json.JSONDecodeError as e:
                # return_info 不是有效的 JSON，返回原始内容
                print(f"      ⚠️  return_info 不是有效的 JSON: {e}")
                return f"return_info 解析失败:\n{return_info_str}"

            from get_error_msg import extract_error_summary

            # 提取错误摘要（返回字典）
            error_summary_dict = extract_error_summary(parsed_return_info)

            # 解码所有 HTML 字段
            decoded_summary = self._decode_html_fields_in_dict(error_summary_dict)

            # 转换为 JSON 字符串
            return json.dumps(decoded_summary, ensure_ascii=False, indent=2)
        except (json.JSONDecodeError, TypeError, AttributeError, KeyError) as e:
            print(f"      ⚠️  从 run_result 提取失败: {e}")
            return None

    def _is_external_error(self, error_str: str) -> bool:
        """判断是否是外部资源错误（需要重试）

        外部错误是指脚本运行环境的问题，不是脚本本身的问题，
        例如：执行机被占用、网络超时、设备未就绪等。

        Args:
            error_str: 错误信息字符串

        Returns:
            bool: True 表示外部错误（需要重试），False 表示脚本错误（需要修复）
        """
        external_error_patterns = [
            "指定的执行机已经处于执行脚本的过程中",
            "执行机被占用",
            "网络超时",
            "连接失败",
            "连接被拒绝",
            "设备未就绪",
            "环境未就绪",
            "超时",
            "TimeoutError",
            "ConnectionError",
            "临时文件",
            "权限不足",
            "磁盘空间不足",
        ]

        error_lower = error_str.lower()
        for pattern in external_error_patterns:
            if pattern in error_str:
                return True

        return False

    def _append_checkresult_to_text(self, base_text: str, checkresults: list) -> str:
        """将 CheckResult 附加到文本摘要末尾

        Args:
            base_text: 基础文本
            checkresults: CheckResult 列表

        Returns:
            str: 附加后的文本
        """
        lines = [base_text, "", "=== 详细错误原因 (from pytestlog.json) ===", ""]

        for idx, item in enumerate(checkresults, 1):
            lines.append(f"失败项 {idx}/{len(checkresults)}: {item.get('title', '未知')}")
            lines.append(item.get('checkresult', ''))
            lines.append("")

        return '\n'.join(lines)

    def _extract_error_summary(self, run_result: dict, result_json_path: Optional[str] = None) -> Optional[str]:
        """提取错误摘要（增强版：并行提取 + 合并）

        同时从 run_result 和 pytestlog.json 提取错误信息，然后合并

        Args:
            run_result: upload_scripts_and_run 的返回值
            result_json_path: result.json 的保存路径（可选，用于推断 pytestlog.json 路径）

        Returns:
            str: 合并后的错误摘要，或 None
        """
        try:
            # 1. 优先检查是否有配置清理错误
            errors = run_result.get('errors', [])
            if errors and isinstance(errors, list):
                config_cleanup_msgs = [
                    e['message'] for e in errors
                    if isinstance(e, dict) and e.get('type') == 'config_cleanup'
                ]
                if config_cleanup_msgs:
                    return '\n'.join(config_cleanup_msgs)

            # 2. 并行提取：从 run_result 和 pytestlog.json
            summary_from_run_result = self._extract_from_run_result(run_result)
            summary_from_pytestlog = self._extract_from_pytestlog(run_result, result_json_path)

            # 3. 合并摘要
            if summary_from_run_result and summary_from_pytestlog:
                # 将 pytestlog 的 CheckResult 附加到 run_result 摘要后
                return self._append_checkresult_to_text(summary_from_run_result, summary_from_pytestlog)
            elif summary_from_run_result:
                return summary_from_run_result
            elif summary_from_pytestlog:
                # 只有 pytestlog 有信息，将 CheckResult 列表转换为文本
                return self._append_checkresult_to_text("=== 测试失败 ===", summary_from_pytestlog)
            else:
                return None

        except Exception as e:
            print(f"      ⚠️  提取错误摘要失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    # ========================================================================
    # Markdown报告生成方法 - 从 script_runner_fixer.py 移植
    # ========================================================================

    def _generate_run_result_md(self, run_result: Dict, md_file: str):
        """生成人类可读的Markdown测试报告

        Args:
            run_result: upload_scripts_and_run 的返回值
            md_file: 输出的Markdown文件路径
        """
        import base64

        # 1. 解析 return_info
        try:
            data = run_result.get("data", {})
            inner_data = data.get("data", {})
            return_info_str = inner_data.get("return_info", "{}")
            return_info = json.loads(return_info_str)
        except (json.JSONDecodeError, TypeError, AttributeError) as e:
            # 如果无法解析，生成一个简单的错误报告
            self._write_simple_md_report(md_file, f"无法解析运行结果: {e}")
            return

        # 1.5 检查 return_info 数据类型（修复：防止 json.loads 返回非字典类型）
        if not isinstance(return_info, dict):
            self._write_simple_md_report(
                md_file,
                f"return_info 格式错误：期望字典类型，实际收到 {type(return_info).__name__}。\n"
                f"原始数据: {str(return_info)[:200]}"
            )
            return

        # 2. 提取基本信息
        result = return_info.get("Result", "UNKNOWN")
        elapsed_time = return_info.get("elapsed_time", "UNKNOWN")
        start_time = return_info.get("start_time", "")
        end_time = return_info.get("end_time", "")

        # 3. 查找测试类和步骤（修复：跳过非测试类的键）
        # 已知的非测试类键（这些键虽然以'Test'开头，但不是测试类）
        non_test_class_keys = {
            'TestMaster_version',  # 测试仪版本信息（字符串）
            'TestMaster_version',  # 可能的变体
        }

        test_data = None
        test_class_name = None

        # 遍历所有以'Test'开头的键，找到真正的测试类
        for key in return_info.keys():
            if key.startswith('Test') and key not in non_test_class_keys:
                value = return_info[key]
                # 确保值是字典类型且包含'steps'键
                if isinstance(value, dict) and 'steps' in value:
                    test_data = value
                    test_class_name = key
                    break

        if not test_data:
            # 如果没找到，提供更详细的错误信息
            all_test_keys = [k for k in return_info.keys() if k.startswith('Test')]
            self._write_simple_md_report(
                md_file,
                f"无法找到测试步骤信息\n\n"
                f"调试信息:\n"
                f"- 所有以'Test'开头的键: {all_test_keys}\n"
                f"- 选中的测试类: {test_class_name or '无'}\n"
                f"- test_data类型: {type(return_info.get(all_test_keys[0]) if all_test_keys else 'N/A')}\n"
                f"- 提示: 可能测试类名不符合命名规范，或者return_info结构异常"
            )
            return

        steps = test_data['steps']

        # ⭐ 类型检查：处理单步测试的字典格式
        # test_demo.py只有一个测试步骤，pytest返回字典而非列表
        # 正常测试脚本有多个步骤，pytest返回列表
        if isinstance(steps, dict):
            steps = [steps]

        # 4. 解码base64的辅助函数
        def decode_base64_title(title_list):
            """解码base64编码的标题"""
            if not title_list or not isinstance(title_list, list):
                return "Unknown"

            # 优先使用base64解码的内容
            for item in title_list:
                if isinstance(item, str) and item.startswith('_HTML:b'):
                    try:
                        b64_data = item.split('b', 1)[1].rstrip("'")
                        decoded = base64.b64decode(b64_data).decode('utf-8')
                        return decoded
                    except:
                        continue

            # 如果解码失败，使用第一个非HTML元素
            for item in title_list:
                if isinstance(item, str) and not item.startswith('_HTML:'):
                    return item

            return str(title_list[0]) if title_list else "Unknown"

        # 5. 生成Markdown内容
        md_lines = []

        # 标题
        md_lines.append("# 📊 测试执行结果\n\n")
        md_lines.append(f"**生成时间**: {self._get_current_time()}\n")
        md_lines.append(f"**测试结果**: {'✅ PASS' if result == 'PASS' else '❌ FAIL'}\n")
        if elapsed_time != "UNKNOWN":
            md_lines.append(f"**执行时间**: {elapsed_time}\n")
        md_lines.append("\n---\n\n")

        # 执行概览表格
        md_lines.append("## 📈 执行概览\n\n")
        md_lines.append("| 步骤 | 状态 | 说明 |\n")
        md_lines.append("|------|------|------|\n")

        failed_steps = []
        passed_steps = []

        for step in steps:
            step_name = decode_base64_title(step.get('Title', []))
            step_result = step.get('Result', 'UNKNOWN')

            # 提取步骤说明（去掉步骤名部分）
            step_desc = step_name
            if ':' in step_name:
                parts = step_name.split(':', 1)
                if len(parts) > 1:
                    step_desc = parts[1].strip()
                    # 限制说明长度
                    if len(step_desc) > 50:
                        step_desc = step_desc[:47] + "..."

            status_icon = "✅" if step_result == "PASS" else "❌"
            md_lines.append(f"| {step_desc} | {status_icon} {step_result} | ... |\n")

            if step_result == "FAIL":
                failed_steps.append(step)
            else:
                passed_steps.append(step)

        md_lines.append("\n")

        # 失败步骤详情
        if failed_steps:
            md_lines.append("## 🔍 失败步骤详情\n\n")

            for i, step in enumerate(failed_steps, 1):
                step_name = decode_base64_title(step.get('Title', []))
                md_lines.append(f"### {step_name}\n\n")
                md_lines.append(f"**状态**: ❌ FAIL\n\n")

                # 查找失败的stepLists
                step_lists_raw = step.get('stepLists', [])

                # ⭐ 类型检查和适配：支持字典和列表两种格式
                # pytest 可能返回：
                #   1. 字典（单个检查点）：{"Title": [...], "Result": "INFO", ...}
                #   2. 列表（多个检查点）：[{...}, {...}, ...]
                if isinstance(step_lists_raw, dict):
                    # 单个检查点的情况（字典）：转换为单元素列表
                    step_lists = [step_lists_raw]
                else:
                    # 多个检查点的情况（列表）或空值
                    step_lists = step_lists_raw if step_lists_raw else []

                for step_list in step_lists:
                    if step_list.get('Result') == 'FAIL':
                        # 解码标题
                        list_title = decode_base64_title(step_list.get('Title', []))
                        md_lines.append(f"**子步骤**: {list_title}\n\n")

                        # 提取设备输出
                        check_commands_raw = step_list.get('CheckCommand', {})

                        # ⭐ 类型检查和适配：CheckCommand可能是字典或列表
                        # pytest 可能返回：
                        #   1. 字典（常见格式）：{"send_xxx": {...}, "CheckCommand_xxx": {...}, "layer": "...", ...}
                        #   2. 列表（理论格式）：[{...}, {...}, ...]
                        if isinstance(check_commands_raw, dict):
                            # 字典格式：提取命令项（排除元数据字段）
                            check_commands = [
                                check_commands_raw[k] for k in check_commands_raw.keys()
                                if k.startswith('send_') or k.startswith('CheckCommand_')
                            ]
                        else:
                            # 列表格式（理论上不应该出现，但保持兼容）
                            check_commands = check_commands_raw if check_commands_raw else []

                        if check_commands and len(check_commands) > 0:
                            # 查找第一个包含 send_xxx 的命令项
                            for cmd_item in check_commands:
                                response = None

                                # 查找以 'send_' 开头的键
                                for key in cmd_item.keys():
                                    if key.startswith('send_'):
                                        send_data = cmd_item[key]
                                        # 尝试获取 all_cmds_response 或 last_cmd_response
                                        if 'all_cmds_response' in send_data:
                                            response = send_data['all_cmds_response']
                                            break
                                        elif 'last_cmd_response' in send_data:
                                            response = send_data['last_cmd_response']
                                            break

                                if response:
                                    # 解码 _CMD:b'base64...' 格式
                                    decoded_response = self._decode_cmd_response(response)

                                    md_lines.append("**设备输出**:\n")
                                    md_lines.append("```\n")

                                    # 显示输出（限制长度）
                                    max_length = 10000  # 最多显示10000字符
                                    if len(decoded_response) > max_length:
                                        md_lines.append(decoded_response[:max_length])
                                        md_lines.append(f"\n... (输出过长，已截断，总共 {len(decoded_response)} 字符)")
                                    else:
                                        md_lines.append(decoded_response)

                                    md_lines.append("\n```\n\n")
                                    break  # 找到输出后退出

                md_lines.append("---\n\n")

        # 成功步骤概要
        if passed_steps:
            md_lines.append("## ✅ 成功步骤\n\n")
            for step in passed_steps:
                step_name = decode_base64_title(step.get('Title', []))
                # 简化步骤名
                if ':' in step_name:
                    step_name = step_name.split(':', 1)[1].strip()
                md_lines.append(f"- {step_name}\n")
            md_lines.append("\n")

        # 6. 写入文件
        try:
            with open(md_file, 'w', encoding='utf-8') as f:
                f.writelines(md_lines)
        except Exception as e:
            print(f"      ⚠️  写入Markdown文件失败: {e}")

    def _decode_html_base64(self, data: str) -> str:
        """解码_HTML:b'base64...'格式的数据

        Args:
            data: 可能是 _HTML:b'base64...' 格式的字符串

        Returns:
            解码后的字符串，如果解码失败返回空字符串
        """
        import base64

        if not isinstance(data, str):
            return ""

        # 检查是否是 _HTML:b'...' 格式
        if data.startswith('_HTML:b'):
            try:
                # 找到第一个 ' 的位置（在 b 之后）
                first_quote = data.find("'")
                if first_quote != -1:
                    # 找到第二个 ' 的位置
                    second_quote = data.find("'", first_quote + 1)
                    if second_quote != -1:
                        # 提取中间的 base64 数据
                        b64_data = data[first_quote + 1:second_quote]
                        # 解码
                        decoded = base64.b64decode(b64_data).decode('utf-8')
                        return decoded
            except Exception:
                pass

        # 如果不是HTML格式或解码失败，尝试直接返回
        return data if not data.startswith('_HTML:') else ""

    def _decode_cmd_response(self, response: str) -> str:
        """解码命令响应

        Args:
            response: 可能是 _CMD:b'base64...' 或 _HTML:b'base64...' 格式的响应

        Returns:
            解码后的响应字符串
        """
        import base64

        if not isinstance(response, str):
            return str(response)

        # ⭐ 新增：如果是 HTML 格式，使用专门的解码方法
        if response.startswith('_HTML:b'):
            return self._decode_html_base64(response)

        # 检查是否是 _CMD:b'...' 格式
        if response.startswith('_CMD:b'):
            try:
                # 找到第一个 ' 的位置（在 b 之后）
                first_quote = response.find("'")
                if first_quote != -1:
                    # 找到第二个 ' 的位置
                    second_quote = response.find("'", first_quote + 1)
                    if second_quote != -1:
                        # 提取中间的 base64 数据
                        b64_data = response[first_quote + 1:second_quote]
                        decoded = base64.b64decode(b64_data).decode('utf-8')
                        return decoded
            except:
                pass

        # 如果解码失败，返回原始响应
        return response

    def _write_simple_md_report(self, md_file: str, error_msg: str):
        """写入简单的错误报告

        Args:
            md_file: 输出文件路径
            error_msg: 错误信息
        """
        md_lines = [
            "# 📊 测试执行结果\n\n",
            f"**生成时间**: {self._get_current_time()}\n",
            f"**状态**: ❌ 错误\n\n",
            "---\n\n",
            f"## ⚠️ 错误信息\n\n{error_msg}\n"
        ]

        try:
            with open(md_file, 'w', encoding='utf-8') as f:
                f.writelines(md_lines)
        except Exception as e:
            print(f"      ⚠️  写入简单报告失败: {e}")

    def _get_current_time(self) -> str:
        """获取当前时间字符串

        Returns:
            格式化的时间字符串
        """
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _download_logs_from_smb(self, run_result: Dict, round_dir: str) -> bool:
        """从SMB共享下载测试日志到本地output_log目录

        Args:
            run_result: 运行结果字典（包含temp_dir_unc）
            round_dir: 轮次目录

        Returns:
            bool: 是否下载成功
        """
        try:
            # 检查运行结果是否成功
            if not isinstance(run_result, dict):
                return False

            data = run_result.get("data", {})
            if not isinstance(data, dict):
                return False

            inner_data = data.get("data", {})
            if not isinstance(inner_data, dict):
                return False

            # 获取 temp_dir_unc（在 data.data 层级）
            temp_dir_unc = inner_data.get("temp_dir_unc", "")
            if not temp_dir_unc:
                print(f"      ⏭️  跳过日志下载（未返回 temp_dir_unc，可能是测试失败或SMB未配置）")
                return False

            # 转换UNC路径格式：\\server\share -> //server/share
            smb_path = temp_dir_unc.replace("\\", "/")

            # 创建本地output_log目录
            output_log_dir = os.path.join(round_dir, "output_log")
            os.makedirs(output_log_dir, exist_ok=True)

            print(f"      📥 开始下载日志...")
            print(f"         SMB路径: {smb_path}")
            print(f"         本地目录: {output_log_dir}")

            # 使用smbclient下载所有文件
            import subprocess

            # 构建smbclient命令
            # 提取路径部分：//10.144.41.149/webide/aigc_tool/w14512/temp_xxx
            # 需要转换为：/aigc_tool/w14512/temp_xxx（注意前导斜杠）
            path_parts = smb_path.split('/')
            remote_path = '/' + '/'.join(path_parts[4:]) if len(path_parts) > 4 else '/'

            # 构建命令字符串（使用字符串格式而不是列表格式）
            cmd_str = f"smbclient //{path_parts[2]}/{path_parts[3]} -N -c 'cd {remote_path}; lcd {output_log_dir}; prompt off; recurse; mget *'"

            # 执行下载命令
            result = subprocess.run(
                cmd_str,
                shell=True,  # 使用shell模式
                capture_output=True,
                text=True,
                timeout=60  # 60秒超时
            )

            if result.returncode == 0:
                # 统计下载的文件数量
                downloaded_files = []
                for root, dirs, files in os.walk(output_log_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        rel_path = os.path.relpath(file_path, output_log_dir)
                        downloaded_files.append(rel_path)

                print(f"      ✅ 日志下载成功！共下载 {len(downloaded_files)} 个文件")
                if len(downloaded_files) <= 10:
                    for f in downloaded_files:
                        print(f"         - {f}")
                else:
                    print(f"         文件列表（前10个）:")
                    for f in downloaded_files[:10]:
                        print(f"         - {f}")
                    print(f"         ... 还有 {len(downloaded_files) - 10} 个文件")

                return True
            else:
                print(f"      ⚠️  日志下载失败: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            print(f"      ⚠️  日志下载超时（60秒）")
            return False
        except FileNotFoundError:
            print(f"      ⚠️  smbclient未安装，跳过日志下载")
            print(f"         提示: 安装命令: sudo apt install smbclient")
            return False
        except Exception as e:
            print(f"      ⚠️  日志下载异常: {e}")
            return False

    async def _call_script_fix_skill(
        self,
        script_file: str,
        error_summary: str,
        work_dir: str,
        round_dir: str,  # ⭐ 新增参数：轮次目录
        tc_id: str = None,  # ⭐ 新增参数：测试用例ID（用于同步修复后的脚本）
        tc_output_dir: str = None,  # ⭐ 新增参数：用例输出目录（用于构建主脚本路径）
        tc_dir: str = None  # ⭐ 新增参数：TC 子目录（用于查找配置文件）
    ) -> bool:
        """调用script_fix skill修复脚本（增强版：携带测试意图）

        AI_FingerPrint_UUID: 20260321-YAML-FIX-H3
        """

        # ⭐ 已禁用：script_fix 日志记录（2024-04-19）
        # 原因：避免生成大文件导致 Claude Code 读取时超过 1MB 限制
        # log_dir = os.path.join(work_dir, ".logs")
        # os.makedirs(log_dir, exist_ok=True)
        # log_file = os.path.join(log_dir, "script_fix_log.json")
        # message_logger = MessageLogger(log_file)
        message_logger = None  # 禁用日志记录

        # ⭐ 新增：提取测试意图
        print(f"      🔍 提取测试意图...")
        test_intent = extract_test_intent_from_yaml(work_dir, tc_dir)

        # ⭐ 新增：提取协议类型信息（方案D）
        protocol_info = self._extract_protocol_info_from_yaml(work_dir, tc_dir)

        # 读取 YAML 文件内容（优先从 tc_dir）
        yaml_content = ""
        yaml_file = None
        if tc_dir:
            yaml_file = os.path.join(tc_dir, "test_case.yaml")
            if not os.path.exists(yaml_file):
                yaml_file = None

        if not yaml_file:
            yaml_file = os.path.join(work_dir, "test_case.yaml")

        if os.path.exists(yaml_file):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    yaml_content = f.read()
                print(f"      ✅ 已读取 YAML 文件 ({len(yaml_content)} 字符)")
            except Exception as e:
                print(f"      ⚠️  读取 YAML 文件失败: {e}")

        # 读取 spec.md 文件内容（如果存在）
        spec_content = ""
        spec_paths = [
            os.path.join(work_dir, "templeate", "spec.md"),
            os.path.join(work_dir, "spec.md"),
        ]
        for spec_path in spec_paths:
            if os.path.exists(spec_path):
                try:
                    with open(spec_path, 'r', encoding='utf-8') as f:
                        spec_content = f.read()
                    print(f"      ✅ 已读取 spec.md ({len(spec_content)} 字符)")
                    break
                except Exception as e:
                    print(f"      ⚠️  读取 spec.md 失败: {e}")

        # ⭐ 判断目标文件类型
        target_file = os.path.basename(script_file) if script_file else "unknown"
        is_conftest = (target_file == "conftest.py")

        # ⭐ 智能截断error_summary（方案B：条件截断，阈值20000）
        # 目的：在保证API成功率的前提下，最大化错误信息的完整性
        if error_summary and len(error_summary) > 20000:
            error_summary_for_prompt = error_summary[:20000] + "\n\n... (错误信息已截断，共" + str(len(error_summary)) + "字符)"
            print(f"      ⚠️  error_summary 过长 ({len(error_summary)} 字符)，截断到 20000 字符")
        else:
            error_summary_for_prompt = error_summary
            if error_summary:
                print(f"      ✅ error_summary 完整保留 ({len(error_summary)} 字符)")

        # ⭐ 根据目标文件类型构建不同的prompt
        if is_conftest:
            # conftest.py专用prompt
            prompt = f"""调用 skill: script-fix

## 🎯 修复目标
**当前正在修复：模块级conftest.py**

⚠️ **核心原则**：
- **只修复错误信息中明确指出的问题**
- **不要因为代码看起来"不标准"就主动修复**
- **不要进行格式优化或重构**
- **保持原有的代码结构和格式不变**

## 📋 允许修复的内容
- ✅ 错误信息中指出的具体错误（如 expect 参数错误）
- ✅ 明确的语法错误（如缺少括号、拼写错误）
- ✅ 明确的变量名错误

## 🚫 禁止修复的内容
- ❌ 改变代码结构（如合并函数、拆分函数）
- ❌ 改变装饰器（除非错误信息明确要求）
- ❌ 改变导入语句（除非错误信息明确要求）
- ❌ 添加或删除日志（除非错误信息明确要求）
- ❌ 格式优化或重构
- ❌ 主动修改测试背景的业务逻辑

## ❌ 错误信息
{error_summary_for_prompt if error_summary_for_prompt else "未提供"}

直接修改conftest.py文件，不要创建新文件。
"""
        else:
            # 测试脚本专用prompt（保持原有逻辑）
            prompt = f"""调用 skill: script-fix

## ⚠️ 重要提示
**conftest.py已经经过验证，请不要修改conftest.py！**
- 只修复测试脚本：test_case_0.py
- 不要修复conftest.py
- 不要修复topox

## 📋 协议类型识别（强制遵守）
{protocol_info}

⚠️ **最关键**：修复脚本时必须严格遵守上述协议类型！
- 如果是OSPFv3：所有命令必须是"display ospfv3"、"ospfv3配置"
- 如果是OSPFv2：所有命令必须是"display ospf"、"ospf配置"
- 禁止在修复时改变协议类型！

## 📋 测试意图（最高优先级）
{format_test_intent_for_prompt(test_intent)}

## 📄 YAML 内容
{yaml_content[:1000] if yaml_content else "未提供"}

## 📋 测试规范 (spec.md)
{spec_content[:500] if spec_content else "未提供"}

## ❌ 错误信息
{error_summary_for_prompt if error_summary_for_prompt else "未提供"}

## 🎯 修复要求
1. **协议类型强制校验**：
   - 根据"协议类型识别"部分确定正确的协议版本
   - 修复时必须使用正确的命令前缀（display ospf vs display ospfv3）
   - 修复时必须使用正确的配置命令（ospf vs ospfv3）

2. **首先理解测试意图**：根据上述测试目的和场景理解要验证什么

3. **不要盲目修改**：如果设备输出与预期不符，先确认是配置问题还是预期问题

4. **修复语法错误**：检查 Python 语法、导入语句、变量命名

5. **修复命令行错误**：使用 match_command.py 查找正确命令

6. **修复 CheckCommand 错误**：分析实际设备输出，修正 expect 参数

直接修改脚本文件，不要创建新文件。
"""

        # 📊 消息大小检查和优化
        total_prompt_size = len(prompt)
        print(f"      📊 消息大小: {total_prompt_size} 字符")

        if total_prompt_size > 12000:
            print(f"      ⚠️  消息过大 ({total_prompt_size} 字符)，进一步截断")

            # 进一步截断yaml和spec内容
            if len(yaml_content) > 500:
                yaml_content = yaml_content[:500]
                print(f"      📉 yaml_content截断到500字符")

            if len(spec_content) > 300:
                spec_content = spec_content[:300]
                print(f"      📉 spec_content截断到300字符")

            # 重新构建prompt
            prompt = f"""调用 skill: script-fix

## 📋 协议类型识别（强制遵守）
{protocol_info}

⚠️ **最关键**：修复脚本时必须严格遵守上述协议类型！
- 如果是OSPFv3：所有命令必须是"display ospfv3"、"ospfv3配置"
- 如果是OSPFv2：所有命令必须是"display ospf"、"ospf配置"
- 禁止在修复时改变协议类型！

## 📋 测试意图（最高优先级）
{format_test_intent_for_prompt(test_intent)}

## 📄 YAML 内容
{yaml_content if yaml_content else "未提供"}

## 📋 测试规范 (spec.md)
{spec_content if spec_content else "未提供"}

## ❌ 错误信息
{error_summary_for_prompt if error_summary_for_prompt else "未提供"}

## 🎯 修复要求
1. **协议类型强制校验**：
   - 根据"协议类型识别"部分确定正确的协议版本
   - 修复时必须使用正确的命令前缀（display ospf vs display ospfv3）
   - 修复时必须使用正确的配置命令（ospf vs ospfv3）

2. **首先理解测试意图**：根据上述测试目的和场景理解要验证什么

3. **不要盲目修改**：如果设备输出与预期不符，先确认是配置问题还是预期问题

4. **修复语法错误**：检查 Python 语法、导入语句、变量命名

5. **修复命令行错误**：使用 match_command.py 查找正确命令

6. **修复 CheckCommand 错误**：分析实际设备输出，修正 expect 参数

直接修改脚本文件，不要创建新文件。
"""
            print(f"      📉 优化后消息大小: {len(prompt)} 字符")

        # 🔍 格式验证
        if '\x00' in prompt or '\r' in prompt:
            print(f"      ⚠️  消息包含特殊字符，清理中...")
            prompt = prompt.replace('\x00', '').replace('\r', '')
            print(f"      ✅ 特殊字符已清理")

        options = ClaudeAgentOptions(
            cwd=round_dir,  # ⭐ 修改：使用round_dir作为工作目录，确保script_fix修复正确的文件
            model="anthropic/glm-5",
            setting_sources=["user"],
            permission_mode="bypassPermissions",
        )

        print(f"      📤 调用 script-fix skill...")

        # ⭐ 频率控制：调用前退避
        self._backoff_before_skill_call("script-fix")

        try:
            async for message in query(prompt=prompt, options=options):
                # ⭐ 已禁用：日志记录（2024-04-19）
                # if message_logger:
                #     message_logger.append_message(message)
                pass

                # 打印关键信息
                if hasattr(message, 'content'):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            text = block.text
                            if "修复" in text or "✅" in text or "❌" in text:
                                print(f"      {text[:100]}")
                elif hasattr(message, 'subtype'):
                    if message.subtype == "success":
                        print(f"      ✅ Script-fix skill执行成功")

            # ⭐ 已禁用：保存修复日志到轮次目录（2024-04-19）
            # 原因：复制大日志文件到轮次目录会导致 Claude Code 读取时超过 1MB 限制
            # 解决方案：日志只保存在 .logs/ 目录中，不复制到轮次目录
            # # ⭐ 新增：保存修复日志到轮次目录（与 main_script.py 保持一致）
            # # ⭐ 从 .logs 目录读取日志文件
            # stream_fix_log_path = os.path.join(work_dir, ".logs", "script_fix_log.json")
            # if os.path.exists(stream_fix_log_path):
            #     import shutil
            #     round_log_path = os.path.join(round_dir, "stream_fix_script_response_log.json")
            #     shutil.copy2(stream_fix_log_path, round_log_path)
            #     print(f"      💾 保存修复日志: {os.path.basename(round_dir)}/stream_fix_script_response_log.json")

            # ⭐ 修复Bug：同步修复后的脚本到主目录
            # script_fix skill修改的是轮次目录中的文件
            # 需要将修复后的内容同步回主目录

            # ⭐ 根据目标文件类型确定要同步的文件
            if is_conftest:
                # 修复 conftest.py 的情况
                round_script = os.path.join(round_dir, "conftest.py")
                main_script = os.path.join(work_dir, "conftest.py")
                print(f"      🔍 [SYNC] 修复目标: conftest.py")
            else:
                # 修复 test_case_0.py 的情况
                round_script = os.path.join(round_dir, "test_case_0.py")

                # 🔍 关键修改：构建正确的主脚本路径
                if tc_id and tc_output_dir:
                    # 使用tc_id和tc_output_dir构建绝对路径
                    if os.path.isabs(tc_output_dir):
                        # tc_output_dir是绝对路径
                        main_script = os.path.join(tc_output_dir, f"test_{tc_id.lower()}.py")
                    else:
                        # tc_output_dir是相对路径，需要结合work_dir
                        main_script = os.path.join(work_dir, tc_output_dir, f"test_{tc_id.lower()}.py")
                    print(f"      🔍 [SYNC] 使用tc_id构建路径: {main_script}")
                else:
                    # 降级到旧的逻辑（使用script_file）
                    main_script = script_file
                    print(f"      🔍 [SYNC] 降级到script_file: {main_script}")

            # 🔍 调试信息：打印路径
            print(f"      🔍 [DEBUG] 同步脚本路径信息:")
            print(f"      🔍 [DEBUG]   当前工作目录: {os.getcwd()}")
            print(f"      🔍 [DEBUG]   round_script: {round_script}")
            print(f"      🔍 [DEBUG]   main_script: {main_script}")
            print(f"      🔍 [DEBUG]   main_script绝对路径: {os.path.abspath(main_script)}")
            print(f"      🔍 [DEBUG]   tc_id: {tc_id}")
            print(f"      🔍 [DEBUG]   tc_output_dir: {tc_output_dir}")

            if os.path.exists(round_script):
                print(f"      🔍 [DEBUG]   round_script存在: ✅ (大小: {os.path.getsize(round_script)} 字节)")
                try:
                    # ⭐ 新增：备份主脚本
                    backup_script = None
                    if os.path.exists(main_script):
                        backup_script = f"{main_script}.backup"
                        shutil.copy2(main_script, backup_script)
                        print(f"      💾 已备份主脚本: {backup_script} (大小: {os.path.getsize(main_script)} 字节)")

                    # 确保目标目录存在
                    target_dir = os.path.dirname(main_script)
                    print(f"      🔍 [DEBUG]   目标目录: {target_dir}")
                    os.makedirs(target_dir, exist_ok=True)
                    print(f"      🔍 [DEBUG]   目录创建成功")

                    # 复制修复后的脚本到主目录
                    print(f"      🔍 [DEBUG]   开始复制: {round_script} -> {main_script}")
                    shutil.copy2(round_script, main_script)

                    # ⭐ 新增：验证复制结果
                    if os.path.exists(main_script):
                        file_size = os.path.getsize(main_script)
                        print(f"      🔍 [DEBUG]   复制后文件存在: ✅ (大小: {file_size} 字节)")

                        # 验证文件大小是否一致
                        round_size = os.path.getsize(round_script)
                        if file_size == round_size:
                            print(f"      ✅ 同步成功: {os.path.basename(main_script)} (大小匹配: {file_size} 字节)")
                        else:
                            print(f"      ⚠️  同步警告: 文件大小不匹配 (源: {round_size} 字节, 目标: {file_size} 字节)")
                            # 如果大小不匹配，恢复备份
                            if backup_script and os.path.exists(backup_script):
                                shutil.copy2(backup_script, main_script)
                                print(f"      🔄 已恢复备份")
                    else:
                        print(f"      ❌ 同步失败: 目标文件不存在")
                        # 如果目标文件不存在，恢复备份
                        if backup_script and os.path.exists(backup_script):
                            shutil.copy2(backup_script, main_script)
                            print(f"      🔄 已恢复备份")

                except Exception as e:
                    print(f"      ⚠️  同步脚本失败: {e}")
                    import traceback
                    traceback.print_exc()
                    # 恢复备份
                    if backup_script and os.path.exists(backup_script):
                        try:
                            shutil.copy2(backup_script, main_script)
                            print(f"      🔄 已恢复备份")
                        except Exception as restore_error:
                            print(f"      ❌ 恢复备份失败: {restore_error}")
            else:
                print(f"      🔍 [DEBUG]   round_script不存在: ❌")

            return True

        except Exception as e:
            print(f"      ❌ Script-fix skill执行失败: {e}")
            return False

    def _rollback_config(self, executor_ip: str) -> bool:
        """回滚配置到初始状态（使用 AIGCClient）

        Args:
            executor_ip: 执行机IP

        Returns:
            bool: 回滚是否成功
        """
        try:
            print(f"      🔄 回滚配置到初始状态 (executor_ip: {executor_ip})...")

            # ⭐ 改进：使用 AIGCClient 获取正确的 base_url
            from filter_run_result import AIGCClient
            client = AIGCClient()

            # ⭐ 直接调用 API，而不是使用 restore_configuration() 方法
            # 原因：restore_configuration() 会从配置文件读取 executor_ip
            # 而我们已经有了 executor_ip，不需要重新读取
            import requests

            url = f"{client.base_url}/aigc/restoreconfiguration"
            data = {"executorip": f"{executor_ip}"}

            response = requests.post(
                url,
                json=data,
                proxies={"http": None, "https": None},
                timeout=60
            )

            result = response.json()
            return_code = result.get("return_code", "")
            return_info = result.get("return_info", "")

            if return_code == "200":
                print(f"      ✅ 配置回滚成功")
                return True
            elif return_code == "400" and "环境未部署" in return_info:
                print(f"      ⚠️  环境未部署，跳过回滚")
                return True  # 环境未部署不算失败
            else:
                print(f"      ⚠️  配置回滚失败: {return_info}")
                print(f"      📋 返回码: {return_code}")
                return False

        except requests.exceptions.Timeout:
            print(f"      ⚠️  回滚超时，继续执行")
            return False
        except requests.exceptions.ConnectionError as e:
            print(f"      ⚠️  回滚连接失败: {e}")
            return False
        except Exception as e:
            print(f"      ⚠️  回滚异常: {e}")
            return False

    # =====================================================================
    # 新增辅助方法：协议识别和校验
    # =====================================================================

    def _identify_protocol_type_for_validation(self, yaml_data: dict, yaml_content: str) -> str:
        """从YAML中识别协议类型（用于校验）

        支持的协议类型：
        - 'ospfv2': OSPFv2
        - 'ospfv3': OSPFv3
        - 'isis': IS-IS
        - 'isis-ipv6': IPv6 IS-IS
        - 'bgp': BGP
        - 'bgp-ipv6': BGP IPv6
        - 'ripng': RIPng
        - 'static-ipv6': IPv6静态路由
        - 'unknown': 未知协议
        - 'has-ipv6': 有IPv6地址但协议不明确（仅警告，不报错）

        Args:
            yaml_data: YAML数据字典
            yaml_content: YAML文件内容（用于检测IPv6地址）

        Returns:
            str: 协议类型标识符
        """
        metadata = yaml_data.get('metadata', {})
        desc = metadata.get('description', '').lower()
        name = metadata.get('test_case_name', '').lower()

        # =====================================================
        # 优先级1：从metadata的显式声明识别
        # =====================================================
        if 'ospfv3' in desc or 'ospfv3' in name:
            return 'ospfv3'
        if 'ospfv2' in desc or 'ospfv2' in name or ('ospf ' in desc and 'ospfv3' not in desc):
            return 'ospfv2'
        if 'ospf' in desc or 'ospf' in name:
            # 默认OSPF为OSPFv2，除非明确声明v3
            return 'ospfv2'

        # IPv6 IS-IS
        if re.search(r'ipv6.*isis|isis.*ipv6|IPv6.*IS-IS|IS-IS.*IPv6', desc, re.IGNORECASE) or \
           re.search(r'ipv6.*isis|isis.*ipv6', name, re.IGNORECASE):
            return 'isis-ipv6'

        # IS-IS（默认IPv4）
        if 'isis' in desc or 'isis' in name:
            return 'isis'

        # BGP IPv6
        if re.search(r'bgp.*ipv6|ipv6.*bgp', desc, re.IGNORECASE) or \
           re.search(r'bgp.*ipv6|ipv6.*bgp', name, re.IGNORECASE):
            return 'bgp-ipv6'

        # BGP（默认IPv4）
        if 'bgp' in desc or 'bgp' in name:
            return 'bgp'

        # RIPng
        if 'ripng' in desc or 'ripng' in name:
            return 'ripng'

        # IPv6静态路由
        if re.search(r'ipv6.*static|static.*ipv6', desc, re.IGNORECASE) or \
           re.search(r'ipv6.*static|static.*ipv6', name, re.IGNORECASE):
            return 'static-ipv6'

        # =====================================================
        # 优先级2：从base_config中的配置命令推断
        # =====================================================
        base_config = yaml_data.get('test_background', {}).get('base_config', {})
        config_str = str(base_config).lower()

        if 'ospfv3' in config_str:
            return 'ospfv3'
        if 'ospf' in config_str and 'ospfv3' not in config_str:
            return 'ospfv2'

        if 'isis ipv6' in config_str or 'ipv6 topology' in config_str:
            return 'isis-ipv6'
        if 'isis' in config_str:
            return 'isis'

        if 'ipv6-family' in config_str or 'ipv6 family' in config_str:
            return 'bgp-ipv6'
        if 'bgp' in config_str:
            return 'bgp'

        if 'ripng' in config_str:
            return 'ripng'

        # =====================================================
        # 优先级3：从tasks中的命令推断
        # =====================================================
        tasks = yaml_data.get('tasks', [])
        all_commands = []
        for task in tasks:
            all_commands.extend(task.get('commands', []))
            for verify in task.get('verify', []):
                all_commands.append(verify.get('cmd', ''))

        all_commands_str = ' '.join(all_commands).lower()

        if 'display ospfv3' in all_commands_str:
            return 'ospfv3'
        if 'display ospf' in all_commands_str and 'display ospfv3' not in all_commands_str:
            return 'ospfv2'

        if 'display isis' in all_commands_str and 'ipv6' in all_commands_str:
            return 'isis-ipv6'
        if 'display isis' in all_commands_str:
            return 'isis'

        if 'display bgp' in all_commands_str and 'ipv6' in all_commands_str:
            return 'bgp-ipv6'
        if 'display bgp' in all_commands_str:
            return 'bgp'

        # =====================================================
        # 优先级4：检测IPv6地址（仅作为提示，不报错）
        # =====================================================
        if '2001:' in yaml_content or '::' in yaml_content:
            return 'has-ipv6'

        # =====================================================
        # 无法识别
        # =====================================================
        return 'unknown'

    def _identify_protocol_from_yaml(self, yaml_data: dict) -> str:
        """从YAML识别协议类型

        Args:
            yaml_data: YAML数据字典

        Returns:
            str: 协议类型说明
        """
        metadata_desc = yaml_data.get('metadata', {}).get('description', '')
        metadata_name = yaml_data.get('metadata', {}).get('test_case_name', '')
        yaml_str = str(yaml_data)

        # 检查是否声明为OSPFv3
        if 'OSPFv3' in metadata_desc or 'ospfv3' in metadata_desc.lower() or \
           'OSPFv3' in metadata_name or 'ospfv3' in metadata_name.lower():
            return """**检测到协议类型：OSPFv3**
- 命令前缀：display ospfv3（严格禁止使用display ospf）
- 配置命令：ospfv3 <process-id>（严格禁止使用ospf）
- 邻居状态格式：Full/DR、Full/BDR（使用Router ID匹配，不使用State: Full）
- 验证示例：
  gl.DUT1.CheckCommand('验证邻居',
      cmd='display ospfv3 1 peer',
      expect=['2.2.2.2', 'Full/DR', 'Area: 0.0.0.1'])"""

        # 检查是否有IPv6地址
        if '2001:db8' in yaml_str or '2001:' in yaml_str:
            return """**检测到IPv6地址，推断为OSPFv3协议**
- 命令前缀：display ospfv3（严格禁止使用display ospf）
- 配置命令：ospfv3 <process-id>
- 邻居状态格式：Full/DR、Full/BDR"""

        # 默认为OSPFv2
        return """**协议类型：OSPFv2**
- 命令前缀：display ospf
- 配置命令：ospf <process-id>
- 邻居状态格式：State: Full
- 验证示例：
  gl.DUT1.CheckCommand('验证邻居',
      cmd='display ospf 100 peer',
      expect=['State: Full', 'Area: 0.0.0.1'])"""

    def _extract_verify_from_yaml(self, yaml_data: dict) -> str:
        """从YAML的tasks.verify提取验证点示例

        Args:
            yaml_data: YAML数据字典

        Returns:
            str: 验证点示例字符串
        """
        tasks = yaml_data.get('tasks', [])

        if not tasks:
            return "YAML中无tasks.verify信息"

        examples = []
        for idx, task in enumerate(tasks[:3], 1):  # 只取前3个作为示例
            verify_list = task.get('verify', [])
            if not verify_list:
                continue

            for v in verify_list[:1]:  # 每个task只取第1个verify
                name = v.get('name', '未命名验证')
                device = v.get('device', 'DUT1')
                cmd = v.get('cmd', '')
                expect_match = v.get('expect_match', [])
                expect_not_match = v.get('expect_not_match', [])

                example = f"""**示例{idx}：{name}**
- 设备：{device}
- 命令：{cmd}
- 期望匹配：{expect_match}
- 期望不匹配：{expect_not_match}
- 代码模板：
  gl.{device}.CheckCommand(
      '{name}',
      cmd='{cmd}',
      expect={expect_match},
      expect_count=1,
      relationship='and',
      stop_max_attempt=10,
      wait_fixed=3
  )"""
                examples.append(example)

        return '\n\n'.join(examples) if examples else "无法提取verify示例"

    def _extract_protocol_info_from_yaml(self, work_dir: str, tc_dir: str = None) -> str:
        """从YAML中提取协议类型信息（用于script-fix）

        Args:
            work_dir: 工作目录
            tc_dir: TC 子目录（模块级模式下用于查找配置文件，优先级高于 work_dir）

        Returns:
            str: 协议类型信息
        """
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
            return "⚠️ 无法读取YAML文件"

        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
            yaml_content = f.read()

        # 识别协议版本
        metadata_desc = yaml_data.get('metadata', {}).get('description', '')
        metadata_name = yaml_data.get('metadata', {}).get('test_case_name', '')

        is_ospfv3 = (
            'OSPFv3' in metadata_desc or 'ospfv3' in metadata_desc.lower() or
            'OSPFv3' in metadata_name or 'ospfv3' in metadata_name.lower() or
            '2001:db8' in yaml_content
        )

        if is_ospfv3:
            return """**协议类型：OSPFv3**
- 命令前缀：display ospfv3（不是display ospf）
- 配置命令：ospfv3 <process-id>（不是ospf）
- 邻居状态格式：Full/DR、Full/BDR、Full/Other（不是State: Full）
- IP类型：IPv6"""
        else:
            return """**协议类型：OSPFv2**
- 命令前缀：display ospf
- 配置命令：ospf <process-id>
- 邻居状态格式：State: Full
- IP类型：IPv4"""

    def _pre_validate_yaml_protocol(self, yaml_file: str) -> tuple:
        """预校验YAML文件的协议一致性

        Args:
            yaml_file: YAML文件路径

        Returns:
            (是否通过, 错误列表)
        """
        errors = []

        # ⭐ 新增：检查YAML文件是否存在
        if not os.path.exists(yaml_file):
            errors.append(f"❌ YAML文件不存在: {yaml_file}")
            return False, errors

        # ⭐ 新增：检查YAML文件大小
        file_size = os.path.getsize(yaml_file)
        if file_size == 0:
            errors.append(f"❌ YAML文件为空（0字节）: {yaml_file}")
            return False, errors

        # ⭐ 新增：等待文件稳定（避免并发写入问题）
        import time
        time.sleep(0.5)  # 短暂等待，确保文件写入完成

        # ⭐ 使用带重试的加载方法
        yaml_data, load_error = self._load_yaml_with_retry(yaml_file, max_retries=3, retry_delay=0.5)

        if yaml_data is None:
            # 读取文件内容进行诊断
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    yaml_content = f.read()
            except:
                yaml_content = "无法读取文件内容"

            errors.append(
                f"❌ YAML文件解析失败，返回None: {yaml_file}\n"
                f"   错误: {load_error}\n"
                f"   可能原因：\n"
                f"   1. YAML文件只包含注释（没有实际内容）\n"
                f"   2. YAML文件格式不正确\n"
                f"   3. testcase-to-yaml-converter skill生成失败\n"
                f"   4. 文件并发写入导致内容不完整\n"
                f"   \n"
                f"   文件内容预览（前200字符）：\n"
                f"   {yaml_content[:200] if yaml_content else '文件为空'}"
            )
            return False, errors

        # ⭐ 新增：检查yaml_data是否为字典
        if not isinstance(yaml_data, dict):
            errors.append(
                f"❌ YAML文件格式错误，根节点不是字典: {yaml_file}\n"
                f"   实际类型: {type(yaml_data).__name__}"
            )
            return False, errors

        # 读取文件内容用于协议识别
        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_content = f.read()

        # ====================================================================
        # 1. 使用新的协议白名单识别法
        # ====================================================================
        protocol = self._identify_protocol_type_for_validation(yaml_data, yaml_content)

        # 打印识别结果（便于调试）
        print(f"      🔍 识别协议类型: {protocol}")

        # ====================================================================
        # 2. 根据协议类型进行针对性校验
        # ====================================================================
        base_config = yaml_data.get('test_background', {}).get('base_config', {})
        config_str = str(base_config).lower()

        # --------------------------------------------------------------
        # OSPFv3 校验
        # --------------------------------------------------------------
        if protocol == 'ospfv3':
            if 'ospfv3' not in config_str:
                errors.append(
                    "❌ YAML声明为OSPFv3，但base_config中未找到'ospfv3'配置命令。"
                    "请检查base_config.ospfv3_stub_config等配置部分。"
                )

        # --------------------------------------------------------------
        # IPv6 IS-IS 校验
        # --------------------------------------------------------------
        elif protocol == 'isis-ipv6':
            if 'isis' not in config_str:
                errors.append(
                    "❌ YAML声明为IPv6 IS-IS，但base_config中未找到'isis'配置命令。"
                )
            # 检查是否有IPv6相关配置
            if 'isis ipv6' not in config_str and 'ipv6 topology' not in config_str:
                errors.append(
                    "⚠️  YAML声明为IPv6 IS-IS，但建议配置'isis ipv6'或'ipv6 topology'。"
                )

        # --------------------------------------------------------------
        # BGP IPv6 校验
        # --------------------------------------------------------------
        elif protocol == 'bgp-ipv6':
            if 'bgp' not in config_str:
                errors.append(
                    "❌ YAML声明为BGP IPv6，但base_config中未找到'bgp'配置命令。"
                )
            if 'ipv6-family' not in config_str:
                errors.append(
                    "⚠️  YAML声明为BGP IPv6，但建议配置'ipv6-family'视图。"
                )

        # --------------------------------------------------------------
        # RIPng 校验
        # --------------------------------------------------------------
        elif protocol == 'ripng':
            if 'ripng' not in config_str:
                errors.append(
                    "❌ YAML声明为RIPng，但base_config中未找到'ripng'配置命令。"
                )

        # --------------------------------------------------------------
        # 有IPv6地址但协议不明确（仅警告，不报错）
        # --------------------------------------------------------------
        elif protocol == 'has-ipv6':
            # 只打印提示，不作为错误
            print(f"      💡 检测到IPv6地址，但无法识别具体协议类型。")
            print(f"      💡 建议在metadata的test_case_name或description中明确声明协议类型（如'OSPFv3'、'IPv6 IS-IS'等）。")

        # --------------------------------------------------------------
        # 未知协议（不做校验）
        # --------------------------------------------------------------
        elif protocol == 'unknown':
            print(f"      💡 无法识别协议类型，跳过协议一致性校验。")

        # ====================================================================
        # 3. 检查tasks中的命令是否与识别的协议一致
        # ====================================================================
        tasks = yaml_data.get('tasks', [])

        # OSPFv3 特定校验
        if protocol == 'ospfv3':
            for idx, task in enumerate(tasks, 1):
                commands = task.get('commands', [])
                verify = task.get('verify', [])

                # 检查send_cmd的命令
                for cmd in commands:
                    if 'display ospf ' in cmd and 'display ospfv3' not in cmd:
                        errors.append(
                            f"❌ 任务{idx}：YAML声明为OSPFv3，但命令使用了OSPFv2格式：'{cmd}'。"
                            f"应该使用'display ospfv3'而不是'display ospf'。"
                        )

                # 检查verify的命令
                for v in verify:
                    cmd = v.get('cmd', '')
                    if 'display ospf ' in cmd and 'display ospfv3' not in cmd:
                        errors.append(
                            f"❌ 任务{idx}：验证命令使用了OSPFv2格式：'{cmd}'。"
                            f"YAML声明为OSPFv3，应该使用'display ospfv3'。"
                        )

        return len(errors) == 0, errors

    def _validate_generated_code_consistency(
        self,
        yaml_file: str,
        script_file: str = None,
        conftest_file: str = None
    ) -> tuple:
        """校验生成的代码是否与YAML一致

        Args:
            yaml_file: YAML文件路径
            script_file: 脚本文件路径（可选）
            conftest_file: conftest文件路径（可选）

        Returns:
            (是否通过, 错误列表)
        """
        errors = []

        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
            yaml_content = f.read()

        # 识别协议版本
        is_ospfv3 = (
            'OSPFv3' in yaml_content or
            'ospfv3' in yaml_content.lower() or
            '2001:db8' in yaml_content
        )

        # 校验脚本文件
        if script_file and os.path.exists(script_file):
            with open(script_file, 'r', encoding='utf-8') as f:
                script_content = f.read()

            # 检查命令前缀
            if is_ospfv3:
                # 应该使用display ospfv3
                import re
                ospf_commands = re.findall(
                    r'display ospf[v3]?\s+\w+',
                    script_content
                )
                for cmd in ospf_commands:
                    if 'display ospfv3' not in cmd:
                        errors.append(
                            f"❌ 脚本文件{os.path.basename(script_file)}："
                            f"使用了OSPFv2命令'{cmd}'，但YAML是OSPFv3。"
                        )

                # 检查配置命令
                if re.search(r'\bospf\s+\d+', script_content):
                    errors.append(
                        f"❌ 脚本文件{os.path.basename(script_file)}："
                        f"使用了OSPFv2配置'ospf <id>'，应该是'ospfv3 <id>'。"
                    )

        # 校验conftest文件
        if conftest_file and os.path.exists(conftest_file):
            with open(conftest_file, 'r', encoding='utf-8') as f:
                conftest_content = f.read()

            if is_ospfv3:
                # 检查配置命令
                if re.search(r'\bospf\s+\{', conftest_content):
                    errors.append(
                        f"❌ conftest.py：使用了OSPFv2配置'ospf {{'，应该是'ospfv3 {{'。"
                    )

                # 检查验证命令
                if 'display ospf ' in conftest_content:
                    import re
                    ospf_commands = re.findall(
                        r'display ospf[v3]?\s+\w+',
                        conftest_content
                    )
                    for cmd in ospf_commands:
                        if 'display ospfv3' not in cmd:
                            errors.append(
                                f"❌ conftest.py：使用了OSPFv2命令'{cmd}'，"
                                f"但YAML是OSPFv3。"
                            )

        return len(errors) == 0, errors

    # =====================================================================
    # ⭐ 新增：CheckCommand API 校验和修复
    # =====================================================================

    def _validate_and_fix_checkcommand_api(self, script_path: str) -> None:
        """
        校验并修复 CheckCommand API 使用问题（非阻塞版本）

        功能：
        1. 检测 CheckCommand API 使用问题
        2. 自动修复可修复的问题
        3. 记录无法修复的问题（不阻塞）
        4. 保存修复后的脚本
        5. 输出校验摘要

        Args:
            script_path: 生成的测试脚本路径

        Returns:
            None (非阻塞，总是继续执行)

        集成点：main_yaml_to_script.py, Line 2778 之后
        """
        try:
            # 尝试导入 checkcommand_validator
            from checkcommand_validator import CheckCommandValidator
        except ImportError:
            print(f"  ⚠️  CheckCommand API 校验模块未找到，跳过校验")
            return

        print(f"  📋 开始扫描脚本...")

        try:
            # 初始化校验器
            auto_fix_level = getattr(self, 'checkcommand_auto_fix_level', 'moderate')
            validator = CheckCommandValidator(auto_fix_level=auto_fix_level)

            # 读取脚本
            with open(script_path, 'r', encoding='utf-8') as f:
                original_content = f.read()

            # 检测问题
            issues = validator.detector.detect(original_content)

            if not issues:
                print(f"  ✅ 未检测到 CheckCommand API 使用问题")
                return

            # 分类问题
            classification = validator.classifier.classify(issues)

            # 统计问题
            auto_fixable_count = len(classification.auto_fixable)
            need_manual_count = len(classification.need_manual)
            warning_count = len([i for i in issues if i.severity.value == 'warning'])

            print(f"  🔍 检测结果:")
            print(f"     - 总问题数: {len(issues)} 个")
            print(f"     - 可自动修复: {auto_fixable_count} 个")
            print(f"     - 需手动处理: {need_manual_count} 个")
            print(f"     - 警告提示: {warning_count} 个")

            # 修复可自动修复的问题
            if auto_fixable_count > 0:
                print(f"  🔧 正在修复可自动修复的问题...")
                fix_result = validator.fixer.fix(original_content, classification.auto_fixable)

                # 验证修复结果
                validation = validator.validator.validate(fix_result.fixed_content)

                if validation.is_valid and fix_result.fixed_content != original_content:
                    # 备份原文件
                    backup_path = f"{script_path}.backup"
                    with open(backup_path, 'w', encoding='utf-8') as f:
                        f.write(original_content)

                    # 写入修复后的内容
                    with open(script_path, 'w', encoding='utf-8') as f:
                        f.write(fix_result.fixed_content)

                    print(f"  ✅ 已修复 {auto_fixable_count} 个问题")
                    print(f"  💾 原文件备份为: {os.path.basename(backup_path)}")

                    # 输出修复详情
                    for issue in classification.auto_fixable[:5]:
                        print(f"     - {issue.message}")
                    if len(classification.auto_fixable) > 5:
                        print(f"     ... 还有 {len(classification.auto_fixable) - 5} 条修复记录")
                elif not validation.is_valid:
                    print(f"  ⚠️  修复后存在语法错误，不保存修复结果")
                    for error in validation.syntax_errors:
                        print(f"     - Line {error.line}: {error.message}")

            # 处理无法自动修复的问题（记录但不阻塞）
            if need_manual_count > 0:
                print(f"  ⚠️  存在 {need_manual_count} 个无法自动修复的问题:")
                for issue in classification.need_manual[:5]:
                    print(f"     - {issue.type} (Line {issue.line_number}): {issue.message}")
                    if issue.suggestion:
                        print(f"       💡 建议: {issue.suggestion}")
                if len(classification.need_manual) > 5:
                    print(f"     ... 还有 {len(classification.need_manual) - 5} 个问题")

                print(f"  ⏭️  继续执行，将尝试通过运行时修复流程处理")

            # 处理警告
            if warning_count > 0:
                warnings_list = [i for i in issues if i.severity.value == 'warning']
                print(f"  💡 {warning_count} 个警告提示:")
                for warning in warnings_list[:3]:
                    print(f"     - {warning.message}")
                if len(warnings_list) > 3:
                    print(f"     ... 还有 {len(warnings_list) - 3} 条警告")

            print(f"  ✅ CheckCommand API 校验完成")

        except Exception as e:
            print(f"  ❌ CheckCommand API 校验异常: {e}")
            import traceback
            print(f"     {traceback.format_exc().split(chr(10))[-2]}")
            print(f"  ⏭️  继续执行")

    # =====================================================================
    # 原有方法
    # =====================================================================

    def _print_summary(self):
        """打印总结信息（增强版）"""

        print(f"\n{'='*80}")
        print(f"📊 处理总结")
        print(f"{'='*80}")
        print(f"总测试用例数: {self.stats['total_test_cases']}")
        print(f"YAML生成成功: {self.stats['yaml_success']}")
        print(f"YAML生成失败: {self.stats['yaml_failed']}")

        # ⭐ 新增：增量检查模式统计
        if self.stats['skipped'] > 0 or self.stats['regenerated'] > 0:
            print(f"跳过（已完整）: {self.stats['skipped']}")
            print(f"重新生成: {self.stats['regenerated']}")

        print(f"脚本生成成功: {self.stats['script_success']}")
        print(f"脚本生成失败: {self.stats['script_failed']}")

        if self.enable_run_and_fix:
            print(f"测试通过: {self.stats['test_passed']}")
            print(f"测试失败: {self.stats['test_failed']}")

            if self.stats['test_passed'] + self.stats['test_failed'] > 0:
                pass_rate = self.stats['test_passed'] / (self.stats['test_passed'] + self.stats['test_failed']) * 100
                print(f"通过率: {pass_rate:.1f}%")

        # ⭐ 新增：语义裁判官统计
        if self.stats['semantic_evaluations'] > 0:
            print(f"\n语义裁判官统计:")
            print(f"  评估次数: {self.stats['semantic_evaluations']}")
            print(f"  脚本错误: {self.stats['semantic_script_errors']}")
            print(f"  设备Bug: {self.stats['semantic_device_bugs']}")
            print(f"  不确定: {self.stats['semantic_uncertain']}")

        print(f"{'='*80}\n")

        # ⭐ 新增：生成总体报告文件
        self._generate_summary_report()

    # =====================================================================
    # ⭐ 新增：测试用例详情记录和报告生成辅助方法
    # =====================================================================

    def _record_test_case_detail(self, folder_path, tc_id, tc_data,
                                yaml_status, script_status, test_status,
                                total_rounds=0, final_round_dir=None,
                                failure_info=None, semantic_eval=None,
                                rounds_history=None):
        """记录单个测试用例的详细信息

        Args:
            folder_path: 功能文件夹相对路径
            tc_id: 测试用例ID (TC001, TC002, ...)
            tc_data: 测试用例数据字典
            yaml_status: YAML生成状态 (success, failed, skipped)
            script_status: 脚本生成状态 (success, failed, skipped)
            test_status: 测试运行状态 (passed, failed, not_run)
            total_rounds: 总运行轮次
            final_round_dir: 最终成功的轮次目录
            failure_info: 失败信息字典
            semantic_eval: 语义裁判官评估结果
            rounds_history: 轮次历史列表
        """
        detail = {
            'folder_path': folder_path,
            'tc_id': tc_id,
            'description': tc_data.get('description', '') if tc_data else '',
            'yaml_status': yaml_status,
            'script_status': script_status,
            'test_status': test_status,
            'total_rounds': total_rounds,
            'final_round_dir': final_round_dir,
            'failure_info': failure_info or {},
            'semantic_evaluation': semantic_eval or {},
            'rounds_history': rounds_history or [],
        }

        self.test_case_details.append(detail)

    def _group_by_folder(self, details):
        """按文件夹分组测试用例详情

        Args:
            details: 测试用例详情列表

        Returns:
            dict: {folder_path: [detail1, detail2, ...]}
        """
        grouped = {}
        for detail in details:
            folder = detail.get('folder_path', 'Unknown')
            if folder not in grouped:
                grouped[folder] = []
            grouped[folder].append(detail)
        return grouped

    def _get_status_emoji(self, detail):
        """获取状态对应的emoji符号和文本

        Args:
            detail: 测试用例详情

        Returns:
            tuple: (status_text, yaml_emoji, script_emoji, run_emoji)
        """
        # 确定总体状态
        if detail['test_status'] == 'passed':
            status_text = '✅ 通过'
        elif detail['test_status'] == 'failed':
            status_text = '❌ 失败'
        elif detail['test_status'] == 'not_run':
            status_text = '⏭️ 未运行'
        else:
            # 根据script_status决定
            if detail['script_status'] == 'skipped':
                status_text = '⏭️ 跳过'
            else:
                status_text = '❌ 失败'

        # YAML/脚本/运行图标
        yaml_emoji = "✅" if detail['yaml_status'] == 'success' else "❌"
        script_emoji = "✅" if detail['script_status'] == 'success' else "❌"

        if detail['test_status'] == 'passed':
            run_emoji = "✅"
        elif detail['test_status'] == 'failed':
            run_emoji = "❌"
        elif detail['test_status'] == 'not_run':
            run_emoji = "⏭️"
        else:
            run_emoji = "❓"

        return status_text, yaml_emoji, script_emoji, run_emoji

    def _write_summary_statistics(self, f):
        """写入统计信息到报告文件"""
        output_base_dir = self._get_output_base_dir()

        f.write("# 测试脚本生成报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**根目录**: {self.root_dir}\n\n")
        f.write(f"**输出目录**: {output_base_dir}\n\n")

        f.write("## 统计信息\n\n")
        f.write(f"- **总测试用例数**: {self.stats['total_test_cases']}\n")
        f.write(f"- **YAML生成成功**: {self.stats['yaml_success']}\n")
        f.write(f"- **YAML生成失败**: {self.stats['yaml_failed']}\n")

        # 增量检查模式统计
        if self.stats['skipped'] > 0 or self.stats['regenerated'] > 0:
            f.write(f"- **跳过（已完整）**: {self.stats['skipped']}\n")
            f.write(f"- **重新生成**: {self.stats['regenerated']}\n")

        f.write(f"- **脚本生成成功**: {self.stats['script_success']}\n")
        f.write(f"- **脚本生成失败**: {self.stats['script_failed']}\n")

        if self.enable_run_and_fix:
            f.write(f"- **测试通过**: {self.stats['test_passed']}\n")
            f.write(f"- **测试失败**: {self.stats['test_failed']}\n")
            if self.stats.get('config_cleanup_errors', 0) > 0:
                f.write(f"- **配置未清除**: {self.stats['config_cleanup_errors']}\n")
            if self.stats['test_passed'] + self.stats['test_failed'] > 0:
                pass_rate = self.stats['test_passed'] / (self.stats['test_passed'] + self.stats['test_failed']) * 100
                f.write(f"- **通过率**: {pass_rate:.1f}%\n")

        # 语义裁判官统计
        if self.stats['semantic_evaluations'] > 0:
            f.write("\n## 语义裁判官统计\n\n")
            f.write(f"- **评估次数**: {self.stats['semantic_evaluations']}\n")
            f.write(f"- **脚本错误**: {self.stats['semantic_script_errors']}\n")
            f.write(f"- **设备Bug**: {self.stats['semantic_device_bugs']}\n")
            f.write(f"- **不确定**: {self.stats['semantic_uncertain']}\n")

        # 成功率
        if self.stats['total_test_cases'] > 0:
            success_rate = self.stats['yaml_success'] / self.stats['total_test_cases'] * 100
            f.write(f"\n## 成功率\n\n")
            f.write(f"**{success_rate:.1f}%** ({self.stats['yaml_success']}/{self.stats['total_test_cases']})\n")

    def _write_detailed_list(self, f, grouped_details):
        """写入测试用例详细列表"""
        f.write("\n---\n\n")
        f.write("## 测试用例详细列表\n\n")

        # 按文件夹分组输出
        for folder_path in sorted(grouped_details.keys()):
            details = grouped_details[folder_path]

            f.write(f"### {folder_path}\n\n")
            f.write("| 测试用例 | 描述 | 状态 | YAML | 脚本 | 运行 | 轮次 | 失败原因 |\n")
            f.write("|---------|------|------|------|------|------|------|---------|\n")

            for detail in details:
                tc_id = detail['tc_id']
                desc = detail['description'][:50] + '...' if len(detail['description']) > 50 else detail['description']

                status_text, yaml_emoji, script_emoji, run_emoji = self._get_status_emoji(detail)

                # 失败原因
                failure_reason = "-"
                if detail['test_status'] == 'failed' and detail['failure_info']:
                    failure_reason = detail['failure_info'].get('error_message', '未知错误')[:50]
                elif detail['yaml_status'] == 'failed':
                    failure_reason = "YAML生成失败"
                elif detail['script_status'] == 'failed':
                    failure_reason = "脚本生成失败"

                f.write(f"| {tc_id} | {desc} | {status_text} | {yaml_emoji} | {script_emoji} | {run_emoji} | {detail['total_rounds']} | {failure_reason} |\n")

            f.write("\n")

    def _write_failure_analysis(self, f):
        """写入失败测试用例分析"""
        # 找出所有失败的测试用例
        failed_details = [d for d in self.test_case_details
                         if d['test_status'] == 'failed' or d['yaml_status'] == 'failed' or d['script_status'] == 'failed']

        if not failed_details:
            return

        f.write("---\n\n")
        f.write("## 失败测试用例分析\n\n")

        for detail in failed_details:
            tc_id = detail['tc_id']
            desc = detail['description']

            f.write(f"### {tc_id} - {desc}\n\n")

            # 基本信息
            f.write("**基本信息**\n")
            f.write(f"- **测试用例ID**: {tc_id}\n")
            f.write(f"- **描述**: {desc}\n")

            # 确定失败阶段
            if detail['yaml_status'] == 'failed':
                failure_stage = "YAML生成"
                status_text = "❌ 失败"
            elif detail['script_status'] == 'failed':
                failure_stage = "脚本生成"
                status_text = "❌ 失败"
            elif detail['test_status'] == 'failed':
                failure_stage = "测试执行"
                status_text = "❌ 失败"
                f.write(f"- **运行轮次**: {detail['total_rounds']}轮")
                if detail['total_rounds'] >= self.max_fix_rounds:
                    f.write(f"（达到最大轮次限制）\n")
                else:
                    f.write(f"\n")
            else:
                failure_stage = "未知"
                status_text = "❓ 未知"

            f.write(f"- **状态**: {status_text}\n")
            f.write(f"- **失败阶段**: {failure_stage}\n")

            # 失败原因
            if detail['failure_info']:
                f.write("\n**失败原因**\n")
                f.write(f"- **错误类型**: {detail['failure_info'].get('error_type', '未知')}\n")
                f.write(f"- **错误信息**: {detail['failure_info'].get('error_message', '无')}\n")

                error_details = detail['failure_info'].get('error_details', '')
                if error_details:
                    f.write(f"- **详细描述**: \n```\n{error_details[:500]}\n```\n")

            # 语义裁判官评估
            if detail['semantic_evaluation']:
                f.write("\n**语义裁判官评估**\n")
                eval_result = detail['semantic_evaluation'].get('result', '未知')
                confidence = detail['semantic_evaluation'].get('confidence', '未知')
                reason = detail['semantic_evaluation'].get('reason', '')
                suggestions = detail['semantic_evaluation'].get('suggestions', [])

                result_map = {
                    'script_error': '脚本错误',
                    'device_bug': '设备Bug',
                    'uncertain': '不确定'
                }
                f.write(f"- **评估结果**: {result_map.get(eval_result, eval_result)}（置信度: {confidence}）\n")

                if reason:
                    f.write(f"- **原因**: {reason[:200]}\n")

                if suggestions:
                    f.write("- **建议**: \n")
                    for suggestion in suggestions:
                        f.write(f"  1. {suggestion}\n")

            # 轮次历史
            if detail['rounds_history']:
                f.write("\n**修复历史**\n")
                f.write("| 轮次 | 状态 | 错误类型 | 错误描述 |\n")
                f.write("|------|------|----------|----------|\n")

                for round_info in detail['rounds_history']:
                    status_icon = "✅" if round_info['status'] == 'passed' else "❌"
                    error_type = round_info.get('error_type', '-')
                    error_desc = round_info.get('error', '')[:50]
                    f.write(f"| {round_info['round']} | {status_icon} {round_info['status']} | {error_type} | {error_desc} |\n")

            f.write("\n")

    def _write_success_summary(self, f):
        """写入成功测试用例摘要"""
        # 找出所有通过的测试用例
        passed_details = [d for d in self.test_case_details if d['test_status'] == 'passed']

        if not passed_details:
            return

        f.write("---\n\n")
        f.write("## 成功测试用例摘要\n\n")

        f.write("### 通过统计\n\n")
        f.write(f"- **总通过数**: {len(passed_details)}\n")

        if passed_details:
            avg_rounds = sum(d['total_rounds'] for d in passed_details) / len(passed_details)
            min_rounds = min(d['total_rounds'] for d in passed_details)
            max_rounds = max(d['total_rounds'] for d in passed_details)

            f.write(f"- **平均轮次**: {avg_rounds:.1f}轮\n")
            f.write(f"- **最少轮次**: {min_rounds}轮\n")
            f.write(f"- **最多轮次**: {max_rounds}轮\n")

        f.write("\n### 通过测试用例列表\n\n")
        f.write("| 测试用例 | 描述 | 轮次 | 效率 |\n")
        f.write("|---------|------|------|------|\n")

        for detail in passed_details:
            tc_id = detail['tc_id']
            desc = detail['description'][:40] + '...' if len(detail['description']) > 40 else detail['description']
            rounds = detail['total_rounds']

            # 计算效率星星
            if rounds <= 1:
                efficiency = '⭐⭐⭐⭐⭐'
            elif rounds <= 2:
                efficiency = '⭐⭐⭐⭐'
            elif rounds <= 3:
                efficiency = '⭐⭐⭐'
            elif rounds <= 5:
                efficiency = '⭐⭐'
            else:
                efficiency = '⭐'

            f.write(f"| {tc_id} | {desc} | {rounds} | {efficiency} |\n")

    def _write_directory_structure(self, f):
        """写入输出目录结构说明"""
        f.write("\n---\n\n")
        f.write("## 输出目录结构\n\n")
        f.write("```\n")
        f.write("output_dir/\n")
        f.write("├── 功能目录1/\n")
        f.write("│   ├── TC001/              ← 测试用例1\n")
        f.write("│   │   ├── testCase.json\n")
        f.write("│   │   ├── testCase.md\n")
        f.write("│   │   ├── test_case.yaml   ← 最终YAML\n")
        f.write("│   │   ├── default.topox    ← 拓扑文件\n")
        f.write("│   │   ├── conftest.py      ← 测试配置\n")
        f.write("│   │   ├── test_case_0.py   ← 测试脚本\n")
        f.write("│   │   ├── 0/, 1/, 2/, ...  ← 轮次目录（如果运行并修复）\n")
        f.write("│   │   │   ├── test_case_0.py\n")
        f.write("│   │   │   ├── conftest.py\n")
        f.write("│   │   │   ├── result.json\n")
        f.write("│   │   │   ├── run_result.md\n")
        f.write("│   │   │   └── *_skill_log.json\n")
        f.write("│   │   └── ...（其他日志文件）\n")
        f.write("│   └── TC002/              ← 测试用例2（如果有）\n")
        f.write("│       └── ...\n")
        f.write("└── 功能目录2/\n")
        f.write("    └── ...\n")
        f.write("```\n\n")
        f.write("**说明**：\n\n")
        f.write("- 每个测试用例（TC001, TC002, ...）都有独立的测试环境\n")
        f.write("- 每个测试用例都有自己的 `test_background`、topox、conftest\n")
        f.write("- 即使设备名称相同（如都是 DUT1, RT1），具体配置也可能不同\n")
        f.write("- 轮次目录（0/, 1/, 2/, ...）记录了每次修复的脚本快照和运行结果\n")

    # =====================================================================
    # ⭐ 结束：新增辅助方法
    # =====================================================================

    def _generate_summary_report(self):
        """生成总体报告文件"""
        output_base_dir = self._get_output_base_dir()
        report_file = os.path.join(output_base_dir, "generation_summary.md")

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                # 1. 写入统计信息
                self._write_summary_statistics(f)

                # 2. 写入测试用例详细列表
                if self.test_case_details:
                    grouped_details = self._group_by_folder(self.test_case_details)
                    self._write_detailed_list(f, grouped_details)

                    # 3. 写入失败分析
                    self._write_failure_analysis(f)

                    # 4. 写入成功摘要
                    self._write_success_summary(f)

                # 5. 写入目录结构说明
                self._write_directory_structure(f)

            print(f"📄 总体报告已生成: {report_file}")

        except Exception as e:
            print(f"⚠️  生成总体报告失败: {e}")


def main():
    """主函数"""

    parser = argparse.ArgumentParser(
        description="YAML驱动测试脚本生成器（流水线式处理）"
    )
    parser.add_argument(
        "--testcasedir",
        required=True,
        help="测试点根目录"
    )
    parser.add_argument(
        "--user",
        default="",
        help="用户名（新用户模式）"
    )
    parser.add_argument(
        "--yaml-rounds",
        type=int,
        default=DEFAULT_YAML_ROUNDS,
        help=f"YAML迭代轮次（默认: {DEFAULT_YAML_ROUNDS}）"
    )
    parser.add_argument(
        "--disable-run-and-fix",
        action="store_true",
        help="禁用运行并修复（包括conftest.py验证和测试脚本修复）"
    )
    parser.add_argument(
        "--max-fix-rounds",
        type=int,
        default=DEFAULT_MAX_FIX_ROUNDS,
        help=f"最大修复轮次（默认: {DEFAULT_MAX_FIX_ROUNDS}）"
    )
    parser.add_argument(
        "--version-path",
        default=r"\\10.153.3.229\软件平台3\V7DEV\V9R1\B97D001\版本\simware9\version\release",
        help=f"simware版本路径（默认: \\\\10.153.3.125\\cilibv9\\V9R1\\trunk\\20260320034254916\\product\\simware9\\version\\release）"
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="保留临时工作目录（默认：测试成功时自动清理）"
    )
    # ⭐ 新增：增量检查模式参数
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制重新生成所有测试用例（忽略已存在的完整文件）"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="仅检查不生成，报告哪些测试用例不完整"
    )
    # ⭐ 新增：并发处理参数
    parser.add_argument(
        "--concurrency",
        type=int,
        default=1,
        help="并发处理数量（默认：1）"
    )
    # ⭐ 新增：重复目录处理参数
    parser.add_argument(
        "--clean-duplicates",
        action="store_true",
        help="清理大小写不同的重复目录，合并到标准名称"
    )
    # ⭐ 新增：工作区参数（默认：scriptgen）
    parser.add_argument(
        "--workspace",
        default="scriptgen",
        help="工作区名称（默认：scriptgen）"
    )

    args = parser.parse_args()

    # ⭐ 新增：计算项目路径（多用户环境）
    project_path = fr"/home/{args.user}/project/" if args.user else "."
    if not os.path.exists(project_path):
        print(f"{project_path}不存在，请校验用户名是否正确")
        sys.exit(1)
    workspace_tmp = args.workspace

    # 创建处理器
    processor = PipelineYAMLToScriptProcessor(
        project_all=project_path,
        workspace_all=workspace_tmp,
        root_dir=args.testcasedir,
        user=args.user,
        yaml_rounds=args.yaml_rounds,
        enable_run_and_fix=not args.disable_run_and_fix,
        max_fix_rounds=args.max_fix_rounds,
        version_path=args.version_path,
        keep_temp=args.keep_temp,  # ⭐ 新增：传递 keep_temp 参数
        force=args.force,  # ⭐ 新增：传递 force 参数
        check_only=args.check_only,  # ⭐ 新增：传递 check_only 参数
        concurrency=args.concurrency,  # ⭐ 新增：传递 concurrency 参数
        clean_duplicates=args.clean_duplicates  # ⭐ 新增：传递 clean_duplicates 参数
    )

    # 运行
    asyncio.run(processor.process_all())


if __name__ == "__main__":
    main()
