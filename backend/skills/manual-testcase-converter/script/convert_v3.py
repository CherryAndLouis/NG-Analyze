#!/usr/bin/env python3
"""
手工测试用例转换器 - 最终版
输出格式与 main_testcase.py 的输出格式完全一致

testCase.json 标准格式（3个顶层字段，无metadata）:
{
  "module_name": "模块名",
  "test_background": {
    "topology": {"type": "...", "devices": [...]},
    "interface_connectivity": [],
    "base_config": {}
  },
  "test_cases": [
    {
      "id": "TC001",
      "description": "描述",
      "from_input": "来源",
      "L6_name": [],
      "preconditions": "前置条件",
      "steps": [
        {"action": "操作", "expected": "预期"}
      ],
      "test_background": {}
    }
  ]
}

AI_FingerPrint_UUID: 20260417-Ci4tDtCp
"""

import json
import os
import sys
import re
import argparse
from typing import Dict, List, Optional
from datetime import datetime

# 导入 chat_fun（LLM API 调用）和 search_code（cmd_ke 搜索）
_PLUGIN_BASE = os.path.join(os.path.expanduser("~"),
    ".claude/plugins/marketplaces/comware-test-marketplace/plugins/webide-plugin/skills")
_TESTCASE_AUTO_GEN_SCRIPT = os.path.join(_PLUGIN_BASE, "testcase-auto-gen/script")
_TEST_SCRIPT_GEN_SCRIPT = os.path.join(_PLUGIN_BASE, "test-script-generate/script")

sys.path.insert(0, _TESTCASE_AUTO_GEN_SCRIPT)
sys.path.insert(0, _TEST_SCRIPT_GEN_SCRIPT)

try:
    from chat_fun import chat_fun
    from data_search_h3c_example import search_code
    _AI_AVAILABLE = True
except ImportError as e:
    print(f"警告: 无法导入AI依赖: {e}")
    _AI_AVAILABLE = False


# ===================================================================
# 参考文档解析器
# ===================================================================

class ReferenceDocParser:
    """参考文档解析器"""

    def parse_cmd_docs(self, cmd_docs_path: str) -> Dict:
        if not os.path.exists(cmd_docs_path):
            return {}

        with open(cmd_docs_path, 'r', encoding='utf-8') as f:
            content = f.read()

        cmd_info = {
            "commands": [],
            "config_commands": [],
            "display_commands": [],
        }

        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # display/show开头的查看命令
            if re.match(r'^(display\s+|show\s+)', line, re.IGNORECASE):
                cmd_info["display_commands"].append(line)

            # [视图] 开头的配置命令
            view_match = re.match(r'^\[.+\]\s+(.+)$', line)
            if view_match:
                cmd_info["config_commands"].append(view_match.group(1).strip())
                cmd_info["commands"].append(view_match.group(1).strip())
                continue

            # 配置关键字开头的命令
            config_keywords = [
                r'^(ip\s+pool)', r'^(ipv6\s+pool)', r'^(lock)\s*$', r'^(undo\s+lock)',
                r'^(network\s+)', r'^(forbidden\s+)', r'^(remote-server\s+)',
                r'^(cut\s+access-user)', r'^(ip-pool\s+)', r'^(ipv6-pool\s+)',
                r'^(ip\s+pool-group)', r'^(dhcp\s+server\s+timeout)', r'^(deadtime\s+)',
            ]
            for kw in config_keywords:
                if re.match(kw, line, re.IGNORECASE):
                    cmd_info["config_commands"].append(line)
                    cmd_info["commands"].append(line)
                    break

        return cmd_info

    def parse_module_docs(self, module_docs_path: str) -> Dict:
        if not os.path.exists(module_docs_path):
            return {}

        # 支持目录：读取目录下所有文件内容合并
        is_dir = os.path.isdir(module_docs_path)
        if is_dir:
            contents = []
            for fname in sorted(os.listdir(module_docs_path)):
                fpath = os.path.join(module_docs_path, fname)
                if os.path.isfile(fpath):
                    try:
                        with open(fpath, 'r', encoding='utf-8') as f:
                            contents.append(f"# {fname}\n{f.read()}")
                    except Exception:
                        continue
            content = "\n\n".join(contents)
        else:
            with open(module_docs_path, 'r', encoding='utf-8') as f:
                content = f.read()

        module_info = {"module_name": "", "description": ""}

        # 目录场景优先用目录名作为模块名，文件场景从内容提取标题
        if is_dir:
            module_info["module_name"] = os.path.basename(os.path.normpath(module_docs_path))
        else:
            title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            if title_match:
                module_info["module_name"] = title_match.group(1).strip()

        module_info["description"] = content

        return module_info


