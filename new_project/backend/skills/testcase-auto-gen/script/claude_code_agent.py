import asyncio
import os
import json
from contextlib import aclosing
#import getpass
#from massage_logger import MessageLogger
from typing import Optional, Dict
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions
)
from massage_logger import MessageLogger

# 要删除的代理环境变, 避免检索时使用代理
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


def build_enhanced_fix_prompt(
    error_msg: str,
    test_case: str,
    workspace: str,
    test_intent: Optional[Dict] = None,
    yaml_content: Optional[str] = None,
    spec_content: Optional[str] = None,
    task_content: Optional[str] = None,
) -> str:
    """
    构建增强的修复 prompt，包含测试意图信息

    Args:
        error_msg: 错误信息
        test_case: 测试用例描述
        workspace: 工作目录
        test_intent: 测试意图字典
        yaml_content: YAML 文件内容
        spec_content: spec.md 内容
        task_content: task.md 内容

    Returns:
        构建好的 prompt 字符串

        
AI_FingerPrint_UUID: 20260321-vzj7Xw5s
"""
    prompt_parts = [
        "# 脚本修复任务（增强版）",
        "",
        "## 📋 测试意图理解（最高优先级）",
        "",
    ]

    # 1. 添加测试意图
    if test_intent and "error" not in test_intent:
        # 测试目的
        if test_intent.get("test_purpose"):
            prompt_parts.append(f"### 测试目的")
            prompt_parts.append(test_intent['test_purpose'])
            prompt_parts.append("")

        # 需求来源
        if test_intent.get("source_requirement"):
            prompt_parts.append(f"### 需求来源")
            prompt_parts.append(test_intent['source_requirement'])
            prompt_parts.append("")

        # 测试场景
        if test_intent.get("test_scenario"):
            prompt_parts.append(f"### 测试场景")
            prompt_parts.append(test_intent['test_scenario'])
            prompt_parts.append("")

        if test_intent.get("test_scenario_design"):
            prompt_parts.append(f"### 场景设计（Given-When-Then）")
            prompt_parts.append(test_intent['test_scenario_design'])
            prompt_parts.append("")

        # 关键验证点
        if test_intent.get("key_validations"):
            prompt_parts.append(f"### 关键验证点")
            for i, validation in enumerate(test_intent['key_validations'][:5], 1):
                prompt_parts.append(f"{i}. {validation}")
            prompt_parts.append("")

        # 预期输出
        if test_intent.get("expected_output"):
            prompt_parts.append(f"### 预期输出")
            prompt_parts.append(test_intent['expected_output'][:500])
            prompt_parts.append("")

    # 2. 添加 YAML 内容（流程1）
    if yaml_content:
        prompt_parts.extend([
            "## 📄 YAML 测试用例定义",
            "",
            "```yaml",
            yaml_content[:3000],  # 限制长度避免 token 过大
            "```",
            "",
        ])

    # 3. 添加 spec.md 内容（如果存在）
    if spec_content:
        prompt_parts.extend([
            "## 📋 测试规范 (spec.md)",
            "",
            "```markdown",
            spec_content[:2000],
            "```",
            "",
        ])

    # 4. 添加 task.md 内容（如果存在）
    if task_content:
        prompt_parts.extend([
            "## ✅ 任务清单 (task.md)",
            "",
            "```markdown",
            task_content[:1500],
            "```",
            "",
        ])

    # 5. 添加错误信息
    prompt_parts.extend([
        "## ❌ 错误信息",
        "",
        f"```\n{error_msg[:2000]}\n```",
        "",
        "## 🎯 修复要求（优先级从高到低）",
        "",
        "### 第一优先级：理解测试意图 ⭐",
        "1. **首先阅读上述测试意图和测试规范**，理解这个测试用例要验证什么",
        "2. **根据测试目的判断**：当前的错误是因为脚本写错了，还是测试预期有问题？",
        "3. **不要盲目修改**：如果设备输出与测试预期不符，先确认是配置问题还是预期问题",
        "",
        "### 第二优先级：读取规范文件",
        "1. **读取 templeate/spec.md**（如果存在），理解测试设计",
        "2. **读取 templeate/task.md**（如果存在），理解执行步骤",
        "",
        "### 第三优先级：修复语法错误",
        "1. 检查 Python 语法",
        "2. 检查导入语句",
        "3. 检查变量命名",
        "",
        "### 第四优先级：修复命令行错误",
        "1. 使用 match_command.py 查找正确命令",
        "2. 检查命令视图",
        "3. 检查命令参数",
        "",
        "### 第五优先级：修复 CheckCommand 错误",
        "1. 分析实际设备输出",
        "2. 对比测试预期",
        "3. 修正 expect 参数",
        "",
        "## 📝 修复步骤",
        "",
        "1. **理解测试意图**：根据测试目的确定修复方向",
        "2. **分析错误原因**：是语法错误？命令错误？还是验证项错误？",
        "3. **参考测试规范**：根据 spec.md 和 task.md 理解正确行为",
        "4. **使用工具检索**：design_ke、example_ke、cmd_ke 查找正确用法",
        "5. **修改脚本**：直接修改脚本文件，不要创建新文件",
        "",
        f"工作目录: {workspace}",
    ])

    return "\n".join(prompt_parts)


