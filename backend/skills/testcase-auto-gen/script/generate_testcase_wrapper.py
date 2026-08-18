#!/usr/bin/env python3
"""
测试用例生成包装函数（回退到方案3/5之前）

这是一个临时的简单包装，用于回退方案3/5后提供基本的生成功能。



AI_FingerPrint_UUID: 20260514-6TnyfeKC
"""

import os
import json
import asyncio
from typing import Optional


async def stream_generate_testcase_response(
    test_point: str,
    workspace: str = "",
    task_id: Optional[str] = None
):
    """
    生成测试用例的异步接口（回退版本）

    Args:
        test_point: 测试点（gen_testCase() 的返回值，AI 响应字符串）
        workspace: 工作目录
        task_id: 任务ID

    Yields:
        消息对象
    """
    # 模拟消息对象
    class MockMessage:
        def __init__(self, content: str, error: bool = False):
            self.content = content
            self.error = error

    # 从 AI 响应中提取 JSON
    def extract_json_from_text(text: str) -> Optional[dict]:
        import re

        # 预处理：移除 JavaScript 风格的注释（单行 // 和多行 /* */）
        # LLM 可能输出带注释的 JSON，标准 JSON 不支持注释
        def remove_json_comments(text: str) -> str:
            # 移除单行注释 // ...
            text = re.sub(r'//.*?(?=\n|$)', '', text)
            # 移除多行注释 /* ... */
            text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
            # 移除行尾的空白
            text = re.sub(r'\n\s*\n', '\n', text)
            return text

        clean_text = remove_json_comments(text)

        # 方法1: 直接解析整个文本为JSON
        try:
            return json.loads(clean_text)
        except json.JSONDecodeError:
            pass

        # 方法2: 提取markdown代码块 ```json ... ```
        pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(pattern, text, re.DOTALL)
        if matches:
            try:
                clean_match = remove_json_comments(matches[0])
                return json.loads(clean_match)
            except:
                pass

        # 方法3: 提取普通代码块 ``` ... ```
        pattern = r'```\s*(.*?)\s*```'
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            if not match.strip().startswith('json'):
                try:
                    clean_match = remove_json_comments(match)
                    return json.loads(clean_match)
                except:
                    continue

        # 方法4: 智能提取第一个完整JSON对象（处理JSON+额外文本的情况）
        # 找到第一个 '{' 和匹配的最后一个 '}'
        first_brace = clean_text.find('{')
        if first_brace != -1:
            # 从第一个 '{' 开始，向后找匹配的 '}'
            brace_count = 0
            for i in range(first_brace, len(clean_text)):
                if clean_text[i] == '{':
                    brace_count += 1
                elif clean_text[i] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        # 找到匹配的 '}'
                        json_str = clean_text[first_brace:i+1]
                        try:
                            parsed_json = json.loads(json_str)
                            # 验证这是一个有效的测试用例JSON
                            if 'test_cases' in parsed_json or 'module_name' in parsed_json:
                                return parsed_json
                        except json.JSONDecodeError:
                            pass
                        break

        return None

    # 提取 JSON
    test_case_json = extract_json_from_text(test_point)

    if test_case_json:
        # ===== 新增：生成 expected_textfsm (2026-05-19) =====
        generate_expected_textfsm_for_testcases(test_case_json)
        # 统计生成的 display_checks 数量（step 级别）
        total_display_checks = 0
        test_cases = test_case_json.get("test_cases", [])
        for tc in test_cases:
            steps = tc.get("steps", [])
            for step in steps:
                if "expected_textfsm" in step:
                    total_display_checks += len(step["expected_textfsm"].get("display_checks", []))
        if total_display_checks > 0:
            yield MockMessage(f"✅ 已生成 {total_display_checks} 个 expected_textfsm display_checks")
        # =================================================

        # 保存 testCase.json
        json_path = os.path.join(workspace, "testCase.json")
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(test_case_json, f, ensure_ascii=False, indent=2)
            yield MockMessage("✅ 已生成 testCase.json")
        except Exception as e:
            yield MockMessage(f"❌ 保存 testCase.json 失败: {e}", error=True)

        # 生成 testCase.md
        md_path = os.path.join(workspace, "testCase.md")
        try:
            # 简单的 Markdown 生成
            md_content = f"# {test_case_json.get('module_name', '测试模块')}\n\n"
            md_content += "## 测试用例列表\n\n"

            test_cases = test_case_json.get('test_cases', [])
            for idx, tc in enumerate(test_cases, 1):
                md_content += f"### {idx}. {tc.get('id', f'TC{idx:03d}')} - {tc.get('description', '')}\n\n"

            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(md_content)
            yield MockMessage("✅ 已生成 testCase.md")
        except Exception as e:
            yield MockMessage(f"❌ 生成 testCase.md 失败: {e}", error=True)
    else:
        yield MockMessage("⚠️  无法从响应中提取 JSON", error=True)