# ===================================================================
# 手工测试用例解析器
# ===================================================================

class ManualTestCaseParser:
    """解析手工测试用例txt文件"""

    def __init__(self):
        self.test_cases = []
        self.test_background = {}

    def parse_txt_file(self, file_path: str) -> List[Dict]:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return self.parse_content(content)

    def parse_content(self, content: str) -> List[Dict]:
        test_cases = []

        case_pattern = r'test_case\s+(\d+):\s*\n(.*?)(?=test_case\s+\d+:|$)'
        matches = re.findall(case_pattern, content, re.DOTALL)

        for case_num, case_content in matches:
            tc = self._parse_single_case(case_num, case_content)
            if tc:
                test_cases.append(tc)

        # 从第一个用例提取 test_background（与 main_testcase.py 逻辑一致）
        if test_cases:
            self.test_background = self._extract_test_background(test_cases[0])

        self.test_cases = test_cases
        return test_cases

    def _parse_single_case(self, case_num: str, case_content: str) -> Optional[Dict]:
        # 生成默认 id
        tc_id = f"TC_{case_num.zfill(3)}"

        # 提取测试背景 → 映射为 preconditions 和 test_background
        preconditions = ""
        precond_match = re.search(r'测试背景[：:]\s*\n(.*?)(?=测试标题|测试步骤|$)', case_content, re.DOTALL)
        if precond_match:
            preconditions = precond_match.group(1).strip()

        # 提取测试标题 → 映射为 description
        title = ""
        title_match = re.search(r'测试标题[：:]\s*\n(.*?)(?=测试步骤|$)', case_content, re.DOTALL)
        if title_match:
            title = title_match.group(1).strip()

        # description（与 main_testcase.py 一致：优先 title，否则默认值）
        description = title or f"测试用例 {case_num}"

        # from_input（与 main_testcase.py 一致：默认取 description）
        from_input_parts = []
        if title:
            from_input_parts.append(title)

        # 提取测试步骤 → 映射为 steps（注意：字段名是 steps）
        steps = []
        steps_match = re.search(r'测试步骤[：:]\s*\n(.*?)(?=test_case\s+\d+:|$)', case_content, re.DOTALL)
        if steps_match:
            steps_text = steps_match.group(1).strip()
            steps = self._parse_steps(steps_text)
            # 从步骤中提取 display 命令补充 from_input
            for step in steps:
                action = step.get("action", "")
                display_match = re.search(r'(display\s+\S+)', action, re.IGNORECASE)
                if display_match:
                    from_input_parts.append(display_match.group(0))

        # 构建与 main_testcase.py 输出格式完全一致的字典
        test_case = {
            "id": tc_id,
            "description": description,
            "from_input": " ".join(from_input_parts) if from_input_parts else description,
            "L6_name": [],
            "preconditions": preconditions,
            "steps": steps,
            "test_background": self._extract_case_test_background(preconditions)
        }

        return test_case

    def _parse_steps(self, steps_text: str) -> List[Dict]:
        """解析步骤，输出格式与 main_testcase.py 一致：只有 action + expected"""
        steps = []
        step_pattern = r'(\d+)\.[\s]*(.*?)(?=\n\d+\.|$)'
        matches = re.findall(step_pattern, steps_text, re.DOTALL)

        for step_num, step_content in matches:
            action = step_content.strip()
            expected = ""

            # 尝试从步骤中提取预期结果
            expected_patterns = [
                r'查看(.*?)(?:应该|为|显示)(.*?)(?:，|$)',
                r'验证(.*?)(?:应该|为|显示)(.*?)(?:，|$)',
                r'预期(.*?)(?:应该|为|显示)(.*?)(?:，|$)',
            ]
            for pattern in expected_patterns:
                m = re.search(pattern, step_content)
                if m:
                    expected = m.group(0).strip()
                    break

            # 与 main_testcase.py 输出格式一致：只有 action 和 expected
            steps.append({
                "action": action,
                "expected": expected
            })

        return steps

    def _extract_case_test_background(self, precondition: str) -> Dict:
        """从前置条件提取用例级 test_background"""
        if not precondition:
            return {}

        topology = {}
        if "双server组网" in precondition or "双server" in precondition:
            topology["type"] = "relay双server组网"
        elif "单臂路由" in precondition:
            topology["type"] = "单臂路由"
        elif "双臂路由" in precondition:
            topology["type"] = "双臂路由"
        else:
            topology["type"] = "自定义拓扑"

        devices = list(set(re.findall(r'(DUT\d+)', precondition)))
        topology["devices"] = devices

        base_config = {}
        if "ipoe" in precondition.lower():
            base_config["protocols"] = ["IPoE"]
        if "dhcp" in precondition.lower():
            if "protocols" not in base_config:
                base_config["protocols"] = []
            base_config["protocols"].append("DHCP")
        if "relay" in precondition.lower():
            base_config["features"] = ["DHCP Relay"]
        if "server" in precondition.lower():
            if "features" not in base_config:
                base_config["features"] = []
            base_config["features"].append("DHCP Server")
        if precondition:
            base_config["description"] = precondition

        return {
            "topology": topology,
            "interface_connectivity": [],
            "base_config": base_config
        }

    def _extract_test_background(self, first_case: Dict) -> Dict:
        """从第一个用例提取模块级 test_background（与 main_testcase.py 逻辑一致）"""
        return first_case.get("test_background", {
            "topology": {"type": "未指定", "devices": []},
            "interface_connectivity": [],
            "base_config": {}
        })


