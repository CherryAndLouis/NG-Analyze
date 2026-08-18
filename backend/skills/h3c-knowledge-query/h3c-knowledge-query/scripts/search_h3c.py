#!/usr/bin/env python3
"""
H3C文档检索工具

统一检索接口，支持所有H3C知识库：
- v9_press_example (组网配置库)
- cmd_ke (命令手册库)
- press_config_des (配置步骤库)
- design_ke (设计文档库)

使用示例:
    # 交互式使用
    python scripts/search_h3c.py --index cmd_ke --description "display ospf peer"

    # 程序调用（JSON输出）
    python scripts/search_h3c.py --index cmd_ke --description "display ospf peer" --format json

    # Python API
    from scripts.search_h3c import search_h3c
    results = search_h3c("cmd_ke", "display ospf peer")

    AI_FingerPrint_UUID: 20260428-7xK9qnP2
"""

import sys
import os
import argparse
import json
from pathlib import Path

from utils.data_search_h3c_example import search_code

# 导入提取器
from utils.cmd_extractors import PressContentExtractor
from utils.config_steps_extractor import PressConfigStepsExtractor
from utils.press_example_extractor import extract_press_example
from utils.design_extractors import extract_design_ke


def extract_module_name(title_2: str) -> str:
    """
    从 title_2 章节名称中提取 module 名称

    Args:
        title_2: 章节名称，格式如 "ARP自动扫描、固化配置命令"

    Returns:
        module 名称，如 "ARP自动扫描、固化"

    Examples:
        >>> extract_module_name("ARP自动扫描、固化配置命令")
        "ARP自动扫描、固化"
        >>> extract_module_name("ARP配置命令")
        "ARP"
        >>> extract_module_name("display arp")
        "display arp"
    """
    if not title_2:
        return title_2

    # 匹配 "XXX配置命令" 格式
    if title_2.endswith("配置命令"):
        # 移除 "配置命令" 后缀
        module = title_2[:-4].strip()
        return module
    
    # 匹配 "XXX命令" 格式
    if title_2.endswith("命令"):
        # 移除 "命令" 后缀
        module = title_2[:-2].strip()
        return module
    
    # 如果不匹配上述格式，返回原值
    return title_2


# 知识库配置
INDEX_CONFIG = {
    "v9_press_example": {
        "name": "组网配置库",
        "description": "配置手册中常见组网配置示例和功能说明",
        "output_fields": ["section_title", "network_requirements", "config_steps", "verification", "topology", "raw_content"]
    },
    "cmd_ke": {
        "name": "命令手册库",
        "description": "H3C设备CLI命令、参数说明和回显信息解释",
        "output_fields": ["section_title", "module", "cmd", "view", "parameters", "usage_notes", "examples", "related_commands", "display_info_table", "variant_analysis", "raw_content"]
    },
    "press_config_des": {
        "name": "配置步骤库",
        "description": "配置手册中业务配置步骤和功能描述",
        "output_fields": ["title", "category", "subcategory", "function", "steps", "total_steps", "required_steps", "optional_steps", "raw_content"]
    },
    "design_ke": {
        "name": "设计文档库",
        "description": "测试点设计示例和最佳实践文档",
        "output_fields": ["title", "feature_name", "author", "test_points_count", "test_points", "constraints", "raw_content"]
    }
}


