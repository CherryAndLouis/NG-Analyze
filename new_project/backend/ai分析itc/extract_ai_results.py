# -*- coding: utf-8 -*-
"""
提取AI分析结果 - 将Excel中的AI分析结果提取为更清晰的格式
重点提取reason字段，便于查看分析原因
从AI分析详情列的JSON中提取reason字段
"""

import os
import json
import pandas as pd
from datetime import datetime

OUTPUT_DIR = r"C:\Users\l18630\Desktop\lxy\Python\qoder\backend\ai分析itc"

def main():
    print("=" * 60)
    print("提取AI分析结果")
    print("=" * 60)
    
    # 查找最新的AI分析结果文件
    files = [f for f in os.listdir(OUTPUT_DIR) if f.startswith('完整AI分析结果') and f.endswith('.xlsx')]
    if not files:
        print("未找到AI分析结果文件")
        return
    
    # 按时间排序，取最新的
    files.sort(reverse=True)
    latest_file = files[0]
    input_file = os.path.join(OUTPUT_DIR, latest_file)
    print(f"读取文件: {latest_file}")
    
    # 读取Excel
    df = pd.read_excel(input_file)
    print(f"总记录数: {len(df)}")
    
    # 查看列名
    print(f"列名: {df.columns.tolist()}")
    
    # 从AI分析详情列提取reason字段
    if 'AI分析详情' in df.columns:
        print("从AI分析详情列提取reason字段...")
        df['AI分析原因'] = df['AI分析详情'].apply(extract_reason_from_json)
    
    # 提取关键列
    key_columns = ['脚本名称', 'AI分析分类', 'AI分析原因', 'AI分析建议', 'AI分析置信度', 'NG原因']
    
    # 检查是否存在这些列
    available_columns = [col for col in key_columns if col in df.columns]
    missing_columns = [col for col in key_columns if col not in df.columns]
    
    if missing_columns:
        print(f"缺少列: {missing_columns}")
    
    # 创建提取结果（保留所有列，添加AI分析原因）
    extract_df = df.copy()
    
    # 只保留有AI分析的记录
    if 'AI分析分类' in extract_df.columns:
        extract_df = extract_df[extract_df['AI分析分类'].notna() & (extract_df['AI分析分类'] != '')]
    
    print(f"有AI分析的记录数: {len(extract_df)}")
    
    # 保存提取结果（包含所有列）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(OUTPUT_DIR, f"AI分析结果提取_{timestamp}.xlsx")
    extract_df.to_excel(output_file, index=False)
    print(f"\n提取结果已保存: {output_file}")
    print(f"保留所有列: {extract_df.columns.tolist()}")
    
    # 统计分类分布
    if 'AI分析分类' in extract_df.columns:
        print("\n分类统计:")
        category_counts = extract_df['AI分析分类'].value_counts()
        for cat, count in category_counts.items():
            print(f"  {cat}: {count}")
    
    # 显示部分结果示例
    if len(extract_df) > 0:
        print("\n示例结果（前5条）:")
        for i, row in extract_df.head(5).iterrows():
            print(f"\n[{i+1}] {row.get('脚本名称', 'N/A')}")
            print(f"    分类: {row.get('AI分析分类', 'N/A')}")
            if 'AI分析原因' in row:
                reason = row.get('AI分析原因', 'N/A')
                if pd.notna(reason) and reason:
                    # 截取前100字符显示
                    reason_short = str(reason)[:100] + '...' if len(str(reason)) > 100 else str(reason)
                    print(f"    原因: {reason_short}")
            if 'AI分析建议' in row:
                suggestion = row.get('AI分析建议', 'N/A')
                if pd.notna(suggestion) and suggestion:
                    suggestion_short = str(suggestion)[:80] + '...' if len(str(suggestion)) > 80 else str(suggestion)
                    print(f"    建议: {suggestion_short}")

def extract_reason_from_json(detail_str):
    """从AI分析详情JSON字符串中提取reason字段"""
    if not detail_str or pd.isna(detail_str):
        return ''
    try:
        # 尝试解析JSON
        detail = json.loads(str(detail_str))
        reason = detail.get('reason', '')
        # 清理reason中的标签
        if reason and '<reason>' in reason:
            import re
            match = re.search(r'<reason>(.*?)</reason>', reason, re.DOTALL)
            if match:
                reason = match.group(1).strip()
        return reason
    except (json.JSONDecodeError, TypeError):
        return ''

if __name__ == '__main__':
    main()