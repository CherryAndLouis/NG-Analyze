#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试用例生成Prompt（集成test-verification-helper + traffic verification + command validation）

修改历史：
- v2.0 (2026-04-03): 集成test-verification-helper skill
  - 添加domain自动推断逻辑
  - 调用get_verification_guidance获取验证指导
  - 将验证指导插入到prompt中，提高expected字段质量

- v2.1 (2024-04-13): 集成traffic verification增强 ⭐
  - 添加infer_verification_domain()推断验证领域（15个领域）
  - 添加load_traffic_verification_template()按需加载验证模板
  - 添加format_traffic_verification_guidance()格式化验证指导
  - 在prompt中添加第8条：流量验证原则
  - 支持tester_config字段生成，增强测试用例的业务验证能力
  - 创建traffic_verification_templates.yaml（15个验证领域）
  - 更新Few-shot示例（8个示例，6个带测试仪）

- v2.2 (2024-04-13): 集成command_validator（生成前指导）⭐⭐⭐
  - 在gen_testCase()中导入command_validator
  - 添加get_command_guidance()获取命令格式指导
  - 在prompt中添加第9条：命令格式指导
  - 从cmd_ke数据库检索命令示例和格式
  - AI在知道正确命令格式的情况下生成测试用例


AI_FingerPrint_UUID: 20260403-7nsWX77U
Version: 2.2-command-validation-integrated
"""

import sys
import os
import yaml

# 导入test-verification-helper skill
skill_path = "/home/l18630/.claude/plugins/marketplaces/comware-test-marketplace/plugins/webide-plugin/skills/test-verification-helper/script"
if skill_path not in sys.path:
    sys.path.insert(0, skill_path)

from test_verification_helper import get_verification_guidance
from chat_fun import chat_fun

# 导入command_validator（用于命令格式指导）
try:
    from command_validator import TestCaseValidator
    COMMAND_VALIDATOR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  command_validator导入失败: {e}")
    print(f"   命令格式指导功能将不可用")
    COMMAND_VALIDATOR_AVAILABLE = False

# ===== v2.2准确验证命令集成开始 =====
# 导入v2.2准确验证命令检索器
try:
    from verification_command_retriever import VerificationCommandRetriever
    V2_2_RETRIEVER_AVAILABLE = True
    v2_2_retriever = VerificationCommandRetriever()
    print("✅ v2.2准确验证命令检索器已加载")
except ImportError as e:
    print(f"⚠️  v2.2检索器导入失败: {e}")
    V2_2_RETRIEVER_AVAILABLE = False
    v2_2_retriever = None
# ===== v2.2准确验证命令集成结束 =====

# ⭐ 导入UniversalPressRetriever（2026-04-29新增）
try:
    from universal_press_retriever import UniversalPressRetriever
    PRESS_RETRIEVER_AVAILABLE = True
    press_retriever = UniversalPressRetriever()
    print("✅ Press资料检索器已加载")
except ImportError as e:
    print(f"⚠️  Press资料检索器导入失败: {e}")
    PRESS_RETRIEVER_AVAILABLE = False
    press_retriever = None

# ⭐ 多轮迭代策略配置（2026-04-29新增，与main_testcase.py保持一致）
ROUND_STRATEGY = {
    1: {
        "name": "核心功能测试",
        "target_count": "6-8个",
        "type": "正向测试",
        "focus": [
            "基本功能配置",
            "主要参数配置（如cost-offset、max、not-advertise）",
            "基础验证（配置 + 协议状态 + 路由表）"
        ],
        "exclude": [
            "配置删除",
            "配置冲突",
            "参数遍历",
            "边界值测试"
        ]
    },
    2: {
        "name": "参数遍历和组合测试",
        "target_count": "5-6个",
        "type": "正向测试 + 参数遍历",
        "focus": [
            "其他参数配置（如instance、tag、type）",
            "参数组合测试",
            "完整验证（LSDB + 路由表 + FIB + 流量/ping）"
        ],
        "exclude": [
            "与第1轮重复的测试用例",
            "配置删除",
            "边界值测试"
        ]
    },
    3: {
        "name": "负向和边界测试",
        "target_count": "3-4个",
        "type": "负向测试 + 边界测试",
        "focus": [
            "配置删除",
            "配置冲突",
            "异常输入",
            "边界值验证（在步骤中验证，不是单独用例）"
        ],
        "exclude": [
            "与第1、2轮重复的测试用例",
            "基础功能测试（已在第1轮覆盖）"
        ]
    }
}

# ===== 查找表集成开始 =====
# 加载模块查找表（实现O(1)精准匹配）
MODULE_LOOKUP_TABLE = None
MODULE_LOOKUP_TABLE_AVAILABLE = False

def load_module_lookup_table():
    """
    加载模块查找表

    查找表结构：
    {
      "BGP基础配置": {
        "json_file": "...",
        "yaml_category": "route_protocol",
        "yaml_category_name": "路由协议类",
        "verification_layers": ["配置验证", "协议状态验证", "路由验证", "FIB验证", "流量验证"],
        "tester_required": true,
        "yaml_key": "bgp_basic",
        "md_line": 1056,
        "md_section": "BGP基础配置"
      },
      ...
    }
    """
    global MODULE_LOOKUP_TABLE, MODULE_LOOKUP_TABLE_AVAILABLE

    import json

    lookup_table_file = os.path.join(os.path.dirname(__file__), "module_lookup_table.json")

    if not os.path.exists(lookup_table_file):
        print(f"⚠️  查找表文件不存在: {lookup_table_file}")
        return False

    try:
        with open(lookup_table_file, 'r', encoding='utf-8') as f:
            MODULE_LOOKUP_TABLE = json.load(f)

        MODULE_LOOKUP_TABLE_AVAILABLE = True
        print(f"✅ 模块查找表已加载: {len(MODULE_LOOKUP_TABLE)} 个模块")
        return True

    except Exception as e:
        print(f"⚠️  加载查找表失败: {e}")
        MODULE_LOOKUP_TABLE_AVAILABLE = False
        return False

# 启动时加载查找表
load_module_lookup_table()
# ===== 查找表集成结束 =====


def get_module_info_from_lookup_table(json_file_name: str) -> dict:
    """
    从查找表获取模块信息（O(1)查找）

    参数:
        json_file_name: JSON文件名（如"BGP基础配置.json"）

    返回:
        dict: 模块信息，如果找不到返回None
            {
                'yaml_key': 'bgp_basic',
                'yaml_category': 'route_protocol',
                'yaml_category_name': '路由协议类',
                'verification_layers': ['配置验证', '协议状态验证', ...],
                'tester_required': True,
                'md_section': 'BGP基础配置',
                'md_line': 1056
            }
    """
    if not MODULE_LOOKUP_TABLE_AVAILABLE:
        return None

    # 去掉.json后缀
    module_name = json_file_name.replace('.json', '')

    # 完全匹配（O(1)）
    if module_name in MODULE_LOOKUP_TABLE:
        return MODULE_LOOKUP_TABLE[module_name]

    # 未找到
    return None


def infer_primary_protocol(module: str, module_name_full: str = None, json_file_name: str = None) -> str:
    """
    根据模块名称和文件路径推断主测协议

    策略优先级：
    1. 从JSON文件名提取协议（优先，因为文件名更明确，如"BGP基础配置.json"）
    2. 从章节名称提取协议（fallback）
    3. 默认返回bgp（最后fallback）

    参数:
        module: 模块名称（如"配置向BGP对等体组发送缺省路由"）
        module_name_full: 模块完整路径（如"搭建基本BGP网络/生成BGP路由信息/配置向对等体/对等体组发送缺省路由"）
        json_file_name: JSON文件名（如"BGP基础配置.json"）

    返回:
        str: 协议名称（bgp/ospf/isis/dhcp/nat等）
    """
    import os
    import re

    # ===== 策略1：从JSON文件名提取协议（优先）=====
    if json_file_name:
        # 去掉.json扩展名，保留原始大小写
        file_name = json_file_name.replace('.json', '')

        # 从JSON文件名中提取协议关键词（保留原始大小写，按长度排序）
        protocol_file_mapping = {
            'srv6_te_policy': ['SRv6 TE Policy', 'SRv6 TE', 'srv6 te policy', 'srv6 te'],
            'srv6': ['SRv6', 'srv6', 'SR v6', 'sr v6', 'Segment Routing IPv6', 'segment routing ipv6'],
            'bgp': ['BGP', 'bgp', 'border gateway'],
            'ospf': ['OSPF', 'ospf', '开放最短路径优先'],
            'ospfv3': ['OSPFv3', 'ospfv3', 'OSPF v3', 'ospf v3'],
            'isis': ['ISIS', 'isis', 'IS-IS', 'is-is', '中间系统到中间系统'],
            'gre': ['GRE', 'gre', '通用路由封装'],
            'ipsec': ['IPsec', 'IPSec', 'ipsec', 'ip sec', 'ip安全'],
            'vxlan': ['VXLAN', 'vxlan', '虚拟可扩展局域网'],
            'evpn': ['EVPN', 'evpn', '以太网vpn'],
            'mpls': ['MPLS', 'mpls', '多协议标签交换'],
            'qos': ['QoS', 'qos', '服务质量'],
            'nqa': ['NQA', 'nqa', '网络质量分析'],
            'dhcp': ['DHCP', 'dhcp', '动态主机配置'],
            'bfd': ['BFD', 'bfd', '双向转发检测'],
            'nat': ['NAT', 'nat', '网络地址转换'],
            'acl': ['ACL', 'acl', '访问控制列表', 'access control'],
            'dot1x': ['802.1X', '802.1x', 'dot1x'],
            'nat64': ['NAT64', 'nat64', 'natpt', 'ipv6转换'],
            'vlan': ['VLAN', 'vlan', '虚拟局域网'],
            'arp': ['ARP', 'arp', '地址解析'],
        }

        # 使用大小写不敏感匹配，优先匹配更长的协议名
        file_name_lower = file_name.lower()
        matched_protocol = None
        best_match_length = 0

        for protocol, keywords in protocol_file_mapping.items():
            if any(keyword.lower() in file_name_lower for keyword in keywords):
                # 找到匹配的关键词
                for keyword in keywords:
                    if keyword.lower() in file_name_lower:
                        if len(keyword) > best_match_length:
                            best_match_length = len(keyword)
                            matched_protocol = protocol
                        break

        if matched_protocol:
            print(f"      📂 [策略1] 从JSON文件名识别: '{matched_protocol}' (文件名: '{json_file_name}')")
            return matched_protocol

    # ===== 策略2：从章节名称提取协议（fallback）=====
    module_lower = module.lower()

    # 协议关键词映射（从章节名称）
    protocol_keywords = {
        'bgp': ['bgp', 'border gateway', '对等体', 'peer'],
        'ospf': ['ospf', '开放最短路径优先'],
        'isis': ['isis', 'is-is', '中间系统到中间系统'],
        'rip': ['rip', '路由信息协议'],
        'static_route': ['静态路由', 'static route'],
        'dhcp': ['dhcp', '动态主机配置'],
        'nat': ['nat', '网络地址转换'],
        'acl': ['acl', '访问控制列表', 'access control'],
        'vlan': ['vlan', '虚拟局域网'],
        'stp': ['stp', '生成树', 'spanning tree'],
        'lacp': ['lacp', '链路聚合'],
        'mpls': ['mpls', '多协议标签交换'],
        'srv6': ['srv6', 'sr v6', 'segment routing ipv6'],
        'mpls_te': ['mpls te', '流量工程', 'traffic engineering'],
        'arp': ['arp', '地址解析'],
    }

    # 按优先级检查（精确匹配优先）
    for protocol, keywords in protocol_keywords.items():
        if any(keyword in module_lower for keyword in keywords):
            print(f"      📋 [策略2] 从章节名称识别: '{protocol}' (章节: '{module}')")
            return protocol

    # ===== 策略3：默认返回bgp（最后fallback）=====
    print(f"      ⚠️  [策略3] 无法识别协议，使用默认: 'bgp'")
    return 'bgp'


def load_base_config_template(protocol: str) -> dict:
    """
    按需加载协议特定的base_config模板

    参数:
        protocol: 协议名称（bgp/ospf/isis等）

    返回:
        dict: 协议模板（包含principle、required_fields、minimal_example、forbidden）
    """
    template_file = "/home/h16540/project/h16540/base_config_templates.yaml"

    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            templates = yaml.safe_load(f)

        # 获取协议特定模板，如果不存在则使用默认模板
        template = templates.get('templates', {}).get(protocol.lower(),
                                      templates.get('templates', {}).get('default', {}))

        return template

    except FileNotFoundError:
        print(f"⚠️  base_config_templates.yaml未找到，使用默认模板")
        # 返回默认模板
        return {
            'principle': '只包含测试功能必需的配置，避免添加无关协议',
            'required_fields': ['interface_address'],
            'minimal_example': '接口{interface}配置IP地址{ip}',
            'forbidden': ['非必需的高级协议']
        }
    except Exception as e:
        print(f"⚠️  加载base_config模板失败: {e}")
        return {
            'principle': '只包含测试功能必需的配置，避免添加无关协议',
            'required_fields': ['interface_address'],
            'minimal_example': '接口{interface}配置IP地址{ip}',
            'forbidden': ['非必需的高级协议']
        }


def infer_domain_from_module(module: str) -> str:
    """
    根据模块名称推断网络领域

    参数:
        module: 模块名称（如"配置IS-IS发布缺省路由"）

    返回:
        domain: 领域名称（routing/l2_switch/security/mpls/wan/ip_service）
    """
    module_lower = module.lower()

    # 路由协议领域
    routing_keywords = [
        "isis", "ospf", "bgp", "rip", "路由", "routing",
        "邻居", "peer", "路由聚合", "route"
    ]

    # 二层交换领域
    l2_switch_keywords = [
        "vlan", "mac", "stp", "生成树", "二层", "l2",
        "交换", "switch", "桥接"
    ]

    # 安全领域
    security_keywords = [
        "acl", "安全", "security", "包过滤", "packet-filter",
        "防火墙", "firewall", "策略"
    ]

    # MPLS领域
    mpls_keywords = [
        "mpls", "srv6", "te policy", "隧道", "tunnel", "label"
    ]

    # WAN领域
    wan_keywords = [
        "ppp", "hdlc", "wan", "广域网", "拨号"
    ]

    # IP服务领域
    ip_service_keywords = [
        "dhcp", "nat", "ip服务", "dns", "地址分配"
    ]

    # 按优先级检查（路由协议优先级最高，因为最常用）
    if any(keyword in module_lower for keyword in routing_keywords):
        return "routing"
    elif any(keyword in module_lower for keyword in l2_switch_keywords):
        return "l2_switch"
    elif any(keyword in module_lower for keyword in security_keywords):
        return "security"
    elif any(keyword in module_lower for keyword in mpls_keywords):
        return "mpls"
    elif any(keyword in module_lower for keyword in wan_keywords):
        return "wan"
    elif any(keyword in module_lower for keyword in ip_service_keywords):
        return "ip_service"
    else:
        # 默认返回routing（因为IS-IS/BGP等路由协议最常见）
        return "routing"


def calculate_similarity(text1: str, text2: str) -> float:
    """
    计算两个文本的相似度（基于关键词重叠）

    使用Jaccard相似度算法

    参数:
        text1: 文本1（如模块名称）
        text2: 文本2（如步骤描述）

    返回:
        相似度值（0.0-1.0）

    示例:
        calculate_similarity("配置OSPFv3区域间路由聚合", "配置ABR路由聚合")
        -> 0.6 (高相似度)
    """
    import re

    def extract_keywords(text):
        """从文本中提取关键词（中文+英文）"""
        # 移除标点符号
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)

        # 提取中文字符
        keywords = []
        for char in text:
            if '\u4e00' <= char <= '\u9fff':  # 中文字符范围
                keywords.append(char)

        # 提取英文单词和连字符组合
        words = re.findall(r'[a-zA-Z0-9-]+', text)
        keywords.extend(words)

        return set(keywords)

    keywords1 = extract_keywords(text1)
    keywords2 = extract_keywords(text2)

    if not keywords1 or not keywords2:
        return 0.0

    # 计算Jaccard相似度：交集 / 并集
    intersection = keywords1 & keywords2
    union = keywords1 | keywords2

    return len(intersection) / len(union) if union else 0.0


def extract_key_commands_from_fundesc(module_name: str, fundesc: str,
                                      min_similarity: float = 0.25,
                                      max_commands: int = 5) -> list:
    """
    从funDes中提取多个核心命令（让功能生效的命令）

    识别策略：
    1. 提取配置步骤中的所有步骤（描述+命令）
    2. 排除"进入xxx视图"的辅助步骤
    3. 计算剩余步骤描述与模块名称的相似度
    4. 选择相似度 >= 阈值的所有步骤
    5. 提取这些步骤中的第一个粗体命令
    6. 按相似度排序，返回前N个命令

    参数:
        module_name: 模块名称（如"配置OSPFv3区域间路由聚合"）
        fundesc: 功能描述（配置JSON的content字段）
        min_similarity: 最小相似度阈值（默认0.25）
        max_commands: 最多提取的命令数（默认5）

    返回:
        核心命令列表，按相似度排序

        例如: ['abr-summary']
        例如: ['import-route', 'default tag', 'filter-policy']

    示例:
        extract_key_commands_from_fundesc(
            "配置OSPFv3区域间路由聚合",
            "#### 配置步骤\n(4) 配置ABR路由聚合。\n**abr-summary** ..."
        )
        -> ['abr-summary']
    """
    import re

    # 提取配置步骤部分
    if '#### 配置步骤' not in fundesc:
        return []

    config_section = fundesc.split('#### 配置步骤')[1][:1500]

    # 提取所有步骤: (数字) 描述\n...命令...
    step_pattern = r'\((\d+)\)\s+([^\n]+)\n'
    steps = re.findall(step_pattern, config_section)

    if not steps:
        return []

    # 分析每个步骤
    step_results = []

    for step_num, step_desc in steps:
        # 排除辅助步骤（进入视图的步骤）
        if '进入' in step_desc and '视图' in step_desc:
            continue

        # 计算步骤描述与模块名称的相似度
        similarity = calculate_similarity(module_name, step_desc)

        # 只保留相似度 >= 阈值的步骤
        if similarity < min_similarity:
            continue

        # 提取该步骤后的第一个粗体命令
        step_marker = f"({step_num}) "
        step_start = config_section.find(step_marker)

        if step_start == -1:
            continue

        # 找到该步骤的内容范围（到下一个步骤或结束）
        next_step_start = len(config_section)
        for next_num in range(int(step_num) + 1, 10):
            next_marker = f"({next_num}) "
            pos = config_section.find(next_marker, step_start)
            if pos != -1:
                next_step_start = pos
                break

        step_content = config_section[step_start:next_step_start]

        # 提取粗体命令（只提取第一个，排除参数）
        # 匹配 **command** 其中command可以包含空格和连字符
        bold_cmds = re.findall(r'\*\*([a-zA-Z0-9- ]+?)\*\*', step_content)

        if bold_cmds:
            # 取第一个命令（通常是核心命令）
            command = bold_cmds[0].strip()

            # 验证：命令不能太短，不能是参数名
            if len(command) >= 3 and not command.startswith('*'):
                step_results.append({
                    'command': command,
                    'similarity': similarity,
                    'step_desc': step_desc,
                    'step_num': step_num
                })

    # 按相似度排序（从高到低）
    step_results.sort(key=lambda x: x['similarity'], reverse=True)

    # 只返回前N个命令
    commands = [item['command'] for item in step_results[:max_commands]]

    return commands


def retrieve_command_knowledge_from_press(module: str, fundesc: str, press_command_json: str = None) -> str:
    """
    从Press命令手册JSON中检索相关命令和参数信息（方案B++）

    参数:
        module: 模块名称（如"配置OSPFv3区域间路由聚合"）
        fundesc: 功能描述（配置JSON的content字段）
        press_command_json: Press命令手册JSON文件路径（用户入参，可选）

    返回:
        命令参数指导字符串
    """
    if not PRESS_RETRIEVER_AVAILABLE or not press_command_json:
        return ""

    try:
        # ⭐ 如果用户指定了press_command_json，从命令JSON中检索
        print(f"🔍 从命令手册检索参数: {press_command_json}")

        # 从funDes中提取核心命令（方案B++）
        key_commands = extract_key_commands_from_fundesc(
            module_name=module,
            fundesc=fundesc,
            min_similarity=0.25,  # 相似度阈值
            max_commands=5        # 最多提取5个命令
        )

        if not key_commands:
            print(f"   ⚠️  未能从funDes中提取核心命令")
            return ""

        print(f"   ✅ 从funDes提取核心命令: {key_commands}")

        # 使用多个核心命令依次检索
        all_knowledge = []
        for command in key_commands:
            command_knowledge = press_retriever.retrieve_from_json_file(
                json_file_path=press_command_json,
                keyword=command
            )
            if command_knowledge:
                print(f"   ✅ 命令'{command}'检索到{len(command_knowledge)}条结果")
                all_knowledge.extend(command_knowledge)

                # 限制总结果数（避免检索过多）
                if len(all_knowledge) >= 3:
                    break
            else:
                print(f"   ⚠️  命令'{command}'未检索到结果")

        if not all_knowledge:
            print(f"   ⚠️  所有核心命令都未检索到结果")
            return ""

        # 构建指导字符串（完整注入，不截取）
        guidance = f"\n**【命令参数指导】**（来自Press命令手册，已检索{len(all_knowledge)}条）：\n"
        for item in all_knowledge[:3]:  # 最多显示3条
            guidance += f"- {item['content']}\n"  # ⭐ 完整注入，不截取
            guidance += f"  来源：{item['title']}\n"

        total_chars = sum(len(item['content']) for item in all_knowledge[:3])
        print(f"✅ 检索到命令参数知识（共{len(all_knowledge)}条，{total_chars}字符）")
        return guidance

    except Exception as e:
        print(f"⚠️ 命令参数检索失败: {e}")
        return ""


def get_round_requirements(round_num, max_cases=None):
    """
    根据轮次返回测试用例数量要求（分批生成优化）

    参数:
        round_num: 当前轮次（1/2/3）
        max_cases: 手动指定的最大测试用例数（可选）

    返回:
        str: 测试用例数量要求的文本描述
    """
    if max_cases:
        # 使用手动指定的数量
        return f"""
   ⚠️ 本轮要求：生成{max_cases}个测试用例
   ⚠️ 质量优先：每个测试用例只测试一个功能点，2-3步结构，多维度验证
   ⚠️ 覆盖核心功能点，确保测试用例的准确性和可执行性
"""

    if round_num == 1:
        return """
   ⚠️ 第1轮要求：生成8-12个测试用例（覆盖核心功能点）
   ⚠️ 质量优先：每个测试用例只测试一个功能点，不同参数组合生成不同测试用例
   ⚠️ 结构简化：2-3步结构（配置下发 → 功能验证 → 边界测试），多维度验证（表项+流量）
   ⚠️ 覆盖范围：
     - 不同参数组合生成不同测试用例（不做参数遍历）
     - 不同协议类型（TCP、UDP、ICMP等）
     - 不同配置场景（单一配置、多个配置）
     - 流量验证（发送TCP/UDP流量，验证表项和流量统计）
   ⚠️ 不要做配置删除恢复、不做组合操作（在teardown中统一清理）
