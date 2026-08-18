#!/usr/bin/env python3
"""
统一输入解析器 V2.0
支持多种输入格式：JSON文件、TXT文件、MD文件、直接文本字符串

功能：
1. 自动检测输入类型
2. 解析不同格式的输入
3. 使用LLM从非结构化文本中提取功能模块
4. 统一输出为内部数据结构
5. 输入质量验证和评分
6. 智能分段处理长文本


AI_FingerPrint_UUID: 20260408-I3F6Y6de
"""

import os
import sys
import json
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

# 确保能找到同目录下的模块
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

try:
    from chat_fun import chat_fun
except ImportError:
    print("警告: 无法导入 chat_fun 模块，LLM提取功能将不可用")
    chat_fun = None


@dataclass
class InputQuality:
    """输入质量评估结果"""
    score: int  # 0-100
    level: str  # high/medium/low
    issues: List[str]
    suggestions: List[str]
    has_config_commands: bool
    has_structure: bool
    content_length: int


class InputValidator:
    """输入验证器 - 评估输入质量"""

    # 配置命令关键词
    CONFIG_KEYWORDS = [
        "配置", "使能", "开启", "创建", "设置", "调整", "定义", "指定",
        "删除", "取消", "undo", "关闭", "禁用", "修改", "重置",
        "ospf", "bgp", "isis", "vlan", "interface", "ip address",
        "router", "switch", "firewall", "mpls", "vpn", "acl"
    ]

    # 章节结构模式
    SECTION_PATTERNS = [
        r'^#+\s+.+$',  # Markdown标题
        r'^\d+\.\s+.+$',  # 数字编号
        r'^[一二三四五六七八九十]+[、.．]\s*.+$',  # 中文编号
        r'^[A-Za-z]\.\s+.+$',  # 字母编号
    ]

    def validate(self, content: str) -> InputQuality:
        """
        验证输入内容质量

        Returns:
            InputQuality: 质量评估结果
        """
        score = 0
        issues = []
        suggestions = []

        # 1. 内容长度评估 (20分)
        content_length = len(content)
        if content_length < 50:
            issues.append("内容过短，可能缺少完整的功能描述")
            suggestions.append("建议提供更详细的功能描述，至少100字符")
        elif content_length < 200:
            score += 10
            suggestions.append("建议进一步丰富功能描述内容")
        elif content_length <= 5000:
            score += 20
        else:
            score += 15
            suggestions.append("内容较长，建议分段处理")

        # 2. 配置命令检测 (30分)
        has_config_commands = self._detect_config_commands(content)
        if has_config_commands:
            score += 30
        else:
            issues.append("未检测到明确的配置命令")
            suggestions.append("建议包含具体的配置命令和参数说明")

        # 3. 章节结构检测 (30分)
        has_structure = self._detect_structure(content)
        if has_structure:
            score += 30
        else:
            issues.append("缺少明确的章节结构")
            suggestions.append("建议使用Markdown标题或编号组织内容")

        # 4. 功能描述完整性 (20分)
        if self._check_description_completeness(content):
            score += 20
        else:
            suggestions.append("建议包含：功能概述、配置步骤、参数说明")

        # 确定质量等级
        if score >= 70:
            level = "high"
        elif score >= 40:
            level = "medium"
        else:
            level = "low"

        return InputQuality(
            score=score,
            level=level,
            issues=issues,
            suggestions=suggestions,
            has_config_commands=has_config_commands,
            has_structure=has_structure,
            content_length=content_length
        )

    def _detect_config_commands(self, content: str) -> bool:
        """检测是否包含配置命令"""
        content_lower = content.lower()
        for keyword in self.CONFIG_KEYWORDS:
            if keyword.lower() in content_lower:
                return True

        # 检测命令行格式
        if re.search(r'[\w\-]+\s+[\w\-]+\s*[\w\-]*', content):
            return True

        return False

    def _detect_structure(self, content: str) -> bool:
        """检测是否有章节结构"""
        lines = content.split('\n')
        structure_count = 0

        for line in lines:
            for pattern in self.SECTION_PATTERNS:
                if re.match(pattern, line.strip()):
                    structure_count += 1
                    break

        return structure_count >= 2

    def _check_description_completeness(self, content: str) -> bool:
        """检查功能描述完整性"""
        # 检查是否包含多种信息类型
        has_overview = bool(re.search(r'(概述|简介|功能|描述|说明)', content))
        has_steps = bool(re.search(r'(步骤|配置|设置|命令|操作)', content))
        has_params = bool(re.search(r'(参数|选项|值|地址|接口)', content))

        return sum([has_overview, has_steps, has_params]) >= 2


