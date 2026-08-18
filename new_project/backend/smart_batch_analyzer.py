"""
Smart Batch Analyzer - 智能批量日志分析模块

功能：
1. 解析pytest日志
2. 基于规则的失败原因分析
3. 批量分析支持
"""

import re
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class LogParser:
    """日志解析器"""
    
    @staticmethod
    def parse_pytest_log(log_content: str) -> Dict[str, Any]:
        """
        解析pytest日志
        
        Args:
            log_content: 日志内容
        
        Returns:
            解析结果字典
        """
        if not log_content:
            return {
                'status': 'empty',
                'error_type': None,
                'error_message': None,
                'stack_trace': [],
                'assertions': []
            }
        
        result = {
            'status': 'unknown',
            'error_type': None,
            'error_message': None,
            'stack_trace': [],
            'assertions': []
        }
        
        try:
            # 检查测试结果状态
            if 'PASSED' in log_content and 'FAILED' not in log_content:
                result['status'] = 'passed'
            elif 'FAILED' in log_content:
                result['status'] = 'failed'
            elif 'ERROR' in log_content:
                result['status'] = 'error'
            
            # 提取错误类型
            error_type_match = re.search(
                r'(\w+Error|\w+Exception|AssertionError|Failed|TimeoutError)',
                log_content
            )
            if error_type_match:
                result['error_type'] = error_type_match.group(1)
            
            # 提取错误消息
            error_msg_patterns = [
                r'AssertionError:\s*(.+?)(?:\n|$)',
                r'Error:\s*(.+?)(?:\n|$)',
                r'Exception:\s*(.+?)(?:\n|$)',
                r'Failed\s+(.+?)(?:\n|$)'
            ]
            for pattern in error_msg_patterns:
                match = re.search(pattern, log_content)
                if match:
                    result['error_message'] = match.group(1).strip()
                    break
            
            # 提取堆栈跟踪
            stack_pattern = r'File "([^"]+)", line (\d+), in (\w+)'
            stack_matches = re.findall(stack_pattern, log_content)
            for match in stack_matches:
                result['stack_trace'].append({
                    'file': match[0],
                    'line': int(match[1]),
                    'function': match[2]
                })
            
            # 提取断言信息
            assertion_pattern = r'assert\s+(.+?)(?:\n|$)'
            assertion_matches = re.findall(assertion_pattern, log_content)
            result['assertions'] = assertion_matches[:10]  # 最多10个
            
        except Exception as e:
            logger.error(f"解析日志失败: {e}")
            result['status'] = 'parse_error'
        
        return result
    
    @staticmethod
    def extract_error_excerpt(log_content: str, max_lines: int = 50) -> str:
        """
        提取错误摘要
        
        Args:
            log_content: 日志内容
            max_lines: 最大行数
        
        Returns:
            错误摘要字符串
        """
        if not log_content:
            return ''
        
        # 查找FAILURES部分
        failures_match = re.search(r'=+ FAILURES =+(.+?)(?=::|$)', log_content, re.DOTALL)
        if failures_match:
            excerpt = failures_match.group(1).strip()
            lines = excerpt.split('\n')[:max_lines]
            return '\n'.join(lines)
        
        # 如果没有找到，返回最后部分
        lines = log_content.split('\n')
        return '\n'.join(lines[-max_lines:])


