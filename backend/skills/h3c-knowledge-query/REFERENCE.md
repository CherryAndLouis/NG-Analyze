---
name: h3c-knowledge-query
description: H3C知识查询高级参考，包括混合搜索算法、结构化内容提取和测试用例生成集成。
---

# H3C Press 文档搜索高级参考

## 核心架构

### 混合搜索算法

```python
def hybrid_search(query: str, index_name: str, max_results: int = 10) -> list:
    """
    混合搜索：结合 BM25 关键字匹配和向量相似度

    Args:
        query: 搜索查询
        index_name: 索引名称
        max_results: 最大结果数
    """
    # BM25 关键字搜索 (50% 权重)
    keyword_results = bm25_search(query, index_name)

    # 向量相似度搜索 (50% 权重)
    embedding_results = vector_search(query, index_name)

    # 合并结果
    final_results = merge_and_rank(
        keyword_results,
        embedding_results,
        keyword_weight=0.5,
        vector_weight=0.5
    )

    return final_results[:max_results]
```

## 测试用例生成集成

### 测试点搜索词生成器

```python
from typing import List, Dict, Any
import re

class TestSearchTermExtractor:
    """从测试用例中提取最优搜索词"""

    def extract_terms(self, test_case: Dict[str, Any]) -> List[str]:
        """
        提取搜索词，按优先级排序

        优先级:
        1. 具体配置命令（如 "ospf cost 10"）
        2. 功能描述（如 "OSPF接口Cost配置"）
        3. 技术名词（如 "OSPF Cost"）
        """
        terms = []

        # 1. 从测试步骤提取命令
        for step in test_case.get("steps", []):
            if step.get("command") and not step["command"].startswith("display"):
                terms.append(step["command"])

        # 2. 从标题提取功能关键词
        title = test_case.get("title", "")
        keywords = self._extract_keywords(title)
        terms.extend(keywords)

        # 3. 从 TLV 因子提取技术名词
        for factor in test_case.get("traceability", {}).get("tlv_factors", []):
            term = factor.split(".")[-1].replace("_", " ")
            terms.append(term)

        return self._deduplicate(terms)

    def _extract_keywords(self, text: str) -> List[str]:
        """提取技术关键词"""
        # 技术术语模式
        patterns = [
            r'[A-Z]{2,}',  # 如 OSPF, BGP, ARP
            r'[\u4e00-\u9fa5]{2,}配置',  # 如 "接口配置", "路由配置"
            r'[\u4e00-\u9fa5]{2,}功能',  # 如 "扫描功能", "固化功能"
        ]

        keywords = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            keywords.extend(matches)

        return keywords

    def _deduplicate(self, terms: List[str]) -> List[str]:
        """去重并保持顺序"""
        seen = set()
        unique = []
        for term in terms:
            if term and term not in seen:
                seen.add(term)
                unique.append(term)
        return unique
```

### 自动文档引用生成

```python
def generate_press_references(test_case: Dict[str, Any]) -> List[Dict]:
    """
    为测试用例生成 Press 手册引用

    Returns:
        Press 引用列表，格式:
        [
            {
                "module": "ARP自动扫描、固化",
                "chapter": "配置命令",
                "section": "arp scan keepalive enable",
                "content": "命令说明...",
                "command_example": "arp scan keepalive enable",
                "relevance_score": 0.95
            }
        ]
    """
    extractor = TestSearchTermExtractor()
    search_terms = extractor.extract_terms(test_case)

    references = []
    for term in search_terms[:3]:  # 使用前3个搜索词
        from scripts.utils.data_search_h3c_example import search_code
        from scripts.utils.cmd_extractors import extract_module_name

        result = search_code(
            auto_select_index(term),
            term,
            top_k=3
        )

        for item in result:
            references.append({
                "module": extract_module_name(item.get("title_2", "")),
                "chapter": item.get("title_2", ""),
                "section": item.get("path", ""),
                "content": item.get("content", "")[:500],
                "command_example": item.get("cmd", ""),
                "relevance_score": calculate_relevance(item, term)
            })

    return references
```

## 性能优化

