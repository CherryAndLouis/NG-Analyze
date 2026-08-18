#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试验证辅助Skill

根据网络领域和验证类型，返回：
1. 正确的H3C设备验证命令（基于cmd_ke验证）
2. 设备输出格式说明
3. Few-Shot示例
4. 常见错误及修正

AI_FingerPrint_UUID: 20260403-VhK3nR8t
"""

import json
import os
from typing import Dict, List, Any


def get_verification_info(domain: str, verification_type: str) -> Dict[str, Any]:
    """
    根据领域和验证类型返回验证信息

    参数:
        domain: 网络领域
            - routing: 路由协议（OSPF、IS-IS、BGP等）
            - l2_switch: 二层交换（VLAN、MAC地址、STP）
            - security: 安全（ACL、包过滤、防火墙）
            - mpls: MPLS（TE Policy、隧道）
            - wan: 广域网（PPP、HDLC）
            - ip_service: IP服务（DHCP、NAT）

        verification_type: 验证类型
            - existence: 验证对象存在/创建成功
            - disappearance: 验证对象消失/删除成功
            - state: 验证状态属性
            - attribute: 验证数值属性

    返回:
        {
            "domain": "领域名称",
            "verification_type": "验证类型",
            "commands": ["命令1", "命令2"],
            "output_format": "输出格式说明",
            "field_names": {"字段名": "说明"},
            "examples": [
                {
                    "scenario": "场景描述",
                    "action": "操作步骤",
                    "expected": "预期结果",
                    "warnings": ["注意事项"]
                }
            ],
            "common_errors": [
                {
                    "error": "错误示例",
                    "correction": "正确做法",
                    "reason": "原因说明"
                }
            ]
        }
    """
    # 获取知识库文件路径
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_file = os.path.join(skill_dir, "verification_knowledge.json")

    # 加载知识库
    try:
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            knowledge = json.load(f)
    except FileNotFoundError:
        # 返回默认信息
        return _get_default_info(domain, verification_type)
    except json.JSONDecodeError as e:
        print(f"警告：知识库JSON格式错误: {e}")
        return _get_default_info(domain, verification_type)

    # 查找对应的信息
    domain_info = knowledge.get(domain, {})
    if not domain_info:
        print(f"警告：未找到领域 '{domain}' 的信息")
        return _get_default_info(domain, verification_type)

    type_info = domain_info.get(verification_type)
    if not type_info:
        # 尝试获取默认验证类型
        type_info = domain_info.get("existence")
        if not type_info:
            print(f"警告：未找到验证类型 '{verification_type}' 的信息")
            return _get_default_info(domain, verification_type)

    return {
        "domain": domain,
        "verification_type": verification_type,
        **type_info
    }


def _get_default_info(domain: str, verification_type: str) -> Dict[str, Any]:
    """返回默认信息（当知识库未找到时）"""
    return {
        "domain": domain,
        "verification_type": verification_type,
        "commands": ["display current-configuration"],
        "output_format": "请参考H3C设备命令参考手册",
        "field_names": {},
        "examples": [
            {
                "scenario": "通用验证",
                "action": "在设备上执行display命令查看配置",
                "expected": "输出中包含预期的配置内容",
                "warnings": ["请基于设备实际输出编写expected"]
            }
        ],
        "common_errors": [
            {
                "error": "使用抽象描述",
                "correction": "明确验证命令和期望输出",
                "reason": "抽象描述无法转换为可执行的验证逻辑"
            }
        ]
    }


def get_supported_domains() -> List[str]:
    """获取所有支持的领域"""
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_file = os.path.join(skill_dir, "verification_knowledge.json")

    try:
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            knowledge = json.load(f)
        return list(knowledge.keys())
    except:
        return []


def get_supported_verification_types(domain: str) -> List[str]:
    """获取指定领域支持的验证类型"""
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_file = os.path.join(skill_dir, "verification_knowledge.json")

    try:
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            knowledge = json.load(f)
        domain_info = knowledge.get(domain, {})
        return list(domain_info.keys())
    except:
        return []


# 便捷函数：获取验证指导（用于生成prompt）
def get_verification_guidance(domain: str, scenario: str) -> str:
    """
    获取验证指导文本（用于插入到prompt中）

    参数:
        domain: 网络领域
        scenario: 场景描述（如"验证路由消失"、"验证VLAN创建"）

    返回:
        验证指导文本（可直接插入到prompt）
    """
    # 根据场景描述推断验证类型
    if any(keyword in scenario for keyword in ["消失", "删除", "撤销", "移除", "不存在"]):
        verification_type = "disappearance"
    elif any(keyword in scenario for keyword in ["状态", "UP", "DOWN", "建立"]):
        verification_type = "state"
    elif any(keyword in scenario for keyword in ["优先级", "Tag", "值", "计数"]):
        verification_type = "attribute"
    else:
        verification_type = "existence"

    info = get_verification_info(domain, verification_type)

    # 构建指导文本
    guidance = f"""
## 验证指导（{domain}领域 - {verification_type}）

### 推荐验证命令
{chr(10).join(f"- {cmd}" for cmd in info['commands'])}

### 输出格式说明
{info.get('output_format', '请参考设备实际输出')}

### 字段说明
"""

    # 添加字段说明
    for field, desc in info.get('field_names', {}).items():
        guidance += f"- **{field}**: {desc}\n"

    # 添加示例
    guidance += "\n### 验证示例\n\n"
    for i, example in enumerate(info.get('examples', [])[:3], 1):  # 最多3个示例
        guidance += f"#### 示例{i}: {example['scenario']}\n\n"
        guidance += f"**动作**: {example['action']}\n\n"
        guidance += f"**预期**: {example['expected']}\n\n"
        if example.get('warnings'):
            guidance += f"**注意**: {', '.join(example['warnings'])}\n\n"

    # 添加常见错误
    if info.get('common_errors'):
        guidance += "### 常见错误\n\n"
        for error in info.get('common_errors', [])[:2]:  # 最多2个错误
            guidance += f"❌ **错误**: {error['error']}\n\n"
            guidance += f"✅ **正确**: {error['correction']}\n\n"
            guidance += f"**原因**: {error['reason']}\n\n"

    return guidance


if __name__ == "__main__":
    # 测试代码
    print("="*80)
    print("测试验证辅助Skill")
    print("="*80)

    # 测试1：获取路由领域的消失性验证信息
    print("\n测试1: routing - disappearance")
    info = get_verification_info("routing", "disappearance")
    print(f"命令: {info['commands']}")
    print(f"示例数量: {len(info['examples'])}")

    # 测试2：获取指导文本
    print("\n测试2: 获取验证指导文本")
    guidance = get_verification_guidance("routing", "验证路由消失")
    print(guidance)

    # 测试3：获取支持的领域
    print("\n测试3: 支持的领域")
    domains = get_supported_domains()
    print(f"领域: {domains}")

    for domain in domains:
        types = get_supported_verification_types(domain)
        print(f"  {domain}: {types}")
