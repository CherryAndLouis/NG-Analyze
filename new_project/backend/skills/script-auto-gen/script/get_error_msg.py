"""Deployment error analysis and output.log parsing utilities.

This module provides functions for parsing and analyzing test deployment logs,
particularly focusing on identifying configuration errors, device interaction
problems, and deployment phase boundaries in output.log files.

Main functions:
- extract_error_summary(): Extract FAIL groups from JSON test results
- read_output_log(): Read log files with automatic encoding detection
- identify_deployment_phase(): Detect conftest setup/teardown boundaries
- extract_device_outputs(): Parse device command/response pairs
- parse_output_log(): Main entry point for log analysis (Task 1, optimized in Task 8)
- parse_output_log_cached(): Cached version with file modification time tracking (Task 8)

Classes:
- AlertClassifier: Rule-based classification of deployment alerts (Task 2)
- ConfigurationErrorAnalyzer: Main analyzer class integrating all components (Task 4)

Helper functions (Task 2):
- classify_alert_enhanced(): Enhanced alert classification
- classify_missing_confirmation(): Detect missing confirmation responses
- classify_false_alarm(): Detect false alarms

Performance optimizations (Task 8):
- Fast path: Logs without error markers skip expensive parsing
- Caching: File-based parsing cached by modification time
- Target: < 1 second for typical output.log files

AI_FingerPrint_UUID: 20260409-tFF54fpA
"""

import json
import re
import os
from typing import Dict, Any, List, Tuple
from functools import lru_cache

# Constants for log parsing
COMMAND_INDENT = '    '  # Four spaces indicate a command sent to device

def extract_error_summary(data):
    """提取包含 FAIL 的组，直接返回原始内容

    Args:
        data: 解析后的 JSON 数据

    Returns:
        dict: 包含 total_failures 和 groups 的字典
    
"""
    error_summary = {
        "total_failures": 0,
        "groups": []
    }

    # 判断结果是否为 fail
    if isinstance(data, dict) and data.get("Result") == "FAIL":

        def find_fail_groups(data):
            """查找所有包含 FAIL 的 stepLists 组"""
            groups = []
            processed_count = 0

            def traverse(obj, parent_desc=None):
                nonlocal processed_count

                if isinstance(obj, dict):
                    # 检查是否是包含 stepLists 的字典
                    if "stepLists" in obj:
                        # 提取当前层级或父级的 description
                        description = obj.get("Description", parent_desc or "")
                        steplists = obj["stepLists"]

                        # 检查这个组是否包含 FAIL
                        def has_fail(item):
                            if isinstance(item, dict):
                                if item.get("Result") == "FAIL":
                                    return True
                                for v in item.values():
                                    if has_fail(v):
                                        return True
                            elif isinstance(item, list):
                                for sub_item in item:
                                    if has_fail(sub_item):
                                        return True
                            return False

                        # 如果该组包含 FAIL，则添加整个组的内容（包含 stepLists 的父级对象）
                        if has_fail(steplists):
                            group_info = {
                                "group_id": "stepLists_group",
                                "description": description,
                                "content": obj  # 返回包含 stepLists 的整个对象
                            }
                            groups.append(group_info)
                            processed_count += 1

                    # 递归检查其他子节点
                    for key, value in obj.items():
                        if key not in ["Result", "Title"]:
                            if key == "Description":
                                traverse(value, value)
                            else:
                                traverse(value, parent_desc)

                elif isinstance(obj, list):
                    for item in obj:
                        traverse(item)

            traverse(data)
            return groups, processed_count

        groups, total_count = find_fail_groups(data)
        error_summary["groups"] = groups
        error_summary["total_failures"] = total_count

    return error_summary


def extract_error_summary_str(data):
    """提取包含 FAIL 的组，返回格式化字符串

    Args:
        data: 解析后的 JSON 数据

    Returns:
        str: 格式化的错误摘要字符串
    """
    error_summary_dict = extract_error_summary(data)

    if error_summary_dict["total_failures"] == 0:
        return "未检测到失败项"

    return json.dumps(error_summary_dict, ensure_ascii=False, indent=2)


# ============================================================================
# Task 1: output.log Parser for Deployment Error Analysis
# ============================================================================

def read_output_log(file_path: str) -> str:
    """Read output.log file with automatic encoding detection.

    Tries multiple encodings in order:
    1. UTF-8 (standard)
    2. GBK (common in Windows Chinese environments)
    3. GBK with errors='ignore' (fallback for corrupted files)

    Args:
        file_path: Path to the output.log file

    Returns:
        str: File content as string

    Raises:
        FileNotFoundError: If file doesn't exist
        IOError: If file cannot be read with any encoding

        """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Output log file not found: {file_path}")

    # Try UTF-8 first
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        pass

    # Try GBK (common in Windows Chinese environments)
    try:
        with open(file_path, 'r', encoding='gbk') as f:
            return f.read()
    except UnicodeDecodeError:
        pass

    # Try GBK with error ignoring
    try:
        with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
            return f.read()
    except Exception as e:
        raise IOError(f"Failed to read file with multiple encodings: {e}") from e