#生成topo的agent
async def stream_generate_topo_response(test_point: str, workspace: str = "", task_id: Optional[str] = None):
    """
    生成 topo 的流式响应函数，支持取消操作

    Args:
        test_point: 测试点描述
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象
    
"""
    # 导入取消管理器（仅在有 task_id 时使用）
    #from app.services.claude_api.task_cancellation_manager import task_cancellation_manager

    if not workspace:
        #current_user = getpass.getuser()
        workspace = "/home/h16540/project/h16540/project"
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在（可选，仅用于演示）
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 设置技能查找的基础目录（必须是包含.claude/skills的目录）
    skill_base_dir = "/home/h16540/project/h16540"
    print(f"🔧 技能基础目录: {skill_base_dir}")
    #创建一个messageLogger实例
    stream_generate_response_log_path = os.path.join(workspace, "stream_generate_topo_response_log.json")
    message_logger = MessageLogger(stream_generate_response_log_path)
    #默认会为为当前工作区创建一个stream_generate_topo_response_log.json文件

    # 配置选项
    options = ClaudeAgentOptions(
        # 1. 设置当前工作目录 (Current Working Directory)
        # Claude 会在这个目录下执行命令，并在该目录的 .claude/skills 中寻找 Project Skills
        cwd=workspace,

        model = "glm-5",

        # 2. 启用项目设置加载，不加project, 避免读取项目下的claude.md
        setting_sources=["user"],

        # 3. 权限模式 (自动接受以演示流程)
        permission_mode="bypassPermissions",

        # 4. 允许的工具
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],

        # system_prompt={"type": "preset", "preset": "claude_code"}
    )

    print("🚀 正在发送请求以触发 Skill...\n")
    prompt = escape_all_special_chars(f"调用 skill: topo-generator 为以下测试点生成default.topox文件,生成的文件保存到工作区:{workspace}，工作区内只能有一份default.topox.: {test_point}")
    print("========================")
    print(prompt)
    # 处理转义字符
    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            # 在每次收到消息时检查是否被取消
            #if task_id and task_cancellation_manager.is_cancelled(task_id):
                #print(f"⚠️ 任务 {task_id} 已被取消，中断 conftest 生成")
                # 抛出 CancelledError 来中断生成器
                #raise asyncio.CancelledError(f"任务 {task_id} 已被取消")

            # 流式返回对象
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Conftest 生成任务 {task_id} 已被取消")
        # 重新抛出取消异常，让调用者处理
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")



