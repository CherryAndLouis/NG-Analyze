# -*- coding: utf-8 -*-
"""
临时脚本 - 分析ITC任务中的稳定脚本
只执行第一步（获取数据）和第二步（识别稳定脚本），不执行AI分析
"""

import os
import sys
import pandas as pd
from datetime import datetime

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from itcApi import ITCApi

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

def fetch_task_scripts(itc_api, task_ids):
    """从ITC获取指定任务的脚本执行数据"""
    all_scripts = []
    
    for task_id in task_ids:
        print(f'获取任务 {task_id} 的脚本数据...')
        try:
            result = itc_api.get_task_scripts(task_id=int(task_id))
            
            if result and 'data' in result:
                scripts = result['data']
                for script in scripts:
                    script_info = {
                        '任务ID': task_id,
                        '脚本名称': script.get('scriptName', ''),
                        '脚本类型': 'TCL' if script.get('scriptName', '').endswith('.tcl') else 'Python',
                        '执行结果': script.get('statusName', script.get('resultType', '')),
                        'NG原因': script.get('ngReason', script.get('errorMsg', '')),
                        'itc_script_id': script.get('id', ''),
                        'itc_feature_name': script.get('featureName', ''),
                    }
                    all_scripts.append(script_info)
                    print(f'  {script_info["脚本名称"]}: {script_info["执行结果"]}')
            else:
                print(f'  任务 {task_id} 无数据或获取失败')
        except Exception as e:
            print(f'  获取任务 {task_id} 失败: {e}')
    
    df = pd.DataFrame(all_scripts)
    print(f'\n总共获取 {len(df)} 个脚本记录')
    return df


def get_stable_scripts_from_db(version='V9'):
    """从数据库查询稳定脚本列表"""
    from models import db, TestScript, ScriptExecution
    from sqlalchemy import desc
    from app import app
    
    stable_script_names = []
    
    with app.app_context():
        # 查询所有NG状态的脚本（区分version）
        ng_scripts = TestScript.query.filter(
            TestScript.version == version,
            TestScript.svn_status == 'active',
            TestScript.status.in_(['NG', 'ERROR'])
        ).all()
        
        print(f'查询到 {len(ng_scripts)} 个{version}版本的NG脚本')
        
        for script in ng_scripts:
            # 查询该脚本的历史执行记录（按时间倒序，取最近10次）
            executions = ScriptExecution.query.filter(
                ScriptExecution.script_id == script.id
            ).order_by(desc(ScriptExecution.executed_at)).limit(10).all()
            
            if len(executions) >= 10:
                # 检查是否满足稳定脚本条件：前9次OK，第10次NG
                recent_9_ok = all(e.status == 'OK' for e in executions[:9])
                tenth_ng = executions[9].status in ['NG', 'ERROR', 'fail']
                
                if recent_9_ok and tenth_ng:
                    stable_script_names.append(script.script_name)
        
        print(f'找到 {len(stable_script_names)} 个稳定脚本（连续9次OK后NG）')
    
    return stable_script_names


def main():
    print('=' * 60)
    print('ITC任务稳定脚本分析（不执行AI分析）')
    print('=' * 60)
    
    # 任务ID列表
    task_ids = [231684, 231682, 231653, 231647, 231613, 231609, 231681, 231636]
    version = 'V9'
    
    # 第一步：从ITC获取数据
    print('\n【第一步】从ITC获取任务数据...')
    itc_api = ITCApi()
    df = fetch_task_scripts(itc_api, task_ids)
    
    if len(df) == 0:
        print('未获取到脚本数据')
        return
    
    # 保存原始数据
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    raw_file = os.path.join(OUTPUT_DIR, f'ITC原始数据_{timestamp}.xlsx')
    df.to_excel(raw_file, index=False)
    print(f'原始数据已保存: {raw_file}')
    
    # 第二步：识别稳定脚本
    print('\n【第二步】从数据库识别稳定脚本...')
    stable_names = get_stable_scripts_from_db(version)
    
    # 筛选NG脚本
    ng_df = df[df['执行结果'].isin(['NG', 'ERROR', 'fail', '失败'])]
    print(f'ITC数据中NG/失败脚本数: {len(ng_df)}')
    
    # 从ITC数据中匹配稳定脚本
    stable_df = df[df['脚本名称'].isin(stable_names)]
    print(f'匹配到的稳定脚本数: {len(stable_df)}')
    
    # 稳定脚本中的NG脚本
    stable_ng_df = stable_df[stable_df['执行结果'].isin(['NG', 'ERROR', 'fail', '失败'])]
    print(f'稳定脚本中本次NG的脚本数: {len(stable_ng_df)}')
    
    # 保存结果
    result_file = os.path.join(OUTPUT_DIR, f'稳定脚本分析结果_{timestamp}.xlsx')
    
    # 创建结果DataFrame
    result_data = []
    for _, row in stable_ng_df.iterrows():
        result_data.append({
            '任务ID': row['任务ID'],
            '脚本名称': row['脚本名称'],
            '脚本类型': row['脚本类型'],
            '执行结果': row['执行结果'],
            'NG原因': row['NG原因'],
            'itc_script_id': row['itc_script_id'],
            '稳定脚本标识': '是（连续9次OK后NG）'
        })
    
    result_df = pd.DataFrame(result_data)
    result_df.to_excel(result_file, index=False)
    print(f'\n结果已保存: {result_file}')
    
    # 显示结果
    print('\n' + '=' * 60)
    print('分析结果')
    print('=' * 60)
    if len(result_df) > 0:
        print('\n稳定脚本（本次NG）:')
        for _, row in result_df.iterrows():
            print(f'  {row["脚本名称"]}: {row["执行结果"]}')
    else:
        print('\n没有匹配到稳定脚本')


if __name__ == '__main__':
    main()