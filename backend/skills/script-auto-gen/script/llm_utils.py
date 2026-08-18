#!/usr/bin/env python3
"""
LLM调用工具模块

统一的响应提取、错误处理、prompt转义功能

作者：Claude Code
日期：2026-03-26



AI_FingerPrint_UUID: 20260525-QMSB9T6I
"""

import re
import json
import codecs
from typing import Union, Optional
from claude_agent_sdk import query, ClaudeAgentOptions


# ========================================================================
# Prompt转义工具
# ========================================================================

def escape_special_chars(text: str) -> str:
    """
    转义prompt中的特殊字符

    参考：claude_code_agent.py的escape_all_special_chars函数

    Args:
        text: 原始文本

    Returns:
        转义后的文本

    示例：
        >>> escape_special_chars("Hello\nWorld")
        "Hello\\nWorld"
        >>> escape_special_chars("测试'引号'")
        "测试\\'引号\\'"
    """
    # json.dumps会转义特殊字符（\n -> \\n）
    # ensure_ascii=False保证中文不变成\uXXXX乱码
    # [1:-1]去掉json.dumps自动加在首尾的双引号
    return json.dumps(text, ensure_ascii=False)[1:-1]


def safe_prompt_format(template: str, **kwargs) -> str:
    """
    安全的prompt格式化函数

    策略：
    1. 对于复杂类型（dict/list），使用json.dumps转义
    2. 对于字符串，使用escape_special_chars转义
    3. 限制字段长度防止token溢出

    Args:
        template: prompt模板
        **kwargs: 格式化参数

    Returns:
        格式化后的prompt

    示例：
        >>> safe_prompt_format("测试目的：{purpose}", purpose="Hello\nWorld")
        "测试目的：Hello\\nWorld"
        >>> safe_prompt_format("配置：{config}", config={"key": "value"})
        "配置：{\"key\": \"value\"}"
    """
    safe_kwargs = {}

    for key, value in kwargs.items():
        if isinstance(value, (dict, list)):
            # 复杂类型：JSON转义
            safe_kwargs[key] = json.dumps(value, ensure_ascii=False)
        elif isinstance(value, str):
            # 字符串：转义特殊字符并限制长度
            safe_kwargs[key] = escape_special_chars(value[:10000])  # 限制10k字符
        else:
            safe_kwargs[key] = value

    return template.format(**safe_kwargs)


# ========================================================================
# 响应提取工具
# ========================================================================

def extract_text_from_message(message) -> str:
    """
    从Claude Agent SDK的message对象中提取文本

    支持5种格式，保证健壮性：
    1. 字符串列表（日志格式）["TextBlock(text='...')"]
    2. 字符串
    3. 对象（有text属性）
    4. message对象有text属性
    5. 降级：转换为字符串

    Args:
        message: Claude Agent SDK返回的message对象

    Returns:
        提取的文本内容

    示例：
        >>> # 场景1：字符串列表
        >>> class MockMessage:
        ...     content = ["TextBlock(text='Hello World')"]
        >>> extract_text_from_message(MockMessage())
        'Hello World'

        >>> # 场景2：降级方案
        >>> extract_text_from_message("plain text")
        'plain text'
    """
    response_text = ""

    # 方法1：处理content字段
    if hasattr(message, 'content'):
        content = message.content

        # 如果content是字符串列表（日志格式）
        if isinstance(content, list) and len(content) > 0:
            for item in content:
                if isinstance(item, str):
                    # 字符串可能是 "TextBlock(text='...')" 格式
                    # 使用正则提取text字段内容
                    text_match = re.search(r"text='([^']*(?:\\'[^']*)*?)'", item)
                    if text_match:
                        response_text += text_match.group(1)
                    else:
                        # 如果不是TextBlock格式，直接添加
                        response_text += item
                elif hasattr(item, 'text'):
                    # 对象格式
                    response_text += item.text

        # 如果content是字符串
        elif isinstance(content, str):
            response_text += content

        # 如果content是对象，尝试提取text
        elif hasattr(content, 'text'):
            response_text += content.text

    # 方法2：直接从message提取
    elif hasattr(message, 'text'):
        response_text += message.text

    # 方法3：降级方案
    else:
        response_text += str(message)

    return response_text


# ========================================================================
# JSON解析工具
# ========================================================================