# ===== expected_textfsm 生成逻辑 (2026-05-19) =====

def extract_display_commands(expected_text: str) -> list:
    """
    从 expected 文本中提取 display 命令

    支持的格式：
    - display xxx
    - display xxx xxx
    - display xxx | include xxx
    - display xxx | filter xxx

    不提取：
    - 不以 display 开头的命令
    - 注释中的 display 命令

    Args:
        expected_text: expected 字段的文本内容

    Returns:
        提取的 display 命令列表（去重）
    """
    import re

    # 输入验证
    if not expected_text or not isinstance(expected_text, str):
        return []

    expected_text = expected_text.strip()
    if not expected_text:
        return []

    commands = []

    # 提取 display 命令（支持管道符）
    # 模式：display + 参数 + (可选的管道符操作)
    pattern = r'display\s+(?:[^\n\r|\|]+(?:\|\s*(?:include|exclude|filter|begin|match)\s+[^\n\r]+)*)+?'
    matches = re.findall(pattern, expected_text, re.IGNORECASE)

    # 清理每个命令
    for cmd in matches:
        cmd = _sanitize_command(cmd)

        # 验证：必须是 display 开头
        if cmd and cmd.lower().startswith('display '):
            commands.append(cmd)

    # 去重（保持顺序）
    return list(dict.fromkeys(commands))


def _sanitize_command(cmd: str) -> str:
    """
    清理命令

    Args:
        cmd: 原始命令

    Returns:
        清理后的命令
    """
    import re

    cmd = cmd.strip()

    # 移除编号前缀
    cmd = re.sub(r'^\s*\d+\.\s*', '', cmd)

    # 移除中文描述（"期望：..."）
    cmd = re.sub(r'\s*期望.*$', '', cmd, flags=re.MULTILINE)

    # 移除注释（# 或 ；）
    cmd = re.sub(r'\s*(#|；|;).*$', '', cmd)

    # 移除行尾的空白字符
    cmd = cmd.strip()

    # 移除多余的空格（单空格分隔）
    cmd = re.sub(r'\s+', ' ', cmd)

    return cmd


def extract_info_from_command(cmd: str) -> dict:
    """
    从命令本身提取信息

    提取内容：
    - IP 地址 → DESTINATION 或 NEXTHOP
    - 接口 → INTERFACE
    - 协议/进程号 → PROTO 或 PROCESS

    Args:
        cmd: display 命令

    Returns:
        提取的信息字典
    """
    import re

    info = {}

    # 提取 IPv4 地址
    ipv4_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?\b'
    ips = re.findall(ipv4_pattern, cmd)
    if ips:
        if 'routing-table' in cmd or 'fib' in cmd:
            info['DESTINATION'] = ips[0]
            if len(ips) > 1:
                info['NEXTHOP'] = ips[1]
        else:
            info['IP'] = ips[0]

    # 提取 IPv6 地址
    ipv6_pattern = r'\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}(?:/\d{1,3})?\b'
    ips = re.findall(ipv6_pattern, cmd)
    if ips:
        info['DESTINATION'] = ips[0]

    # 提取接口
    interface_pattern = r'(GigabitEthernet|GE|Ten-GigabitEthernet|TenGE|Forty-GigabitEthernet|FortyGE|Hundred-GigabitEthernet|HundredGE|XGE|Vlanif|LoopBack|NULL)\d+(/\d+)?'
    interfaces = re.findall(interface_pattern, cmd, re.IGNORECASE)
    if interfaces:
        info['INTERFACE'] = interfaces[0]

    # 提取协议
    if 'ospf' in cmd.lower():
        info['PROTO'] = 'OSPF'
    elif 'bgp' in cmd.lower():
        info['PROTO'] = 'BGP'
    elif 'isis' in cmd.lower():
        info['PROTO'] = 'IS-IS'
    elif 'rip' in cmd.lower():
        info['PROTO'] = 'RIP'

    # 提取进程号
    process_pattern = r'(?:process|进程)\s*(\d+)'
    processes = re.findall(process_pattern, cmd)
    if processes:
        info['PROCESS'] = processes[0]

    return info


