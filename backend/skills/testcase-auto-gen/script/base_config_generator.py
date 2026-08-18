#!/usr/bin/env python3
"""
Base Config Generator

功能：
1. 分析模块功能，提取最小化配置需求
2. 根据领域确定拓扑类型
3. 生成符合"最小化原则"的base_config

作者：Claude
日期：2025-04-12

AI_FingerPrint_UUID: 20260412-3oS9BrjJ
"""

import re
import yaml
from typing import Dict, List, Optional, Tuple
from domain_classifier import DomainClassifier


class BaseConfigGenerator:
    """
    Base Config 生成器

    根据模块功能和领域特征，生成最小化的base_config
    """

    def __init__(
        self,
        domain_classifier: DomainClassifier,
        domain_features_path: str = "domain_features.yaml"
    ):
        """
        初始化生成器

        Args:
            domain_classifier: 领域分类器实例
            domain_features_path: 领域特征库文件路径
        """
        self.classifier = domain_classifier
        self.domain_features = self._load_domain_features(domain_features_path)

    def _load_domain_features(self, path: str) -> Dict:
        """加载领域特征库"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            return data.get('domains', {})
        except Exception as e:
            print(f"错误: 加载领域特征库失败: {e}")
            return {}

    def generate(
        self,
        module_description: str,
        module_commands: Optional[List[str]] = None,
        module_reference: Optional[str] = None
    ) -> Dict:
        """
        生成base_config

        Args:
            module_description: 模块功能描述
            module_commands: 模块命令列表（可选）
            module_reference: 模块参考文档路径（可选）

        Returns:
            base_config字典，包含：
            {
                "topology": {...},
                "interface_connectivity": [...],
                "base_config": {...}
            }
        """
        # 1. 分类领域
        top_domains = self.classifier.classify(
            module_description,
            module_commands,
            top_k=1
        )

        if not top_domains or top_domains[0][0] == "未知":
            print("警告: 无法确定模块领域，使用默认配置")
            return self._generate_default_config()

        best_domain = top_domains[0][0]
        domain_features = self.domain_features.get(best_domain, {})

        # 2. 生成拓扑
        topology = self._generate_topology(best_domain, module_description)

        # 3. 生成接口连接
        interfaces = self._generate_interfaces(best_domain, module_description)

        # 4. 生成最小化配置
        base_config = self._generate_minimal_config(
            best_domain,
            domain_features,
            module_description,
            module_commands
        )

        return {
            "topology": topology,
            "interface_connectivity": interfaces,
            "base_config": base_config
        }

    def _generate_topology(self, domain: str, description: str) -> Dict:
        """
        生成拓扑配置

        Args:
            domain: 领域名称
            description: 模块描述

        Returns:
            拓扑配置字典
        """
        # 根据领域确定默认拓扑类型
        topology_map = {
            "路由协议": {"type": "双归组网", "devices": ["DUT1", "DUT2"]},
            "Segment_Routing": {"type": "线性组网", "devices": ["DUT1", "DUT2", "DUT3"]},
            "VXLAN_EVPN": {"type": "Spine-Leaf", "devices": ["Spine1", "Spine2", "Leaf1", "Leaf2"]},
            "接入控制": {"type": "星型组网", "devices": ["DUT (Auth Server)", "Client"]},
            "链路聚合": {"type": "双归组网", "devices": ["DUT1", "DUT2"]},
            "NAT": {"type": " NAT组网", "devices": ["Internal Host", "NAT Device", "External Server"]},
            "访问控制": {"type": "线性组网", "devices": ["Source", "DUT (ACL)", "Destination"]},
            "会话管理": {"type": "线性组网", "devices": ["Client", "DUT", "Server"]},
            "IP安全": {"type": "Site-to-Site VPN", "devices": ["Site1", "Site2"]},
            "IP服务": {"type": "星型组网", "devices": ["DUT (Server)", "Client"]},
            "接口管理": {"type": "单设备", "devices": ["DUT"]},
            "QoS": {"type": "线性组网", "devices": ["Source", "DUT", "Destination"]},
            "转发": {"type": "线性组网", "devices": ["Source", "DUT", "Destination"]},
            "链路协议": {"type": "点对点", "devices": ["DUT1", "DUT2"]},
            "安全基础设施": {"type": "星型组网", "devices": ["DUT (AAA Server)", "Client"]}
        }

        default_topo = topology_map.get(domain, {"type": "线性组网", "devices": ["DUT1", "DUT2"]})

        # 生成topo文件名
        topo_name = self._generate_topo_name(domain, description)

        return {
            "type": default_topo["type"],
            "topo_file": f"{topo_name}.topo",
            "devices": default_topo["devices"]
        }

    def _generate_topo_name(self, domain: str, description: str) -> str:
        """生成拓扑文件名"""
        # 提取关键词
        keywords = re.findall(r'[A-Z]{2,}|[a-z]+', description)[:3]
        if keywords:
            return '_'.join(keywords).lower()
        return domain.replace('/', '_').lower()

    def _generate_interfaces(self, domain: str, description: str) -> List[Dict]:
        """
        生成接口连接配置

        Args:
            domain: 领域名称
            description: 模块描述

        Returns:
            接口连接列表
        """
        # 根据领域确定接口配置模式
        if domain == "路由协议":
            return [
                {
                    "device": "DUT1",
                    "interface": "G1/0/1",
                    "ip": "10.1.1.1/24",
                    "peer_device": "DUT2",
                    "peer_interface": "G1/0/2",
                    "peer_ip": "10.1.1.2/24"
                }
            ]
        elif domain == "链路聚合":
            return [
                {
                    "device": "DUT1",
                    "interface": "G1/0/1",
                    "ip": "N/A",
                    "peer_device": "DUT2",
                    "peer_interface": "G1/0/1",
                    "peer_ip": "N/A"
                },
                {
                    "device": "DUT1",
                    "interface": "G1/0/2",
                    "ip": "N/A",
                    "peer_device": "DUT2",
                    "peer_interface": "G1/0/2",
                    "peer_ip": "N/A"
                }
            ]
        elif domain == "IP服务":
            return [
                {
                    "device": "DUT",
                    "interface": "Vlan-interface1",
                    "ip": "192.168.1.1/24",
                    "peer_device": "Client",
                    "peer_interface": "Ethernet0",
                    "peer_ip": "N/A"
                }
            ]
        elif domain == "接入控制":
            return [
                {
                    "device": "DUT",
                    "interface": "G1/0/1",
                    "ip": "N/A",
                    "peer_device": "Client",
                    "peer_interface": "Ethernet0",
                    "peer_ip": "N/A"
                }
            ]
        else:
            # 默认接口配置
            return [
                {
                    "device": "DUT1",
                    "interface": "G1/0/1",
                    "ip": "10.1.1.1/24",
                    "peer_device": "DUT2",
                    "peer_interface": "G1/0/2",
                    "peer_ip": "10.1.1.2/24"
                }
            ]

    def _generate_minimal_config(
        self,
        domain: str,
        domain_features: Dict,
        description: str,
        commands: Optional[List[str]]
    ) -> Dict:
        """
        生成最小化配置

        Args:
            domain: 领域名称
            domain_features: 领域特征
            description: 模块描述
            commands: 命令列表

        Returns:
            最小化配置字典
        """
        # 获取该领域的base_config_only规则
        config_rules = domain_features.get('base_config_only', [])

        if not config_rules:
            # 如果没有规则，返回基本配置
            return self._generate_basic_minimal_config(domain, description)

        # 智能过滤：根据描述和命令，只保留相关的配置规则
        filtered_rules = self._filter_config_rules(
            config_rules,
            description,
            commands
        )

        # 根据过滤后的规则生成配置
        minimal_config = {}

        for rule in filtered_rules:
            if isinstance(rule, str):
                # 简单规则，直接添加
                minimal_config[rule] = "必需配置"
            elif isinstance(rule, dict):
                # 复杂规则，包含具体配置项
                minimal_config.update(rule)

        # 添加否定性约束（避免包含的配置）
        if 'avoid' in domain_features:
            minimal_config['_avoid'] = domain_features['avoid']

        return minimal_config

    def _filter_config_rules(
        self,
        config_rules: List[str],
        description: str,
        commands: Optional[List[str]]
    ) -> List[str]:
        """
        智能过滤配置规则

        根据模块描述和命令，只保留相关的配置规则。
        例如：BGP测试只保留BGP相关规则，不包含OSPF、IS-IS规则。

        Args:
            config_rules: 配置规则列表
            description: 模块描述
            commands: 命令列表

        Returns:
            过滤后的规则列表
        """
        import re

        # 将描述和命令合并为文本用于分析
        text = (description + " " + " ".join(commands or [])).lower()

        # 协议关键词映射
        protocol_keywords = {
            'bgp': ['bgp', 'peer', 'as-number'],
            'ospf': ['ospf'],
            'isis': ['isis'],
            'vlan': ['vlan'],
            'acl': ['acl', 'rule'],
            'nat': ['nat'],
            'dhcp': ['dhcp'],
            '802.1x': ['dot1x', '802.1x'],
            'qos': ['qos'],
        }

        # 确定模块涉及的协议
        involved_protocols = set()
        for protocol, keywords in protocol_keywords.items():
            if any(kw in text for kw in keywords):
                involved_protocols.add(protocol)

        # 过滤规则
        filtered_rules = []
        for rule in config_rules:
            if isinstance(rule, str):
                rule_lower = rule.lower()
                # 检查规则是否与涉及的协议相关
                is_relevant = False
                for protocol in involved_protocols:
                    if protocol in rule_lower:
                        is_relevant = True
                        break

                # 保留通用规则（如"不包含其他..."）
                if "不包含" in rule or "避免" in rule or "最小化" in rule:
                    is_relevant = True

                # 如果没有检测到特定协议，保留所有规则（降级处理）
                if not involved_protocols:
                    is_relevant = True

                if is_relevant:
                    filtered_rules.append(rule)

        return filtered_rules if filtered_rules else config_rules

    def _generate_basic_minimal_config(self, domain: str, description: str) -> Dict:
        """
        生成基本最小化配置

        Args:
            domain: 领域名称
            description: 模块描述

        Returns:
            基本配置字典
        """
        # 基本配置原则
        basic_configs = {
            "路由协议": {
                "interface_status": "接口状态为UP",
                "routing_process": "仅包含待测路由协议进程",
                "_avoid": ["其他路由协议", "路由策略(除非测试路由策略)"]
            },
            "链路聚合": {
                "interface_status": "成员接口状态为UP",
                "link_mode": "接口工作模式一致（速率、双工）",
                "_avoid": ["VLAN配置", "路由协议"]
            },
            "IP服务": {
                "interface_config": "接口IP地址配置",
                "service_enable": "对应服务全局启用",
                "_avoid": ["其他IP服务"]
            },
            "接入控制": {
                "interface_status": "接口状态为UP",
                "aaa_basic": "AAA基本配置(仅测试802.1X时)",
                "_avoid": ["其他认证方式"]
            },
            "NAT": {
                "interface_config": "内网/外网接口IP配置",
                "nat_basic": "NAT基本配置",
                "_avoid": ["ACL(除非测试NAT ACL)"]
            },
            "访问控制": {
                "interface_config": "接口基本配置",
                "_avoid": ["其他安全功能"]
            }
        }

        return basic_configs.get(
            domain,
            {
                "interface_status": "接口状态为UP",
                "_avoid": ["不相关的协议/功能"]
            }
        )

    def _generate_default_config(self) -> Dict:
        """生成默认配置"""
        return {
            "topology": {
                "type": "线性组网",
                "topo_file": "default.topo",
                "devices": ["DUT1", "DUT2"]
            },
            "interface_connectivity": [
                {
                    "device": "DUT1",
                    "interface": "G1/0/1",
                    "ip": "10.1.1.1/24",
                    "peer_device": "DUT2",
                    "peer_interface": "G1/0/2",
                    "peer_ip": "10.1.1.2/24"
                }
            ],
            "base_config": {
                "interface_status": "接口状态为UP",
                "_avoid": ["不相关的协议/功能"]
            }
        }

    def validate_minimal_principle(self, base_config: Dict, domain: str) -> Tuple[bool, List[str]]:
        """
        验证base_config是否符合最小化原则

        Args:
            base_config: 待验证的base_config
            domain: 领域名称

        Returns:
            (is_valid, issues) - 是否符合最小化原则，问题列表
        """
        issues = []

        # 检查是否包含应该避免的配置
        if '_avoid' in base_config:
            avoid_list = base_config['_avoid']
            # 这里可以添加更复杂的检查逻辑
            # 目前简化为提示性检查

        # 检查配置项数量
        config_items = [k for k in base_config.keys() if not k.startswith('_')]
        if len(config_items) > 5:
            issues.append(f"配置项过多({len(config_items)}项)，可能不符合最小化原则")

        return len(issues) == 0, issues

    def get_config_principles(self, domain: str) -> List[str]:
        """
        获取指定领域的配置原则

        Args:
            domain: 领域名称

        Returns:
            配置原则列表
        """
        domain_features = self.domain_features.get(domain, {})
        return domain_features.get('base_config_only', [])


# 测试代码
if __name__ == "__main__":
    # 测试BaseConfigGenerator
    classifier = DomainClassifier("domain_features.yaml")
    generator = BaseConfigGenerator(classifier, "domain_features.yaml")

    # 测试1：BGP模块
    print("测试1: BGP模块")
    result = generator.generate(
        module_description="配置BGP邻居，发布路由",
        module_commands=["bgp 100", "peer 10.1.1.2 as-number 200"]
    )
    print(f"拓扑: {result['topology']}")
    print(f"接口数量: {len(result['interface_connectivity'])}")
    print(f"Base配置原则: {result['base_config']}")

    # 测试2：DHCP模块
    print("\n测试2: DHCP模块")
    result = generator.generate(
        module_description="配置DHCP服务器，分配IP地址",
        module_commands=["dhcp server ip-pool", "network 192.168.1.0"]
    )
    print(f"拓扑: {result['topology']}")
    print(f"接口数量: {len(result['interface_connectivity'])}")
    print(f"Base配置原则: {result['base_config']}")

    # 测试3：验证最小化原则
    print("\n测试3: 验证最小化原则")
    test_config = {
        "interface_status": "UP",
        "bgp_process": "bgp 100",
        "_avoid": ["IS-IS", "OSPF"]
    }
    is_valid, issues = generator.validate_minimal_principle(test_config, "路由协议")
    print(f"是否符合最小化原则: {is_valid}")
    if issues:
        for issue in issues:
            print(f"  问题: {issue}")