class InputParser:
    """统一输入解析器 V2"""

    def __init__(self, verbose: bool = False):
        """
        初始化解析器

        Args:
            verbose: 是否输出详细信息
        """
        self.verbose = verbose
        self.validator = InputValidator()

    def parse(self, input_source: str, input_type: str = "auto") -> List[Dict]:
        """
        解析输入源，返回统一的模块列表

        Args:
            input_source: 输入源（文件路径或直接文本）
            input_type: 输入类型 (auto/json/text/txt/md/folder)

        返回格式：
        [
            {
                "module_name": "模块名称",
                "module_name_full": "完整路径/模块名称",
                "content": "模块内容描述"
            }
        ]
        """
        # 检测输入类型
        if input_type == "auto":
            input_type = self._detect_input_type(input_source)

        if self.verbose:
            print(f"检测到输入类型: {input_type}")

        # 根据类型选择解析方式
        if input_type == "json":
            return self._parse_json_file(input_source)
        elif input_type in ["txt", "md"]:
            return self._parse_text_file(input_source)
        elif input_type == "text":
            return self._parse_direct_text(input_source)
        elif input_type == "folder":
            return self._parse_folder(input_source)
        else:
            raise ValueError(f"不支持的输入类型: {input_type}")

    def _detect_input_type(self, input_source: str) -> str:
        """自动检测输入类型"""
        # 检查是否是文件路径
        if os.path.isfile(input_source):
            ext = os.path.splitext(input_source)[1].lower()
            if ext == '.json':
                return 'json'
            elif ext == '.txt':
                return 'txt'
            elif ext == '.md':
                return 'md'
            else:
                # 默认当作文本文件处理
                return 'txt'
        elif os.path.isdir(input_source):
            return 'folder'
        else:
            # 不是文件路径，当作直接文本
            return 'text'

    def _parse_json_file(self, file_path: str) -> List[Dict]:
        """
        解析JSON配置文件（原格式）
        """
        if self.verbose:
            print(f"解析JSON文件: {file_path}")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON文件格式错误: {e}")

        modules = []

        # 处理不同的JSON格式
        if isinstance(data, dict):
            items = data.items()
        elif isinstance(data, list):
            items = []
            for item in data:
                if isinstance(item, dict):
                    items.extend(item.items())
        else:
            raise ValueError("不支持的JSON格式")

        for module_path, module_data in items:
            # 跳过特殊键
            if module_path == "example_leafnode":
                continue

            # 提取模块名称
            module_name = self._extract_module_name(module_path)

            # 提取内容
            if isinstance(module_data, dict):
                content = module_data.get("content", "")
            else:
                content = str(module_data)

            if content:
                modules.append({
                    "module_name": module_name,
                    "module_name_full": module_path,
                    "content": content
                })

        if self.verbose:
            print(f"从JSON中提取了 {len(modules)} 个模块")

        return modules

    def _parse_text_file(self, file_path: str) -> List[Dict]:
        """解析文本文件（TXT/MD），使用LLM提取模块"""
        if self.verbose:
            print(f"解析文本文件: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证输入质量
        quality = self.validator.validate(content)
        if self.verbose:
            print(f"输入质量评分: {quality.score}/100 ({quality.level})")
            if quality.issues:
                print(f"发现问题: {', '.join(quality.issues)}")
            if quality.suggestions:
                print(f"建议: {', '.join(quality.suggestions)}")

        # 根据质量选择处理方式
        if quality.level == "low":
            print("⚠️ 输入质量较低，提取结果可能不准确")
            print("建议改进:")
            for suggestion in quality.suggestions:
                print(f"  - {suggestion}")

        return self._extract_modules_smart(content, os.path.basename(file_path))

    def _parse_direct_text(self, text: str) -> List[Dict]:
        """解析直接输入的文本"""
        if self.verbose:
            print(f"解析直接文本输入 (长度: {len(text)})")

        # 验证输入质量
        quality = self.validator.validate(text)
        if self.verbose:
            print(f"输入质量评分: {quality.score}/100 ({quality.level})")

        return self._extract_modules_smart(text, "direct_input")

    def _parse_folder(self, folder_path: str) -> List[Dict]:
        """解析文件夹中的所有文件"""
        if self.verbose:
            print(f"解析文件夹: {folder_path}")

        all_modules = []

        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                ext = os.path.splitext(file)[1].lower()

                try:
                    if ext == '.json':
                        modules = self._parse_json_file(file_path)
                    elif ext in ['.txt', '.md']:
                        modules = self._parse_text_file(file_path)
                    else:
                        continue

                    all_modules.extend(modules)
                except Exception as e:
                    if self.verbose:
                        print(f"解析文件失败 {file_path}: {e}")

        if self.verbose:
            print(f"从文件夹中提取了 {len(all_modules)} 个模块")

        return all_modules

    def _extract_module_name(self, module_path: str) -> str:
        """从模块路径中提取模块名称"""
        parts = module_path.split("/")
        return parts[-1] if parts else module_path

    def _extract_modules_smart(self, content: str, source_name: str) -> List[Dict]:
        """
        智能模块提取 - 根据内容长度选择最佳策略
        """
        # 智能分段处理长文本
        if len(content) > 10000:
            return self._extract_from_long_text(content, source_name)
        else:
            return self._extract_modules_with_llm(content, source_name)

    def _extract_from_long_text(self, content: str, source_name: str) -> List[Dict]:
        """
        智能分段处理长文本
        """
        if self.verbose:
            print(f"内容较长 ({len(content)}字符)，使用智能分段处理")

        # 尝试按章节分割
        segments = self._smart_segment(content)

        if self.verbose:
            print(f"分割为 {len(segments)} 个片段")

        all_modules = []
        for i, segment in enumerate(segments):
            if len(segment['content'].strip()) < 50:
                continue

            modules = self._extract_modules_with_llm(
                segment['content'],
                f"{source_name}_{segment['title']}"
            )
            all_modules.extend(modules)

        return all_modules if all_modules else self._extract_modules_with_llm(content[:8000], source_name)

    def _smart_segment(self, content: str) -> List[Dict]:
        """智能分割文本"""
        segments = []
        lines = content.split('\n')

        current_title = "概述"
        current_content = []

        for line in lines:
            # 检测标题
            is_title = False
            title_text = None

            # Markdown标题
            md_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if md_match:
                title_text = md_match.group(2).strip()
                is_title = True

            # 数字编号
            num_match = re.match(r'^(\d+\.?\d*\.?\s*)(.+)$', line)
            if num_match:
                title_text = num_match.group(2).strip()
                is_title = True

            # 中文编号
            cn_match = re.match(r'^([一二三四五六七八九十]+[、.．]\s*)(.+)$', line)
            if cn_match:
                title_text = cn_match.group(2).strip()
                is_title = True

            if is_title and title_text:
                # 保存之前的段落
                if current_content:
                    segments.append({
                        'title': current_title,
                        'content': '\n'.join(current_content)
                    })
                current_title = title_text
                current_content = []
            else:
                current_content.append(line)

        # 保存最后一个段落
        if current_content:
            segments.append({
                'title': current_title,
                'content': '\n'.join(current_content)
            })

        return segments

    def _extract_modules_with_llm(self, content: str, source_name: str = "unknown") -> List[Dict]:
        """
        使用LLM从文本中提取功能模块（增强版Prompt）
        """
        if not chat_fun:
            return self._extract_modules_with_rules(content, source_name)

        # 限制内容长度
        max_length = 8000
        original_length = len(content)
        if len(content) > max_length:
            if self.verbose:
                print(f"内容过长 ({len(content)}), 截断到 {max_length}")
            content = content[:max_length] + "\n...(内容已截断，请根据已有内容提取)"

        prompt = f"""作为H3C网络设备测试专家，请分析以下网络设备配置文档内容，精确提取出需要测试的功能模块。

【输入来源】
{source_name}

【输入内容】
{content}

【提取规则】

1. **识别可配置的功能点**（必须满足以下条件之一）：
   - 包含具体的配置命令（如 ospf, vlan, interface 等）
   - 描述了可操作的配置步骤
   - 定义了功能参数或选项

2. **排除非测试内容**（以下内容不要提取）：
   - 简介、概述、说明等非配置性描述
   - 协议规范、RFC文档等理论内容
   - 显示和维护命令（非配置类）
   - 已知限制、License要求等

3. **模块命名规范**：
   - module_name: 简洁名称（最后一级），如"创建OSPF进程"
   - module_name_full: 完整路径，格式为"协议大类/功能分类/具体功能"
     例如："OSPF配置/使能OSPF/创建OSPF进程"

4. **content内容要求**：
   - 必须保留原始的功能描述
   - 必须包含配置命令和参数说明
   - 删除无关的描述性文字

【输出格式】
严格按照以下JSON格式输出，不要包含任何其他内容：

```json
[
  {{
    "module_name": "创建OSPF进程",
    "module_name_full": "OSPF配置/使能OSPF/创建OSPF进程",
    "content": "使用 ospf 命令创建并使能OSPF进程。命令格式：ospf [ process-id | router-id router-id ] *。示例：ospf 1 router-id 1.1.1.1"
  }},
  {{
    "module_name": "创建OSPF区域",
    "module_name_full": "OSPF配置/区域配置/创建OSPF区域",
    "content": "使用 area 命令创建区域并进入区域视图。命令格式：area area-id。示例：area 0"
  }}
]
```

【注意事项】
- 如果内容包含多个独立功能，分别创建模块
- 如果内容只涉及一个功能，只输出一个模块
- 如果没有可配置的功能点，返回空数组 []
- 确保JSON格式正确，可以被解析

请只返回JSON数组："""

        max_retries = 2
        for attempt in range(max_retries):
            try:
                response = chat_fun(prompt)
                modules = self._parse_llm_response(response)

                if modules:
                    # 验证模块格式
                    valid_modules = self._validate_modules(modules)
                    if valid_modules:
                        if self.verbose:
                            print(f"LLM成功提取了 {len(valid_modules)} 个模块")
                        return valid_modules

                if self.verbose:
                    print(f"第 {attempt + 1} 次提取结果无效，重试...")

            except Exception as e:
                if self.verbose:
                    print(f"LLM提取失败: {e}")

        # 回退到规则提取
        if self.verbose:
            print("回退到规则提取")
        return self._extract_modules_with_rules(content, source_name)

    def _validate_modules(self, modules: List[Dict]) -> List[Dict]:
        """验证模块格式"""
        valid = []
        for m in modules:
            if not isinstance(m, dict):
                continue

            # 必须字段检查
            if not m.get("module_name") or not m.get("content"):
                continue

            # 确保有完整路径
            if not m.get("module_name_full"):
                m["module_name_full"] = m["module_name"]

            # 内容不能太短
            if len(m["content"]) < 20:
                continue

            valid.append(m)

        return valid

    def _extract_modules_with_rules(self, content: str, source_name: str) -> List[Dict]:
        """
        使用规则从文本中提取模块（回退方案）
        """
        modules = []

        # 尝试按标题分割
        lines = content.split('\n')
        current_title = source_name
        current_content = []

        # 标题模式
        title_patterns = [
            r'^#+\s*(.+)$',  # Markdown标题
            r'^(\d+\.?\s*.+)$',  # 数字编号
            r'^([一二三四五六七八九十]+[、.．]\s*.+)$',  # 中文编号
        ]

        for line in lines:
            is_title = False
            for pattern in title_patterns:
                match = re.match(pattern, line.strip())
                if match:
                    # 保存之前的模块
                    if current_content:
                        content_text = '\n'.join(current_content).strip()
                        if content_text:
                            modules.append({
                            "module_name": current_title,
                            "module_name_full": current_title,
                            "content": content_text
                        })
                        current_content = []

                    current_title = match.group(1).strip()
                    is_title = True
                    break

            if not is_title and line.strip():
                current_content.append(line)

        # 保存最后一个模块
        if current_content:
            content_text = '\n'.join(current_content).strip()
            if content_text:
                modules.append({
                    "module_name": current_title,
                    "module_name_full": current_title,
                    "content": content_text
                })

        # 如果没有提取到模块，将整个内容作为一个模块
        if not modules:
            modules.append({
                "module_name": source_name,
                "module_name_full": source_name,
                "content": content
            })

        if self.verbose:
            print(f"规则提取了 {len(modules)} 个模块")

        return modules

    def _parse_llm_response(self, response: str) -> List[Dict]:
        """解析LLM返回的JSON响应"""
        if not response:
            return []

        # 尝试直接解析
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # 尝试提取JSON部分
        json_patterns = [
            r'```json\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
            r'\[[\s\S]*\]',
        ]

        for pattern in json_patterns:
            match = re.search(pattern, response)
            if match:
                try:
                    json_str = match.group(1) if '```' in pattern else match.group(0)
                    return json.loads(json_str)
                except (json.JSONDecodeError, IndexError):
                    continue

        if self.verbose:
            print(f"无法解析LLM响应: {response[:200]}...")

        return []


# 便捷函数
def parse_input(input_source: str, input_type: str = "auto", verbose: bool = False) -> List[Dict]:
    """
    解析输入的便捷函数

    Args:
        input_source: 输入源（文件路径或文本）
        input_type: 输入类型 (auto/json/text/txt/md/folder)
        verbose: 是否输出详细信息

    Returns:
        模块列表
    """
    parser = InputParser(verbose=verbose)
    return parser.parse(input_source, input_type)


def validate_input(content: str) -> InputQuality:
    """
    验证输入质量的便捷函数

    Args:
        content: 输入内容

    Returns:
        InputQuality: 质量评估结果
    """
    validator = InputValidator()
    return validator.validate(content)


if __name__ == "__main__":
    # 测试代码
    import argparse

    parser = argparse.ArgumentParser(description="统一输入解析器 V2")
    parser.add_argument("--input", "-i", required=True, help="输入文件或文本")
    parser.add_argument("--type", "-t", default="auto", help="输入类型")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--validate", action="store_true", help="仅验证输入质量")

    args = parser.parse_args()

    if args.validate:
        # 仅验证模式
        if os.path.isfile(args.input):
            with open(args.input, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = args.input

        quality = validate_input(content)
        print(f"\n输入质量评估:")
        print(f"  评分: {quality.score}/100")
        print(f"  等级: {quality.level}")
        print(f"  内容长度: {quality.content_length}")
        print(f"  包含配置命令: {'是' if quality.has_config_commands else '否'}")
        print(f"  有章节结构: {'是' if quality.has_structure else '否'}")
        if quality.issues:
            print(f"  问题: {', '.join(quality.issues)}")
        if quality.suggestions:
            print(f"  建议: {', '.join(quality.suggestions)}")
    else:
        # 解析模式
        try:
            modules = parse_input(args.input, args.type, args.verbose)
            print(f"\n提取了 {len(modules)} 个模块:")
            for i, m in enumerate(modules, 1):
                print(f"\n{i}. {m['module_name']}")
                print(f"   完整路径: {m['module_name_full']}")
                print(f"   内容长度: {len(m['content'])} 字符")
        except Exception as e:
            print(f"错误: {e}")
