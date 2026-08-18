#!/usr/bin/env python3
"""
语义裁判官 - 判断测试失败是脚本问题还是设备Bug

功能：
1. 提取测试上下文（从YAML、JSON、运行结果）
2. 使用LLM进行语义分析
3. 分类失败原因：SCRIPT_ERROR、DEVICE_BUG、UNCERTAIN
4. 提供修复建议

作者：Claude Code
日期：2026-03-26

AI_FingerPrint_UUID: 20260326-SEjRk8nP
"""

import os
import json
import yaml
import re
import asyncio
from typing import Dict, Optional, List, Tuple
from datetime import datetime

# 导入LLM工具模块
from llm_utils import (
    escape_special_chars,
    safe_prompt_format,
    extract_text_from_message,
    parse_json_from_llm_response,
    call_llm
)

# 导入LLM SDK（用于兼容性）
from claude_agent_sdk import query, ClaudeAgentOptions
from massage_logger import MessageLogger


# ========================================================================
# 分类枚举
# ========================================================================

class FailureClassification:
    """失败分类类型"""
    SCRIPT_ERROR = "SCRIPT_ERROR"  # 脚本问题（验证方式不对）
    DEVICE_BUG = "DEVICE_BUG"      # 设备Bug（功能有问题）
    UNCERTAIN = "UNCERTAIN"        # 不确定（需要降级到规则检测器）


# ========================================================================
# 上下文提取器
# ========================================================================