def identify_deployment_phase(log_content: str) -> Dict[str, Any]:
    """Identify the conftest deployment phase boundaries in output log.

    Looks for patterns that indicate the start and end of the setup/teardown
    phase where conftest.py configurations are deployed.

    Start patterns (in order of priority):
    - "开始初始化设备" (device initialization starts)
    - "开始执行脚本conftest.py" (most specific)
    - "开始执行脚本.*\\.py" (general start)

    End patterns (in order of priority):
    - "####################执行测试脚本" (test script execution starts)
    - "测试背景：" (test background section)

    Args:
        log_content: Full content of output.log file

    Returns:
        dict: {
            'start_line': int or None,  # Line number where deployment starts
            'end_line': int or None,    # Line number where deployment ends
            'start_match': str or None, # The matched start pattern
            'end_match': str or None,   # The matched end pattern
            'confidence': float         # 0.0 to 1.0, confidence in detection
        }

        """
    lines = log_content.split('\n')

    # Define patterns
    start_patterns = [
        (r'开始执行脚本conftest\.py', 1.0),  # Most specific, highest confidence
        (r'开始初始化设备', 0.9),              # Device initialization marker
        (r'开始执行脚本.*\.py', 0.8),        # General pattern
    ]

    end_patterns = [
        (r'####################执行测试脚本', 1.0),  # Most specific
        (r'测试背景：', 0.7),                          # Alternative marker
    ]

    result = {
        'start_line': None,
        'end_line': None,
        'start_match': None,
        'end_match': None,
        'confidence': 0.0
    }

    # Find start line
    for line_num, line in enumerate(lines):
        for pattern, confidence in start_patterns:
            if re.search(pattern, line):
                result['start_line'] = line_num
                result['start_match'] = line.strip()
                result['confidence'] = confidence
                break
        if result['start_line'] is not None:
            break

    # If no start found, return early with warning indicator
    if result['start_line'] is None:
        # ⭐ 修复：添加降级处理标记
        result['fallback_to_full_log'] = True  # 标记需要使用全量日志
        result['fallback_reason'] = 'Unable to identify deployment phase start markers'
        return result

    # Find end line (must be after start line)
    for line_num in range(result['start_line'] + 1, len(lines)):
        line = lines[line_num]
        for pattern, confidence in end_patterns:
            if re.search(pattern, line):
                result['end_line'] = line_num
                result['end_match'] = line.strip()
                # Use minimum confidence of start and end
                result['confidence'] = min(result['confidence'], confidence)
                break
        if result['end_line'] is not None:
            break

    return result


def extract_device_outputs(log_content: str) -> Dict[str, Any]:
    """Extract device command/response pairs from output log.

    Parses device interaction logs to identify:
    - Commands sent to devices
    - Device responses
    - Interaction errors ([Y/N] prompts, % Unrecognized commands, etc.)

    The actual log format doesn't use [DEVICE][TAG] patterns.
    Instead, it looks for:
    - Device markers: "设备DUT1(DUT1)下发命令行" or similar
    - CLI prompts: "<H3C>", "[H3C-bgp-default]", etc.
    - Error markers: "[Y/N]", "% Unrecognized", etc.

    Args:
        log_content: Full content of output.log file

    Returns:
        dict: {
            'devices': [
                {
                    'name': str,           # Device name (DUT1, RT1, etc.)
                    'commands_sent': [],   # List of commands
                    'device_responses': [] # List of response strings
                }
            ],
            'has_interaction_errors': bool,
            'interaction_errors': []       # Error strings with [Y/N], %, etc.
        }

        """
    lines = log_content.split('\n')

    devices = {}
    interaction_errors = []
    current_device = None

    # Pattern to identify device sections: "设备DUT1(DUT1)下发命令行"
    device_marker = re.compile(r'设备(\w+)\([^)]+\)(?:下发|配置)')

    # Patterns for CLI prompts
    cli_prompt = re.compile(r'<\w+>|\[\w+-?\w*\]')

    for line in lines:
        # Store original line for indentation check
        original_line = line
        line = line.strip()
        if not line:
            continue

        # Check if this is a device section marker
        device_match = device_marker.search(line)
        if device_match:
            current_device = device_match.group(1)
            if current_device not in devices:
                devices[current_device] = {
                    'name': current_device,
                    'commands_sent': [],
                    'device_responses': []
                }
            continue

        # If we're in a device section, analyze the line
        if current_device:
            # Check for interaction errors
            # Pattern 1: [Y/N] prompt
            if '[Y/N]' in line:
                interaction_errors.append(f"{current_device}: {line}")
                devices[current_device]['device_responses'].append(line)

            # Pattern 2: Unrecognized command
            elif '% Unrecognized' in line or '% Unrecognised' in line:
                interaction_errors.append(f"{current_device}: {line}")
                devices[current_device]['device_responses'].append(line)

            # Pattern 3: Other error messages with %
            elif line.startswith('%'):
                interaction_errors.append(f"{current_device}: {line}")
                devices[current_device]['device_responses'].append(line)

            # Pattern 4: CLI prompts (device response indicators)
            elif cli_prompt.match(line):
                devices[current_device]['device_responses'].append(line)

            # Pattern 5: Configuration commands (indented, not errors)
            # Check indentation on original_line BEFORE stripping
            elif original_line.startswith(COMMAND_INDENT) and not original_line.startswith('   %'):
                # This is likely a command sent to device
                command = line  # Already stripped above
                if command and not command.startswith('#'):
                    devices[current_device]['commands_sent'].append(command)

    return {
        'devices': list(devices.values()),
        'has_interaction_errors': len(interaction_errors) > 0,
        'interaction_errors': interaction_errors
    }


