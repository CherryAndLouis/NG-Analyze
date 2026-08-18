#!/usr/bin/env python3
"""
TestMaster KE 检索脚本（独立版本）

功能：专门用于检索测试仪 KE 文档
索引名称：testmaster_ke（独立于 cmd_ke）
用途：不影响原有的 H3C 命令检索功能

作者：Claude AI 系统
日期：2026-03-31
版本：1.0.0

AI_FingerPrint_UUID: 20260525-x6hyUGm9
"""

import os
import sys
import re
import json
import argparse
from pathlib import Path
from typing import List, Dict, Tuple
import yaml

# 测试仪 KE 文档路径（独立路径）
# ⭐ 优先级设计（v2.0）：场景示例 > 接口文档 > 其他参考文档
# - 场景示例（04、03）: AI最容易理解，包含完整业务逻辑（最高优先级）
# - 接口文档（02、01）: API/协议级别的参数文档（用于查阅参数）
# - 测试仪L3流量: 人提供的标准文档，包含完整的验证逻辑
# - 测试仪模拟Router: Router模拟的参考文档
# - 测试仪DHCP客户端: DHCP客户端的参考文档
TESTMASTER_KE_PATHS = [
    # ===== 第1优先级：场景示例（AI最容易理解）=====
    "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/04_HLAPI场景示例",  # ← 优先级1 ⭐⭐⭐（23个文件，~100KB）
    "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/03_L23场景示例",     # ← 优先级2 ⭐⭐⭐（10个文件，~50KB）

    # ===== 第2优先级：接口文档（用于查阅参数）=====
    "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/02_HLAPI接口",        # ← 优先级3 ⭐⭐（27个文件，~200KB）
    "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/01_L23流量接口",     # ← 优先级4 ⭐⭐（104个文件，~450KB）

    # ===== 第3优先级：其他参考文档=====
    "/home/h16540/project/h16540/测试仪操作/测试仪L3流量",                      # ← 优先级5 ⭐（4个文件，~100KB）
    "/home/h16540/project/h16540/测试仪操作/测试仪模拟Router",                   # ← 优先级6（4个文件，~50KB）
    "/home/h16540/project/h16540/测试仪操作/测试仪DHCP客户端",                    # ← 优先级7（2个文件，~15KB）
]