def detect_negative_verification(expected_text: str, cmd: str) -> bool:
    """
    检测是否为否定验证（期望不存在）

    检测模式：
    - 不存在、无、无对应、不应存在、没有
    - 结合命令后的具体描述

    Args:
        expected_text: expected 字段文本
        cmd: display 命令（用于上下文）

    Returns:
        True 表示否定验证，False 表示肯定验证
    """
    import re

    # 获取命令相关的关键词（如路由、表项、LSA等）
    cmd_lower = cmd.lower()
    keyword = ''
    if 'routing' in cmd_lower or 'route' in cmd_lower:
        keyword = '路由'
    elif 'fib' in cmd_lower:
        keyword = '(?:FIB表项|表项)'
    elif 'lsdb' in cmd_lower or 'lsa' in cmd_lower:
        keyword = '(?:LSA|表项)'
    elif 'peer' in cmd_lower:
        keyword = '邻居'
    elif 'interface' in cmd_lower:
        keyword = '接口'

    # ===== 修复：重新设计否定模式 (2026-05-19) =====
    # 核心原则：
    # 1. 只匹配"完整否定词"（不存在/无/没有/不应等），不使用可能误匹配肯定词的"可选不"
    # 2. 通用模式始终运行（兜底），关键词模式仅在有关键词时补充
    # 3. 关键词模式优先匹配"关键词近邻否定词"，通用模式捕获"否定词远距离出现"
    #
    # 修复前: (?:不)?(?:存在|无|没有) 可匹配"存在"，导致误判
    # 修复后: (?:不存在|无|没有) 只匹配真正的否定词

    # === 第一步：通用否定模式（始终检查）===
    negative_patterns = [
        r'不存在',              # 不存在
        r'无(?:\s+对应)?',      # 无 / 无对应
        r'没有',                # 没有
        r'不应(?:存在)?',       # 不应存在
        r'不应该(?:存在)?',     # 不应该存在
        r'不包含',              # 不包含（无关键词时兜底）
        r'不显示',              # 不显示（无关键词时兜底）
    ]

    # === 第二步：关键词近邻否定模式（有关键词时补充，增强精度）===
    if keyword:
        keyword_negative_patterns = [
            # 模式1: 关键词 + 明确否定词（近邻）
            rf'{keyword}(?:表)?(?:中)?\s*不存在',            # 路由表中不存在
            rf'{keyword}(?:表)?(?:中)?\s*无',                # 路由表中无
            rf'{keyword}(?:表)?(?:中)?\s*没有',              # 路由表中没有

            # 模式2: 明确否定词 + 关键词（近邻）
            rf'不存在\s*{keyword}(?:表)?(?:中)?',            # 不存在路由
            rf'无\s*{keyword}(?:表)?(?:中)?',                # 无路由
            rf'没有\s*{keyword}(?:表)?(?:中)?',              # 没有路由

            # 模式3: 不应/不应该 + 关键词 + 存在
            rf'{keyword}(?:表)?(?:中)?\s*不应(?:存在)?',     # 路由不应存在
            rf'{keyword}(?:表)?(?:中)?\s*不应该(?:存在)?',   # 路由不应该存在

            # 模式4: 无对应 + 关键词
            rf'无对应\s*{keyword}(?:表)?(?:中)?',            # 无对应路由

            # 模式5: 不包含/不显示 + 关键词（关键词在后）
            rf'不包含\s*{keyword}(?:表)?(?:中)?',            # 不包含路由
            rf'不显示\s*{keyword}(?:表)?(?:中)?',            # 不显示路由

            # 模式6: 关键词 + 不包含/不显示（关键词在前）
            rf'{keyword}(?:表)?(?:中)?\s*不包含',            # 路由表中不包含
            rf'{keyword}(?:表)?(?:中)?\s*不显示',            # 路由表中不显示
        ]
        negative_patterns.extend(keyword_negative_patterns)

    # 检查是否匹配否定模式
    for pattern in negative_patterns:
        if re.search(pattern, expected_text, re.IGNORECASE):
            return True

    # 检查常见的否定短语（保留原有逻辑作为兜底）
    negative_phrases = [
        '期望：不存在',
        '期望：无',
        '期望：无对应',
        '期望：不应该存在',
        '期望：不应存在',
        '期望：没有',
    ]
    for phrase in negative_phrases:
        if phrase.lower() in expected_text.lower():
            return True

    return False