def _check_error_markers_fast(log_content: str) -> bool:
    """Fast path check: quickly determine if log contains any error markers.

    This function provides a quick exit path for logs without errors.
    It checks for the presence of common error markers without doing
    full parsing.

    Args:
        log_content: Log content to check

    Returns:
        bool: True if error markers are present, False otherwise
    """
    # Define error markers that indicate need for full analysis
    error_markers = [
        '[Y/N]',
        '% Unrecognized',
        '% Unrecognised',
        '% Incomplete',
        '% Ambiguous',
        '^ Error',
        '% Error'
    ]

    # Check if any marker is present
    log_content_lower = log_content.lower()
    for marker in error_markers:
        if marker.lower() in log_content_lower:
            return True

    return False


def parse_output_log(log_source: str) -> Dict[str, Any]:
    """Parse output.log file to extract deployment phase and device outputs.

    This is the main entry point for output.log analysis. It integrates
    all parsing functions to provide a comprehensive view of:
    1. Where the deployment phase occurred (conftest setup)
    2. What commands were sent to devices
    3. What responses were received
    4. Any interaction errors occurred

    Args:
        log_source: Either file path to output.log or the log content as string

    Returns:
        dict: {
            'deployment_phase': {
                'start_line': int or None,
                'end_line': int or None,
                'start_match': str or None,
                'end_match': str or None,
                'confidence': float
            },
            'device_outputs': {
                'devices': [...],
                'has_interaction_errors': bool,
                'interaction_errors': []
            },
            'raw_log': str  # The original log content
        }

        """
    # Check if log_source is a file path or raw content
    if os.path.exists(log_source):
        log_content = read_output_log(log_source)
    else:
        # Assume it's raw content
        log_content = log_source

    # Fast path: if no error markers, return minimal result immediately
    if not _check_error_markers_fast(log_content):
        # Still need to identify deployment phase for basic structure
        deployment_phase = identify_deployment_phase(log_content)
        return {
            'deployment_phase': deployment_phase,
            'device_outputs': {
                'devices': [],
                'has_interaction_errors': False,
                'interaction_errors': []
            },
            'raw_log': log_content
        }

    # Identify deployment phase
    deployment_phase = identify_deployment_phase(log_content)

    # ⭐ 修复：检查是否需要降级到全量日志分析
    if deployment_phase.get('fallback_to_full_log'):
        # 打印警告但不中断流程
        import sys
        print(f"⚠️  配置下发阶段识别失败，使用全量日志分析", file=sys.stderr)
        print(f"    原因: {deployment_phase.get('fallback_reason', 'Unknown')}", file=sys.stderr)
        # 继续处理，但不限制日志范围

    # Extract device outputs
    device_outputs = extract_device_outputs(log_content)

    return {
        'deployment_phase': deployment_phase,
        'device_outputs': device_outputs,
        'raw_log': log_content
    }


# Cache for file-based parsing
_parse_cache = {}

def parse_output_log_cached(log_source: str) -> Dict[str, Any]:
    """Parse output.log with LRU cache based on file modification time.

    This function provides caching for file-based parsing to improve
    performance when the same file is analyzed multiple times.
    The cache key includes file path and modification time.

    Args:
        log_source: File path to output.log (caching only works for file paths)

    Returns:
        dict: Same structure as parse_output_log()

    Example:
        >>> # First call: parses the file
        >>> result1 = parse_output_log_cached('/path/to/output.log')
        >>> # Second call: returns cached result (if file unchanged)
        >>> result2 = parse_output_log_cached('/path/to/output.log')
    """
    # Only cache file paths, not raw content
    if not os.path.exists(log_source):
        # For raw content, just call the regular function
        return parse_output_log(log_source)

    # Get file modification time
    try:
        mtime = os.path.getmtime(log_source)
    except OSError:
        # If can't get mtime, fall back to regular parsing
        return parse_output_log(log_source)

    # Create cache key
    cache_key = (log_source, mtime)

    # Check cache
    if cache_key in _parse_cache:
        return _parse_cache[cache_key]

    # Parse and cache result
    result = parse_output_log(log_source)
    _parse_cache[cache_key] = result

    return result


