# -*- coding: utf-8 -*-
"""
规格补齐脚本统计脚本
统计从5月6号到现在，Gerrit评审commit信息包含"规格补齐"的所有新增test开头的py脚本
统计：总数、已merge数、入库率、详细列表（提交人、提交时间）
"""
import datetime
import os
import re
import pandas as pd
from pygerrit2 import GerritRestAPI, HTTPBasicAuth
import time

# 配置Gerrit服务器信息
GERRIT_URL = 'http://10.99.72.149:8080'
GERRIT_USER = 'admin'
GERRIT_PASSWORD = 'IYvGlhEbmzZzEjngHNqzRzyDlLChX18f+vKiKMhk/Q'

# 项目名称
PROJECT_NAME = 'Pre-archiving-cmwtest'

# 时间范围：从5月6号到5月29号
START_DATE = "2026-05-06"
END_DATE = "2026-05-29"

# 筛选关键词
COMMIT_KEYWORD = "规格补齐"

# 新增脚本匹配规则：test开头的py脚本
NEW_SCRIPT_PATTERN = r'^/test.*\.py$'

try:
    auth = HTTPBasicAuth(GERRIT_USER, GERRIT_PASSWORD)
    rest = GerritRestAPI(GERRIT_URL, auth=auth)
    print("Gerrit登录成功")
except Exception as e:
    print(f"Gerrit登录失败: {e}")
    exit(1)


def fetch_changes_by_status(status, start_date, end_date):
    """
    获取指定状态和时间范围内的changes
    status: merged, open, abandoned
    """
    changes = []
    more_changes = True
    start = 0
    limit = 500
    
    while more_changes:
        # 构建查询参数
        if status == "merged":
            query = f"status:{status} mergedafter:{start_date} mergedbefore:{end_date} project:{PROJECT_NAME}"
        else:
            query = f"status:{status} after:{start_date} before:{end_date} project:{PROJECT_NAME}"
        
        params = {
            "q": query,
            "start": start,
            "n": limit
        }
        
        try:
            response = rest.get("/changes/", params=params)
            if response:
                changes.extend(response)
                if len(response) < limit:
                    more_changes = False
                else:
                    start += limit
            else:
                more_changes = False
        except Exception as e:
            print(f"获取changes失败: {e}")
            more_changes = False
    
    return changes


def fetch_all_changes_in_range(start_date, end_date):
    """
    获取时间范围内所有状态的changes（merged, open, abandoned）
    """
    all_changes = []
    
    # 获取已merged的
    print(f"获取已merged的changes ({start_date} - {end_date})...")
    merged_changes = fetch_changes_by_status("merged", start_date, end_date)
    print(f"  已获取 {len(merged_changes)} 条merged记录")
    all_changes.extend(merged_changes)
    
    # 获取open状态的（还在评审中）
    print(f"获取open状态的changes...")
    open_changes = fetch_changes_by_status("open", start_date, end_date)
    print(f"  已获取 {len(open_changes)} 条open记录")
    all_changes.extend(open_changes)
    
    # 获取abandoned状态的（已放弃）
    print(f"获取abandoned状态的changes...")
    abandoned_changes = fetch_changes_by_status("abandoned", start_date, end_date)
    print(f"  已获取 {len(abandoned_changes)} 条abandoned记录")
    all_changes.extend(abandoned_changes)
    
    return all_changes


def get_change_detail(change):
    """
    获取change的详细信息
    """
    try:
        change_number = change['_number']
        change_id = change['change_id']
        
        # 获取当前revision信息
        change_version = rest.get(
            f"/changes/?q={change_number}&o=CURRENT_REVISION&o=CURRENT_COMMIT&o=CURRENT_FILES&o=DOWNLOAD_COMMANDS"
        )
        if not change_version:
            return None
        
        change_version = change_version[-1]
        revision_id = change_version.get('current_revision')
        
        if not revision_id:
            return None
        
        # 获取文件列表
        files_info = rest.get(f"/changes/{change_id}/revisions/{revision_id}/files")
        if not files_info:
            return None
        
        file_list = list(files_info.keys())
        
        # 获取提交人
        owner_id = change.get('owner', {}).get('_account_id')
        if owner_id:
            owner_info = rest.get(f"/accounts/{owner_id}")
            owner_name = owner_info.get('username', 'unknown')
            owner_display_name = owner_info.get('name', owner_name)
        else:
            owner_name = 'unknown'
            owner_display_name = 'unknown'
        
        # 获取提交时间
        created_time = change.get('created', '')
        updated_time = change.get('updated', '')
        
        # 对于merged状态，获取merge时间
        merged_time = None
        if change.get('status') == 'MERGED':
            merged_time = change.get('submitted', '')
        
        return {
            'change_number': change_number,
            'change_id': change_id,
            'subject': change.get('subject', ''),
            'status': change.get('status', ''),
            'owner': owner_name,
            'owner_display_name': owner_display_name,
            'created': created_time,
            'updated': updated_time,
            'merged_time': merged_time,
            'files': file_list,
            'revision_id': revision_id
        }
    except Exception as e:
        print(f"获取change详情失败: {change.get('_number', 'unknown')}, 错误: {e}")
        return None