"""
    elif round_num == 2:
        return """
   ⚠️ 第2轮要求：生成5-8个测试用例（补充功能）
   ⚠️ 根据上一轮的审计反馈，补充遗漏的功能点
   ⚠️ 覆盖范围：
     - 上一轮未覆盖的重要参数（作为独立测试用例）
     - 上一轮未覆盖的地址族（IPv6、组播、VPN）
     - 特殊场景（负向测试、边界值、会话限制）
     - 不同配置模式的组合
   ⚠️ 避免与上一轮测试用例重复
"""
    elif round_num == 3:
        return """
   ⚠️ 第3轮要求：生成3-5个测试用例（完善覆盖）
   ⚠️ 根据前两轮的审计反馈，补充剩余的遗漏功能点
   ⚠️ 覆盖范围：
     - 边缘案例和极端参数值（作为独立测试用例）
     - 复杂配置场景
     - 性能测试（会话数限制、吞吐量等，如需要）
     - 异常场景测试
   ⚠️ 只在有明确遗漏功能时生成
"""
    else:
        return f"""
   ⚠️ 第{round_num}轮要求：生成3-5个测试用例
   ⚠️ 继续补充遗漏的功能点
   ⚠️ 优先级：根据审计反馈确定
"""


def get_round_strategy(round_num):
    """
    根据轮次返回本轮的策略和目标（使用ROUND_STRATEGY配置）

    参数:
        round_num: 当前轮次（1/2/3）

    返回:
        str: 本轮策略和目标的文本描述
    """
    # ⭐ 使用ROUND_STRATEGY配置（2026-04-29更新）
    strategy = ROUND_STRATEGY.get(round_num, {})

    if not strategy:
        return f"""
   ⭐ **第{round_num}轮策略**
   - 根据审计反馈确定测试用例类型
"""

    focus_list = "\n".join([f"     - {item}" for item in strategy.get("focus", [])])
    exclude_list = "\n".join([f"     - ❌ {item}" for item in strategy.get("exclude", [])])

    return f"""
   ⭐ **第{round_num}轮策略：{strategy['name']}**

   **目标**：
   - 生成{strategy['target_count']}{strategy['name']}
   - 测试类型：{strategy['type']}

   **重点关注**：
{focus_list}

   **明确排除**：
{exclude_list}

   **成功标准**：
   - 所有测试用例符合本轮类型要求
   - 避免生成明确排除的测试用例类型
"""


def get_round_type_distribution(round_num):
    """
    根据轮次返回测试用例类型分配（使用ROUND_STRATEGY配置）

    参数:
        round_num: 当前轮次（1/2/3）

    返回:
        str: 类型分配的文本描述
    """
    # ⭐ 使用ROUND_STRATEGY配置（2026-04-29更新）
    strategy = ROUND_STRATEGY.get(round_num, {})

    if not strategy:
        return f"""
   - 第{round_num}轮：根据审计反馈确定测试用例类型
"""

    return f"""
   - 第{round_num}轮：{strategy['type']}
   - 重点：{"、".join(strategy.get('focus', [])[:3])}等
   - 排除：{"、".join(strategy.get('exclude', [])[:3])}等