# ===================================================================
# Markdown 生成
# ===================================================================

def generate_markdown(module_name: str, test_cases: List[Dict], test_background: Dict) -> str:
    """生成 testCase.md（与 main_testcase.py 格式一致）"""
    md = f"# {module_name} 测试用例\n\n"
    md += f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    # 测试背景
    topology = test_background.get("topology", {})
    if topology:
        md += "## 测试背景\n\n"
        md += f"**拓扑类型**: {topology.get('type', '未指定')}\n\n"
        devices = topology.get("devices", [])
        if devices:
            md += f"**设备列表**: {', '.join(devices)}\n\n"

    # 测试用例
    md += "## 测试用例\n\n"
    for idx, tc in enumerate(test_cases, 1):
        md += f"### 测试用例 {idx}: {tc.get('description', 'N/A')}\n\n"
        md += f"**ID**: {tc.get('id', 'N/A')}\n\n"

        if tc.get("preconditions"):
            md += f"**前置条件**: {tc['preconditions']}\n\n"

        if tc.get("steps"):
            md += "#### 测试步骤\n\n"
            for si, step in enumerate(tc["steps"], 1):
                md += f"{si}. {step['action']}\n"
                if step.get("expected"):
                    md += f"   - 预期: {step['expected']}\n"
            md += "\n"

        md += "---\n\n"

    return md


# ===================================================================
# 自由文本检测与处理
# ===================================================================

def is_structured_testcase_content(content: str) -> bool:
    """判断内容是否为结构化手工测试用例格式（包含 test_case N: 标记）"""
    return bool(re.search(r'test_case\s+\d+:', content))


def _extract_keywords(text: str) -> List[str]:
    """从输入文本中提取用于 cmd_ke 搜索的关键词"""
    # 提取英文关键词（命令、协议名等）
    en_words = re.findall(r'[a-zA-Z][\w\-]+', text)
    # 去重并过滤短词
    seen = set()
    keywords = []
    for w in en_words:
        w_lower = w.lower()
        if w_lower not in seen and len(w) > 2:
            seen.add(w_lower)
            keywords.append(w)
    # 最多取前5个关键词
    return keywords[:5]


def _search_cmd_reference(keywords: List[str]) -> str:
    """搜索 cmd_ke 获取命令行参考资料"""
    if not _AI_AVAILABLE:
        return ""

    all_results = []
    for kw in keywords:
        try:
            results = search_code(kw, "cmd_ke")
            if results and isinstance(results, list):
                all_results.extend(results)
        except Exception as e:
            print(f"  搜索 cmd_ke 关键词 '{kw}' 失败: {e}")
            continue

    if not all_results:
        return ""

    # 去重（按 cmd 字段），兼容 dict 和其他格式
    seen_cmds = set()
    unique = []
    for r in all_results:
        if not isinstance(r, dict):
            continue
        cmd = r.get("cmd", "")
        if cmd and cmd not in seen_cmds:
            seen_cmds.add(cmd)
            unique.append(r)

    # 格式化为参考文本
    ref_lines = []
    for r in unique[:10]:  # 最多10条
        ref_lines.append(f"- [{r.get('title_2', '')}] {r.get('cmd', '')}: {r.get('content', '')[:200]}")

    return "\n".join(ref_lines)


