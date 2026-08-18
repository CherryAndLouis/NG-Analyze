#!/usr/bin/env python3
"""
多文件融合处理器
用于将一个文件夹下的多个文件内容融合在一起，相互参考生成测试用例

功能：
1. 扫描指定文件夹下的所有输入文件
2. 识别相关/相似的模块
3. 融合多个文件中描述同一功能的内容
4. 提供统一的模块视图用于测试用例生成





AI_FingerPrint_UUID: 20260507-E9KHwwe5
"""

import os
import sys
import json
import re
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass
from difflib import SequenceMatcher

# 确保能找到同目录下的模块
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

try:
    from input_parser import InputParser, InputValidator
    from reference_manager import KeywordExtractor
except ImportError as e:
    print(f"导入模块失败: {e}")
    InputParser = None
    InputValidator = None
    KeywordExtractor = None


@dataclass
class MergedModule:
    """融合后的模块"""
    module_name: str
    module_name_full: str
    content: str
    source_files: List[str]
    original_modules: List[Dict]
    keywords: Set[str]


class MultiFileMerger:
    """多文件融合处理器"""

    def __init__(self, verbose: bool = False):
        """
        初始化融合处理器

        Args:
            verbose: 是否输出详细信息
        """
        self.verbose = verbose
        self.parser = InputParser(verbose=verbose) if InputParser else None
        self.validator = InputValidator() if InputValidator else None
        self.keyword_extractor = KeywordExtractor() if KeywordExtractor else None

    def merge_folder(
        self,
        folder_path: str,
        merge_strategy: str = "smart",
        similarity_threshold: float = 0.6
    ) -> List[MergedModule]:
        """
        融合文件夹下的所有文件

        Args:
            folder_path: 文件夹路径
            merge_strategy: 融合策略 (smart/group_by_name/group_by_keyword/none)
            similarity_threshold: 相似度阈值

        Returns:
            融合后的模块列表
        """
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"多文件融合处理")
            print(f"{'='*60}")
            print(f"文件夹: {folder_path}")
            print(f"融合策略: {merge_strategy}")
            print(f"相似度阈值: {similarity_threshold}")

        # 1. 扫描并解析所有文件
        all_modules = self._scan_and_parse(folder_path)

        if not all_modules:
            print("未找到任何模块")
            return []

        if self.verbose:
            print(f"\n共解析出 {len(all_modules)} 个原始模块")

        # 2. 根据策略融合模块
        if merge_strategy == "none":
            # 不融合，直接返回
            return [self._create_merged_module(m, [m]) for m in all_modules]

        elif merge_strategy == "group_by_name":
            # 按名称分组
            merged = self._merge_by_name(all_modules, similarity_threshold)

        elif merge_strategy == "group_by_keyword":
            # 按关键词分组
            merged = self._merge_by_keyword(all_modules)

        else:  # smart
            # 智能融合（名称 + 关键词）
            merged = self._smart_merge(all_modules, similarity_threshold)

        if self.verbose:
            print(f"\n融合后: {len(merged)} 个模块")

        return merged

    def _scan_and_parse(self, folder_path: str) -> List[Dict]:
        """扫描并解析文件夹下的所有文件"""
        if not self.parser:
            print("错误: InputParser 不可用")
            return []

        all_modules = []
        file_count = 0

        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                ext = os.path.splitext(file)[1].lower()

                # 支持的文件类型
                if ext not in ['.json', '.txt', '.md']:
                    continue

                try:
                    file_count += 1
                    if self.verbose:
                        print(f"\n解析文件 {file_count}: {file}")

                    # 解析文件
                    input_type = 'json' if ext == '.json' else ('md' if ext == '.md' else 'txt')
                    modules = self.parser.parse(file_path, input_type)

                    # 为每个模块添加来源文件信息
                    for m in modules:
                        m['_source_file'] = file_path
                        m['_source_file_name'] = file

                    all_modules.extend(modules)

                    if self.verbose:
                        print(f"  提取了 {len(modules)} 个模块")

                except Exception as e:
                    if self.verbose:
                        print(f"  解析失败: {e}")

        return all_modules

    def _merge_by_name(self, modules: List[Dict], threshold: float) -> List[MergedModule]:
        """按模块名称相似度融合"""
        groups = []
        used = set()

        for i, m1 in enumerate(modules):
            if i in used:
                continue

            group = [m1]
            used.add(i)

            name1 = m1.get("module_name", "")
            full1 = m1.get("module_name_full", "")

            for j, m2 in enumerate(modules):
                if j in used:
                    continue

                name2 = m2.get("module_name", "")
                full2 = m2.get("module_name_full", "")

                # 计算名称相似度
                name_sim = SequenceMatcher(None, name1, name2).ratio()
                full_sim = SequenceMatcher(None, full1, full2).ratio()

                if max(name_sim, full_sim) >= threshold:
                    group.append(m2)
                    used.add(j)

            groups.append(group)

        # 过滤掉None值，避免空组导致的None返回
        return [m for m in [self._create_merged_module_from_group(g) for g in groups] if m is not None]

    def _merge_by_keyword(self, modules: List[Dict]) -> List[MergedModule]:
        """按关键词融合"""
        if not self.keyword_extractor:
            return [self._create_merged_module(m, [m]) for m in modules]

        # 提取每个模块的关键词
        module_keywords = []
        for m in modules:
            text = m.get("module_name", "") + " " + m.get("content", "")
            keywords = self.keyword_extractor.extract(text)
            m['_keywords'] = keywords
            module_keywords.append((m, keywords))

        # 按关键词分组
        groups = []
        used = set()

        for i, (m1, kw1) in enumerate(module_keywords):
            if i in used:
                continue

            group = [m1]
            used.add(i)

            for j, (m2, kw2) in enumerate(module_keywords):
                if j in used:
                    continue

                # 计算关键词重叠度
                if kw1 and kw2:
                    intersection = len(kw1 & kw2)
                    union = len(kw1 | kw2)
                    jaccard = intersection / union if union > 0 else 0

                    # 如果有足够的重叠，合并
                    if jaccard >= 0.3 or intersection >= 2:
                        group.append(m2)
                        used.add(j)

            groups.append(group)

        # 过滤掉None值，避免空组导致的None返回
        return [m for m in [self._create_merged_module_from_group(g) for g in groups] if m is not None]

    def _smart_merge(self, modules: List[Dict], threshold: float) -> List[MergedModule]:
        """智能融合（名称 + 关键词 + 内容）"""
        # 先提取关键词
        if self.keyword_extractor:
            for m in modules:
                text = m.get("module_name", "") + " " + m.get("content", "")
                m['_keywords'] = self.keyword_extractor.extract(text)

        groups = []
        used = set()

        for i, m1 in enumerate(modules):
            if i in used:
                continue

            group = [m1]
            used.add(i)

            name1 = m1.get("module_name", "")
            kw1 = m1.get("_keywords", set())
            content1 = m1.get("content", "")[:500]

            for j, m2 in enumerate(modules):
                if j in used:
                    continue

                name2 = m2.get("module_name", "")
                kw2 = m2.get("_keywords", set())
                content2 = m2.get("content", "")[:500]

                # 计算多维度相似度
                name_sim = SequenceMatcher(None, name1, name2).ratio()
                content_sim = SequenceMatcher(None, content1, content2).ratio()

                # 关键词重叠度
                kw_overlap = 0
                if kw1 and kw2:
                    intersection = len(kw1 & kw2)
                    union = len(kw1 | kw2)
                    kw_overlap = intersection / union if union > 0 else 0

                # 综合评分
                # 名称权重最高，关键词次之，内容最低
                total_sim = 0.4 * name_sim + 0.4 * kw_overlap + 0.2 * content_sim

                if total_sim >= threshold:
                    group.append(m2)
                    used.add(j)

            groups.append(group)

        # 过滤掉None值，避免空组导致的None返回
        return [m for m in [self._create_merged_module_from_group(g) for g in groups] if m is not None]

    def _create_merged_module_from_group(self, group: List[Dict]) -> MergedModule:
        """从一组模块创建融合模块"""
        if not group:
            return None

        # 选择最佳名称（最长的）
        best_name = ""
        best_full = ""
        for m in group:
            name = m.get("module_name", "")
            full = m.get("module_name_full", "")
            if len(full) > len(best_full):
                best_full = full
            if len(name) > len(best_name):
                best_name = name

        # 合并内容
        contents = []
        source_files = []
        for m in group:
            content = m.get("content", "")
            if content and content not in contents:
                contents.append(content)
            source_file = m.get("_source_file", "")
            if source_file and source_file not in source_files:
                source_files.append(source_file)

        merged_content = "\n\n--- 相关内容 ---\n\n".join(contents)

        # 合并关键词
        all_keywords = set()
        for m in group:
            all_keywords.update(m.get("_keywords", set()))

        return MergedModule(
            module_name=best_name,
            module_name_full=best_full,
            content=merged_content,
            source_files=source_files,
            original_modules=group,
            keywords=all_keywords
        )

    def _create_merged_module(self, base: Dict, group: List[Dict]) -> MergedModule:
        """创建单个融合模块"""
        return MergedModule(
            module_name=base.get("module_name", ""),
            module_name_full=base.get("module_name_full", ""),
            content=base.get("content", ""),
            source_files=[base.get("_source_file", "")],
            original_modules=group,
            keywords=base.get("_keywords", set())
        )

    def to_dict_list(self, merged_modules: List[MergedModule]) -> List[Dict]:
        """转换为字典列表（兼容原有格式）"""
        result = []
        for mm in merged_modules:
            result.append({
                "module_name": mm.module_name,
                "module_name_full": mm.module_name_full,
                "content": mm.content,
                "_source_files": mm.source_files,
                "_merged_count": len(mm.original_modules)
            })
        return result