class RuleBasedAnalyzer:
    """基于规则的分析器"""
    
    # 规则定义
    RULES = [
        {
            'name': 'checkcommand_failed',
            'patterns': ['checkcommand', 'check_command', '命令检查失败', 'CheckCommand failed'],
            'category': 'checkcommand_failed',
            'reason': '命令检查失败',
            'suggestion': '检查设备命令输出是否符合预期'
        },
        {
            'name': 'assertion_error',
            'patterns': ['AssertionError', 'assert ', '断言失败'],
            'category': 'assertion_error',
            'reason': '断言失败',
            'suggestion': '检查断言条件，验证预期值与实际值'
        },
        {
            'name': 'timeout',
            'patterns': ['timeout', 'timed out', '超时', 'TimeoutError'],
            'category': 'timeout',
            'reason': '执行超时',
            'suggestion': '检查脚本是否有死循环或网络阻塞，考虑增加超时时间'
        },
        {
            'name': 'connection_error',
            'patterns': ['ConnectionError', 'connection refused', '连接失败', 'Network is unreachable'],
            'category': 'connection_error',
            'reason': '连接错误',
            'suggestion': '检查网络连接和设备状态'
        },
        {
            'name': 'environment_error',
            'patterns': ['EnvironmentError', '环境错误', '设备不存在', 'Device not found'],
            'category': 'environment_error',
            'reason': '环境问题',
            'suggestion': '检查测试环境和设备配置'
        },
        {
            'name': 'script_error',
            'patterns': ['SyntaxError', 'ImportError', 'ModuleNotFoundError', 'NameError', 'TypeError'],
            'category': 'script_error',
            'reason': '脚本错误',
            'suggestion': '检查脚本语法和依赖'
        },
        {
            'name': 'data_error',
            'patterns': ['KeyError', 'IndexError', 'ValueError', '数据不存在'],
            'category': 'data_error',
            'reason': '数据问题',
            'suggestion': '检查数据结构和内容'
        }
    ]
    
    def __init__(self):
        self.parser = LogParser()
    
    def analyze(self, log_content: str, script_name: str = None) -> Dict:
        """
        分析日志内容
        
        Args:
            log_content: 日志内容
            script_name: 脚本名称
        
        Returns:
            分析结果字典
        """
        if not log_content:
            return {
                'category': 'unknown',
                'category_name': '未知错误',
                'reason': '无日志内容',
                'suggestion': '',
                'confidence': 0,
                'matched_rules': []
            }
        
        # 先解析日志
        parsed = self.parser.parse_pytest_log(log_content)
        
        # 应用规则匹配
        matched_rules = []
        log_lower = log_content.lower()
        
        for rule in self.RULES:
            for pattern in rule['patterns']:
                if pattern.lower() in log_lower:
                    matched_rules.append({
                        'rule': rule['name'],
                        'matched_pattern': pattern,
                        'category': rule['category'],
                        'reason': rule['reason'],
                        'suggestion': rule['suggestion']
                    })
                    break
        
        # 确定最终结果
        if matched_rules:
            # 使用第一个匹配的规则
            best_match = matched_rules[0]
            result = {
                'category': best_match['category'],
                'category_name': best_match['reason'],
                'reason': best_match['reason'],
                'suggestion': best_match['suggestion'],
                'confidence': 0.8,
                'matched_rules': matched_rules
            }
        else:
            # 没有匹配到规则
            result = {
                'category': 'unknown',
                'category_name': '未知错误',
                'reason': parsed.get('error_message') or '未识别的错误类型',
                'suggestion': '请查看详细日志',
                'confidence': 0.3,
                'matched_rules': []
            }
        
        # 添加解析的错误类型
        if parsed.get('error_type'):
            result['parsed_error_type'] = parsed['error_type']
        
        return result


def analyze_log_content(log_content: str, script_name: str = None) -> Dict:
    """
    分析日志内容（便捷函数）
    
    Args:
        log_content: 日志内容
        script_name: 脚本名称
    
    Returns:
        分析结果字典
    """
    analyzer = RuleBasedAnalyzer()
    return analyzer.analyze(log_content, script_name)


def batch_analyze_logs(log_contents: List[str], script_names: List[str] = None) -> List[Dict]:
    """
    批量分析日志
    
    Args:
        log_contents: 日志内容列表
        script_names: 脚本名称列表
    
    Returns:
        分析结果列表
    """
    results = []
    analyzer = RuleBasedAnalyzer()
    
    for i, log_content in enumerate(log_contents):
        script_name = script_names[i] if script_names and i < len(script_names) else None
        result = analyzer.analyze(log_content, script_name)
        results.append(result)
    
    return results