def search_h3c(index_name: str, description: str, format: str = "json", extract_content: bool = True) -> dict:
    """
    统一的H3C文档检索接口

    Args:
        index_name: 索引库名称 (v9_press_example, cmd_ke, press_config_des, design_ke)
        description: 搜索关键词
        format: 输出格式 (json | human)
        extract_content: 是否对 cmd_ke 内容进行结构化提取（默认 True）

    Returns:
        {
            "success": True/False,
            "index": index_name,
            "index_name": "组网配置库",
            "query": description,
            "count": 5,
            "results": [...],
            "error": "错误信息（如果有）"
        }
    """
    # 验证索引库
    if index_name not in INDEX_CONFIG:
        return {
            "success": False,
            "index": index_name,
            "error": f"索引库不存在，支持的索引库: {', '.join(INDEX_CONFIG.keys())}"
        }

    index_info = INDEX_CONFIG[index_name]

    # 执行搜索
    try:
        results = search_code(index_name, description)

        # 检查错误
        if isinstance(results, str) and "不存在" in results:
            return {
                "success": False,
                "index": index_name,
                "index_name": index_info["name"],
                "query": description,
                "error": results
            }

        # 对 cmd_ke 结果进行结构化提取
        if extract_content and index_name == "cmd_ke" and results:
            extractor = PressContentExtractor()
            if extractor:
                enhanced_results = []

                for item in results:
                    # 保留原始字段，并重命名字段
                    enhanced_item = {}

                    # 字段重命名：title_2 -> section_title，并提取 module 名称
                    if 'title_2' in item:
                        title_2 = item['title_2']
                        enhanced_item['section_title'] = title_2
                        # 从 "XXX配置命令" 格式中提取 module 名称
                        module = extract_module_name(title_2)
                        enhanced_item['module'] = module

                    # 保留其他原始字段，排除 path 和 content
                    for key, value in item.items():
                        if key not in ['title_2', 'content', 'path']:
                            enhanced_item[key] = value

                    # 如果有 content 字段，进行结构化提取
                    if item.get('content'):
                        content = item['content']
                        cmd = item.get('cmd', '')

                        # 提取结构化信息
                        # command_name 应该传入命令语法（如 "ospf cost"），而不是模块名
                        extracted = extractor.extract_all_from_cmd_ke(
                            content=content,
                            command_name=cmd
                        )
                        # 合并到结果中
                        enhanced_item.update(extracted)

                    enhanced_results.append(enhanced_item)

                results = enhanced_results

        # 对 press_config_des 结果进行结构化提取
        if extract_content and index_name == "press_config_des" and results:
            enhanced_results = []

            for item in results:
                # 保留原始字段，排除 content 和 path 字段（content 将重命名为 raw_content）
                enhanced_item = {k: v for k, v in item.items() if k not in ['content', 'path']}

                # 如果有 content 字段，进行结构化提取
                if item.get('content'):
                    content = item['content']
                    title = item.get('title', '')

                    # 提取结构化信息
                    result = PressConfigStepsExtractor.extract_all(content, title)

                    # 转换为字典格式
                    extracted = result.to_dict()

                    # 字段重命名：content -> raw_content
                    extracted['raw_content'] = extracted.pop('raw_content', content)

                    # 合并到结果中
                    enhanced_item.update(extracted)

                enhanced_results.append(enhanced_item)

            results = enhanced_results

        # 对 v9_press_example 结果进行结构化提取
        if extract_content and index_name == "v9_press_example" and results:
            enhanced_results = []

            # 获取 press_root 路径（用于图片路径转换）
            script_dir = Path(__file__).parent.absolute()
            press_root = script_dir.parent.parent.parent.parent / 'press'

            for item in results:
                # 保留原始字段，排除 content、path 和 title_2 字段（title_2 将重命名为 section_title，content 将重命名为 raw_content）
                enhanced_item = {}
                for key, value in item.items():
                    if key == 'title_2':
                        enhanced_item['section_title'] = value
                    elif key not in ['content', 'path']:
                        enhanced_item[key] = value

                # 如果有 content 字段，进行结构化提取
                if item.get('content'):
                    content = item['content']

                    # 使用 press_example_extractor 提取结构化信息，并修复图片路径
                    extracted = extract_press_example(content, press_root=str(press_root))

                    # 合并到结果中
                    enhanced_item.update(extracted)

                enhanced_results.append(enhanced_item)

            results = enhanced_results

        # 对 design_ke 结果进行结构化提取
        if extract_content and index_name == "design_ke" and results:
            enhanced_results = []

            for item in results:
                # 保留原始字段，排除 content 和 path 字段（content 将重命名为 raw_content）
                enhanced_item = {k: v for k, v in item.items() if k not in ['content', 'path']}

                # 如果有 content 字段，进行结构化提取
                if item.get('content'):
                    content = item['content']
                    title = item.get('title', '')

                    # 提取结构化信息
                    from utils.design_extractors import extract_design_ke
                    extracted = extract_design_ke(content, title)

                    # 合并到结果中
                    enhanced_item.update(extracted)

                enhanced_results.append(enhanced_item)

            results = enhanced_results

        # 返回结果
        return {
            "success": True,
            "index": index_name,
            "index_name": index_info["name"],
            "query": description,
            "count": len(results) if results else 0,
            "results": results or []
        }

    except Exception as e:
        return {
            "success": False,
            "index": index_name,
            "index_name": index_info["name"],
            "query": description,
            "error": str(e)
        }
    

