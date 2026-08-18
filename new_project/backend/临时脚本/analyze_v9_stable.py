# -*- coding: utf-8 -*-
"""
分析V9任务的稳定脚本（不执行AI分析）
"""

import os
import sys
import pandas as pd
from datetime import datetime

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from itcApi import itcTaskOperation

# 任务ID列表（V9版本）
TASK_IDS = [231684, 231682, 231653, 231647, 231613, 231609, 231681, 231636]
VERSION = 'V9'

def fetch_task_scripts(itc_api, task_ids):
    """从ITC获取指定任务的脚本执行数据"""
    all_scripts = []
    
    for task_id in task_ids:
        print(f"获取任务 {task_id} 的脚本数据...")
        try:
            # 获取任务的脚本执行结果
            result = itc_api.get_task_scripts(taskId=int(task_id))
            
            if result:
                # result可能是直接列表
                scripts = result if isinstance(result, list) else result.get('data', [])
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
                    print(f"  - {script_info['脚本名称']}: {script_info['执行结果']}")
                    
        except Exception as e:
            print(f"获取任务 {task_id} 失败: {e}")
    
    df = pd.DataFrame(all_scripts)
    print(f"\n总共获取 {len(df)} 个脚本记录")
    return df


def check_script_is_stable(script_name, version='V9'):
    """
    检查单个脚本是否是稳定脚本（连续9次OK后NG）
    
    Args:
        script_name: 脚本名称
        version: 版本号
    
    Returns:
        dict: {is_stable: bool, reason: str}
    """
    from models import db, TestScript, ScriptExecution
    from sqlalchemy import desc
    from app import app
    
    result = {'is_stable': False, 'reason': ''}
    
    try:
        with app.app_context():
            # 查询该脚本
            script = TestScript.query.filter(
                TestScript.script_name == script_name,
                TestScript.version == version,
                TestScript.svn_status == 'active'
            ).first()
            
            if not script:
                result['reason'] = f'数据库中未找到该脚本({version}版本)'
                return result
            
            # 查询历史执行记录（按时间倒序，取最近10次）
            executions = ScriptExecution.query.filter(
                ScriptExecution.script_id == script.id
            ).order_by(desc(ScriptExecution.executed_at)).limit(10).all()
            
            if len(executions) < 10:
                result['reason'] = f'执行记录不足10次(只有{len(executions)}次)'
                return result
            
            # 检查稳定脚本条件：前9次OK，第10次NG
            # 按时间倒序，第1次是最新的，第10次是最早的
            recent_9_statuses = [e.status for e in executions[:9]]
            tenth_status = executions[9].status
            
            recent_9_ok = all(s == 'OK' for s in recent_9_statuses)
            tenth_ng = tenth_status in ['NG', 'ERROR', 'fail']
            
            if recent_9_ok and tenth_ng:
                result['is_stable'] = True
                result['reason'] = '前9次OK后NG，稳定脚本'
            else:
                result['reason'] = f'最近9次状态: {recent_9_statuses}, 第10次: {tenth_status}'
            
        return result
        
    except Exception as e:
        result['reason'] = f'查询失败: {e}'
        return result


def main():
    """主函数"""
    print("=" * 60)
    print(f"分析V9任务稳定脚本（不执行AI分析）")
    print(f"任务ID: {TASK_IDS}")
    print("=" * 60)
    
    # 第一步：获取ITC任务脚本数据
    print("\n【第一步】获取ITC任务脚本数据...")
    itc_api = itcTaskOperation()
    df = fetch_task_scripts(itc_api, TASK_IDS)
    
    if len(df) == 0:
        print("未获取到脚本数据")
        return
    
    # 第二步：筛选失败脚本并检查是否稳定脚本
    print("\n【第二步】筛选失败脚本并检查是否稳定脚本...")
    if '脚本名称' in df.columns:
        # 筛选NG/ERROR的脚本
        ng_df = df[df['执行结果'].isin(['NG', 'ERROR', 'fail'])]
        print(f"ITC任务中失败脚本数: {len(ng_df)}")
        
        stable_scripts = []
        non_stable_scripts = []
        
        for _, row in ng_df.iterrows():
            script_name = row['脚本名称']
            print(f"\n检查脚本: {script_name}")
            
            # 查询数据库判断是否稳定脚本
            check_result = check_script_is_stable(script_name, version=VERSION)
            
            if check_result['is_stable']:
                stable_scripts.append({
                    '任务ID': row['任务ID'],
                    '脚本名称': script_name,
                    '执行结果': row['执行结果'],
                    'NG原因': row['NG原因'],
                    '是否稳定脚本': '是',
                    '判断原因': check_result['reason']
                })
                print(f"  ✓ 稳定脚本: {check_result['reason']}")
            else:
                non_stable_scripts.append({
                    '任务ID': row['任务ID'],
                    '脚本名称': script_name,
                    '执行结果': row['执行结果'],
                    'NG原因': row['NG原因'],
                    '是否稳定脚本': '否',
                    '判断原因': check_result['reason']
                })
                print(f"  ✗ 非稳定脚本: {check_result['reason']}")
        
        print(f"\n稳定脚本数: {len(stable_scripts)}")
        print(f"非稳定脚本数: {len(non_stable_scripts)}")
    
    # 保存结果
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(backend_dir, f"V9任务稳定脚本分析_{timestamp}.xlsx")
    
    # 合并稳定和非稳定脚本
    all_result = stable_scripts + non_stable_scripts
    
    # 添加其他脚本（非失败的）
    ok_df = df[~df['执行结果'].isin(['NG', 'ERROR', 'fail'])]
    for _, row in ok_df.iterrows():
        all_result.append({
            '任务ID': row['任务ID'],
            '脚本名称': row['脚本名称'],
            '执行结果': row['执行结果'],
            'NG原因': row['NG原因'],
            '是否稳定脚本': '-',
            '判断原因': '非失败脚本，不检查'
        })
    
    result_df = pd.DataFrame(all_result)
    result_df.to_excel(output_file, index=False)
    print(f"\n结果已保存: {output_file}")
    
    print("\n" + "=" * 60)
    print("分析完成（未执行AI分析）")
    print("=" * 60)


if __name__ == '__main__':
    main()