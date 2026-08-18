#!/usr/bin/env python3
"""
参考资料管理器 V2.0
用于管理已有的JSON格式测试资料，支持相似度匹配和内容融合

功能：
1. 扫描并索引指定目录下的JSON文件
2. 根据新内容查找相关的参考模块
3. 提供增强的上下文信息用于测试用例生成
4. 支持多维度相似度计算
5. 智能关键词提取和匹配


AI_FingerPrint_UUID: 20260408-i2Ab4i9T
"""

import os
import sys
import json
import re
import math
from typing import List, Dict, Optional, Tuple, Set
from difflib import SequenceMatcher
from collections import Counter
from dataclasses import dataclass

# 确保能找到同目录下的模块
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)


@dataclass
class MatchResult:
    """匹配结果"""
    module_name: str
    similarity: float
    keyword_overlap: float
    semantic_similarity: float
    content: str
    test_cases: List[Dict]
    file_path: str


class KeywordExtractor:
    """关键词提取器"""

    # 网络设备配置关键词库
    NETWORK_KEYWORDS = {
        # 协议
        "OSPF", "BGP", "IS-IS", "RIP", "EIGRP", "静态路由",
        # 二层
        "VLAN", "STP", "RSTP", "MSTP", "VTP", "LLDP", "CDP",
        # MPLS/VPN
        "MPLS", "L2VPN", "L3VPN", "EVPN", "VXLAN", "VRF", "LDP", "RSVP",
        # Segment Routing
        "SRv6", "SR-MPLS", "Segment Routing",
        # QoS/ACL
        "QoS", "ACL", "流策略", "流量监管", "流量整形",
        # 安全
        "IPsec", "防火墙", "NAT", "认证", "加密",
        # 接口
        "接口", "聚合", "隧道", "Loopback", "VLAN接口",
        # 功能动词
        "配置", "使能", "创建", "删除", "修改", "开启", "关闭",
        "设置", "调整", "定义", "指定", "限制", "控制", "过滤"
    }

    def extract(self, text: str) -> Set[str]:
        """提取关键词"""
        if not text:
            return set()

        keywords = set()
        text_upper = text.upper()

        # 提取网络关键词
        for kw in self.NETWORK_KEYWORDS:
            if kw.upper() in text_upper:
                keywords.add(kw)

        # 提取配置命令模式
        command_patterns = [
            r'\b([a-z][\w-]+)\s+(?:[a-z][\w-]+\s*)+',  # 命令格式
            r'\b(配置|使能|创建|删除|开启|关闭|设置)\b',  # 中文动词
            r'\b\d+\.\d+\.\d+\.\d+\b',  # IP地址
            r'\b(?:GigabitEthernet|GE|XGE|FortyGigE|HundredGigE)\d+/\d+/\d+\b',  # 接口名
        ]

        for pattern in command_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    keywords.update(match)
                else:
                    keywords.add(match)

        return keywords

    def extract_with_frequency(self, text: str, top_n: int = 10) -> List[Tuple[str, int]]:
        """提取关键词及其频率"""
        keywords = []

        # 分词
        words = re.findall(r'[\w\u4e00-\u9fff]+', text.lower())

        # 过滤停用词
        stop_words = {'的', '是', '在', '和', '与', '或', '等', '了', '对', '中', '为'}
        words = [w for w in words if w not in stop_words and len(w) > 1]

        # 统计频率
        counter = Counter(words)

        # 返回Top-N
        return counter.most_common(top_n)