def format_human_output(data: dict) -> str:
    """格式化人类可读输出"""
    if not data["success"]:
        return f"❌ 错误: {data.get('error', '未知错误')}"

    if data["count"] == 0:
        return "⚠️  未找到匹配结果"

    output = []
    output.append(f"✅ 找到 {data['count']} 个结果\n")

    for i, result in enumerate(data["results"], 1):
        # 选择标题字段：优先使用 section_title，然后 module，最后 title
        title = result.get('section_title') or result.get('module') or result.get('title', 'N/A')
        output.append(f"{i}. {title}")

        # 根据不同索引库显示不同字段
        if data["index"] == "cmd_ke":
            if result.get('cmd'):
                output.append(f"   命令: {result.get('cmd')}")
            if result.get('view'):
                output.append(f"   视图: {result.get('view')}")

            # 显示参数（如果已提取）
            if result.get('parameters'):
                params = result['parameters']
                if len(params) <= 3:
                    param_str = ", ".join([f"{p.get('name', 'N/A')}" for p in params[:3]])
                else:
                    param_str = f"{', '.join([p.get('name', 'N/A') for p in params[:3]])}, ... (共{len(params)}个)"
                output.append(f"   参数: {param_str}")

            # 显示使用指导（如果已提取）
            if result.get('usage_notes'):
                output.append(f"   使用指导: {len(result['usage_notes'])} 条")

            # 显示示例（如果已提取）
            if result.get('examples'):
                output.append(f"   示例: {len(result['examples'])} 个")

        elif data["index"] == "press_config_des":
            # 显示结构化字段（如果已提取）
            if result.get('steps'):
                output.append(f"   配置步骤: {len(result['steps'])} 个")
                output.append(f"   总步骤: {result.get('total_steps', len(result.get('steps', [])))}")
                if result.get('required_steps') is not None:
                    output.append(f"   必需步骤: {result['required_steps']}")
                if result.get('optional_steps', 0) > 0:
                    output.append(f"   可选步骤: {result['optional_steps']}")

            # 显示分类信息
            if result.get('category'):
                category_info = f"{result.get('category', '')}"
                if result.get('subcategory'):
                    category_info += f" / {result.get('subcategory', '')}"
                if result.get('function'):
                    category_info += f" / {result.get('function', '')}"
                output.append(f"   分类: {category_info}")

            # 显示命令列表
            if result.get('steps'):
                commands = [step.get('command', '') for step in result['steps'] if step.get('command')]
                if commands:
                    if len(commands) <= 5:
                        cmd_preview = "; ".join(commands[:5])
                    else:
                        cmd_preview = "; ".join(commands[:5]) + f"; ... (共{len(commands)}个命令)"
                    output.append(f"   命令: {cmd_preview}")

        elif data["index"] == "v9_press_example":
            # 显示组网需求（如果有）
            if result.get('network_requirements'):
                requirements = result['network_requirements']
                preview = requirements[:80] + "..." if len(requirements) > 80 else requirements
                output.append(f"   组网需求: {preview}")

            # 显示配置步骤（如果有）
            if result.get('config_steps'):
                steps = result['config_steps']
                output.append(f"   配置步骤: {len(steps)} 个")
                if len(steps) > 0:
                    # 显示第一条命令作为预览
                    first_cmd = steps[0].get('command', 'N/A')
                    output.append(f"   首条命令: {first_cmd}")

            # 显示拓扑信息（如果有）
            if result.get('topology', {}).get('has_topology'):
                topology_desc = result['topology'].get('description', '')
                if topology_desc:
                    output.append(f"   拓扑: {topology_desc}")

        elif data["index"] == "design_ke":
            # 显示功能名称（如果有）
            if result.get('feature_name'):
                output.append(f"   功能: {result.get('feature_name')}")

            # 显示作者（如果有）
            if result.get('author'):
                output.append(f"   作者: {result.get('author')}")

            # 显示测试点数量（如果有）
            if result.get('test_points_count') is not None:
                output.append(f"   测试点: {result.get('test_points_count')} 个")

            # 显示约束条件数量（如果有）
            if result.get('constraints'):
                output.append(f"   约束条件: {len(result.get('constraints'))} 条")

            # 显示原始内容预览（如果没有其他结构化信息）
            if not result.get('feature_name') and not result.get('test_points_count'):
                content = result.get('raw_content', result.get('content', ''))
                if content:
                    preview = content[:150] + "..." if len(content) > 150 else content
                    output.append(f"   内容: {preview}")

        output.append("")

    return "\n".join(output)


