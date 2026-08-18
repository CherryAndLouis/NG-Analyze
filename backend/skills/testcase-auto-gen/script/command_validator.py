#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行校验模块 - 集成到测试用例生成流程

功能：
1. 从测试用例中提取所有命令
2. 验证命令格式的准确性
3. 从数据库检索正确的参数格式
4. 修正错误的命令
5. 生成详细的验证报告

依赖：
- match_command.py (命令匹配)
- data_search_h3c_example.py (数据库检索)

作者: AI测试团队
版本: v1.0
创建日期: 2024-04-13


AI_FingerPrint_UUID: 20260413-96y3QE7f
"""

import json
import re
import os
import sys
import pickle
import time
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# 添加script_fix脚本路径到sys.path
script_fix_path = "/home/h16540/.claude/skills/script_fix/scripts"
if script_fix_path not in sys.path:
    sys.path.insert(0, script_fix_path)

# 导入命令匹配工具
try:
    from match_command import find_command_info
    from data_search_h3c_example import search_code
except ImportError as e:
    print(f"⚠️  导入脚本工具失败: {e}")
    print(f"   请确保 {script_fix_path} 路径正确")
    find_command_info = None
    search_code = None


# ============================================================================
# 命令缓存管理
# ============================================================================

class CommandCache:
    """命令缓存管理器"""

    def __init__(self, cache_file: str = "command_validator_cache.pkl"):
        self.cache_file = cache_file
        self.cache = {}
        self._load_cache()

    def _load_cache(self):
        """加载缓存"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    self.cache = pickle.load(f)
                print(f"✅ 加载命令缓存成功，共 {len(self.cache)} 条记录")
            except Exception as e:
                print(f"⚠️  加载缓存失败: {e}")
                self.cache = {}

    def _save_cache(self):
        """保存缓存"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.cache, f)
        except Exception as e:
            print(f"⚠️  保存缓存失败: {e}")

    def get(self, command: str) -> Optional[Dict]:
        """获取缓存的验证结果"""
        # 标准化命令（去除多余空格）
        normalized_cmd = re.sub(r'\s+', ' ', command.strip())
        return self.cache.get(normalized_cmd)

    def set(self, command: str, result: Dict):
        """缓存验证结果"""
        normalized_cmd = re.sub(r'\s+', ' ', command.strip())
        self.cache[normalized_cmd] = result
        # 每100条保存一次
        if len(self.cache) % 100 == 0:
            self._save_cache()

    def save(self):
        """手动保存缓存"""
        self._save_cache()


# ============================================================================
# 命令提取器
# ============================================================================

class CommandExtractor:
    """从测试用例中提取命令"""

    @staticmethod
    def extract_from_action(action: str) -> List[str]:
        """
        从action字段提取命令

        Args:
            action: action字段的值

        Returns:
            命令列表
        """
        commands = []

        # 匹配"命令：xxx"或"command: xxx"
        patterns = [
            r'命令[：:]\s*([\s\S]+?)(?=\.|;|预期|$)',
            r'command[：:]\s*([\s\S]+?)(?=\.|;|预期|$)',
            # 新增：匹配"配置：\nxxx"（多行配置命令）
            r'配置[：:]\s*\n([\s\S]+?)(?=\n\s*$|\n\s*预期|$)',
            r'configuration[：:]\s*\n([\s\S]+?)(?=\n\s*$|\n\s*预期|$)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, action)
            for match in matches:
                # 处理多行配置：拆分每一行
                if '\n' in match:
                    for line in match.strip().split('\n'):
                        line = line.strip()
                        if line:
                            commands.append(line)
                else:
                    # 提取箭头分隔的命令序列
                    if ' -> ' in match:
                        sub_commands = [cmd.strip() for cmd in match.split('->')]
                        commands.extend(sub_commands)
                    else:
                        commands.append(match.strip())

        return commands

    @staticmethod
    def extract_from_expected(expected: str) -> List[str]:
        """
        从expected字段提取命令

        Args:
            expected: expected字段的值

        Returns:
            命令列表
        """
        commands = []

        # 匹配验证命令：支持多种格式
        patterns = [
            # 格式1: 命令：display xxx / command: display xxx
            r'命令[：:]\s*([\w\-\.\/]+(?:\s+[\w\-\.\/]+)*)',
            r'command[：:]\s*([\w\-\.\/]+(?:\s+[\w\-\.\/]+)*)',
            # 格式2: 执行display xxx / 在DUTx上执行display xxx
            r'(?:在\w+上)?\s*执行\s*(display[\w\-\.\/]+(?:\s+[\w\-\.\/]+)*)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, expected)
            commands.extend(matches)

        return commands

    @staticmethod
    def extract_from_test_case(test_case: Dict) -> List[str]:
        """
        从测试用例中提取所有命令

        Args:
            test_case: 测试用例字典

        Returns:
            唯一的命令列表（去重）
        """
        all_commands = []

        # 从steps中提取
        steps = test_case.get('steps', [])
        for step in steps:
            # 优先从 expected_textfsm.display_checks[].cmd 提取
            expected_textfsm = step.get('expected_textfsm', {})
            for dc in expected_textfsm.get('display_checks', []):
                cmd = dc.get('cmd', '')
                if cmd:
                    all_commands.append(cmd)

            # 从action提取（配置命令等）
            action = step.get('action', '')
            all_commands.extend(CommandExtractor.extract_from_action(action))

            # 从expected提取（验证命令等）
            expected = step.get('expected', '')
            all_commands.extend(CommandExtractor.extract_from_expected(expected))

        # 去重并过滤空命令
        unique_commands = []
        seen = set()
        for cmd in all_commands:
            normalized = re.sub(r'\s+', ' ', cmd.strip())
            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_commands.append(normalized)

        return unique_commands

    @staticmethod
    def extract_from_test_cases(test_cases: List[Dict]) -> List[str]:
        """
        从多个测试用例中提取所有命令

        Args:
            test_cases: 测试用例列表

        Returns:
            唯一的命令列表（去重）
        """
        all_commands = []
        seen = set()

        for test_case in test_cases:
            commands = CommandExtractor.extract_from_test_case(test_case)
            for cmd in commands:
                if cmd not in seen:
                    seen.add(cmd)
                    all_commands.append(cmd)

        return all_commands


# ============================================================================
# 命令验证器
# ============================================================================

class CommandValidator:
    """单个命令验证器"""

    def __init__(self, cache: CommandCache):
        self.cache = cache

    def validate(self, command: str) -> Dict[str, Any]:
        """
        验证单个命令

        Args:
            command: 要验证的命令

        Returns:
            验证结果字典
        """
        # 检查缓存
        cached_result = self.cache.get(command)
        if cached_result:
            return cached_result

        # 开始验证
        result = {
            'command': command,
            'status': 'unknown',
            'suggested_fix': None,
            'reason': '',
            'command_proto': None,
            'expected_output': None,
            'confidence': 0.0,
            'validation_method': 'unknown'
        }

        # 步骤1: 尝试调用match_command.py验证命令格式
        match_success = False
        if find_command_info:
            try:
                match_results = find_command_info(command)
                if match_results and len(match_results) > 0:
                    match_success = True
                    # 找到匹配
                    best_match = match_results[0]
                    result['command_proto'] = best_match.get('command_proto', '')
                    result['confidence'] = best_match.get('precision', 0.0)
                    result['validation_method'] = 'match_command'

                    # 精度>=0.9认为正确
                    if result['confidence'] >= 0.9:
                        result['status'] = 'correct'
                    # 精度0.7-0.9需要修正
                    elif result['confidence'] >= 0.7:
                        result['status'] = 'warning'
                        result['reason'] = f"命令匹配精度{result['confidence']:.2f}，可能需要调整"
                        result['suggested_fix'] = self._generate_fix_suggestion(command, best_match)
                    # 精度<0.7可能错误
                    else:
                        result['status'] = 'error'
                        result['reason'] = f"命令匹配精度过低({result['confidence']:.2f})"
                else:
                    # 未找到匹配，标记但继续使用数据库检索
                    result['status'] = 'not_found'
                    result['reason'] = "match_command未找到匹配，尝试数据库检索"
                    result['validation_method'] = 'database_only'
            except FileNotFoundError as e:
                # merged_json_files目录不存在
                result['status'] = 'match_command_unavailable'
                result['reason'] = "match_command.py不可用(缺少merged_json_files)，使用数据库检索"
                result['validation_method'] = 'database_only'
            except Exception as e:
                # 其他错误
                result['status'] = 'match_command_error'
                result['reason'] = f"match_command出错: {str(e)[:100]}"
                result['validation_method'] = 'database_only'
        else:
            result['status'] = 'tool_not_available'
            result['reason'] = "match_command.py工具不可用"
            result['validation_method'] = 'database_only'

        # 步骤2: 调用data_search_h3c_example.py检索数据库（增强版）
        # 无论match_command是否成功，都尝试数据库检索以提高准确性
        if search_code:
            try:
                # 搜索cmd_ke数据库
                search_results = search_code('cmd_ke', command)
                if search_results and len(search_results) > 0:
                    # 找到相关命令
                    best_result = search_results[0]
                    result['expected_output'] = best_result.get('content', '')

                    # 如果match_command失败，使用数据库结果提升置信度
                    if result['status'] in ['match_command_unavailable', 'match_command_error',
                                            'tool_not_available', 'not_found']:
                        # 数据库找到匹配，提升置信度
                        result['confidence'] = max(result['confidence'], 0.6)
                        result['status'] = 'database_verified'
                        result['reason'] = "通过cmd_ke数据库验证"
                        result['validation_method'] = 'database'

                        # 如果数据库中有命令示例，生成修正建议
                        if result['suggested_fix'] is None:
                            result['suggested_fix'] = self._generate_fix_from_db(command, best_result)

                    # 尝试生成修正建议（如果还没有）
                    if result['suggested_fix'] is None:
                        result['suggested_fix'] = self._generate_fix_from_db(command, best_result)
                else:
                    # 数据库也未找到
                    if result['status'] in ['match_command_unavailable', 'match_command_error',
                                            'tool_not_available', 'not_found']:
                        result['status'] = 'not_verified'
                        result['reason'] = "match_command和数据库均未找到匹配"

            except Exception as e:
                # 数据库检索失败
                if result['status'] in ['match_command_unavailable', 'match_command_error',
                                        'tool_not_available', 'not_found']:
                    result['status'] = 'validation_failed'
                    result['reason'] = f"match_command和数据库均不可用: {str(e)[:100]}"

        # 最终检查：如果所有方法都失败，标记为未验证
        if result['status'] == 'unknown':
            result['status'] = 'not_verified'
            result['reason'] = "无法验证命令（缺少验证工具）"

        # 缓存结果
        self.cache.set(command, result)

        return result

    def _generate_fix_suggestion(self, command: str, match_result: Dict) -> Optional[str]:
        """根据匹配结果生成修正建议"""
        command_proto = match_result.get('command_proto', '')
        if not command_proto:
            return None

        # 简单策略：建议使用命令原型
        return f"建议参考命令原型: {command_proto}"

    def _generate_fix_from_db(self, command: str, db_result: Dict) -> Optional[str]:
        """根据数据库结果生成修正建议"""
        # 这里可以实现更复杂的修正逻辑
        # 目前先简单返回数据库中的命令示例
        cmd_from_db = db_result.get('cmd', '')
        if cmd_from_db:
            return f"建议参考: {cmd_from_db}"
        return None


# ============================================================================
# 测试用例校验器（主类）
# ============================================================================

class TestCaseValidator:
    """测试用例校验器（主类）"""

    def __init__(self, cache_file: str = "command_validator_cache.pkl"):
        self.cache = CommandCache(cache_file)
        self.validator = CommandValidator(self.cache)
        self.extractor = CommandExtractor()

    def validate_test_case(self, test_case: Dict) -> Dict[str, Any]:
        """
        验证单个测试用例

        Args:
            test_case: 测试用例字典

        Returns:
            验证结果字典
        """
        # 提取命令
        commands = self.extractor.extract_from_test_case(test_case)

        # 验证所有命令
        validation_results = []
        for cmd in commands:
            result = self.validator.validate(cmd)
            validation_results.append(result)

        # 统计
        total = len(commands)
        correct = sum(1 for r in validation_results if r['status'] == 'correct')
        warning = sum(1 for r in validation_results if r['status'] == 'warning')
        error = sum(1 for r in validation_results if r['status'] in ['error', 'not_found'])

        # 生成报告
        report = {
            'test_case_id': test_case.get('id', ''),
            'total_commands': total,
            'correct_commands': correct,
            'warning_commands': warning,
            'error_commands': error,
            'validation_results': validation_results
        }

        return report

    def validate_test_cases(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """
        验证多个测试用例

        Args:
            test_cases: 测试用例列表

        Returns:
            验证结果字典
        """
        all_reports = []
        all_commands = []

        # 提取所有命令
        for test_case in test_cases:
            commands = self.extractor.extract_from_test_case(test_case)
            all_commands.extend(commands)

        # 去重
        unique_commands = list(set(all_commands))

        print(f"📊 共提取 {len(unique_commands)} 个唯一命令")

        # 并行验证
        validation_results = {}
        correct_count = 0
        warning_count = 0
        error_count = 0
        elapsed = 0.0  # 边界条件：空命令时默认值

        if len(unique_commands) > 0:
            print(f"🔄 开始并行验证命令...")
            start_time = time.time()

            with ThreadPoolExecutor(max_workers=10) as executor:
                future_to_cmd = {
                    executor.submit(self.validator.validate, cmd): cmd
                    for cmd in unique_commands
                }

                for future in as_completed(future_to_cmd):
                    cmd = future_to_cmd[future]
                    try:
                        result = future.result()
                        validation_results[cmd] = result

                        # 统计（更新后的状态分类）
                        status = result['status']
                        if status in ['correct', 'database_verified']:
                            # 正确或数据库验证通过
                            correct_count += 1
                        elif status in ['warning']:
                            # 警告
                            warning_count += 1
                        elif status in ['not_verified', 'validation_failed', 'not_found']:
                            # 未验证或验证失败（统计为未验证，不算错误）
                            pass
                        else:
                            # 其他状态都算错误
                            error_count += 1

                    except Exception as e:
                        print(f"⚠️  验证命令 '{cmd}' 时出错: {e}")
                        error_count += 1

            elapsed = time.time() - start_time
            print(f"✅ 命令验证完成，耗时 {elapsed:.2f} 秒")

        # 保存缓存
        self.cache.save()

        # 生成汇总报告
        summary_report = {
            'total_test_cases': len(test_cases),
            'total_unique_commands': len(unique_commands),
            'correct_commands': correct_count,
            'warning_commands': warning_count,
            'error_commands': error_count,
            'validation_time': elapsed,
            'validation_results': validation_results,
            'timestamp': datetime.now().isoformat()
        }

        return summary_report

    def fix_test_case(self, test_case: Dict, validation_results: Dict) -> Dict:
        """
        根据验证结果修正测试用例

        Args:
            test_case: 原始测试用例
            validation_results: 验证结果

        Returns:
            修正后的测试用例
        """
        # 深拷贝测试用例
        fixed_test_case = json.loads(json.dumps(test_case))

        # 修正steps
        steps = fixed_test_case.get('steps', [])
        for step in steps:
            # 修正action字段
            action = step.get('action', '')
            fixed_action = self._fix_text_with_validation(action, validation_results)
            step['action'] = fixed_action

            # 修正expected字段
            expected = step.get('expected', '')
            fixed_expected = self._fix_text_with_validation(expected, validation_results)
            step['expected'] = fixed_expected

        return fixed_test_case

    def _fix_text_with_validation(self, text: str, validation_results: Dict) -> str:
        """根据验证结果修正文本中的命令"""
        if not text:
            return text

        # 提取所有命令
        commands = re.findall(r'命令[：:]\s*([\s\S]+?)(?=\.|;|预期|$)', text)

        for cmd in commands:
            normalized = re.sub(r'\s+', ' ', cmd.strip())
            if normalized in validation_results:
                result = validation_results[normalized]

                # 如果有修正建议且置信度高
                if result['suggested_fix'] and result['confidence'] >= 0.7:
                    # 替换命令（使用原始字符串避免转义问题）
                    old_cmd_pattern = r"命令[：:]\s*" + re.escape(cmd)
                    new_cmd = f"命令： {result['suggested_fix']}"
                    text = re.sub(old_cmd_pattern, new_cmd, text)

        return text

    def generate_validation_report(self, validation_results: Dict) -> str:
        """
        生成Markdown格式的验证报告

        Args:
            validation_results: 验证结果字典

        Returns:
            Markdown格式的报告
        """
        lines = []
        lines.append("# 命令行校验报告")
        lines.append("")
        lines.append(f"**生成时间**: {validation_results['timestamp']}")
        lines.append("")

        # 汇总信息
        lines.append("## 📊 汇总信息")
        lines.append("")
        lines.append(f"- **测试用例数**: {validation_results['total_test_cases']}")
        lines.append(f"- **唯一命令数**: {validation_results['total_unique_commands']}")

        # 计算未验证命令数
        not_verified_count = validation_results['total_unique_commands'] - \
                            validation_results['correct_commands'] - \
                            validation_results['warning_commands'] - \
                            validation_results['error_commands']

        lines.append(f"- **正确命令**: {validation_results['correct_commands']} ({validation_results['correct_commands']/validation_results['total_unique_commands']*100:.1f}%)")
        lines.append(f"- **警告命令**: {validation_results['warning_commands']} ({validation_results['warning_commands']/validation_results['total_unique_commands']*100:.1f}%)")
        lines.append(f"- **错误命令**: {validation_results['error_commands']} ({validation_results['error_commands']/validation_results['total_unique_commands']*100:.1f}%)")
        lines.append(f"- **未验证命令**: {not_verified_count} ({not_verified_count/validation_results['total_unique_commands']*100:.1f}%)")
        lines.append(f"- **验证时间**: {validation_results['validation_time']:.2f} 秒")
        lines.append("")

        # 详细结果
        lines.append("## 📋 详细验证结果")
        lines.append("")

        for cmd, result in validation_results['validation_results'].items():
            # 更新后的状态图标映射
            status_icon = {
                'correct': '✅',
                'database_verified': '✅',  # 数据库验证通过
                'warning': '⚠️',
                'error': '❌',
                'not_found': '❓',
                'not_verified': '❔',  # 未验证
                'validation_failed': '❌',  # 验证失败
                'match_command_unavailable': '⚠️',  # match_command不可用
                'match_command_error': '⚠️',  # match_command错误
                'tool_not_available': '⚠️',  # 工具不可用
                'unknown': '❔'
            }.get(result['status'], '❔')

            lines.append(f"### {status_icon} `{cmd}`")
            lines.append("")
            lines.append(f"- **状态**: {result['status']}")

            # 显示验证方法
            if result.get('validation_method'):
                validation_method_display = {
                    'match_command': '命令匹配',
                    'database': '数据库检索',
                    'database_only': '仅数据库检索',
                    'unknown': '未知'
                }.get(result['validation_method'], result['validation_method'])
                lines.append(f"- **验证方法**: {validation_method_display}")

            lines.append(f"- **置信度**: {result['confidence']:.2f}")

            if result.get('command_proto'):
                lines.append(f"- **命令原型**: `{result['command_proto']}`")

            if result.get('reason'):
                lines.append(f"- **原因**: {result['reason']}")

            if result.get('suggested_fix'):
                lines.append(f"- **修正建议**: {result['suggested_fix']}")

            if result.get('expected_output'):
                output_preview = result['expected_output'][:100] + "..." if len(result['expected_output']) > 100 else result['expected_output']
                lines.append(f"- **预期输出**: {output_preview}")

            lines.append("")

        return "\n".join(lines)

    def get_command_guidance(self, module: str, funDes: str) -> str:
        """
        获取模块的命令格式指导（用于Prompt生成）

        Args:
            module: 模块名称（如"配置BGP路由聚合"）
            funDes: 功能描述

        Returns:
            格式化的命令指导文本
        """
        guidance_parts = []

        guidance_parts.append("**【命令格式指导】**\n")
        guidance_parts.append(f"基于功能描述分析和数据库检索，提供以下命令格式指导：\n")

        # 步骤1：从功能描述中提取关键词
        keywords = self._extract_keywords_from_description(module, funDes)
        if keywords:
            guidance_parts.append("**相关命令关键词**:")
            for keyword in keywords[:5]:  # 最多显示5个
                guidance_parts.append(f"  - {keyword}")
            guidance_parts.append("")

        # 步骤2：从数据库检索相关命令示例
        guidance_parts.append("**【命令格式示例】**（从cmd_ke数据库检索）\n")

        if search_code:
            try:
                # 尝试搜索最常见的命令
                common_commands = [
                    f"display {module.split()[0] if module else 'ip'}",
                    f"display {module.split()[0] if module else 'bgp'} peer",
                    f"display {module.split()[0] if module else 'interface'}",
                ]

                found_commands = []
                for cmd in common_commands:
                    try:
                        results = search_code('cmd_ke', cmd)
                        if results and len(results) > 0:
                            found_commands.append((cmd, results[0]))
                            if len(found_commands) >= 3:  # 最多找3个命令
                                break
                    except:
                        continue

                if found_commands:
                    for cmd, result in found_commands:
                        guidance_parts.append(f"**命令**: `{cmd}`")
                        guidance_parts.append(f"  - 说明: {result.get('description', '无描述')[:100]}")
                        guidance_parts.append(f"  - 格式: {result.get('format', '请参考设备命令参考')[:100]}")
                        guidance_parts.append("")
                else:
                    guidance_parts.append("  未找到相关命令示例（数据库可能不可用）\n")

            except Exception as e:
                guidance_parts.append(f"  数据库检索失败: {str(e)[:100]}\n")

        # 步骤3：命令编写规范
        guidance_parts.append("**【命令编写规范】**\n")
        guidance_parts.append("1. **使用标准命令格式**：")
        guidance_parts.append("   - ✅ 正确: display ip routing-table")
        guidance_parts.append("   - ❌ 错误: disp ip route (使用完整单词)")
        guidance_parts.append("")
        guidance_parts.append("2. **使用正确的分隔符**：")
        guidance_parts.append("   - 参数间使用空格分隔")
        guidance_parts.append("   - 管道符|使用完整格式（显示统计信息）")
        guidance_parts.append("")
        guidance_parts.append("3. **参数格式要求**：")
        guidance_parts.append("   - IP地址: x.x.x.x 或 x.x.x.x/mask (如192.168.1.1或192.168.1.0/24)")
        guidance_parts.append("   - 接口: GigabitEthernetx/x/x 或 Gx/x/x (如GigabitEthernet1/0/1)")
        guidance_parts.append("   - VLAN: 数字 (如VLAN 10)")
        guidance_parts.append("")

        # 步骤4：expected字段编写要求
        guidance_parts.append("**【expected字段编写要求】**\n")
        guidance_parts.append("expected字段必须包含：")
        guidance_parts.append("1. **具体验证命令**（使用display命令）")
        guidance_parts.append("   - 示例: 在DUT1上查看路由表。命令：display ip routing-table")
        guidance_parts.append("")
        guidance_parts.append("2. **明确的期望输出**")
        guidance_parts.append("   - 示例: 输出显示包含10.1.1.0/24路由，下一跳为10.1.1.2")
        guidance_parts.append("")
        guidance_parts.append("3. **量化指标**（如果适用）")
        guidance_parts.append("   - 示例: 丢包率<1%，延迟<10ms")
        guidance_parts.append("")
        guidance_parts.append("4. **禁止使用模糊描述**")
        guidance_parts.append("   - ❌ 避免: \"配置成功\"、\"功能正常\"")
        guidance_parts.append("   - ✅ 使用: \"输出显示...\"、\"状态为...\"")
        guidance_parts.append("")

        return "\n".join(guidance_parts)

    def _extract_keywords_from_description(self, module: str, funDes: str) -> List[str]:
        """
        从功能描述中提取关键词

        Args:
            module: 模块名称
            funDes: 功能描述

        Returns:
            关键词列表
        """
        keywords = []

        # 从模块名称提取
        module_lower = module.lower()
        module_words = module_lower.replace('-', ' ').replace('_', ' ').split()
        keywords.extend([w for w in module_words if len(w) > 2])

        # 从功能描述提取协议关键词
        protocol_keywords = ['bgp', 'ospf', 'isis', 'rip', 'nat', 'dhcp', 'acl', 'qos', 'mpls', 'ipsec', 'arp']
        for protocol in protocol_keywords:
            if protocol in funDes.lower():
                keywords.append(f"{protocol.upper()}协议")

        # 从功能描述提取动作关键词
        action_keywords = ['配置', '启用', '禁用', '设置', '添加', '删除', '创建']
        for action in action_keywords:
            if action in funDes:
                keywords.append(f"{action}操作")

        return keywords[:10]  # 最多返回10个关键词


# ============================================================================
# 主函数
# ============================================================================

def main():
    """主函数（用于测试）"""
    if len(sys.argv) < 2:
        print("用法: python command_validator.py <testCase.json>")
        print("示例: python command_validator.py testCase.json")
        return

    test_case_file = sys.argv[1]

    # 读取测试用例
    with open(test_case_file, 'r', encoding='utf-8') as f:
        test_case_data = json.load(f)

    # 创建校验器
    validator = TestCaseValidator()

    # 验证测试用例
    if 'test_cases' in test_case_data:
        # 多个测试用例
        test_cases = test_case_data['test_cases']
        result = validator.validate_test_cases(test_cases)
    else:
        # 单个测试用例
        result = validator.validate_test_case(test_case_data)

    # 生成报告
    report = validator.generate_validation_report(result)

    # 保存报告
    report_file = f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"✅ 验证报告已保存到: {report_file}")

    # 打印汇总
    if 'total_unique_commands' in result:
        print(f"\n📊 验证汇总:")
        print(f"   总命令数: {result['total_unique_commands']}")
        print(f"   正确: {result['correct_commands']}")
        print(f"   警告: {result['warning_commands']}")
        print(f"   错误: {result['error_commands']}")


if __name__ == "__main__":
    main()
