# -*- coding: utf-8 -*-
"""
ITC任务AI分析脚本 - 输入任务列表，选择是否只分析稳定脚本，执行AI分析
"""

import os
import sys
import json
import pandas as pd
from datetime import datetime

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from ai_analysis_service_minimax import AIAnalysisServiceMiniMax
from itcApi import ITCApi

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_stable_scripts(df, version='V9'):
    """
    匹配稳定脚本（连续9次OK后NG的脚本）
    
    Args:
        df: 包含脚本执行数据的DataFrame
        version: 版本号，用于筛选脚本
    
    Returns:
        DataFrame: 稳定脚本的DataFrame
    """
    # 需要从数据库或历史执行记录中判断是否为稳定脚本
    # 这里简化处理，实际需要连接数据库查询
    from models import db, TestScript, ScriptExecution
    from sqlalchemy import desc
    from app import app
    
    stable_script_names = []
    
    try:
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
                    # 按时间倒序，所以第10次是最早的，第1次是最新的
                    recent_9_ok = all(e.status == 'OK' for e in executions[:9])
                    tenth_ng = executions[9].status in ['NG', 'ERROR', 'fail']
                    
                    if recent_9_ok and tenth_ng:
                        stable_script_names.append(script.script_name)
                        print(f'  稳定脚本: {script.script_name}')
            
            print(f'找到 {len(stable_script_names)} 个稳定脚本')
        
        # 从输入DataFrame中筛选稳定脚本
        if '脚本名称' in df.columns:
            stable_df = df[df['脚本名称'].isin(stable_script_names)]
        else:
            stable_df = df[df['script_name'].isin(stable_script_names)]
        
        return stable_df
        
    except Exception as e:
        print(f'查询稳定脚本失败: {e}')
        return pd.DataFrame()


def fetch_task_scripts(itc_api, task_ids):
    """
    从ITC获取指定任务的脚本执行数据
    
    Args:
        itc_api: ITC API实例
        task_ids: 任务ID列表
    
    Returns:
        DataFrame: 脚本执行数据
    """
    all_scripts = []
    
    for task_id in task_ids:
        print(f"获取任务 {task_id} 的脚本数据...")
        try:
            # 获取任务的脚本执行结果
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
                    
        except Exception as e:
            print(f"获取任务 {task_id} 失败: {e}")
    
    df = pd.DataFrame(all_scripts)
    print(f"总共获取 {len(df)} 个脚本记录")
    return df


def analyze_scripts(df, only_stable=False, version='V9'):
    """
    执行AI分析
    
    Args:
        df: 脚本数据DataFrame
        only_stable: 是否只分析稳定脚本
        version: 版本号，用于筛选稳定脚本
    
    Returns:
        DataFrame: 包含AI分析结果的DataFrame
    """
    # 如果只分析稳定脚本
    if only_stable:
        print("筛选稳定脚本...")
        stable_df = get_stable_scripts(df, version=version)
        if len(stable_df) == 0:
            print("没有找到稳定脚本，将分析所有失败脚本")
            analyze_df = df[df['执行结果'].isin(['NG', 'ERROR', 'fail'])]
        else:
            analyze_df = stable_df
    else:
        # 分析所有失败脚本
        analyze_df = df[df['执行结果'].isin(['NG', 'ERROR', 'fail'])]
    
    print(f"需要分析的脚本数: {len(analyze_df)}")
    
    if len(analyze_df) == 0:
        print("没有需要分析的脚本")
        return df
    
    # 初始化AI分析服务
    print("初始化AI分析服务...")
    ai_service = AIAnalysisServiceMiniMax()
    
    # 执行分析
    results = []
    for i, row in analyze_df.iterrows():
        script_name = row.get('脚本名称', row.get('script_name', ''))
        error_message = row.get('NG原因', row.get('error_message', ''))
        
        print(f"\n[{i+1}/{len(analyze_df)}] {script_name}")
        
        try:
            result = ai_service.analyze_failure(
                script_name=script_name,
                error_message=error_message,
                log_content=None,  # 日志需要单独获取
                script_content=None
            )
            
            category = result.get('category', 'unknown')
            reason = result.get('reason', '')
            suggestion = result.get('suggestion', '')
            confidence = result.get('confidence', 0)
            
            # 更新行数据
            row_data = row.to_dict()
            row_data['AI分析分类'] = category
            row_data['AI分析原因'] = reason
            row_data['AI分析建议'] = suggestion
            row_data['AI分析置信度'] = confidence
            row_data['AI分析详情'] = json.dumps(result, ensure_ascii=False)
            
            results.append(row_data)
            print(f"  ✓ 分析完成: {category} (置信度: {confidence})")
            
        except Exception as e:
            print(f"  ✗ 分析失败: {e}")
            row_data = row.to_dict()
            row_data['AI分析分类'] = '分析失败'
            row_data['AI分析原因'] = str(e)
            results.append(row_data)
    
    result_df = pd.DataFrame(results)
    return result_df


