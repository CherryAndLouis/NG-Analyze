# -*- coding: utf-8 -*-
"""
规格补齐脚本统计（按组统计版本）
统计时间范围：5月6号到5月29号
"""

import os
import re
import yaml
import pandas as pd
from datetime import datetime
from pygerrit2 import GerritRestAPI, HTTPBasicAuth

# Gerrit配置
GERRIT_URL = 'http://10.99.72.149:8080'
GERRIT_USER = 'admin'
GERRIT_PASSWORD = 'IYvGlhEbmzZzEjngHNqzRzyDlLChX18f+vKiKMhk/Q'
PROJECT_NAME = 'Pre-archiving-cmwtest'

# 时间范围：从5月6号到5月29号
START_DATE = "2026-05-06"
END_DATE = "2026-05-29"

# 筛选关键词
COMMIT_KEYWORD = "规格补齐"

# user_list.yml路径
USER_LIST_PATH = r'C:\Users\l18630\Desktop\lxy\Python\qoder\checklist\user_list.yml'


def load_user_group_mapping():
    """加载用户-组映射关系"""
    with open(USER_LIST_PATH, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    # 解析module下的用户映射
    user_to_group = {}
    if 'module' in data:
        for username, group in data['module'].items():
            user_to_group[username.lower()] = group
    
    return user_to_group


def get_status_priority(status):
    """获取评审状态的优先级"""
    priority_map = {'MERGED': 3, 'OPEN': 2, 'ABANDONED': 1}
    return priority_map.get(status, 0)


def select_best_script_record(script_list):
    """从同一脚本的多次提交记录中选择最佳记录"""
    sorted_list = sorted(script_list, key=lambda x: (
        x['_status_priority'],
        x['提交时间'] if x['提交时间'] else '',
        x['merge时间'] if x['merge时间'] else ''
    ), reverse=True)
    best_record = sorted_list[0]
    del best_record['_status_priority']
    return best_record


def fetch_all_changes_in_range(start_date, end_date):
    """获取指定时间范围内的所有changes"""
    auth = HTTPBasicAuth(GERRIT_USER, GERRIT_PASSWORD)
    rest = GerritRestAPI(url=GERRIT_URL, auth=auth)
    
    print(f"连接Gerrit成功")
    
    all_changes = []
    
    # 获取merged记录
    print(f"获取已merged的changes ({start_date} - {end_date})...")
    merged_query = f"status:merged mergedafter:{start_date} mergedbefore:{end_date} project:{PROJECT_NAME}"
    try:
        merged_changes = rest.get(f'/changes/?q={merged_query}&o=CURRENT_REVISION&o=CURRENT_FILES', timeout=60)
        print(f"  已获取 {len(merged_changes)} 条merged记录")
        all_changes.extend(merged_changes)
    except Exception as e:
        print(f"  获取merged记录异常: {e}")
    
    # 获取open记录
    print("获取open状态的changes...")
    try:
        open_changes = rest.get(f'/changes/?q=status:open project:{PROJECT_NAME}&o=CURRENT_REVISION&o=CURRENT_FILES', timeout=60)
        print(f"  已获取 {len(open_changes)} 条open记录")
        all_changes.extend(open_changes)
    except Exception as e:
        print(f"  获取open记录异常: {e}")
    
    # 获取abandoned记录 - 跳过(查询太慢，主要关注merged即可)
    print("跳过abandoned记录获取(查询太慢)...")
    abandoned_changes = []
    # try:
    #     abandoned_query = f"status:abandoned project:{PROJECT_NAME}"
    #     abandoned_changes = rest.get(f'/changes/?q={abandoned_query}&o=CURRENT_REVISION&o=CURRENT_FILES', timeout=120)
    #     print(f"  已获取 {len(abandoned_changes)} 条abandoned记录")
    #     all_changes.extend(abandoned_changes)
    # except Exception as e:
    #     print(f"  获取abandoned记录异常: {e}")
    
    return rest, all_changes


def analyze_changes(changes, user_to_group):
    """分析changes，筛选包含关键词的commit，统计新增脚本"""
    script_dict = {}
    pattern = re.compile(r'^/test.*\.py$')
    
    print(f"\n开始分析 {len(changes)} 条changes...")
    
    for i, change in enumerate(changes):
        if i % 100 == 0:
            print(f"  处理进度: {i}/{len(changes)}")
        
        subject = change.get('subject', '')
        
        if COMMIT_KEYWORD not in subject:
            continue
        
        change_number = change.get('_number')
        status = change.get('status')
        owner = change.get('owner', {}).get('username', 'unknown')
        created = change.get('created', '')
        merged_time = ''
        if status == 'MERGED':
            merged_time = change.get('updated', '')
        
        # 获取文件列表
        revisions = change.get('revisions', {})
        current_revision = change.get('current_revision', '')
        if current_revision and current_revision in revisions:
            files = revisions[current_revision].get('files', {})
            for file_path in files.keys():
                if pattern.match(file_path):
                    script_info = {
                        '脚本路径': file_path,
                        '脚本名称': os.path.basename(file_path),
                        '提交人': owner,
                        '提交人姓名': owner,
                        '提交时间': created,
                        '评审编号': change_number,
                        '评审状态': status,
                        'merge时间': merged_time if merged_time else '',
                        '评审标题': subject,
                        '_status_priority': get_status_priority(status)
                    }
                    
                    if file_path not in script_dict:
                        script_dict[file_path] = [script_info]
                    else:
                        script_dict[file_path].append(script_info)
    
    # 去重处理
    print(f"\n开始去重处理...")
    script_details = []
    duplicate_count = 0
    
    for script_path, script_list in script_dict.items():
        if len(script_list) > 1:
            duplicate_count += len(script_list) - 1
        
        best_record = select_best_script_record(script_list)
        
        # 添加组信息
        owner_lower = best_record['提交人'].lower()
        best_record['组别'] = user_to_group.get(owner_lower, '未知')
        
        script_details.append(best_record)
    
    return script_details, duplicate_count


def generate_report_with_groups(script_details, duplicate_count, user_to_group, output_file):
    """生成按组统计的报告"""
    if not script_details:
        print("\n没有找到符合条件的脚本！")
        return None
    
    df = pd.DataFrame(script_details)
    
    total_scripts = len(script_details)
    merged_count = len(df[df['评审状态'] == 'MERGED'])
    abandoned_count = len(df[df['评审状态'] == 'ABANDONED'])
    open_count = len(df[df['评审状态'] == 'OPEN'])
    merge_rate = (merged_count / total_scripts * 100) if total_scripts > 0 else 0
    
    print("\n" + "="*60)
    print("规格补齐脚本统计报告（已去重，按组统计）")
    print("="*60)
    print(f"统计时间范围: {START_DATE} 至 {END_DATE}")
    print(f"筛选条件: commit信息包含'{COMMIT_KEYWORD}'，新增test开头的py脚本")
    print("-"*60)
    print(f"原始评审记录数: {len(script_details) + duplicate_count}")
    print(f"去重后脚本总数: {total_scripts}")
    print(f"重复提交的脚本数: {duplicate_count}")
    print("-"*60)
    print(f"已merge脚本数: {merged_count}")
    print(f"还在评审中(OPEN): {open_count}")
    print(f"已放弃(ABANDONED): {abandoned_count}")
    print(f"入库率: {merge_rate:.2f}%")
    print("="*60)
    
    # 按组统计
    print("\n按组统计入库情况:")
    print("-"*60)
    
    group_stats = df.groupby('组别').agg({
        '脚本名称': 'count',
        '评审状态': lambda x: (x == 'MERGED').sum()
    }).reset_index()
    group_stats.columns = ['组别', '提交脚本数', '已入库数']
    group_stats['入库率'] = (group_stats['已入库数'] / group_stats['提交脚本数'] * 100).round(2)
    group_stats = group_stats.sort_values('提交脚本数', ascending=False)
    
    for _, row in group_stats.iterrows():
        print(f"{row['组别']}: 提交{row['提交脚本数']}个, 入库{row['已入库数']}个, 入库率{row['入库率']}%")
    
    # 按提交人统计
    print("\n按提交人统计:")
    print("-"*60)
    
    owner_stats = df.groupby(['提交人', '组别']).agg({
        '脚本名称': 'count',
        '评审状态': lambda x: (x == 'MERGED').sum()
    }).reset_index()
    owner_stats.columns = ['提交人', '组别', '提交脚本数', '已merge数']
    owner_stats['入库率'] = (owner_stats['已merge数'] / owner_stats['提交脚本数'] * 100).round(2)
    owner_stats = owner_stats.sort_values('提交脚本数', ascending=False)
    
    for _, row in owner_stats.head(30).iterrows():
        print(f"{row['提交人']}({row['组别']}): 提交{row['提交脚本数']}个, 入库{row['已merge数']}个, 入库率{row['入库率']}%")
    
    # 保存Excel
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # 总体统计
        summary_df = pd.DataFrame([{
            '统计时间范围': f"{START_DATE} 至 {END_DATE}",
            '筛选条件': f"commit信息包含'{COMMIT_KEYWORD}'，新增test开头py脚本",
            '原始评审记录数': len(script_details) + duplicate_count,
            '去重后脚本总数': total_scripts,
            '重复提交的脚本数': duplicate_count,
            '已merge脚本数': merged_count,
            '还在评审中': open_count,
            '已放弃': abandoned_count,
            '入库率': f"{merge_rate:.2f}%"
        }])
        summary_df.to_excel(writer, sheet_name='总体统计', index=False)
        
        # 按组统计
        group_stats.to_excel(writer, sheet_name='按组统计', index=False)
        
        # 按提交人统计
        owner_stats.to_excel(writer, sheet_name='按提交人统计', index=False)
        
        # 脚本详细列表
        df.to_excel(writer, sheet_name='脚本详细列表', index=False)
        
        # 重复脚本说明
        if duplicate_count > 0:
            duplicate_df = pd.DataFrame([{
                '说明': '以下脚本被多次提交评审，去重逻辑：优先保留MERGED记录，其次保留最新提交记录',
                '重复脚本数': duplicate_count
            }])
            duplicate_df.to_excel(writer, sheet_name='重复脚本说明', index=False)
    
    print(f"\n详细结果已保存到: {output_file}")
    
    return group_stats


def main():
    print("="*60)
    print("规格补齐脚本统计工具（按组统计版本）")
    print("="*60)
    print(f"时间范围: {START_DATE} 至 {END_DATE}")
    print(f"筛选条件: commit信息包含'{COMMIT_KEYWORD}'")
    print(f"脚本类型: test开头的py脚本")
    print("="*60)
    
    # 加载用户-组映射
    user_to_group = load_user_group_mapping()
    print(f"\n已加载 {len(user_to_group)} 个用户的组别映射")
    
    # 获取changes
    rest, changes = fetch_all_changes_in_range(START_DATE, END_DATE)
    print(f"\n总共获取 {len(changes)} 条评审记录")
    
    # 分析changes
    script_details, duplicate_count = analyze_changes(changes, user_to_group)
    
    # 生成报告
    output_file = '规格补齐脚本统计报告_按组.xlsx'
    generate_report_with_groups(script_details, duplicate_count, user_to_group, output_file)
    
    # 关闭session
    if hasattr(rest, "session"):
        rest.session.close()
        print("\nGerrit session已关闭")


if __name__ == '__main__':
    main()