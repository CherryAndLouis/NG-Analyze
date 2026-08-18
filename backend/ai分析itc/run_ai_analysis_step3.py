# -*- coding: utf-8 -*-
"""
步骤3：对非Flaky脚本进行AI分析

运行方法：
python run_ai_analysis_step3.py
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

# 输出目录
OUTPUT_DIR = r"C:\Users\l18630\Desktop\lxy\Python\qoder\backend\ai分析itc"

# 输入Excel文件路径（自动查找最新的）
def find_latest_excel():
    """查找最新的ITC任务NG_ERROR分析Excel文件"""
    files = [f for f in os.listdir(OUTPUT_DIR) if f.startswith('ITC任务NG_ERROR分析_') and f.endswith('.xlsx')]
    if not files:
        return None
    # 按文件名中的时间戳排序，取最新的
    files.sort(reverse=True)
    return os.path.join(OUTPUT_DIR, files[0])

INPUT_EXCEL = find_latest_excel()


def analyze_non_flaky_scripts(input_excel: str):
    """
    步骤3：对非Flaky脚本进行AI分析
    
    Args:
        input_excel: 输入Excel文件路径（步骤1和2生成的）
    """
    print("=" * 60)
    print("步骤3：对非Flaky脚本进行AI分析")
    print("=" * 60)
    
    # 读取Excel获取非Flaky脚本
    df = pd.read_excel(input_excel, sheet_name='NG_ERROR脚本详情')
    
    # 筛选非Flaky脚本
    non_flaky_df = df[df['Flaky标记'] == '非Flaky']
    
    print(f"共有 {len(non_flaky_df)} 个非Flaky脚本需要AI分析")
    
    if len(non_flaky_df) == 0:
        print("没有非Flaky脚本，无需进行AI分析")
        return
    
    # 导入AI分析服务
    print("初始化AI分析服务...")
    ai_service = AIAnalysisServiceMiniMax()
    
    # 分析结果列表
    ai_results = []
    
    total_count = len(non_flaky_df)
    success_count = 0
    fail_count = 0
    
    for idx, row in non_flaky_df.iterrows():
        script_name = row['脚本名称']
        ng_reason = row['NG原因']
        
        # 进度显示
        current_idx = idx - non_flaky_df.index[0] + 1
        print(f"\n[{current_idx}/{total_count}] 正在分析脚本: {script_name}")
        
        try:
            # 进行AI分析
            result = ai_service.analyze_failure(
                script_name=script_name,
                error_message=ng_reason if pd.notna(ng_reason) else '',
                log_content=None,
                script_content=None
            )
            
            ai_results.append({
                '所属任务ID': row['所属任务ID'],
                '所有任务ID': row['所有任务ID'],
                '重复次数': row['重复次数'],
                '脚本名称': script_name,
                '模块名称': row['模块名称'],
                '执行结果': row['执行结果'],
                'NG原因': ng_reason if pd.notna(ng_reason) else '',
                'AI分析分类': ai_service.get_category_name(result.get('category', 'unknown')),
                'AI分析置信度': result.get('confidence', 0),
                'AI分析建议': result.get('suggestion', ''),
                'AI分析详情': json.dumps(result, ensure_ascii=False)
            })
            
            print(f"  ✓ 分析完成: {ai_service.get_category_name(result.get('category', 'unknown'))}")
            success_count += 1
            
        except Exception as e:
            print(f"  ✗ 分析失败: {e}")
            ai_results.append({
                '所属任务ID': row['所属任务ID'],
                '所有任务ID': row['所有任务ID'],
                '重复次数': row['重复次数'],
                '脚本名称': script_name,
                '模块名称': row['模块名称'],
                '执行结果': row['执行结果'],
                'NG原因': ng_reason if pd.notna(ng_reason) else '',
                'AI分析分类': '分析失败',
                'AI分析置信度': 0,
                'AI分析建议': str(e),
                'AI分析详情': ''
            })
            fail_count += 1
    
    # 保存AI分析结果到新Excel
    print("\n" + "=" * 60)
    print("保存AI分析结果")
    print("=" * 60)
    
    ai_df = pd.DataFrame(ai_results)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    ai_excel_path = os.path.join(OUTPUT_DIR, f'AI分析结果_{timestamp}.xlsx')
    
    with pd.ExcelWriter(ai_excel_path, engine='openpyxl') as writer:
        ai_df.to_excel(writer, sheet_name='AI分析结果', index=False)
        
        # 添加分类统计
        category_stats = ai_df.groupby('AI分析分类').size().reset_index(name='脚本数量')
        category_stats.to_excel(writer, sheet_name='分类统计', index=False)
        
        # 添加任务统计
        task_stats = ai_df.groupby('所属任务ID').agg({
            'AI分析分类': lambda x: (x != '分析失败').sum()
        }).reset_index()
        task_stats.columns = ['任务ID', '分析成功数']
        task_stats.to_excel(writer, sheet_name='任务分析统计', index=False)
        
        # 添加重复统计
        repeat_stats = ai_df.groupby('重复次数').size().reset_index(name='脚本数量')
        repeat_stats.columns = ['失败任务数', '脚本数量']
        repeat_stats.to_excel(writer, sheet_name='重复统计', index=False)
    
    print(f"\nAI分析结果已保存: {ai_excel_path}")
    print(f"  - 总计: {total_count} 个脚本")
    print(f"  - 成功: {success_count} 个")
    print(f"  - 失败: {fail_count} 个")


def main():
    """主函数"""
    print("=" * 60)
    print("步骤3执行：AI分析非Flaky脚本")
    print("=" * 60)
    print(f"输入文件: {INPUT_EXCEL}")
    print(f"输出目录: {OUTPUT_DIR}")
    print()
    
    if not os.path.exists(INPUT_EXCEL):
        print(f"错误：输入文件不存在 {INPUT_EXCEL}")
        print("请先运行 analyze_itc_tasks.py 完成步骤1和步骤2")
        return
    
    analyze_non_flaky_scripts(INPUT_EXCEL)
    
    print("\n" + "=" * 60)
    print("步骤3完成！")
    print("=" * 60)


if __name__ == '__main__':
    main()