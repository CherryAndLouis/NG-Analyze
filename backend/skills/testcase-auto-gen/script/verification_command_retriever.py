#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证命令检索器

从ACCURATE_VERIFICATION_COMMANDS_MAPPING.md中检索模块的验证命令

AI_FingerPrint_UUID: 20260415-79qgEQfx
"""

import re
import os
from pathlib import Path

class VerificationCommandRetriever:
    """验证命令检索器"""

    def __init__(self, mapping_file=None):
        """初始化检索器"""
        if mapping_file is None:
            # 使用工程目录下的文件
            base_dir = os.path.dirname(os.path.abspath(__file__))
            mapping_file = os.path.join(base_dir, "ACCURATE_VERIFICATION_COMMANDS_MAPPING.md")
        self.mapping_file = Path(mapping_file)
        self.mapping_data = self._load_mapping()
        self.category_positions = self._load_category_positions()

    def _load_category_positions(self):
        """加载所有类别标题的位置"""
        pattern = r'##\s+([A-Z]+)\s+\(\d+个模块\)'
        matches = list(re.finditer(pattern, self.mapping_data))
        return [(m.group(1), m.start()) for m in matches]

    def _load_mapping(self):
        """加载验证命令映射表"""
        with open(self.mapping_file, 'r', encoding='utf-8') as f:
            return f.read()

    def get_module_info(self, module_name):
        """
        获取模块的验证信息

        Args:
            module_name: 模块名称，如"BGP基础配置"

        Returns:
            dict: {
                'category': 'ROUTE',
                'layers': ['配置验证', '协议状态验证', '路由验证', 'FIB验证', '流量验证'],
                'commands': ['display bgp peer', 'display bgp routing-table', ...],
                'flow': '典型验证流程bash代码'
            }
        """
        # 查找模块章节（允许标题后有括号后缀，如"（ISIS_SRP）"或"(ISIS_SRP)"）
        pattern = rf'### (\d+)\. {re.escape(module_name)}(?:[（(][^）)]*[）)])?\s*\n'

        # 调试输出：显示匹配模式
        import sys
        if 'SRv6 TE Policy' in module_name or 'srv6' in module_name.lower():
            print(f"      [DEBUG] v2_2_retriever.get_module_info('{module_name}')", file=sys.stderr)
            print(f"      [DEBUG] pattern: {pattern}", file=sys.stderr)

        match = re.search(pattern, self.mapping_data)

        if not match:
            if 'SRv6 TE Policy' in module_name or 'srv6' in module_name.lower():
                print(f"      [DEBUG] 未找到匹配", file=sys.stderr)
            return None

        # 提取模块内容
        module_start = match.start()
        module_end = self.mapping_data.find("\n### ", module_start + 1)
        if module_end == -1:
            module_end = len(self.mapping_data)

        module_content = self.mapping_data[module_start:module_end]

        # 提取验证层次
        layers = self._extract_layers(module_content)

        # 提取验证命令
        commands = self._extract_commands(module_content)

        # 提取验证流程
        flow = self._extract_flow(module_content)

        # 提取模块类别
        category = self._extract_category(module_start)

        return {
            'category': category,
            'layers': layers,
            'commands': commands,
            'flow': flow
        }

    def _extract_layers(self, content):
        """提取验证层次"""
        pattern = r'\*\*验证层次\*\*:\s*([^\n]+)'
        match = re.search(pattern, content)
        if match:
            layers_str = match.group(1).strip()
            layers = [layer.strip() for layer in layers_str.split('→')]
            return layers
        return []

    def _extract_commands(self, content):
        """提取验证命令"""
        pattern = r'- `([^`]+)`'
        matches = re.findall(pattern, content)
        return matches

    def _extract_flow(self, content):
        """提取验证流程"""
        pattern = r'\*\*典型验证流程\*\*:\s*\n```bash\n([^`]+)```'
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""

    def _extract_category(self, module_start):
        """提取模块类别"""
        # 找到在模块位置之前的最后一个类别标题
        category = "UNKNOWN"
        for cat_name, cat_pos in self.category_positions:
            if cat_pos < module_start:
                category = cat_name
            else:
                break
        return category

    def direct_route_verification(self, module_name):
        """
        获取直连路由验证指导

        Args:
            module_name: 模块名称（如"BGP基础配置"）

        Returns:
            dict: {
                'applicable': bool,  # 是否适用于直连路由验证
                'reason': str,  # 原因说明
                'verification_steps': list,  # 验证步骤
                'commands': list,  # 验证命令列表
                'example_expected': str  # expected字段示例
            }
        """
        # 判断是否适用直连路由验证
        route_protocols = ['BGP', 'OSPF', 'OSPFv3', 'IS-IS', 'RIP', 'ISIS']

        applicable = any(protocol in module_name.upper() for protocol in route_protocols)

        if not applicable:
            return {
                'applicable': False,
                'reason': f'{module_name} 不是路由协议模块，不需要直连路由验证',
                'verification_steps': [],
                'commands': [],
                'example_expected': ''
            }

        # 返回直连路由验证指导
        return {
            'applicable': True,
            'reason': '路由协议模块需要验证直连路由确保下一跳可达',
            'verification_steps': [
                '1. 验证直连路由存在（display ip routing-table protocol direct）',
                '2. 验证路由协议学习（display bgp/ospf/isis routing-table）',
                '3. 验证ARP表项学习（display arp）',
                '4. 验证FIB表下发（display fib）',
                '5. 验证流量转发（从测试仪发送流量）'
            ],
            'commands': [
                'display ip routing-table protocol direct',
                'display ip routing-table protocol bgp',
                'display ip routing-table protocol ospf',
                'display ip routing-table protocol isis',
                'display arp',
                'display fib'
            ],
            'example_expected': f'''
在中间设备上查看直连路由表。命令：display ip routing-table protocol direct，
输出显示直连路由包含路由协议下一跳网段，状态为Up。
在中间设备上查看路由表。命令：display ip routing-table protocol [协议]，
输出显示学到路由协议发布的路由，下一跳IP在直连路由的网段内。
从测试仪发送流量到路由协议发布的网段，验证流量转发正常，丢包率<1%
            '''
        }


class ModuleClassifier:
    """模块分类器"""

    # 11大类模块分类
    CATEGORIES = {
        'ROUTE': ['BGP', 'OSPF', 'IS-IS', '路由策略', 'SR-MPLS', 'SRv6',
                'EVPN', 'VXLAN', 'MPLS L3VPN', 'IP L3VPN'],
        'WAN': ['GRE', 'BFD', 'ACL', 'ARP', 'QoS', '快速转发',
               'IPv6快速转发', '邻接表', 'IP转发基础', 'Flowspec'],
        'IP': ['NQA', 'DHCP', 'SSH', 'Portal', 'MAC地址表', 'IPsec', 'NetAnalysis'],
        'LAN': ['NAT', 'AAA', '802.1X', 'MAC地址认证', 'Web认证',
               '802.1X Client', '端口安全', 'M-LAG', '以太网链路聚合'],
        'SEC': ['安全策略', '会话管理', 'SSL VPN', 'APR', '安全域', '集群'],
        'SUPPORT': ['以太网接口', 'gRPC', 'NETCONF', 'FlexE接口', '接口批量配置']
    }

    @classmethod
    def classify(cls, module_name):
        """
        分类模块

        Args:
            module_name: 模块名称

        Returns:
            str: 模块类别（ROUTE/WAN/IP/LAN/SEC/SUPPORT）
        """
        for category, keywords in cls.CATEGORIES.items():
            for keyword in keywords:
                if keyword in module_name:
                    return category
        return "UNKNOWN"


# 使用示例
if __name__ == "__main__":
    retriever = VerificationCommandRetriever()

    # 示例：获取BGP基础配置的信息
    module_info = retriever.get_module_info("BGP基础配置")

    if module_info:
        print(f"模块类别: {module_info['category']}")
        print(f"验证层次: {' → '.join(module_info['layers'])}")
        print(f"验证命令数量: {len(module_info['commands'])}")
        print(f"前3个命令: {module_info['commands'][:3]}")
        if module_info['flow']:
            print(f"典型流程长度: {len(module_info['flow'])} 字符")