def filter_new_test_scripts(files):
    """
    从文件列表中筛选新增的test开头py脚本
    只返回新增文件（不是修改文件）
    """
    new_scripts = []
    for file_path in files:
        # 排除 /COMMIT_MSG 和 /MERGE_LIST 等特殊文件
        if file_path.startswith('/'):
            continue
        
        # 匹配test开头的py脚本
        file_name = os.path.basename(file_path)
        if file_name.startswith('test') and file_name.endswith('.py'):
            new_scripts.append(file_path)
    
    return new_scripts


def analyze_changes(changes):
    """
    分析changes，筛选包含"规格补齐"的commit，统计新增脚本
    增加去重逻辑：同一脚本多次提交时，优先保留MERGED记录，其次保留最新记录
    """
    results = []
    script_stats = {
        'total_scripts': 0,
        'merged_scripts': 0,
        'open_scripts': 0,
        'abandoned_scripts': 0,
        'duplicate_count': 0  # 重复脚本数量
    }
    
    script_details = []  # 详细列表
    script_dict = {}  # 用于去重的字典：key=脚本路径，value=脚本信息列表
    
    print(f"\n开始分析 {len(changes)} 条changes...")
    
    for i, change in enumerate(changes):
        if i % 50 == 0:
            print(f"  处理进度: {i}/{len(changes)}")
        
        subject = change.get('subject', '')
        
        # 筛选commit信息包含"规格补齐"
        if COMMIT_KEYWORD not in subject:
            continue
        
        # 获取详细信息
        detail = get_change_detail(change)
        if not detail:
            continue
        
        # 筛选新增的test开头py脚本
        new_scripts = filter_new_test_scripts(detail['files'])
        
        if new_scripts:
            # 记录每个脚本的信息
            for script in new_scripts:
                script_info = {
                    '脚本路径': script,
                    '脚本名称': os.path.basename(script),
                    '提交人': detail['owner'],
                    '提交人姓名': detail['owner_display_name'],
                    '提交时间': detail['created'],
                    '评审编号': detail['change_number'],
                    '评审状态': detail['status'],
                    'merge时间': detail['merged_time'] if detail['merged_time'] else '',
                    '评审标题': detail['subject'],
                    '_status_priority': get_status_priority(detail['status'])  # 用于排序
                }
                
                # 存入字典（同一脚本可能有多次提交）
                if script not in script_dict:
                    script_dict[script] = [script_info]
                else:
                    script_dict[script].append(script_info)
    
    # 去重处理：对每个脚本，选择最佳记录
    print(f"\n开始去重处理...")
    for script_path, script_list in script_dict.items():
        if len(script_list) > 1:
            script_stats['duplicate_count'] += len(script_list) - 1
            print(f"  发现重复脚本: {os.path.basename(script_path)}, 共{len(script_list)}条记录")
            
        # 选择最佳记录：优先MERGED，其次按提交时间排序取最新
        best_record = select_best_script_record(script_list)
        script_details.append(best_record)
        
        # 统计（基于去重后的记录）
        script_stats['total_scripts'] += 1
        if best_record['评审状态'] == 'MERGED':
            script_stats['merged_scripts'] += 1
        elif best_record['评审状态'] == 'OPEN':
            script_stats['open_scripts'] += 1
        elif best_record['评审状态'] == 'ABANDONED':
            script_stats['abandoned_scripts'] += 1
    
    return script_stats, script_details


def get_status_priority(status):
    """
    获取评审状态的优先级（用于排序选择最佳记录）
    MERGED > OPEN > ABANDONED
    """
    priority_map = {
        'MERGED': 3,
        'OPEN': 2,
        'ABANDONED': 1
    }
    return priority_map.get(status, 0)


def select_best_script_record(script_list):
    """
    从同一脚本的多次提交记录中选择最佳记录
    选择规则：
    1. 优先选择已MERGED的记录
    2. 如果有多条MERGED记录，选择merge时间最晚的
    3. 如果没有MERGED记录，选择提交时间最新的
    """
    # 按状态优先级和提交时间排序
    sorted_list = sorted(script_list, key=lambda x: (
        x['_status_priority'],  # 状态优先级（MERGED最高）
        x['提交时间'] if x['提交时间'] else '',  # 提交时间（用于比较）
        x['merge时间'] if x['merge时间'] else ''  # merge时间（用于MERGED记录的二次排序）
    ), reverse=True)
    
    # 移除内部排序字段
    best_record = sorted_list[0]
    del best_record['_status_priority']
    
    return best_record