#生成testCase的agent
async def stream_generate_testcase_response(
    test_point: str,
    workspace: str = "",
    task_id: Optional[str] = None
):
    """
    生成 testCase 的流式响应函数，支持取消操作

    Args:
        test_point: 测试点描述
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象
    """
    # 导入取消管理器（仅在有 task_id 时使用）
    #from app.services.claude_api.task_cancellation_manager import task_cancellation_manager

    if not workspace:
        #current_user = getpass.getuser()
        workspace = "/home/h16540/project/h16540/project"
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在（可选，仅用于演示）
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 设置技能查找的基础目录（必须是包含.claude/skills的目录）
    skill_base_dir = "/home/h16540/project/h16540"
    print(f"🔧 技能基础目录: {skill_base_dir}")
    #
    stream_generate_response_log_path = os.path.join(workspace, "stream_generate_testcase_response_log.json")
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        # 1. 设置当前工作目录 (Current Working Directory)
        # Claude 会在这个目录下执行命令，并在该目录的 .claude/skills 中寻找 Project Skills
        cwd=workspace,

        model = "glm-5",

        # 2. 启用项目设置加载，不加project, 避免读取项目下的claude.md
        setting_sources=["user"],

        # 3. 权限模式 (自动接受以演示流程)
        permission_mode="bypassPermissions",

        # 4. 允许的工具
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],

        # system_prompt={"type": "preset", "preset": "claude_code"}
    )

    # ⭐ 预先收集当前模块的已有测试点文件（避免访问其他模块）
    import glob as glob_module

    # 获取当前模块的基路径（去掉 rounds/round_N）
    # workspace 格式: /path/to/testcase0407/IS-IS配置/配置IS-IS对接收的路由是否加入IP路由表进行过滤/rounds/round_1
    module_base_path = os.path.dirname(os.path.dirname(workspace))  # 去掉 rounds/round_1

    # 搜索当前模块下的测试点文件（不包括其他模块）
    existing_test_files = []

    # 1. 搜索 rounds 目录下的所有 testCase 文件
    rounds_dir = os.path.join(module_base_path, "rounds")
    if os.path.exists(rounds_dir):
        existing_test_files.extend(glob_module.glob(os.path.join(rounds_dir, "*", "testCase.json")))
        existing_test_files.extend(glob_module.glob(os.path.join(rounds_dir, "*", "testCase.md")))
        existing_test_files.extend(glob_module.glob(os.path.join(rounds_dir, "*", "TestCase.json")))
        existing_test_files.extend(glob_module.glob(os.path.join(rounds_dir, "*", "TestCase.md")))

    # 2. 搜索当前模块根目录的最终 testCase 文件
    existing_test_files.extend(glob_module.glob(os.path.join(module_base_path, "testCase.json")))
    existing_test_files.extend(glob_module.glob(os.path.join(module_base_path, "testCase.md")))
    existing_test_files.extend(glob_module.glob(os.path.join(module_base_path, "TestCase.json")))
    existing_test_files.extend(glob_module.glob(os.path.join(module_base_path, "TestCase.md")))

    # 排除当前正在生成的文件（避免读取自己）
    current_round_testcase = os.path.join(workspace, "testCase.json")
    existing_test_files = [f for f in existing_test_files if f != current_round_testcase]

    # 生成文件列表字符串
    if existing_test_files:
        existing_files_str = "\n".join(sorted(existing_test_files))
        print(f"📂 找到当前模块的已有测试点文件: {len(existing_test_files)}个")
        for f in sorted(existing_test_files):
            print(f"   - {f}")
    else:
        existing_files_str = "（无已有测试点文件）"
        print(f"📂 当前模块没有已有测试点文件")

    print("🚀 正在发送请求以触发 Skill...\n")
    prompt = escape_all_special_chars(f"调用 skill: find-module-in-tree 为规范以下测试点并按照规格树扫描已有的测试点，判断生成测试点是否重复，生成的文件保存到工作区:{workspace}，工作区内只能有一份testCase.md.: {test_point}")

    print("========================")
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
    # 处理转义字符
    try:

        async for message in query(
            prompt=prompt,
            options=options
        ):
            # 不再打印原始消息（避免淹没终端输出）
            # 消息已通过message_logger记录到文件
            message_logger.append_message(message)
            yield message

            # ⚠️ 增加延迟以避免触发API速率限制（429错误）
            # 2024-04-12优化：每次API调用后等待0.3秒
            await asyncio.sleep(0.3)


    except asyncio.CancelledError:
        print(f"⚠️ testCase 生成任务 {task_id} 已被取消")
        # 重新抛出取消异常，让调用者处理
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")



#生成conftst的agent
async def stream_generate_conftest_response(test_point: str, workspace: str = "", task_id: Optional[str] = None):
    """
    生成 testCase 的流式响应函数，支持取消操作

    Args:
        test_point: 测试点描述
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象
    """
    # 导入取消管理器（仅在有 task_id 时使用）
    #from app.services.claude_api.task_cancellation_manager import task_cancellation_manager

    if not workspace:
        #current_user = getpass.getuser()
        workspace = "/home/h16540/project/h16540/project"
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在（可选，仅用于演示）
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)
    
    # 设置技能查找的基础目录（必须是包含.claude/skills的目录）
    skill_base_dir = "/home/h16540/project/h16540"
    print(f"🔧 技能基础目录: {skill_base_dir}")
    stream_generate_response_log_path = os.path.join(workspace, "stream_generate_conftest_response_log.json")
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        # 1. 设置当前工作目录 (Current Working Directory)
        # Claude 会在这个目录下执行命令，并在该目录的 .claude/skills 中寻找 Project Skills
        cwd=workspace,

        model = "glm-5",

        # 2. 启用项目设置加载，不加project, 避免读取项目下的claude.md
        setting_sources=["user"],

        # 3. 权限模式 (自动接受以演示流程)
        permission_mode="bypassPermissions",

        # 4. 允许的工具
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],

        # system_prompt={"type": "preset", "preset": "claude_code"}
    )

    print("🚀 正在发送请求以触发 Skill...\n")
    prompt = escape_all_special_chars(f"调用 skill: network-conftest-generator 为以下测试点生成conftest.py文件,生成的文件保存到工作区:{workspace}，工作区内只能有一份conftest.py.: {test_point}")
    print("========================")
    print(prompt)
    # 处理转义字符
    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            # 在每次收到消息时检查是否被取消
            #if task_id and task_cancellation_manager.is_cancelled(task_id):
                #print(f"⚠️ 任务 {task_id} 已被取消，中断 conftest 生成")
                # 抛出 CancelledError 来中断生成器
                #raise asyncio.CancelledError(f"任务 {task_id} 已被取消")

            # 流式返回对象
            # 不再打印原始消息（避免淹没终端输出）
            # 消息已通过message_logger记录到文件
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Conftest 生成任务 {task_id} 已被取消")
        # 重新抛出取消异常，让调用者处理
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")