class ContextExtractor:
    """上下文提取器 - 从各种来源提取测试上下文"""

    def __init__(self, work_dir: str, tc_dir: str = None):
        """
        初始化上下文提取器

        Args:
            work_dir: 工作目录（模块级目录或临时目录）
            tc_dir: TC 子目录（仅在模块级模式下使用，用于查找配置文件）
        """
        self.work_dir = work_dir
        self.tc_dir = tc_dir

    def extract_full_context(self, failure: dict, run_result: dict) -> dict:
        """
        提取完整的测试上下文

        Args:
            failure: 失败项信息（从run_result中提取）
            run_result: 完整的运行结果

        Returns:
            {
                "test_purpose": "测试目的",
                "original_requirement": "原始需求（来自testCase.json）",
                "test_intent": "测试意图（来自YAML）",
                "check_command": "检查命令",
                "expect_match": ["预期匹配模式"],
                "device_output": "设备实际输出",
                "step_name": "失败步骤名称",
                "check_description": "检查项描述"
            }
        """
        context = {
            "test_purpose": "",
            "original_requirement": "",
            "test_intent": "",
            "check_command": "",
            "expect_match": [],
            "device_output": "",
            "step_name": failure.get('step_name', 'Unknown'),
            "check_description": failure.get('check_description', '')
        }

        # 1. 从YAML提取测试目的和意图
        yaml_context = self._extract_from_yaml(failure)
        context.update(yaml_context)

        # 2. 从testCase.json提取原始需求
        original_req = self._extract_from_testcase_json(failure)
        context["original_requirement"] = original_req

        # 3. 设备实际输出
        context["device_output"] = failure.get('actual_output', '')

        # 4. 检查命令
        context["check_command"] = failure.get('check_command', 'Unknown')

        return context

    def _extract_from_yaml(self, failure: dict) -> dict:
        """
        从YAML文件提取测试意图和配置背景

        Returns:
            {
                "test_purpose": "测试目的",
                "test_intent": "测试意图",
                "expect_match": ["预期匹配模式"],
                "test_background": "配置背景信息（新增）"
            }
        """
        # ⭐ 修改：按优先级查找 YAML 文件
        # 1. 优先从 tc_dir 查找（模块级模式）
        # 2. 其次从 work_dir 查找（TC级模式）
        yaml_file = None

        if self.tc_dir:
            yaml_file = os.path.join(self.tc_dir, "test_case.yaml")
            if not os.path.exists(yaml_file):
                yaml_file = None

        if not yaml_file:
            yaml_file = os.path.join(self.work_dir, "test_case.yaml")

        if not os.path.exists(yaml_file):
            print(f"      ⚠️  YAML 文件不存在: {yaml_file}")
            return {"test_purpose": "", "test_intent": "", "expect_match": [], "test_background": ""}

        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                yaml_data = yaml.safe_load(f)
        except Exception as e:
            print(f"      ⚠️  读取 YAML 文件失败: {e}")
            return {"test_purpose": "", "test_intent": "", "expect_match": [], "test_background": ""}

        # 1. 提取测试目的
        metadata = yaml_data.get("metadata", {})
        test_purpose = metadata.get("description", "")

        # 2. ⭐ 新增：提取test_background配置
        test_background = self._extract_test_background(yaml_data)

        # 3. 提取失败步骤对应的verify项
        verify_item = self._find_verify_item(yaml_data, failure)

        if verify_item:
            return {
                "test_purpose": test_purpose,
                "test_intent": verify_item.get('description', ''),
                "expect_match": verify_item.get('expect_match', []),
                "test_background": test_background  # ⭐ 新增
            }
        else:
            return {
                "test_purpose": test_purpose,
                "test_intent": "",
                "expect_match": [],
                "test_background": test_background  # ⭐ 新增
            }

    def _find_verify_item(self, yaml_data: dict, failure: dict) -> Optional[dict]:
        """
        查找失败步骤对应的verify项

        策略：
        1. 基于step_num直接定位（优先级最高）
        2. 使用step_name关键字匹配
        3. 使用check_command精确匹配
        """
        tasks = yaml_data.get('tasks', [])
        step_name = failure.get('step_name', '')
        check_command = failure.get('check_command', '')

        # 策略1: 基于step_num直接定位
        step_num_match = re.search(r'test_step_(\d+)', step_name)
        if step_num_match:
            step_num = int(step_num_match.group(1))
            target_idx = step_num - 1
            if 0 <= target_idx < len(tasks):
                target_task = tasks[target_idx]
                verifies = target_task.get('verify', [])
                if verifies:
                    return verifies[0]

        # 策略2: 使用step_name关键字匹配
        if step_name and step_name != 'Unknown':
            step_keywords = []
            if 'test_step_' in step_name:
                step_num = re.search(r'test_step_(\d+)', step_name)
                if step_num:
                    step_keywords.append(f"步骤{step_num.group(1)}")
                    step_keywords.append(f"step_{step_num.group(1)}")

            all_keywords = re.findall(r'[a-zA-Z_]{2,}|\d+', step_name)
            step_keywords.extend(all_keywords)

            for task in tasks:
                for verify in task.get('verify', []):
                    verify_name = verify.get('name', '')
                    verify_desc = verify.get('description', '')

                    for kw in step_keywords:
                        if len(kw) >= 2 and (kw in verify_name or kw in verify_desc):
                            return verify

        # 策略3: 精确匹配check_command
        if check_command and check_command != 'Unknown':
            for task in tasks:
                for verify in task.get('verify', []):
                    verify_name = verify.get('name', '')
                    if check_command in verify_name:
                        return verify

        return None

    def _extract_test_background(self, yaml_data: dict) -> str:
        """
        提取test_background配置信息

        Args:
            yaml_data: YAML数据

        Returns:
            格式化的配置背景字符串
        """
        test_background = yaml_data.get('test_background', {})
        if not test_background:
            return ""

        config_lines = []

        # ⭐ 新增：提取 topology
        topology = test_background.get('topology', '')
        if topology:
            config_lines.append(f"拓扑类型: {topology}")

        # ⭐ 新增：提取 devices
        devices = test_background.get('devices', [])
        if devices and isinstance(devices, list):
            config_lines.append(f"设备: {', '.join(str(d) for d in devices)}")

        # 1. 提取base_config
        base_config = test_background.get('base_config', {})
        if base_config:
            # ISIS进程配置
            if base_config.get('isis_process'):
                config_lines.append(f"ISIS配置: {base_config['isis_process']}")

            # 接口ISIS配置
            if base_config.get('interface_isis'):
                config_lines.append(f"接口ISIS: {base_config['interface_isis']}")

            # 路由发布配置
            if base_config.get('route_advertisement'):
                config_lines.append(f"路由发布: {base_config['route_advertisement']}")

            # VLAN配置
            if base_config.get('vlan_config'):
                config_lines.append(f"VLAN配置: {base_config['vlan_config']}")

            # 其他配置（通用处理）
            for key, value in base_config.items():
                if key not in ['isis_process', 'interface_isis', 'route_advertisement', 'vlan_config'] and value:
                    config_lines.append(f"{key}: {value}")

        # 2. 提取neighbor_status
        neighbor_status = test_background.get('neighbor_status', {})
        if neighbor_status and isinstance(neighbor_status, dict):
            description = neighbor_status.get('description', '')
            if description:
                config_lines.append(f"邻居状态: {description}")

        # 3. 提取interface_connectivity（如果需要）
        interface_conn = test_background.get('interface_connectivity', [])
        if interface_conn and len(interface_conn) <= 5:  # 只显示前5个
            for conn in interface_conn[:5]:
                device = conn.get('device', '')
                interface = conn.get('interface', '')
                ipv4 = conn.get('ipv4', '')
                if device and interface:
                    config_lines.append(f"接口连接: {device} {interface} {ipv4}")

        return "\n".join(config_lines) if config_lines else ""

    def _extract_from_testcase_json(self, failure: dict) -> str:
        """从testCase.json提取原始需求"""
        # ⭐ 修改：按优先级查找 testCase.json
        json_file = None

        if self.tc_dir:
            json_file = os.path.join(self.tc_dir, "testCase.json")
            if not os.path.exists(json_file):
                json_file = None

        if not json_file:
            json_file = os.path.join(self.work_dir, "testCase.json")

        if not os.path.exists(json_file):
            print(f"      ⚠️  testCase.json 文件不存在: {json_file}")
            return ""

        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
        except Exception as e:
            print(f"      ⚠️  读取 testCase.json 文件失败: {e}")
            return ""

        # 提取失败步骤对应的原始需求
        step_name = failure.get('step_name', '')

        # 提取步骤编号
        step_num_match = re.search(r'test_step_(\d+)', step_name)
        if step_num_match:
            step_num = int(step_num_match.group(1))

            test_cases = json_data.get('test_cases', [])
            if test_cases:
                test_case = test_cases[0]
                steps = test_case.get('steps', [])

                # steps的索引是step_num - 1
                idx = step_num - 1
                if 0 <= idx < len(steps):
                    step = steps[idx]
                    action = step.get('action', '')
                    expected = step.get('expected', '')
                    return f"动作：{action}\n预期：{expected}"

        return ""