def _build_prompt(module_name: str, input_text: str, cmd_reference: str) -> str:
    """构建用于生成测试用例的 prompt"""
    cmd_ref_section = ""
    if cmd_reference:
        cmd_ref_section = f"""
【命令行参考资料 - 仅供了解正确的命令语法】
以下是从命令行知识库中检索到的相关命令，用于确保测试步骤中的命令准确：
{cmd_reference}

注意：上述命令仅用于参考正确的命令语法和参数，不要直接照搬。
"""

    prompt = f"""作为一位有丰富网络知识和测试经验的新华三集团网络设备测试架构师，
请针对以下功能描述设计测试用例。

【功能模块】
{module_name}

【功能描述】 - 这是生成测试用例的唯一来源
{input_text}
{cmd_ref_section}
【测试点设计原则】
1. 主测设备为H3C的交换机设备，一个测试点可以有多个主测设备
2. 测试点中涉及的功能要尽量在H3C交换机设备上进行验证
3. 只分析功能描述中的内容，根据每一句话设计测试用例
4. 不确定或不相关的内容不生成测试点

【输出格式要求】
请严格按照以下JSON格式输出测试用例，不要输出其他任何内容：

```json
{{
  "test_cases": [
    {{
      "id": "TC001",
      "description": "测试用例描述",
      "from_input": "来源功能描述原文",
      "L6_name": [],
      "test_background": {{
        "topology": {{
          "type": "拓扑类型",
          "devices": ["DUT1", "DUT2"]
        }},
        "interface_connectivity": [],
        "base_config": {{}}
      }},
      "preconditions": "前置条件描述",
      "steps": [
        {{
          "action": "执行的操作（包含具体命令）",
          "expected": "预期结果"
        }}
      ]
    }}
  ]
}}
```

每个测试用例必须包含详细的 preconditions 和 steps，steps 中的 action 要包含具体的配置命令。
"""
    return prompt


def _parse_llm_response(response: str) -> Optional[List[Dict]]:
    """从 LLM 响应中解析 test_cases 数组"""
    if not response:
        return None

    # 尝试提取 JSON
    json_match = re.search(r'\{[\s\S]*\}', response)
    if not json_match:
        return None

    try:
        parsed = json.loads(json_match.group(0))
        if "test_cases" in parsed and isinstance(parsed["test_cases"], list):
            return parsed["test_cases"]
    except json.JSONDecodeError:
        pass

    # 尝试从 markdown 代码块中提取
    code_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
    if code_match:
        try:
            parsed = json.loads(code_match.group(1))
            if "test_cases" in parsed and isinstance(parsed["test_cases"], list):
                return parsed["test_cases"]
        except json.JSONDecodeError:
            pass

    return None


def handle_freeform_text(input_text: str, workspace: str, module_name: str) -> bool:
    """
    处理自由文本输入：搜索 cmd_ke 命令参考，调用 LLM 生成测试用例。
    返回 True 表示成功，False 表示失败。
    """
    if not _AI_AVAILABLE:
        print("错误: AI 依赖不可用（chat_fun 或 search_code 导入失败）")
        return False

    # 确定 module_name
    if not module_name:
        module_name = input_text[:30].strip().replace(' ', '_')
        module_name = re.sub(r'[\\/:*?"<>|]', '_', module_name)

    print(f"检测到自由文本输入，开始AI生成测试用例...")
    print(f"  模块名: {module_name}")

    # 步骤1：搜索 cmd_ke 获取命令参考
    print(f"  步骤1: 搜索命令行参考资料...")
    keywords = _extract_keywords(input_text)
    cmd_reference = ""
    if keywords:
        print(f"    搜索关键词: {keywords}")
        cmd_reference = _search_cmd_reference(keywords)
        if cmd_reference:
            print(f"    找到命令参考: {len(cmd_reference.split(chr(10)))} 条")
        else:
            print(f"    未找到相关命令参考")

    # 步骤2：调用 LLM 生成测试用例
    print(f"  步骤2: 调用AI生成测试用例...")
    prompt = _build_prompt(module_name, input_text, cmd_reference)

    test_cases = None
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        print(f"    第 {attempt} 次尝试...")
        try:
            response = chat_fun(prompt)
            test_cases = _parse_llm_response(response)
            if test_cases:
                print(f"    第 {attempt} 次成功，生成 {len(test_cases)} 个测试用例")
                break
            else:
                print(f"    第 {attempt} 次 JSON 解析失败，重试...")
        except Exception as e:
            print(f"    第 {attempt} 次 LLM 调用失败: {e}")

    if not test_cases:
        print("错误: AI 生成测试用例失败（3次尝试均未成功）")
        return False

    # 步骤3：提取 test_background 并组装输出
    module_test_background = {}
    if test_cases:
        module_test_background = test_cases[0].get("test_background", {})
        # 移除每个用例中的 test_background（与 main_testcase.py 一致，只保留模块级）
        for tc in test_cases:
            tc.pop("test_background", None)

    output_dir = os.path.join(workspace, module_name)
    os.makedirs(output_dir, exist_ok=True)

    # 步骤4：写入 testCase.json
    json_output = {
        "module_name": module_name,
        "test_background": module_test_background,
        "test_cases": test_cases
    }

    json_file = os.path.join(output_dir, "testCase.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(json_output, f, ensure_ascii=False, indent=2)
    print(f"  已生成: {json_file}")

    # 步骤5：写入 testCase.md
    md_content = generate_markdown(module_name, test_cases, module_test_background)
    md_file = os.path.join(output_dir, "testCase.md")
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"  已生成: {md_file}")

    print(f"自由文本处理完成! 输出目录: {output_dir}")
    return True