#生成script的agent
async def stream_test_script_response(test_point: str, workspace: str = "", task_id: Optional[str] = None):
    """
    生成 script 的流式响应函数，支持取消操作

    Args:
        test_point: 测试点描述
        workspace: 工作目录
        task_id: 任务ID，用于支持取消操作

    Yields:
        message: Claude Agent SDK 返回的消息对象
    """
    # 导入取消管理器（仅在有 task_id 时使用）
    #from app.services.claude_api.task_cancellation_manager import task_cancellation_manager

    if not workspace:
        #current_user = getpass.getuser()
        workspace = "/home/h16540/project/h16540/project"
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在（可选，仅用于演示）
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)

    # 设置技能查找的基础目录（必须是包含.claude/skills的目录）
    skill_base_dir = "/home/h16540/project/h16540"
    print(f"🔧 技能基础目录: {skill_base_dir}")
    stream_generate_response_log_path = os.path.join(workspace, "stream_test_script_response_log.json")
    message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        # 1. 设置当前工作目录 (Current Working Directory)
        # Claude 会在这个目录下执行命令，并在该目录的 .claude/skills 中寻找 Project Skills
        cwd=workspace,

        model = "glm-5",

        # 2. 启用项目设置加载，不加project, 避免读取项目下的claude.md
        setting_sources=["user"],

        # 3. 权限模式 (自动接受以演示流程)
        permission_mode="bypassPermissions",

        # 4. 允许的工具
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],

        # system_prompt={"type": "preset", "preset": "claude_code"}
    )

    print("🚀 正在发送请求以触发 Skill...\n")
    prompt = escape_all_special_chars(f"调用 skill: test-script-generate ,生成以下测试点的测试脚本，生成的文件保存到工作区:{workspace}，测试点如下：{test_point}")
    print("========================")
    print(prompt)
    # 处理转义字符
    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            # 在每次收到消息时检查是否被取消
            #if task_id and task_cancellation_manager.is_cancelled(task_id):
                #print(f"⚠️ 任务 {task_id} 已被取消，中断 conftest 生成")
                # 抛出 CancelledError 来中断生成器
                #raise asyncio.CancelledError(f"任务 {task_id} 已被取消")

            # 流式返回对象
            # 不再打印原始消息（避免淹没终端输出）
            # 消息已通过message_logger记录到文件
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Conftest 生成任务 {task_id} 已被取消")
        # 重新抛出取消异常，让调用者处理
        raise
    except Exception as e:
        print(f"❌ 发生错误: {e}")