# ========================================================================
# LLM裁判
# ========================================================================

class LLMReferee:
    """LLM裁判 - 使用大语言模型进行语义分析"""

    def __init__(
        self,
        model: str = "glm-5",
        timeout: int = 60,
        enable_few_shot: bool = True,
        user: str = "h16540",
        workspace: str = "scriptgen"
    ):
        """
        初始化LLM裁判

        Args:
            model: 使用的模型（默认：glm-5，项目使用智谱AI代理）
            timeout: 超时时间（秒）
            enable_few_shot: 是否启用少样本学习
            user: 用户名（默认：h16540）
            workspace: 工作区名称（默认：scriptgen）
        """
        self.model = model
        self.timeout = timeout
        self.enable_few_shot = enable_few_shot
        self.user = user
        self.workspace = workspace

        # 计算动态 workspace 路径
        if self.user:
            self.workspace_path = os.path.join(f"/home/{self.user}/project", self.workspace)
        else:
            self.workspace_path = "."  # 原地模式

    async def evaluate(
        self,
        context: dict,
        log_file: Optional[str] = None
    ) -> dict:
        """
        执行语义评估

        Args:
            context: 测试上下文（由ContextExtractor提取）
            log_file: 日志文件路径（可选）

        Returns:
            {
                "classification": "SCRIPT_ERROR" | "DEVICE_BUG" | "UNCERTAIN",
                "confidence": 0.0-1.0,
                "reasoning": "详细推理过程",
                "suggested_fix": "如果是SCRIPT_ERROR，建议的修复方式"
            }
        """
        # 1. 构造prompt
        prompt = self._build_prompt(context)

        # 2. 调用LLM
        message_logger = MessageLogger(log_file) if log_file else None

        options = ClaudeAgentOptions(
            cwd=os.path.dirname(os.path.abspath(__file__)),
            model=self.model,  # 使用项目中的GLM模型
            setting_sources=["user"],
            permission_mode="bypassPermissions",
            allowed_tools=[]  # 语义裁判不需要工具，只需要文本分析
        )

        try:
            # 1. 构造prompt（使用统一的safe_prompt_format进行转义）
            prompt = self._build_prompt(context)

            # 2. 调用LLM（使用统一的call_llm工具）
            response_text = await call_llm(
                prompt=prompt,
                model=self.model,
                workspace=self.workspace_path,
                allowed_tools=[],  # 语义裁判不需要工具
                log_file=log_file
            )

            # 3. 解析LLM响应（使用统一的parse_json_from_llm_response）
            result = parse_json_from_llm_response(response_text)

            if result and 'classification' in result:
                result['raw_response'] = response_text
                return result

            # 解析失败，返回UNCERTAIN
            return {
                "classification": FailureClassification.UNCERTAIN,
                "confidence": 0.0,
                "reasoning": f"无法解析LLM响应为JSON，原始响应：{response_text[:500]}",
                "suggested_fix": "",
                "raw_response": response_text
            }

        except Exception as e:
            # LLM调用失败，返回UNCERTAIN
            return {
                "classification": FailureClassification.UNCERTAIN,
                "confidence": 0.0,
                "reasoning": f"LLM调用失败: {str(e)}",
                "suggested_fix": "",
                "error": str(e)
            }

    def _build_prompt(self, context: dict) -> str:
        """构造LLM prompt（使用安全格式化）"""

        # ⭐ 通用prompt - 适用于所有网络领域
        base_prompt = """你是一个网络设备测试专家，需要判断测试失败的原因。

请仔细分析以下信息，判断设备回显在**语义上**是否满足测试意图。

====================================================================
## 核心判断原则（适用于所有网络领域）
====================================================================

### 原则1：协议的层次性/域/上下文

**所有网络协议都有分类体系**，对象可能存在于不同的层次、域或上下文中。

**关键识别**：
- 设备回显中的分类字段：Proto/Type/State/Status/Level/Area/VLAN/VPN/Interface/Zone/Direction等
- 这些字段标识了对象所属的分类
- 同一个对象（如IP地址、MAC地址）可能在多个分类中存在

**分析步骤**：
1. 检查设备回显，识别所有的分类字段（如Proto、Type、State等）
2. 从测试背景配置中理解这些分类的含义
3. 检查预期描述是否明确了"在哪个分类中"
4. 验证时，只在相关的分类中检查，不要跨分类混淆

**常见分类字段**：
| 字段名 | 含义 | 示例值 |
|--------|------|--------|
| Proto | 协议/协议类型 | IS_L1, IS_L2, OSPF, BGP, Static, Dynamic |
| Type | 类型 | S-Static, D-Dynamic, Active, Inactive |
| State/Status | 状态 | UP, DOWN, Forwarding, Discarding |
| Level | 层级 | Level-1, Level-2 |
| Area | 区域 | Area 0, Area 1 |
| VLAN | VLAN ID | VLAN 10, VLAN 20 |
| Interface | 接口 | Vlan-interface10, GE1/0/1 |
| Zone | 安全域 | Trust, Untrust |
| Direction | 方向 | Inbound, Outbound |

---

### 原则2：配置的作用域

**所有网络配置都有作用域限制**，配置只影响特定的范围。

**分析步骤**：
1. 从测试背景配置中提取所有配置
2. 理解每个配置的作用域（哪些范围会受到影响）
3. 检查设备回显，验证行为是否符合作用域
4. 如果预期结果超出了配置的作用域，可能是预期描述错误

**常见作用域类型**：
- 协议层次：Level-1/Level-2, Area 0/非Area 0
- 逻辑接口：VLAN、VRF、VPN实例
- 物理接口：特定接口、接口范围
- 流方向：Inbound/Outbound
- 地址范围：IP地址段、MAC地址段
- 状态：Active/Inactive, UP/DOWN

---

### 原则3：状态表/视图的分离

**网络设备通常维护多个状态表或视图**。

**分析步骤**：
1. 检查设备回显的标题/Summary，可能显示不同的状态表
   - 例如："ISIS Routing table status : <Active>" vs "<Inactive>"
   - 例如："Type: S-Static" vs "D-Dynamic"
2. 预期描述应该明确"在哪个表/视图中"
3. 验证时，只在相关的表/视图中检查

---

### 原则4：预期描述的精确性

**预期描述必须明确以下要素**，否则判定为SCRIPT_ERROR（预期描述不明确）：

1. **在哪个表/视图/分类中？**
2. **在什么状态下？**
3. **应用了什么配置/策略后？**

**判断逻辑**：
如果预期描述没有明确分类/表/视图，且设备回显显示该对象存在于多个分类中：
  → 判定为SCRIPT_ERROR
  → 建议：修改预期描述，明确在哪个分类中

---

### 原则5：配置与显示的一致性判断（参数省略规则）

**网络设备的配置命令和显示命令可能不完全一致**，这是正常现象。

**常见情况**：
1. **默认参数不显示**：配置时带参数，但参数是默认值，显示时不显示
   - 示例：`default-route-advertise level-2` 配置后显示为 `default-route-advertise`
   - 原因：level-2 是默认参数，设备省略显示

2. **缩写显示**：配置时使用完整命令，显示时使用缩写
   - 示例：配置 `interface GigabitEthernet1/0/1`，显示 `GE1/0/1`

3. **单位转换**：配置时使用一种单位，显示时使用另一种单位
   - 示例：配置时用秒，显示时用毫秒

**判断逻辑**：
如果遇到"配置了参数A，但设备显示中没有参数A"的情况：

**步骤1：检查配置是否生效**
- 设备回显中是否能看到配置的**核心命令**（不含参数）？
- 如果核心命令存在，说明配置已生效

**步骤2：判断参数性质**
- 如果是默认参数、可选参数、隐式参数 → **可能不显示**
- 如果是关键参数、必选参数、显式参数 → **应该显示**

**步骤3：判定优先级**
- 当无法确定参数性质时 → **优先判定为 SCRIPT_ERROR**
- 原因：脚本 expect 参数设置不当的可能性 > 设备 Bug 的可能性

**判定公式**：
```
if (核心命令存在) and (参数A不显示):
    if (参数A是默认/可选/隐式参数) or (参数性质不确定):
        → SCRIPT_ERROR（expect参数过于严格）
    else if (参数A是必选/关键参数):
        → DEVICE_BUG（设备配置不完整）
```

**示例说明**：
```
情况1：
- 配置：default-route-advertise level-2
- 显示：default-route-advertise（无level-2）
- 判定：SCRIPT_ERROR（level-2是默认参数，不显示是正常的）

情况2：
- 配置：ip route 192.168.1.0 255.255.255.0 192.168.1.254
- 显示：ip route 192.168.1.0 255.255.255.0 192.168.1.254
- 判定：正常（参数完整显示）

情况3：
- 配置：bandwidth 10000
- 显示：bandwidth 10000（单位可能不同，如10000kbps显示为10Mbps）
- 判定：SCRIPT_ERROR（单位转换问题，需要调整expect）
```

---

## 测试上下文
====================================================================

### 测试背景配置
{test_background}

### 测试目的
{test_purpose}

### 原始需求（来自testCase.json）
{original_requirement}

### 测试意图（来自YAML）
{test_intent}

### 验证方式
- 检查命令: {check_command}
- 检查描述: {check_description}
- 预期匹配: {expect_match}

### 设备实际回显
```
{device_output}
```

====================================================================
## 判断流程
====================================================================

请按照以下步骤进行分析：

**步骤1：理解配置背景**
- 从测试背景配置中提取所有配置
- 理解每个配置的作用域和影响范围

**步骤2：识别设备回显中的分类**
- 查找Proto/Type/State/Status等分类字段
- 理解每个字段的含义
- 确认对象存在于哪些不同的分类中

**步骤3：检查预期描述的精确性**
- 预期描述是否明确了"在哪个分类中"？
- 预期描述是否与配置的作用域一致？
- 如果预期描述不明确 → 判定为SCRIPT_ERROR

**步骤4：语义验证**
- 在指定的分类/表/视图中验证
- 不要跨分类混淆对象
- 检查设备行为是否符合配置的作用域

**步骤5：得出结论**
- 如果预期描述不明确 → SCRIPT_ERROR
- 如果设备行为不符合预期（且预期明确） → DEVICE_BUG
- 如果脚本验证方式错误 → SCRIPT_ERROR
- 如果无法确定 → UNCERTAIN

====================================================================
## 输出格式
====================================================================

请以JSON格式返回（必须严格遵循）：
```json
{{
    "classification": "SCRIPT_ERROR" | "DEVICE_BUG" | "UNCERTAIN",
    "confidence": 0.0-1.0,
    "reasoning": "详细分析过程，包括：配置分析、分类识别、预期精确性检查、验证过程",
    "suggested_fix": {{
        "fix_type": "modify_yaml_expect" | "modify_checkcommand_expect" | "modify_command" | "modify_test_case",
        "target_file": "test_case.yaml" | "testCase.json" | "test_case_0.py",
        "target_location": "步骤名称或行号",
        "current_content": "当前内容",
        "suggested_content": "建议的修改内容",
        "explanation": "修改说明"
    }} 或 null
}}
```

**suggested_fix字段说明**（仅当classification为SCRIPT_ERROR时提供）：

**fix_type**（修复类型）：
- "modify_yaml_expect": 修改test_case.yaml中的预期描述
- "modify_checkcommand_expect": 修改脚本中CheckCommand的expect参数
- "modify_command": 修改脚本中的命令
- "modify_test_case": 修改testCase.json

**target_file**（目标文件）：
- "test_case.yaml": 测试用例YAML文件
- "testCase.json": 测试用例JSON文件
- "test_case_0.py": 测试脚本文件

**target_location**（目标位置）：
- 步骤名称（如："步骤1"）
- 行号（如："line 45"）
- 函数名（如："test_step_1"）

**current_content**（当前内容）：
- 当前YAML中的内容
- 当前脚本中的代码

**suggested_content**（建议内容）：
- 修改后的YAML内容
- 修改后的代码

**explanation**（修改说明）：
- 为什么这样修改
- 修改后的效果

**示例**：
```json
{{
    "classification": "SCRIPT_ERROR",
    "confidence": 0.95,
    "reasoning": "配置显示level-2聚合，Proto字段显示IS_L1和IS_L2，预期描述没有明确level...",
    "suggested_fix": {{
        "fix_type": "modify_checkcommand_expect",
        "target_file": "test_case_0.py",
        "target_location": "test_step_1, CheckCommand for 192.168.2.0/24",
        "current_content": "gl.RT1.checkcommand('display ip routing-table protocol isis', expect=['(?!.*192\\\\.168\\\\.2\\\\.0/24.*ISIS)'])",
        "suggested_content": "gl.RT1.checkcommand('display ip routing-table protocol isis', expect=['192.168.0.0/22.*IS_L2', '(?!.*192.168.1.0/24.*IS_L2)', '(?!.*192.168.2.0/24.*IS_L2)'])",
        "explanation": "添加Proto字段过滤，只验证IS_L2类型的路由，排除IS_L1明细路由"
    }}
}}
```

**reasoning中必须包含**：
1. 从测试背景配置中识别了哪些配置？
2. 从设备实际回显中识别了哪些分类字段？
3. 预期描述是否明确了分类？
4. 验证时是在哪个分类中进行的？
5. 为什么得出这个结论？

**注意事项**：
1. confidence表示判断的可信度（0.0-1.0）
2. 如果无法确定，选择UNCERTAIN
3. suggested_fix必须提供具体、可操作的修改信息
4. 如果是DEVICE_BUG或UNCERTAIN，suggested_fix为null
"""

        # ⭐ 使用safe_prompt_format进行安全格式化（包含转义）
        prompt = safe_prompt_format(
            base_prompt,
            test_background=context.get('test_background', '无'),  # ⭐ 新增
            test_purpose=context.get('test_purpose', '未提供'),
            original_requirement=context.get('original_requirement', '未提供'),
            test_intent=context.get('test_intent', '未提供'),
            check_command=context.get('check_command', '未知'),
            check_description=context.get('check_description', '无'),
            expect_match=self._format_expect_match(context.get('expect_match', [])),
            device_output=context.get('device_output', '无')[:5000]  # 限制长度
        )

        # 添加少样本示例（如果启用）
        if self.enable_few_shot:
            prompt += "\n\n" + "="*77 + "\n"
            prompt += "## 参考示例（不同网络领域的判断参考）\n"
            prompt += "="*77 + "\n\n"
            prompt += self._get_few_shot_examples()

        return prompt

    def _format_expect_match(self, expect_match: list) -> str:
        """格式化expect_match为可读字符串"""
        if not expect_match:
            return "无"

        return "\n".join([f"  - {pattern}" for pattern in expect_match])

    def _get_few_shot_examples(self) -> str:
        """
        获取少样本学习示例（包含结构化的suggested_fix）

        展示如何在不同网络领域中应用通用判断原则
        """
        return """### 示例1：路由领域（ISIS Level-1/2）→ SCRIPT_ERROR

**输入信息**：
- 测试背景：ISIS level-1-2，聚合路由summary 192.168.0.0 255.255.252.0 level-2
- 预期描述：不包含明细路由192.168.1.0/24和192.168.2.0/24
- 设备回显：192.168.0.0/22(IS_L2), 192.168.1.0/24(IS_L1), 192.168.2.0/24(IS_L1)

**JSON输出**：
```json
{{
    "classification": "SCRIPT_ERROR",
    "confidence": 0.95,
    "reasoning": "配置显示level-2聚合，Proto字段显示IS_L1和IS_L2，预期描述没有明确level，实际上level-2中确实没有明细路由",
    "suggested_fix": {{
        "fix_type": "modify_checkcommand_expect",
        "target_file": "test_case_0.py",
        "target_location": "test_step_1, CheckCommand for 192.168.2.0/24",
        "current_content": "gl.RT1.checkcommand('display ip routing-table protocol isis', expect=['(?!.*192\\\\.168\\\\.2\\\\.0/24.*ISIS)'])",
        "suggested_content": "gl.RT1.checkcommand('display ip routing-table protocol isis', expect=['192.168.0.0/22.*IS_L2', '(?!.*192.168.1.0/24.*IS_L2)', '(?!.*192.168.2.0/24.*IS_L2)'])",
        "explanation": "添加Proto字段过滤，只验证IS_L2类型的路由，排除IS_L1明细路由"
    }}
}}
```

---

### 示例2：ARP领域（Static vs Dynamic）→ SCRIPT_ERROR

**输入信息**：
- 测试背景：配置静态ARP 10.1.1.1 -> AAAA-BBBB-CCCC
- 预期描述：ARP表中只包含10.1.1.1
- 设备回显：10.1.1.1(Static), 10.1.1.2(Dynamic)

**JSON输出**：
```json
{{
    "classification": "SCRIPT_ERROR",
    "confidence": 0.90,
    "reasoning": "Type字段显示Static和Dynamic两个分类，配置只影响Static，预期描述没有明确Static类型",
    "suggested_fix": {{
        "fix_type": "modify_checkcommand_expect",
        "target_file": "test_case_0.py",
        "target_location": "test_step_1, CheckCommand for ARP table",
        "current_content": "gl.DUT.checkcommand('display arp', expect=['10.1.1.1'])",
        "suggested_content": "gl.DUT.checkcommand('display arp', expect=['Type: S-Static', '10.1.1.1'])",
        "explanation": "添加Type字段过滤，只验证Static类型的ARP表项"
    }}
}}
```

---

### 示例3：NAT领域（Inside vs Outside）→ SCRIPT_ERROR

**输入信息**：
- 测试背景：Inside地址池192.168.1.0/24
- 预期描述：NAT表中包含192.168.1.10的映射
- 设备回显：Inside Table有192.168.1.10，Outside Table有其他

**JSON输出**：
```json
{{
    "classification": "SCRIPT_ERROR",
    "confidence": 0.92,
    "reasoning": "有Inside和Outside两个表，配置只影响Inside，预期描述没有明确Inside表",
    "suggested_fix": {{
        "fix_type": "modify_checkcommand_expect",
        "target_file": "test_case_0.py",
        "target_location": "test_step_1, CheckCommand for NAT",
        "current_content": "gl.RT1.checkcommand('display nat session', expect=['192.168.1.10'])",
        "suggested_content": "gl.RT1.checkcommand('display nat session', expect=['NAT Inside Table', '192.168.1.10'])",
        "explanation": "添加表名过滤，只验证Inside NAT表"
    }}
}}
```

---

### 示例4：VLAN领域（Tagged vs Untagged）→ SCRIPT_ERROR

**输入信息**：
- 测试背景：VLAN 10 Trunk口tagged
- 预期描述：GE1/0/1在VLAN 10中
- 设备回显：GE1/0/1在VLAN 10(Tagged)和VLAN 20(Untagged)

**JSON输出**：
```json
{{
    "classification": "SCRIPT_ERROR",
    "confidence": 0.88,
    "reasoning": "Type字段显示Tagged和Untagged，预期描述没有明确类型",
    "suggested_fix": {{
        "fix_type": "modify_checkcommand_expect",
        "target_file": "test_case_0.py",
        "target_location": "test_step_1, CheckCommand for VLAN",
        "current_content": "gl.DUT.checkcommand('display vlan interface GE1/0/1', expect=['VLAN 10'])",
        "suggested_content": "gl.DUT.checkcommand('display vlan interface GE1/0/1', expect=['VLAN 10.*Tagged'])",
        "explanation": "添加Type字段过滤，只验证Tagged类型的VLAN"
    }}
}}
```

---

### 示例5：真正的设备Bug → DEVICE_BUG

**输入信息**：
- 预期：配置静态ARP 10.1.1.2
- 实际：显示IP 2.2.2.2

**JSON输出**：
```json
{{
    "classification": "DEVICE_BUG",
    "confidence": 0.98,
    "reasoning": "配置的IP是10.1.1.2，实际显示的IP是2.2.2.2，完全不匹配，设备有严重问题",
    "suggested_fix": null
}}
```

---

### 示例6：边界情况（UNCERTAIN）→ UNCERTAIN

**输入信息**：
- 预期：State: UP
- 实际：State: TESTING

**JSON输出**：
```json
{{
    "classification": "UNCERTAIN",
    "confidence": 0.60,
    "reasoning": "状态不一致（UP vs TESTING），TESTING可能是中间状态，需要更多信息",
    "suggested_fix": null
}}
```

---

**关键要点**：
1. **suggested_fix必须具体**：明确指出修改哪个文件的哪个位置
2. **提供代码示例**：current_content和suggested_content
3. **解释修改原因**：explanation说明为什么这样修改
4. **fix_type分类**：
   - modify_checkcommand_expect: 修改脚本中的expect
   - modify_yaml_expect: 修改YAML中的预期描述
   - modify_command: 修改脚本中的命令
   - modify_test_case: 修改testCase.json

---

### 示例7：预期描述精确 → SCRIPT_ERROR（false positive case）

**输入信息**：
- 测试背景：STP配置，根桥优先级：4096
- 预期描述：GE1/0/1的状态是Forwarding

**设备实际回显**：
```
STP Port State:
Interface: GE1/0/1, State: Forwarding

STP Port Role:
Interface: GE1/0/1, Role: Root Port
```

**判定**：预期描述精确

**理由**：
1. 预期描述明确提到了"State"
2. 设备回显确实显示State: Forwarding
3. 可以正常验证

---

### 示例9：真正的设备Bug

**测试意图**：验证静态ARP表项创建成功

**预期描述**：显示IP 10.1.1.2

**设备实际回显**：
```
IP address      MAC address
2.2.2.2         AAAA-BBBB-CCCC
```

**判定**：DEVICE_BUG

**理由**：
1. 配置的IP是10.1.1.2
2. 实际显示的IP是2.2.2.2
3. 完全不匹配，说明设备有严重问题

---

### 示例10：边界情况（不确定）

**测试意图**：验证端口状态为UP

**预期描述**：State: UP

**设备实际回显**：
```
Interface: GE1/0/1
State: TESTING
```

**判定**：UNCERTAIN

**理由**：
1. 状态不一致（UP vs TESTING）
2. TESTING可能是中间状态或测试状态
3. 需要更多信息才能确定

---

**总结**：
- 当预期描述没有明确分类，而设备回显显示多个分类时 → SCRIPT_ERROR
- 当设备行为与预期完全不符（且预期明确）时 → DEVICE_BUG
- 当信息不足，无法确定时 → UNCERTAIN
"""