"""


def infer_verification_domain(module: str) -> str:
    """
    根据模块名称推断验证领域

    参数:
        module: 模块名称（如"配置BGP路由聚合"）

    返回:
        str: 验证领域（15个领域之一，或"default"）

    优先级:
        1. 路由协议类（bgp/ospf/isis/rip）
        2. IP服务类（nat/dhcp/arp/acl）
        3. 流量工程类（mpls/srmpls_te/srv6_te/ipsec）
        4. QoS和性能类（qos/performance/convergence）
        5. 默认返回"basic"
    """
    module_lower = module.lower()

    # 验证领域关键词映射（按检查顺序排序，具体领域优先）
    domain_keywords = {
        # 高级功能（P2）- 必须放在最前面，优先匹配具体关键词
        'srmpls_te': ['sr-mpls te', 'srmpls te', 'sr-mpls'],  # 具体关键词
        'srv6_te': ['srv6 te', 'sr v6 te', 'srv6'],  # 具体关键词
        'performance': ['rfc2544', '性能测试', '吞吐量测试'],  # 具体关键词
        'convergence': ['收敛时间', '收敛测试', 'convergence', '切换时间'],  # 具体关键词

        # 路由协议类（P0）- 基础协议放后面
        'bgp': ['bgp', 'border gateway'],  # 不包含'收敛时间'
        'ospf': ['ospf', '开放最短路径优先'],
        'isis': ['isis', 'is-is', '中间系统到中间系统'],
        'rip': ['rip', '路由信息协议'],

        # IP服务类（P0）
        'nat': ['nat', '网络地址转换', 'easy ip', 'pat'],
        'dhcp': ['dhcp', '动态主机配置'],
        'nqa': ['nqa', '网络质量分析', '网络质量'],  # NQA使用NQA Client，不需要测试仪
        'arp': ['arp', '地址解析'],
        'acl': ['acl', '访问控制列表', 'access control'],

        # 流量工程类（P1）
        'mpls': ['mpls', '多协议标签交换'],  # 不包含'sr-mpls'
        'qos': ['qos', '服务质量', 'quality of service'],
        'ipsec': ['ipsec', 'ip sec', 'ip安全', 'ipsec隧道'],
    }

    # 按优先级检查
    for domain, keywords in domain_keywords.items():
        if any(keyword in module_lower for keyword in keywords):
            return domain

    # 默认返回basic（基础验证）
    return 'basic'


# ===== 场景识别函数（2026-04-27新增）=====

def identify_scenario(module_name: str) -> dict:
    """
    识别场景并返回验证需求（提取的场景识别逻辑，供多个函数调用）

    参数:
        module_name: 模块名称

    返回:
        dict: {
            'requires_full_verification': bool,  # 是否需要完整验证（测试仪）
            'matched_scenario': str,  # 匹配的场景名称
            'scenario_keywords': dict  # 场景关键词
        }

    更新: 2026-04-27 - 提取为独立函数，供need_tester()和get_verification_method()调用
    """
    import yaml
    import os

    # 加载domain_features.yaml
    domain_features_file = os.path.join(os.path.dirname(__file__), "domain_features.yaml")
    direct_route_scenarios = []

    try:
        with open(domain_features_file, 'r', encoding='utf-8') as f:
            domain_config = yaml.safe_load(f)
            # 提取路由协议的5大场景
            if 'domains' in domain_config and '路由协议' in domain_config['domains']:
                direct_route_scenarios = domain_config['domains']['路由协议'].get('direct_route_verification_scenarios', [])
                print(f"      ✅ [场景识别] 已加载domain_features.yaml，找到{len(direct_route_scenarios)}个直连路由验证场景")
    except Exception as e:
        print(f"      ⚠️  [场景识别] 加载domain_features.yaml失败: {e}")

    # 场景识别：检查是否属于5大场景
    requires_full_verification = False
    matched_scenario = None

    if direct_route_scenarios:
        # 定义场景关键词（用于识别module_name）
        scenario_keywords = {
            "基础协议直连路由验证": ["基础", "basic", "默认路由", "default route", "邻居建立", "peer", "neighbor"],
            "ECMP场景直连路由验证": ["ecmp", "等价", "等价路由", "负载均衡", "load balancing"],
            "FRR场景直连路由验证": ["frr", "快速重路由", "备份", "fast reroute", "快速重路由"],
            "GR场景直连路由验证": ["gr", "优雅重启", "graceful restart", "graceful"],
            "NSR场景直连路由验证": ["nsr", "非停止路由", "non-stop routing", "无停止路由"]
        }

        for scenario in direct_route_scenarios:
            scenario_name = scenario.get('scenario', '')
            protocols = scenario.get('protocols', [])

            # 检查协议是否匹配（不区分大小写）
            protocol_match = any(protocol.lower() in module_name.lower() for protocol in protocols)

            # 检查场景关键词是否匹配
            keywords = scenario_keywords.get(scenario_name, [])
            scenario_match = any(kw.lower() in module_name.lower() for kw in keywords)

            if protocol_match and scenario_match:
                requires_full_verification = True
                matched_scenario = scenario_name
                print(f"      ✅ [场景识别] 匹配到场景: {scenario_name} → 需要测试仪验证")
                break

        if not matched_scenario:
            # 检查是否是路由协议相关的（但不是5大场景）
            route_protocols = ['bgp', 'ospf', 'ospfv3', 'isis', 'rip', 'is-is']
            is_route_protocol = any(proto in module_name.lower() for proto in route_protocols)

            if is_route_protocol:
                print(f"      ⚠️  [场景识别] 路由协议模块，但不属于5大场景 → 使用ping/display验证")
                print(f"         提示: 5大场景包括基础协议、ECMP、FRR、GR、NSR（不包括路由聚合）")

    return {
        'requires_full_verification': requires_full_verification,
        'matched_scenario': matched_scenario
    }


# ===== v2.0的3个核心算法实现开始 =====

def need_tester(module_name: str, json_file_name: str = None, module_config: dict = None) -> dict:
    """
    v2.0算法1：判断模块是否需要测试仪（增强版 - 返回详细需求）

    参数:
        module_name: 模块名称（如"开启并配置NQA服务器"）
        json_file_name: JSON文件名（如"BGP基础配置.json"）- 优先使用
        module_config: 模块配置（可选，用于更精确的判断）

    返回:
        dict: {
            'need_tester': True/False/None,  # True:必须需要, False:不需要, None:可选
            'tester_required': bool,  # 向后兼容字段（True/False）
            'min_ports': int,  # 最少需要几个测试仪端口
            'port_purpose': str,  # 端口用途说明
            'protocol_emulation': bool  # 是否需要协议仿真
        }

    来源: INTELLIGENT_VERIFICATION_DECISION_SYSTEM_V2.0.md
    更新: v2.1 - 增强返回详细的测试仪需求
    """
    import yaml
    import os

    # ===== 协议测试仪需求详细配置 =====
    PROTOCOL_TESTER_REQUIREMENTS = {
        # 路由协议类 - 需要双向L3流量验证
        'bgp': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'L3双向流量验证：1个端口发包到DUT，1个端口收包验证路由转发',
            'protocol_emulation': False  # 使用H3C设备对仿，不需要测试仪协议仿真
        },
        'ospf': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'L3双向流量验证：1个端口发包到DUT，1个端口收包验证路由转发',
            'protocol_emulation': False
        },
        'ospfv3': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'L3双向流量验证：1个端口发包到DUT，1个端口收包验证路由转发',
            'protocol_emulation': False
        },
        'isis': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'L3双向流量验证：1个端口发包到DUT，1个端口收包验证路由转发',
            'protocol_emulation': False
        },
        'rip': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'L3双向流量验证：1个端口发包到DUT，1个端口收包验证路由转发',
            'protocol_emulation': False
        },

        # 隧道与MPLS类 - 需要双向流量验证+抓包
        'mpls': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'MPLS标签验证：入口抓包验证标签压入，出口抓包验证标签弹出',
            'protocol_emulation': False
        },
        'mpls_te': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'MPLS TE流量工程验证：验证流量沿指定路径转发',
            'protocol_emulation': True
        },
        'mpls_ldp': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'LDP标签分发验证：验证标签正确分发和流量转发',
            'protocol_emulation': False
        },
        'srv6': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'SRv6 SID验证：验证SRv6封装和解封装',
            'protocol_emulation': False
        },
        'srv6_te_policy': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'SRv6 TE Policy验证：验证流量沿SRv6路径转发',
            'protocol_emulation': True
        },
        'gre': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'GRE隧道验证：验证隧道封装和解封装',
            'protocol_emulation': False
        },
        'ipsec': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'IPsec隧道验证：验证加密/解密和隧道建立',
            'protocol_emulation': True
        },
        'vxlan': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'VXLAN验证：验证VXLAN封装和VXLAN网关功能',
            'protocol_emulation': False
        },
        'evpn': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'EVPN验证：验证EVPN MAC路由和流量转发',
            'protocol_emulation': False
        },

        # IP服务类
        'nat': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': 'NAT转换验证：内网端口发包，外网端口抓包验证地址转换',
            'protocol_emulation': False
        },
        'dhcp': {
            'need_tester': True,
            'min_ports': 1,
            'port_purpose': 'DHCP协议仿真：使用测试仪作为DHCP Client验证地址分配',
            'protocol_emulation': True
        },
        'dhcpv6': {
            'need_tester': True,
            'min_ports': 1,
            'port_purpose': 'DHCPv6协议仿真：使用测试仪作为DHCPv6 Client验证地址分配',
            'protocol_emulation': True
        },

        # 可选测试仪的协议
        'acl': {
            'need_tester': None,
            'min_ports': 1,
            'port_purpose': 'ACL过滤验证：发送流量验证permit/deny规则',
            'protocol_emulation': False
        },
        'qos': {
            'need_tester': None,
            'min_ports': 1,
            'port_purpose': 'QoS验证：发送多流验证队列调度和带宽限制',
            'protocol_emulation': False
        },
        'arp': {
            'need_tester': None,
            'min_ports': 1,
            'port_purpose': 'ARP验证：发送ARP报文验证地址解析',
            'protocol_emulation': False
        },
        'bfd': {
            'need_tester': None,
            'min_ports': 1,
            'port_purpose': 'BFD验证：验证BFD会话建立和检测',
            'protocol_emulation': False
        },
        'vrrp': {
            'need_tester': None,
            'min_ports': 1,
            'port_purpose': 'VRRP验证：验证VRRP主备切换',
            'protocol_emulation': False
        },
        'pim': {
            'need_tester': True,
            'min_ports': 2,
            'port_purpose': '组播流量验证：验证PIM组播路由和流量转发',
            'protocol_emulation': False
        },

        # 不需要测试仪的协议
        'nqa': {
            'need_tester': False,
            'min_ports': 0,
            'port_purpose': 'NQA使用设备内置的NQA Client，不需要外部测试仪',
            'protocol_emulation': False
        },
        'ssh': {
            'need_tester': False,
            'min_ports': 0,
            'port_purpose': 'SSH是管理协议，不需要测试仪',
            'protocol_emulation': False
        },
        'netconf': {
            'need_tester': False,
            'min_ports': 0,
            'port_purpose': 'NETCONF是管理协议，不需要测试仪',
            'protocol_emulation': False
        },
        'grpc': {
            'need_tester': False,
            'min_ports': 0,
            'port_purpose': 'gRPC是管理协议，不需要测试仪',
            'protocol_emulation': False
        },
        'aaa': {
            'need_tester': False,
            'min_ports': 0,
            'port_purpose': 'AAA是认证协议，不需要测试仪',
            'protocol_emulation': False
        },
    }

    # 辅助函数：创建标准返回格式
    def make_tester_requirement(need_tester, min_ports=0, port_purpose='', protocol_emulation=False):
        """创建标准返回格式的dict"""
        return {
            'need_tester': need_tester,
            'tester_required': bool(need_tester) if need_tester is not None else False,  # 向后兼容
            'min_ports': min_ports,
            'port_purpose': port_purpose,
            'protocol_emulation': protocol_emulation
        }

    # ===== 策略1：从JSON文件名提取协议（优先）=====
    if json_file_name:
        # 去掉.json扩展名，保留原始大小写
        file_name = json_file_name.replace('.json', '')
        file_name_lower = file_name.lower()  # 用于大小写不敏感匹配

        # 协议关键词映射（保留原始大小写）
        protocol_file_mapping = {
            'bgp': ['BGP', 'bgp', 'border gateway'],
            'ospf': ['OSPF', 'ospf', '开放最短路径优先'],
            'ospfv3': ['OSPFv3', 'ospfv3', 'OSPF v3', 'ospf v3'],
            'isis': ['ISIS', 'isis', 'IS-IS', 'is-is', '中间系统到中间系统'],
            'rip': ['RIP', 'rip', '路由信息协议'],
            'static_route': ['静态路由', 'static route'],
            'dhcp': ['DHCP', 'dhcp', '动态主机配置'],
            'dhcpv6': ['DHCPv6', 'dhcpv6'],
            'nat': ['NAT', 'nat', '网络地址转换'],
            'acl': ['ACL', 'acl', '访问控制列表', 'access control'],
            'vlan': ['VLAN', 'vlan', '虚拟局域网'],
            'stp': ['STP', 'stp', '生成树', 'spanning tree'],
            'rstp': ['RSTP', 'rstp', '快速生成树'],
            'mstp': ['MSTP', 'mstp', '多生成树'],
            'lacp': ['LACP', 'lacp', '链路聚合'],
            'mpls': ['MPLS', 'mpls', '多协议标签交换'],
            'mpls_te': ['MPLS TE', 'mpls te', '流量工程', 'traffic engineering'],
            'mpls_ldp': ['MPLS LDP', 'mpls ldp', '标签分发协议', 'LDP'],
            'srv6': ['SRv6', 'srv6', 'SR v6', 'sr v6', 'Segment Routing IPv6', 'segment routing ipv6'],
            'srv6_te_policy': ['SRv6 TE Policy', 'SRv6 TE', 'srv6 te policy', 'srv6 te'],
            'gre': ['GRE', 'gre', '通用路由封装'],
            'ipsec': ['IPsec', 'IPSec', 'ipsec', 'ip sec', 'ip安全'],
            'vxlan': ['VXLAN', 'vxlan', '虚拟可扩展局域网'],
            'evpn': ['EVPN', 'evpn', '以太网vpn'],
            'qos': ['QoS', 'qos', '服务质量', 'quality of service'],
            'nqa': ['NQA', 'nqa', '网络质量分析'],
            'bfd': ['BFD', 'bfd', '双向转发检测'],
            'vrrp': ['VRRP', 'vrrp', '虚拟路由器冗余协议'],
            'ldp': ['LDP', 'ldp', '标签分发协议'],
            'ssh': ['SSH', 'ssh'],
            'aaa': ['AAA', 'aaa'],
            'radius': ['RADIUS', 'radius'],
            '802.1x': ['802.1X', '802.1x', 'dot1x'],
            'arp': ['ARP', 'arp', '地址解析'],
            'pim': ['PIM', 'pim', '组播', 'Protocol Independent Multicast', 'protocol independent multicast'],
        }

        # 从JSON文件名中提取匹配的协议关键词（大小写不敏感匹配）
        # 优先匹配更长的协议名（如"SRv6 TE Policy"优先于"SRv6"）
        matched_protocol = None
        best_match_length = 0

        for protocol, keywords in protocol_file_mapping.items():
            if any(keyword.lower() in file_name_lower for keyword in keywords):
                # 找到匹配的关键词
                for keyword in keywords:
                    if keyword.lower() in file_name_lower:
                        if len(keyword) > best_match_length:
                            best_match_length = len(keyword)
                            matched_protocol = protocol
                        break

        if matched_protocol:
            print(f"      📂 [v2.0策略1] 从JSON文件名识别: '{matched_protocol}' (文件名: '{json_file_name}')")

            # 如果协议有详细配置，使用详细配置
            if matched_protocol in PROTOCOL_TESTER_REQUIREMENTS:
                req = PROTOCOL_TESTER_REQUIREMENTS[matched_protocol]

                # ⭐ 新增（2026-04-27）：检查是否是路由协议，应用场景识别结果
                route_protocols = ['bgp', 'ospf', 'ospfv3', 'isis', 'rip', 'is-is']
                if matched_protocol in route_protocols:
                    # 路由协议：调用场景识别函数
                    scenario_result = identify_scenario(module_name)

                    print(f"      ✓ [场景识别应用] 路由协议'{matched_protocol}'，场景：{scenario_result['matched_scenario']}")

                    if scenario_result['requires_full_verification']:
                        # 属于5大场景，需要测试仪
                        print(f"      ✓ 返回详细需求（需要测试仪）: {req['min_ports']}个端口, {req['port_purpose']}")
                        return make_tester_requirement(
                            need_tester=True,
                            min_ports=req['min_ports'],
                            port_purpose=req['port_purpose'],
                            protocol_emulation=req['protocol_emulation']
                        )
                    else:
                        # 不属于5大场景，不需要测试仪（使用ping/display验证）
                        print(f"      ✓ 返回详细需求（不需要测试仪）: 0个端口, 使用ping/display验证")
                        print(f"         提示: 已覆盖PROTOCOL_TESTER_REQUIREMENTS中的need_tester设置")
                        return make_tester_requirement(
                            need_tester=False,
                            min_ports=0,
                            port_purpose='不需要测试仪（使用ping/display验证）',
                            protocol_emulation=False
                        )
                else:
                    # 非路由协议：使用原始配置
                    print(f"      ✓ 返回详细需求: {req['min_ports']}个端口, {req['port_purpose']}")
                    return make_tester_requirement(
                        need_tester=req['need_tester'],
                        min_ports=req['min_ports'],
                        port_purpose=req['port_purpose'],
                        protocol_emulation=req['protocol_emulation']
                    )
            else:
                # 如果没有详细配置，使用默认逻辑
                print(f"      ⚠️  协议'{matched_protocol}'没有详细配置，使用默认逻辑")
                must_require_protocols = ['bgp', 'ospf', 'ospfv3', 'isis', 'rip', 'mpls', 'srv6', 'srv6_te_policy', 'gre', 'ipsec', 'vxlan', 'evpn']
                not_require_protocols = ['nqa', 'ssh', 'netconf', 'grpc', 'aaa']
                if matched_protocol in must_require_protocols:
                    return make_tester_requirement(True, min_ports=2, port_purpose='L3双向流量验证')
                elif matched_protocol in not_require_protocols:
                    return make_tester_requirement(False, min_ports=0, port_purpose='不需要测试仪')
                else:
                    return make_tester_requirement(None, min_ports=1, port_purpose='可选测试仪')
    
    module_lower = module_name.lower()

    # 加载intelligent_verification_templates.yaml
    yaml_file = os.path.join(os.path.dirname(__file__), "intelligent_verification_templates.yaml")

    try:
        with open(yaml_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 遍历11大类，查找模块所属类别
        if config and 'module_categories' in config:
            for category_id, category_config in config['module_categories'].items():
                if isinstance(category_config, dict) and 'modules' in category_config:
                    # 检查模块是否属于该类别
                    for module in category_config['modules']:
                        if module.lower() in module_lower:
                            # 返回该类别的测试仪需求
                            tester_required = category_config.get('tester_required')
                            # 根据tester_required返回详细需求
                            if tester_required is True:
                                return make_tester_requirement(True, min_ports=2, port_purpose='L3流量验证')
                            elif tester_required is False:
                                return make_tester_requirement(False, min_ports=0, port_purpose='不需要测试仪')
                            else:
                                return make_tester_requirement(None, min_ports=1, port_purpose='可选测试仪')

                # 检查特殊情况
                if isinstance(category_config, dict) and 'special_cases' in category_config:
                    for case_name, case_config in category_config['special_cases'].items():
                        if case_name.lower() in module_lower:
                            tester_required = case_config.get('tester_required')
                            if tester_required is True:
                                return make_tester_requirement(True, min_ports=2, port_purpose='L3流量验证')
                            elif tester_required is False:
                                return make_tester_requirement(False, min_ports=0, port_purpose='不需要测试仪')
                            else:
                                return make_tester_requirement(None, min_ports=1, port_purpose='可选测试仪')

    except Exception as e:
        print(f"⚠️  加载intelligent_verification_templates.yaml失败: {e}")
        print(f"使用默认判断逻辑")

    # ===== 默认判断逻辑（基于关键词） =====

    # 必须需要测试仪的模块
    must_require_keywords = [
        'bgp', 'ospf', 'isis', 'ip路由', '路由策略',  # 路由协议
        'ip转发', '快速转发', 'ipv6快速转发', '邻接表',  # 转发平面
        'nat',  # NAT
        'gre', 'ipsec', 'vxlan', 'srv6', 'mpls', 'evpn',  # 隧道协议
        'qos',  # QoS
        'dhcp',  # v2.2修正点3：DHCP需要测试仪
    ]

    for keyword in must_require_keywords:
        if keyword in module_lower:
            return make_tester_requirement(True, min_ports=2, port_purpose='L3双向流量验证')

    # 不需要测试仪的模块
    not_require_keywords = [
        'nqa',  # NQA本身是测试工具
        'ssh', 'netconf', 'grpc', 'ssl vpn',  # 管理协议
        '以太网接口', 'flexe接口', '接口批量',  # 接口类
        'aaa',  # AAA
    ]

    for keyword in not_require_keywords:
        if keyword in module_lower:
            return make_tester_requirement(False, min_ports=0, port_purpose='不需要测试仪')

    # 可选测试仪的模块
    optional_keywords = [
        '802.1x', 'mac认证', 'portal', 'web认证',  # 二层协议
        'mac地址表', '链路聚合', 'm-lag', '端口安全',  # 二层功能
        'acl', '安全策略', '会话管理', 'apr', '安全域',  # 安全策略
        'bfd',  # BFD
        'arp',  # ARP
    ]

    for keyword in optional_keywords:
        if keyword in module_lower:
            return make_tester_requirement(None, min_ports=1, port_purpose='可选测试仪')

    # 默认：不需要测试仪
    return make_tester_requirement(False, min_ports=0, port_purpose='默认：不需要测试仪')


def get_verification_layers(module_name: str) -> list:
    """
    v2.0算法2：返回验证层次

    参数:
        module_name: 模块名称（如"开启并配置NQA服务器"）

    返回:
        list: 验证层次列表（如['配置验证', '协议状态验证', '路由验证', 'FIB验证', '流量验证']）

    来源: INTELLIGENT_VERIFICATION_DECISION_SYSTEM_V2.0.md
    """
    import yaml
    import os

    module_lower = module_name.lower()

    # 加载intelligent_verification_templates.yaml
    yaml_file = os.path.join(os.path.dirname(__file__), "intelligent_verification_templates.yaml")

    try:
        with open(yaml_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 查找模块的配置
        if config:
            # 遍历每个模块的配置
            for key, value in config.items():
                if isinstance(value, dict) and 'module_name' in value:
                    if value['module_name'].lower() in module_lower or module_lower in value['module_name'].lower():
                        # 提取验证层次
                        if 'verification_layers' in value:
                            layers = []
                            for layer in value['verification_layers']:
                                if isinstance(layer, dict) and 'name' in layer:
                                    layers.append(layer['name'])
                            return layers

            # 如果没找到具体模块，尝试从类别配置中获取
            if config and 'verification_layers_algorithm' in config:
                algo = config['verification_layers_algorithm']

                # 遍历每个类别配置
                for algo_key, algo_value in algo.items():
                    if isinstance(algo_value, dict) and 'categories' in algo_value:
                        for category in algo_value['categories']:
                            if category in config.get('module_categories', {}):
                                category_config = config['module_categories'][category]
                                if isinstance(category_config, dict) and 'modules' in category_config:
                                    for module in category_config['modules']:
                                        if module.lower() in module_lower:
                                            return algo_value.get('layers', [])

    except Exception as e:
        print(f"⚠️  加载intelligent_verification_templates.yaml失败: {e}")
        print(f"使用默认验证层次")

    # ===== 默认判断逻辑（基于关键词） =====

    # 5层验证（路由协议）
    if any(keyword in module_lower for keyword in ['bgp', 'ospf', 'isis']):
        return [
            '配置验证',
            '协议状态验证',
            '路由验证',
            'FIB验证',
            '流量验证'
        ]

    # 4层验证（转发平面）
    if any(keyword in module_lower for keyword in ['ip转发', '快速转发', 'ipv6快速转发', '邻接表']):
        return [
            '配置验证',
            'FIB验证',
            '快速转发表验证',
            '流量验证'
        ]

    # 4层验证（隧道协议）
    if any(keyword in module_lower for keyword in ['gre', 'ipsec', 'vxlan', 'srv6', 'mpls', 'evpn']):
        return [
            '配置验证',
            '隧道状态验证',
            'FIB验证',
            '流量验证'
        ]

    # 3层验证（NAT）
    if 'nat' in module_lower:
        return [
            '配置验证',
            '会话表验证',
            '流量验证（触发会话）'
        ]

    # 3层验证（QoS）
    if 'qos' in module_lower:
        return [
            '配置验证',
            'QoS策略验证',
            '流量验证（验证效果）'
        ]

    # 2层验证（NQA）
    if 'nqa' in module_lower:
        return [
            '配置验证',
            '测试结果验证'
        ]

    # 2层验证（管理协议）
    if any(keyword in module_lower for keyword in ['ssh', 'netconf', 'grpc']):
        return [
            '配置验证',
            '连接状态验证'
        ]

    # 2层验证（接口类）
    if any(keyword in module_lower for keyword in ['以太网接口', 'flexe接口', '接口']):
        return [
            '配置验证',
            '接口状态验证'
        ]

    # 默认：2层验证
    return [
        '配置验证',
        '状态验证'
    ]


def get_verification_layers_with_commands(module_name: str, json_file_name: str = None) -> dict:
    """
    v2.0算法2增强版：返回验证层次和对应的命令、关键字段、验证要点

    参数:
        module_name: 模块名称（如"配置BGP路由聚合"）
        json_file_name: JSON文件名（如"BGP基础配置.json"）- 优先使用

    返回:
        dict: {
            'layers': list,  # 验证层次列表
            'commands': dict,  # 每层对应的命令
            'key_fields': dict,  # ⭐ 新增：每层对应的关键字段
            'v2_2_notes': dict  # ⭐ 新增：每层对应的验证要点
        }

    示例:
        {
            'layers': ['配置验证', '协议状态验证', '路由验证', 'FIB验证', '流量验证'],
            'commands': {
                '配置验证': ['display bgp [instance instance-name]', 'display bgp peer [ipv4-address] [log-info]'],
                '协议状态验证': ['display bgp peer', 'display bgp peer verbose'],
                '路由验证': ['display bgp routing-table'],
                'FIB验证': ['display fib'],
                '流量验证': []
            },
            'key_fields': {
                '配置验证': ['Router ID: OSPF路由器标识（32位IP地址格式）', 'Total number of peers: 对等体总数'],
                '协议状态验证': ['State: 邻居状态（Full/Init/ExStart等）'],
                ...
            },
            'v2_2_notes': {
                '配置验证': '配置验证重点确认Router ID、区域配置',
                ...
            }
        }

    来源: intelligent_verification_templates.yaml
    """
    import yaml
    import os

    # ===== 策略1：从JSON文件名提取协议（优先）=====
    if json_file_name:
        # 去掉.json扩展名
        file_name = json_file_name.replace('.json', '').lower()
        
        # 协议关键词映射（按长度排序，优先匹配更长的协议名）
        protocol_file_mapping = {
            'srv6_te_policy': 'srv6 te policy配置',
            'srv6': 'srv6配置',
            'bgp': 'bgp基础配置',
            'ospf': 'ospf配置',
            'ospfv3': 'ospfv3配置',
            'isis': 'is-is配置',
            'gre': 'gre配置',
            'ipsec': 'ipsec配置',
            'vxlan': 'vxlan配置',
            'mpls': 'mpls配置',
            'evpn': 'evpn配置',
            'nat': 'nat配置',
            'qos': 'qos配置',
            'nqa': 'nqa配置',
            'dhcp': 'dhcp配置',
            'bfd': 'bfd配置',
        }

        # 从JSON文件名中提取匹配的协议关键词（优先匹配更长的协议名）
        matched_protocol = None
        best_match_length = 0

        for protocol, base_module in protocol_file_mapping.items():
            # 将protocol中的下划线转换为空格，以便匹配文件名
            protocol_normalized = protocol.replace('_', ' ')
            # ⭐ 修复：同时检查原始文件名和去掉连字符的文件名（支持IS-IS等带连字符的协议名）
            file_name_clean = file_name.replace('-', '')
            if protocol_normalized in file_name or protocol_normalized in file_name_clean:
                if len(protocol_normalized) > best_match_length:
                    best_match_length = len(protocol_normalized)
                    matched_protocol = protocol
                    mapped_module = base_module

        if matched_protocol:
            print(f"      📂 [v2.0策略1] 从JSON文件名识别: '{matched_protocol}' -> '{mapped_module}' (文件名: '{json_file_name}')")
        else:
            mapped_module = module_name
    else:
        mapped_module = module_name

    module_lower = module_name.lower()

    # ⭐ 智能映射：根据协议关键词自动映射到基础模块（fallback）
    # 例如："配置BGP路由聚合" -> "BGP基础配置"
    #      "配置向BGP对等体组发布缺省路由" -> "BGP基础配置"
    
    # 如果还没有映射，尝试从module_name中提取
    if mapped_module == module_name:
        # 协议关键词到基础模块的映射表
        protocol_mapping = {
            'bgp': 'bgp基础配置',
            'ospf': 'ospf配置',
            'isis': 'is-is配置',
            'is-is': 'is-is配置',
            'gre': 'gre配置',
            'ipsec': 'ipsec配置',
            'vxlan': 'vxlan配置',
            'srv6': 'srv6配置',
            'mpls': 'mpls配置',
            'evpn': 'evpn配置',
            'nat': 'nat配置',
            'qos': 'qos配置',
            'nqa': 'nqa配置',
            'dhcp': 'dhcp配置',
            'bfd': 'bfd配置',
            'vrrp': 'vrrp配置',
            'ldp': 'ldp配置',
            'arp': 'arp配置',
        }

        # 根据协议关键词进行映射
        for protocol_key, base_module in protocol_mapping.items():
            if protocol_key in module_lower:
                mapped_module = base_module
                print(f"      🔄 [v2.0策略2] 协议智能识别: '{module_name}' -> '{base_module}'")
                break  # ⭐ 修复：break应该在if里面，只在匹配成功后退出循环

    # 加载intelligent_verification_templates.yaml
    yaml_file = os.path.join(os.path.dirname(__file__), "intelligent_verification_templates.yaml")

    try:
        with open(yaml_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 查找模块的配置（使用映射后的模块名）
        if config:
            # 遍历每个模块的配置
            for key, value in config.items():
                if isinstance(value, dict) and 'module_name' in value:
                    # ⭐ 使用映射后的模块名进行匹配
                    target_module = mapped_module.lower()
                    yaml_module = value['module_name'].lower()
                    # 检查是否匹配（包含或被包含）
                    if yaml_module in target_module or target_module in yaml_module:
                        print(f"      ✅ YAML匹配成功: '{value['module_name']}' (匹配'{mapped_module}')")

                        # ⭐ 新增（2026-04-27）：调用场景识别函数，判断是否需要完整验证
                        scenario_result = identify_scenario(module_name)
                        requires_full_verification = scenario_result['requires_full_verification']
                        matched_scenario = scenario_result['matched_scenario']

                        if requires_full_verification:
                            print(f"      ✅ [场景识别应用] 属于5大场景（{matched_scenario}），保留所有验证层（包括流量验证）")
                        else:
                            print(f"      ⚠️  [场景识别应用] 不属于5大场景，将过滤掉'流量验证'层")

                        # 提取验证层次和命令
                        if 'verification_layers' in value:
                            layers = []
                            commands_dict = {}
                            key_fields_dict = {}  # ⭐ 新增：关键字段字典
                            v2_2_notes_dict = {}  # ⭐ 新增：验证要点字典

                            for layer in value['verification_layers']:
                                if isinstance(layer, dict) and 'name' in layer:
                                    layer_name = layer['name']

                                    # ⭐ 关键修改（2026-04-27）：如果是路由协议，且不属于5大场景，则过滤掉"流量验证"层
                                    if not requires_full_verification and layer_name == "流量验证":
                                        print(f"         ⚠️  [场景识别应用] 过滤掉流量验证层（场景：{matched_scenario}）")
                                        continue  # 跳过流量验证层

                                    layers.append(layer_name)

                                    # ⭐ 关键：提取commands字段
                                    if 'commands' in layer:
                                        commands_dict[layer_name] = layer['commands']
                                        print(f"         提取命令: {layer_name} ({len(layer['commands'])}条)")
                                    else:
                                        commands_dict[layer_name] = []

                                    # ⭐ 新增：提取key_fields字段
                                    if 'key_fields' in layer:
                                        key_fields_dict[layer_name] = layer['key_fields']
                                        print(f"         提取关键字段: {layer_name} ({len(layer['key_fields'])}个)")

                                    # ⭐ 新增：提取v2_2_note字段
                                    if 'v2_2_note' in layer:
                                        v2_2_notes_dict[layer_name] = layer['v2_2_note']
                                        print(f"         提取验证要点: {layer_name}")

                            return {
                                'layers': layers,
                                'commands': commands_dict,
                                'key_fields': key_fields_dict,  # ⭐ 新增：关键字段
                                'v2_2_notes': v2_2_notes_dict   # ⭐ 新增：验证要点
                            }
            else:
                print(f"      ⚠️  YAML未找到匹配的模块（检查了{len(config.items())}个模块）")

            # 如果没找到具体模块，尝试从类别配置中获取
            if config and 'module_categories' in config:
                # 遍历每个类别
                for category_key, category_config in config['module_categories'].items():
                    if isinstance(category_config, dict) and 'modules' in category_config:
                        for module in category_config['modules']:
                            if module.lower() in module_lower:
                                # 从类别配置获取验证层次
                                layers = category_config.get('layers', [])
                                # 返回空commands（因为类别配置中没有具体命令）
                                return {
                                    'layers': layers,
                                    'commands': {layer: [] for layer in layers}
                                }

    except Exception as e:
        print(f"⚠️  加载intelligent_verification_templates.yaml失败: {e}")
        print(f"使用默认验证层次和空命令")

    # ===== 默认判断逻辑（基于关键词） =====

    # 5层验证（路由协议）
    if any(keyword in module_lower for keyword in ['bgp', 'ospf', 'isis']):
        layers = [
            '配置验证',
            '协议状态验证',
            '路由验证',
            'FIB验证',
            '流量验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 4层验证（转发平面）
    if any(keyword in module_lower for keyword in ['ip转发', '快速转发', 'ipv6快速转发', '邻接表']):
        layers = [
            '配置验证',
            'FIB验证',
            '快速转发表验证',
            '流量验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 4层验证（隧道协议）
    if any(keyword in module_lower for keyword in ['gre', 'ipsec', 'vxlan', 'srv6', 'mpls', 'evpn']):
        layers = [
            '配置验证',
            '隧道状态验证',
            'FIB验证',
            '流量验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 3层验证（NAT）
    if 'nat' in module_lower:
        layers = [
            '配置验证',
            '会话表验证',
            '流量验证（触发会话）'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 3层验证（QoS）
    if 'qos' in module_lower:
        layers = [
            '配置验证',
            'QoS策略验证',
            '流量验证（验证效果）'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 2层验证（NQA）
    if 'nqa' in module_lower:
        layers = [
            '配置验证',
            '测试结果验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 2层验证（管理协议）
    if any(keyword in module_lower for keyword in ['ssh', 'netconf', 'grpc']):
        layers = [
            '配置验证',
            '连接状态验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 2层验证（接口类）
    if any(keyword in module_lower for keyword in ['以太网接口', 'flexe接口', '接口']):
        layers = [
            '配置验证',
            '接口状态验证'
        ]
        return {
            'layers': layers,
            'commands': {layer: [] for layer in layers}
        }

    # 默认：2层验证
    layers = [
        '配置验证',
        '状态验证'
    ]
    return {
        'layers': layers,
        'commands': {layer: [] for layer in layers}
    }


def get_verification_method(module_name: str, json_file_name: str = None) -> dict:
    """
    v2.0算法3：返回验证方式

    参数:
        module_name: 模块名称（如"开启并配置NQA服务器"）

    返回:
        dict: {
            'need_tester': bool,
            'verification_method': str,
            'alternative_method': str,
            'example_command': str
        }

    来源: INTELLIGENT_VERIFICATION_DECISION_SYSTEM_V2.0.md
    """
    # ===== 策略1：从JSON文件名提取协议（优先） =====
    if json_file_name:
        # 去掉.json扩展名
        file_name = json_file_name.replace('.json', '').lower()
        
        # 协议关键词映射（按长度排序，优先匹配更长的协议名）
        protocol_file_mapping = {
            'srv6_te_policy': 'srv6 te policy配置',
            'srv6': 'srv6配置',
            'bgp': 'bgp基础配置',
            'ospf': 'ospf配置',
            'isis': 'is-is配置',
            'gre': 'gre配置',
            'ipsec': 'ipsec配置',
            'vxlan': 'vxlan配置',
            'mpls': 'mpls配置',
            'evpn': 'evpn配置',
            'nat': 'nat配置',
            'qos': 'qos配置',
            'nqa': 'nqa配置',
            'dhcp': 'dhcp配置',
            'bfd': 'bfd配置',
        }

        # 从JSON文件名中提取匹配的协议关键词（优先匹配更长的协议名）
        matched_protocol = None
        best_match_length = 0

        for protocol, base_module in protocol_file_mapping.items():
            # 将protocol中的下划线转换为空格，以便匹配文件名
            protocol_normalized = protocol.replace('_', ' ')
            # ⭐ 修复：同时检查原始文件名和去掉连字符的文件名（支持IS-IS等带连字符的协议名）
            file_name_clean = file_name.replace('-', '')
            if protocol_normalized in file_name or protocol_normalized in file_name_clean:
                if len(protocol_normalized) > best_match_length:
                    best_match_length = len(protocol_normalized)
                    matched_protocol = protocol
                    mapped_module = base_module

        if matched_protocol:
            print(f"      📂 [v2.0算法3策略1] 从JSON文件名识别: '{matched_protocol}' -> '{mapped_module}' (文件名: '{json_file_name}')")
            # 更新module_name用于后续匹配
            module_name = mapped_module

    import yaml
    import os

    module_lower = module_name.lower()

    # ===== 新增：调用场景识别函数（2026-04-27修订） =====
    # ⭐ 使用统一的场景识别函数，避免代码重复
    scenario_result = identify_scenario(module_name)
    requires_full_verification = scenario_result['requires_full_verification']
    matched_scenario = scenario_result['matched_scenario']

    # 加载intelligent_verification_templates.yaml
    yaml_file = os.path.join(os.path.dirname(__file__), "intelligent_verification_templates.yaml")

    try:
        with open(yaml_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 查找模块的配置
        if config:
            for key, value in config.items():
                if isinstance(value, dict) and 'module_name' in value:
                    if value['module_name'].lower() in module_lower or module_lower in value['module_name'].lower():
                        # ⭐ 新增（2026-04-27）：检查是否是路由协议，应用场景识别结果
                        route_protocols = ['bgp', 'ospf', 'ospfv3', 'isis', 'rip', 'is-is']
                        is_route_protocol = any(proto in module_lower for proto in route_protocols)

                        if is_route_protocol:
                            # 路由协议：根据场景识别结果决定是否需要测试仪
                            if requires_full_verification:
                                # 属于5大场景，需要测试仪
                                result = {
                                    'need_tester': True,
                                    'verification_method': f'使用测试仪进行4层验证（直连路由→协议学习→ARP→流量），场景：{matched_scenario}',
                                    'alternative_method': None,
                                    'example_command': None
                                }
                                print(f"      ✅ [场景识别应用] 路由协议模块，应用场景识别结果：需要测试仪（场景：{matched_scenario}）")
                            else:
                                # 不属于5大场景，覆盖YAML中的required设置，使用ping/display验证
                                result = {
                                    'need_tester': False,
                                    'verification_method': '使用ping测试验证路由可达性 + display命令验证路由表和配置',
                                    'alternative_method': None,
                                    'example_command': 'ping 2001:DB8:1::10'
                                }
                                print(f"      ✅ [场景识别应用] 路由协议模块，应用场景识别结果：不需要测试仪（使用ping/display验证）")
                                print(f"         提示: 已覆盖intelligent_verification_templates.yaml中的required设置")
                            return result
                        else:
                            # 非路由协议：使用YAML中的原始配置
                            result = {
                                'need_tester': value.get('tester_requirements', {}).get('required'),
                            }

                            if 'verification_method' in value:
                                if isinstance(value['verification_method'], dict):
                                    result['verification_method'] = value['verification_method'].get('method')
                                    result['example_command'] = value['verification_method'].get('example')
                                else:
                                    result['verification_method'] = value['verification_method']

                            return result

    except Exception as e:
        print(f"⚠️  加载intelligent_verification_templates.yaml失败: {e}")
        print(f"使用默认验证方式")

    # ===== 默认判断逻辑（基于关键词和场景识别） =====

    # 路由协议场景：根据场景识别结果决定验证方式（2026-04-27修订）
    route_protocols = ['bgp', 'ospf', 'ospfv3', 'isis', 'rip', 'is-is']
    is_route_protocol = any(proto in module_lower for proto in route_protocols)

    if is_route_protocol:
        if requires_full_verification:
            # 属于5大场景，需要测试仪
            return {
                'need_tester': True,
                'verification_method': f'使用测试仪进行4层验证（直连路由→协议学习→ARP→流量），场景：{matched_scenario}',
                'alternative_method': None,
                'example_command': None
            }
        else:
            # 不属于5大场景，使用ping/display验证
            return {
                'need_tester': False,
                'verification_method': '使用ping测试验证路由可达性 + display命令验证路由表和配置',
                'alternative_method': None,
                'example_command': 'ping 2001:DB8:1::10'
            }

    # 需要测试仪的其他模块
    if any(keyword in module_lower for keyword in ['ip转发', 'nat', 'gre', 'ipsec', 'vxlan', 'srv6', 'mpls', 'qos', 'dhcp']):
        return {
            'need_tester': True,
            'verification_method': '使用测试仪发送业务流量',
            'alternative_method': None,
            'example_command': None
        }

    # 使用NQA验证
    if 'nqa' in module_lower:
        return {
            'need_tester': False,
            'verification_method': '使用NQA Client测试连接',
            'alternative_method': None,
            'example_command': 'nqa test-admin admin -> test-type tcp -> destination ip 10.2.1.1 -> start now'
        }

    # 使用协议客户端验证
    if 'ssh' in module_lower:
        return {
            'need_tester': False,
            'verification_method': '使用SSH客户端验证连接',
            'alternative_method': None,
            'example_command': 'ssh admin@<ip>'
        }

    if 'netconf' in module_lower:
        return {
            'need_tester': False,
            'verification_method': '使用NETCONF工具验证连接',
            'alternative_method': None,
            'example_command': 'netconf工具连接'
        }

    if 'grpc' in module_lower:
        return {
            'need_tester': False,
            'verification_method': '使用gRPC工具调用验证',
            'alternative_method': None,
            'example_command': 'gRPC工具调用'
        }

    # 使用DHCP客户端验证
    if 'dhcp' in module_lower:
        return {
            'need_tester': True,
            'verification_method': '使用测试仪模拟DHCP客户端',
            'alternative_method': None,
            'example_command': '发送DHCP Discover报文'
        }

    # 可选测试仪
    if any(keyword in module_lower for keyword in ['802.1x', 'mac认证', 'portal', '链路聚合', 'm-lag', 'acl', '安全策略', 'bfd', 'arp']):
        return {
            'need_tester': None,
            'verification_method': '可选：使用测试仪模拟客户端',
            'alternative_method': 'display命令验证配置和状态',
            'example_command': None
        }

    # 默认：不需要测试仪
    return {
        'need_tester': False,
        'verification_method': '使用display命令验证',
        'alternative_method': None,
        'example_command': None
    }


# ===== v2.0的3个核心算法实现结束 =====


def load_traffic_verification_template(domain: str) -> dict:
    """
    按需加载验证领域的流量验证模板

    参数:
        domain: 验证领域（bgp/ospf/nat/dhcp/basic等）

    返回:
        dict: 验证模板，包含：
            - principle: 验证原则
            - verification_scenarios: 验证场景列表
            - tester_config_requirements: 测试仪配置要求
            - expected_templates: expected字段模板

    错误处理:
        - 文件不存在 → 返回默认模板
        - 领域不存在 → 返回默认模板
        - 解析错误 → 返回默认模板
    """
    template_file = "/home/h16540/project/h16540/traffic_verification_templates.yaml"

    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            templates = yaml.safe_load(f)

        # 获取领域特定模板，如果不存在则使用默认模板
        template = templates.get('templates', {}).get(domain.lower(),
                                      templates.get('templates', {}).get('default', {}))

        return template

    except FileNotFoundError:
        print(f"⚠️  traffic_verification_templates.yaml未找到，使用默认模板")
        # 返回默认模板
        return {
            'principle': '基础验证：配置验证+ 基础连通性测试',
            'verification_scenarios': [
                {
                    'scenario': '基础配置验证',
                    'complexity': 'basic',
                    'steps': [
                        {'step': 1, 'type': '配置验证', 'command': '使用display命令检查配置'},
                        {'step': 2, 'type': '基础连通性', 'action': '验证基本连通性'}
                    ]
                }
            ],
            'tester_config_requirements': {
                'required': False,
                'min_ports': 0,
                'port_types': []
            },
            'expected_templates': [
                {
                    'category': '基础配置验证',
                    'template': '在{device}上查看{feature}配置。命令：display {command}，输出显示配置已生效',
                    'example': '在DUT1上查看接口配置。命令：display interface，输出显示接口状态为UP'
                }
            ]
        }
    except Exception as e:
        print(f"⚠️  加载traffic verification模板失败: {e}")
        # 返回简化默认模板
        return {
            'principle': '基础验证：配置验证',
            'verification_scenarios': [],
            'tester_config_requirements': {'required': False},
            'expected_templates': []
        }


def format_traffic_verification_guidance(template: dict, domain: str) -> str:
    """
    将验证模板格式化为可读的验证指导文本

    参数:
        template: 验证模板字典
        domain: 验证领域名称

    返回:
        str: 格式化的验证指导文本（用于注入到prompt中）

    内容包含:
        - 验证领域和核心原则
        - 验证方法分层（配置/协议/业务）
        - 推荐验证场景（前2个）
        - 测试仪配置要求（如需要）
        - expected字段编写规范
    """
    if not template or not template.get('principle'):
        return ""

    guidance_parts = []

    # 1. 验证领域和核心原则
    principle = template.get('principle', '')
    if principle:
        guidance_parts.append(f"**【验证领域】**: {domain.upper()}\n")
        guidance_parts.append(f"**【核心原则】**: {principle}\n")

    # 2. 验证方法分层（根据tester_requirements动态调整）
    guidance_parts.append("\n**【验证方法分层】**:\n")
    guidance_parts.append("1. **配置验证**: 使用display命令检查配置和表项（必须）\n")

    # 检查是否需要测试仪，动态决定验证方法
    tester_requirements = template.get('tester_config_requirements', {})
    if tester_requirements.get('required'):
        # 需要测试仪的模块：推荐协议验证和业务验证
        guidance_parts.append("2. **协议验证**: 使用测试仪协议仿真验证协议交互\n")
        guidance_parts.append("3. **业务验证**: 使用实际流量验证功能效果⭐\n")
    else:
        # 不需要测试仪的模块：推荐结果验证和统计分析
        guidance_parts.append("2. **结果验证**: 查看测试结果和统计数据\n")
        guidance_parts.append("3. **统计分析**: 验证测试数据的正确性\n")

    # 3. 推荐验证场景（前2个）
    scenarios = template.get('verification_scenarios', [])
    if scenarios:
        guidance_parts.append("\n**【推荐验证场景】**（前2个）:\n")
        for i, scenario in enumerate(scenarios[:2], 1):
            scenario_name = scenario.get('scenario', f'场景{i}')
            complexity = scenario.get('complexity', 'basic')
            description = scenario.get('description', '')

            guidance_parts.append(f"\n**场景{i}: {scenario_name}** ({complexity})\n")
            if description:
                guidance_parts.append(f"  描述: {description}\n")

            # 关键步骤
            steps = scenario.get('steps', [])
            if steps:
                traffic_steps = [s for s in steps if '流量' in s.get('type', '') or 'traffic' in s.get('type', '').lower()]
                if traffic_steps:
                    guidance_parts.append(f"  ⭐ 重点: {traffic_steps[0].get('action', '流量验证')}\n")

    # 4. 测试仪配置要求
    tester_requirements = template.get('tester_config_requirements', {})
    if tester_requirements.get('required'):
        guidance_parts.append("\n**【测试仪配置要求】**:\n")
        min_ports = tester_requirements.get('min_ports', 1)
        recommended_ports = tester_requirements.get('recommended_ports', 2)
        port_types = tester_requirements.get('port_types', ['L23流量接口'])
        protocol_emulation = tester_requirements.get('protocol_emulation', {})

        guidance_parts.append(f"- 最小端口数: {min_ports}\n")
        guidance_parts.append(f"- 推荐端口数: {recommended_ports}\n")
        guidance_parts.append(f"- 端口类型: {', '.join(port_types)}\n")

        if protocol_emulation:
            guidance_parts.append(f"- 协议仿真: {', '.join(protocol_emulation.keys())}\n")

    # 5. expected字段编写规范（使用模板）
    expected_templates = template.get('expected_templates', [])
    if expected_templates:
        guidance_parts.append("\n**【expected字段编写规范】**:\n")
        guidance_parts.append("expected字段必须包含具体的验证步骤和明确的成功标准\n")

        # 显示前2个模板示例
        for i, tmpl in enumerate(expected_templates[:2], 1):
            category = tmpl.get('category', f'类别{i}')
            example = tmpl.get('example', '')

            guidance_parts.append(f"\n**{category}**:\n")
            if example:
                guidance_parts.append(f"  示例: {example}\n")

    return ''.join(guidance_parts)


# ===== v2.2准确验证命令集成开始 =====
def get_v2_2_verification_guidance(module: str, json_file_name: str = None) -> str:
    """
    获取v2.2准确验证命令指导

    参数:
        module: 模块名称（如"配置BGP路由聚合"）

    返回:
        str: v2.2验证指导文本
    """
    if not V2_2_RETRIEVER_AVAILABLE or not v2_2_retriever:
        return ""

    try:
        # 提取模块关键词（使用查找表O(1)匹配）
        keywords = extract_module_keywords_for_v2_2(module, json_file_name)

        # 尝试匹配模块（尝试所有关键词，直到找到匹配的）
        module_info = None
        matched_keyword = None
        for keyword in keywords:
            module_info = v2_2_retriever.get_module_info(keyword)
            if module_info:
                matched_keyword = keyword
                print(f"      ✅ v2.2匹配成功: '{keyword}'")
                break
            else:
                print(f"      ⚠️  尝试匹配 '{keyword}'...未找到")

        if not module_info:
            print(f"      ⚠️  v2.2未找到匹配的模块（尝试了{len(keywords)}个关键词: {keywords}）")
            return ""

        # 生成指导文本
        guidance_parts = []

        # 从查找表获取额外信息（如果可用）
        lookup_info = None
        if MODULE_LOOKUP_TABLE_AVAILABLE and json_file_name:
            module_name = json_file_name.replace('.json', '')
            if module_name in MODULE_LOOKUP_TABLE:
                lookup_info = MODULE_LOOKUP_TABLE[module_name]

        # 1. 模块类别和验证层次
        # 优先使用查找表的信息（更准确），fallback到v2.2检索器
        category = ''
        layers = []

        if lookup_info:
            category = lookup_info.get('yaml_category_name', '')
            layers = lookup_info.get('verification_layers', [])
        else:
            category = module_info.get('category', '')
            layers = module_info.get('layers', [])

        if category or layers:
            guidance_parts.append("\n**【v2.2验证命令参考】**:\n")
            guidance_parts.append("⚠️ **重要说明**: 以下命令仅供参考，是H3C设备常用的验证命令。\n")
            guidance_parts.append("在实际测试场景中，您应该根据具体验证需求灵活选择合适的display命令。\n")
            guidance_parts.append("这些命令不是完整命令集，您可以根据需要使用其他有效的H3C验证命令。\n\n")
            if category:
                guidance_parts.append(f"**模块类别**: {category}\n")
            if layers:
                guidance_parts.append(f"**建议的验证层次**: {' → '.join(layers)}\n")

        # 2. 参考命令列表（前15个）
        commands = module_info.get('commands', [])
        if commands:
            guidance_parts.append(f"\n**常用验证命令参考**（来自H3C官方文档，共{len(commands)}条）:\n")
            for i, cmd in enumerate(commands[:15], 1):
                guidance_parts.append(f"{i}. `{cmd}`\n")
            if len(commands) > 15:
                guidance_parts.append(f"... 还有 {len(commands)-15} 条命令\n")
            guidance_parts.append(f"\n💡 **提示**: 除了上述命令外，您还可以根据测试场景使用其他有效的H3C display命令。\n")

        # 3. 典型验证流程（完整流程，不截断）
        flow = module_info.get('flow', '')
        if flow:
            guidance_parts.append(f"\n**【典型验证流程】**（来自H3C官方文档）:\n")
            guidance_parts.append(f"```bash\n{flow}\n```\n")
            guidance_parts.append(f"⚠️ **重要**: 请严格按照上述验证流程实施，不要遗漏任何验证层次。\n")

        return ''.join(guidance_parts)

    except Exception as e:
        print(f"⚠️  获取v2.2验证指导失败: {e}")
        return ""


def extract_module_keywords_for_v2_2(module: str, json_file_name: str = None) -> list:
    """
    从模块描述中提取v2.2关键词（使用查找表实现O(1)精准匹配）

    参数:
        module: 模块名称（如"配置BGP路由聚合"）
        json_file_name: JSON文件名（如"BGP基础配置.json"）- 优先级更高

    返回:
        list: v2.2关键词列表
    """
    import re

    # ===== 策略0：使用查找表（O(1)精准匹配）=====
    if MODULE_LOOKUP_TABLE_AVAILABLE and json_file_name:
        # 从JSON文件名中提取模块名（去掉.json扩展名）
        module_name = json_file_name.replace('.json', '')

        # 在查找表中查找（O(1)）
        if module_name in MODULE_LOOKUP_TABLE:
            module_info = MODULE_LOOKUP_TABLE[module_name]

            # 返回精确的模块名（用于MD文件匹配）
            keywords = [module_name]

            # 如果有yaml_key，也可以添加作为备用
            if 'yaml_key' in module_info:
                keywords.append(module_info['yaml_key'])

            print(f"      ✅ [查找表O(1)匹配] '{module_name}' (YAML类别: {module_info.get('yaml_category', 'N/A')})")
            return keywords
        else:
            print(f"      ⚠️  [查找表] 未找到 '{module_name}'，将使用fallback策略")

    # ===== 策略1：从JSON文件名提取协议关键词（简单版本）=====
    if json_file_name:
        # 从JSON文件名中提取关键词（移除.json扩展名）
        file_name = json_file_name.replace('.json', '')

        # 简单的协议映射（只处理常见协议）
        simple_map = {
            'BGP': 'BGP基础配置',
            'OSPF': 'OSPF配置',
            'ISIS': 'IS-IS配置',
            'NQA': 'NQA配置',
            'DHCP': 'DHCP配置',
            'NAT': 'NAT配置',
            'QoS': 'QoS配置',
            'ACL': 'ACL配置',
            'BFD': 'BFD配置',
            'SSH': 'SSH配置',
            'GRE': 'GRE配置',
            'VXLAN': 'VXLAN配置',
            'SRv6': 'SRv6配置',
        }

        # 从文件名中提取协议名
        for protocol, full_name in simple_map.items():
            if protocol in file_name:
                keywords = [full_name, protocol]
                print(f"      📂 [v2.2策略1] 从JSON文件名识别: '{protocol}' (文件名: '{json_file_name}')")
                return keywords

    # Fallback：从module中提取关键词
    # 移除前缀
    module_clean = re.sub(r'^(配置|测试|验证)\s*', '', module)

    # 协议关键词映射（保留旧逻辑作为fallback）
    protocol_map = {
        'BGP': ['BGP基础配置', 'BGP高级配置', 'BGP'],
        'OSPF': ['OSPF配置', 'OSPFv3配置', 'OSPF'],
        'IS-IS': ['IS-IS配置', 'IS-IS'],
        'ISIS': ['IS-IS配置', 'IS-IS'],
        'GRE': ['GRE配置', 'GRE'],
        'DHCP': ['DHCP配置', 'DHCP'],
        'NAT': ['NAT配置', 'NAT'],
        'QoS': ['QoS配置', 'QoS'],
        'NQA': ['NQA配置', 'NQA'],
        'ACL': ['ACL配置', 'ACL'],
        'BFD': ['BFD配置', 'BFD'],
        'SSH': ['SSH配置', 'SSH'],
        'AAA': ['AAA配置', 'AAA'],
        'IPsec': ['IPsec配置', 'IPsec'],
        'IPSec': ['IPsec配置', 'IPsec'],
        'VXLAN': ['VXLAN配置', 'VXLAN', 'VXLAN数据中心互联配置'],
        'SRv6': ['SRv6配置', 'SRv6'],
        'SRv6_TE_Policy': ['SRv6 TE Policy配置', 'SRv6配置'],  # 添加备用映射
        'MPLS': ['MPLS L3VPN配置', 'MPLS'],
        'ARP': ['ARP配置', 'ARP'],
        'Portal': ['Portal认证配置', 'Portal'],
        '802.1X': ['802.1X配置', '802.1X'],
        '802.1x': ['802.1X配置', '802.1X'],
        '安全策略': ['安全策略配置', '安全策略'],
        '会话管理': ['会话管理配置', '会话管理'],
        'MAC地址': ['MAC地址表配置', 'MAC地址'],
        '以太网接口': ['以太网接口配置', 'FlexE接口配置']
    }

    keywords = []
    for protocol, names in protocol_map.items():
        if protocol in module_clean:
            # 优先添加完整名称（如"NQA配置"），然后才是简称（如"NQA"）
            # 这样可以更好地匹配VerificationCommandRetriever中的模块标题
            keywords.extend(names)

    # 去重并排序：优先返回完整名称（包含"配置"的），不含"配置"的放后面（简称）
    unique_keywords = list(set(keywords))
    # 排序：包含"配置"的优先（完整名称），不含"配置"的放后面（简称）
    unique_keywords.sort(key=lambda x: (0 if '配置' in x else 1, x))

    return unique_keywords
def gen_testCase(module, funDes, deviceMap, round_num=1, max_cases=None, old_testcase = "", module_name_full=None, json_file_name=None, press_command_json=None, round_dir=None, design_file: str = ""):
    """
    生成测试用例（集成test-verification-helper）

    分批生成优化（2024-04-12）：
    - round_num: 当前轮次（1/2/3）
    - max_cases: 本轮最大测试用例数（None=使用默认值）
    - round_dir: 轮次目录路径（用于记录日志，可选）

    修改说明：
    - 自动推断网络领域
    - 调用test-verification-helper获取验证指导
    - 将验证指导插入到prompt中，提高expected字段质量
    - 支持从文件路径推断协议（2024-04-16）
    """

    # 🔥 方案A: 注释掉v2.0领域推断（使用enhanced的DomainClassifier）
    # # 1. 推断网络领域
    # domain = infer_domain_from_module(module)
    # print(f"🔍 推断领域: {module} -> {domain}")
    domain = None  # Placeholder，将在enhanced中获取

    # 2. 推断主测协议（用于base_config生成）
    # ⭐ 优先从文件路径提取协议
    primary_protocol = infer_primary_protocol(module, module_name_full, json_file_name)
    print(f"🔍 推断主测协议: {module} -> {primary_protocol}")

    # 3. 加载base_config模板（按需加载，只加载当前协议）
    print(f"📚 加载base_config模板（protocol={primary_protocol}）...")
    base_config_template = load_base_config_template(primary_protocol)
    template_loaded = bool(base_config_template.get('principle'))

    if template_loaded:
        print(f"✅ 已加载协议模板: {primary_protocol}")
    else:
        print(f"⚠️  使用默认base_config模板")

    # ===== 新增：获取v2.2准确验证命令指导 =====
    print(f"📚 获取v2.2准确验证命令指导...")
    v2_2_guidance = get_v2_2_verification_guidance(module, json_file_name)
    if v2_2_guidance:
        print(f"✅ v2.2验证指导已生成（{len(v2_2_guidance)}字符）")
    else:
        print(f"⚠️  未找到v2.2验证指导")
    # ===== 新增结束 =====

    # ===== 新增：读取顶层设计文件 =====
    design_info = ""
    if design_file and os.path.exists(design_file):
        try:
            with open(design_file, 'r', encoding='utf-8') as f:
                design_content = f.read()

            # 获取文件名
            design_filename = os.path.basename(design_file)

            design_info = f"""