### 批量搜索

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def batch_search(queries: List[Dict], max_workers: int = 4) -> List[Dict]:
    """
    批量搜索多个查询

    Args:
        queries: [
            {"query": "display ospf", "index": "cmd_ke"},
            {"query": "OSPF配置", "index": "press_config_des"}
        ]
    """
    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_query = {
            executor.submit(
                search_code,
                q["index"],
                q["query"],
                q.get("max_results", 5)
            ): q for q in queries
        }

        for future in as_completed(future_to_query):
            query = future_to_query[future]
            try:
                result = future.result()
                results.append({
                    "query": query["query"],
                    "index": query["index"],
                    "results": result
                })
            except Exception as e:
                results.append({
                    "query": query["query"],
                    "error": str(e)
                })

    return results
```


## 高级用法

### 命令语法深度分析

```python
from scripts.utils.cmd_extractors import PressContentExtractor

def analyze_command_syntax(content: str) -> Dict[str, Any]:
    """深度分析命令语法"""
    extractor = PressContentExtractor()

    return {
        "syntax": extractor.extract_command_syntax(content),
        "parameters": extractor.extract_parameters(content),
        "view": extractor.extract_view(content),
        "usage_notes": extractor.extract_usage_notes(content),
        "examples": extractor.extract_examples(content),
        "related_commands": extractor.extract_related_commands(content)
    }
```

### 配置步骤智能解析

```python
import re

def parse_config_steps(content: str) -> List[Dict]:
    """解析配置步骤"""
    pattern = r'\((\d+)\)\s*([^\n]+?)\n\*\*([^*]+)\*\*'
    matches = re.findall(pattern, content)

    steps = []
    for step_num, description, command in matches:
        steps.append({
            "step_number": int(step_num),
            "description": description.strip('。'),
            "command": command.strip()
        })

    return steps
```

### 结果相关性评分

```python
def score_relevance(result: Dict, query: str) -> float:
    """计算结果相关性分数 (0-100)"""
    score = 0.0

    # 标题完全匹配 (+50分)
    if query in result.get("title_2", ""):
        score += 50

    # 命令匹配 (+30分)
    if query in result.get("cmd", ""):
        score += 30

    # 内容关键词 (+5分/个)
    keywords = query.split()
    for keyword in keywords:
        if keyword in result.get("content", "").lower():
            score += 5

    return min(score, 100)
```

## 故障排除

### 搜索无结果诊断

```python
def troubleshoot_search(query: str, index: str) -> List[str]:
    """诊断搜索问题"""
    suggestions = []

    # 1. 检查查询长度
    if len(query) < 3:
        suggestions.append("查询太短，建议使用3个以上字符")

    # 2. 尝试不同的索引
    for alt_index in ["cmd_ke", "press_config_des", "v9_press_example"]:
        if alt_index != index:
            result = search_code(alt_index, query, max_results=1)
            if result:
                suggestions.append(f"尝试使用索引: {alt_index}")

    # 3. 提供查询建议
    if "display" not in query.lower() and index == "cmd_ke":
        suggestions.append("命令搜索建议包含 'display' 关键词")

    return suggestions
```

### 多索引联合搜索

```python
def multi_index_search(query: str, max_results_per_index: int = 3) -> Dict[str, List]:
    """在多个索引中搜索并合并结果"""
    indexes = ["cmd_ke", "press_config_des", "v9_press_example", "design_ke"]

    all_results = {}
    for index in indexes:
        results = search_code(index, query, max_results_per_index)
        all_results[index] = results

    return all_results
```

## 实用技巧

### 提高搜索准确率的查询示例

```python
# ✅ 好的查询
good_queries = [
    "display ospf peer",      # 具体命令
    "OSPF接口配置",           # 明确功能
    "ARP Keepalive使能"        # 技术术语组合
]

# ❌ 差的查询
bad_queries = [
    "配置",                   # 太模糊
    "路由",                   # 太宽泛
    "怎么做"                  # 不够专业
]
```

## 下一步

- 查看 **SKILL.md** 了解基本用法
- 查看 **INDEX_FORMATS.md** 了解索引字段格式
- 查看 **PARSING.md** 了解内容解析方法
- 查看 **scripts/examples/** 中的使用示例
