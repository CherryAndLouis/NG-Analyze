# -*- coding: utf-8 -*-
"""
重新分析之前失败的脚本（仅处理"未知错误"分类的脚本）
珍惜token，只分析需要重新分析的脚本
"""

import os
import sys
import pandas as pd
from datetime import datetime

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from ai_analysis_service_minimax import AIAnalysisServiceMiniMax

# 输出目录
OUTPUT_DIR = r"C:\Users\l18630\Desktop\lxy\Python\qoder\backend\ai分析itc"
LOG_DIR = os.path.join(OUTPUT_DIR, "exported_logs")

def get_log_file_path(script_name: str) -> str:
    """根据脚本名称获取日志文件路径"""
    # 将脚本名称转换为日志文件名格式
    safe_name = script_name.replace('.', '_').replace('-', '_')
    if script_name.lower().endswith('.tcl'):
        return os.path.join(LOG_DIR, f"{safe_name}_tcl_log.txt")
    else:
        return os.path.join(LOG_DIR, f"{safe_name}_py_log.txt")

def read_log_content(log_path: str) -> str:
    """读取日志文件内容"""
    if not os.path.exists(log_path):
        return ""
    try:
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            # 截取前15000字符，避免token浪费
            return content[:15000] if len(content) > 15000 else content
    except Exception as e:
        print(f"  日志读取失败: {e}")
        return ""

def main():
    print("=" * 60)
    print("重新分析失败的脚本")
    print("=" * 60)
    
    # 读取Excel文件
    excel_file = os.path.join(OUTPUT_DIR, "完整AI分析结果_20260524_072840.xlsx")
    print(f"读取Excel: {excel_file}")
    df = pd.read_excel(excel_file)
    print(f"总数: {len(df)} 条记录")
    
    # 筛选需要重新分析的脚本（AI分析分类为"未知错误"）
    failed_df = df[df['AI分析分类'].str.contains('未知|手动', case=False, na=False)].copy()
    failed_indices = failed_df.index.tolist()
    print(f"需要重新分析: {len(failed_indices)} 个脚本")
    
    if len(failed_indices) == 0:
        print("没有需要重新分析的脚本")
        return
    
    # 初始化AI分析服务
    print("初始化AI分析服务...")
    ai_service = AIAnalysisServiceMiniMax()
    
    # 重新分析
    success_count = 0
    still_fail_count = 0
    
    for i, idx in enumerate(failed_indices, 1):
        row = df.loc[idx]
        script_name = row['脚本名称']
        error_message = row['NG原因'] if pd.notna(row['NG原因']) else ""
        
        print(f"\n[{i}/{len(failed_indices)}] {script_name}")
        
        # 获取日志文件路径
        log_path = get_log_file_path(script_name)
        log_content = read_log_content(log_path)
        
        if log_content:
            print(f"  日志内容: {len(log_content)} 字符")
        else:
            print(f"  无日志文件，仅用错误信息分析")
        
        # 进行AI分析
        try:
            result = ai_service.analyze_failure(
                script_name=script_name,
                error_message=error_message,
                log_content=log_content
            )
            
            category = result.get('category', '未知错误')
            reason = result.get('reason', '')
            confidence = result.get('confidence', 0)
            suggestion = result.get('suggestion', '')
            details = result.get('details', '')
            
            # 更新DataFrame
            df.at[idx, 'AI分析分类'] = category
            df.at[idx, 'AI分析原因'] = reason
            df.at[idx, 'AI分析置信度'] = confidence
            df.at[idx, 'AI分析建议'] = suggestion
            df.at[idx, 'AI分析详情'] = details
            
            print(f"  ✓ 分析完成: {category} (置信度: {confidence})")
            success_count += 1
            
        except Exception as e:
            print(f"  ✗ 分析失败: {e}")
            still_fail_count += 1
    
    # 保存结果
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(OUTPUT_DIR, f"完整AI分析结果_更新_{timestamp}.xlsx")
    df.to_excel(output_file, index=False)
    print(f"\n结果已保存: {output_file}")
    
    # 统计
    print("=" * 60)
    print("重新分析统计")
    print("=" * 60)
    print(f"处理脚本数: {len(failed_indices)}")
    print(f"成功分析: {success_count}")
    print(f"仍然失败: {still_fail_count}")
    
    # 显示新的分类统计
    print("\n新分类统计:")
    category_counts = df['AI分析分类'].value_counts()
    for cat, count in category_counts.items():
        print(f"  {cat}: {count}")

if __name__ == '__main__':
    main()