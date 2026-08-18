#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证知识库JSON格式和完整性

AI_FingerPrint_UUID: 20260403-J8KqN5pW
"""

import json
import os
import sys


def validate_knowledge_base():
    """验证知识库JSON文件"""
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_file = os.path.join(skill_dir, "verification_knowledge.json")

    print("="*80)
    print("验证测试验证知识库")
    print("="*80)
    print(f"文件路径: {knowledge_file}")
    print()

    # 检查文件是否存在
    if not os.path.exists(knowledge_file):
        print("❌ 错误：知识库文件不存在")
        return False

    # 加载JSON
    try:
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            knowledge = json.load(f)
        print("✅ JSON格式验证通过")
    except json.JSONDecodeError as e:
        print(f"❌ JSON格式错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 加载文件失败: {e}")
        return False

    # 验证必需字段
    required_domains = ["routing", "l2_switch", "security", "mpls"]
    required_types = ["existence", "disappearance", "state", "attribute"]

    print("\n" + "="*80)
    print("验证领域和验证类型")
    print("="*80)

    all_passed = True

    for domain in required_domains:
        if domain not in knowledge:
            print(f"❌ 缺少领域: {domain}")
            all_passed = False
            continue

        print(f"\n✅ 领域: {domain}")
        domain_info = knowledge[domain]

        for vtype in required_types:
            if vtype not in domain_info:
                print(f"  ⚠️  缺少验证类型: {vtype}")
            else:
                type_info = domain_info[vtype]

                # 验证必需字段
                required_fields = ["commands", "examples"]
                missing_fields = [f for f in required_fields if not type_info.get(f)]

                if missing_fields:
                    print(f"    ❌ {vtype}: 缺少字段 {missing_fields}")
                    all_passed = False
                elif not type_info.get("commands"):
                    print(f"    ❌ {vtype}: commands为空")
                    all_passed = False
                elif not type_info.get("examples"):
                    print(f"    ❌ {vtype}: examples为空")
                    all_passed = False
                else:
                    print(f"    ✅ {vtype}: {len(type_info['commands'])}个命令, {len(type_info['examples'])}个示例")

                    # 验证示例格式
                    for i, example in enumerate(type_info['examples']):
                        if not example.get('scenario') or not example.get('action') or not example.get('expected'):
                            print(f"      ⚠️  示例{i+1}格式不完整")

    # 验证命令格式
    print("\n" + "="*80)
    print("验证命令格式（基于cmd_ke）")
    print("="*80)

    # 检查routing领域的命令
    routing_commands = knowledge.get("routing", {}).get("existence", {}).get("commands", [])
    expected_routing_commands = [
        "display ip routing-table [ip-address]",
        "display ip routing-table [ip-address] verbose"
    ]

    for cmd in expected_routing_commands:
        if cmd in routing_commands:
            print(f"✅ {cmd}")
        else:
            print(f"❌ 缺少命令: {cmd}")
            all_passed = False

    # 检查IS-IS邻居命令
    routing_state_commands = knowledge.get("routing", {}).get("state", {}).get("commands", [])
    if "display isis peer" in routing_state_commands:
        print("✅ display isis peer")
    else:
        print("❌ 缺少命令: display isis peer")
        all_passed = False

    # 统计信息
    print("\n" + "="*80)
    print("知识库统计")
    print("="*80)

    total_domains = len(knowledge) - 1  # 减去_metadata
    total_examples = 0
    total_commands = 0

    for domain_key, domain_value in knowledge.items():
        if domain_key == "_metadata":
            continue

        domain_commands = set()
        for vtype_value in domain_value.values():
            if isinstance(vtype_value, dict) and vtype_value.get("commands"):
                domain_commands.update(vtype_value["commands"])
                total_examples += len(vtype_value.get("examples", []))

        total_commands += len(domain_commands)
        print(f"{domain_key}: {len(domain_commands)}个唯一命令, {sum(len(v.get('examples', [])) for v in domain_value.values())}个示例")

    print(f"\n总计: {total_domains}个领域, {total_commands}个唯一命令, {total_examples}个示例")

    # 最终结果
    print("\n" + "="*80)
    if all_passed:
        print("✅✅✅ 所有验证通过！知识库格式正确且完整。")
    else:
        print("❌ 验证失败，请检查上述错误。")
    print("="*80)

    return all_passed


if __name__ == "__main__":
    success = validate_knowledge_base()
    sys.exit(0 if success else 1)