def merge_folder_inputs(
    folder_path: str,
    merge_strategy: str = "smart",
    similarity_threshold: float = 0.6,
    verbose: bool = False
) -> List[Dict]:
    """
    融合文件夹输入的便捷函数

    Args:
        folder_path: 文件夹路径
        merge_strategy: 融合策略 (smart/group_by_name/group_by_keyword/none)
        similarity_threshold: 相似度阈值
        verbose: 是否详细输出

    Returns:
        融合后的模块列表
    """
    merger = MultiFileMerger(verbose=verbose)
    merged_modules = merger.merge_folder(folder_path, merge_strategy, similarity_threshold)
    return merger.to_dict_list(merged_modules)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="多文件融合处理器")
    parser.add_argument("--folder", "-f", required=True, help="输入文件夹路径")
    parser.add_argument("--strategy", "-s", default="smart",
                        choices=["smart", "group_by_name", "group_by_keyword", "none"],
                        help="融合策略")
    parser.add_argument("--threshold", "-t", type=float, default=0.6, help="相似度阈值")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--output", "-o", help="输出JSON文件路径")

    args = parser.parse_args()

    modules = merge_folder_inputs(
        args.folder,
        args.strategy,
        args.threshold,
        args.verbose
    )

    print(f"\n最终结果: {len(modules)} 个融合模块")
    for i, m in enumerate(modules, 1):
        print(f"\n{i}. {m['module_name']}")
        print(f"   完整路径: {m['module_name_full']}")
        print(f"   来源文件数: {m['_merged_count']}")
        print(f"   内容长度: {len(m['content'])} 字符")

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(modules, f, ensure_ascii=False, indent=2)
        print(f"\n已保存到: {args.output}")
