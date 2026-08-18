# -*- coding: utf-8 -*-
"""
基于已生成的Excel文件进行按组统计
"""

import yaml
import pandas as pd

# 文件路径
EXCEL_FILE = r'C:\Users\l18630\Desktop\lxy\Python\qoder\checklist\规格补齐脚本统计报告_去重.xlsx'
USER_LIST_PATH = r'C:\Users\l18630\Desktop\lxy\Python\qoder\checklist\user_list.yml'
OUTPUT_FILE = r'C:\Users\l18630\Desktop\lxy\Python\qoder\checklist\规格补齐脚本统计报告_按组.xlsx'


def load_user_group_mapping():
    """加载用户-组映射关系"""
    with open(USER_LIST_PATH, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    user_to_group = {}
    if 'module' in data:
        for username, group in data['module'].items():
            user_to_group[username.lower()] = group
    
    return user_to_group


def main():
    # 加载用户-组映射
    user_to_group = load_user_group_mapping()
    print(f"已加载 {len(user_to_group)} 个用户的组别映射")
    
    # 读取Excel文件
    df = pd.read_excel(EXCEL_FILE, sheet_name='脚本详细列表')
    print(f"已读取 {len(df)} 条脚本记录")
    
    # 添加组别信息
    df['组别'] = df['提交人'].apply(lambda x: user_to_group.get(x.lower(), '未知'))
    
    # 按组统计
    group_stats = df.groupby('组别').agg({
        '脚本名称': 'count',
        '评审状态': lambda x: (x == 'MERGED').sum()
    }).reset_index()
    group_stats.columns = ['组别', '提交脚本数', '已入库数']
    group_stats['入库率'] = (group_stats['已入库数'] / group_stats['提交脚本数'] * 100).round(2)
    group_stats = group_stats.sort_values('提交脚本数', ascending=False)
    
    # 输出结果
    print("\n" + "="*60)
    print("规格补齐脚本统计（按组统计）")
    print("统计时间范围: 2026-05-06 至 2026-05-29")
    print("="*60)
    print("\n按组统计入库情况:")
    print("-"*60)
    
    for _, row in group_stats.iterrows():
        print(f"{row['组别']}: 提交{row['提交脚本数']}个, 入库{row['已入库数']}个, 入库率{row['入库率']}%")
    
    print("-"*60)
    print(f"总计: {group_stats['提交脚本数'].sum()}个脚本, {group_stats['已入库数'].sum()}个已入库")
    
    # 按提交人统计（带组别）
    owner_stats = df.groupby(['提交人', '组别']).agg({
        '脚本名称': 'count',
        '评审状态': lambda x: (x == 'MERGED').sum()
    }).reset_index()
    owner_stats.columns = ['提交人', '组别', '提交脚本数', '已merge数']
    owner_stats['入库率'] = (owner_stats['已merge数'] / owner_stats['提交脚本数'] * 100).round(2)
    owner_stats = owner_stats.sort_values('提交脚本数', ascending=False)
    
    # 保存Excel
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        # 总体统计
        total_scripts = len(df)
        merged_count = len(df[df['评审状态'] == 'MERGED'])
        summary_df = pd.DataFrame([{
            '统计时间范围': '2026-05-06 至 2026-05-29',
            '去重后脚本总数': total_scripts,
            '已merge脚本数': merged_count,
            '入库率': f"{(merged_count/total_scripts*100):.2f}%"
        }])
        summary_df.to_excel(writer, sheet_name='总体统计', index=False)
        
        # 按组统计
        group_stats.to_excel(writer, sheet_name='按组统计', index=False)
        
        # 按提交人统计
        owner_stats.to_excel(writer, sheet_name='按提交人统计', index=False)
        
        # 脚本详细列表（带组别）
        df.to_excel(writer, sheet_name='脚本详细列表', index=False)
    
    print(f"\n详细结果已保存到: {OUTPUT_FILE}")


if __name__ == '__main__':
    main()