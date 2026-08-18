#!/usr/bin/env python3
"""
main_testcase_enhanced.py - 增强版测试用例生成工具

在原有main_testcase.py基础上添加新系统的智能功能：
1. 智能领域分类
2. 最小化base_config生成
3. Few-shot示例指导

集成方案：方案C - 增强模式（最小化修改）

作者：Claude
日期：2025-04-12

AI_FingerPrint_UUID: 20260412-buxRYXG1
"""

import sys
import os

# 添加h16540目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入新系统组件
from domain_classifier import DomainClassifier
from base_config_generator import BaseConfigGenerator
import json
import glob

def enhance_gen_test_case_prompt(
    original_prompt: str,
    module_name: str,
    module_content: str
) -> str:
    """
    增强原有的gen_testCase Prompt

    添加智能分析结果，提高生成质量

    Args:
        original_prompt: 原有的gen_testCase Prompt
        module_name: 模块名称
        module_content: 模块内容

    Returns:
        增强后的Prompt
    """
    print(f"\n🔍 【智能分析】正在分析模块: {module_name}")

    # 1. 智能领域分类
    print("  1️⃣ 领域分类...")
    classifier = DomainClassifier("domain_features.yaml")
    domains = classifier.classify(module_content, top_k=3)

    if not domains:
        print("  ⚠️  无法分类，使用原Prompt")
        return original_prompt

    primary_domain = domains[0][0]
    confidence = domains[0][1]

    print(f"     主领域: {primary_domain}")
    print(f"     置信度: {confidence:.1%}")

    if len(domains) > 1:
        print(f"     其他可能领域: {', '.join([d[0] for d in domains[1:]])}")

    # 2. 生成最小化base_config指导
    print("  2️⃣ 生成base_config指导...")
    config_gen = BaseConfigGenerator(classifier, "domain_features.yaml")
    base_config_result = config_gen.generate(module_content, primary_domain)

    base_config_rules = base_config_result.get('base_config', [])
    base_config_principles = base_config_result.get('principles', [])

    print(f"     配置规则数: {len(base_config_rules)}")
    print(f"     配置原则数: {len(base_config_principles)}")

    # 3. 加载Few-shot示例
    print("  3️⃣ 加载Few-shot示例...")

    # 查找该领域的Few-shot示例
    domain_examples = []
    example_dir = f"few_shot_library/{primary_domain}"

    if os.path.exists(example_dir):
        example_files = glob.glob(os.path.join(example_dir, "*.json"))
        for file_path in example_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    example = json.load(f)
                    domain_examples.append(example)
            except Exception as e:
                print(f"     警告：无法读取 {file_path}: {e}")

    example_count = len(domain_examples)
    print(f"     Few-shot示例数: {example_count}")

    # 构建Few-shot指导文本
    few_shot_guidance = ""
    if domain_examples and isinstance(domain_examples, list) and len(domain_examples) > 0:
        # 使用第一个示例作为参考
        example = domain_examples[0]
        if isinstance(example, dict):
            template = example.get('test_case_template', {})
            steps = template.get('steps', [])

            if steps:
                few_shot_guidance = f"""

## 4. Few-shot标准格式参考（必须严格按照此格式）

### 标准测试用例结构（来自「{example.get('example_name', '示例')}」）：

**步骤格式标准**：
"""
                for idx, step in enumerate(steps[:5], 1):  # 只展示前5步
                    action = step.get('action', '')
                    expected = step.get('expected', '')
                    few_shot_guidance += f"\n步骤{idx}：{action}\n验证：{expected}\n"

                # 添加验证维度示例
                verification = template.get('verification_dimensions', {})
                if verification:
                    few_shot_guidance += f"""
**验证维度示例**：
- 控制平面验证: {', '.join(verification.get('control_plane', [])[:3])}
- 数据平面验证: {', '.join(verification.get('data_plane', [])[:2])}
- 关键点: {', '.join(verification.get('key_points', [])[:2])}
"""

    # 4. 构建增强Prompt
    enhancement_section = f"""

# 🆕 智能分析结果（基于新系统AI分析）

## 1. 领域智能分类
- **主领域**: {primary_domain}
- **置信度**: {confidence:.1%}
- **其他可能领域**: {', '.join([d[0] for d in domains[1:]]) if len(domains) > 1 else '无'}

## 2. 最小化base_config指导

### 配置规则（只包含必要配置）:
{chr(10).join(f"- {rule}" for rule in (base_config_rules[:5] if isinstance(base_config_rules, list) else [])) if base_config_rules else "- 无特定规则"}

### 配置原则（避免过度配置）:
{chr(10).join(f"- {principle}" for principle in (base_config_principles[:3] if isinstance(base_config_principles, list) else [])) if base_config_principles else "- 最小化配置"}

## 3. 基于智能分析的生成建议

根据领域「{primary_domain}」的特性，请特别注意：

1. **base_config最小化**: 只包含{primary_domain}相关的配置，避免包含其他协议配置
2. **功能测试优先**: 测试用例应验证功能是否正确工作，而不仅仅是检查配置
3. **2-3步结构**: 配置下发 → 功能验证（多维度） → 边界测试（可选）
4. **命令行准确性**: 使用H3C设备命令的正确语法和视图
{few_shot_guidance}
---

"""

    # 拼接到原Prompt
    enhanced_prompt = original_prompt + enhancement_section

    print(f"  ✅ Prompt增强完成，增加了 {len(enhancement_section)} 字符")

    return enhanced_prompt


# ============================================================
# 使用说明
# ============================================================

def demo_usage():
    """
    演示如何使用增强功能

    在原main_testcase.py中的使用方法：

    1. 导入此模块：
       from main_testcase_enhanced import enhance_gen_test_case_prompt

    2. 在process_single_module_multi_round函数中，步骤2之后添加：

       # 步骤2：生成测试点Prompt
       gen_test_case = gen_testCase(module_name, module_content, device_map)

       # 步骤2.5：增强Prompt（新增）
       gen_test_case = enhance_gen_test_case_prompt(
           gen_test_case,
           module_name,
           module_content
       )

    3. 后续步骤保持不变，使用增强后的gen_test_case
    """
    print(__doc__)
    print("\n" + "="*70)
    print("使用示例:")
    print("="*70)
    print(demo_usage.__doc__)


if __name__ == "__main__":
    demo_usage()

    # 示例：测试增强功能
    print("\n" + "="*70)
    print("测试示例：")
    print("="*70)

    sample_module = "BGP基础配置"
    sample_content = """
    配置BGP进程
    配置BGP邻居
    配置路由发布
    """

    sample_prompt = f"请为以下模块生成测试用例：\n\n模块：{sample_module}\n内容：{sample_content}"

    enhanced = enhance_gen_test_case_prompt(
        sample_prompt,
        sample_module,
        sample_content
    )

    print("\n" + "="*70)
    print("增强后的Prompt（前500字）:")
    print("="*70)
    print(enhanced[:500] + "...")
