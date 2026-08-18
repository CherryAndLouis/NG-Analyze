"""
Pytest Log Error Navigation - 日志错误解析模块

功能：
1. 解析pytest日志中的错误信息
2. 渲染错误报告
3. 构建错误树结构
"""

import re
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


def render_error_report_from_log_str(log_content: str, script_name: str = None) -> Dict:
    """
    从日志字符串渲染错误报告
    
    Args:
        log_content: 日志内容
        script_name: 脚本名称（可选）
    
    Returns:
        错误报告字典
    """
    if not log_content:
        return {
            'script_name': script_name or '未知脚本',
            'error_type': 'unknown',
            'error_message': '无日志内容',
            'error_location': None,
            'stack_trace': [],
            'suggestions': []
        }
    
    try:
        # 解析错误类型
        error_type = 'unknown'
        error_message = ''
        error_location = None
        stack_trace = []
        
        # 查找FAILURES部分
        failures_match = re.search(r'=+ FAILURES =+\n(.*?)(?=::|$)', log_content, re.DOTALL)
        if failures_match:
            failures_content = failures_match.group(1)
            
            # 提取错误类型
            error_type_match = re.search(r'(\w+Error|\w+Exception|AssertionError|Failed)', failures_content)
            if error_type_match:
                error_type = error_type_match.group(1)
            
            # 提取错误消息
            error_msg_match = re.search(r'(?:Error|Exception|Failed):\s*(.+?)(?:\n|$)', failures_content)
            if error_msg_match:
                error_message = error_msg_match.group(1).strip()
            
            # 提取错误位置
            location_match = re.search(r'File "([^"]+)", line (\d+)', failures_content)
            if location_match:
                error_location = {
                    'file': location_match.group(1),
                    'line': int(location_match.group(2))
                }
            
            # 提取堆栈跟踪
            stack_matches = re.findall(r'File "([^"]+)", line (\d+), in (\w+)\n\s+(.+?)(?=\n|$)', failures_content, re.DOTALL)
            for match in stack_matches:
                stack_trace.append({
                    'file': match[0],
                    'line': int(match[1]),
                    'function': match[2],
                    'code': match[3].strip()
                })
        
        # 检查超时
        if 'timeout' in log_content.lower() or 'timed out' in log_content.lower():
            error_type = 'TimeoutError'
            error_message = '执行超时'
        
        # 检查连接错误
        if 'connection' in log_content.lower() and ('failed' in log_content.lower() or 'error' in log_content.lower()):
            error_type = 'ConnectionError'
            error_message = '连接失败'
        
        # 生成建议
        suggestions = _generate_suggestions(error_type, error_message)
        
        return {
            'script_name': script_name or '未知脚本',
            'error_type': error_type,
            'error_message': error_message,
            'error_location': error_location,
            'stack_trace': stack_trace,
            'suggestions': suggestions
        }
        
    except Exception as e:
        logger.error(f"解析日志错误失败: {e}")
        return {
            'script_name': script_name or '未知脚本',
            'error_type': 'parse_error',
            'error_message': f'解析失败: {str(e)}',
            'error_location': None,
            'stack_trace': [],
            'suggestions': []
        }


def render_full_error_tree(log_content: str, script_name: str = None) -> Dict[str, Any]:
    """
    渲染完整的错误树结构
    
    Args:
        log_content: 日志内容
        script_name: 脚本名称（可选）
    
    Returns:
        错误树字典
    """
    if not log_content:
        return {
            'root': {
                'type': 'empty',
                'message': '无日志内容',
                'children': []
            }
        }
    
    try:
        # 先获取基础错误报告
        error_report = render_error_report_from_log_str(log_content, script_name)
        
        # 构建错误树
        error_tree = {
            'root': {
                'type': error_report['error_type'],
                'message': error_report['error_message'],
                'location': error_report['error_location'],
                'children': []
            }
        }
        
        # 添加堆栈跟踪作为子节点
        for i, stack_item in enumerate(error_report['stack_trace']):
            error_tree['root']['children'].append({
                'type': 'stack_frame',
                'order': i + 1,
                'file': stack_item['file'],
                'line': stack_item['line'],
                'function': stack_item['function'],
                'code': stack_item['code']
            })
        
        # 解析日志中的关键错误点
        key_errors = _extract_key_errors(log_content)
        for key_error in key_errors:
            error_tree['root']['children'].append({
                'type': 'key_error',
                'message': key_error
            })
        
        return error_tree
        
    except Exception as e:
        logger.error(f"渲染错误树失败: {e}")
        return {
            'root': {
                'type': 'parse_error',
                'message': f'解析失败: {str(e)}',
                'children': []
            }
        }


def _generate_suggestions(error_type: str, error_message: str) -> List[str]:
    """
    根据错误类型生成修复建议
    
    Args:
        error_type: 错误类型
        error_message: 错误消息
    
    Returns:
        建议列表
    """
    suggestions = []
    
    if error_type == 'AssertionError':
        suggestions.append('检查断言条件是否正确')
        suggestions.append('验证预期值和实际值')
    elif error_type == 'TimeoutError':
        suggestions.append('检查脚本是否有死循环')
        suggestions.append('考虑增加超时时间')
    elif error_type == 'ConnectionError':
        suggestions.append('检查网络连接')
        suggestions.append('验证设备是否可达')
    elif error_type == 'ImportError' or error_type == 'ModuleNotFoundError':
        suggestions.append('检查依赖是否安装')
        suggestions.append('验证导入路径是否正确')
    else:
        suggestions.append('检查脚本逻辑')
        suggestions.append('查看完整日志了解详情')
    
    return suggestions


def _extract_key_errors(log_content: str) -> List[str]:
    """
    从日志中提取关键错误信息
    
    Args:
        log_content: 日志内容
    
    Returns:
        关键错误列表
    """
    key_errors = []
    
    # 查找ERROR级别的日志
    error_matches = re.findall(r'\[ERROR\]\s*(.+?)(?:\n|$)', log_content)
    key_errors.extend(error_matches[:5])  # 最多5个
    
    # 查找FAILED标记
    failed_matches = re.findall(r'FAILED\s+(.+?)(?:\n|$)', log_content)
    key_errors.extend(failed_matches[:3])
    
    return key_errors