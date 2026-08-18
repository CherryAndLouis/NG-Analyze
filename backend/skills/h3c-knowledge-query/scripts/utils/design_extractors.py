#!/usr/bin/env python3
"""
Design KE 内容提取器

从 design_ke 知识库中提取结构化信息，用于测试设计参考



AI_FingerPrint_UUID: 20260507-Pet6Kf29
"""

import re
from typing import Dict, List, Any
from dataclasses import dataclass


@dataclass
class DesignTestAnalysis:
    """设计测试分析"""
    title: str
    feature_name: str  # 功能名称
    author: str  # KE作者
    test_points: List[Dict]  # 测试点列表
    constraints: List[str]  # 约束条件
    raw_content: str  # 原始内容


class DesignKEExtractor:
    """Design KE 内容提取器"""

    def __init__(self):
        self.results = {}

    def extract_feature_name(self, content: str) -> str:
        """
        提取功能名称

        Args:
            content: 原始内容

        Returns:
            功能名称
        """
        # 方法1: 从一级标题中提取 (# XXXX功能测试分析)
        match = re.search(r'#\s+(.+?)功能测试分析', content)
        if match:
            return match.group(1).strip()

        # 方法2: 从第一个二级标题中提取
        match = re.search(r'##\s+\d+\.\s+(.+?)业务介绍', content)
        if match:
            return match.group(1).strip()

        # 方法3: 从 "KE名" 中提取
        match = re.search(r'KE名:\s*(.+?)(?:\n|\r\n|$)', content)
        if match:
            return match.group(1).strip()

        # 方法4: 从功能介绍中提取
        match = re.search(r'1\.\s*\*\*(.+?)功能介绍\*\*', content)
        if match:
            return match.group(1).strip()

        return ""

    def extract_author(self, content: str) -> str:
        """
        提取 KE 作者

        Args:
            content: 原始内容

        Returns:
            作者信息
        """
        # 方法1: 查找 "KE作者" 章节
        pattern = r'\*\*KE作者\*\*\s*\n\s*-?\s*作者[:：]\s*([^\n]+)'
        match = re.search(pattern, content)
        if match:
            return match.group(1).strip()

        # 方法2: 查找 "作者:" 标识符
        pattern = r'作者[:：]\s*([^\n]+)'
        match = re.search(pattern, content)
        if match:
            author = match.group(1).strip()
            # 过滤掉过长的内容（可能是误匹配）
            if len(author) < 100:
                return author

        return ""

    def extract_test_points(self, content: str) -> List[Dict[str, Any]]:
        """
        提取测试点

        Args:
            content: 原始内容

        Returns:
            测试点列表
        """
        test_points = []

        # 查找所有三级标题（测试点）
        pattern = r'###\s+(\d+\.\d+)\s+(.+)'
        matches = re.finditer(pattern, content)

        for match in matches:
            point_number = match.group(1)
            point_title = match.group(2).strip()

            # 提取该测试点的内容（到下一个 ### 或 ## 为止）
            start_pos = match.end()
            next_heading = re.search(r'\n###\s+\d+\.\d+\s+|\n##\s+', content[start_pos:])

            if next_heading:
                point_content = content[start_pos:start_pos + next_heading.start()]
            else:
                point_content = content[start_pos:]

            # 提取测试网络拓扑
            topology = self.extract_topology(point_content)

            # 提取脚本片段
            script_snippets = self.extract_script_snippets(point_content)

            # 提取约束条件
            constraints = self.extract_constraints(point_content)

            test_points.append({
                "point_number": point_number,
                "title": point_title,
                "description": self.extract_description(point_content),
                "topology": topology,
                "script_snippets": script_snippets,
                "constraints": constraints
            })

        return test_points

    def extract_description(self, content: str) -> str:
        """
        提取测试点描述

        Args:
            content: 测试点内容

        Returns:
            描述文本
        """
        # 提取以 "- " 开头的描述段落（在第一个代码块之前）
        lines = content.split('\n')
        description_lines = []

        for line in lines:
            line = line.strip()
            # 遇到代码块停止
            if line.startswith('```'):
                break
            # 收集以 "- " 开头的描述行
            if line.startswith('- ') and not line.startswith('- **'):
                description_lines.append(line[2:].strip())
            # 也收集非空、非标题的描述行
            elif line and not line.startswith('#') and not line.startswith('2.1.1'):
                if not any(x in line for x in ['测试网络拓扑', '脚本代码片段如下', '：']):
                    description_lines.append(line)

        return '\n'.join(description_lines).strip()

    def extract_topology(self, content: str) -> Dict[str, Any]:
        """
        提取测试网络拓扑

        Args:
            content: 测试点内容

        Returns:
            拓扑信息
        """
        topology = {
            "devices": [],
            "ports": [],
            "links": []
        }

        # 查找 "脚本片段测试组网" 部分的代码块（支持带或不带 python 标记）
        # 使用通用的模式，匹配任何 X.Y.Z 格式的编号
        pattern = r'\d+\.\d+\.1\s*\*\*脚本片段测试组网.*?\*\*.*?```(?:python)?\n(.*?)```'
        match = re.search(pattern, content, re.DOTALL)

        if match:
            topology_content = match.group(1)
            topology = self.parse_topology_content(topology_content)

        return topology

    def parse_topology_content(self, content: str) -> Dict[str, Any]:
        """
        解析拓扑内容

        Args:
            content: 拓扑文本内容

        Returns:
            解析后的拓扑信息
        """
        topology = {
            "devices": [],
            "ports": [],
            "links": []
        }

        lines = content.strip().split('\n')
        current_section = None

        for line in lines:
            original_line = line
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # 识别section
            if line.startswith('devices：') or line.startswith('devices:'):
                current_section = 'devices'
                devices_str = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                if devices_str:
                    devices = [d.strip() for d in re.split(r'[,，]', devices_str)]
                    topology["devices"].extend(devices)
                continue

            elif line.startswith('ports：') or line.startswith('ports:'):
                current_section = 'ports'
                ports_str = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                if ports_str:
                    ports = [p.strip() for p in re.split(r'[,，]', ports_str)]
                    topology["ports"].extend(ports)
                continue

            elif line.startswith('links：') or line.startswith('links:'):
                current_section = 'links'
                links_str = line.split('：', 1)[-1].split(':', 1)[-1].strip()
                if links_str:
                    links = re.findall(r'(\w+\.PORT\d+\s+to\s+\w+\.PORT\d+)', links_str)
                    topology["links"].extend(links)
                continue

            # 处理续行
            if current_section == 'devices' and not line.startswith('#') and line:
                # 过滤注释
                if '#' in line:
                    line = line.split('#')[0].strip()
                if line:
                    devices = [d.strip() for d in re.split(r'[,，]', line)]
                    topology["devices"].extend(devices)

            elif current_section == 'ports' and line and line and not line.startswith('#'):
                # 过滤注释
                if '#' in line:
                    line = line.split('#')[0].strip()
                if line:
                    topology["ports"].append(line)

            elif current_section == 'links' and line and not line.startswith('#'):
                # 过滤注释
                if '#' in line:
                    line = line.split('#')[0].strip()
                if line:
                    links = re.findall(r'(\w+\.PORT\d+\s+to\s+\w+\.PORT\d+)', line)
                    topology["links"].extend(links)

        return topology

    def extract_script_snippets(self, content: str) -> List[Dict[str, str]]:
        """
        提取脚本片段

        Args:
            content: 测试点内容

        Returns:
            脚本片段列表
        """
        snippets = []

        # 查找所有 "脚本片段示例" 部分的代码块（支持带或不带 python 标记）
        # 使用通用的模式，匹配任何 X.Y.Z 格式的编号
        pattern = r'\d+\.\d+\.2\s*\*\*脚本片段示例\*\*.*?```(?:python)?\n(.*?)```'
        matches = re.finditer(pattern, content, re.DOTALL)

        for match in matches:
            snippet_content = match.group(1)
            snippets.append({
                "type": "python",
                "content": snippet_content.strip()
            })

        return snippets

    def extract_constraints(self, content: str) -> List[str]:
        """
        提取约束条件

        Args:
            content: 测试点内容

        Returns:
            约束条件列表
        """
        constraints = []

        # 查找 "约束条件" 部分
        pattern = r'(\d+\.\d+\.\d+)\s*\*\*约束条件\*\*'
        matches = re.finditer(pattern, content)

        for match in matches:
            start_pos = match.end()
            # 查找下一个标题
            next_heading = re.search(r'\n###\s+\d+\.\d+\s+|\n##\s+', content[start_pos:])

            if next_heading:
                constraint_content = content[start_pos:start_pos + next_heading.start()]
            else:
                constraint_content = content[start_pos:]

            # 提取约束条件列表（通常以 - 开头）
            constraint_lines = []
            for line in constraint_content.split('\n'):
                line = line.strip()
                if line.startswith('- '):
                    constraint_lines.append(line[2:].strip())
                elif line and not line.startswith('#'):
                    # 非空且非标题的行
                    constraint_lines.append(line)

            if constraint_lines:
                constraints.append({
                    "section": match.group(1),
                    "constraints": constraint_lines
                })

        return constraints

    def extract_all(self, title: str, content: str) -> Dict[str, Any]:
        """
        提取所有结构化信息

        Args:
            title: 标题
            content: 原始内容

        Returns:
            包含所有结构化信息的字典
        """
        feature_name = self.extract_feature_name(content)
        author = self.extract_author(content)
        test_points = self.extract_test_points(content)

        return {
            "title": title,
            "feature_name": feature_name,
            "author": author,
            "test_points_count": len(test_points),
            "test_points": test_points,
            "raw_content": content
        }


def extract_design_ke(content: str, title: str = "") -> Dict[str, Any]:
    """
    提取 Design KE 的结构化信息

    Args:
        content: 原始内容
        title: 标题（可选）

    Returns:
        包含所有结构化信息的字典
    """
    extractor = DesignKEExtractor()
    return extractor.extract_all(title, content)


# 导出
__all__ = ["DesignKEExtractor", "extract_design_ke"]