def main():
    parser = argparse.ArgumentParser(
        description='检索H3C配置手册、命令手册和设计文档',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        支持的索引库:
        v9_press_example   组网配置库 - 配置手册中常见组网配置示例
        cmd_ke             命令手册库 - CLI命令、参数说明和回显解释
        press_config_des   配置步骤库 - 业务配置步骤和功能描述
        design_ke          设计文档库 - 测试点设计示例和最佳实践

        示例:
        # 查询命令（人类可读）
        %(prog)s --index cmd_ke --description "display ospf peer"

        # 查询配置（JSON输出，适合程序调用）
        %(prog)s --index v9_press_example --description "OSPF配置" --format json

        # 从标准输入读取查询
        echo "OSPF配置" | %(prog)s --index cmd_ke --stdin
        """
    )

    parser.add_argument(
        '--index',
        required=True,
        choices=list(INDEX_CONFIG.keys()),
        help='索引库名称'
    )

    parser.add_argument(
        '--description',
        help='搜索关键词（与 --stdin 二选一）'
    )

    parser.add_argument(
        '--stdin',
        action='store_true',
        help='从标准输入读取查询条件（与 --description 二选一）'
    )

    parser.add_argument(
        '--format',
        choices=['json'],
        default='json',
        help='输出格式：json，默认json'
    )

    parser.add_argument(
        '--output',
        help='输出文件路径（仅JSON格式有效）'
    )

    args = parser.parse_args()

    # 验证互斥参数
    if args.stdin and args.description:
        print("错误：--stdin 和 --description 不能同时使用", file=sys.stderr)
        return 1

    # 确定查询内容
    if args.stdin:
        description = sys.stdin.read().strip()
        if not description:
            print("错误：标准输入为空", file=sys.stderr)
            return 1
    else:
        description = args.description

    if not description:
        print("错误：必须指定 --description 或 --stdin", file=sys.stderr)
        return 1

    # 执行搜索
    result = search_h3c(args.index, description)

    # 输出结果
    if args.format == 'json':
        output = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        output = format_human_output(result)

    print(output)

    # 保存到文件
    if args.output and args.format == 'json':
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"✅ 搜索结果已保存到: {args.output}", file=sys.stderr)

    # 返回退出码
    return 0 if result["success"] else 1


if __name__ == '__main__':
    sys.exit(main())
