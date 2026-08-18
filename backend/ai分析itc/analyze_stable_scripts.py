# -*- coding: utf-8 -*-
"""
临时脚本 - 分析ITC任务中的稳定脚本
"""

import os
import sys
import pandas as pd
from datetime import datetime

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from itcApi import itcTaskOperation
from models import db, TestScript, ScriptExecution
from sqlalchemy import desc
from app import app

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

def fetch_task_scripts(itc_api, task_ids):
    all_scripts = []
    for task_id in task_ids:
        print('获取任务 %s 的脚本数据...' % task_id)
        try:
            result = itc_api.get_task_scripts(taskId=int(task_id))
            if result and isinstance(result, list):
                scripts = result
                for script in scripts:
                    # ITC执行结果字段:
                    # resultType: 数字编码 (如 2, 4, 5)
                    # resultTypeName: 字符串名称 (如 "NG", "OK", "ERROR")
                    # 使用 resultTypeName 字段获取字符串名称
                    result_type_name = script.get('resultTypeName', '')
                    result_type = script.get('resultType', 0)
                    script_info = {
                        '任务ID': task_id,
                        '脚本名称': script.get('scriptName', ''),
                        '执行结果': str(result_type_name) if result_type_name else str(result_type),  # 确保是字符串
                        'NG原因': script.get('ngReason', script.get('errorMsg', '')),
                        'itc_script_id': script.get('id', ''),
                    }
                    all_scripts.append(script_info)
            else:
                print('  任务 %s 无数据' % task_id)
        except Exception as e:
            print('  获取任务 %s 失败: %s' % (task_id, e))
    df = pd.DataFrame(all_scripts)
    print('\n总共获取 %d 个脚本记录' % len(df))
    # 打印执行结果分布
    if len(df) > 0:
        print('\n执行结果分布:')
        print(df['执行结果'].value_counts())
    return df

def check_script_is_flaky(script_name, version='V9'):
    """
    检查脚本的is_flaky字段
    
    Args:
        script_name: 脚本名称
        version: 版本号
    
    Returns:
        dict: {is_flaky: bool, is_stable: bool, reason: str}
    """
    result = {'is_flaky': False, 'is_stable': False, 'reason': ''}
    
    with app.app_context():
        # 查询该脚本
        script = TestScript.query.filter(
            TestScript.script_name == script_name,
            TestScript.version == version,
            TestScript.svn_status == 'active'
        ).first()
        
        if not script:
            result['reason'] = '数据库中未找到该脚本(%s版本)' % version
            return result
        
        # 检查is_flaky字段
        # is_flaky=1 表示flaky脚本（不稳定）
        # is_flaky=0 或 NULL 表示稳定脚本
        if script.is_flaky == 1:
            result['is_flaky'] = True
            result['is_stable'] = False
            result['reason'] = 'is_flaky=1，Flaky脚本（不稳定）'
        else:
            result['is_flaky'] = False
            result['is_stable'] = True
            result['reason'] = 'is_flaky=0，稳定脚本'
    
    return result