def extract_info_from_expected(expected_text: str, cmd: str) -> dict:
    """
    从 expected 文本提取信息

    提取内容：
    - 状态值（Full, Up, Established 等）
    - 数量（1个、2条等）
    - 具体值（从"期望：xxx"中提取）

    Args:
        expected_text: expected 字段文本
        cmd: display 命令

    Returns:
        提取的信息字典
    """
    import re

    info = {}

    # 提取状态值
    status_patterns = [
        r'状态(?:为|是)\s*(Full|Established|Up|Down|Active|Inactive)',
        r'(?:邻居|接口)\s*(?:状态)?\s*(Full|Established|Up|Down)',
        r'State\s*:\s*(Full|Established|Up|Down)',
    ]
    for pattern in status_patterns:
        statuses = re.findall(pattern, expected_text, re.IGNORECASE)
        if statuses:
            info['STATE'] = statuses[0].capitalize()
            break

    # 提取数量
    count_patterns = [
        r'(\d+)\s*个(?:条目|条|邻居|路由|表项)',
        r'包含\s*(\d+)\s*个',
        r'count\s*[:=]\s*(\d+)',
    ]
    for pattern in count_patterns:
        counts = re.findall(pattern, expected_text)
        if counts:
            info['COUNT'] = counts[0]
            break

    # 提取设备名
    device_patterns = [
        r'(DUT\d+|Router\d+|Switch\d+)',
    ]
    for pattern in device_patterns:
        devices = re.findall(pattern, expected_text)
        if devices:
            info['DEVICE'] = devices[0]
            break

    return info


def infer_fields_by_command_type(cmd: str) -> list:
    """
    根据命令类型推断字段

    Args:
        cmd: display 命令

    Returns:
        字段名列表（按优先级排序）
    """
    cmd_lower = cmd.lower()

    # 路由表命令
    if 'routing-table' in cmd_lower or 'route' in cmd_lower:
        return ['DESTINATION', 'NEXTHOP', 'PROTO', 'INTERFACE', 'MASK', 'PREFERENCE']

    # 邻居/对等体命令
    elif 'peer' in cmd_lower:
        return ['NEIGHBOR_ID', 'STATE', 'INTERFACE', 'AS']

    # 接口命令
    elif 'interface' in cmd_lower:
        return ['INTERFACE', 'STATE', 'IP', 'MAC']

    # 表项/统计命令
    elif ('session' in cmd_lower or 'table' in cmd_lower or 'statistics' in cmd_lower):
        return ['COUNT', 'STATUS']

    # 进程命令
    elif 'process' in cmd_lower or 'bgp' in cmd_lower or 'ospf' in cmd_lower or 'isis' in cmd_lower:
        return ['PROCESS', 'STATE', 'ROUTER_ID']

    # FIB 命令
    elif 'fib' in cmd_lower:
        return ['DESTINATION', 'NEXTHOP', 'INTERFACE', 'MASK']

    # 默认
    else:
        return ['STATUS', 'COUNT']


def get_default_placeholders(field_names: list) -> dict:
    """
    为字段名生成默认占位符

    Args:
        field_names: 字段名列表

    Returns:
        字段名到默认值的映射
    """
    placeholders = {}

    for field in field_names:
        field_upper = field.upper()

        if field_upper in ['STATE', 'STATUS']:
            placeholders[field] = 'Up'  # 通用状态
        elif field_upper in ['COUNT']:
            placeholders[field] = '1'
        elif field_upper in ['DESTINATION']:
            placeholders[field] = '10.1.1.0/24'
        elif field_upper in ['NEXTHOP']:
            placeholders[field] = '10.1.1.2'
        elif field_upper in ['INTERFACE']:
            placeholders[field] = 'GigabitEthernet1/0/1'
        elif field_upper in ['PROTO']:
            placeholders[field] = 'OSPF'
        elif field_upper in ['MASK']:
            placeholders[field] = '24'
        elif field_upper in ['PREFERENCE']:
            placeholders[field] = '60'
        elif field_upper in ['NEIGHBOR_ID']:
            placeholders[field] = '2.2.2.2'
        elif field_upper in ['AS']:
            placeholders[field] = '100'
        elif field_upper in ['ROUTER_ID']:
            placeholders[field] = '1.1.1.1'
        elif field_upper in ['PROCESS']:
            placeholders[field] = '1'
        elif field_upper in ['IP']:
            placeholders[field] = '10.1.1.1'
        elif field_upper in ['MAC']:
            placeholders[field] = '00-00-00-00-00-01'
        else:
            placeholders[field] = 'TODO'

    return placeholders


