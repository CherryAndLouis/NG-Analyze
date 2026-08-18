#!/usr/bin/env python3
"""
Claude Code Agent - YAML驱动版本

基于 YAML 文件生成测试脚本
参考 claude_code_agent.py 的实现，但修改 prompt 让 AI 读取 YAML


AI_FingerPrint_UUID: 20260318-L5EH3kmj
"""

import asyncio
import os
import json
from contextlib import aclosing
from typing import Optional
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions
)
from massage_logger import MessageLogger

# 要删除的代理环境变量, 避免检索时使用代理
proxy_vars = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]

# 遍历并删除每个环境变量（os.environ 是字典，pop 不存在的键不会报错）
for var in proxy_vars:
    os.environ.pop(var, None)

print("已成功清除代理环境变量")

import os

# 设置Anthropic相关环境变量
os.environ["ANTHROPIC_BASE_URL"] = "http://10.144.41.149:4000/"
os.environ["ANTHROPIC_AUTH_TOKEN"] = "xx"
# 验证是否设置成功
print("ANTHROPIC_BASE_URL:", os.getenv("ANTHROPIC_BASE_URL"))
print("ANTHROPIC_AUTH_TOKEN:", os.getenv("ANTHROPIC_AUTH_TOKEN"))

def escape_all_special_chars(text: str) -> str:
    # 1. json.dumps 会把特殊字符转义 (例如 \n -> \\n)
    # 2. ensure_ascii=False 保证中文不会变成 \uXXXX 乱码
    # 3. [1:-1] 是为了去掉 json.dumps 自动加在首尾的双引号
    return json.dumps(text, ensure_ascii=False)[1:-1]


async def stream_generate_topo_from_yaml_response(
    yaml_file_path: str,
    workspace: str = "",
    task_id: Optional[str] = None
):
    """
    基于 YAML 文件生成网络拓扑（新增函数）

    参考 stream_generate_topo_response，但修改为读取 YAML

    Args:
        yaml_file_path: YAML 文件路径
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象

        """
    if not workspace:
        workspace = os.path.expanduser("~/project/scriptgen")
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 读取 YAML 文件内容
    try:
        with open(yaml_file_path, 'r', encoding='utf-8') as f:
            yaml_content = f.read()
    except Exception as e:
        print(f"❌ 读取 YAML 文件失败: {e}")
        return

    # 创建日志记录器
    stream_generate_response_log_path = os.path.join(
        workspace,
        "stream_generate_topo_from_yaml_response_log.json"
    )
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        cwd=workspace,
        model = "anthropic/glm-5",
        setting_sources=["user"],
        permission_mode="bypassPermissions",
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],
    )

    print("🚀 正在发送请求以触发 Skill (基于YAML生成topo)...\n")

    # 解析 YAML 文件，提取拓扑信息
    devices_info = ""
    links_info = ""
    test_point_desc = "生成网络拓扑文件"

    try:
        import yaml as yaml_lib
        yaml_data = yaml_lib.safe_load(yaml_content)

        # 提取设备信息
        topology = yaml_data.get("test_background", {}).get("topology", {})
        device_names = topology.get("devices", [])

        if device_names:
            test_point_desc = f"生成包含 {len(device_names)} 台设备的网络拓扑"
            devices_info = "\n".join([f"  - 设备: {dev}" for dev in device_names])
        else:
            test_point_desc = "生成网络拓扑文件"

        # 提取链路信息
        interfaces = yaml_data.get("test_background", {}).get("interface_connectivity", [])
        if interfaces:
            links_info = "\n".join([
                f"  - {conn.get('device')}: {conn.get('interface')} ({conn.get('ip')}) -> {conn.get('peer_device')}: {conn.get('peer_interface')}"
                for conn in interfaces[:5]
            ])

    except Exception as e:
        print(f"⚠️  解析 YAML 拓扑信息失败: {e}")

    # 构造 prompt - 调用 topo-generator skill
    prompt = escape_all_special_chars(
        f"调用 skill: topo-generator 生成 default.topox 文件\n\n"
        f"测试点描述：{test_point_desc}\n\n"
        f"设备信息：\n{devices_info}\n\n"
        f"链路信息：\n{links_info}\n\n"
        f"生成的文件保存到工作区: {workspace}\n"
        f"工作区内只能有一份 default.topox\n\n"
        f"注意：H3C交换机设备类型统一为CmwDevice，测试仪类型统一为TestMaster，端口名称使用PORT1、PORT2等逻辑名称"
    )

    print("========================")
    print(prompt)

    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            print(message)
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Topo 生成任务 {task_id} 已被取消")
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")


