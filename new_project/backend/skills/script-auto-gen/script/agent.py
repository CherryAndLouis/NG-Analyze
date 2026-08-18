"""Entry point for research agent using AgentDefinition for subagents.
AI_FingerPrint_UUID: 20260402-T6yP6aqS
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AgentDefinition, HookMatcher

from utils.subagent_tracker import SubagentTracker
from utils.transcript import setup_session, TranscriptWriter
from utils.message_handler import process_assistant_message
from utils.workspace import iter_chapter_workspaces

# Load environment variables
load_dotenv()

# Paths to prompt files
PROMPTS_DIR = Path(__file__).parent / "prompts"


def load_prompt(filename: str) -> str:
    """Load a prompt from the prompts directory."""
    prompt_path = PROMPTS_DIR / filename
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read().strip()


async def chat():
    """Start interactive chat with the research agent."""
    api_key = os.getenv("ANTHROPIC_API_KEY", None)
    api_url = os.getenv("ANTHROPIC_BASE_URL", None)
    fun_dir = os.getenv("FUN_DES_PATH")
    # 确认模型API_Key和url存在
    if not api_key:
        print("\nError: ANTHROPIC_API_KEY not found.")
        print("在当前目录下的.env file中设置key")
        return
    if not api_url:
        print("\nError: ANTHROPIC_BASE_URL not found.")
        print("在当前目录下的.env file中设置URL")
        return
    
    # Setup session directory and 
    # 创建会话目录和副本目录
    transcript_file, session_dir = setup_session()

    # 设置每个输入模块单元的工作区
    workspace_dir = session_dir / "workspace"
    workspace_dir.mkdir(parents=True, exist_ok=True)

    for sub in ["model", "origin", "catalog", "testcases"]:
        (workspace_dir / sub).mkdir(parents=True, exist_ok=True)
    
    # Create transcript writer
    transcript = TranscriptWriter(transcript_file)

    # Load prompts
    lead_agent_prompt = load_prompt("lead_agent.md")
    researcher_prompt = load_prompt("modeler.md")
    binder_prompt = load_prompt("binder.md")
    testdesigner_prompt = load_prompt("testdesigner.md")
    report_writer_prompt = load_prompt("report_writer.md")

    # Initialize subagent tracker with transcript writer and session directory
    tracker = SubagentTracker(transcript_writer=transcript, session_dir=session_dir)

    # 获取每单个功能的工作区
    workspace_iter = iter_chapter_workspaces(fun_dir)

    module_index, workspace, module_name, module_content = next(workspace_iter)
    # Define specialized subagents
    agents = {
        "modeler": AgentDefinition(
            description=(
                f"当需要进行抽象建模时,使用该agent。"
                f"modeler通过使用tlv+形式化方式建立抽象模型,并产出.tla文件"
                "适用于复杂的建模任务,需要深度思考和交叉验证。"
            ),
            tools=["Read", "Write"],
            prompt=researcher_prompt
        ),
        "binder": AgentDefinition(
            description=(
                f"在modeler完成建模工作后使用此agent来生成'绑定目录'。binder从files/model/ 读取抽象建模,从input/ 中提取原始需求信息, 通过WebSearch搜索https://press.h3c.com/Pages/H3C.Press/MaterialExpo.aspx 获取原始需求涉及的厂商命令。将命令目录文件、观测目录、模型↔实现映射三个yaml文件,保存到files/catalog/。在testDesigner进行测试用例设计前,使用此agent以补全模型缺失的具体命令使用信息"
            ),
            tools=["WebSearch","Glob", "Read", "Bash", "Write"],
            prompt=binder_prompt
        ),
        "testdesigner": AgentDefinition(
            description=(
                f"当需要创建正式测试用例集时使用此agent。从files/catalog/读取绑定目录,从files/model/ 读取测试业务模型,然后使用根据模型中的逻辑和对应的绑定目录,设计一批覆盖面广、业务测试深、执行性好的测试用例。适用于创建精准的测试用例结构化文档。不进行网络搜索——仅读取现有的研究笔记并创建test_cases.yaml文件保存到files/testcases/中。"
            ),
            tools=["Skill", "Write", "Glob", "Read", "Bash"],
            prompt=testdesigner_prompt
        ),
        "Verifier": AgentDefinition(
            description=(
                f"当需要对文件进行一致性与可执行性静态校验,使用此agent。从files/catalog/读取绑定目录,从files/model/ 读取抽象模型,然后使用根据模型中的逻辑和对应的绑定目录,设计一批覆盖面广、业务测试深、执行性好的测试用例。适用于创建精准的测试用例结构化文档。不进行网络搜索——仅读取现有的研究笔记并创建yaml文件。"
            ),
            tools=["Skill", "Write", "Glob", "Read", "Bash"],
            prompt=report_writer_prompt
        )
    }

    # Set up hooks for tracking
    hooks = {
        'PreToolUse': [
            HookMatcher(
                matcher=None,  # Match all tools
                hooks=[tracker.pre_tool_use_hook]
            )
        ],
        'PostToolUse': [
            HookMatcher(
                matcher=None,  # Match all tools
                hooks=[tracker.post_tool_use_hook]
            )
        ]
    }

    options = ClaudeAgentOptions(
        env={
            "ANTHROPIC_API_KEY": api_key,
            # base 的变量名取决于 Claude Code/你网关约定
            "ANTHROPIC_BASE_URL": api_url,
        },
        permission_mode="bypassPermissions",
        setting_sources=["project"],  # Load skills from project .claude directory
        system_prompt=lead_agent_prompt,
        allowed_tools=["Task"],
        agents=agents,
        hooks=hooks
    )

    print("\n" + "=" * 50)
    print("  Model Agent")
    print("=" * 50)
    print("\nResearch any topic and get a comprehensive PDF")
    print("report with data visualizations.")
    print("\nType 'exit' to quit.\n")

    try:
        async with ClaudeSDKClient(options=options) as client:
            while True:
                # Get input
                try:
                    user_input = input("\nYou: ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                
                if not user_input or user_input.lower() in ["exit", "quit", "q"]:
                    break
                
                # Write user input to transcript (file only, not console)
                transcript.write_to_file(f"\nYou: {user_input}\n")

                # Send to agent
                await client.query(prompt=user_input)

                transcript.write("\nAgent: ", end="")

                init_seen = False # 控制打印Claude Agent获取cmds和skills信息
                # Stream and process response
                async for msg in client.receive_response():
                    msg_type = type(msg).__name__
                    # Claude Agent SDK 获取skills信息
                    if msg_type == "SystemMessage":
                        data = getattr(msg, "data", None) or {}
                        # 有些实现字段叫 content/meta，这里做兼容
                        if not data and hasattr(msg, "meta"):
                            data = getattr(msg, "meta") or {}

                        # 只在 init 阶段打印一次
                        if not init_seen:
                            # 如果 SDK 有 event/type 字段可进一步判断 init
                            event = data.get("event") or data.get("type") or ""
                            # 不强依赖 event 名称：只要包含 skills 就打印
                            if "skills" in data:
                                print(f"\n[init] cwd={data.get('cwd')}")
                                print(f"[init] skills={data.get('skills')}\n")
                                init_seen = True

                        # SystemMessage 不需要走 assistant message handler，继续
                        continue
                    
                    if type(msg).__name__ == 'AssistantMessage':
                        process_assistant_message(msg, tracker, transcript)

                transcript.write("\n")
    finally:
        transcript.write("\n\nGoodbye!\n")
        transcript.close()
        tracker.close()
        print(f"\nSession logs saved to: {session_dir}")
        print(f"  - Transcript: {transcript_file}")
        print(f"  - Tool calls: {session_dir / 'tool_calls.jsonl'}")

if __name__ == "__main__":
    asyncio.run(chat())