def generate_report(script_stats, script_details, output_file):
    """
    生成统计报告
    """
    # 计算入库率
    total = script_stats['total_scripts']
    merged = script_stats['merged_scripts']
    merge_rate = (merged / total * 100) if total > 0 else 0
    
    print("\n" + "="*60)
    print("规格补齐脚本统计报告（已去重）")
    print("="*60)
    print(f"统计时间范围: {START_DATE} 至 {END_DATE}")
    print(f"筛选条件: commit信息包含'{COMMIT_KEYWORD}'，新增test开头的py脚本")
    print("-"*60)
    print(f"原始评审记录数: {len(script_details) + script_stats['duplicate_count']}")
    print(f"去重后脚本总数: {total}")
    print(f"重复提交的脚本数: {script_stats['duplicate_count']}")
    print("-"*60)
    print(f"已merge脚本数: {merged}")
    print(f"还在评审中(OPEN): {script_stats['open_scripts']}")
    print(f"已放弃(ABANDONED): {script_stats['abandoned_scripts']}")
    print(f"入库率: {merge_rate:.2f}%")
    print("="*60)
    
    # 按提交人统计
    if script_details:
        df = pd.DataFrame(script_details)
        
        # 按提交人汇总
        owner_stats = df.groupby('提交人').agg({
            '脚本名称': 'count',
            '评审状态': lambda x: (x == 'MERGED').sum()
        }).reset_index()
        owner_stats.columns = ['提交人', '提交脚本数', '已merge数']
        owner_stats['入库率'] = (owner_stats['已merge数'] / owner_stats['提交脚本数'] * 100).round(2)
        owner_stats = owner_stats.sort_values('提交脚本数', ascending=False)
        
        print("\n按提交人统计:")
        print("-"*60)
        for _, row in owner_stats.iterrows():
            print(f"{row['提交人']}: 提交{row['提交脚本数']}个, 已merge{row['已merge数']}个, 入库率{row['入库率']}%")
    
    # 保存到Excel
    if script_details:
        df_details = pd.DataFrame(script_details)
        
        # 创建Excel文件
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # 详细列表sheet
            df_details.to_excel(writer, sheet_name='脚本详细列表', index=False)
            
            # 按提交人统计sheet
            owner_stats.to_excel(writer, sheet_name='按提交人统计', index=False)
            
            # 总体统计sheet
            summary_df = pd.DataFrame([{
                '统计时间范围': f"{START_DATE} 至 {END_DATE}",
                '筛选条件': f"commit信息包含'{COMMIT_KEYWORD}'，新增test开头py脚本",
                '原始评审记录数': len(script_details) + script_stats['duplicate_count'],
                '去重后脚本总数': total,
                '重复提交的脚本数': script_stats['duplicate_count'],
                '已merge脚本数': merged,
                '还在评审中': script_stats['open_scripts'],
                '已放弃': script_stats['abandoned_scripts'],
                '入库率': f"{merge_rate:.2f}%"
            }])
            summary_df.to_excel(writer, sheet_name='总体统计', index=False)
            
            # 重复脚本说明sheet（如果有重复）
            if script_stats['duplicate_count'] > 0:
                duplicate_info = {
                    '统计说明': ['以下脚本被多次提交评审，去重逻辑：优先保留MERGED记录，其次保留最新提交记录'],
                    '重复脚本总数': [script_stats['duplicate_count']]
                }
                duplicate_summary_df = pd.DataFrame(duplicate_info)
                duplicate_summary_df.to_excel(writer, sheet_name='重复脚本说明', index=False)
        
        print(f"\n详细结果已保存到: {output_file}")
        if script_stats['duplicate_count'] > 0:
            print(f"共发现 {script_stats['duplicate_count']} 个脚本被多次提交(已去重)")
    else:
        print("\n没有找到符合条件的脚本")


def main():
    print("="*60)
    print("规格补齐脚本统计工具")
    print("="*60)
    print(f"时间范围: {START_DATE} 至 {END_DATE}")
    print(f"筛选条件: commit信息包含'{COMMIT_KEYWORD}'")
    print(f"脚本类型: test开头的py脚本")
    print("="*60)
    
    # 获取所有changes
    changes = fetch_all_changes_in_range(START_DATE, END_DATE)
    print(f"\n总共获取 {len(changes)} 条评审记录")
    
    # 分析changes
    script_stats, script_details = analyze_changes(changes)
    
    # 生成报告
    output_file = '规格补齐脚本统计报告_去重.xlsx'
    generate_report(script_stats, script_details, output_file)
    
    # 关闭session
    if hasattr(rest, "session"):
        rest.session.close()
        print("\nGerrit session已关闭")


if __name__ == '__main__':
    main()