# ========================================================================
# 失败分类器
# ========================================================================

class FailureClassifier:
    """失败分类器 - 整合上下文提取和LLM裁判"""

    def __init__(
        self,
        model: str = "glm-5",  # 使用项目中的GLM模型
        confidence_threshold: float = 0.6,
        enable_cache: bool = True,
        user: str = "h16540",
        workspace: str = "scriptgen"
    ):
        """
        初始化失败分类器

        Args:
            model: 使用的模型（默认：glm-5）
            confidence_threshold: 置信度阈值（低于此值返回UNCERTAIN）
            enable_cache: 是否启用缓存
            user: 用户名（默认：h16540）
            workspace: 工作区名称（默认：scriptgen）
        """
        self.model = model
        self.confidence_threshold = confidence_threshold
        self.enable_cache = enable_cache
        self.user = user
        self.workspace = workspace
        self.cache = {}  # 缓存之前的判断结果

    async def classify(
        self,
        work_dir: str,
        failure: dict,
        run_result: dict,
        log_file: Optional[str] = None,
        tc_dir: str = None
    ) -> dict:
        """
        对失败进行分类

        Args:
            work_dir: 工作目录
            failure: 失败项信息
            run_result: 完整运行结果
            log_file: 日志文件
            tc_dir: TC 子目录（模块级模式下用于查找配置文件）

        Returns:
            {
                "classification": "SCRIPT_ERROR" | "DEVICE_BUG" | "UNCERTAIN",
                "confidence": 0.0-1.0,
                "reasoning": "详细推理过程",
                "suggested_fix": "修复建议",
                "cache_hit": True/False  # 是否命中缓存
            }
        """
        # 1. 生成缓存key
        cache_key = self._generate_cache_key(failure)
        if self.enable_cache and cache_key in self.cache:
            cached_result = self.cache[cache_key].copy()
            cached_result['cache_hit'] = True
            return cached_result

        # 2. 提取上下文（传递 tc_dir 参数）
        extractor = ContextExtractor(work_dir, tc_dir=tc_dir)
        context = extractor.extract_full_context(failure, run_result)

        # 3. 调用LLM裁判
        referee = LLMReferee(model=self.model, user=self.user, workspace=self.workspace)
        evaluation = await referee.evaluate(context, log_file)

        # 4. 应用置信度阈值
        if evaluation['confidence'] < self.confidence_threshold:
            evaluation['classification'] = FailureClassification.UNCERTAIN
            evaluation['reasoning'] += f"\n\n注意：置信度({evaluation['confidence']})低于阈值({self.confidence_threshold})，判定为不确定"

        # 5. 缓存结果
        evaluation['cache_hit'] = False
        if self.enable_cache:
            self.cache[cache_key] = evaluation.copy()

        return evaluation

    def _generate_cache_key(self, failure: dict) -> str:
        """生成缓存key"""
        # 使用step_name和check_command作为key
        step_name = failure.get('step_name', '')
        check_command = failure.get('check_command', '')
        device_output = failure.get('actual_output', '')[:200]  # 取前200字符

        return f"{step_name}|{check_command}|{hash(device_output)}"


