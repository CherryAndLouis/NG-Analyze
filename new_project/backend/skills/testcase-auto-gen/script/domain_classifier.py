#!/usr/bin/env python3
"""
领域智能分类器

功能：
1. 从模块功能描述和命令中提取特征
2. 匹配领域特征库
3. 返回Top-K相关领域

作者：Claude
日期：2025-04-12

AI_FingerPrint_UUID: 20260412-3oS9BrjJ
"""

import re
import yaml
from typing import List, Tuple, Dict, Optional


class DomainClassifier:
    """
    智能领域分类器

    根据模块的功能描述和命令自动匹配到对应的网络领域
    """

    def __init__(self, domain_features_path: str = "domain_features.yaml"):
        """
        初始化分类器

        Args:
            domain_features_path: 领域特征库文件路径
        """
        self.domain_features = self._load_domain_features(domain_features_path)

    def _load_domain_features(self, path: str) -> Dict:
        """加载领域特征库"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            return data.get('domains', {})
        except FileNotFoundError:
            print(f"警告: 领域特征库文件不存在: {path}")
            return {}
        except Exception as e:
            print(f"错误: 加载领域特征库失败: {e}")
            return {}

    def classify(
        self,
        module_description: str,
        module_commands: Optional[List[str]] = None,
        top_k: int = 3
    ) -> List[Tuple[str, float]]:
        """
        分类模块到领域

        Args:
            module_description: 模块的功能描述文本
            module_commands: 模块包含的命令列表（可选）
            top_k: 返回Top-K个相关领域

        Returns:
            [(domain_name, confidence_score), ...] 按置信度排序
        """
        if not self.domain_features:
            print("警告: 领域特征库为空，无法进行分类")
            return [("未知", 0.0)]

        scores = {}

        # 遍历所有领域进行匹配
        for domain, features in self.domain_features.items():
            score = 0.0

            # 1. 关键词匹配（权重：0.4）
            keyword_score = self._match_keywords(
                module_description,
                features.get('keywords', [])
            )
            score += keyword_score * 0.4

            # 2. 命令模式匹配（权重：0.4）
            if module_commands:
                command_score = self._match_commands(
                    module_commands,
                    features.get('command_patterns', [])
                )
                score += command_score * 0.4

            # 3. 功能描述相似度（权重：0.2）
            description_score = self._compute_description_similarity(
                module_description,
                features.get('typical_operations', [])
            )
            score += description_score * 0.2

            if score > 0:
                scores[domain] = score

        # 排序并返回Top-K
        sorted_scores = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]

        return sorted_scores

    def _match_keywords(self, text: str, keywords: List[str]) -> float:
        """
        关键词匹配

        Args:
            text: 待匹配文本
            keywords: 关键词列表

        Returns:
            匹配分数 [0, 1]
        """
        text_lower = text.lower()
        match_count = 0
        total_keywords = 0

        for kw_group in keywords:
            # 每组关键词是OR关系
            if any(kw.lower() in text_lower for kw in kw_group.split(', ')):
                match_count += 1
            total_keywords += 1

        return match_count / total_keywords if total_keywords > 0 else 0.0

    def _match_commands(self, commands: List[str], patterns: List[str]) -> float:
        """
        命令模式匹配

        Args:
            commands: 命令列表
            patterns: 正则表达式模式列表

        Returns:
            匹配分数 [0, 1]
        """
        if not commands or not patterns:
            return 0.0

        match_count = 0
        total_patterns = len(patterns)

        for pattern in patterns:
            try:
                regex = re.compile(pattern, re.IGNORECASE)
                if any(regex.search(cmd) for cmd in commands):
                    match_count += 1
            except re.error:
                continue

        return match_count / total_patterns if total_patterns > 0 else 0.0

    def _compute_description_similarity(
        self,
        description: str,
        operations: List[str]
    ) -> float:
        """
        计算功能描述相似度

        Args:
            description: 模块描述
            operations: 典型操作列表

        Returns:
            相似度分数 [0, 1]
        """
        if not operations:
            return 0.0

        # 简化实现：计算词汇重叠度
        desc_words = set(description.lower().split())
        op_text = ' '.join(operations).lower()
        op_words = set(op_text.split())

        if len(desc_words) == 0:
            return 0.0

        intersection = desc_words & op_words
        union = desc_words | op_words

        return len(intersection) / len(union)

    def get_domain_features(self, domain: str) -> Optional[Dict]:
        """
        获取指定领域的特征信息

        Args:
            domain: 领域名称

        Returns:
            领域特征字典，如果不存在返回None
        """
        return self.domain_features.get(domain)

    def list_all_domains(self) -> List[str]:
        """
        列出所有领域

        Returns:
            领域名称列表
        """
        return list(self.domain_features.keys())


# 测试代码
if __name__ == "__main__":
    # 测试分类器
    classifier = DomainClassifier("domain_features.yaml")

    # 测试1：BGP模块
    print("测试1: BGP模块")
    result = classifier.classify(
        module_description="配置BGP邻居，发布路由",
        module_commands=["bgp 100", "peer 10.1.1.2 as-number 200"]
    )
    for domain, score in result:
        print(f"  {domain}: {score:.2%}")

    # 测试2：DHCP模块
    print("\n测试2: DHCP模块")
    result = classifier.classify(
        module_description="配置DHCP服务器，分配IP地址",
        module_commands=["dhcp server ip-pool", "network 192.168.1.0"]
    )
    for domain, score in result:
        print(f"  {domain}: {score:.2%}")

    # 测试3：列出所有领域
    print(f"\n所有领域: {classifier.list_all_domains()}")