# ===================================================================
# 主函数
# ===================================================================

def main():
    parser = argparse.ArgumentParser(description='手工测试用例转换器')
    parser.add_argument('--manual_cases', type=str, help='手工用例文件路径')
    parser.add_argument('--manual_folder', type=str, help='手工用例文件夹路径')
    parser.add_argument('--input_text', type=str, default='', help='自由文本功能描述（直接输入文本）')
    parser.add_argument('--cmd_docs', type=str, help='命令行参考文档路径')
    parser.add_argument('--module_docs', type=str, help='模块参考文档路径')
    parser.add_argument('--workspace', type=str, default='./output', help='输出目录')
    parser.add_argument('--module_name', type=str, default='', help='模块名称')
    args = parser.parse_args()

    os.makedirs(args.workspace, exist_ok=True)

    # 收集待处理文件
    files = []
    if args.manual_cases:
        files.append(args.manual_cases)
    elif args.manual_folder:
        for f in os.listdir(args.manual_folder):
            if f.endswith('.txt'):
                files.append(os.path.join(args.manual_folder, f))

    # 自由文本模式：直接通过 --input_text 传入
    if not files and args.input_text:
        success = handle_freeform_text(
            input_text=args.input_text,
            workspace=args.workspace,
            module_name=args.module_name
        )
        sys.exit(0 if success else 1)

    if not files:
        print("错误: 请指定 --manual_cases、--manual_folder 或 --input_text")
        sys.exit(1)

    # 解析参考文档
    ref_parser = ReferenceDocParser()
    module_info = {}
    if args.module_docs:
        module_info = ref_parser.parse_module_docs(args.module_docs)
        print(f"模块参考: {module_info.get('module_name', 'N/A')}")

    for manual_file in files:
        print(f"\n处理: {manual_file}")

        # 读取文件内容
        with open(manual_file, 'r', encoding='utf-8') as f:
            file_content = f.read()

        # 检测是否为结构化格式或自由文本
        if not is_structured_testcase_content(file_content):
            print(f"  文件不包含结构化 test_case N: 标记，视为自由文本输入")
            success = handle_freeform_text(
                input_text=file_content,
                workspace=args.workspace,
                module_name=args.module_name or os.path.splitext(os.path.basename(manual_file))[0]
            )
            if not success:
                print(f"  警告: 自由文本处理失败")
            continue

        # 结构化格式：使用现有解析器
        case_parser = ManualTestCaseParser()
        test_cases = case_parser.parse_content(file_content)

        if not test_cases:
            print(f"  警告: 未找到测试用例")
            continue

        print(f"  解析到 {len(test_cases)} 个测试用例")

        # 确定模块名
        module_name = args.module_name
        if not module_name and module_info.get("module_name"):
            module_name = module_info["module_name"]
        if not module_name:
            module_name = os.path.splitext(os.path.basename(manual_file))[0]

        # 保存（与 main_testcase.py 输出格式一致：只有3个顶层字段）
        output_dir = os.path.join(args.workspace, module_name)
        os.makedirs(output_dir, exist_ok=True)

        # 移除每个用例中的 test_background（与 main_testcase.py 一致，只保留模块级）
        for tc in test_cases:
            tc.pop("test_background", None)

        # testCase.json — 只有 module_name / test_background / test_cases
        json_output = {
            "module_name": module_name,
            "test_background": case_parser.test_background,
            "test_cases": test_cases
        }

        json_file = os.path.join(output_dir, "testCase.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_output, f, ensure_ascii=False, indent=2)
        print(f"  已生成: {json_file}")

        # testCase.md
        md_content = generate_markdown(module_name, test_cases, case_parser.test_background)
        md_file = os.path.join(output_dir, "testCase.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
        print(f"  已生成: {md_file}")

    print(f"\n转换完成! 输出目录: {args.workspace}")


if __name__ == "__main__":
    main()