#修复的agent
async def stream_fix_script_response(
    return_msg: str,
    testCase: str,
    workspace: str = "",
    file_path: str = "",
    task_id: Optional[str] = None,
    test_intent: Optional[Dict] = None,
    yaml_content: Optional[str] = None,
    spec_content: Optional[str] = None,
    task_content: Optional[str] = None,
):
    """
    修复 script 的流式响应函数，支持取消操作（增强版）

    Args:
        return_msg: 脚本运行返回的错误信息
        testCase: 测试用例描述
        workspace: 工作目录
        file_path: 文件路径（可选）
        task_id: 任务ID，用于支持取消操作
        test_intent: 测试意图字典（新增）
        yaml_content: YAML 文件内容（新增）
        spec_content: spec.md 内容（新增）
        task_content: task.md 内容（新增）

    Yields:
        message: Claude Agent SDK 返回的消息对象

    AI_FingerPrint_UUID: 20260321-FIX-RESPONSE-G2
    """

    # 导入取消管理器（仅在有 task_id 时使用）
    #from app.services.claude_api.task_cancellation_manager import task_cancellation_manager
    count = 0
    max_count = 3
    if not workspace:
        #current_user = getpass.getuser()
        workspace = "/home/h16540/project/h16540/project"
    print(f"📂 设置工作区为: {workspace}")

    # 确保目录存在（可选，仅用于演示）
    if not os.path.exists(workspace):
        os.makedirs(workspace, exist_ok=True)
    #如果传了file path，我需要直接把文件记录到filepath里面
    if file_path:
        stream_generate_response_log_path = os.path.join(file_path, "stream_fix_script_response_log.json")
        message_logger = MessageLogger(stream_generate_response_log_path)
    else:
        #没传记录到工作区，但是有风险！！！！！！！工作区内文件太大之后CC读取可能会报错
        #Fatal error in message reader: Failed to decode JSON: JSON message exceeded maximum buffer size of 1048576 bytes.
        stream_generate_response_log_path = os.path.join(workspace, "stream_fix_script_response_log.json")
        message_logger = MessageLogger(stream_generate_response_log_path)

    # 配置选项
    options = ClaudeAgentOptions(
        # 1. 设置当前工作目录 (Current Working Directory)
        # Claude 会在这个目录下执行命令，并在该目录的 .claude/skills 中寻找 Project Skills
        cwd=workspace,

        model = "glm-5",

        # 2. 启用项目设置加载，不加project, 避免读取项目下的claude.md
        setting_sources=["user"],

        # 3. 权限模式 (自动接受以演示流程)
        permission_mode="bypassPermissions",

        # 4. 允许的工具
        allowed_tools=["Bash", "Read", "Write", "Glob", "Grep"],

        # system_prompt={"type": "preset", "preset": "claude_code"}
    )

    print("🚀 正在发送请求以触发 Skill...\n")

    # ⭐ 使用增强的 prompt 构建函数
    prompt = build_enhanced_fix_prompt(
        error_msg=return_msg,
        test_case=testCase,
        workspace=workspace,
        test_intent=test_intent,
        yaml_content=yaml_content,
        spec_content=spec_content,
        task_content=task_content,
    )
    prompt = escape_all_special_chars(prompt)

    print("========================")
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)  # 只打印前500字符
    # 处理转义字符
    try:
        async for message in query(
            prompt=prompt,
            options=options
        ):
            # 在每次收到消息时检查是否被取消
            #if task_id and task_cancellation_manager.is_cancelled(task_id):
                #print(f"⚠️ 任务 {task_id} 已被取消，中断 conftest 生成")
                # 抛出 CancelledError 来中断生成器
                #raise asyncio.CancelledError(f"任务 {task_id} 已被取消")

            # 流式返回对象
            # 不再打印原始消息（避免淹没终端输出）
            # 消息已通过message_logger记录到文件
            message_logger.append_message(message)
            yield message

    except asyncio.CancelledError:
        print(f"⚠️ Conftest 生成任务 {task_id} 已被取消")
        # 重新抛出取消异常，让调用者处理
        raise
    except Exception as e:
        if count < max_count:
            count = count +1
            print(f"❌ 发生错误: {e}")
            print("重新触发 修复Skill...\n")

            # ⭐ 重试时也使用增强的 prompt
            prompt = build_enhanced_fix_prompt(
                error_msg="当前工作区result.json中记录的运行错误，针对其中的ERROR和FAIL进行修复",
                test_case=testCase,
                workspace=workspace,
                test_intent=test_intent,
                yaml_content=yaml_content,
                spec_content=spec_content,
                task_content=task_content,
            )
            prompt = escape_all_special_chars(prompt)

            print("========================")
            print(prompt[:500] + "..." if len(prompt) > 500 else prompt)  # 只打印前500字符
            try:
                async for message in query(
                    prompt=prompt,
                    options=options
                ):
                    # 在每次收到消息时检查是否被取消
                    #if task_id and task_cancellation_manager.is_cancelled(task_id):
                        #print(f"⚠️ 任务 {task_id} 已被取消，中断 conftest 生成")
                        # 抛出 CancelledError 来中断生成器
                        #raise asyncio.CancelledError(f"任务 {task_id} 已被取消")

                    # 流式返回对象
                    # 不再打印原始消息（避免淹没终端输出）
                    # 消息已通过message_logger记录到文件
                    message_logger.append_message(message)
                    yield message
            except Exception as e:
                print(f"❌ 发生错误: {e}")
        else:
            print(f"❌ 发生错误: {e}")
            raise