## ⭐⭐⭐ 步骤0：顶层设计文件（最高优先级，强制遵守）

已读取顶层设计文件: {design_filename}
⚠️⚠️⚠️ 以下为顶层设计文件的内容，**必须严格遵守**：
{'='*60}
{design_content}
{'='*60}

⚠️⚠️⚠️ 强制遵守原则：
- 顶层设计文件中的内容是**顶层设计约束**，必须严格遵守
- 如果顶层设计文件的要求与其他指导冲突，以顶层设计文件为准
"""
            print(f"✅ 已读取顶层设计文件: {design_file} ({len(design_content)}字符)")
        except Exception as e:
            print(f"⚠️  读取顶层设计文件失败: {e}")
            design_info = f"⚠️ 顶层设计文件读取失败: {e}\n"
    elif design_file:
        print(f"⚠️  顶层设计文件不存在: {design_file}")
        design_info = f"⚠️ 顶层设计文件不存在: {design_file}\n"
    # ===== 新增结束 =====

    # 🔥 方案A: 注释掉v2.0的验证指导获取（将在enhanced中处理）
    # # 4. 获取验证指导（按需加载，200-500字）
    # print(f"📚 获取验证指导（domain={domain}）...")
    # try:
    #     verification_guidance = get_verification_guidance(domain, funDes)
    #     guidance_loaded = True
    # except Exception as e:
    #     print(f"⚠️  获取验证指导失败: {e}")
    #     print(f"   使用默认验证指导...")
    #     verification_guidance = """
    # ## 预期结果编写要求
    #
    # 1. 必须包含具体的验证命令（如display ip routing-table）
    # 2. 必须明确期望的输出内容（包含/不包含哪些关键字）
    # 3. 禁止使用抽象描述（如"消失"、"存在"、"生效"）
    # 4. 参考H3C设备命令参考手册确认命令格式
    # """
    #     guidance_loaded = False

    # Placeholder，将在enhanced中提供验证指导
    verification_guidance = ""
    guidance_loaded = False

    # ===== v2.0智能验证决策系统开始 ===== 🔥🔥🔥
    print(f"\n{'='*80}")
    print(f"🎯 v2.0智能验证决策系统")
    print(f"{'='*80}")

    # 4.4.1 调用v2.0算法1：判断是否需要测试仪
    need_tester_result = need_tester(module, json_file_name)
    print(f"📊 [v2.0算法1] need_tester('{module}')")
    print(f"   └─ 结果: {need_tester_result}")

    # v2.1: 处理dict返回值
    if isinstance(need_tester_result, dict):
        need_tester_value = need_tester_result.get('need_tester')
        min_ports = need_tester_result.get('min_ports', 0)
        port_purpose = need_tester_result.get('port_purpose', '')

        if need_tester_value is True:
            print(f"      ✅ 必须需要测试仪")
            print(f"      📌 最少端口数: {min_ports}")
            print(f"      📝 端口用途: {port_purpose}")
        elif need_tester_value is False:
            print(f"      ❌ 不需要测试仪")
        else:
            print(f"      ⚠️  可选测试仪（根据具体功能）")
            print(f"      📌 最少端口数: {min_ports}")
            print(f"      📝 端口用途: {port_purpose}")
    else:
        # 向后兼容：如果返回的是bool值（旧版本）
        if need_tester_result is True:
            print(f"      ✅ 必须需要测试仪")
        elif need_tester_result is False:
            print(f"      ❌ 不需要测试仪")
        else:
            print(f"      ⚠️  可选测试仪（根据具体功能）")

    # 4.4.2 调用v2.0算法2：获取验证层次和命令
    verification_info = get_verification_layers_with_commands(module, json_file_name)
    verification_layers = verification_info['layers']
    verification_commands = verification_info['commands']
    verification_key_fields = verification_info.get('key_fields', {})  # ⭐ 新增：关键字段
    verification_v2_2_notes = verification_info.get('v2_2_notes', {})  # ⭐ 新增：验证要点

    print(f"\n📊 [v2.0算法2] get_verification_layers_with_commands('{module}')")
    print(f"   └─ 结果: {len(verification_layers)}层验证")
    for i, layer in enumerate(verification_layers, 1):
        cmd_count = len(verification_commands.get(layer, []))
        key_field_count = len(verification_key_fields.get(layer, []))
        print(f"      {i}. {layer} ({cmd_count}条命令, {key_field_count}个关键字段)")

    # 4.4.3 调用v2.0算法3：获取验证方式
    verification_method_info = get_verification_method(module, json_file_name)
    print(f"\n📊 [v2.0算法3] get_verification_method('{module}')")
    print(f"   ├─ need_tester: {verification_method_info.get('need_tester')}")
    print(f"   ├─ verification_method: {verification_method_info.get('verification_method', 'N/A')}")
    if verification_method_info.get('example_command'):
        print(f"   └─ example_command: {verification_method_info.get('example_command')}")

    # 4.4.4 生成v2.0智能验证指导
    # 格式化测试仪需求显示
    if isinstance(need_tester_result, dict):
        tester_display = f"{need_tester_result.get('min_ports', 0)}个端口 - {need_tester_result.get('port_purpose', '')}"
    else:
        tester_display = str(need_tester_result)

    # ⭐ 新增（2026-04-27）：调用场景识别函数，用于动态生成验证步骤说明
    scenario_result_for_guidance = identify_scenario(module)
    requires_full_verification_guidance = scenario_result_for_guidance['requires_full_verification']
    matched_scenario_guidance = scenario_result_for_guidance['matched_scenario']

    # ⭐ 新增（2026-05-11）：检查非路由协议的测试仪需求
    if not requires_full_verification_guidance:
        need_tester_result_for_guidance = need_tester(module, json_file_name)
        if isinstance(need_tester_result_for_guidance, dict):
            tester_value = need_tester_result_for_guidance.get('need_tester')
            min_ports = need_tester_result_for_guidance.get('min_ports', 0)
            port_purpose = need_tester_result_for_guidance.get('port_purpose', '')

            if tester_value is True:
                # 必须需要测试仪（DHCP、NAT、IPsec等）
                requires_full_verification_guidance = True
                matched_scenario_guidance = f"必须使用测试仪：{port_purpose}（{min_ports}个端口）"
            elif tester_value is None:
                # 可选测试仪（ARP、QoS、ACL、BFD等）
                requires_full_verification_guidance = True
                matched_scenario_guidance = f"可选测试仪：{port_purpose}（{min_ports}个端口）"

    v2_0_intelligent_guidance = f"""
## 🎯 v2.0智能验证决策指导

**【本模块分类】**: {module}
**【测试仪需求】**: {tester_display}
**【验证层次】**: {" → ".join(verification_layers)}
**【验证方法】**: {verification_method_info.get('verification_method', 'N/A')}

**【验证步骤说明】**:

⚠️ **重要**: 对于ROUTE模块（BGP/OSPF/IS-IS等），请按照以下验证层次顺序实施，不要跳过任何层次：
1. 配置验证
2. 协议状态验证
3. 路由验证（包括协议路由验证和路由验证）
   - 协议路由验证：使用协议专属命令（如display bgp routing-table）
   - 路由验证：使用通用路由表命令（display ip routing-table）
4. FIB验证（必须包含display fib或display ipv6 fib）
"""

    # ⭐ 关键修改（2026-04-27）：根据场景识别结果动态生成第5层说明
    if requires_full_verification_guidance:
        # 5大场景：流量验证
        v2_0_intelligent_guidance += f"""5. 流量验证（使用测试仪进行双向流量验证，验证TxRateFrames和RxRateFrames）
   场景识别：{matched_scenario_guidance} ✅

"""
    else:
        # 其他场景：连通性验证
        v2_0_intelligent_guidance += f"""5. 连通性验证（使用ping测试验证路由可达性，不使用测试仪流量验证）
   场景识别：不属于5大场景（基础协议/ECMP/FRR/GR/NSR） ⚠️

"""

    # 根据验证层次生成详细的验证步骤说明
    for i, layer in enumerate(verification_layers, 1):
        v2_0_intelligent_guidance += f"\n第{i}层：{layer}\n"

        # ⭐ 关键修改：添加从YAML提取的具体commands
        if layer in verification_commands and verification_commands[layer]:
            v2_0_intelligent_guidance += f"  **推荐验证命令**（来自YAML配置）:\n"
            for cmd in verification_commands[layer]:
                v2_0_intelligent_guidance += f"    - `{cmd}`\n"

        # ⭐ 新增：注入key_fields（2026-04-29）
        if layer in verification_key_fields and verification_key_fields[layer]:
            v2_0_intelligent_guidance += f"  **关键字段**（必须验证）:\n"
            for field in verification_key_fields[layer]:
                v2_0_intelligent_guidance += f"    - {field}\n"

        # ⭐ 新增：注入v2_2_note（验证注意事项）
        if layer in verification_v2_2_notes and verification_v2_2_notes[layer]:
            v2_0_intelligent_guidance += f"  ⚠️ **验证要点**: {verification_v2_2_notes[layer]}\n"

        if not (layer in verification_commands and verification_commands[layer]):
            # 如果没有具体commands，使用通用说明
            if "配置验证" in layer:
                v2_0_intelligent_guidance += "  使用display命令检查配置和表项\n"
            elif "协议状态验证" in layer or "隧道状态验证" in layer:
                v2_0_intelligent_guidance += "  检查协议状态、邻居关系、隧道状态等\n"
            elif "路由验证" in layer:
                v2_0_intelligent_guidance += "  检查路由表、路由学习情况\n"
            elif "FIB验证" in layer:
                v2_0_intelligent_guidance += "  检查FIB表，确认路由已下发\n"
            elif "会话表验证" in layer or "会话验证" in layer:
                v2_0_intelligent_guidance += "  检查会话表、连接状态\n"
            elif "测试结果验证" in layer:
                v2_0_intelligent_guidance += "  查看测试结果和统计数据\n"
            elif "流量验证" in layer:
                if need_tester_result:
                    v2_0_intelligent_guidance += "  使用测试仪发送流量，验证功能效果\n"
                else:
                    v2_0_intelligent_guidance += "  使用模块专用工具验证（如NQA Client、DHCP Client等）\n"
            elif "连接状态验证" in layer:
                v2_0_intelligent_guidance += "  使用客户端工具验证连接\n"
            else:
                v2_0_intelligent_guidance += "  根据具体功能验证\n"

    # 添加测试仪配置指导
    if need_tester_result:
        v2_0_intelligent_guidance += f"""
**【测试仪配置要求】**:
- ✅ 本模块需要测试仪
- 测试仪类型: L23流量接口
- 推荐端口数: 2个
- 流量类型: {verification_method_info.get('verification_method', '业务流量')}
"""
    else:
        v2_0_intelligent_guidance += f"""
**【测试仪配置要求】**:
- ❌ 本模块不需要测试仪
- 验证方式: {verification_method_info.get('verification_method', 'display命令验证')}
"""
        if verification_method_info.get('example_command'):
            v2_0_intelligent_guidance += f"- 示例命令: {verification_method_info.get('example_command')}\n"

    print(f"\n✅ v2.0智能验证指导已生成（{len(v2_0_intelligent_guidance)}字符）")
    print(f"{'='*80}\n")

    # ===== v2.0智能验证决策系统结束 =====

    # ⭐ 4.4.5 从Press命令手册检索命令参数信息（2026-04-29新增，方案B++）
    command_knowledge = retrieve_command_knowledge_from_press(module, funDes, press_command_json)
    if command_knowledge:
        print(f"✅ 命令参数知识已检索")

    # 4.5 推断验证领域（用于traffic verification）🔥 NEW
    verification_domain = infer_verification_domain(module)
    print(f"🔍 推断验证领域: {module} -> {verification_domain}")

    # 4.6 加载traffic verification模板🔥 NEW
    print(f"📚 加载traffic verification模板（domain={verification_domain}）...")
    traffic_verification_template = load_traffic_verification_template(verification_domain)
    traffic_template_loaded = bool(traffic_verification_template.get('principle'))

    if traffic_template_loaded:
        print(f"✅ 已加载验证模板: {verification_domain}")
    else:
        print(f"⚠️  使用默认验证模板")

    # 4.7 格式化traffic verification指导🔥 NEW
    traffic_verification_guidance = ""
    if traffic_template_loaded:
        traffic_verification_guidance = format_traffic_verification_guidance(
            traffic_verification_template,
            verification_domain
        )
        print(f"✅ Traffic verification指导已生成（{len(traffic_verification_guidance)}字符）")

    # 4.8 获取命令格式指导（生成前指导）🔥 NEW
    command_guidance = ""
    if COMMAND_VALIDATOR_AVAILABLE:
        try:
            print(f"📚 获取命令格式指导...")
            cmd_validator = TestCaseValidator()
            command_guidance = cmd_validator.get_command_guidance(module, funDes)
            print(f"✅ 命令格式指导已生成（{len(command_guidance)}字符）")
        except Exception as e:
            print(f"⚠️  命令格式指导生成失败: {e}")
            command_guidance = ""

    # 4.10 【新增】检索历史测试用例（SirchMunk知识库）🔥 NEW
    historical_cases_guidance = ""

    # ⭐ 检查环境变量是否启用 SirchMunk（2026-04-27更新）
    enable_sirchmunk = os.getenv('ENABLE_SIRCHMUNK', 'false').lower() == 'true'

    if enable_sirchmunk:
        try:
            from sirch_client import format_historical_cases_for_prompt

            print(f"📚 【SirchMunk】正在检索历史测试用例...")
            historical_cases_guidance = format_historical_cases_for_prompt(
                module,
                "常用测试方法和检查项总结",
                max_cases=3,
                round_dir=round_dir  # 传递轮次目录用于记录日志
            )

            if historical_cases_guidance:
                print(f"✅ 历史测试用例参考已生成（{len(historical_cases_guidance)}字符）")
            else:
                print(f"⚠️  未找到历史测试用例，将不使用参考")

        except ImportError:
            print(f"⚠️  sirch_client模块未找到，跳过历史用例检索")
            print(f"   提示：如果需要使用历史用例检索，请确保sirch_client.py在PYTHONPATH中")
            historical_cases_guidance = ""

        except Exception as e:
            print(f"⚠️  历史测试用例检索失败: {e}")
            print(f"   将不使用历史用例参考")
            historical_cases_guidance = ""
    else:
        print(f"⚠️ SirchMunk已禁用（环境变量 ENABLE_SIRCHMUNK={os.getenv('ENABLE_SIRCHMUNK', 'false')}）")
        print(f"   如需启用SirchMunk，请设置环境变量: export ENABLE_SIRCHMUNK=true")

    # 5. 构建增强版prompt
    prompt = f"""作为一位有丰富网络知识和测试经验的新华三集团网络设备测试架构师，如下是{module}相关功能，请针对这个功能，严格按照下面过程描述，分步骤设计详细完备的测试用例，要求每个过程步骤都有至少一个用例覆盖。
要求：提供详细的基础组网、业务配置、测试动作、预期结果，相关描述要细致完备，能够覆盖功能描述中涉及的所有设备

{historical_cases_guidance}

{design_info}

功能描述：
{funDes}

{deviceMap}

测试点设计原则:
1. 主测设备为H3C的交换机设备，一个测试点可以有多个主测设备
2. 测试点中涉及的功能要尽量在H3C交换机设备上进行验证，设计组网时非必要不要使用Host或者Server等第三方的主机
3. 所有涉及抓包的操作都需要通过测试仪与设备互联的接口进行，在设备侧添加镜像配置，将报文镜像给测试仪
4. 【重要】全面覆盖功能点：必须为功能描述中的每个配置步骤、每个参数、每个限制条件生成测试用例
   - 为不同参数组合生成独立测试用例（不做参数遍历）
   - 为每个地址族视图生成测试用例（IPv4单播、IPv4组播、IPv6单播、IPv6组播、VPN实例）
   - 为每个命令参数组合生成测试用例（as-set、detail-suppressed、suppress-policy、attribute-policy、origin-policy等）
   - 为负向场景生成测试用例（配置冲突、参数错误、配置限制）
   - 目标：测试用例数量8-12个，需求覆盖率≥90%

5. 【强制】base_config生成原则（2024-04-13优化）⭐:

   **【核心原则】只包含测试功能所需的最低配置**

   **定义**: base_config应该只包含为了让本次测试功能正常运行所需的最低限度的配置

   **错误示例**（必须避免）:
   - ❌ 测试BGP聚合，但包含ISIS进程配置
   - ❌ 测试DHCP Server，但包含OSPF配置
   - ❌ 测试ACL，但包含QoS配置
   - ❌ 测试静态路由，但包含路由策略配置

   **正确示例**（应该遵循）:
   - ✅ 测试BGP聚合：只包含BGP进程、BGP邻居、路由引入配置
   - ✅ 测试DHCP Server：只包含DHCP Server配置和接口地址配置
   - ✅ 测试OSPF：只包含OSPF进程、OSPF区域、接口OSPF配置
   - ✅ 测试ACL：只包含ACL规则配置，不包含其他协议

   **【判断方法】生成base_config后，请自查以下问题**:

   1. 配置X是否为本次测试功能所必需？
      - 如果删除配置X，测试功能是否无法正常运行？
      - 如果否，则不应该包含在base_config中

   2. 配置X是否是测试目标协议本身？
      - base_config应该只包含被测协议的基础配置
      - 例如：测试BGP功能，base_config只配置BGP进程和邻居

   3. 是否有更简单的替代方案？
      - 能否用更简单的配置实现相同的目的？
      - 例如：用静态路由代替动态路由协议（如果测试功能允许）

   **【本次测试协议】**: {primary_protocol.upper()}

   **【协议特定要求】**:
   {base_config_template.get('principle', '只包含测试功能必需的配置')}

   **【必需字段】**: {', '.join(base_config_template.get('required_fields', ['interface_address']))}

   **【最小化示例】**:
   {base_config_template.get('minimal_example', '接口{interface}配置IP地址{ip}')}

   **【禁止配置】**:
   - 测试{primary_protocol.upper()}时，不应包含: {', '.join(base_config_template.get('forbidden', ['其他无关协议']))}
   - 优先使用简单配置（静态路由 > 动态路由）

6. 【强制】分阶段生成策略（2026-04-28优化）：

   **第{round_num}轮的策略和目标**：
   {get_round_strategy(round_num)}

   **当前轮次：第{round_num}轮**

7. 【强制】测试用例类型要求（2026-04-28优化）：

   **必须覆盖的测试用例类型**：
   - ✅ **正向测试**（60%）：验证功能正常工作
     - 示例：验证配置下发后功能是否生效
     - 示例：验证路由学习是否正确
     - 示例：验证流量转发是否正常

   - ✅ **负向测试**（30%）：验证异常场景处理
     - **配置删除**：删除配置后的行为
     - **配置冲突**：配置冲突或覆盖的行为
     - **异常输入**：异常输入、错误参数的处理
     - 示例：验证删除filter-policy后路由是否恢复
     - 示例：验证重复配置的覆盖行为

   - ✅ **边界测试**（10%）：验证边界值和极限场景
     - **最大值**：配置最大值、最大数量
     - **最小值**：配置最小值、最小数量
     - **范围限制**：超出范围的处理
     - 示例：验证配置1000条规则是否成功
     - 示例：验证配置1001条规则是否失败

   **第{round_num}轮的类型分配**：
   {get_round_type_distribution(round_num)}

   **负向测试检查清单**：
   - [ ] 是否包含配置删除测试？
   - [ ] 是否包含配置冲突测试？
   - [ ] 是否包含异常输入测试？

   **边界测试检查清单**：
   - [ ] 是否包含最大值测试？
   - [ ] 是否包含最小值测试？
   - [ ] 是否包含范围限制测试？

8. 其中某些描述你不懂，或者非相关模块强相关功能，你应该明确记录告诉我，不生成对应的测试点

9. 【强制】验证原则（2024-04-13优化，2026-04-27修订）⭐:
"""

    # ⭐ 关键修改（2026-04-27）：根据场景识别结果动态生成验证原则
    if requires_full_verification_guidance:
        # 5大场景：流量验证原则
        prompt += """
   **【目标】**: 使用测试仪进行完整的4层验证（直连路由 → 协议学习 → ARP → 流量）

   **【验证方法分层】**:
   1. **配置验证**（必须）: 使用display命令检查配置和表项
      - 示例: display bgp peer, display ospf routing, display nat session
   2. **协议验证**（推荐）: 使用测试仪协议仿真验证协议交互
      - 示例: BGP/OSPF协议使用H3C设备对仿，测试仪用于流量验证
   3. **业务验证**（强烈推荐）⭐: 使用测试仪进行双向流量验证
      - 示例: ICMP/TCP流量测试，验证TxRateFrames和RxRateFrames

   **【流量验证要求】**:
   - ✅ **必须**在验证步骤中包含流量测试（特别是步骤2功能验证）
   - ✅ 流量验证必须使用双端口模式：Port1发包 + Port2收包
   - ✅ expected字段示例："从Port1发送1000个ICMP包到10.10.1.0/24，Port2收到≥1000个响应包，丢包率<1%"
   - ✅ 测试仪统计格式：
     - "测试仪Port1发包统计（TxRateFrames），期望：发送 ≥ N帧"
     - "测试仪Port2收包统计（RxRateFrames），期望：收到 ≥ N帧"

   **【标准组网模式】**:
   - TM Port1 --- DUT1 --- DUT2 --- TM Port2
   - 流量流向：Port1发包 → DUT1 → DUT2 → Port2收包

   **【测试仪配置】**:
   - ✅ **必须**在test_background中添加tester_config字段
   - 💡 **详细配置示例**：见输出格式要求中的tester_config完整示例

   **场景识别**: {matched_scenario_guidance} ✅
"""
    else:
        # 其他场景：ping验证原则
        prompt += """
   **【目标】**: 使用ping/display命令验证路由可达性，不使用测试仪流量验证

   **【验证方法分层】**:
   1. **配置验证**（必须）: 使用display命令检查配置和表项
      - 示例: display bgp peer, display ospf routing, display nat session
   2. **协议验证**（推荐）: 使用display命令验证协议状态和邻居关系
      - 示例: display bgp peer, display ospf peer, display ospf lsdb
   3. **连通性验证**（强烈推荐）⭐: 使用ping测试验证路由可达性
      - 示例: ping ipv6 FC00:11::1，验证路由的端到端可达性

   **【连通性验证要求】**:
   - ✅ **必须**在验证步骤中包含ping测试（特别是步骤2功能验证）
   - ✅ ping测试验证路由的端到端可达性
   - ✅ expected字段示例："ping ipv6 FC00:11::1，期望收到响应包，丢包率<1%"
   - ✅ ping统计格式：
     - "在DUT3上执行：ping ipv6 FC00:11::1"
     - "期望：收到响应包，丢包率 < 1%"
   - ❌ **禁止**使用测试仪流量验证（TxRateFrames/RxRateFrames）
   - ❌ **禁止**在test_background中添加tester_config字段

   **【标准组网模式】**:
   - DUT1 --- DUT2 --- DUT3
   - 验证方式：在DUT3上ping DUT2的接口地址

   **场景识别**: 不属于5大场景（基础协议/ECMP/FRR/GR/NSR） ⚠️
"""

    prompt += f"""

   {v2_0_intelligent_guidance}

   {traffic_verification_guidance}

   {command_knowledge}

9. 【强制】命令格式指导（2024-04-13命令行校验集成）⭐⭐⭐:

   **【目标】**: 确保生成的测试用例使用正确的命令格式，基于实际设备命令参考

   **【命令格式要求】**:
   1. **使用标准命令格式**：
      - ✅ 正确: display ip routing-table
      - ✅ 正确: system-view -> bgp 100
      - ❌ 错误: disp ip route (使用完整单词，不缩写)
      - ❌ 错误: sh ip int br (不使用Unix风格缩写)

   2. **使用正确的分隔符**：
      - 参数间使用空格分隔
      - 箭头使用" -> "（前后有空格）
      - 管道符使用完整格式（如display include | include xxx）

   3. **参数格式要求**：
      - IP地址: x.x.x.x 或 x.x.x.x/mask (如192.168.1.1或192.168.1.0/24)
      - 接口: GigabitEthernetx/x/x 或 Gx/x/x (如GigabitEthernet1/0/1)
      - VLAN: 数字 (如VLAN 10)
      - ACL: 数字 (如ACL 2000)
      - 路由策略: 字符串 (如route-policy xxx)

   4. **禁止使用模糊描述**：
      - ❌ 避免: "配置成功"、"功能正常"、"消失"、"存在"、"生效"
      - ✅ 使用: "输出显示...状态为..."、"包含...表项"
      - 💡 **详细的expected字段编写要求**：详见第12条【期望值描述标准模板】

   {command_guidance}

10. 【条件触发】直连路由验证指导（2024-04-27新增，2026-04-27修订）⭐⭐⭐:

   **【目标】**: 为特定场景提供直连路由验证指导，确保流量转发的可达性

   **【适用场景】**（仅以下5种场景需要测试仪验证）:
   1. **基础协议场景**: BGP/OSPF/IS-IS基础配置，验证直连路由确保下一跳可达
   2. **ECMP场景**: 验证多条等价路径的下一跳都通过直连路由可达
   3. **FRR场景**: 验证主备下一跳都通过直连路由可达
   4. **GR场景**: 验证优雅重启期间直连路由保持转发
   5. **NSR场景**: 验证非停止路由期间直连路由保持转发

   **【不适用场景】**（使用ping/display命令验证即可）:
   - ❌ **路由聚合场景**: 使用ping测试 + display命令验证路由表，不需要测试仪
   - ❌ **配置参数验证**: 使用display命令验证参数生效 + ping测试
   - ❌ **负向测试**: 使用display命令验证配置失败/错误提示

   **【拓扑要求】**:
   - 3设备拓扑：DUT1 (Tester) --- DUT2 (中间设备) --- DUT3 (对等设备)
   - 路由协议在DUT2和DUT3之间运行（如BGP、OSPF、IS-IS）
   - DUT2需要将流量转发到DUT3发布的路由
   - **关键点**：路由协议的下一跳（DUT3）必须通过直连路由可达

   **【验证原则】**:
   1. **先验证直连路由，再验证路由协议，最后验证流量转发**
   2. **直连路由是路由协议流量转发的基础**
   3. **必须确认路由协议的下一跳在直连路由的网段内**

   **【验证步骤】**:

   步骤1: 配置验证（验证直连路由存在）
   - 命令: display ip routing-table protocol direct
   - 期望: 输出显示包含路由协议下一跳网段的直连路由
   - 示例:
     ```
     Destination/Mask    Proto   Pre Cost        NextHop         Interface
     10.1.1.0/24         Direct  0   0           10.1.1.2        GigE1/0/1
     30.1.1.0/24         Direct  0   0           30.1.1.2        GigE1/0/2
     ```

   步骤2: 路由协议验证（验证路由学习）
   - 命令: display ip routing-table protocol bgp (或 ospf/isis)
   - 期望: 输出显示学到路由协议发布的路由
   - **关键验证点**: 路由的NextHop必须在直连路由的网段内
   - 示例: BGP路由192.168.1.0/24，NextHop=30.1.1.3（在直连网段30.1.1.0/24内）

   步骤3: ARP/FIB验证（验证硬件转发）
   - 命令: display arp [next_hop_ip]
   - 期望: 输出显示路由协议下一跳的ARP表项已学习
   - 命令: display fib [destination_network]
   - 期望: 输出显示路由已下发到硬件转发表

   步骤4: 流量验证（验证端到端转发）
   - 从测试仪Port1发送ICMP流量到路由协议发布的网段
   - 验证流量能通过直连路由到达路由协议下一跳
   - 验证流量能到达最终目的地
   - 期望: 丢包率<1%，转发正常

   **【expected字段编写示例】**:

   **示例1: BGP直连路由验证**
   ```
   在DUT2上查看直连路由表。命令：display ip routing-table protocol direct，
   输出显示直连路由30.1.1.0/24存在，状态为Up，接口为GigabitEthernet1/0/2。
   在DUT2上查看BGP路由表。命令：display bgp routing-table ipv4，
   输出显示学到BGP路由192.168.1.0/24，下一跳为30.1.1.3（在直连网段30.1.1.0/24内）。
   从Port1发送1000个ICMP请求包到192.168.1.0/24网段，Port2收到≥1000个响应包，丢包率<1%
   ```

   **【注意事项】**:
   - ⚠️ 只有上述5大场景需要测试仪验证，其他场景使用ping/display命令即可
   - ⚠️ 直连路由验证是这5大场景测试的基础，不应省略
   - ⚠️ 必须确认路由协议的下一跳IP在直连路由的网段内
   - ⚠️ 流量验证前必须确认ARP表项已学习
   - ⚠️ 验证FIB表确保路由已下发到硬件

11. 【强制】思维链引导指导（2024-04-27新增）⭐⭐⭐:

   **【目标】**: 引导AI通过结构化思考生成高质量的测试用例，避免任务分解错误

   **【适用范围】**: 路由协议领域（BGP、OSPF、OSPFv3、IS-IS、RIP）

   **【核心问题】**: AI容易将测试用例生成当作"文本生成"任务，导致：
   - ❌ 拓扑设计错误（2设备 vs 3设备选择错误）
   - ❌ 流量验证位置错误（发布者侧 vs 学习者侧）
   - ❌ 验证逻辑不完整（缺少关键验证步骤）

   **【思维链方法】**: 在生成测试用例之前，先完成4个阶段的深度分析

   **🎯 第1阶段：场景分析（强制思考并输出）**

   ⚠️ **强制要求**：在生成test_background之前，必须先回答以下3个问题，并将答案包含在test_background中！

   **问题1：功能定义**
   这个功能是什么？请用1-2句话描述。
   示例：OSPFv3 ABR路由聚合，ABR将Area 1的详细路由聚合为汇总路由发布到Area 0。

   **问题2：测试价值**
   为什么要测试这个功能？请用1-2句话描述。
   示例：验证ABR能否正确聚合并发布路由，减少LSDB规模和路由表项，同时确保流量可达性。

   **问题3：验证逻辑（4阶段完整链条）**
   如何证明功能正确？请描述完整的验证链条（a → b → c → d）。
   示例：
   - a) DUT2（Area 1）发布详细路由FC00:1::/64和FC00:2::/64
   - b) DUT1（ABR）配置abr-summary FC00::/32进行聚合
   - c) DUT3（Area 0）学习到聚合路由FC00::/32，不再学习明细路由
   - d) 流量验证：在DUT3上ping验证聚合网段可达（可以是ping，不一定要测试仪）

   **问题4：测试难点**（可选）
   验证过程中有什么难点？
   示例：聚合路由Null0终止，端到端流量验证需要3设备拓扑。

   **🌐 第2阶段：拓扑设计（系统决策）**

   ⭐ **拓扑选择决策树**（请严格遵循）

   **第1步：判断测试目标**

   问：这个功能需要验证"路由学习"还是"路径切换"？

   A. 如果是"路由学习"：
      - 基础路由学习（如BGP邻居、OSPFv3邻居）→ 2设备线性拓扑
      - 路由聚合（如ABR聚合、ASBR聚合）→ 3设备拓扑
      - Gateway过滤 → 3设备拓扑（需要2个路由发布源）

   B. 如果是"路径切换"或"流量切换"：
      - FRR快速重路由 → 3设备三角拓扑或4设备菱形拓扑
      - ECMP负载分担 → 3设备三角拓扑
      - BFD Cost调整 → 3设备三角拓扑

   **第2步：判断测试位置**

   问：在哪里验证功能？

   A. 如果在"路由发布者"侧验证：
      - 路由聚合 → 在DUT3（学习者侧）验证
      - Gateway过滤 → 在DUT1（过滤者）验证

   B. 如果在"流量转发"侧验证：
      - FRR → 在流量发送侧（如DUT1）验证
      - ECMP → 在流量发送侧验证

   **第3步：根据第1、2步选择拓扑**

   | 测试目标 | 验证位置 | 推荐拓扑 | 理由 |
   |---------|---------|---------|------|
   | 基础路由学习 | DUT2 | 2设备线性 | 简单直接 |
   | 路由聚合 | DUT3 | 3设备线性 | 需要验证学习者侧 |
   | Gateway过滤 | DUT1 | 3设备线性 | 需要2个发布源 |
   | FRR | DUT1 | 3设备三角 | 需要备份路径 |
   | ECMP | DUT1 | 3设备三角 | 需要多路径 |
   | BFD Cost调整 | DUT1 | 3设备三角 | 需要主备路径 |

   **第4步：在test_background中明确说明拓扑选择理由**

   在test_background的"topology"部分添加：
   ```json
   {{
     "topology": {{
       "type": "3设备线性组网",
       "reason": "Gateway过滤需要2个路由发布源（DUT2和DUT3），在DUT1上验证过滤效果"
     }}
   }}
   ```

   **传统决策方法（保留参考）**

   **决策1：设备数量（2设备 vs 3设备）**
   - 2设备拓扑：DUT1 --- DUT2
     - 适用场景：基础协议配置、邻居建立、基础路由学习
     - 流量验证：在DUT2侧验证
   - 3设备拓扑：DUT1 --- DUT2 --- DUT3
     - 适用场景：路由聚合、ECMP、FRR、GR、NSR
     - 流量验证：在DUT3侧（学习者侧）验证

   **决策2：设备角色分配**
   - DUT1角色：ABR/ASBR/发布者/中间设备
   - DUT2角色：路由发布者/对等设备
   - DUT3角色：路由学习者/验证侧

   **决策3：测试仪连接（黄金法则）**
   - ⭐⭐⭐ **流量验证必须在"学习者侧"** ⭐⭐⭐
   - 路由聚合场景：测试仪连接DUT3（学习者侧），不是DUT2（发布者侧）
   - 原因：聚合路由在DUT1终止（Null0），只有从DUT3侧发送流量才能验证端到端转发

   **📦 第3阶段：流量验证设计（端到端）**

   设计流量验证路径：

   1. **流量路径设计**：
      - 起点：测试仪Port1（连接DUT3）
      - 中间：DUT3 → DUT1（ABR）→ DUT2
      - 终点：DUT2的测试网段或测试仪Port2

   2. **流量目的地址选择**：
      - ✅ 正确：聚合网段内的IP（如2001:DB8:1::1）
      - ❌ 错误：聚合路由本身（聚合路由指向Null0，流量会被丢弃）

   3. **验证成功标准**：
      - 💡 参考：第9条【验证原则】中的验证方法分层
      - 第1层：直连路由验证（display ip routing-table protocol direct）
      - 第2层：路由协议学习验证（display bgp/ospf routing-table）
      - 第3层：ARP/FIB验证（display arp, display fib）
      - 第4层：流量验证（测试仪收发包统计）或连通性验证（ping测试）

   **📝 第4阶段：生成测试用例**

   基于前3个阶段的深度分析，生成完整的测试用例：
   - 包含test_background（拓扑、接口连接、base_config）
   - 包含test_cases数组（每个测试用例5个步骤）
   - 每个测试用例的expected字段详细（≥30字符，包含验证命令）

   **【思维链示例】**

   **示例：OSPFv3 ABR路由聚合**

   *第1阶段：场景分析（思考并输出）*
   - 功能定义：ABR路由聚合，ABR将Area 1的详细路由聚合为汇总路由发布到Area 0
   - 测试价值：验证ABR能否正确聚合并发布路由，减少LSDB规模和路由表项
   - 验证逻辑：
     * a) DUT2（Area 1）发布详细路由FC00:1::/64和FC00:2::/64
     * b) DUT1（ABR）配置abr-summary FC00::/32进行聚合
     * c) DUT3（Area 0）学习到聚合路由FC00::/32，不再学习明细路由
     * d) 在DUT3上ping验证聚合网段可达
   - 测试难点：聚合路由Null0终止，需要3设备拓扑

   *第2阶段：拓扑设计*
   - 设备数：3设备（DUT1/ABR + DUT2/发布者 + DUT3/学习者）
   - 设备角色：DUT1=ABR, DUT2=Area1发布者, DUT3=Area0学习者
   - 测试仪连接：Port1连接DUT3（学习者侧）

   *第3阶段：流量验证设计*
   - 流量路径：Port1 → DUT3 → DUT1 → DUT2
   - 流量目的：2001:DB8:1::1（详细路由网段）
   - 验证标准：直连路由 → OSPF学习 → ARP → 流量验证

   *第4阶段：生成测试用例（包含CoT输出）*
   - test_background.功能定义: "OSPFv3 ABR路由聚合，ABR将Area 1的详细路由聚合为汇总路由发布到Area 0，减少LSDB规模和路由表项"
   - test_background.测试价值: "验证ABR能否正确聚合并发布路由，减少路由表项数量，同时确保流量可达性"
   - test_background.验证逻辑: "a) DUT2（Area 1）发布详细路由FC00:1::/64和FC00:2::/64 → b) DUT1（ABR）配置abr-summary FC00::/32进行聚合 → c) DUT3（Area 0）学习到聚合路由FC00::/32，不再学习明细路由 → d) 在DUT3上ping验证聚合网段可达"
   - test_background.topology.type: "3设备线性组网"
   - test_background.devices: ["DUT1 (H3C Switch, ABR)", "DUT2 (H3C Switch, Area 1发布者)", "DUT3 (H3C Switch, Area 0学习者)"]
   - test_cases[0].expected: "在DUT3上查看OSPFv3路由表。命令：display ospfv3 routing，输出显示学到聚合路由2001:DB8::/32，下一跳为DUT1。从Port1发送ICMPv6流量到2001:DB8:1::1，Port2收到响应包，丢包率<1%"

   **【强制要求】**:
   - ⚠️ 生成测试用例前，必须完成上述4个阶段的思考
   - ⚠️ **必须将前3个问题的答案输出到test_background中**（见输出格式要求）
   - ⚠️ test_background必须包含以下3个字段：
     * "功能定义": ...（必填，1-2句话）
     * "测试价值": ...（必填，1-2句话）
     * "验证逻辑": ...（必填，格式：a) ... → b) ... → c) ... → d) ...）
   - ⚠️ 如果是路由协议场景，必须判断是否需要3设备拓扑
   - ⚠️ 如果是路由聚合场景，流量验证必须在学习者侧（DUT3）
   - ⚠️ expected字段必须包含4层验证（直连路由 → 协议学习 → ARP → 流量）

12. 【强制】期望值描述标准模板（2026-04-28新增）⭐⭐⭐:

   **【目标】**: 确保期望值描述精确、明确，包含验证命令、验证时机、验证条件、期望结果

   **【禁止】**: 使用模糊描述（如"可能"、"大概"、"应该"、"也许"、"左右"、"或显示为"）

   **【标准模板】**:

   1. **配置验证**：
      模板：`在{{设备}}上执行{{命令}}，期望{{输出条件}}`
      示例：`在DUT1上执行display ospfv3 peer，期望输出包含State: Full`

   2. **状态验证**：
      模板：`{{触发条件}}后，等待{{时间}}，在{{设备}}上执行{{命令}}，期望{{状态}}为{{值}}`
      示例：`BFD状态变为Down后，等待5秒，在DUT1上执行display ospfv3 interface，期望Cost为110`

   3. **流量验证**：
      模板：`从{{端口}}发送{{数量}}个{{类型}}包到{{目的地址}}，期望{{端口}}收到{{数量}}个包，丢包率<{{阈值}}`
      示例：`从Port1发送1000个ICMP包到10.1.1.2，期望Port2收到1000个包，丢包率<1%`

   4. **表项验证**：
      模板：`在{{设备}}上执行{{命令}}，期望{{表项}}包含{{数量}}个条目，其中{{特定条目}}存在`
      示例：`在DUT1上执行display arp，期望ARP表包含1个条目，其中10.1.1.2存在`

   **【检查清单】**:
   - [ ] 是否包含验证命令？
   - [ ] 是否明确验证时机？（状态变化后多久验证？）
   - [ ] 是否明确验证条件？（触发条件是什么？）
   - [ ] 是否明确期望结果？（具体的值、数量、状态）
   - [ ] 是否避免使用模糊词汇？（详见本条开头的【禁止】部分）

   **【常见错误示例】**:
   - ❌ "期望：Maximum load-balancing配置（可能显示为32或64）"
   - ✅ "期望：Maximum load-balancing显示为32（H3C设备系统缺省值）"

   - ❌ "期望：BFD Down时，Cost变为110"
   - ✅ "BFD状态变为Down后，等待5秒，在DUT1上执行display ospfv3 interface，期望Cost为110"

   - ❌ "期望：路由聚合生效"
   - ✅ "在DUT3上执行display ospfv3 routing，期望学到聚合路由FC00::/32，下一跳为DUT1，不包含明细路由FC00:1::/64"

13. 【新增】expected_textfsm 结构化验证（可选）⭐:

   **【目标】**: 为 display 命令提供结构化验证信息，辅助 Fix Round 进行精确修复

   **【格式】**: 在 steps 数组中，每个 step 可以包含可选的 expected_textfsm 字段

   **【示例】**:
   {{
     "action": "步骤1【配置下发】: ...",
     "expected": "【步骤1验证】... display ip routing-table ...",
     "expected_textfsm": {{
       "verification_type": "textfsm_structured",
       "display_checks": [
         {{
           "cmd": "display ip routing-table 10.1.1.0/24",
           "expect_structure": [
             {{
               "DESTINATION": "10.1.1.0/24",
               "PROTO": "OSPF"
             }}
           ]
         }}
       ]
     }}
   }}

   **【说明】**:
   - expected_textfsm 是可选字段，不影响 expected 字段
   - 如果包含 expected_textfsm，Fix Round 会基于此进行精确修复
   - cmd 字段必须是完整的 display 命令
   - expect_structure 可以包含 1-2 个关键字段作为占位符

   **【不强制要求】**: AI 可以不生成 expected_textfsm，后处理会自动生成


【重要】输出格式要求：

⭐⭐⭐ 必须严格按照以下JSON格式输出⭐⭐⭐

⚠️ 强制要求1：test_background 是必需字段，不能为空！
⚠️ 强制要求2：test_background 必须包含 topology、interface_connectivity、base_config 三个子字段！
⚠️ 强制要求3：test_background 在模块级定义，只定义一次，不要在每个测试用例中重复！
⚠️ 强制要求4：如果省略 test_background 字段，将被视为格式错误！

【Few-shot示例说明】
⚠️ 所有示例都是完整的模块级JSON结构（包含module_name、test_background、test_cases）
⚠️ 为了节省空间，部分示例的test_cases数组只包含1个测试用例，但结构必须是完整的
⚠️ test_background在模块级定义一次，所有test_cases共享，不要在每个test_case中重复定义
⚠️ 如果你生成的JSON缺少test_background，将被视为格式错误！

⚠️ 输出必须是纯JSON格式，不要包含任何其他文字说明！
⚠️ 必须以 '{{' 开头，以 '}}' 结尾！
⚠️ 不要使用Markdown代码块（如 ```json）！

```json
{{
  "module_name": "{module}",
  "test_background": {{
    // ⚠️ 必需字段，不能省略！
    // ⚠️ CoT思维链引导：必须先回答3个核心问题，并将答案包含在test_background中！

    "功能定义": "功能描述（1-2句话）。示例：OSPFv3 ABR路由聚合，ABR将Area 1的详细路由聚合为汇总路由发布到Area 0，减少LSDB规模和路由表项。",

    "测试价值": "测试目的（1-2句话）。示例：验证ABR能否正确聚合并发布路由，减少路由表项数量，同时确保流量可达性。",

    "验证逻辑": "完整验证链条（4阶段：a → b → c → d）。示例：a) DUT2（Area 1）发布详细路由FC00:1::/64和FC00:2::/64 → b) DUT1（ABR）配置abr-summary FC00::/32进行聚合 → c) DUT3（Area 0）学习到聚合路由FC00::/32，不再学习明细路由 → d) 在DUT3上ping验证聚合网段可达",
"""

    # ⭐ 动态生成topology和interface_connectivity（2026-05-11）
    if requires_full_verification_guidance:
        # 需要测试仪：包含TestMaster1，设备与测试仪的3条连线
        prompt += """    "topology": {{
      "type": "拓扑类型（如：线性组网、星型组网、双归互联组网）",
      "topo_file": "default.topox",
      "devices": ["DUT1 (H3C Switch)", "DUT2 (H3C Switch)", "TestMaster1 (测试仪)"]
      // [注意] 需要测试仪时包含TestMaster1
    }},
    "interface_connectivity": [
      {{
        "device": "DUT1",
        "interface": "GigabitEthernet1/0/1",
        "ip": "10.1.1.1/24",
        "peer_device": "DUT2",
        "peer_interface": "GigabitEthernet1/0/2",
        "peer_ip": "10.1.2.1/24"
      }},
      {{
        "device": "DUT1",
        "interface": "GigabitEthernet1/0/2",
        "ip": "10.1.2.1/24",
        "peer_device": "TestMaster1",
        "peer_interface": "Port1",
        "peer_ip": "10.1.2.2/24"
      }},
      {{
        "device": "DUT2",
        "interface": "GigabitEthernet1/0/3",
        "ip": "10.1.3.1/24",
        "peer_device": "TestMaster1",
        "peer_interface": "Port2",
        "peer_ip": "10.1.3.2/24"
      }}
    ],
"""
    else:
        # 不需要测试仪：只包含DUT设备，只有设备间连线
        prompt += """    "topology": {{
      "type": "拓扑类型（如：线性组网、星型组网、双归互联组网）",
      "topo_file": "default.topox",
      "devices": ["DUT1 (H3C Switch)", "DUT2 (H3C Switch)", "DUT3 (H3C Switch)"]
      // [注意] 不需要测试仪，只包含DUT设备
    }},
    "interface_connectivity": [
      {{
        "device": "DUT1",
        "interface": "GigabitEthernet1/0/1",
        "ip": "10.1.1.1/24",
        "peer_device": "DUT2",
        "peer_interface": "GigabitEthernet1/0/2",
        "peer_ip": "10.1.2.1/24"
      }}
    ],
"""

    # ⭐ 关键修改（2026-04-27）：根据场景识别结果动态生成tester_config示例
    if requires_full_verification_guidance:
        prompt += """    "tester_config": {{
      "tester_type": "Spirent TestCenter",
      "tester_ports": [
        {{
          "port_id": "Port1",
          "port_type": "L23流量接口",
          "role": "流量发送端口",
          "connection": {{
            "target_device": "DUT1",
            "target_interface": "G1/0/1"
          }}
        }},
        {{
          "port_id": "Port2",
          "port_type": "L23流量接口",
          "role": "流量接收端口",
          "connection": {{
            "target_device": "DUT2",
            "target_interface": "G1/0/2"
          }}
        }}
      ],
      "traffic_flow": "Port1发包 → DUT1 → DUT2 → Port2收包"
    }},
"""
    else:
        prompt += """    // ⚠️ 不需要测试仪，不包含tester_config字段
"""

    # ⭐ 动态生成neighbor_status（2026-05-11）
    if requires_full_verification_guidance:
        neighbor_status_example = "DUT1与DUT2已建立BGP邻居，状态Established"
    else:
        neighbor_status_example = "DUT1与DUT2已建立OSPF邻居，状态Full"

    prompt += f"""    "base_config": {{
      "protocol_process": "协议进程配置（如：DUT1: BGP进程100, AS 100；DUT2: OSPF进程1, Router-ID 1.1.1.1）",
      "neighbor_status": "邻居状态（如：{neighbor_status_example}）"
    }}
  }},
  "test_cases": [
    {{
      "id": "TC001",
      "description": "测试用例描述",
      "from_input": "需求来源（从功能描述中提取）",
      // ⚠️ 注意：每个测试用例中不要包含 test_background！
      "steps": [
        {{
          "action": "步骤1【配置下发】: 在DUT1上配置功能。命令：system-view -> ...",
          "expected": "【步骤1验证】配置已生效验证：\n【表项验证】（1-3个display命令）：\n  1. display xxx\n     期望：配置已生效\n  2. display xxx\n     期望：状态正确"
        }},
"""

    # ⭐ 关键修改（2026-04-27）：根据场景识别结果动态生成步骤2示例
    if requires_full_verification_guidance:
        # 5大场景：流量验证示例
        prompt += """        {{
          "action": "步骤2【功能验证】:\\n发送流量验证功能\\n流量配置：从Port1发包，源IP、目的IP、协议、端口；验证Port2收包",
          "expected": "【步骤2验证】多维度验证（按验证层次实施）：\\n【表项验证】：\\n  # 第2层：协议状态验证\\n  1. display xxx peer\\n     期望：协议状态正确\\n\\n  # 第3层：路由验证\\n  2. display xxx routing-table  # 协议路由验证\\n     期望：存在协议路由\\n\\n  3. display ip routing-table  # 路由验证\\n     期望：路由已下发到RIB\\n\\n  # 第4层：FIB验证\\n  4. display fib  # FIB验证\\n     期望：路由已下发到FIB\\n\\n【流量验证】：\\n  5. 发送L3业务流验证路由真正可用\\n     测试仪Port1发包统计（TxRateFrames）\\n     期望：发送 >= 1000帧\\n\\n     测试仪Port2收包统计（RxRateFrames）\\n     期望：收到 >= 1000帧\\n     期望：双向流量正常转发，丢包率 < 1%"
        }},
"""
    else:
        # 其他场景：ping验证示例
        prompt += """        {{
          "action": "步骤2【功能验证】:\\n验证路由可达性和功能效果",
          "expected": "【步骤2验证】多维度验证（按验证层次实施）：\\n【表项验证】：\\n  # 第2层：协议状态验证\\n  1. display xxx peer\\n     期望：协议状态正确\\n\\n  # 第3层：路由验证\\n  2. display xxx routing-table  # 协议路由验证\\n     期望：存在协议路由\\n\\n  3. display ip routing-table  # 路由验证\\n     期望：路由已下发到RIB\\n\\n  # 第4层：FIB验证\\n  4. display fib  # FIB验证\\n     期望：路由已下发到FIB\\n\\n【连通性验证】：\\n  5. 在DUT3上执行：ping ipv6 FC00:11::1\\n     期望：收到响应包，丢包率 < 1%\\n     证明：路由可达，功能正常"
        }},
"""

    prompt += f"""        {{
          "action": "步骤3【边界测试】:\\n测试边界场景\\n配置：修改关键参数到边界值",
          "expected": "【步骤3验证】边界验证：\\n【表项验证】：\\n  1. display xxx\\n     期望：边界值配置生效"
        }}
      ]
    }}
  ]
}}
```

⭐ 关键要求：
1. test_background 应该适用于本模块的所有测试用例
2. 测试步骤（steps）中的配置操作应该基于 test_background 中定义的基础环境
3. ⚠️ 输出必须是纯JSON，不要包含任何解释性文字

前置条件编写要求：
- test_background.topology：明确拓扑类型、设备列表
- test_background.interface_connectivity：详细列出所有接口连接关系
- test_background.base_config：说明协议的基础配置参数（进程号、AS号、NET值等）
- 测试步骤中不要再重复这些基础配置，专注于测试操作本身

===============================================================================
⭐ 测试步骤编写原则
===============================================================================

【重要】步骤拆分原则：
1. 每个独立配置操作必须是一个独立步骤
   - 正确：步骤1配置接口 → 步骤2配置路由协议 → 步骤3验证
   - 错误：步骤1配置接口、路由协议（合并操作）

2. 每个验证操作必须是一个独立步骤
   - 正确：配置后立即验证 → 下一步配置 → 再次验证
   - 错误：配置多个操作后只验证一次

3. 步骤编号必须清晰
   - 格式：步骤1: ...；步骤2: ...；步骤3: ...
   - 作用：便于阅读和执行

⭐ 标准测试流程模式（2-3步结构）：
正向测试：
  步骤1【配置下发】: 配置功能 + 1-3个display验证
  步骤2【功能验证】: 发送流量 + 3-8个display验证 + 流量验证
  步骤3【边界测试】（可选）: 边界值、异常输入测试

负向测试：
  步骤1【配置下发】: 配置功能
  步骤2【功能验证】: 验证功能是否正确处理异常场景

⚠️ 重要：步骤标签必须包含【配置下发】【功能验证】，可选【边界测试】

【重要】测试步骤数量要求：
1. 每个测试用例包含2-3个步骤
   - 步骤1【配置下发】（配置功能 + 1-3个display验证）
   - 步骤2【功能验证】（3-8个display验证 + 流量验证）
   - 步骤3【边界测试】（可选，边界值、异常输入）

2. 步骤标签格式要求：
   - action字段：必须使用"步骤N【标签】: ..."格式
     - 正确："步骤1【配置下发】: 在DUT1上配置..."
     - 正确："步骤2【功能验证】: 发送流量..."
     - 错误："步骤1: 配置OSPF进程"
   - expected字段：必须使用"【步骤N验证】..."格式
     - 正确："【步骤1验证】在DUT1上查看..."
     - 正确："【步骤2验证】多维度验证：..."
     - 错误："配置成功，设备返回[OK]"

3. 【强制】多维度验证要求：
   - 每个测试用例必须包含：
     ✅ 表项验证（3-8个display命令）
     ✅ 流量验证（测试仪统计：RxRateFrames >= 100帧）
     ✅ 多维度检查（status、address、count、protocol等）


===============================================================================
ROUTE模块验证层次强制要求（BGP/OSPF/IS-IS等） ⭐⭐⭐
===============================================================================

对于路由协议模块（BGP/OSPF/IS-IS/路由策略等），步骤2的expected字段必须按照以下验证层次实施，不得跳过任何层次：

**第1层：配置验证**
  - 验证协议进程已启动
  - 验证基础配置正确

**第2层：协议状态验证**
  - 验证邻居/对等体状态（Established/Full/Up）
  - 命令：display bgp peer / display ospf peer / display isis peer

**第3层：路由验证（必须包含两部分）**
  - 协议路由验证：使用协议专属命令
    - 命令：display bgp routing-table / display ospf routing / display isis route ipv4
  - 路由验证：使用通用路由表命令
    - 命令：display ip routing-table（或display ipv6 routing-table）
  
**第4层：FIB验证（必须包含）**
  - 验证路由已下发到FIB
  - 命令：display fib（或display ipv6 fib）
  - ⚠️ 这是强制要求，不得省略！

**第5层：流量验证**
  - 发送L3业务流验证路由真正可用
  - 不要指明具体协议（ICMP/TCP/UDP），只说"L3业务流"
  - 期望帧数：>= 1000帧（不是100帧）

⚠️ 重要：以上5层验证层次必须完整实施，特别是第3层（包含协议路由验证和路由验证）和第4层（FIB验证）！

===============================================================================
4. 不需要的步骤（在teardown中统一清理）：
   - ❌ 配置删除
   - ❌ 配置恢复
   - ❌ 复杂组合操作

5. 【强制】功能覆盖检查清单：
   在生成测试用例前，必须检查以下项目是否都被覆盖：
   ✅ 自动聚合功能（summary automatic）
   ✅ 手动聚合基本功能（aggregate命令）
   ✅ IPv4单播地址族测试
   ✅ IPv4组播地址族测试（如果有）
   ✅ IPv6单播地址族测试
   ✅ IPv6组播地址族测试（如果有）
   ✅ BGP-VPN实例测试（如果有）
   ✅ detail-suppressed参数测试
   ✅ suppress-policy参数测试
   ✅ attribute-policy参数测试（如果有）
   ✅ origin-policy参数测试（如果有）
   ✅ as-set参数测试
   ✅ 边界值测试（参数最小值、最大值）
   ✅ Null0路由测试
   ✅ 配置冲突/错误场景测试
   ✅ 自动聚合vs手动聚合优先级测试

   如果上述任何一项未被覆盖，必须为该项生成独立的测试用例！生成

# 🔥 方案A: Few-shot示例已由enhanced从few_shot_library/提供
# 🔥 下方的硬编码示例已被注释，避免Prompt过长
# 🔥 Few-shot示例将根据enhanced的智能分类结果动态加载
# ===============================================================================
# 📚 测试用例示例（Few-Shot Learning）
# ===============================================================================
# 
# 请参考以下优秀示例，模仿其结构和风格：
# 
# 【示例1：路由协议 - BGP基本功能+流量验证】（完整的模块级结构，test_background在模块级）
# {{
#   "module_name": "配置BGP路由聚合",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "双归互联组网",
#       "topo_file": "default.topo",
#       "devices": ["DUT1 (H3C Switch)", "DUT2 (H3C Switch)", "Tester1"]
#     }},
#     "interface_connectivity": [
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "10.1.1.1/24",
#         "peer_device": "DUT2",
#         "peer_interface": "GigabitEthernet1/0/2",
#         "peer_ip": "10.1.2.2/24"
#       }},
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/2",
#         "ip": "10.1.2.1/24",
#         "peer_device": "Tester1",
#         "peer_interface": "Port1",
#         "peer_ip": "10.1.1.2/24"
#       }}
#     ],
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "port_type": "L23流量接口",
#           "connection": {{
#             "target_device": "DUT1",
#             "target_interface": "G1/0/2"
#           }},
#           "note": "⚠️ 测试仪只用于L23流量验证，不用于BGP协议仿真"
#         }}
#       ],
#       "traffic_only": true
#     }},
#     "base_config": {{
#       "bgp_process": "DUT1: BGP进程100, AS 100; DUT2: BGP进程100, AS 100",
#       "bgp_neighbor": "DUT1与DUT2建立IBGP邻居（通过loopback接口），状态Established",
#       "route_advertisement": "DUT2通过BGP发布路由10.10.1.0/24和10.10.2.0/24"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_BGP_BASIC_001",
#       "description": "验证BGP邻居建立、路由学习与业务连通性（BGP协议使用H3C设备对仿，测试仪只用于流量验证）",
#       "from_input": "功能描述：配置BGP路由聚合后，通过import-route引入IGP路由并进行聚合验证",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在DUT1上配置BGP进程并与DUT2建立邻居。命令：system-view -> bgp 100 -> peer 10.1.2.2 as-number 100 -> quit",
#           "expected": "【步骤1验证】在DUT1上查看BGP邻居。命令：display bgp peer，输出显示与DUT2(10.1.2.2)建立IBGP邻居关系，状态为Established；在DUT1上查看BGP路由表。命令：display bgp routing-table，输出显示学到2条路由：10.10.1.0/24和10.10.2.0/24"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 路由发布】DUT2通过BGP发布测试路由10.10.1.0/24；【2.2 路由聚合】DUT2配置BGP聚合路由10.10.0.0/16；【2.3 下一跳本地】配置next-hop-local",
#           "expected": "【步骤2验证】：⭐【2.1验证】在DUT1上查看BGP路由表。命令：display bgp routing-table，输出显示学到10.10.1.0/24路由，下一跳为10.1.2.2；【2.2验证】在DUT1上查看BGP路由表，输出显示聚合路由10.10.0.0/16，标志为聚合路由；【2.3验证】在DUT1上查看BGP路由明细，输出显示下一跳为10.1.2.1（本地）"
#         }},
#         {{
#           "action": "步骤3【流量验证】: ⭐从测试仪Port1发送ICMP流量验证BGP路由可达性（DUT1与DUT2之间使用H3C设备对仿BGP协议）",
#           "expected": "【步骤3验证】⭐从测试仪Port1发送1000个ICMP请求包到10.10.1.1（DUT2发布的BGP路由），期望接收1000个响应包，丢包率<1%，平均延迟<5ms；在DUT1上查看接口统计。命令：display interface gigabitethernet 1/0/1，输出显示G1/0/1接口收到1000个包，发送1000个包，无错误包"
#         }},
#         {{
#           "action": "步骤4【配置删除】: 在DUT1上删除BGP邻居配置。命令：system-view -> bgp 100 -> undo peer 10.1.2.2",
#           "expected": "【步骤4验证】在DUT1上查看BGP邻居。命令：display bgp peer，输出显示与DUT2的BGP邻居已断开，状态为Idle；在DUT1上查看BGP路由表。命令：display bgp routing-table，输出显示不再包含10.10.1.0/24和10.10.2.0/24路由"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 BGP进程重启】在DUT1上重启BGP进程。命令：reset bgp all -> Y；【5.2 接口震荡】在DUT1上shutdown接口G1/0/1。命令：system-view -> interface gigabitethernet 1/0/1 -> shutdown -> 等待10秒 -> undo shutdown",
#           "expected": "【步骤5验证】：【5.1验证】等待BGP进程重启后，从测试仪Port1发送流量到10.10.1.0/24，期望流量恢复正常，丢包率<1%；【5.2验证】shutdown期间从测试仪Port1发送流量，期望100%丢包，undo shutdown后流量恢复，丢包率<1%"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display bgp peer",
#           "display bgp routing-table",
#           "display bgp network"
#         ],
#         "data_plane": [
#           "从测试仪Port1发送ICMP流量到10.10.1.0/24验证BGP路由可达性",
#           "流量统计：丢包率<1%，延迟<5ms"
#         ],
#         "key_points": [
#           "BGP邻居状态为Established（使用H3C设备对仿）",
#           "路由表包含BGP学习路由",
#           "测试仪流量验证转发正常，丢包率<1%"
#         ]
#       }}
#     }}
#   ]
# }}
# 
# 【示例2：二层转发 - MAC地址学习验证型】（MAC，6步）
# {{
#   "module_name": "MAC地址学习",
#   "test_background": {{
#     "topology": {{
#       "type": "线性组网",
#       "topo_file": "default.topo",
#       "devices": ["DUT (H3C Switch)", "Tester1"]
#     }},
#     "interface_connectivity": [
#       {{
#         "device": "DUT",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "N/A",
#         "peer_device": "Tester1",
#         "peer_interface": "Port1",
#         "peer_ip": "N/A"
#       }}
#     ],
#     "base_config": {{
#       "mac_learning": "DUT: MAC地址学习使能（缺省模式）",
#       "vlan_status": "VLAN 10已创建并允许通过"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC001",
#       "description": "缺省模式下报文出接口学习MAC地址验证",
#       "steps": [
#         {{
#           "action": "步骤1: 在DUT上清空MAC地址表。命令：undo mac-address all",
#           "expected": "执行display mac-address命令，确认输出为空或无动态表项"
#         }},
#         {{
#           "action": "步骤2: 配置测试仪Port 1发送单播以太网报文：源MAC为1111-1111-1111，目的MAC为2222-2222-2222，VLAN ID为10",
#           "expected": "测试仪显示流量发送正常，报文计数增加"
#         }},
#         {{
#           "action": "步骤3: 在DUT上查看MAC地址表。命令：display mac-address",
#           "expected": "输出中包含MAC地址: 1111-1111-1111，接口: GE1/0/1，类型: Dynamic，VLAN: 10"
#         }},
#         {{
#           "action": "步骤4: 检查测试仪Port 2是否收到报文",
#           "expected": "Port 2收到报文，流量计数增加，证明报文从出接口成功转发"
#         }},
#         {{
#           "action": "步骤5: 在DUT的GE1/0/2接口下配置shutdown",
#           "expected": "接口状态变为DOWN"
#         }},
#         {{
#           "action": "步骤6: 清空MAC地址表。命令：undo mac-address all",
#           "expected": "执行display mac-address命令，确认MAC地址表已清空"
#         }}
#       ]
#     }}
#   ]
# }}
# 
# 【示例3：IP服务 - NAT源地址转换+测试仪验证】（5步结构）
# {{
#   "module_name": "配置NAT源地址转换",
#   "test_background": {{
#     "topology": {{
#       "type": "线性组网+测试仪",
#       "devices": ["DUT1 (H3C Router)", "Tester1"]
#     }},
#     "interface_connectivity": [
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "192.168.1.1/24",
#         "peer_device": "Tester1",
#         "peer_interface": "Port1",
#         "peer_ip": "192.168.1.100/24"
#       }},
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/2",
#         "ip": "200.1.1.1/24",
#         "peer_device": "Tester1",
#         "peer_interface": "Port2",
#         "peer_ip": "200.1.1.2/24"
#       }}
#     ],
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "role": "内网端口",
#           "port_type": "L23流量接口"
#         }},
#         {{
#           "port_id": "Port2",
#           "role": "外网端口",
#           "port_type": "L23流量接口"
#         }}
#       ]
#     }},
#     "base_config": {{
#       "nat_config": "DUT1: 内网接口G1/0/1(IP 192.168.1.1/24)，外网接口G1/0/2(IP 200.1.1.1/24)；NAT地址池200.1.1.10-200.1.1.20"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_NAT_SOURCE_001",
#       "description": "验证NAT源地址转换（Easy IP）功能，通过抓包验证地址转换",
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在DUT1上配置NAT地址转换。命令：system-view -> nat address-group 1 -> 200.1.1.10 200.1.1.20 -> quit -> interface gigabitethernet 1/0/1 -> nat outbound 2000 address-group 1",
#           "expected": "【步骤1验证】在DUT1上查看NAT配置。命令：display nat configuration，输出显示NAT地址组1包含200.1.1.10-200.1.1.20，接口G1/0/1已应用NAT outbound规则"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 单地址转换】从Port1发送单个内网IP的流量；【2.2 并发连接】从Port1并发发送多个TCP连接；【2.3 地址池耗尽】发送超过地址池大小的连接",
#           "expected": "【步骤2验证】：⭐【2.1验证】从Port1发送100个TCP包（源IP 192.168.1.100），在Port2启动抓包，期望抓包显示源IP已转换为200.1.1.10（NAT地址池），源端口被PAT转换；【2.2验证】从Port1并发发送10个TCP连接（不同源端口），在Port2抓包显示所有连接的源IP都转换为200.1.1.10，但源端口不同；【2.3验证】当并发连接超过地址池大小时，在DUT1上查看NAT会话表。命令：display nat session，输出显示NAT会话已达到上限"
#         }},
#         {{
#           "action": "步骤3【配置删除】: 在DUT1上删除NAT配置。命令：system-view -> interface gigabitethernet 1/0/1 -> undo nat outbound",
#           "expected": "【步骤3验证】从Port1发送流量，在Port2抓包显示源IP未转换，仍为192.168.1.100；在DUT1上查看NAT会话表。命令：display nat session，输出显示无NAT会话"
#         }},
#         {{
#           "action": "步骤4【配置恢复】: 在DUT1上恢复NAT配置。命令：system-view -> interface gigabitethernet 1/0/1 -> nat outbound 2000 address-group 1",
#           "expected": "【步骤4验证】从Port1发送流量，在Port2抓包显示源IP已转换为200.1.1.10；在DUT1上查看NAT会话表，输出显示存在NAT会话"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 清除NAT会话】在DUT1上清除NAT会话表。命令：reset nat session all；【5.2 接口震荡】在DUT1上shutdown接口G1/0/1。命令：system-view -> interface gigabitethernet 1/0/1 -> shutdown -> 等待5秒 -> undo shutdown",
#           "expected": "【步骤5验证】：【5.1验证】在DUT1上查看NAT会话表。命令：display nat session，输出显示会话表已清空；【5.2验证】shutdown期间从Port1发送流量，在Port2无抓包，undo shutdown后流量正常，抓包显示NAT转换生效"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display nat configuration",
#           "display nat session",
#           "display nat statistics"
#         ],
#         "data_plane": [
#           "从Port1发送TCP流量，在Port2抓包验证源IP转换",
#           "验证PAT端口转换",
#           "验证地址池耗尽处理"
#         ],
#         "key_points": [
#           "NAT会话表正确记录转换关系",
#           "抓包验证源IP/端口已转换",
#           "地址池耗尽时正确处理"
#         ]
#       }}
#     }}
#   ]
# }}
# 
# 【示例4：IP服务 - DHCP地址分配+测试仪验证】（5步结构）
# {{
#   "module_name": "配置DHCP Server地址分配",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "线性组网+测试仪",
#       "devices": ["DUT1", "Tester1"]
#     }},
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "port_type": "L23流量接口",
#           "connection": {{
#             "target_device": "DUT1",
#             "target_interface": "G1/0/1"
#           }}
#         }}
#       ],
#       "protocol_emulation": {{
#         "dhcp_clients": [
#           {{
#             "port": "Port1",
#             "client_mac": "00:11:22:33:44:55",
#             "requested_ip": "192.168.1.100"
#           }}
#         ]
#       }}
#     }},
#     "base_config": {{
#       "dhcp_config": "DUT1: 接口G1/0/1(IP 192.168.1.1/24)；DHCP地址池192.168.1.100-192.168.1.200，租期86400秒"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_DHCP_ADDRESS_001",
#       "description": "验证DHCP Server地址分配功能，通过协议仿真验证DHCP交互",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在DUT1上配置DHCP Server。命令：system-view -> dhcp enable -> dhcp server ip-pool 1 -> network 192.168.1.0 mask 255.255.255.0 -> address range 192.168.1.100 192.168.1.200 -> gateway-list 192.168.1.1 -> quit -> interface gigabitethernet 1/0/1 -> dhcp select server",
#           "expected": "【步骤1验证】在DUT1上查看DHCP Server配置。命令：display dhcp server pool，输出显示地址池1包含192.168.1.100-192.168.1.200，网关192.168.1.1；在DUT1上查看DHCP Server状态。命令：display dhcp server status，输出显示DHCP Server已启用"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 DHCP地址分配】启动DHCP Client(MAC 00:11:22:33:44:55)，请求IP地址；【2.2 租期验证】检查分配的租期；【2.3 多Client分配】启动10个DHCP Client",
#           "expected": "【步骤2验证】：⭐【2.1验证】从Port1抓包验证DHCP交互，期望抓包显示完整DISCOVER->OFFER->REQUEST->ACK交互，分配IP 192.168.1.100，租期86400秒；在DUT1上查看DHCP地址分配表。命令：display dhcp server ip-in-use，输出显示IP 192.168.1.100已分配给MAC 00:11:22:33:44:55；【2.2验证】在DUT1上查看DHCP地址分配表详细信息，输出显示租期剩余时间86399秒；【2.3验证】启动10个DHCP Client后，在DUT1上查看DHCP地址分配表，输出显示10个IP地址已分配"
#         }},
#         {{
#           "action": "步骤3【配置删除】: 在DUT1上删除DHCP Server配置。命令：system-view -> interface gigabitethernet 1/0/1 -> undo dhcp select server",
#           "expected": "【步骤3验证】从Port1启动DHCP Client，无任何响应；在DUT1上查看DHCP地址分配表。命令：display dhcp server ip-in-use，输出显示无分配记录"
#         }},
#         {{
#           "action": "步骤4【配置恢复】: 在DUT1上恢复DHCP Server配置。命令：system-view -> interface gigabitethernet 1/0/1 -> dhcp select server",
#           "expected": "【步骤4验证】从Port1启动DHCP Client，成功获取IP地址；在DUT1上查看DHCP地址分配表，输出显示IP地址已分配"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 清除DHCP分配】在DUT1上清除DHCP地址分配表。命令：reset dhcp server ip-in-use all；【5.2 接口震荡】在DUT1上shutdown接口G1/0/1",
#           "expected": "【步骤5验证】：【5.1验证】在DUT1上查看DHCP地址分配表。命令：display dhcp server ip-in-use，输出显示分配表已清空；【5.2验证】shutdown期间DHCP Client无法续租，undo shutdown后Client重新发送DHCP REQUEST，成功续租"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display dhcp server pool",
#           "display dhcp server ip-in-use",
#           "display dhcp server status"
#         ],
#         "data_plane": [
#           "抓包验证完整DHCP 4步交互",
#           "验证分配的IP地址和租期",
#           "验证多个Client并发分配"
#         ],
#         "key_points": [
#           "DHCP 4步交互完整（DISCOVER-OFFER-REQUEST-ACK）",
#           "地址池分配正确",
#           "租期时间符合配置"
#         ]
#       }}
#     }}
#   ]
# }}
# 
# 【示例5：负向测试 - 异常输入验证型】（IS-IS，3步）
# {{
#   "module_name": "配置IS-IS路由优先级",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "线性组网",
#       "devices": ["DUT1", "DUT2"]
#     }},
#     "interface_connectivity": [
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "10.1.1.1/24",
#         "peer_device": "DUT2",
#         "peer_interface": "GigabitEthernet1/0/2",
#         "peer_ip": "10.1.1.2/24"
#       }}
#     ],
#     "base_config": {{
#       "isis_process": "DUT1/DUT2: IS-IS进程100，NET 49.0001.0000.0000.0001.00/49.0001.0000.0000.0002.00",
#       "isis_neighbor": "DUT1与DUT2建立IS-IS邻居，状态为Up",
#       "route_advertisement": "DUT2发布路由2.2.2.2/32"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC010",
#       "description": "验证IS-IS优先级无效值0的输入处理（负向测试）",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1: 记录当前路由优先级。命令：display ip routing-table 2.2.2.2 32 verbose",
#           "expected": "输出中包含Preference: 15（当前缺省值）"
#         }},
#         {{
#           "action": "步骤2: 在DUT1上尝试配置IS-IS优先级为0（无效值，有效范围1-255）。命令：system-view -> isis 100 -> address-family ipv4 -> preference 0",
#           "expected": "配置失败，设备返回错误提示，例如\"Error: Preference value out of range\"或\"参数错误\"等"
#         }},
#         {{
#           "action": "步骤3: 在DUT1上验证路由优先级未改变。命令：display ip routing-table 2.2.2.2 32 verbose",
#           "expected": "输出中包含Preference: 15（无效配置未生效，保持原值）"
#         }}
#       ]
#     }}
#   ]
# }}
# 
# 【示例6：路由协议 - OSPF区域验证+流量验证】（5步结构）
# {{
#   "module_name": "配置OSPF多区域",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "三角组网",
#       "topo_file": "default.topo",
#       "devices": ["DUT1", "DUT2", "Tester1"]
#     }},
#     "interface_connectivity": [
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "10.1.1.1/24",
#         "peer_device": "Tester1",
#         "peer_interface": "Port1",
#         "peer_ip": "10.1.1.2/24"
#       }},
#       {{
#         "device": "DUT1",
#         "interface": "GigabitEthernet1/0/2",
#         "ip": "10.2.1.1/24",
#         "peer_device": "DUT2",
#         "peer_interface": "GigabitEthernet1/0/2",
#         "peer_ip": "10.2.1.2/24"
#       }},
#       {{
#         "device": "DUT2",
#         "interface": "GigabitEthernet1/0/1",
#         "ip": "10.3.1.1/24",
#         "peer_device": "Tester1",
#         "peer_interface": "Port2",
#         "peer_ip": "10.3.1.2/24"
#       }}
#     ],
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "port_type": "L23流量接口",
#           "connection": {{
#             "target_device": "DUT1",
#             "target_interface": "G1/0/1"
#           }},
#           "note": "⚠️ 测试仪只用于L23流量验证，不用于OSPF协议仿真"
#         }},
#         {{
#           "port_id": "Port2",
#           "port_type": "L23流量接口",
#           "connection": {{
#             "target_device": "DUT2",
#             "target_interface": "G1/0/1"
#           }}
#         }}
#       ],
#       "traffic_only": true
#     }},
#     "base_config": {{
#       "ospf_process": "DUT1/DUT2: OSPF进程1, Router ID 1.1.1.1/2.2.2.2",
#       "ospf_area": "Area 0(骨干区域): DUT1-DUT2连接; Area 1(普通区域): DUT1-Tester1连接",
#       "ospf_neighbor": "DUT1与DUT2建立OSPF邻居（Area 0），状态为Full"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_OSPF_AREA_001",
#       "description": "验证OSPF区域隔离和流量转发（OSPF协议使用H3C设备对仿，测试仪只用于流量验证）",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在DUT1上配置OSPF多区域。命令：system-view -> ospf 1 router-id 1.1.1.1 -> area 0 -> network 10.2.1.0 0.0.0.255 -> area 1 -> network 10.1.1.0 0.0.0.255",
#           "expected": "【步骤1验证】在DUT1上查看OSPF区域。命令：display ospf 1 area，输出显示包含Area 0(Backbone)和Area 1(Normal)；在DUT1上查看OSPF邻居。命令：display ospf 1 peer，输出显示与DUT2建立OSPF邻居关系，状态为Full"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 区域间路由测试】从测试仪Port1发送流量到Area 0（通过DUT2）；【2.2 跨区域流量】从Port1发送流量到Port2；【2.3 Stub区域配置】将Area 1配置为Stub区域",
#           "expected": "【步骤2验证】：⭐【2.1验证】从测试仪Port1发送1000个ICMP包到10.3.1.0/24（DUT2在Area 0发布的路由），期望接收1000个响应包，丢包率<1%；【2.2验证】从Port1发送ICMP流量到Port2，期望流量正常转发，跨区域路由可达；【2.3验证】在DUT1上查看OSPF区域配置。命令：display ospf 1 area 1 verbose，输出显示Area 1为Stub区域"
#         }},
#         {{
#           "action": "步骤3【配置删除】: 在DUT1上删除Area 1配置。命令：system-view -> ospf 1 -> no area 1",
#           "expected": "【步骤3验证】在DUT1上查看OSPF区域。命令：display ospf 1 area，输出显示只包含Area 0；从Port1发送流量到10.3.1.0/24，期望100%丢包"
#         }},
#         {{
#           "action": "步骤4【配置恢复】: 在DUT1上恢复Area 1配置。命令：system-view -> ospf 1 -> area 1 -> network 10.1.1.0 0.0.0.255",
#           "expected": "【步骤4验证】在DUT1上查看OSPF区域。命令：display ospf 1 area，输出显示包含Area 0和Area 1；从Port1发送流量到10.3.1.0/24，期望丢包率<1%"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 OSPF重启】在DUT1上重启OSPF进程。命令：reset ospf 1 process -> Y；【5.2 虚连接配置】配置OSPF虚连接穿越Area 1",
#           "expected": "【步骤5验证】：【5.1验证】等待OSPF进程重启后，从测试仪Port1发送流量，期望流量恢复正常；【5.2验证】在DUT1上查看OSPF虚连接。命令：display ospf 1 vlink，输出显示虚连接建立成功，状态为Full"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display ospf 1 area",
#           "display ospf 1 peer",
#           "display ospf 1 routing"
#         ],
#         "data_plane": [
#           "从测试仪Port1发送ICMP流量验证跨区域路由可达性",
#           "流量丢包率<1%",
#           "验证区域隔离功能"
#         ],
#         "key_points": [
#           "OSPF多区域配置正确（使用H3C设备对仿OSPF协议）",
#           "跨区域流量转发正常",
#           "测试仪流量验证转发正常，丢包率<1%"
#         ]
#       }}
#     }}
#   ]
# }}
# 
# **【其他模块类似场景】**：
# - OSPF: default-information originate [always] - always是可选参数
# - BGP: peer x.x.x.x as-number 100 [route-policy xxx] - route-policy是可选参数
# - ACL: rule 10 permit [logging] [counting] - logging和counting是可选参数
# - 接口: ip address x.x.x.x [mask] - mask可能有默认值
# 
# 【关键要点】：
# ✓ Expected必须以"输出中包含"或"输出中不包含"开头
# ✓ 字段名格式必须为"字段名: 值"（冒号+空格），例如"Type: Dynamic"、"Preference: 15"
# ✓ action必须包含具体命令或详细操作描述，格式为"步骤X: 描述。命令：xxx"
# ✓ 步骤编号必须清晰（步骤1:、步骤2:）
# ✓ 正向测试遵循"查看初始状态→配置→验证→恢复"的流程
# ✓ 负向测试遵循"记录状态→异常操作→验证未改变"的流程
# ✓ 步骤数合理：正向测试3-7步，负向测试3-4步
# ✓ **默认参数处理**：当命令包含默认/可选参数时（如 default-route-advertise level-2），配置显示可能省略这些参数，Expected字段应明确说明"不检查默认参数xxx"。此模式适用于所有模块（OSPF、BGP、RIP、ACL、QoS等）
# 
# 请严格按照上述示例的模式和风格生成测试用例！
# 
# **【其他模块类似场景】**：
# - OSPF: default-information originate [always] - always是可选参数
# - BGP: peer x.x.x.x as-number 100 [route-policy xxx] - route-policy是可选参数
# - ACL: rule 10 permit [logging] [counting] - logging和counting是可选参数
# - 接口: ip address x.x.x.x [mask] - mask可能有默认值
# 
# 【关键要点】：
# ✓ Expected必须以"输出中包含"或"输出中不包含"开头
# ✓ 字段名格式必须为"字段名: 值"（冒号+空格），例如"Type: Dynamic"、"Preference: 15"
# ✓ action必须包含具体命令或详细操作描述，格式为"步骤X: 描述。命令：xxx"
# ✓ 步骤编号必须清晰（步骤1:、步骤2:）
# ✓ 正向测试遵循"查看初始状态→配置→验证→恢复"的流程
# ✓ 负向测试遵循"记录状态→异常操作→验证未改变"的流程
# ✓ 步骤数合理：正向测试3-7步，负向测试3-4步
# ✓ **默认参数处理**：当命令包含默认/可选参数时（如 default-route-advertise level-2），配置显示可能省略这些参数，Expected字段应明确说明"不检查默认参数xxx"。此模式适用于所有模块（OSPF、BGP、RIP、ACL、QoS等）
# 
# 请严格按照上述示例的模式和风格生成测试用例！
# 
# 【示例7：二层协议 - ARP地址解析+测试仪验证】（5步结构）
# {{
#   "module_name": "配置ARP地址学习",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "线性组网+测试仪",
#       "devices": ["DUT1", "Tester1"]
#     }},
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "port_type": "L23流量接口",
#           "connection": {{
#             "target_device": "DUT1",
#             "target_interface": "G1/0/1"
#           }}
#         }}
#       ]
#     }},
#     "base_config": {{
#       "arp_config": "DUT1: 接口G1/0/1(IP 10.1.1.1/24)；ARP表项老化时间300秒"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_ARP_LEARNING_001",
#       "description": "验证ARP地址学习和动态表项管理（包含测试仪验证）",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在DUT1上配置接口IP地址。命令：system-view -> interface gigabitethernet 1/0/1 -> ip address 10.1.1.1 24",
#           "expected": "【步骤1验证】在DUT1上查看接口状态。命令：display interface，输出显示G1/0/1接口状态为UP，IP地址为10.1.1.1/24；在DUT1上查看ARP表。命令：display arp，输出显示ARP表为空"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 ARP学习】从Port1发送ARP请求报文；【2.2 静态ARP】在DUT1上配置静态ARP表项；【2.3 ARP老化】验证ARP表项老化",
#           "expected": "【步骤2验证】：⭐【2.1验证】从Port1发送ARP请求报文（源IP 10.1.1.100，源MAC 00:11:22:33:44:55），在DUT1上查看ARP表。命令：display arp，输出显示包含10.1.1.100 -> 00:11:22:33:44:55的动态ARP表项；【2.2验证】在DUT1上配置静态ARP。命令：arp static 10.1.1.101 00:11:22:33:44:66，查看ARP表，输出显示包含10.1.1.101的静态ARP表项；【2.3验证】等待300秒后查看ARP表，输出显示动态ARP表项已老化，静态ARP表项仍存在"
#         }},
#         {{
#           "action": "步骤3【配置删除】: 在DUT1上删除静态ARP表项。命令：undo arp 10.1.1.101",
#           "expected": "【步骤3验证】在DUT1上查看ARP表。命令：display arp，输出显示不包含10.1.1.101的ARP表项"
#         }},
#         {{
#           "action": "步骤4【配置恢复】: 在DUT1上恢复静态ARP表项。命令：arp static 10.1.1.101 00:11:22:33:44:66",
#           "expected": "【步骤4验证】在DUT1上查看ARP表。命令：display arp，输出显示包含10.1.1.101的静态ARP表项"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 清除ARP表】在DUT1上清除所有动态ARP表项。命令：reset arp；【5.2 ARP冲突测试】从Port1发送ARP冲突报文",
#           "expected": "【步骤5验证】：【5.1验证】在DUT1上查看ARP表。命令：display arp，输出显示只包含静态ARP表项，动态ARP表项已清空；【5.2验证】从Port1发送ARP冲突报文，在DUT1上查看日志，输出显示检测到ARP冲突"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display arp",
#           "display arp statistics"
#         ],
#         "data_plane": [
#           "从Port1发送ARP报文验证ARP学习",
#           "验证ARP表项正确建立"
#         ],
#         "key_points": [
#           "ARP表项正确学习",
#           "静态ARP优先级高于动态ARP",
#           "ARP表项按老化时间过期"
#         ]
#       }}
#     }}
#   ]
# }}
# 
# 【示例8：性能测试 - RFC2544吞吐量测试+测试仪验证】（5步结构）
# {{
#   "module_name": "RFC2544吞吐量测试",
#   "test_background": {{
#     // ⚠️ test_background在模块级定义，所有测试用例共享，不要在每个test_case中重复！
#     "topology": {{
#       "type": "线性组网+测试仪",
#       "devices": ["DUT1", "Tester1"]
#     }},
#     "tester_config": {{
#       "tester_type": "Spirent TestCenter",
#       "tester_ports": [
#         {{
#           "port_id": "Port1",
#           "port_type": "L23流量接口"
#         }},
#         {{
#           "port_id": "Port2",
#           "port_type": "L23流量接口"
#         }}
#       ]
#     }},
#     "base_config": {{
#       "basic_config": "DUT1: 接口G1/0/1和G1/0/2已配置IP地址并使能"
#     }}
#   }},
#   "test_cases": [
#     {{
#       "id": "TC_PERF_RFC2544_001",
#       "description": "验证设备RFC2544吞吐量性能（包含测试仪验证）",
#       // ⚠️ 注意：单个测试用例中不要包含test_background！test_background在模块级已定义
#       "steps": [
#         {{
#           "action": "步骤1【功能下发】: 在测试仪上配置RFC2544吞吐量测试。帧大小：64-1518字节；测试时长：60秒",
#           "expected": "【步骤1验证】测试仪配置完成，显示RFC2544测试参数：帧大小64-1518字节，测试时长60秒"
#         }},
#         {{
#           "action": "步骤2【参数遍历】: 【2.1 64字节吞吐量】测试64字节帧的吞吐量；【2.2 1518字节吞吐量】测试1518字节帧的吞吐量；【2.3 混合帧长】测试多种帧长混合的吞吐量",
#           "expected": "【步骤2验证】：⭐【2.1验证】64字节帧吞吐量测试结果：≥95%线速，丢包率<0.1%；【2.2验证】1518字节帧吞吐量测试结果：≥99%线速，丢包率<0.1%；【2.3验证】混合帧长吞吐量测试结果：≥95%线速，丢包率<0.5%"
#         }},
#         {{
#           "action": "步骤3【配置删除】: 停止RFC2544测试",
#           "expected": "【步骤3验证】测试仪显示测试已停止，结果已保存"
#         }},
#         {{
#           "action": "步骤4【配置恢复】: 重新启动RFC2544测试",
#           "expected": "【步骤4验证】测试仪显示测试正在运行，实时显示吞吐量数据"
#         }},
#         {{
#           "action": "步骤5【组合操作】: 【5.1 延迟测试】在吞吐量90%负载下测试延迟；【5.2 丢包率测试】在不同负载下测试丢包率曲线",
#           "expected": "【步骤5验证】：【5.1验证】延迟测试结果：64字节帧延迟<10μs，1518字节帧延迟<50μs；【5.2验证】丢包率测试结果：负载<95%时丢包率<0.1%，负载>98%时丢包率逐渐增加"
#         }}
#       ],
#       "verification_dimensions": {{
#         "control_plane": [
#           "display interface",
#           "display device"
#         ],
#         "data_plane": [
#           "RFC2544吞吐量测试",
#           "延迟测试",
#           "丢包率测试"
#         ],
#         "key_points": [
#           "吞吐量≥95%线速",
#           "延迟<10μs（64字节帧）",
#           "丢包率<0.1%（95%负载）"
#         ]
#       }}
#     }}
#   ]
# }}

===============================================================================
⚠️⚠️⚠️ 测试用例结构要求：灵活、完整、符合网络测试特点 ⚠️⚠️⚠️
===============================================================================

【核心原则】根据测试目的和功能复杂度，灵活设计测试步骤，确保功能验证的完整性

===============================================================================
⚠️⚠️⚠️ 测试用例去重要求（强制） ⚠️⚠️⚠️
===============================================================================

【强制】生成测试用例后，必须进行去重检查：

1. 去重维度：
   - 测试目的（description）不能重复
   - 核心配置步骤不能完全相同
   - 验证点不能完全相同

2. 去重规则：
   - 如果两个测试用例的description相似度 > 80%，只保留一个
   - 如果两个测试用例的核心配置命令相同，只保留一个
   - 如果两个测试用例的验证点完全相同，只保留一个

3. 去重策略：
   - 优先保留覆盖更多功能的测试用例
   - 优先保留包含流量验证的测试用例
   - 优先保留验证点更详细的测试用例

4. 示例：
   ❌ 错误：生成两个测试用例
      - TC_001: 验证route-policy参数修改Local_Pref
      - TC_002: 验证route-policy参数修改Local_Pref（重复！）

   ✅ 正确：只生成一个测试用例
      - TC_001: 验证route-policy参数修改Local_Pref

===============================================================================
⚠️⚠️⚠️ 多维度验证要求（强制） ⚠️⚠️⚠️
===============================================================================

【强制】每个测试用例必须包含：

1. 步骤1【配置下发】验证：
   - 1-3个display命令验证配置已生效
   - 示例：display nat instance, display nat server, display interface brief

2. 步骤2【功能验证】验证：
   - 【表项验证】3-8个display命令
     - 必须包含：status、address、count、protocol等多维度检查
     - 示例：display nat session verbose（检查Global IP、Inside IP、Protocol、State）

   - 【流量验证】双端口统计（Port1发包 + Port2收包）
     - 必须包含：Port1发包统计（TxRateFrames） + Port2收包统计（RxRateFrames）
     - 示例：测试仪Port1发包1000帧 → DUT1 → DUT2 → 测试仪Port2收包1000帧

3. 步骤3【边界测试】验证（可选）：
   - 表项验证：display count，期望<= 限制值
   - 流量验证：测试仪统计，期望正常或被拒绝

【验证点示例】：
【步骤2验证】多维度验证：
【表项验证】（3-8个display命令）：
  1. display nat session verbose
     期望：存在NAT会话
     期望：Global IP/port: xxx
     期望：Inside IP/port: xxx
     期望：Protocol: TCP
     期望：会话状态: established

  2. display nat server
     期望：显示配置的映射条目

  3. display ip routing-table
     期望：存在路由到xxx

  4. display interface brief
     期望：接口状态为UP
     期望：有流量统计

【流量验证】：
  5. 测试仪Port1发包统计（TxRateFrames）
     期望：发送 >= N帧（N为具体数值）
     源IP: xxx, 目的IP: xxx

  6. 测试仪Port2收包统计（RxRateFrames）
     期望：收到 >= N帧
     期望：双向流量正常转发，丢包率 < 1%

【标准组网模式】：
  TM Port1 --- DUT1 --- DUT2 --- TM Port2
  流量流向：Port1发包 → DUT1 → DUT2 → Port2收包

【流量验证格式要求】：
  X. 测试仪Port1发包统计（TxRateFrames）
     期望：发送 >= N帧（N为具体数值）
     源IP: xxx, 目的IP: xxx
     协议: ICMP/TCP/UDP

  Y. 测试仪Port2收包统计（RxRateFrames）
     期望：收到 >= N帧
     期望：双向流量正常转发，丢包率 < 1%

禁止使用模糊描述：
  ❌ "期望：流量被转发"（太模糊）
  ❌ "期望：可通过接口统计查看"（不可验证）
  ❌ "测试仪Port1统计（RxRateFrames）"（单端口模式，不符合组网）

必须使用具体数值和双端口模式：
  ✅ "测试仪Port1发包统计（TxRateFrames），期望：发送 >= 1000帧"
  ✅ "测试仪Port2收包统计（RxRateFrames），期望：收到 >= 1000帧"

===============================================================================

【必须包含的步骤】

步骤1【配置下发】:
  - 配置功能
  - 验证配置已生效（1-3个display命令）

  预期：【步骤1验证】
    - display命令1：期望结果1
    - display命令2：期望结果2
    - display命令3：期望结果3（如有）


步骤2【功能验证】:
  - 发送流量（TCP/UDP，使用测试仪）
  - 多个表项验证（3-8个display命令）
  - 流量统计验证（测试仪统计：RxRateFrames/TxRateFrames）
  - 多维度检查（status、address、count、protocol等）

  预期：【步骤2验证】
    【表项验证】（3-8个display命令）：
      1. display nat session verbose
         期望：存在NAT会话
         期望：Global IP/port: xxx
         期望：Inside IP/port: xxx
         期望：Protocol: TCP/UDP

      2. display nat server
         期望：显示配置的映射条目
         期望：Global IP: xxx, Global Port: xxx
         期望：Inside IP: xxx, Inside Port: xxx

      3. display ip routing-table
         期望：存在路由到xxx

      4. display interface brief
         期望：接口状态为UP
         期望：有流量统计（Input/Output packets > 0）

      （根据功能添加更多display命令验证）

    【流量验证】：
      X. 测试仪Port1发包统计（TxRateFrames）
         期望：发送 >= 100帧（或根据实际情况调整）
         源IP: xxx, 目的IP: xxx

      Y. 测试仪Port2收包统计（RxRateFrames）
         期望：收到 >= 100帧
         期望：双向流量正常转发，丢包率 < 1%


【可选步骤】（根据功能需要）

步骤3【边界/异常测试】（如果功能需要）:
  - 边界值测试
  - 异常输入测试
  - 负载测试
  - 会话限制测试

  预期：【步骤3验证】
    - 表项验证：display count，期望<= 限制值
    - 流量验证：测试仪统计，期望正常或被拒绝


【不需要的步骤】（在teardown中统一清理）：
- ❌ 配置删除
- ❌ 配置恢复
- ❌ 过于复杂的组合操作


【重要原则】：
✅ 多维度验证：表项验证（display） + 流量验证（测试仪） + 多维度检查
✅ 验证完整性：覆盖配置、功能、边界（根据需要）
✅ 不需要协议仿真：简单TCP/UDP流量即可验证功能
✅ 验证点明确：每个步骤列出3-8个具体的验证点
✅ 符合网络测试特点：基于人工脚本样例的最佳实践
❌ 不要为了步骤多而添加无意义的步骤
❌ 不要为了步骤少而牺牲功能验证的完整性


【步骤数建议】：
- 简单功能：2步（配置下发 + 功能验证）
- 中等复杂度：3步（配置下发 + 功能验证 + 边界测试）
- 复杂功能：3步（配置下发 + 功能验证（详细） + 边界测试）

===============================================================================
🎯 预期结果（expected）编写规范（{domain}领域）
===============================================================================

{verification_guidance}

===============================================================================
⚠️  重要提醒
===============================================================================

在编写expected字段时，请严格遵守上述规范：
1. 必须包含具体的验证命令（参考上面的推荐命令）
2. 必须明确期望的输出内容（包含/不包含哪些关键字）
3. 字段名称必须准确（如State: Up不是state: up）
4. 禁止使用抽象描述（"消失"、"存在"、"生效"等）
5. 参考常见错误示例，避免重复犯错

===============================================================================

===============================================================================
【v2.2准确验证命令指导】
===============================================================================
{v2_2_guidance}


"""

    # 🆕 方案A修复：在调用AI之前增强Prompt（2024-04-14）
    from main_testcase_enhanced import enhance_gen_test_case_prompt

    print(f"\n🔧 【方案A增强】正在增强Prompt...")
    try:
        prompt = enhance_gen_test_case_prompt(
            prompt,  # ← 传入Prompt（在调用AI之前）
            module,
            funDes
        )
        print(f"✅ Prompt增强完成")
    except Exception as e:
        print(f"⚠️  Prompt增强失败: {e}")
        print(f"   使用原始Prompt继续...")
        # 增强失败，使用原始prompt继续

    # 4. 调用chat_fun生成测试用例
    max_retries = 3
    attempt = 0
    chatResult = ""
    while attempt < max_retries:
        attempt += 1
        print(f"尝试第 {attempt} 次获取 chatResult...")
        chatResult = chat_fun(prompt)
        if chatResult != "":
            print(f"第 {attempt} 次成功获取到结果")
            break
        else:
            print(f"第 {attempt} 次结果为空")

    if chatResult == "":
        print("经过 3 次尝试，仍未获取到结果")

    # 6. 记录是否使用了优化
    if guidance_loaded:
        print(f"✅ 已使用test-verification-helper优化（domain={domain}）")
    if template_loaded:
        print(f"✅ 已使用base_config协议模板优化（protocol={primary_protocol}）")

    return chatResult