# ============================================================================
# Task 2: Alert Classifier for Deployment Error Analysis
# ============================================================================

class AlertClassifier:
    """Rule-based classifier for deployment error alerts.

    Classifies device interaction alerts into:
    - REAL_ERROR: Actual errors that need fixing (syntax errors, missing confirmations)
    - FALSE_ALARM: Expected behaviors that look like errors (correctly handled confirmations)
    - UNKNOWN: Unclassified alerts

    Categories:
    - SYNTAX_ERROR: Command syntax errors (unrecognized, incomplete, ambiguous)
    - MISSING_CONFIRMATION: Interactive prompts not responded to
    - CONFIRMATION_HANDLED: Correctly handled confirmations (false alarm)
    - CONFIGURATION_ERROR: Configuration-related errors
    - DEPENDENCY_ERROR: Missing dependencies (peer groups, etc.)
    - UNCATEGORIZED: Uncategorized errors
    """

    # Real error patterns - these indicate actual problems
    REAL_ERROR_PATTERNS: List[Tuple[str, str, str]] = [
        # (pattern, error_category, severity)
        (r'\[Y/N]:\s*$', 'MISSING_CONFIRMATION', 'CRITICAL'),  # Confirmation prompt with no response (ends with [Y/N]:)
        (r'\[Y/N]\s*$', 'MISSING_CONFIRMATION', 'CRITICAL'),  # Confirmation prompt with no response (ends with [Y/N])
        (r'%\s*Unrecognized\s+command', 'SYNTAX_ERROR', 'HIGH'),
        (r'%\s*Unrecognised\s+command', 'SYNTAX_ERROR', 'HIGH'),
        (r'%\s*Incomplete\s+command', 'SYNTAX_ERROR', 'MEDIUM'),
        (r'%\s*Ambiguous\s+command', 'SYNTAX_ERROR', 'MEDIUM'),
        (r'\^\s*%\s*Unrecognized', 'SYNTAX_ERROR', 'HIGH'),  # Error position marker
        (r"doesn't\s+exist", 'DEPENDENCY_ERROR', 'HIGH'),
        (r'not\s+found', 'DEPENDENCY_ERROR', 'HIGH'),
        (r'Invalid\s+\w+', 'CONFIGURATION_ERROR', 'HIGH'),
        (r'%\s*Error', 'CONFIGURATION_ERROR', 'MEDIUM'),
    ]

    # False alarm patterns - these look like errors but are expected
    FALSE_ALARM_PATTERNS: List[Tuple[str, str]] = [
        # (pattern, description)
        (r'\[Y/N]\s*:\s*yes$', 'Confirmation correctly handled'),
        (r'\[Y/N]\s*:\s*y$', 'Confirmation correctly handled'),
    ]

    def __init__(self):
        """Initialize the classifier with compiled regex patterns."""
        self._compiled_real_patterns = [
            (re.compile(pattern, re.IGNORECASE), category, severity)
            for pattern, category, severity in self.REAL_ERROR_PATTERNS
        ]
        self._compiled_false_alarm_patterns = [
            (re.compile(pattern, re.IGNORECASE), desc)
            for pattern, desc in self.FALSE_ALARM_PATTERNS
        ]

    def classify(self, alert: str) -> Dict[str, Any]:
        """Classify an alert message.

        Args:
            alert: Alert message string (may include device prefix like "DUT1: ...")

        Returns:
            dict: {
                'alert_type': str,      # 'REAL_ERROR', 'FALSE_ALARM', 'UNKNOWN'
                'error_category': str,  # Specific category
                'severity': str,        # 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
                'requires_fix': bool,   # Whether this needs to be fixed
                'confidence': float     # 0.0 to 1.0
            }
        """
        # Check false alarms first (they should take precedence)
        for pattern, description in self._compiled_false_alarm_patterns:
            if pattern.search(alert):
                return {
                    'alert_type': 'FALSE_ALARM',
                    'error_category': 'CONFIRMATION_HANDLED',
                    'severity': 'LOW',
                    'requires_fix': False,
                    'confidence': 0.95,
                    'reason': description
                }

        # Check real errors
        for pattern, category, severity in self._compiled_real_patterns:
            if pattern.search(alert):
                return {
                    'alert_type': 'REAL_ERROR',
                    'error_category': category,
                    'severity': severity,
                    'requires_fix': True,
                    'confidence': 0.90
                }

        # Unknown pattern
        return {
            'alert_type': 'UNKNOWN',
            'error_category': 'UNCATEGORIZED',
            'severity': 'LOW',
            'requires_fix': False,
            'confidence': 0.30
        }


