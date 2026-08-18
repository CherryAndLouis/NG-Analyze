"""
Press 命令内容提取器

从 Press 命令知识库的 content 字段中提取结构化信息，
为 h3c-knowledge-query skill 提供内容提取功能。

AI_FingerPrint_UUID: 20260428-QtF97Sir
"""

import re
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

# 导入 CommandParse 用于命令解析
from utils.command_parse import CommandParse, ParametersParse

class PressContentExtractor:

    def __init__(self):

        self.results = {"commands": {}}
        self.stats = {"total_commands": 0}

    def extract_view(self, content: str) -> str:
        """
        提取命令的视图信息

        Args:
            content: 命令内容

        Returns:
            视图信息文本，如果没有则返回空字符串
        """
        # 查找【视图】标签的位置
        view_start = content.find('【视图】')
        if view_start == -1:
            return ""

        # 查找【视图】后的内容
        view_section_start = view_start + 4  # 跳过【视图】

        # 查找视图部分的结束位置（下一个章节标记）
        end_markers = ['【缺省情况】', '【缺省】', '【参数】',
                      '【使用指导】', '【说明】', '【相关命令】',
                      '【缺省用户角色】', '【举例】', '【命令】']

        view_end = -1
        for marker in end_markers:
            marker_pos = content.find(marker, view_start)
            if marker_pos != -1:
                if view_end == -1 or marker_pos < view_end:
                    view_end = marker_pos

        # 如果找到了结束位置，截取视图部分
        if view_end != -1:
            view_text = content[view_section_start:view_end].strip()
        else:
            # 如果没有结束标记，限制长度
            view_text = content[view_section_start:view_section_start + 500].strip()

        # 清理文本（移除多余空格和换行）
        view_text = ' '.join(view_text.split())

        return view_text

    def identify_command_type(self, command_name: str) -> str:
        """识别命令类型：配置命令、观察命令、清除命令等"""
        command_name_lower = command_name.lower().strip()
        if command_name_lower.startswith('display ') or command_name_lower == 'display':
            return "display"
        elif command_name_lower.startswith('show ') or command_name_lower == 'show':
            return "display"
        elif command_name_lower.startswith('reset ') or command_name_lower == 'reset':
            return "reset"
        elif command_name_lower.startswith('undo ') or command_name_lower.startswith('clear '):
            return "undo"
        else:
            return "config"

    def extract_parameters(self, content: str) -> list:
        """
        提取命令的参数描述部分

        从【参数】开始到下一个章节标记结束，提取所有参数描述

        Args:
            content: 命令内容

        Returns:
            参数描述列表，每个元素是包含参数信息的字典
        """
        # 查找【参数】标签的位置
        param_start = content.find('【参数】')
        if param_start == -1:
            return []

        # 查找【参数】后的内容
        param_section_start = param_start + 4  # 跳过【参数】
        param_text = content[param_section_start:].strip()

        # 查找参数部分的结束位置（下一个章节标记）
        end_markers = ['【视图】', '【缺省情况】', '【缺省】', '【使用指导】',
                      '【说明】', '【相关命令】', '【缺省用户角色】', '【举例】']

        param_end = -1
        for marker in end_markers:
            marker_pos = content.find(marker, param_start)
            if marker_pos != -1:
                if param_end == -1 or marker_pos < param_end:
                    param_end = marker_pos

        # 如果找到了结束位置，截取参数部分
        if param_end != -1:
            param_text = param_text[:param_end - param_section_start].strip()
        else:
            # 如果没有结束标记，限制长度
            param_text = param_text[:5000].strip()

        if not param_text:
            return []

        # 解析参数
        parameters = []
        current_param = None
        pending_keyword = None  # 用于保存待关联的关键字（如 **gateway**）
        lines = param_text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检查是否是参数行（支持多种格式）
            # 格式1: **param**：描述
            # 格式2: - param：描述
            # 格式3: param：描述
            import re

            # 格式1a：双星号包裹的关键字 + 占位符 + 冒号（在同一行）
            # 例如：**args** *args-length*：描述
            combined_param_match = re.match(r'^\*\*([^*]+)\*\*\s+\*([^*]+)\*[:：]\s*(.*)', line)
            if combined_param_match:
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 使用关键字作为参数名
                keyword = combined_param_match.group(1).strip()
                placeholder = combined_param_match.group(2).strip()
                description = combined_param_match.group(3).strip()

                current_param = {
                    'name': keyword,
                    'description': description
                }
            # 格式1b：双星号包裹的参数名（带冒号，没有占位符）
            # 例如：**compress-16**：描述
            elif re.match(r'^\*\*([^*]+)\*\*[:：]', line):
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 开始新参数
                bold_param_match = re.match(r'^\*\*([^*]+)\*\*[:：]', line)
                param_name = bold_param_match.group(1).strip()
                current_param = {
                    'name': param_name,
                    'description': line[len(f'**{param_name}**：'):].strip()
                }
            # 格式1b：双星号包裹的关键字（不带冒号，可能是组合参数的前半部分）
            elif re.match(r'^\*\*([^*]+)\*\*$', line):
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 记录待关联关键字，等待下一行的占位符
                pending_keyword = line.strip()
                current_param = None  # 清空当前参数，等待组合参数
            # 格式2：减号开头的参数
            elif re.match(r'^-\s+([\w\-]+)[:：]', line):
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 提取参数名和描述
                match = re.match(r'^-\s+([\w\-]+)[:：]\s*(.*)', line)
                if match:
                    param_name = match.group(1).strip()
                    description = match.group(2).strip()
                    current_param = {
                        'name': param_name,
                        'description': description
                    }
            # 格式3：直接开头的参数名
            elif re.match(r'^[a-zA-Z][\w\-]*[:：]', line):
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 开始新参数
                param_parts = line.split('：', 1) if '：' in line else line.split(':', 1)
                param_name = param_parts[0].strip()
                current_param = {
                    'name': param_name,
                    'description': param_parts[1].strip() if len(param_parts) > 1 else ''
                }
            # 格式4：单星号包裹的占位符参数
            # 支持多种格式：
            #   - *param-name*：描述
            #   - *param-name*&\<n-m\>：描述（修饰符在占位符外，带转义）
            elif re.match(r'^\*[^*:：]+', line):
                # 保存之前的参数
                if current_param and current_param.get('name'):
                    parameters.append(current_param)

                # 提取占位符名称和描述
                # 匹配格式：*text*：描述 或 *text*&\<n-m\>：描述
                # 使用组合正则支持两种格式
                match = re.match(r'^\*([^*]+)\*(?:(&\\?<\d+-\d+\\>)[:：]|[:：])(.*)', line)

                if match:
                    param_name = match.group(1).strip()
                    modifier = match.group(2) if len(match.groups()) >= 2 else None
                    description = match.group(3).strip() if len(match.groups()) >= 3 else ''

                    # 清理描述中的章节标记（如 【、】 等）
                    # 移除末尾的 【 开头
                    if '【' in description:
                        description = description.split('【')[0].strip()
                    # 移除其他可能的章节标记残留
                    description = re.sub(r'\s*【.*$', '', description)
                    description = description.strip()

                    # 如果有待关联的关键字，只使用关键字作为参数名
                    if pending_keyword is not None:
                        # 提取关键字名（去掉 **）
                        keyword_match = re.match(r'^\*\*([^*]+)\*\*$', pending_keyword)
                        if keyword_match:
                            keyword = keyword_match.group(1).strip()
                            # 只使用关键字作为参数名（不与占位符组合）
                            current_param = {
                                'name': keyword,
                                'description': description
                            }
                            pending_keyword = None
                        else:
                            # 无法解析关键字，直接使用占位符名
                            current_param = {
                                'name': param_name,
                                'description': description
                            }
                            pending_keyword = None
                    else:
                        # 没有待关联关键字，这是单独的占位符描述，需要提取
                        # 用于后续在 _convert_command_placeholders_for_parse 中判断是否应该跳过
                        current_param = {
                            'name': param_name,
                            'description': description
                        }
            else:
                # 继续当前参数的描述
                if current_param and 'description' in current_param:
                    # 检查是否遇到章节标记，如果是则停止追加
                    if line.startswith('【'):
                        # 遇到章节标记，不再追加
                        pass
                    elif current_param['description']:
                        # 清理当前行的章节标记
                        clean_line = line
                        if '【' in clean_line:
                            clean_line = clean_line.split('【')[0].strip()
                        current_param['description'] += ' ' + clean_line
                    else:
                        clean_line = line
                        if '【' in clean_line:
                            clean_line = clean_line.split('【')[0].strip()
                        current_param['description'] = clean_line
                elif pending_keyword is None:
                    # 没有待处理的关键字，也没有当前参数，可能是注释或其他内容
                    pass

        # 添加最后一个参数
        if current_param and current_param.get('name'):
            parameters.append(current_param)

        return parameters

    def extract_usage_guidance(self, content: str) -> str:
        """
        提取命令的使用指导部分

        从【使用指导】开始到下一个章节标记结束，提取使用指导内容

        Args:
            content: 命令内容

        Returns:
            使用指导文本，如果没有则返回空字符串
        """
        # 查找【使用指导】标签的位置
        guidance_start = content.find('【使用指导】')
        if guidance_start == -1:
            return ""

        # 查找【使用指导】后的内容
        guidance_section_start = guidance_start + 6  # 跳过【使用指导】

        # 查找使用指导部分的结束位置（下一个章节标记）
        end_markers = ['【视图】', '【缺省情况】', '【缺省】', '【参数】',
                      '【说明】', '【相关命令】', '【缺省用户角色】', '【举例】', '【命令】', '【注意事项】']

        guidance_end = -1
        for marker in end_markers:
            marker_pos = content.find(marker, guidance_start)
            if marker_pos != -1:
                if guidance_end == -1 or marker_pos < guidance_end:
                    guidance_end = marker_pos

        # 如果找到了结束位置，截取使用指导部分
        if guidance_end != -1:
            guidance_text = content[guidance_section_start:guidance_end].strip()
        else:
            # 如果没有结束标记，限制长度
            guidance_text = content[guidance_section_start:guidance_section_start + 5000].strip()

        # 清理图片链接和相关属性
        import re

        # 第一步：清理完整的图片链接 ![描述](路径){属性}
        # 匹配从 ![ 到 } 的整个图片标签，使用 re.DOTALL 使 . 匹配换行符
        full_image_pattern = r'!\[.*?\]\(.+?\)\{[^}]*\}'
        guidance_text = re.sub(full_image_pattern, '', guidance_text, flags=re.DOTALL)

        # 第二步：清理没有属性的图片链接 ![描述](路径)
        # 使用 .+? 而不是 [^\)]+ 来匹配包含转义字符的路径，使用 re.DOTALL
        simple_image_pattern = r'!\[.*?\]\(.+?\)'
        guidance_text = re.sub(simple_image_pattern, '', guidance_text, flags=re.DOTALL)

        # 第三步：清理残留的孤立属性 {width="..." height="..."}
        # 这些属性可能没有匹配到，单独清理，使用 re.DOTALL
        attr_pattern = r'\{[^}]*?(?:width=|height=)[^}]*?\}'
        guidance_text = re.sub(attr_pattern, '', guidance_text, flags=re.DOTALL)

        # 调试：检查是否还有图片链接
        remaining_images = re.findall(r'!\[.*?\]\(.+?\)', guidance_text)
        if remaining_images:
            # 如果还有图片链接，打印警告（调试用）
            import sys
            print(f"[DEBUG] Warning: {len(remaining_images)} image links remaining after cleaning", file=sys.stderr)

        # 清理文本（移除多余空格和换行）
        guidance_text = ' '.join(guidance_text.split())

        return guidance_text

    def extract_examples(self, content: str) -> str:
        """
        提取命令的举例部分

        从【举例】开始到下一个章节标记结束，提取举例内容

        Args:
            content: 命令内容

        Returns:
            举例文本，如果没有则返回空字符串
        """
        # 查找【举例】标签的位置
        example_start = content.find('【举例】')
        if example_start == -1:
            return ""

        # 查找【举例】后的内容
        example_section_start = example_start + 4  # 跳过【举例】

        # 查找举例部分的结束位置（下一个章节标记）
        end_markers = ['【视图】', '【缺省情况】', '【缺省】', '【参数】',
                      '【使用指导】', '【说明】', '【相关命令】', '【缺省用户角色】', '【命令】']

        example_end = -1
        for marker in end_markers:
            marker_pos = content.find(marker, example_start)
            if marker_pos != -1:
                if example_end == -1 or marker_pos < example_end:
                    example_end = marker_pos

        # 如果找到了结束位置，截取举例部分
        if example_end != -1:
            example_text = content[example_section_start:example_end].strip()
        else:
            # 如果没有结束标记，限制长度
            example_text = content[example_section_start:example_section_start + 10000].strip()

        # 清理文本（移除多余空格，但保留换行结构以便阅读）
        # 将连续换行压缩为单个换行
        lines = example_text.split('\n')
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)

        example_text = '\n'.join(cleaned_lines)

        return example_text

    def extract_related_commands(self, content: str) -> list:
        """
        提取命令的相关命令部分

        从【相关命令】开始到下一个章节标记结束，提取并解析相关命令列表

        Args:
            content: 命令内容

        Returns:
            相关命令列表，如果没有则返回空列表
        """
        import re

        # 查找【相关命令】标签的位置
        related_start = content.find('【相关命令】')
        if related_start == -1:
            return []

        # 查找【相关命令】后的内容（跳过【相关命令】共6个字符）
        related_section_start = related_start + 6

        # 查找相关命令部分的结束位置（下一个章节标记的开始位置）
        end_markers = ['【视图】', '【缺省情况】', '【缺省】', '【参数】',
                      '【使用指导】', '【说明】', '【举例】', '【缺省用户角色】', '【命令】']

        related_end = len(content)
        for marker in end_markers:
            marker_pos = content.find(marker, related_start + 6)  # 从【相关命令】之后开始查找
            if marker_pos != -1 and marker_pos > related_start + 6:
                if marker_pos < related_end:
                    related_end = marker_pos

        # 截取相关命令部分
        related_text = content[related_section_start:related_end].strip()

        if not related_text:
            return []

        # 解析相关命令列表
        # 支持多种格式：
        # 1. display isis
        # 2. display isis、reset isis
        # 3. display isis、reset isis、isis
        # 4. 带编号：1. display isis  2. reset isis
        # 5. 带符号：· display isis  • reset isis
        # 6. 带 Markdown 格式：**display isis**

        lines = related_text.split('\n')
        commands = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 移除常见的前缀标记（编号、符号等）
            line = re.sub(r'^[\d+\.\s、·•\-]+', '', line)
            line = line.strip()

            if not line:
                continue

            # 按分隔符分割（中文逗号、顿号、英文逗号、分号等）
            parts = re.split(r'[、,，;\n]', line)
            for part in parts:
                part = part.strip()

                # 移除编号前缀（如 "1."、"（1）"等）
                part = re.sub(r'^[\d+\.\s、·•\-（\(]+[\d）\)]*\.?\s*', '', part)
                part = part.strip()

                # 移除 Markdown 粗体标记 **xxx**
                part = re.sub(r'^\*\*(.+)\*\*$', r'\1', part)
                part = part.strip()

                if part and len(part) > 0:
                    # 过滤掉无效项
                    # 1. 只包含特殊符号的项（如 】、】 等）
                    # 2. 非命令文本（如"请参见"、"无"等）
                    # 3. 只包含括号的项
                    if (part not in ['请参见', '无', '无相关命令', '参见', '参考', '】', '】', '】'] and
                        not re.match(r'^[】\[\]（）【】\s]+$', part) and
                        len(part) > 1):  # 至少2个字符
                        commands.append(part)

        # 去重
        seen = set()
        unique_commands = []
        for cmd in commands:
            if cmd not in seen:
                seen.add(cmd)
                unique_commands.append(cmd)

        return unique_commands

    def identify_command_variants(self, command_syntax: str) -> list:
        """
        识别命令中的多个变体

        支持三种变体类型：
        0. 换行符分隔的独立命令：如"command1\ncommand2"
        1. 中文描述变体：如"普通的Locator段："、"用于16bit G-SRv6压缩的Locator段："
        2. 设备类型标记变体：如"（分布式设备－独立运行模式）"、"（集中式IRF设备）"

        Args:
            command_syntax: 原始命令语法（可能包含多个变体）

        Returns:
            变体列表，每个变体包含：
            [
                {
                    "variant_name": "普通Locator段",
                    "syntax": "locator STRING<1-63> [ ipv6-prefix ... ]"
                },
                ...
            ]
        """
        import re

        variants = []

        # 方案0：检测换行符分隔的多个独立命令（最常见的情况）
        if '\n' in command_syntax:
            # 按换行符分割，清理每个命令
            command_lines = []
            for line in command_syntax.split('\n'):
                line = line.strip()
                if line:
                    # 清理多余空格
                    line = ' '.join(line.split())
                    if line:
                        command_lines.append(line)

            # 如果有多行，且每行都是一个完整的命令（不是参数延续）
            if len(command_lines) >= 2:
                # 检查这些行是否都是独立的命令
                # 简单判断：每行都以命令关键字开头（字母、数字或某些符号）
                all_valid_commands = True
                for line in command_lines:
                    # 检查是否以常见的命令模式开头
                    # 排除以管道符、括号等参数符号开头的情况
                    if line.startswith('|') or line.startswith('[') or \
                       line.startswith(']') or line.startswith(('+', '-', '/', '\\')):
                        all_valid_commands = False
                        break

                if all_valid_commands:
                    # 每行作为一个独立的变体
                    for i, line in enumerate(command_lines, 1):
                        # 提取命令名称作为变体名
                        command_name = self._extract_command_name(line)
                        variants.append({
                            'variant_name': f'变体{i}: {command_name}',
                            'syntax': line
                        })

                    if len(variants) >= 2:
                        return variants

        # 方案1：检测设备类型标记导致的变体
        # 模式：（设备类型1）（设备类型2）... 命令1 （设备类型3）命令2 ...
        # 策略：识别"连续的设备标记 + 命令内容"的模式
        import re

        # 查找所有设备类型标记
        device_pattern = r'（([^）]+)）'
        device_matches = list(re.finditer(device_pattern, command_syntax))

        if len(device_matches) >= 2:
            # 有多个设备类型标记，可能存在变体
            # 分割策略：识别"标记块 + 命令块"的模式
            # 例如："（A）（B） cmd1 （C） cmd2" -> ["（A）（B） cmd1", "（C） cmd2"]

            variants_found = []
            i = 0
            n = len(device_matches)

            while i < n:
                # 收集从当前位置开始的连续设备类型标记
                markers = []
                start_pos = device_matches[i].start()

                # 收集连续的标记（直到遇到非标记内容）
                while i < n:
                    current_marker = device_matches[i]
                    markers.append(current_marker.group(1))

                    # 检查下一个标记是否紧跟在当前标记后面
                    if i + 1 < n:
                        next_marker = device_matches[i + 1]
                        gap = command_syntax[current_marker.end():next_marker.start()].strip()

                        # 如果间隙很短（小于5个字符），认为是连续的标记
                        if len(gap) < 5:
                            i += 1
                            continue

                    # 找到命令内容的结束位置
                    if i + 1 < n:
                        # 有下一个标记，提取到下一个标记之前
                        next_marker = device_matches[i + 1]
                        end_pos = next_marker.start()
                    else:
                        # 没有下一个标记，提取到字符串结束
                        end_pos = len(command_syntax)

                    # 提取命令内容
                    command_content = command_syntax[current_marker.end():end_pos].strip()

                    # 清理命令内容
                    command_content = ' '.join(command_content.split())

                    # 如果命令内容足够长，认为是一个有效的变体
                    if len(command_content) > 10:
                        # 构建变体名称
                        variant_name = ' + '.join(markers)

                        variants_found.append({
                            'variant_name': variant_name,
                            'syntax': command_content
                        })

                    break

                i += 1

            if len(variants_found) >= 2:
                # 成功识别出设备类型标记变体
                return variants_found

        # 方案2：检测中文描述导致的变体（原有逻辑）
        """
        识别命令中的多个变体

        Args:
            command_syntax: 原始命令语法（可能包含多个变体）

        Returns:
            变体列表，每个变体包含：
            [
                {
                    "variant_name": "普通Locator段",
                    "syntax": "locator STRING<1-63> [ ipv6-prefix ... ]"
                },
                ...
            ]
        """
        import re

        variants = []

        # 定义中文描述模式
        # 注意：必须按照更具体的模式先匹配，否则会被通用模式匹配
        description_patterns = [
            (r'(普通的[^：]+)：', 'normal'),           # 匹配 "普通的Locator段："
            (r'(用于[^：]+?的[^：]*?)：', 'type-specific'),  # 匹配 "用于16bit G-SRv6压缩的Locator段："
            (r'([^：\n]{1,20})：', 'default'),       # 通用模式：只匹配短的标题（1-20个字符，不包含换行）
        ]

        # 查找所有中文描述标记的位置
        marker_positions = []
        matched_ranges = []  # 记录已经匹配过的位置范围，避免重复

        for pattern, desc_type in description_patterns:
            for match in re.finditer(pattern, command_syntax):
                start_pos = match.start()
                end_pos = match.end()

                # 检查这个位置是否在已匹配的范围内
                is_overlapped = False
                for range_start, range_end in matched_ranges:
                    if not (end_pos <= range_start or start_pos >= range_end):
                        is_overlapped = True
                        break

                if is_overlapped:
                    continue

                marker_positions.append({
                    'pos': match.start(),
                    'end': match.end(),
                    'full_match': match.group(0),
                    'description': match.group(1),  # group(1) 包含完整的描述（包括前缀）
                    'type': desc_type
                })

                # 记录这个匹配的范围
                matched_ranges.append((start_pos, end_pos))

        # 按位置排序
        marker_positions.sort(key=lambda x: x['pos'])

        if not marker_positions:
            # 没有中文描述标记，是单一命令
            variants.append({
                'variant_name': self._extract_command_name(command_syntax),
                'syntax': command_syntax
            })
            return variants

        # 根据中文描述标记分割变体
        for i, marker in enumerate(marker_positions):
            # 提取变体名称（保留完整的中文描述，如"普通的Locator段"、"用于16bit G-SRv6压缩的Locator段"）
            variant_name = marker['description'].strip()


            # 确定变体的语法范围
            start_pos = marker['end']
            if i + 1 < len(marker_positions):
                # 有下一个标记，提取到下一个标记之前
                end_pos = marker_positions[i + 1]['pos']
                variant_syntax = command_syntax[start_pos:end_pos].strip()
            else:
                # 最后一个标记，提取到字符串结束
                variant_syntax = command_syntax[start_pos:].strip()

            # 清理变体语法（移除行首尾空格、换行）
            variant_syntax = ' '.join(variant_syntax.split())

            # 移除可能的设备类型标记（集中式设备、分布式设备等）
            device_markers = [
                '（集中式设备）', '（分布式设备－独立运行模式）',
                '（集中式IRF设备）', '（分布式设备－IRF模式）',
                '(集中式设备)', '(分布式设备－独立运行模式)',
                '(集中式IRF设备)', '(分布式设备－IRF模式)'
            ]

            for device_marker in device_markers:
                if device_marker in variant_syntax:
                    variant_syntax = variant_syntax.split(device_marker)[0].strip()
                    break

            # 添加变体
            variants.append({
                'variant_name': variant_name,
                'syntax': variant_syntax
            })

        # 如果识别失败，回退到单一命令
        if not variants:
            variants.append({
                'variant_name': self._extract_command_name(command_syntax),
                'syntax': command_syntax
            })

        return variants

    def _extract_command_name(self, syntax: str) -> str:
        """从命令语法中提取命令名称（第一个关键字）"""
        import re
        # 匹配命令名称（通常是第一个单词）
        match = re.match(r'^\s*(\w+)', syntax)
        if match:
            return match.group(1)
        return "command"

    def _generate_variant_description(self, variant_info: dict) -> str:
        """根据变体信息生成描述"""
        variant_name = variant_info.get('variant_name', '')
        return variant_name

    def extract_command_syntax(self, content: str) -> str:
        """
        从命令内容中提取完整的命令语法部分（包括所有变体）

        从【命令】开始到遇到以下任意标记前结束：
        【缺省情况】、【视图】、【参数】、【缺省】、【使用指导】、【说明】、【相关命令】

        注意：不再处理多命令变体的情况，保留完整的命令语法
        由 identify_command_variants 方法来识别和分割变体

        Args:
            content: 命令内容

        Returns:
            提取并清理后的命令语法字符串（可能包含多个变体）
        """
        # 查找【命令】标签的位置
        command_start = content.find('【命令】')
        if command_start == -1:
            return None

        # 查找所有可能的结束标记，使用最近的一个
        end_markers = [
            '【视图】', '【参数】', '【缺省情况】', '【缺省】',
            '【使用指导】', '【说明】', '【相关命令】'
        ]

        # 找到最早的结束标记
        earliest_end = -1
        for marker in end_markers:
            marker_pos = content.find(marker, command_start)
            if marker_pos != -1:
                if earliest_end == -1 or marker_pos < earliest_end:
                    earliest_end = marker_pos

        if earliest_end == -1:
            # 如果找不到明确的结束标记，提取【命令】之后的内容
            # 限制提取长度，避免包含太多无关内容
            command_end = command_start + 2000
            command_section = content[command_start:command_end]
        else:
            # 提取【命令】到最早结束标记之间的内容
            command_section = content[command_start:earliest_end]

        # 提取【命令】标签后的内容（不包含标签本身）
        command_label_end = command_section.find('】') + 1
        if command_label_end == 0:
            return None

        command_text = command_section[command_label_end:].strip()

        # 清理和格式化命令语法
        # 1. 先清理转义符号（逐行处理，保持换行结构）
        lines = []
        for line in command_text.split('\n'):
            line = line.strip()
            if line:
                # 移除转义符号
                line = line.replace('\\|', '|')
                line = line.replace('\\[', '[')
                line = line.replace('\\]', ']')
                line = line.replace('\\{', '{')
                line = line.replace('\\}', '}')
                line = line.replace('\\\\', '')
                # 删除所有剩余的反斜杠
                line = line.replace('\\', '')
                lines.append(line)

        # 2. 识别独立的命令行（每个以 ** 开头的行可能是新命令）
        # 但需要检查是否是参数延续（例如管道符号后的参数）
        command_lines = []
        for line in lines:
            # 检查是否是新的命令（以 ** 开头）
            if line.startswith('**') and not line.startswith('****'):
                # 检查前一行是否以未闭合的括号或管道符号结尾
                # 如果是，则当前行应该是前一个命令的参数继续
                is_continuation = False
                if command_lines:
                    # 获取当前累积的最后一个命令内容
                    last_command = command_lines[-1]
                    # 检查是否以未闭合的括号或管道符号结尾
                    if last_command.rstrip().endswith('[') or \
                       last_command.rstrip().endswith('|') or \
                       last_command.rstrip().endswith('| ') or \
                       '[' in last_command and ']' not in last_command.split('[', 1)[-1]:
                        is_continuation = True

                if is_continuation:
                    # 这是前一个命令的参数继续，追加空格和当前行
                    cleaned_line = line.lstrip('*').strip()
                    command_lines.append(' ' + cleaned_line)
                else:
                    # 这是一个新的独立命令
                    cleaned_line = line.lstrip('*').strip()
                    # 如果已经有命令行，先添加换行符
                    if command_lines:
                        command_lines.append('\n')
                    command_lines.append(cleaned_line)
            elif command_lines:
                # 这是参数或选项，追加到当前命令行
                command_lines.append(' ' + line)
            else:
                # 第一个命令行（可能没有 ** 标记）
                command_lines.append(line)

        # 合并为完整的命令语法（用换行符分隔不同的命令）
        command_syntax = ''.join(command_lines)

        # 3. 只做基本的清理
        # 清理粗体标记
        command_syntax = command_syntax.replace('**', '')

        # 清理多余空格，但保留换行符
        import re
        # 先按行处理，清理每行内的多余空格
        lines = command_syntax.split('\n')
        cleaned_lines = [re.sub(r'\s+', ' ', line).strip() for line in lines]
        command_syntax = '\n'.join(cleaned_lines).strip()

        return command_syntax if command_syntax else None

    def _convert_command_placeholders_for_parse(self, command_syntax: str, parameters_desc: list) -> tuple:
        """
        转换命令占位符为 CommandParse 和 ParametersParse 支持的格式

        Args:
            command_syntax: 原始命令语法（可能包含 *placeholder* 格式）
            parameters_desc: 从【参数】部分提取的参数描述列表

        Returns:
            (converted_command, placeholder_mappings) - 转换后的命令和占位符映射
        """
        import re

        result = command_syntax
        placeholder_mappings = {}

        # 识别所有的斜体占位符 *xxx*
        # 但要排除双星号关键字 **xxx**，使用负向后查找
        # 匹配 *xxx* 但不匹配 **xxx** 中的部分
        placeholder_pattern = r'(?<!\*)\*([^*]+)\*(?!\*)'
        placeholders = re.findall(placeholder_pattern, result)

        processed = set()

        # 参数类型推断映射（基于占位符名称关键词）
        # 使用 ParametersParse 支持的类型
        type_keywords = {
            'INTEGER': ['acl', 'number', 'count', 'index', 'id', 'port', 'priority', 'level'],
            'X.X.X.X': ['ipv4', 'ip-address', 'network', 'mask'],
            'X:X::X:X': ['ipv6', 'ip6-address'],
            'H-H-H': ['mac', 'mac-address'],
            'TIME': ['time', 'timestamp'],
            'DATE': ['date'],
            'TEXT': ['text', 'description', 'name'],
        }

        for placeholder in placeholders:
            if placeholder in processed:
                continue

            # 清理占位符名称（保持原格式用于匹配）
            clean_name = placeholder.strip()

            # 过滤掉明显错误的占位符（在清理前检查原始值）
            # 1. 原始占位符包含 [ 或 ] 的（说明匹配到了双星号关键字的边缘）
            # 2. 原始占位符前后有空格的（说明匹配到了关键字的一部分）
            # 3. 清理后包含关键字后缀的（如 " next-wlib "）
            if ('[' in placeholder or ']' in placeholder or
                placeholder.startswith(' ') or placeholder.endswith(' ') or
                not clean_name or
                clean_name.isspace() or
                re.match(r'.*\s+(next|compress|coc|wlib|static)\s*$', clean_name.lower())):
                processed.add(placeholder)
                continue

            lower_name = clean_name.lower()

            # 跳过明显的关键字（如 export, import, advertise 等）
            # 但保留包含连字符的占位符（如 ip-address, mask-length 等）
            # 如果在 parameters_desc 中有描述，说明是参数而不是关键字，不应该跳过
            has_hyphen = '-' in placeholder
            has_description = any(p.get('name', '').lower() == lower_name for p in parameters_desc)

            # 关键字过滤规则：小写、短、无数字、无连字符、无描述
            if (clean_name.islower() and
                len(clean_name) <= 10 and
                not any(c.isdigit() for c in clean_name) and
                not has_hyphen and
                not has_description):
                processed.add(placeholder)
                continue

            # 使用类型推断映射确定参数类型
            param_type = "STRING"  # 默认类型
            for type_name, keywords in type_keywords.items():
                if any(keyword in lower_name for keyword in keywords):
                    param_type = type_name
                    break

            # 特殊处理：如果名称中包含 "ipv4" 或 "ipv6"，确保类型匹配
            if 'ipv4' in lower_name and param_type == 'X:X::X:X':
                param_type = 'X.X.X.X'
            elif 'ipv6' in lower_name and param_type == 'X.X.X.X':
                param_type = 'X:X::X:X'

            # 构建转换后的占位符（使用 ParametersParse 支持的格式）
            if param_type in ["X.X.X.X", "X:X::X:X", "H-H-H"]:
                # 为相同类型的占位符添加名称后缀以保持唯一性
                # 格式: TYPE<name>，如 X.X.X.X<ip-address>
                # 这样 CommandParse 可以区分不同名称但类型相同的占位符
                converted = f"{param_type}<{placeholder}>"
            elif param_type == "INTEGER":
                # 为整数类型添加合理的默认范围
                if any(x in lower_name for x in ['acl', 'number']):
                    converted = "INTEGER<2000-3999>"
                else:
                    converted = "INTEGER<1-65535>"
            else:
                # 字符串类型添加默认长度范围
                converted = "STRING<1-63>"

            # 记录映射关系
            placeholder_mappings[placeholder] = {
                'original': f'*{placeholder}*',
                'converted': converted,
                'type': param_type
            }

            # 执行替换（确保精确匹配）
            original_placeholder = f'*{placeholder}*'
            result = result.replace(original_placeholder, converted)
            processed.add(placeholder)

        return result, placeholder_mappings

    def _extract_available_parameters(self, param_parser: ParametersParse, placeholder_mappings: dict, parameters_desc: list) -> list:
        """
        从 ParametersParse 实例和 parameters_desc 提取 available_parameters 格式的参数列表

        使用 placeholder_mappings 中的原始占位符名称，避免 ParametersParse 简化名称导致的信息丢失

        Args:
            param_parser: 已解析的 ParametersParse 实例
            placeholder_mappings: 占位符映射字典（用于获取原始占位符名称）
            parameters_desc: 参数描述列表（从【参数】部分提取）

        Returns:
            available_parameters 格式的参数列表
        """
        # 构建 param_name -> description 的映射
        desc_map = {}
        for param in parameters_desc:
            param_name = param.get('name', '')
            description = param.get('description', '')
            if param_name:
                # 保持参数名原始格式，只转小写用于匹配
                normalized_name = param_name.lower()
                desc_map[normalized_name] = description

        available_params = []
        processed_names = set()

        # 1. 遍历 placeholder_mappings，使用原始占位符名称
        # 这样可以避免 ParametersParse 简化名称导致的信息丢失
        # 例如：*locator-name* 会被解析为 locator，但我们希望保留 locator-name
        for orig_placeholder, mapping in placeholder_mappings.items():
            # 获取转换后的语法名称
            converted_name = mapping['converted']

            # 从 param_parser.parameters 中找到对应的参数信息（type, min, max）
            param_info = None
            for parsed_param in param_parser.parameters:
                parsed_name = parsed_param.get('name', '')
                # 检查是否匹配（converted_name 可能在 parsed_name 中，或相反）
                if converted_name in parsed_name or parsed_name in converted_name:
                    param_info = parsed_param
                    break

            # 提取类型和范围
            if param_info:
                param_type = param_info.get('type', 'STRING')
                param_min = param_info.get('min')
                param_max = param_info.get('max')
            else:
                # 未找到，使用默认值
                param_type = 'STRING'
                param_min = None
                param_max = None

            # 从 desc_map 获取描述（使用原始占位符名称）
            lookup_key = orig_placeholder.lower()
            description = desc_map.get(lookup_key, '')

            # 如果直接匹配失败，尝试智能映射
            if not description:
                # 映射规则1：去掉 -length 后缀
                # 例如：args-length -> args, static-length -> static
                if lookup_key.endswith('-length'):
                    base_key = lookup_key[:-7]  # 去掉 '-length'
                    if base_key in desc_map:
                        description = desc_map[base_key]

                # 映射规则2：处理复合占位符（如 ipv6-address prefix-length）
                # 尝试在描述中搜索占位符（即使规则1已尝试）
                if not description and ' ' in lookup_key:
                    # 提取第一个单词作为关键字
                    first_word = lookup_key.split()[0]
                    if first_word in desc_map:
                        description = desc_map[first_word]
                    # 或者尝试从 parameters_desc 的描述中查找包含占位符的说明
                    else:
                        for param_name, param_desc in desc_map.items():
                            # 检查描述中是否包含占位符的变体
                            if orig_placeholder.lower() in param_desc.lower():
                                description = param_desc
                                break

            available_params.append({
                'name': orig_placeholder,  # 使用原始占位符名称
                'type': param_type,
                'min': param_min,
                'max': param_max,
                'description': description
            })

            processed_names.add(lookup_key)

        # 2. 从 parameters_desc 提取关键字参数（不在 placeholder_mappings 中的）
        for param in parameters_desc:
            param_name = param.get('name', '')
            if not param_name:
                continue

            # 用于描述匹配的标准化名称（只转小写）
            normalized_name = param_name.lower()

            # 跳过已处理的参数
            if normalized_name in processed_names:
                continue

            # 添加关键字参数，保持原始格式
            available_params.append({
                'name': param_name,  # 使用原始名称
                'type': 'KEYWORD',
                'min': None,
                'max': None,
                'description': param.get('description', '')
            })

            processed_names.add(normalized_name)

        return available_params

    def _analyze_single_variant(self, variant_info: dict, parameters_desc: list) -> dict:
        """
        分析单个命令变体的参数组合

        Args:
            variant_info: 变体信息字典，包含 variant_name, description, syntax
            parameters_desc: 参数描述列表（从【参数】部分提取）

        Returns:
            包含该变体分析结果的字典 {
                "variant_name": str,
                "syntax": str,
                "converted_syntax": str,
                "combination_info": {
                    "has_parameters": bool,
                    "combination_count": int,
                    "combinations": list,
                    "parse_status": str,
                    "available_parameters": list
                },
                "placeholder_mappings": dict
            }
        """
        variant_syntax = variant_info.get('syntax', '')

        # 转换占位符为解析器支持的格式
        converted_syntax, placeholder_mappings = self._convert_command_placeholders_for_parse(
            variant_syntax, parameters_desc
        )

        # 创建 ParametersParse 实例
        param_parser = None
        if converted_syntax:
            try:
                param_parser = ParametersParse(converted_syntax, auto=True)
            except Exception:
                pass

        # 初始化组合信息
        combination_info = {
            "has_parameters": False,
            "combination_count": 0,
            "combinations": [],
            "parse_status": "not_parsed",
            "available_parameters": []
        }

        if not variant_syntax:
            return {
                "variant_name": variant_info.get('variant_name', ''),
                "syntax": variant_syntax,
                "converted_syntax": converted_syntax,
                "combination_info": combination_info,
                "placeholder_mappings": placeholder_mappings
            }

        # 防护措施：检查命令复杂度
        if len(converted_syntax) > 2000:
            combination_info["parse_status"] = "skipped"
            combination_info["skip_reason"] = "command_too_long"
            return {
                "variant_name": variant_info.get('variant_name', ''),
                "syntax": variant_syntax,
                "converted_syntax": converted_syntax,
                "combination_info": combination_info,
                "placeholder_mappings": placeholder_mappings
            }

        try:
            parser = CommandParse(converted_syntax, threshold=20000, auto_flag=True)
            parts = parser.parts

            # 检查是否包含参数占位符
            def _check_params(obj):
                if isinstance(obj, str):
                    return CommandParse.is_param_placeholder(obj)
                elif isinstance(obj, dict):
                    return any(_check_params(v) for v in obj.values())
                elif isinstance(obj, list):
                    return any(_check_params(item) for item in obj)
                return False

            has_params = any(_check_params(part) for part in parts)
            combination_info["has_parameters"] = has_params

            # 计算组合数
            use_strict = True
            count = parser.count_combinations(parts, strict=use_strict)
            combination_info["combination_count"] = count

            MAX_COMBINATIONS_FOR_FULL_LIST = 100

            # 临时提高阈值以生成组合示例
            original_threshold = parser.threshold
            parser.threshold = max(count + 1, 20000)
            _, combinations = parser.generate_combinations(strict=use_strict)
            parser.threshold = original_threshold

            if count > MAX_COMBINATIONS_FOR_FULL_LIST:
                sample_combinations = combinations[:MAX_COMBINATIONS_FOR_FULL_LIST]
                combination_info["combinations"] = sample_combinations
                combination_info["combinations_partial"] = True
                combination_info["total_combinations"] = count
                combination_info["sample_size"] = len(sample_combinations)
            else:
                combination_info["combinations"] = combinations

            # 清理组合中的占位符格式
            import re
            cleaned_combinations = []
            for combo in combination_info["combinations"]:
                cleaned_combo = combo
                cleaned_combo = re.sub(r'X\.X\.X\.X<([\w\-]+)>', r'*\1*', cleaned_combo)
                cleaned_combo = re.sub(r'X:X::X:X<([\w\-]+)>', r'*\1*', cleaned_combo)
                cleaned_combo = re.sub(r'H-H-H<([\w\-]+)>', r'*\1*', cleaned_combo)
                cleaned_combo = re.sub(r'STRING<\d+-\d+><([\w\-]+)>', r'*\1*', cleaned_combo)
                cleaned_combo = re.sub(r'INTEGER<\d+-\d+><([\w\-]+)>', r'*\1*', cleaned_combo)
                cleaned_combinations.append(cleaned_combo)
            combination_info["combinations"] = cleaned_combinations

            combination_info["parse_status"] = "success"

            # 提取 available_parameters
            try:
                combination_info["available_parameters"] = self._extract_available_parameters(
                    param_parser, placeholder_mappings, parameters_desc
                )
            except Exception as param_err:
                combination_info["parameter_parse_error"] = str(param_err)

        except Exception as e:
            combination_info["parse_error"] = str(e)
            combination_info["parse_status"] = "parse_error"

        return {
            "variant_name": variant_info.get('variant_name', ''),
            "syntax": variant_syntax,
            "converted_syntax": converted_syntax,
            "combination_info": combination_info,
            "placeholder_mappings": placeholder_mappings
        }

    def analyze_command_combinations(self, command_name: str, content: str) -> tuple:
        """
        分析命令的参数组合情况（支持多变体命令）

        Args:
            command_name: 命令名称
            content: 命令内容（可能包含完整的命令行语法）

        Returns:
            (variant_analysis, raw_command_syntax)
            variant_analysis: 包含变体分析信息的字典 {
                "has_variants": bool,
                "total_variants": int,
                "variants": [
                    {
                        "variant_name": str,
                        "syntax": str,
                        "converted_syntax": str,
                        "combination_info": {
                            "has_parameters": bool,
                            "combination_count": int,
                            "combinations": list,
                            "parse_status": str,
                            "available_parameters": list
                        },
                        "placeholder_mappings": dict
                    }
                ]
            }
            raw_command_syntax: 原始命令语法（可能包含多个变体）
        """
        # 尝试从 content 中提取完整的命令行语法
        command_syntax = self.extract_command_syntax(content)

        if not command_syntax:
            # 如果提取失败，尝试使用命令名作为基础
            command_syntax = command_name

        raw_command_syntax = command_syntax

        # 提取参数描述（用于匹配参数描述信息）
        parameters_desc = self.extract_parameters(content)

        # 识别命令变体
        variants = self.identify_command_variants(command_syntax)

        # 分析每个变体
        analyzed_variants = []
        for variant in variants:
            analyzed_variant = self._analyze_single_variant(variant, parameters_desc)
            analyzed_variants.append(analyzed_variant)

        # 构建返回结果
        variant_analysis = {
            "has_variants": len(analyzed_variants) > 1,
            "total_variants": len(analyzed_variants),
            "variants": analyzed_variants
        }

        return variant_analysis, raw_command_syntax
    

    # ========== 公共接口方法（供 search_h3c.py 调用） ==========

    def extract_display_info_table(self, content: str, command_name: str) -> list:
        """
        提取 display 命令的显示信息描述表

        对于 display 类命令，提取命令显示信息描述表中的字段说明
        支持两种格式：
        1. Markdown 格式：| 字段 | 描述 |
        2. 纯文本格式：字段和描述用空格分隔

        Args:
            content: 命令内容
            command_name: 命令名称

        Returns:
            显示信息字段列表，每个元素包含字段名和描述：
            [
                {
                    "field": "IP address",
                    "description": "ARP表项的IP地址"
                },
                ...
            ]
        """
        # 只处理 display 类命令
        if not self.identify_command_type(command_name) == "display":
            return []

        # 查找显示信息描述表的模式
        # 格式：{数字}.  display命令显示信息描述表
        table_pattern = r'\d+\.\s+{}命令显示信息描述表'.format(re.escape(command_name.replace('display ', '')))
        table_match = re.search(table_pattern, content)

        if not table_match:
            # 尝试更宽松的模式
            table_pattern = r'命令显示信息描述表'
            table_match = re.search(table_pattern, content)

            if not table_match:
                return []

        table_start = table_match.end()

        # 查找表格结束位置（到下一个章节标记）
        end_markers = ['【相关命令】', '【举例】', '【命令】', r'^#{1,3}\s+']

        table_end = -1
        for marker in end_markers:
            if marker.startswith('^'):
                # 正则表达式标记
                marker_pos = re.search(marker, content[table_start:], re.MULTILINE)
                if marker_pos:
                    actual_pos = table_start + marker_pos.start()
                else:
                    continue
            else:
                marker_pos = content.find(marker, table_start)
                if marker_pos == -1:
                    continue
                actual_pos = marker_pos

            if table_end == -1 or actual_pos < table_end:
                table_end = actual_pos

        # 如果没有找到结束标记，限制提取长度（增加到50000字符）
        if table_end == -1:
            table_end = table_start + 50000

        # 提取表格内容
        table_content = content[table_start:table_end]

        # 先尝试解析 Markdown 格式，如果失败则尝试纯文本格式
        fields = self._parse_markdown_table(table_content)

        if not fields:
            # 如果 Markdown 格式解析失败，尝试纯文本格式
            fields = self._parse_plain_text_table(table_content)

        # 清理所有描述中的多余空格，但保留换行
        for field in fields:
            lines_desc = field['description'].split('\n')
            cleaned_lines = [' '.join(line.split()) if line.strip() else '' for line in lines_desc]
            field['description'] = '\n'.join(cleaned_lines).strip()

        return fields

    def _parse_markdown_table(self, table_content: str) -> list:
        """
        解析 Markdown 格式的表格（使用 | 分隔符）

        表格格式：
        | 字段 | 描述 |
        |------|------|
        | xxx  | xxx  |
        | xxx  |      | (字段名跨行)
        |      | xxx  | (描述跨行)
        """
        fields = []
        lines = table_content.split('\n')

        in_table = False
        separator_seen = False

        for i, line in enumerate(lines):
            line = line.strip()

            # 跳过空行
            if not line:
                continue

            # 检测表格分隔线（如 "+=====" 或 "|------"）
            if re.match(r'^[\+|][\-=\+]+[\+|]?$', line):
                separator_seen = True
                continue

            # 解析表格行
            if line.startswith('|') and line.endswith('|'):
                # 分割单元格
                cells = [cell.strip() for cell in line.split('|')[1:-1]]

                if len(cells) >= 2:
                    field_name = cells[0].strip()
                    field_desc = cells[1].strip()

                    # 跳过表头
                    if '字段' in field_name and '描述' in field_desc:
                        in_table = True
                        separator_seen = False
                        continue

                    # 跳过分隔线之后的第一行之前的内容
                    if in_table and separator_seen:
                        # 情况1：字段名和描述都不为空
                        if field_name and field_desc:
                            # 清理字段名中的多余空格
                            field_name = ' '.join(field_name.split())
                            # 创建新字段
                            fields.append({
                                "field": field_name,
                                "description": field_desc
                            })

                        # 情况2：字段名不为空，描述为空（字段名跨行）
                        elif field_name and not field_desc:
                            # 追加到上一个字段的字段名
                            if fields:
                                fields[-1]["field"] += ' ' + field_name
                                # 清理多余空格
                                fields[-1]["field"] = ' '.join(fields[-1]["field"].split())

                        # 情况3：字段名为空，描述不为空（描述跨行）
                        elif not field_name and field_desc:
                            # 追加到上一个字段的描述
                            if fields:
                                fields[-1]["description"] += '\n' + field_desc

        return fields

    def _parse_plain_text_table(self, table_content: str) -> list:
        """
        解析纯文本格式的表格（使用空格分隔）

        表格格式：
        -----------------------------------------------------------------------
        字段                     描述
        ------------------------ ----------------------------------------------
        Interface                三层接口名称
        IPv4 address             表项IPv4地址
        MAC address              表项MAC地址
        ...
        -----------------------------------------------------------------------
        """
        fields = []
        lines = table_content.split('\n')

        # 解析状态
        state = 'searching'  # searching: 查找表头, parsing: 解析数据, done: 完成
        header_col1_end = -1  # 第一列（字段名）的结束位置

        for line in lines:
            original_line = line
            line = line.rstrip()

            # 状态1：查找表头
            if state == 'searching':
                # 检测表格分隔线
                if re.match(r'^[\-]{10,}$', line):
                    continue

                # 检测表头行（包含"字段"和"描述"）
                if '字段' in line and '描述' in line:
                    # 找到"字段"和"描述"的分界位置
                    field_pos = line.find('字段')
                    desc_pos = line.find('描述')

                    if field_pos >= 0 and desc_pos > field_pos:
                        # 计算第一列的结束位置（取"描述"的位置）
                        header_col1_end = desc_pos - 2  # 稍微往左移一点
                        state = 'parsing'
                    continue

            # 状态2：解析数据行
            elif state == 'parsing':
                # 检测表格结束分隔线（20个以上的-）
                if re.match(r'^[\-]{20,}$', line):
                    state = 'done'
                    break

                # 跳过空行
                if not line.strip():
                    continue

                # 跳过表头下方的分隔线（可能是较短的）
                if re.match(r'^[\-]{10,}$', line):
                    continue

                # 解析数据行
                if header_col1_end > 0 and len(line) > header_col1_end:
                    # 按照表头分界位置分割
                    field_name = line[:header_col1_end].strip()
                    field_desc = line[header_col1_end:].strip()

                    # 只有当字段名和描述都不为空，且不包含特殊字符时才添加
                    if field_name and field_desc:
                        # 过滤掉分隔线行
                        if re.match(r'^[\-]+$', field_name):
                            continue
                        # 过滤掉表头行本身
                        if field_name.startswith('字段'):
                            continue
                        fields.append({
                            "field": field_name,
                            "description": field_desc
                        })

            # 状态3：完成
            elif state == 'done':
                break

        return fields

    @staticmethod
    def extract_all_from_cmd_ke(content: str, command_name: str) -> Dict[str, Any]:
        """
        从 cmd_ke 内容中提取所有结构化信息（统一数组格式）

        Args:
            content: 命令的完整 content 字段
            command_name: 命令名称（如 "ospf cost"）

        Returns:
            包含所有提取信息的字典 {
                "command_name": str,
                "command_syntax": str,
                "view": str,
                "usage_notes": list,
                "examples": list,
                "related_commands": list,
                "parameters": list,
                "display_info_table": list,  # display 命令显示信息描述表
                "variant_analysis": {
                    "has_variants": bool,
                    "total_variants": int,
                    "variants": [
                        {
                            "variant_name": str,
                            "syntax": str,
                            "converted_syntax": str,
                            "combination_info": {
                                "has_parameters": bool,
                                "combination_count": int,
                                "combinations": list,
                                "parse_status": str,
                                "available_parameters": list
                            },
                            "placeholder_mappings": dict
                        }
                    ]
                },
                "raw_content": str
            }
        """
        extractor = PressContentExtractor()

        # 提取各个部分
        view = extractor.extract_view(content)
        usage_notes = extractor.extract_usage_guidance(content)
        examples = extractor.extract_examples(content)
        related_commands = extractor.extract_related_commands(content)
        parameters = extractor.extract_parameters(content)

        # 提取 display 命令显示信息描述表（仅 display 类命令）
        display_info_table = extractor.extract_display_info_table(content, command_name)

        # 分析命令组合（支持多变体）
        variant_analysis, raw_command_syntax = extractor.analyze_command_combinations(command_name, content)

        return {
            # 提取的信息
            "view": view,
            "usage_notes": usage_notes,
            "examples": examples,
            "related_commands": related_commands,
            "parameters": parameters,
            "display_info_table": display_info_table,  # 新增字段

            # 命令变体分析（统一数组格式）
            "variant_analysis": variant_analysis,

            # 原始内容
            "raw_content": content
        }


# 导出
__all__ = ["PressContentExtractor"]