def main():
    print('=' * 60)
    print('ITC任务稳定脚本分析')
    print('=' * 60)
    
    task_ids = [231684, 231682, 231653, 231647, 231613, 231609, 231681, 231636]
    version = 'V9'
    
    print('\n【第一步】从ITC获取任务数据...')
    itc_api = itcTaskOperation()
    df = fetch_task_scripts(itc_api, task_ids)
    
    if len(df) == 0:
        print('未获取到脚本数据')
        return
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    raw_file = os.path.join(OUTPUT_DIR, 'ITC原始数据_%s.xlsx' % timestamp)
    df.to_excel(raw_file, index=False)
    print('原始数据已保存: %s' % raw_file)
    
    print('\n【第二步】筛选NG和ERROR脚本并去重...')
    version = 'V9'
    
    # ITC执行结果字段: resultTypeName 是字符串名称
    # 筛选NG和ERROR的脚本
    ng_error_df = df[df['执行结果'].isin(['NG', 'ERROR'])]
    print('ITC数据中NG+ERROR脚本数: %d' % len(ng_error_df))
    
    # 按脚本名称去重：保留最新任务（任务ID最大的）中的执行信息
    # 并记录所有关联任务ID及重复次数
    ng_error_df = ng_error_df.sort_values('任务ID', ascending=False)
    
    # 统计每个脚本的任务ID列表和重复次数
    script_task_info = ng_error_df.groupby('脚本名称').agg({
        '任务ID': lambda x: list(x),  # 所有任务ID列表
        'NG原因': 'first'  # 取最新任务的NG原因
    }).reset_index()
    script_task_info['任务ID列表'] = script_task_info['任务ID'].apply(lambda x: ','.join(map(str, x)))
    script_task_info['重复次数'] = script_task_info['任务ID'].apply(len)
    script_task_info['最新任务ID'] = script_task_info['任务ID'].apply(lambda x: x[0])  # 已按降序排列，第一个是最新
    
    # 去重后的数据（保留最新任务的信息）
    ng_error_df_dedup = ng_error_df.drop_duplicates(subset=['脚本名称'], keep='first')
    # 添加重复次数和任务ID列表信息
    ng_error_df_dedup = ng_error_df_dedup.merge(
        script_task_info[['脚本名称', '重复次数', '任务ID列表']],
        on='脚本名称',
        how='left'
    )
    print('去重后NG+ERROR脚本数: %d' % len(ng_error_df_dedup))
    print('其中多次失败脚本数: %d' % len(ng_error_df_dedup[ng_error_df_dedup['重复次数'] > 1]))
    
    stable_scripts = []
    flaky_scripts = []
    not_found_scripts = []
    
    for _, row in ng_error_df_dedup.iterrows():
        script_name = row['脚本名称']
        print('\n检查脚本: %s' % script_name)
        
        check_result = check_script_is_flaky(script_name, version)
        
        # 判断结果
        if '未找到' in check_result['reason']:
            not_found_scripts.append({
                '最新任务ID': row['任务ID'],
                '脚本名称': script_name,
                '执行结果': row['执行结果'],
                'NG原因': row['NG原因'],
                '是否稳定脚本': '未找到',
                'is_flaky': '',
                '判断原因': check_result['reason'],
                '重复次数': row.get('重复次数', 1),
                '任务ID列表': row.get('任务ID列表', str(row['任务ID']))
            })
            print('  ? 未找到: %s (重复%d次)' % (check_result['reason'], row.get('重复次数', 1)))
        elif check_result['is_stable']:
            stable_scripts.append({
                '最新任务ID': row['任务ID'],
                '脚本名称': script_name,
                '执行结果': row['执行结果'],
                'NG原因': row['NG原因'],
                '是否稳定脚本': '是',
                'is_flaky': 0,
                '判断原因': check_result['reason'],
                '重复次数': row.get('重复次数', 1),
                '任务ID列表': row.get('任务ID列表', str(row['任务ID']))
            })
            print('  ✓ 稳定脚本: %s (重复%d次)' % (check_result['reason'], row.get('重复次数', 1)))
        else:
            flaky_scripts.append({
                '最新任务ID': row['任务ID'],
                '脚本名称': script_name,
                '执行结果': row['执行结果'],
                'NG原因': row['NG原因'],
                '是否稳定脚本': '否',
                'is_flaky': 1,
                '判断原因': check_result['reason'],
                '重复次数': row.get('重复次数', 1),
                '任务ID列表': row.get('任务ID列表', str(row['任务ID']))
            })
            print('  ✗ Flaky脚本: %s (重复%d次)' % (check_result['reason'], row.get('重复次数', 1)))
    
    print('\n' + '=' * 60)
    print('分析结果统计')
    print('=' * 60)
    print('稳定脚本数: %d' % len(stable_scripts))
    print('Flaky脚本数: %d' % len(flaky_scripts))
    print('数据库未找到脚本数: %d' % len(not_found_scripts))
    
    # 保存结果到Excel
    result_file = os.path.join(OUTPUT_DIR, '稳定脚本分析结果_%s.xlsx' % timestamp)
    all_result = stable_scripts + flaky_scripts + not_found_scripts
    result_df = pd.DataFrame(all_result)
    result_df.to_excel(result_file, index=False)
    print('\n结果已保存: %s' % result_file)
    
    # 分别保存稳定脚本（只输出稳定脚本文件）
    if len(stable_scripts) > 0:
        stable_file = os.path.join(OUTPUT_DIR, '稳定脚本列表_%s.xlsx' % timestamp)
        stable_df = pd.DataFrame(stable_scripts)
        stable_df.to_excel(stable_file, index=False)
        print('稳定脚本列表已保存: %s' % stable_file)
    
    print('\n' + '=' * 60)
    print('分析结果')
    print('=' * 60)
    if len(stable_scripts) > 0:
        print('\n稳定脚本（is_flaky=0或NULL，当前NG/ERROR）:')
        for s in stable_scripts[:20]:
            print('  %s: 执行结果=%s' % (s['脚本名称'], s['执行结果']))
        if len(stable_scripts) > 20:
            print('  ... 还有 %d 个稳定脚本' % (len(stable_scripts) - 20))
    else:
        print('\n没有找到稳定脚本')

if __name__ == '__main__':
    main()