def classify_missing_confirmation(alert: str) -> Dict[str, Any]:
    """Check if an alert indicates a missing confirmation response.

    Specifically looks for [Y/N] prompts that don't have a response.

    Args:
        alert: Alert message string

    Returns:
        dict: {
            'is_missing': bool,      # True if confirmation is missing
            'severity': str,         # 'CRITICAL' if missing, 'LOW' otherwise
            'reason': str            # Explanation
        }
    """
    # Check if there's a [Y/N] prompt
    if '[Y/N]' not in alert:
        return {
            'is_missing': False,
            'severity': 'LOW',
            'reason': 'No confirmation prompt found'
        }

    # Check if there's a response (yes or y after [Y/N])
    yes_pattern = re.compile(r'\[Y/N]\s*:\s*(yes|y)\s*$', re.IGNORECASE)
    if yes_pattern.search(alert):
        return {
            'is_missing': False,
            'severity': 'LOW',
            'reason': 'Confirmation provided'
        }

    # [Y/N] found but no response - this is missing confirmation
    return {
        'is_missing': True,
        'severity': 'CRITICAL',
        'reason': 'Confirmation prompt without response (requires [Y/N]:yes or [Y/N]:y)'
    }


def classify_false_alarm(alert: str) -> Dict[str, Any]:
    """Check if an alert is a false alarm (expected behavior).

    False alarms include correctly handled confirmation prompts.

    Args:
        alert: Alert message string

    Returns:
        dict: {
            'is_false_alarm': bool,  # True if this is a false alarm
            'reason': str            # Explanation
        }
    """
    # Check for correctly handled confirmations
    yes_pattern = re.compile(r'\[Y/N]\s*:\s*(yes|y)\s*$', re.IGNORECASE)
    if yes_pattern.search(alert):
        return {
            'is_false_alarm': True,
            'reason': 'Confirmation correctly handled'
        }

    # Check for other false alarm patterns
    # For now, only correctly handled confirmations are false alarms
    # Other patterns like [Y/N] without response are real errors
    return {
        'is_false_alarm': False,
        'reason': 'Not a false alarm'
    }


def classify_alert_enhanced(alert: str) -> Dict[str, Any]:
    """Enhanced alert classification with compatible interface.

    This function provides a convenient interface to the AlertClassifier
    with additional information from specific classification functions.

    Args:
        alert: Alert message string

    Returns:
        dict: Classification result with keys:
            - alert_type: 'REAL_ERROR', 'FALSE_ALARM', 'UNKNOWN'
            - error_category: Specific error category
            - severity: 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
            - requires_fix: bool
            - confidence: float
            - reason: str (when applicable)
    """
    classifier = AlertClassifier()
    result = classifier.classify(alert)

    # Add additional context for specific cases
    if result['alert_type'] == 'REAL_ERROR':
        missing_conf = classify_missing_confirmation(alert)
        if missing_conf['is_missing']:
            result['reason'] = missing_conf['reason']
            result['missing_confirmation_details'] = missing_conf

    return result


# ============================================================================
# Task 3: Error Detectors for Deployment Error Analysis
# ============================================================================

def analyze_real_log_format(log_source: str) -> Dict[str, Any]:
    """Analyze real log format to understand patterns.

    This function analyzes the actual log format from output.log files
    to identify patterns in device interactions, confirmation prompts,
    and error messages.

    Args:
        log_source: Either file path to output.log or the log content as string

    Returns:
        dict: Analysis results with keys:
            - log_patterns: List of detected patterns
            - device_interactions: List of device interaction blocks
            - confirmation_prompts: List of [Y/N] prompts found
            - error_markers: List of error markers found
    """
    # Parse the log
    parsed = parse_output_log(log_source)
    lines = parsed['raw_log'].split('\n')

    # Analyze patterns
    log_patterns = []
    device_interactions = []
    confirmation_prompts = []
    error_markers = []

    current_device = None

    for line_num, line in enumerate(lines):
        stripped = line.strip()

        # Detect device markers
        device_match = re.search(r'设备(\w+)\([^)]+\)(?:下发|配置)', stripped)
        if device_match:
            current_device = device_match.group(1)
            device_interactions.append({
                'line_number': line_num,
                'device': current_device,
                'marker': stripped
            })
            continue

        # Detect confirmation prompts
        if '[Y/N]' in stripped:
            confirmation_prompts.append({
                'line_number': line_num,
                'device': current_device,
                'prompt': stripped
            })

        # Detect error markers
        if stripped.startswith('%') or '[Y/N]' in stripped:
            error_markers.append({
                'line_number': line_num,
                'device': current_device,
                'error': stripped
            })

    return {
        'log_patterns': log_patterns,
        'device_interactions': device_interactions,
        'confirmation_prompts': confirmation_prompts,
        'error_markers': error_markers,
        'total_lines': len(lines)
    }


