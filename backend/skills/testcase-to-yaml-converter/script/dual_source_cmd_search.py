#!/usr/bin/env python3
"""
双源并发检索脚本（本地 cmd.txt 优先）

功能：
1. 同时检索本地 cmd.txt 和云端 cmd_ke 库
2. 本地结果优先，云端结果作为 fallback
3. 输出合并后的最终结果

用法：
    python script/dual_source_cmd_search.py \
        --description "display ospf peer" \
        --indexname "cmd_ke" \
        --local-file "/path/to/Local KE/cmd/cmd.txt" \
        --output-dir "./rounds"


AI_FingerPrint_UUID: 20260525-zqN556JN
"""

import os
import sys
import json
import argparse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed


def search_local_cmd_txt(local_file: str, query: str) -> list:
    """
    检索本地 cmd.txt 文件

    Args:
        local_file: cmd.txt 文件路径
        query: 关键词

    Returns:
        匹配的结果列表
    """
    results = []

    if not os.path.exists(local_file):
        print(f"  [dual_source] ⚠️ 本地 cmd.txt 不存在: {local_file}")
        return results

    query_lower = query.lower()

    with open(local_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # 支持管道符格式: 命令 | 说明
            if '|' in line:
                parts = line.split('|', 1)
                cmd_part = parts[0].strip()
                desc_part = parts[1].strip() if len(parts) > 1 else ""

                if query_lower in cmd_part.lower():
                    results.append({
                        'content': line,
                        'cmd': cmd_part,
                        'description': desc_part,
                        'source': 'local',
                        'line_number': line_num,
                        'file_path': local_file
                    })
            else:
                # 整行匹配
                if query_lower in line.lower():
                    results.append({
                        'content': line,
                        'cmd': line,
                        'description': '',
                        'source': 'local',
                        'line_number': line_num,
                        'file_path': local_file
                    })

    print(f"  [dual_source] 本地 cmd.txt 检索 '{query}': {len(results)} 条结果")
    return results


def search_cloud_cmd_ke(description: str, cloud_index: str = 'cmd_ke') -> list:
    """
    检索云端 KE 库

    Args:
        description: 描述关键词
        cloud_index: 云端 KE 库索引名（默认: cmd_ke）

    Returns:
        云端检索结果列表
    """
    results = []

    # 使用同目录下的 data_search_h3c_example.py
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_search_path = os.path.join(script_dir, 'data_search_h3c_example.py')

    if not os.path.exists(data_search_path):
        print(f"  [dual_source] ⚠️ data_search_h3c_example.py 不存在: {data_search_path}")
        return results

    # 直接导入
    sys.path.insert(0, script_dir)
    try:
        from data_search_h3c_example import search_code
        cloud_results = search_code(cloud_index, description)
        if cloud_results:
            for r in cloud_results:
                r['source'] = 'cloud'
            results = cloud_results
        print(f"  [dual_source] 云端 cmd_ke 检索 '{description}': {len(results)} 条结果")
    except Exception as e:
        print(f"  [dual_source] ❌ 云端 cmd_ke 检索失败: {e}")

    return results


def merge_results(local_results: list, cloud_results: list) -> list:
    """
    合并结果，本地优先

    Args:
        local_results: 本地检索结果
        cloud_results: 云端检索结果

    Returns:
        合并后的结果列表
    """
    merged = list(local_results)  # 本地优先

    # 去重: 本地已有内容则跳过
    local_cmds = set()
    for r in local_results:
        cmd = r.get('cmd', r.get('content', '')).strip().lower()
        if cmd:
            local_cmds.add(cmd)

    for r in cloud_results:
        cmd = r.get('cmd', r.get('content', '')).strip().lower()
        if cmd not in local_cmds:
            merged.append(r)

    return merged


def main():
    parser = argparse.ArgumentParser(description='双源并发检索（本地 cmd.txt 优先）')
    parser.add_argument('--description', required=True, help='检索描述关键词')
    parser.add_argument('--indexname', default='cmd_ke', help='云端 KE 库索引名（默认: cmd_ke）')
    parser.add_argument('--local-file', required=True,
                        help='本地 cmd.txt 文件路径')
    parser.add_argument('--output-dir', default='.',
                        help='输出目录（默认: 当前目录）')

    args = parser.parse_args()

    print(f"\n  🔍 [dual_source] 开始双源检索: '{args.description}'")
    print(f"    本地文件: {args.local_file}")
    print(f"    云端索引: {args.indexname}")
    print(f"    输出目录: {args.output_dir}")

    # 确保输出目录存在
    os.makedirs(args.output_dir, exist_ok=True)

    # 并发检索（本地 + 云端）
    local_results = []
    cloud_results = []

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_local = executor.submit(search_local_cmd_txt, args.local_file, args.description)
        future_cloud = executor.submit(search_cloud_cmd_ke, args.description, args.indexname)

        for future in as_completed([future_local, future_cloud]):
            try:
                result = future.result()
                if future == future_local:
                    local_results = result
                elif future == future_cloud:
                    cloud_results = result
            except Exception as e:
                print(f"  [dual_source] ❌ 检索任务失败: {e}")

    # 合并结果（本地优先）
    merged_results = merge_results(local_results, cloud_results)

    # 选择最终结果
    if merged_results:
        final_result = merged_results[0]
        source_info = final_result.get('source', 'unknown')
        print(f"\n  [dual_source] ✅ 最终选定结果 (来源: {source_info}):")
        print(f"     {final_result.get('content', '')[:120]}")
    else:
        final_result = None
        print(f"\n  [dual_source] ⚠️ 本地和云端均无匹配结果")

    # 构建元信息
    meta = {
        'query': args.description,
        'search_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'local_results': len(local_results),
        'cloud_results': len(cloud_results),
        'total_merged': len(merged_results),
        'local_file': args.local_file,
        'cloud_index': args.indexname,
        'final_selection': final_result,
        'selection_reason': '本地优先: 本地cmd.txt匹配' if local_results else 'Fallback: 云端cmd_ke匹配' if cloud_results else '无结果',
        'all_results': merged_results[:10]  # 最多保留10条
    }

    # 写入 cmd_verify_final.log
    log_path = os.path.join(args.output_dir, 'cmd_verify_final.log')
    with open(log_path, 'w', encoding='utf-8') as f:
        if final_result:
            f.write(final_result.get('cmd', final_result.get('content', '')))
        else:
            f.write(f"# 未找到匹配: {args.description}")
    print(f"  [dual_source] 📝 已写入: {log_path}")

    # 写入 cmd_verify_final_meta.json
    meta_path = os.path.join(args.output_dir, 'cmd_verify_final_meta.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"  [dual_source] 📝 已写入: {meta_path}")

    print(f"  [dual_source] ✅ 双源检索完成\n")


if __name__ == '__main__':
    main()