# 保留原有接口兼容性
def gen_testCase_legacy(module, funDes, deviceMap):
    """
    原版gen_testCase函数（未使用test-verification-helper）

    保留用于对比和回退
    """
    prompt = f"""作为一位有丰富网络知识和测试经验的新华三集团网络设备测试架构师，如下是{module}相关功能，请针对这个功能，严格按照下面过程描述，分步骤设计详细完备的测试用例，要求每个过程步骤都有至少一个用例覆盖。
要求：提供详细的基础组网、业务配置、测试动作、预期结果，相关描述要细致完备，能够覆盖功能描述中涉及的所有设备

功能描述：
{funDes}

{deviceMap}

测试点设计原则:
1. 主测设备为H3C的交换机设备，一个测试点可以有多个主测设备
2. 测试点中涉及的功能要尽量在H3C交换机设备上进行验证，设计组网时非必要不要使用Host或者Server等第三方的主机
3. 所有涉及抓包的操作都需要通过测试仪与设备互联的接口进行，在设备侧添加镜像配置，将报文镜像给测试仪
4. 【重要】全面覆盖功能点：必须为功能描述中的每个配置步骤、每个参数、每个限制条件生成测试用例
   - 为不同参数组合生成独立测试用例（不做参数遍历）
   - 为每个地址族视图生成测试用例（IPv4单播、IPv4组播、IPv6单播、IPv6组播、VPN实例）
   - 为每个命令参数组合生成测试用例（as-set、detail-suppressed、suppress-policy、attribute-policy、origin-policy等）
   - 为负向场景生成测试用例（配置冲突、参数错误、配置限制）
   - 目标：测试用例数量8-12个，需求覆盖率≥90%

5. 【强制】测试用例数量要求（2024-04-12分批优化）：

   **分批生成策略**：
   - 第1轮：生成6-8个测试用例（核心功能，高质量）
   - 第2轮：根据审计反馈补充5-6个测试用例
   - 第3轮：根据需要补充3-4个测试用例（完善覆盖）

   **当前轮次：第{round_num}轮**

   {get_round_requirements(round_num, max_cases)}

   ⚠️ 质量优先：专注生成高质量测试用例，而非追求数量
   ⚠️ 每个测试用例必须包含5个完整步骤
   ⚠️ expected字段必须详细（≥30字符），包含验证命令和预期输出

6. 其中某些描述你不懂，或者非相关模块强相关功能，你应该明确记录告诉我，不生成对应的测试点

【重要】每个测试用例必须包含详细的"前置条件"（测试背景），包括：
1. 组网拓扑：拓扑类型、设备列表、拓扑文件
2. 接口连接与IP地址规划：使用表格形式，包含设备、接口、IP地址、对端设备、对端接口、对端IP
3. 基础配置状态：协议进程配置（如IS-IS的NET、级别）、接口使能状态、路由发布状态、邻居/会话状态

前置条件编写要求：
- 必须明确具体的设备名、接口名、IP地址
- 必须说明协议的具体配置参数（如进程号、AS号、NET值等）
- 测试步骤中不要再重复这些基础配置，专注于测试操作本身

"""
    max_retries = 3
    attempt = 0
    chatResult = ""
    while attempt < max_retries:
        attempt += 1
        print(f"尝试第 {attempt} 次获取 chatResult...")
        chatResult = chat_fun(prompt)
        if chatResult != "":
            print(f"第 {attempt} 次成功获取到结果")
            break
        else:
            print(f"第 {attempt} 次结果为空")
    if chatResult == "":
        print("经过 3 次尝试，仍未获取到结果")

    return chatResult