# ========================================================================
# 语义裁判官（主入口）
# ========================================================================

class SemanticEvaluator:
    """语义裁判官 - 判断测试失败是脚本问题还是设备Bug

    这是主入口类，整合了上下文提取、LLM裁判和失败分类功能。
    """

    def __init__(
        self,
        model: str = "glm-5",  # 使用项目中的GLM模型
        confidence_threshold: float = 0.6,
        enable_cache: bool = True,
        enable_few_shot: bool = True,
        user: str = "h16540",
        workspace: str = "scriptgen"
    ):
        """
        初始化语义裁判官

        Args:
            model: 使用的模型（默认：glm-5）
            confidence_threshold: 置信度阈值（0.0-1.0）
            enable_cache: 是否启用缓存
            enable_few_shot: 是否启用少样本学习
            user: 用户名（默认：h16540）
            workspace: 工作区名称（默认：scriptgen）
        """
        self.classifier = FailureClassifier(
            model=model,
            confidence_threshold=confidence_threshold,
            enable_cache=enable_cache,
            user=user,
            workspace=workspace
        )
        self.enable_few_shot = enable_few_shot

    async def evaluate(
        self,
        work_dir: str,
        failure: dict,
        run_result: dict,
        log_file: Optional[str] = None,
        tc_dir: str = None
    ) -> dict:
        """
        执行语义评估

        Args:
            work_dir: 工作目录路径
            failure: 失败项信息
            run_result: 完整运行结果
            log_file: 日志文件路径（可选）
            tc_dir: TC 子目录（模块级模式下用于查找配置文件）

        Returns:
            {
                "classification": "SCRIPT_ERROR" | "DEVICE_BUG" | "UNCERTAIN",
                "confidence": 0.0-1.0,
                "reasoning": "详细推理过程",
                "suggested_fix": "修复建议",
                "cache_hit": True/False
            }
        """
        return await self.classifier.classify(
            work_dir=work_dir,
            failure=failure,
            run_result=run_result,
            log_file=log_file,
            tc_dir=tc_dir
        )

    def clear_cache(self):
        """清空缓存"""
        self.classifier.cache = {}

    def get_cache_stats(self) -> dict:
        """获取缓存统计信息"""
        return {
            "cache_size": len(self.classifier.cache),
            "cache_keys": list(self.classifier.cache.keys())
        }


# ========================================================================
# 工具函数
# ========================================================================

def is_script_error(evaluation: dict) -> bool:
    """判断是否为脚本错误"""
    return evaluation.get('classification') == FailureClassification.SCRIPT_ERROR


def is_device_bug(evaluation: dict) -> bool:
    """判断是否为设备Bug"""
    return evaluation.get('classification') == FailureClassification.DEVICE_BUG


def is_uncertain(evaluation: dict) -> bool:
    """判断是否为不确定"""
    return evaluation.get('classification') == FailureClassification.UNCERTAIN


def format_evaluation_report(evaluation: dict) -> str:
    """格式化评估报告"""
    report = f"""
## 语义裁判结果

**分类**: {evaluation.get('classification', 'UNKNOWN')}
**置信度**: {evaluation.get('confidence', 0.0):.2f}
**缓存命中**: {'是' if evaluation.get('cache_hit') else '否'}

### 推理过程
{evaluation.get('reasoning', '无')}
"""

    if evaluation.get('suggested_fix'):
        report += f"\n### 修复建议\n{evaluation['suggested_fix']}\n"

    return report