def extract_command_before_line(lines: List[str], error_line: int,
                                look_back: int = 10) -> str:
    """Extract the command sent before an error line.

    Args:
        lines: List of log lines
        error_line: Line number where error occurred
        look_back: Number of lines to look back for command

    Returns:
        str: The command that caused the error, or None if not found
    """
    # Look back from error line to find the command
    # Commands are indented with 4 spaces
    start_search = max(0, error_line - look_back)

    for i in range(error_line - 1, start_search - 1, -1):
        line = lines[i]
        stripped = line.strip()

        # Skip empty lines, comments, error markers, and device output
        if not stripped or stripped.startswith('#') or stripped.startswith('%'):
            continue

        # Skip lines that are just error position markers (like '^')
        if stripped == '^' or re.match(r'^\s*\^\s*$', line):
            continue

        # Skip device prompts (like [H3C-bgp-default])
        if re.match(r'\[?H3C', stripped) or re.match(r'<H3C', stripped):
            continue

        # Check if this is a command (4-space indentation)
        if line.startswith(COMMAND_INDENT):
            command = stripped
            if command:
                return command

    return None


def extract_device_name(line: str) -> str:
    """Extract device name from a log line.

    Args:
        line: Log line to parse

    Returns:
        str: Device name (e.g., 'DUT1', 'RT1'), or None if not found
    """
    # Pattern: "设备DUT1(DUT1)下发命令行" or similar
    device_match = re.search(r'设备(\w+)\([^)]+\)', line)
    if device_match:
        return device_match.group(1)

    # Pattern: Check if line contains device prefix like "DUT1: ..."
    prefix_match = re.search(r'^(\w+):', line.strip())
    if prefix_match:
        return prefix_match.group(1)

    return None


def extract_current_view(prompt: str) -> str:
    """Extract current CLI view from device prompt.

    Args:
        prompt: Device prompt string (e.g., '[H3C-bgp-default]')

    Returns:
        str: Current view (e.g., 'bgp-default', 'system-view', 'user-view')
    """
    # Pattern: [H3C-bgp-default] -> bgp-default
    view_match = re.search(r'\[H3C-([^\]]+)\]', prompt)
    if view_match:
        return view_match.group(1)

    # Pattern: <H3C> -> user-view
    if '<H3C>' in prompt or prompt.strip() == '<H3C>':
        return 'user-view'

    # Pattern: [H3C] -> system-view
    if '[H3C]' in prompt and prompt.strip() == '[H3C]':
        return 'system-view'

    return 'unknown'


def derive_expected_view(command: str) -> str:
    """Derive expected CLI view from a command.

    Args:
        command: Command string

    Returns:
        str: Expected view for this command
    """
    command_lower = command.lower().strip()

    # BGP commands
    if command_lower.startswith('bgp '):
        return f"bgp-{command.split()[1]}" if len(command.split()) > 1 else 'bgp'

    # Interface commands
    if command_lower.startswith('interface '):
        interface_type = command.split()[1] if len(command.split()) > 1 else ''
        return f"interface-{interface_type}"

    # System view
    if command_lower == 'system-view':
        return 'system-view'

    # Address family commands
    if 'address-family' in command_lower:
        parts = command.split()
        if len(parts) >= 3:
            return f"address-family-{parts[1]}-{parts[2]}"

    # Peer commands (typically in BGP view or address-family view)
    if command_lower.startswith('peer '):
        return 'bgp-address-family'

    return 'unknown'