def generate_preliminary_expect_structure(cmd: str, expected_text: str) -> dict:
    """
    生成初步的验证结构（expect_structure 或 not_expect_structure）

    策略优先级：
    1. 检测是否为否定验证
    2. 从命令本身提取信息
    3. 从 expected 文本提取信息
    4. 使用命令类型推断字段
    5. 生成对应的验证结构

    Args:
        cmd: display 命令
        expected_text: expected 字段文本

    Returns:
        包含验证结构的字典，格式：
        {
            'expect_structure': [...] 或
            'not_expect_structure': [...]
        }
    """
    import re

    # 检测是否为否定验证
    is_negative = detect_negative_verification(expected_text, cmd)

    # 步骤1：从命令本身提取信息
    cmd_info = extract_info_from_command(cmd)

    # 步骤2：从 expected 文本提取信息
    expected_info = extract_info_from_expected(expected_text, cmd)

    # 步骤3：合并信息
    all_info = {**cmd_info, **expected_info}

    # 步骤4：推断字段类型
    field_names = infer_fields_by_command_type(cmd)

    # 步骤5：生成结构（只取前 1-2 个字段）
    structure = {}
    field_count = 0

    for field in field_names:
        if field_count >= 2:  # 限制 1-2 个字段
            break

        field_upper = field.upper()

        # 优先使用提取的值
        if field_upper in all_info:
            structure[field] = all_info[field_upper]
        else:
            # 使用默认占位符
            placeholders = get_default_placeholders([field])
            if field in placeholders:
                structure[field] = placeholders[field]
            else:
                structure[field] = 'TODO'

        field_count += 1

    # 步骤6：如果没有生成任何字段，使用兜底
    if not structure:
        structure = {
            'STATUS': 'Up',
            'COUNT': '1'
        }

    # 步骤7：根据是否为否定验证，返回对应的结构
    if is_negative:
        return {'not_expect_structure': [structure]}
    else:
        return {'expect_structure': [structure]}


def generate_expected_textfsm_for_testcases(test_case_json: dict) -> None:
    """
    为测试用例生成 expected_textfsm 字段（每个 step 独立）

    工作流程：
    1. 遍历所有测试用例
    2. 遍历每个测试用例的所有步骤
    3. 从每个 step 的 expected 字段中提取 display 命令
    4. 为该 step 的 display 命令生成初步的验证结构（expect_structure 或 not_expect_structure）
    5. 将结果添加到该 step 的 expected_textfsm 字段中

    Args:
        test_case_json: 测试用例 JSON 对象（会被修改）
    """
    import re

    test_cases = test_case_json.get("test_cases", [])

    for tc in test_cases:
        steps = tc.get("steps", [])

        for step in steps:
            expected_text = step.get("expected", "")

            # 提取 display 命令
            display_commands = extract_display_commands(expected_text)

            # 只为该 step 的 display 命令生成 expected_textfsm
            if display_commands:
                display_checks = []

                for cmd in display_commands:
                    # 生成初步的验证结构（可能是 expect_structure 或 not_expect_structure）
                    structure_dict = generate_preliminary_expect_structure(cmd, expected_text)

                    # 构建 display_check 条目
                    display_check = {"cmd": cmd}

                    # 根据返回的键值添加对应的字段
                    if 'expect_structure' in structure_dict:
                        display_check['expect_structure'] = structure_dict['expect_structure']
                    elif 'not_expect_structure' in structure_dict:
                        display_check['not_expect_structure'] = structure_dict['not_expect_structure']

                    display_checks.append(display_check)

                # 在 step 级别添加 expected_textfsm
                step["expected_textfsm"] = {
                    "verification_type": "textfsm_structured",
                    "display_checks": display_checks
                }