class SimilarityCalculator:
    """相似度计算器"""

    def __init__(self):
        self.keyword_extractor = KeywordExtractor()

    def calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（基于编辑距离）"""
        if not text1 or not text2:
            return 0.0

        # 截断过长文本
        max_len = 1000
        t1 = text1[:max_len]
        t2 = text2[:max_len]

        return SequenceMatcher(None, t1, t2).ratio()

    def calculate_keyword_overlap(self, text1: str, text2: str) -> float:
        """计算关键词重叠度"""
        kw1 = self.keyword_extractor.extract(text1)
        kw2 = self.keyword_extractor.extract(text2)

        if not kw1 or not kw2:
            return 0.0

        intersection = kw1 & kw2
        union = kw1 | kw2

        # Jaccard相似度
        return len(intersection) / len(union) if union else 0.0

    def calculate_weighted_similarity(
        self,
        text1: str,
        text2: str,
        text_weight: float = 0.4,
        keyword_weight: float = 0.6
    ) -> float:
        """计算加权相似度"""
        text_sim = self.calculate_text_similarity(text1, text2)
        keyword_sim = self.calculate_keyword_overlap(text1, text2)

        return text_weight * text_sim + keyword_weight * keyword_sim


class ReferenceManager:
    """参考资料管理器 V2"""

    def __init__(self, reference_dir: str = "", verbose: bool = False):
        """
        初始化参考资料管理器

        Args:
            reference_dir: 参考资料目录路径
            verbose: 是否输出详细信息
        """
        self.reference_dir = reference_dir
        self.verbose = verbose
        self.module_index = {}  # 模块索引
        self.keyword_index = {}  # 关键词索引

        self.similarity_calc = SimilarityCalculator()
        self.keyword_extractor = KeywordExtractor()

        if reference_dir and os.path.isdir(reference_dir):
            self._build_index()

    def _build_index(self):
        """构建参考资料索引"""
        if self.verbose:
            print(f"正在构建参考资料索引: {self.reference_dir}")

        json_count = 0

        for root, dirs, files in os.walk(self.reference_dir):
            for file in files:
                if file.endswith('.json'):
                    file_path = os.path.join(root, file)
                    try:
                        self._index_json_file(file_path)
                        json_count += 1
                    except Exception as e:
                        if self.verbose:
                            print(f"索引文件失败 {file_path}: {e}")

        # 构建关键词索引
        self._build_keyword_index()

        if self.verbose:
            print(f"索引完成: {json_count} 个JSON文件, {len(self.module_index)} 个模块")
            self.print_statistics()

    def _index_json_file(self, file_path: str):
        """索引单个JSON文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 处理字典格式
        if isinstance(data, dict):
            self._index_dict(data, file_path)
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    self._index_dict(item, file_path)

    def _index_dict(self, data: dict, file_path: str):
        """索引字典数据"""
        # 类型1: testCase.json格式 (包含module_name, test_cases)
        if "module_name" in data and "test_cases" in data:
            module_name = data["module_name"]
            self.module_index[module_name] = {
                "file": file_path,
                "type": "testcase",
                "content": str(data.get("test_background", {})),
                "test_cases": data["test_cases"],
                "keywords": self.keyword_extractor.extract(module_name + " " + str(data.get("test_background", "")))
            }
            return

        # 类型2: 配置手册格式 ({module_path: {content: "..."}})
        for key, value in data.items():
            if key == "example_leafnode":
                continue

            if isinstance(value, dict) and "content" in value:
                content = value["content"]
                self.module_index[key] = {
                    "file": file_path,
                    "type": "config",
                    "content": content,
                    "test_cases": value.get("test_cases", []),
                    "keywords": self.keyword_extractor.extract(key + " " + content)
                }

    def _build_keyword_index(self):
        """构建关键词索引"""
        self.keyword_index = {}

        for module_name, module_data in self.module_index.items():
            for kw in module_data.get("keywords", set()):
                if kw not in self.keyword_index:
                    self.keyword_index[kw] = []
                self.keyword_index[kw].append(module_name)

    def find_related_modules(self, query: str, top_k: int = 5) -> List[MatchResult]:
        """
        查找与查询内容相关的模块

        Args:
            query: 查询文本（新输入的内容）
            top_k: 返回最相关的K个模块
        """
        if not self.module_index:
            return []

        # 提取查询关键词
        query_keywords = self.keyword_extractor.extract(query)

        # 阶段1: 关键词快速筛选候选集
        candidates = self._keyword_filter(query_keywords)

        # 如果关键词筛选无结果，使用全部模块
        if not candidates:
            candidates = list(self.module_index.keys())

        # 阶段2: 多维度相似度计算
        results = []
        for module_name in candidates:
            module_data = self.module_index[module_name]

            # 计算多维度相似度
            name_sim = self.similarity_calc.calculate_text_similarity(query, module_name)

            content = module_data.get("content", "")
            if isinstance(content, str):
                content_sim = self.similarity_calc.calculate_weighted_similarity(query, content)
            else:
                content_sim = 0.0

            # 关键词重叠度
            module_keywords = module_data.get("keywords", set())
            keyword_overlap = len(query_keywords & module_keywords) / max(len(query_keywords | module_keywords), 1)

            # 综合相似度（多维度加权）
            # 名称匹配权重高，关键词次之，内容相似度最后
            similarity = 0.3 * name_sim + 0.4 * keyword_overlap + 0.3 * content_sim

            if similarity > 0.1:  # 相似度阈值
                results.append(MatchResult(
                    module_name=module_name,
                    similarity=similarity,
                    keyword_overlap=keyword_overlap,
                    semantic_similarity=content_sim,
                    content=content,
                    test_cases=module_data.get("test_cases", []),
                    file_path=module_data.get("file", "")
                ))

        # 按相似度排序，返回Top-K
        results.sort(key=lambda x: x.similarity, reverse=True)
        return results[:top_k]

    def _keyword_filter(self, query_keywords: Set[str]) -> List[str]:
        """使用关键词快速筛选候选模块"""
        candidate_scores = {}

        for kw in query_keywords:
            if kw in self.keyword_index:
                for module_name in self.keyword_index[kw]:
                    candidate_scores[module_name] = candidate_scores.get(module_name, 0) + 1

        # 按匹配关键词数排序
        sorted_candidates = sorted(candidate_scores.items(), key=lambda x: x[1], reverse=True)

        # 返回至少匹配1个关键词的模块名
        return [name for name, score in sorted_candidates if score >= 1]

    def get_enhanced_context(self, new_content: str, module_name: str = "") -> Tuple[str, List[MatchResult]]:
        """
        获取增强的上下文信息

        【核心约束】
        - 参考资料仅用于了解测试风格、组网方式、命令行配置方法
        - 参考资料中的测试用例【绝对不会】被直接使用或复制
        - 所有测试用例【必须且只能】基于new_content中的内容生成

        Returns:
            Tuple[str, List[MatchResult]]: (增强后的内容, 匹配结果列表)
        """
        related = self.find_related_modules(new_content)

        if not related:
            return new_content, []

        # 构建增强上下文（明确说明约束）
        enhanced = f"""【新功能描述 - 测试用例必须基于此内容生成】
{new_content}

【相关参考资料 - 仅用于了解风格，严禁直接复制测试用例】
⚠️ 极度重要：
1. 以下参考资料【仅用于了解】测试风格、组网方式、命令行配置方法
2. 【严禁】将参考资料中的测试用例直接使用或复制
3. 【严禁】基于参考资料的内容生成测试用例
4. 所有测试用例【必须且只能】基于上面的【新功能描述】来设计
"""
        for i, ref in enumerate(related, 1):
            enhanced += f"""
--- 参考模块 {i}: {ref.module_name} (相关度: {ref.similarity:.1%}) ---
关键词重叠: {ref.keyword_overlap:.1%}
语义相似度: {ref.semantic_similarity:.1%}
"""
            content = ref.content
            if isinstance(content, str) and content:
                preview = content[:300] + "..." if len(content) > 300 else content
                enhanced += f"功能描述（仅供风格参考）: {preview}\n"

            if ref.test_cases and isinstance(ref.test_cases, list):
                enhanced += f"已有测试用例数: {len(ref.test_cases)}（仅供参考风格，禁止复制）\n"
                # 只显示测试用例标题作为风格参考，不显示完整内容
                for tc in ref.test_cases[:3]:
                    if isinstance(tc, dict):
                        desc = tc.get('description', '无描述')
                        enhanced += f"  - 参考用例风格: {desc[:50]}...\n"

        return enhanced, related

    def print_statistics(self):
        """打印索引统计信息"""
        print(f"\n参考资料统计:")
        print(f"  目录: {self.reference_dir}")
        print(f"  模块总数: {len(self.module_index)}")

        type_counts = {}
        for m in self.module_index.values():
            t = m.get('type', 'unknown')
            type_counts[t] = type_counts.get(t, 0) + 1

        for t, count in type_counts.items():
            print(f"  - {t}: {count}")

        print(f"  关键词索引数: {len(self.keyword_index)}")

        # 关键词分布
        if self.keyword_index:
            top_keywords = sorted(
                self.keyword_index.items(),
                key=lambda x: len(x[1]),
                reverse=True
            )[:10]
            print(f"  热门关键词 (Top 10):")
            for kw, modules in top_keywords:
                print(f"    - {kw}: {len(modules)} 个模块")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="参考资料管理器 V2")
    parser.add_argument("--dir", "-d", required=True, help="参考资料目录")
    parser.add_argument("--query", "-q", help="查询文本")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    manager = ReferenceManager(args.dir, verbose=args.verbose)
    manager.print_statistics()

    if args.query:
        results = manager.find_related_modules(args.query)
        print(f"\n查询结果 ({len(results)} 个相关模块):")
        for r in results:
            print(f"  {r.module_name}")
            print(f"    综合相似度: {r.similarity:.1%}")
            print(f"    关键词重叠: {r.keyword_overlap:.1%}")
            print(f"    语义相似度: {r.semantic_similarity:.1%}")
