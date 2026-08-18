#!/usr/bin/env python3
"""
v9_press_example 内容提取器

从组网配置示例中提取结构化信息，用于测试背景生成。

AI_FingerPrint_UUID: 20260506-ruFhcM04
"""

import re
import os
from pathlib import Path
from typing import Dict, List, Any, Optional


class PressExampleExtractor:
    """Press 组网配置示例提取器"""

    def __init__(self, press_root: str = None):
        """
        初始化提取器

        Args:
            press_root: Press 文档根目录路径（用于图片路径转换）
        """
        if press_root:
            self.press_root = Path(press_root)
        else:
            # 默认从当前目录向上查找 press 目录
            # 脚本在 skills/h3c-knowledge-query/scripts/utils/ 下
            # 项目根目录在向上 4 级
            current_dir = Path(__file__).parent.absolute()
            self.press_root = current_dir.parent.parent.parent.parent / 'press'

    def fix_image_paths(self, content: str) -> str:
        """
        修复内容中的图片路径

        将 Windows 绝对路径转换为 Linux 相对路径

        Args:
            content: 原始内容

        Returns:
            修复后的内容
        """
        if not self.press_root.exists():
            # press 目录不存在，返回原内容
            return content

        # 匹配图片标记：![alt](path){width="..." height="..."}
        pattern = r'!\[([^\]]*)\]\(([^)]+\.(?:emf|wmf|png|jpg|jpeg|gif|svg))\)(\s*\{[^}]*\})?'

        def replace_image_path(match):
            alt_text = match.group(1)  # 图片描述
            image_path = match.group(2)  # 图片路径
            attributes = match.group(3) or ''  # 宽高属性

            # 处理 Windows 路径
            if 'D:' in image_path or 'Documents\\press文档' in image_path:
                # 提取相对路径
                if 'V9B88_MD' in image_path:
                    # 从 V9B88_MD 开始提取
                    v9b_idx = image_path.find('V9B88_MD')
                    relative_path = image_path[v9b_idx + len('V9B88_MD\\'):].replace('\\', '/')
                elif 'press文档' in image_path:
                    # 从 press文档 之后提取
                    press_idx = image_path.find('press文档')
                    relative_path = image_path[press_idx + len('press文档\\'):].replace('\\', '/')
                else:
                    # 其他情况，直接替换路径分隔符
                    relative_path = image_path.replace('\\', '/').split('/')[-1]
                    # 如果只剩文件名，尝试放在 media 目录下
                    if '.' in relative_path and '/' not in relative_path:
                        relative_path = f"media/{relative_path}"

                # 构建完整路径
                linux_path = self.press_root / relative_path

                # 检查文件是否存在，如果不存在，尝试其他路径
                if not linux_path.exists():
                    # 尝试只使用文件名
                    filename = Path(image_path).name
                    # 尝试在 media 目录下
                    linux_path = self.press_root / "media" / filename

                # 转换为字符串路径
                linux_path_str = str(linux_path)

                # 生成新的图片标记（不包含宽高属性）
                return f'![{alt_text}]({linux_path_str})'

            # 处理已经是 Linux 路径的情况
            elif image_path.startswith('/'):
                # 已经是绝对路径，保持不变
                return match.group(0)

            # 其他情况，保持原样
            return match.group(0)

        # 替换所有图片路径
        fixed_content = re.sub(pattern, replace_image_path, content, flags=re.DOTALL)

        return fixed_content

    def extract_network_requirements(self, content: str) -> str:
        """提取组网需求"""
        if '#### 组网需求' in content:
            match = re.search(
                r'#### 组网需求\n(.*?)(?=####|$)',
                content,
                re.DOTALL
            )
            if match:
                return match.group(1).strip()
        return ""

    def extract_config_steps(self, content: str) -> List[Dict[str, Any]]:
        """提取配置步骤

        提取逻辑：
        - 按"注释到下一个注释之间"进行分组
        - 每组内的所有命令合并为一个 command 字段（用换行符连接）
        - 注释作为该组的 comment 字段
        - 不区分通用命令和具体命令，所有命令一视同仁
        """
        steps = []

        if '#### 配置步骤' in content:
            match = re.search(
                r'#### 配置步骤\n(.*?)(?=####|$)',
                content,
                re.DOTALL
            )
            if match:
                config_section = match.group(1)
                lines = config_section.split('\n')

                current_device = None
                current_comment = ""
                current_commands = []  # 当前注释组的所有命令

                for line in lines:
                    line_stripped = line.rstrip()
                    if not line_stripped:
                        continue

                    # 提取注释（遇到新注释，保存上一组）
                    if line_stripped.startswith(r'\#'):
                        # 保存上一组
                        if current_commands:
                            # 合并当前组的所有命令
                            merged_command = '\n'.join([cmd for device, cmd in current_commands])
                            # 使用第一个命令的设备名
                            first_device = current_commands[0][0] if current_commands else current_device
                            steps.append({
                                "device": first_device if first_device else current_device,
                                "command": merged_command,
                                "comment": current_comment
                            })

                        # 开始新组
                        current_comment = line_stripped[2:].strip()
                        current_commands = []
                        continue

                    # 提取设备提示符格式: \<Device\> command
                    if line_stripped.startswith(r'\<') and r'\>' in line_stripped:
                        end = line_stripped.find(r'\>')
                        if end > 0:
                            device = line_stripped[2:end]
                            command = line_stripped[end+2:].strip()
                            current_device = device
                            current_commands.append((device, command))
                            continue

                    # 提取视图命令格式: \[Device\] command
                    if line_stripped.startswith(r'\[') and r'\]' in line_stripped:
                        end = line_stripped.find(r'\]')
                        if end > 0:
                            device = line_stripped[2:end]
                            command = line_stripped[end+2:].strip()
                            device = device if current_device else device
                            current_commands.append((device, command))
                            continue

                # 保存最后一组
                if current_commands:
                    merged_command = '\n'.join([cmd for device, cmd in current_commands])
                    first_device = current_commands[0][0] if current_commands else current_device
                    steps.append({
                        "device": first_device if first_device else current_device,
                        "command": merged_command,
                        "comment": current_comment
                    })

        return steps

    def _extract_command(self, line: str) -> tuple:
        """从一行中提取设备和命令"""
        # 提取设备提示符格式: \<Device\> command
        if line.startswith(r'\<') and r'\>' in line:
            end = line.find(r'\>')
            if end > 0:
                device = line[2:end]
                command = line[end+2:].strip()
                return device, command

        # 提取视图命令格式: \[Device\] command
        if line.startswith(r'\[') and r'\]' in line:
            end = line.find(r'\]')
            if end > 0:
                device = line[2:end]
                command = line[end+2:].strip()
                return device, command

        return None, ""

    def extract_verification(self, content: str) -> str:
        """提取验证方法"""
        if '#### 验证配置' in content:
            match = re.search(
                r'#### 验证配置\n(.*?)(?=####|$)',
                content,
                re.DOTALL
            )
            if match:
                return match.group(1).strip()
        return ""

    def extract_topology_info(self, content: str) -> Dict[str, Any]:
        """提取拓扑信息"""
        topology = {
            "has_topology": False,
            "description": "",
            "devices": [],
            "image_path": ""  # 新增：拓扑图片路径
        }

        if '#### 组网图' in content:
            topology["has_topology"] = True

            title_match = re.search(
                r'#### 组网图\n(\d+\.\s+([^\n]+))',
                content
            )
            if title_match:
                topology["description"] = title_match.group(2)

            # 提取图片路径
            # 匹配图片标记：![alt](path)
            image_pattern = r'!\[([^\]]*)\]\(([^)]+\.(?:emf|wmf|png|jpg|jpeg|gif|svg))\)'
            image_match = re.search(image_pattern, content[content.find('#### 组网图'):content.find('#### 组网图') + 500])

            if image_match:
                original_path = image_match.group(2)

                # 如果是 Windows 路径，进行转换
                if 'D:' in original_path or 'Documents\\press文档' in original_path:
                    if 'V9B88_MD' in original_path:
                        v9b_idx = original_path.find('V9B88_MD')
                        relative_path = original_path[v9b_idx + len('V9B88_MD\\'):].replace('\\', '/')
                    elif 'press文档' in original_path:
                        press_idx = original_path.find('press文档')
                        relative_path = original_path[press_idx + len('press文档\\'):].replace('\\', '/')
                    else:
                        relative_path = original_path.replace('\\', '/').split('/')[-1]
                        if '.' in relative_path and '/' not in relative_path:
                            relative_path = f"media/{relative_path}"

                    # 构建完整路径
                    linux_path = self.press_root / relative_path

                    # 检查文件是否存在
                    if not linux_path.exists():
                        filename = Path(original_path).name
                        linux_path = self.press_root / "media" / filename

                    topology["image_path"] = str(linux_path)
                elif original_path.startswith('/'):
                    # 已经是 Linux 绝对路径
                    topology["image_path"] = original_path
                else:
                    topology["image_path"] = original_path

        return topology

    def extract_all(self, content: str) -> Dict[str, Any]:
        """提取所有结构化信息

        Args:
            content: 原始内容

        Returns:
            包含所有结构化信息的字典，并修复图片路径
        """
        # 先修复图片路径
        fixed_content = self.fix_image_paths(content)

        return {
            "network_requirements": self.extract_network_requirements(fixed_content),
            "config_steps": self.extract_config_steps(fixed_content),
            "verification": self.extract_verification(fixed_content),
            "topology": self.extract_topology_info(fixed_content),
            "raw_content": fixed_content  # 使用修复后的内容
        }


def extract_press_example(content: str, press_root: str = None) -> Dict[str, Any]:
    """
    提取 Press 组网示例的结构化信息

    Args:
        content: 原始内容
        press_root: Press 文档根目录路径（用于图片路径转换）

    Returns:
        包含所有结构化信息的字典
    """
    extractor = PressExampleExtractor(press_root=press_root)
    return extractor.extract_all(content)