class TestMasterKESearcher:
    """TestMaster KE 文档检索器（独立）"""

    def __init__(self, search_paths: List[str] = None):
        """
        初始化检索器

        Args:
            search_paths: 测试仪 KE 文档搜索路径列表
        """
        self.search_paths = search_paths or TESTMASTER_KE_PATHS
        self.index = self._build_index()

    def _build_index(self) -> Dict[str, Dict]:
        """
        构建文件索引

        Returns:
            {filename: {filepath, metadata, content}}
        """
        index = {}

        for search_path in self.search_paths:
            if not os.path.exists(search_path):
                continue

            for filepath in Path(search_path).rglob("*.md"):
                try:
                    doc = self._parse_ke_file(filepath)
                    if doc:
                        index[filepath.name] = doc
                except Exception as e:
                    print(f"警告: 解析文件失败 {filepath}: {e}", file=sys.stderr)

        return index

    def _parse_ke_file(self, filepath: Path) -> Dict:
        """
        解析 KE 文件

        Args:
            filepath: 文件路径

        Returns:
            {filepath, metadata, content, filename}
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # 分离 YAML frontmatter 和内容
        parts = content.split('---', 2)
        if len(parts) >= 3:
            frontmatter = parts[1]
            body = parts[2]
        else:
            frontmatter = ""
            body = content

        # 解析 YAML
        try:
            metadata = yaml.safe_load(frontmatter) if frontmatter else {}
            if not isinstance(metadata, dict):
                metadata = {}
        except:
            metadata = {}

        return {
            "filepath": str(filepath),
            "filename": filepath.name,
            "metadata": metadata,
            "content": body,
            "full_content": content
        }

    def _calculate_score(self, query: str, doc: Dict) -> float:
        """
        计算文档相关性评分（优化版：智能优先级）

        Args:
            query: 搜索查询
            doc: 文档信息

        Returns:
            评分 (0-1)
        """
        score = 0.0
        query_lower = query.lower()

        # ===== 智能路径优先级（根据查询类型动态调整）=====
        # 流量验证相关关键词
        traffic_verify_keywords = [
            'icmpv6', 'ipv6流量', '三层流量', '流量验证', '自定义流',
            'bound流', 'icmp', 'ping', '连通性', '丢包', '收包', '发包'
        ]

        # 判断是否为流量验证查询
        is_traffic_verify_query = any(
            keyword in query_lower for keyword in traffic_verify_keywords
        )

        # 根据查询类型选择不同的优先级策略
        if is_traffic_verify_query:
            # 流量验证查询：测试仪L3流量 > 场景示例 > 接口文档
            path_priority = {
                "测试仪L3流量": 1.0,         # ← 最高优先级（用户提供的标准文档）
                "04_HLAPI场景示例": 0.8,      # 高优先级
                "03_L23场景示例": 0.7,        # 高优先级
                "02_HLAPI接口": 0.4,          # 中低优先级
                "01_L23流量接口": 0.3,        # 低优先级
            }
        else:
            # 协议Router查询：场景示例 > 接口文档 > 测试仪L3流量
            path_priority = {
                "04_HLAPI场景示例": 1.0,      # 最高优先级
                "03_L23场景示例": 0.9,        # 高优先级
                "02_HLAPI接口": 0.5,          # 中优先级
                "01_L23流量接口": 0.4,        # 中低优先级
                "测试仪L3流量": 0.3,          # 低优先级
            }

        filepath = doc['filepath']
        for path_keyword, priority_bonus in path_priority.items():
            if path_keyword in filepath:
                score += priority_bonus * 0.5  # 50%权重
                break

        # ===== 文件名匹配（20%权重）=====
        filename = doc['filename'].lower()
        if query_lower in filename:
            score += 0.20

        # ===== tags/keywords匹配（10%权重）=====
        tags = doc.get('metadata', {}).get('tags', [])
        keywords = doc.get('metadata', {}).get('keywords', [])
        for tag in tags:
            if query_lower in tag.lower():
                score += 0.03
        for keyword in keywords:
            if query_lower in keyword.lower():
                score += 0.03

        # ===== 场景关键词加成（10%权重）=====
        scenario_keywords = ["场景", "示例", "配置", "流程", "组合", "创建", "使能", "启动"]
        for scenario_keyword in scenario_keywords:
            if scenario_keyword in query_lower:
                if "场景示例" in filepath:
                    score += 0.10
                break

        # ===== 流量验证关键词特殊加成（5%权重）=====
        if is_traffic_verify_query:
            if "测试仪L3流量" in filepath:
                score += 0.15  # 额外加成，确保流量验证查询优先使用测试仪L3流量

        # ===== 内容匹配（5%权重）=====
        content = doc.get('content', '')
        if query_lower in content.lower():
            score += 0.05

        return min(score, 1.0)  # 确保评分不超过1.0

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """
        搜索测试仪 KE 文档（使用优化版评分机制）

        Args:
            query: 搜索关键词
            top_k: 返回结果数量

        Returns:
            匹配的文档列表
        """
        results = []
        query_lower = query.lower()

        for filename, doc in self.index.items():
            # 使用新的评分机制
            score = self._calculate_score(query, doc)

            if score > 0:
                results.append({
                    "filename": filename,
                    "score": score,
                    "metadata": doc["metadata"],
                    "filepath": doc["filepath"]
                })

        # 按得分排序
        results.sort(key=lambda x: x["score"], reverse=True)

        return results[:top_k]

def format_output_elasticsearch_style(results, query):
    """
    格式化输出为 Elasticsearch 风格

    兼容 data_search_h3c_example.py 的输出格式
    """
    if not results:
        output = {
            "took": 1,
            "timed_out": False,
            "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0},
            "hits": {
                "total": {"value": 0, "relation": "eq"},
                "max_score": 0,
                "hits": []
            }
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return

    # 构造 Elasticsearch 风格的响应
    hits = []
    max_score = results[0]["score"] if results else 0

    for result in results:
        # 提取相关内容片段
        searcher = TestMasterKESearcher()
        doc = searcher.index.get(result["filename"])
        content_snippet = ""
        if doc:
            # 提取 Python 示例部分
            content = doc["content"]
            if "## Python示例" in content:
                parts = content.split("## Python示例")
                if len(parts) > 1:
                    snippet = parts[1].split("```")[1] if "```" in parts[1] else ""
                    content_snippet = snippet[:500]  # 前500字符

        hit = {
            "_index": "testmaster_ke",
            "_id": result["filename"],
            "_score": result["score"],
            "_source": {
                "filename": result["filename"],
                "metadata": result["metadata"],
                "filepath": result["filepath"],
                "content_snippet": content_snippet
            }
        }
        hits.append(hit)

    output = {
        "took": 1,
        "timed_out": False,
        "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0},
        "hits": {
            "total": {"value": len(results), "relation": "eq"},
            "max_score": max_score,
            "hits": hits
        }
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="TestMaster KE 检索（独立于 cmd_ke）"
    )
    parser.add_argument("--description", required=True, help="搜索关键词")
    parser.add_argument("--indexname", default="testmaster_ke", help="索引名称（testmaster_ke）")
    parser.add_argument("--size", type=int, default=10, help="返回结果数量")
    parser.add_argument("--pretty", action="store_true", help="美化输出")

    args = parser.parse_args()

    # 初始化检索器
    searcher = TestMasterKESearcher()

    # 执行搜索
    results = searcher.search(args.description, top_k=args.size)

    # 输出结果（Elasticsearch 风格）
    format_output_elasticsearch_style(results, args.description)

if __name__ == "__main__":
    main()