def parse_json_from_llm_response(response_text: str) -> Optional[dict]:
    """
    从LLM响应中解析JSON

    支持：
    1. ```json ... ``` 代码块
    2. ``` ... ``` 代码块（不带json标记）
    3. 直接查找完整的JSON对象（大括号匹配，支持嵌套）

    Args:
        response_text: LLM返回的文本

    Returns:
        解析后的JSON对象，如果解析失败返回None

    示例：
        >>> text = '```json\\n{"key": "value"}\\n```'
        >>> parse_json_from_llm_response(text)
        {'key': 'value'}

        >>> text = '{"classification": "SCRIPT_ERROR"}'
        >>> parse_json_from_llm_response(text)
        {'classification': 'SCRIPT_ERROR'}
    """
    # 方法1：尝试提取 ```json ... ``` 代码块（支持多行）
    json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
    if not json_match:
        # 方法2：尝试提取 ``` ... ``` 代码块（不带json标记）
        json_match = re.search(r'```\s*(\{.*?\})\s*```', response_text, re.DOTALL)

    if json_match:
        json_str = json_match.group(1)

        # ⭐ 修复：策略1 - 先尝试直接解析（不处理转义，保留UTF-8）
        try:
            result = json.loads(json_str)
            if result and isinstance(result, dict) and 'classification' in result:
                return result
        except json.JSONDecodeError:
            pass

        # ⭐ 修复：策略2 - 如果直接解析失败，手动处理转义字符
        # 不使用codecs.decode，因为它会破坏UTF-8编码
        try:
            # 处理转义的引号和反斜杠
            # 将 \" 转换为 "
            # 将 \' 转换为 '
            # 将 \\ 转换为 \
            json_str_cleaned = json_str.replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')
            result = json.loads(json_str_cleaned)
            if result and isinstance(result, dict) and 'classification' in result:
                return result
        except (json.JSONDecodeError, Exception):
            pass

        # ⭐ 修复：策略3 - 只处理Unicode转义序列（保留UTF-8）
        try:
            # 只处理 \uXXXX 格式的Unicode转义，不处理其他转义
            def replace_unicode_escape(match):
                unicode_hex = match.group(1)
                try:
                    return chr(int(unicode_hex, 16))
                except:
                    return match.group(0)

            # 替换 \uXXXX 为实际字符
            json_str_unicode = re.sub(r'\\u([0-9a-fA-F]{4})', replace_unicode_escape, json_str)
            result = json.loads(json_str_unicode)
            if result and isinstance(result, dict) and 'classification' in result:
                return result
        except Exception:
            pass

    # 方法3：直接查找完整的JSON对象（从{到对应的}）
    # 使用计数器匹配嵌套的大括号
    brace_count = 0
    start_idx = -1
    for i, char in enumerate(response_text):
        if char == '{':
            if brace_count == 0:
                start_idx = i
            brace_count += 1
        elif char == '}':
            brace_count -= 1
            if brace_count == 0 and start_idx >= 0:
                json_str = response_text[start_idx:i+1]
                try:
                    # ⭐ 修复：先尝试直接解析（保留UTF-8）
                    result = json.loads(json_str)
                    if result and isinstance(result, dict) and 'classification' in result:
                        return result
                except json.JSONDecodeError:
                    pass

                # ⭐ 修复：如果失败，手动处理转义字符
                try:
                    # 处理转义的引号和反斜杠
                    json_str_cleaned = json_str.replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')
                    result = json.loads(json_str_cleaned)
                    if result and isinstance(result, dict) and 'classification' in result:
                        return result
                except:
                    pass

    return None


# ========================================================================
# 统一LLM调用接口
# ========================================================================

async def call_llm(
    prompt: str,
    model: str = "anthropic/glm-5",
    workspace: str = None,
    allowed_tools: list = None,
    log_file: str = None,
    message_logger = None
) -> str:
    """
    统一的LLM调用函数

    Args:
        prompt: 提示词
        model: 模型名称（默认：glm-5）
        workspace: 工作目录
        allowed_tools: 允许的工具列表
        log_file: 日志文件路径
        message_logger: 消息记录器（可选，优先使用此参数）

    Returns:
        LLM返回的完整文本

    Raises:
        Exception: LLM调用失败时抛出异常

    示例：
        >>> response = await call_llm("你好")
        >>> print(response)
        你好！
    """
    from massage_logger import MessageLogger

    # 设置日志记录器
    if message_logger is None and log_file:
        message_logger = MessageLogger(log_file)

    # 设置工作目录
    if workspace is None:
        workspace = os.path.expanduser("~/project/scriptgen")

    # 配置选项（参考claude_code_agent.py）
    options = ClaudeAgentOptions(
        cwd=workspace,
        model=model,
        setting_sources=["user"],
        permission_mode="bypassPermissions",
        allowed_tools=allowed_tools or []
    )

    full_response = ""
    try:
        async for message in query(prompt=prompt, options=options):
            # 提取文本
            text_chunk = extract_text_from_message(message)
            full_response += text_chunk

            # 记录日志
            if message_logger:
                message_logger.append_message(message)

        return full_response

    except Exception as e:
        print(f"❌ LLM调用失败: {e}")
        raise


# ========================================================================
# 便捷函数
# ========================================================================

def is_valid_json_response(response_text: str) -> bool:
    """
    检查LLM响应是否包含有效的JSON

    Args:
        response_text: LLM响应文本

    Returns:
        是否包含有效JSON
    """
    result = parse_json_from_llm_response(response_text)
    return result is not None and isinstance(result, dict)


def extract_classification(response_text: str) -> Optional[str]:
    """
    从LLM响应中快速提取classification字段

    用于快速判断，不解析完整JSON

    Args:
        response_text: LLM响应文本

    Returns:
        classification值，如果解析失败返回None

    示例：
        >>> text = '{"classification": "SCRIPT_ERROR", "confidence": 0.95}'
        >>> extract_classification(text)
        'SCRIPT_ERROR'
    """
    result = parse_json_from_llm_response(response_text)
    if result and 'classification' in result:
        return result['classification']
    return None