def detect_missing_confirmation(parsed_log: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Detect missing confirmation response errors.

    Uses decision tree logic:
    1. Detect [Y/N]: prompts
    2. Check if next 5 lines have 'y' or 'yes' from script
    3. Check if device auto-filled response
    4. Determine if it caused command failure

    Args:
        parsed_log: Parsed log from parse_output_log()

    Returns:
        list: Detected errors with keys:
            - error_type: 'MISSING_CONFIRMATION'
            - line_number: Line where error occurred
            - device: Device name
            - evidence: The prompt and surrounding context
            - fix_suggestion: Suggested fix with code_example
    """
    errors = []
    lines = parsed_log['raw_log'].split('\n')

    # Find all [Y/N] prompts
    for line_num, line in enumerate(lines):
        if '[Y/N]' not in line:
            continue

        # Check if this is a missing confirmation (no response)
        # Pattern: [Y/N]: or [Y/N] at end of line
        if re.search(r'\[Y/N]:?\s*$', line.strip()):
            # This is a prompt without immediate response
            # Check next 5 lines for response
            has_response = False

            for i in range(1, min(6, len(lines) - line_num)):
                next_line = lines[line_num + i].strip()
                # ⭐ 修复：放宽检测逻辑，允许 y/yes 在行中任意位置
                # 不要求必须在行首，避免漏报实际有响应的情况
                if re.search(r'[yY](?:es)?', next_line):
                    has_response = True
                    break

            if not has_response:
                # Extract device name
                device = extract_device_name(line)

                # Extract the command that caused this prompt
                command = extract_command_before_line(lines, line_num)

                # Build error report
                error = {
                    'error_type': 'MISSING_CONFIRMATION',
                    'line_number': line_num,
                    'device': device or 'unknown',
                    'evidence': {
                        'prompt_line': line.strip(),
                        'command': command,
                        'context': '\n'.join(lines[max(0, line_num-2):min(len(lines), line_num+3)])
                    },
                    'fix_suggestion': {
                        'description': 'Add confirmation response to command',
                        'action': f'在 "{command}" 后添加 "y"',
                        'reason': '确认配置操作，避免设备等待超时导致后续命令被冲掉',
                        'code_example': f"{command}\ny"
                    }
                }

                errors.append(error)

    return errors


def detect_command_overrun(parsed_log: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Detect command overrun errors (wrong view context).

    Uses decision tree logic:
    1. Detect [Y/N]: prompts
    2. Check view changes (expected vs actual)
    3. Check if command appears in device output
    4. Identify overrun commands

    Args:
        parsed_log: Parsed log from parse_output_log()

    Returns:
        list: Detected errors with keys:
            - error_type: 'COMMAND_OVERRUN'
            - line_number: Line where error occurred
            - device: Device name
            - evidence: The error and surrounding context
            - fix_suggestion: Suggested fix with code_example
            - overrun_command: The command that overran
    """
    errors = []
    lines = parsed_log['raw_log'].split('\n')

    # Track current view for each device
    device_views = {}
    current_device = None

    for line_num, line in enumerate(lines):
        stripped = line.strip()

        # Update current device
        device_match = re.search(r'设备(\w+)\([^)]+\)', stripped)
        if device_match:
            current_device = device_match.group(1)
            continue

        # Track view changes from device prompts
        prompt_match = re.match(r'\[H3C-([^\]]+)\]', stripped)
        if prompt_match and current_device:
            device_views[current_device] = prompt_match.group(1)
            continue

        # Detect unrecognized command errors (indicates wrong view)
        # ⭐ 修复：先提取 [实际信息] 部分，再检测错误标记
        actual_info = stripped
        info_match = re.search(r'\[实际信息\](.+)', stripped)
        if info_match:
            actual_info = info_match.group(1)

        if '% Unrecognized command' in actual_info or '% Unrecognised command' in actual_info:
            # Extract the command that caused this error
            command = extract_command_before_line(lines, line_num)

            if command:
                # Derive expected view for this command
                expected_view = derive_expected_view(command)

                # Get actual view from device state
                actual_view = device_views.get(current_device, 'unknown')

                # Check if views don't match
                if expected_view != 'unknown' and actual_view != 'unknown':
                    if expected_view not in actual_view.lower():
                        # This is likely a command overrun
                        error = {
                            'error_type': 'COMMAND_OVERRUN',
                            'line_number': line_num,
                            'device': current_device or 'unknown',
                            'evidence': {
                                'error_line': stripped,
                                'command': command,
                                'expected_view': expected_view,
                                'actual_view': actual_view,
                                'context': '\n'.join(lines[max(0, line_num-3):min(len(lines), line_num+2)])
                            },
                            'fix_suggestion': {
                                'description': f'Command "{command}" executed in wrong view ({actual_view}). '
                                             f'Should be executed in {expected_view} view.',
                                'code_example': f"# Instead of:\n{command}\n\n"
                                              f"# Use proper view navigation:\n"
                                              f"# Example: If in BGP configuration, use address-family view\n"
                                              f"# Check if '{expected_view}' view is available"
                            },
                            'overrun_command': command
                        }

                        errors.append(error)

        # ⭐ 新增：检测 Incomplete command（命令参数不完整）
        if '% Incomplete command' in actual_info:
            # 提取导致错误的命令
            command = extract_command_before_line(lines, line_num)
            if command:
                error = {
                    'error_type': 'INCOMPLETE_COMMAND',
                    'line_number': line_num,
                    'device': current_device or 'unknown',
                    'evidence': {
                        'error_line': stripped,
                        'command': command,
                        'error_message': actual_info,
                        'context': '\n'.join(lines[max(0, line_num-3):min(len(lines), line_num+2)])
                    },
                    'error_category': '命令参数不完整',
                    'fix_suggestion': {
                        'description': f'命令缺少必需参数，请检查命令语法',
                        'example': '例如：router-id 1.1.1.1（需要提供IP地址参数）'
                    },
                    'overrun_command': command
                }
                errors.append(error)

        # ⭐ 新增：检测 CheckCommand 失败
        if '[expect期望]字符串匹配采集失败' in actual_info:
            # 提取导致错误的CheckCommand
            command = extract_command_before_line(lines, line_num)
            if command:
                error = {
                    'error_type': 'CHECK_COMMAND_FAILED',
                    'line_number': line_num,
                    'device': current_device or 'unknown',
                    'evidence': {
                        'error_line': stripped,
                        'command': command,
                        'error_message': actual_info,
                        'context': '\n'.join(lines[max(0, line_num-3):min(len(lines), line_num+2)])
                    },
                    'error_category': '检查命令执行失败',
                    'fix_suggestion': {
                        'description': f'CheckCommand验证失败，可能是配置未生效或状态不匹配',
                        'example': '检查前置配置是否正确执行，或增加等待时间'
                    },
                    'overrun_command': command
                }
                errors.append(error)

    return errors


# ============================================================================
# Task 4: ConfigurationErrorAnalyzer Main Class
# ============================================================================

class ConfigurationErrorAnalyzer:
    """Main analyzer class for configuration deployment errors.

    This class integrates all components from Tasks 1-3:
    - Task 1: Output log parser
    - Task 2: Alert classifier
    - Task 3: Error detectors (missing confirmation, command overrun)

    Provides a unified interface for analyzing deployment logs and
    detecting configuration errors.
    """

    def __init__(self):
        """Initialize the analyzer with required components."""
        self.classifier = AlertClassifier()

    def analyze(self, log_source: str) -> Dict[str, Any]:
        """Analyze deployment log for configuration errors.

        This is the main analysis method that:
        1. Parses the output log (Task 1)
        2. Detects missing confirmation errors (Task 3)
        3. Detects command overrun errors (Task 3)
        4. Generates summary report

        Args:
            log_source: Either file path to output.log or the log content as string

        Returns:
            dict: Analysis results with keys:
                - has_errors: bool - True if any errors detected
                - has_critical_errors: bool - True if critical errors detected
                - errors: list - Detected error details
                - summary: str - Human-readable summary
        """
        # Step 1: Parse the log
        parsed_log = parse_output_log(log_source)

        # Step 2: Detect missing confirmation errors
        missing_conf_errors = detect_missing_confirmation(parsed_log)

        # Step 3: Detect command overrun errors
        overrun_errors = detect_command_overrun(parsed_log)

        # Combine all errors
        all_errors = missing_conf_errors + overrun_errors

        # Determine error status
        has_errors = len(all_errors) > 0
        has_critical_errors = any(
            e['error_type'] in ['MISSING_CONFIRMATION', 'INCOMPLETE_COMMAND', 'CHECK_COMMAND_FAILED']
            for e in all_errors
        )

        # Generate summary
        summary = self._generate_summary(all_errors, has_errors, has_critical_errors)

        return {
            'has_errors': has_errors,
            'has_critical_errors': has_critical_errors,
            'errors': all_errors,
            'summary': summary,
            'parsed_log': parsed_log  # Include for debugging
        }

    def _generate_summary(self, errors: List[Dict[str, Any]],
                         has_errors: bool, has_critical_errors: bool) -> str:
        """Generate human-readable summary of analysis results.

        Args:
            errors: List of detected errors
            has_errors: Whether any errors were detected
            has_critical_errors: Whether critical errors were detected

        Returns:
            str: Summary message
        """
        if not has_errors:
            return "配置部署成功，未检测到错误 (Configuration deployment successful, no errors detected)"

        # Count error types
        error_counts = {}
        for error in errors:
            error_type = error['error_type']
            error_counts[error_type] = error_counts.get(error_type, 0) + 1

        # Build summary message
        summary_parts = []
        summary_parts.append(f"检测到 {len(errors)} 个配置错误 (Detected {len(errors)} configuration error(s))")

        for error_type, count in error_counts.items():
            error_type_cn = {
                'MISSING_CONFIRMATION': '缺少确认响应',
                'COMMAND_OVERRUN': '命令视图错误'
            }.get(error_type, error_type)

            summary_parts.append(f"  - {error_type_cn}: {count} 个")

        if has_critical_errors:
            summary_parts.append("\n警告：包含严重错误，需要立即修复 (Warning: Contains critical errors requiring immediate fix)")

        return '\n'.join(summary_parts)


def extract_deployment_errors(log_source: str) -> Dict[str, Any]:
    """Main entry point for deployment error extraction.

    This function provides a convenient interface to the ConfigurationErrorAnalyzer.
    It creates an analyzer instance and calls the analyze() method.

    Args:
        log_source: Either file path to output.log or the log content as string

    Returns:
        dict: Analysis results with keys:
            - has_errors: bool - True if any errors detected
            - has_critical_errors: bool - True if critical errors detected
            - errors: list - Detected error details
            - summary: str - Human-readable summary

    Example:
        >>> result = extract_deployment_errors('/path/to/output.log')
        >>> if result['has_errors']:
        ...     print(result['summary'])
        ...     for error in result['errors']:
        ...         print(f"{error['error_type']}: {error['fix_suggestion']['description']}")
    """
    analyzer = ConfigurationErrorAnalyzer()
    return analyzer.analyze(log_source)