async def stream_generate_conftest_from_yaml_response(
    yaml_file_path: str,
    workspace: str = "",
    task_id: Optional[str] = None
):
    """
    基于 YAML 文件生成 conftest.py（新增函数）

    参考 stream_generate_conftest_response，但修改为读取 YAML

    Args:
        yaml_file_path: YAML 文件路径
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象

        """
    if not workspace:
        workspace = os.path.expanduser("~/project/scriptgen")
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 读取 YAML 文件内容
    try:
        with open(yaml_file_path, 'r', encoding='utf-8') as f:
            yaml_content = f.read()
    except Exception as e:
        print(f"❌ 读取 YAML 文件失败: {e}")
        return

    # 创建日志记录器
    stream_generate_response_log_path = os.path.join(
        workspace,
        "stream_generate_conftest_from_yaml_response_log.json"
    )
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        cwd=workspace,
        model = "anthropic/glm-5",
        setting_sources=["user"],
        permission_mode="bypassPermissions",
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],
    )

    print("🚀 正在发送请求以触发 Skill (基于YAML生成conftest)...\n")

    # 解析 YAML 提取测试点信息
    test_point = ""
    test_background = ""
    try:
        import yaml as yaml_lib
        yaml_data = yaml_lib.safe_load(yaml_content)

        # 提取测试点名称
        test_point = yaml_data.get("metadata", {}).get("name", "")
        if not test_point:
            test_point = yaml_data.get("schema", {}).get("name", "")

        # 提取测试背景
        test_background = yaml_data.get("metadata", {}).get("description", "")
        if not test_background:
            # 尝试从test_background中提取
            base_config = yaml_data.get("test_background", {}).get("base_config", {})
            if base_config:
                test_background = "; ".join([f"{k}: {v}" for k, v in base_config.items()])

    except Exception as e:
        print(f"⚠️  解析 YAML 测试点失败: {e}")
        # 使用默认值
        test_point = "基于YAML生成测试脚本"
        test_background = yaml_content[:200] if yaml_content else ""

    # 调用 network-conftest-generator skill
    prompt = escape_all_special_chars(
        f"调用 skill: network-conftest-generator\n"
        f"测试点: {test_point}\n"
        f"测试背景: {test_background}\n"
        f"工作区: {workspace}"
    )

    print("========================")
    print(prompt)

    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            print(message)
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Conftest 生成任务 {task_id} 已被取消")
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")


async def stream_generate_from_yaml_response(
    yaml_file_path: str,
    workspace: str = "",
    task_id: Optional[str] = None
):
    """
    基于 YAML 文件生成测试脚本（新增函数）

    参考 stream_test_script_response，但修改为读取 YAML

    Args:
        yaml_file_path: YAML 文件路径
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象

        """
    if not workspace:
        workspace = os.path.expanduser("~/project/scriptgen")
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 读取 YAML 文件内容
    try:
        with open(yaml_file_path, 'r', encoding='utf-8') as f:
            yaml_content = f.read()
    except Exception as e:
        print(f"❌ 读取 YAML 文件失败: {e}")
        return

    # 创建日志记录器
    stream_generate_response_log_path = os.path.join(
        workspace,
        "stream_generate_from_yaml_response_log.json"
    )
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        cwd=workspace,
        model = "anthropic/glm-5",
        setting_sources=["user"],
        permission_mode="bypassPermissions",
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],
    )

    print("🚀 正在发送请求以触发 Skill (基于YAML生成测试脚本)...\n")

    # 解析 YAML 提取测试点信息
    test_point = ""
    test_background = ""
    try:
        import yaml as yaml_lib
        yaml_data = yaml_lib.safe_load(yaml_content)

        # 提取测试点名称
        test_point = yaml_data.get("metadata", {}).get("name", "")
        if not test_point:
            test_point = yaml_data.get("schema", {}).get("name", "")

        # 提取测试背景
        test_background = yaml_data.get("metadata", {}).get("description", "")
        if not test_background:
            # 尝试从test_background中提取
            base_config = yaml_data.get("test_background", {}).get("base_config", {})
            if base_config:
                test_background = "; ".join([f"{k}: {v}" for k, v in base_config.items()])

    except Exception as e:
        print(f"⚠️  解析 YAML 测试点失败: {e}")
        # 使用默认值
        test_point = "基于YAML生成测试脚本"
        test_background = yaml_content[:200] if yaml_content else ""

    # 调用 test-script-generate skill
    prompt = escape_all_special_chars(
        f"调用 skill: test-script-generate\n"
        f"测试点: {test_point}\n"
        f"测试背景: {test_background}\n"
        f"工作区: {workspace}"
    )

    print("========================")
    print(prompt)

    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            print(message)
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ 脚本生成任务 {task_id} 已被取消")
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")