def save_results(df, output_dir=None):
    """
    保存分析结果
    
    Args:
        df: 结果DataFrame
        output_dir: 输出目录
    
    Returns:
        str: 输出文件路径
    """
    if output_dir is None:
        output_dir = OUTPUT_DIR
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(output_dir, f"ITC任务AI分析结果_{timestamp}.xlsx")
    
    df.to_excel(output_file, index=False)
    print(f"\n结果已保存: {output_file}")
    
    return output_file


def main_interactive():
    """交互式主函数"""
    print("=" * 60)
    print("ITC任务AI分析")
    print("=" * 60)
    
    # 输入任务ID列表
    print("\n请输入ITC任务ID列表（多个任务用逗号分隔，如: 218942,218943）:")
    task_input = input().strip()
    
    if not task_input:
        print("未输入任务ID，退出")
        return
    
    task_ids = [t.strip() for t in task_input.split(',') if t.strip()]
    print(f"任务列表: {task_ids}")
    
    # 选择是否只分析稳定脚本
    print("\n是否只分析稳定脚本（连续9次OK后NG的脚本）?")
    print("  y - 是，先匹配稳定脚本再分析")
    print("  n - 否，直接分析所有失败脚本")
    choice = input().strip().lower()
    
    only_stable = choice == 'y'
    print(f"选择: {'只分析稳定脚本' if only_stable else '分析所有失败脚本'}")
    
    # 初始化ITC API
    print("\n初始化ITC API...")
    itc_api = ITCApi()
    
    # 获取任务脚本数据
    df = fetch_task_scripts(itc_api, task_ids)
    
    if len(df) == 0:
        print("未获取到脚本数据")
        return
    
    # 执行AI分析
    result_df = analyze_scripts(df, only_stable=only_stable)
    
    # 保存结果
    output_file = save_results(result_df)
    
    # 显示统计
    print("\n" + "=" * 60)
    print("分析统计")
    print("=" * 60)
    print(f"总脚本数: {len(df)}")
    print(f"失败脚本数: {len(df[df['执行结果'].isin(['NG', 'ERROR', 'fail'])])}")
    print(f"已分析数: {len(result_df)}")
    
    if 'AI分析分类' in result_df.columns:
        print("\n分类统计:")
        category_counts = result_df['AI分析分类'].value_counts()
        for cat, count in category_counts.items():
            print(f"  {cat}: {count}")


def main_with_args(task_ids, only_stable=False, version='V9'):
    """
    带参数的主函数，供API调用
    
    Args:
        task_ids: 任务ID列表
        only_stable: 是否只分析稳定脚本
        version: 版本号，用于筛选稳定脚本
    
    Returns:
        str: 输出文件路径
    """
    print("=" * 60)
    print(f"ITC任务AI分析 - 任务: {task_ids}, 版本: {version}")
    print("=" * 60)
    
    # 初始化ITC API
    itc_api = ITCApi()
    
    # 获取任务脚本数据
    df = fetch_task_scripts(itc_api, task_ids)
    
    if len(df) == 0:
        print("未获取到脚本数据")
        return None
    
    # 执行AI分析
    result_df = analyze_scripts(df, only_stable=only_stable, version=version)
    
    # 保存结果
    output_file = save_results(result_df)
    
    return output_file


if __name__ == '__main__':
    main_interactive()