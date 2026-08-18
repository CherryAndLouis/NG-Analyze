"""
脚本功能：
从规格点Excel的M列读取脚本名，去CR和Simware脚本结果Excel中查找执行结果，
将CR结果写入O列，Simware结果写入P列。

输入：
- 规格点Excel：M列包含脚本名（多个值用换行分隔）
- CR脚本结果Excel：D列为脚本名，I列为结果
- Simware脚本结果Excel：D列为脚本名，I列为结果

输出：
- 规格点Excel的O列：CR结果，格式为 [脚本名, 结果] 的列表
- 规格点Excel的P列：Simware结果，格式为 [脚本名, 结果] 的列表

使用方法：
python match_script_results.py <规格点Excel路径> <CR脚本结果Excel路径> <Simware脚本结果Excel路径>

示例：
python match_script_results.py 规格点.xlsx CR结果.xlsx Simware结果.xlsx
"""

import sys
import os
from openpyxl import load_workbook


def build_script_result_map(excel_path, script_col='D', result_col='I'):
    """
    从Excel文件构建脚本名到结果的映射
    
    Args:
        excel_path: Excel文件路径
        script_col: 脚本名所在列（默认D列）
        result_col: 结果所在列（默认I列）
    
    Returns:
        dict: {脚本名: 结果}
    """
    if not os.path.exists(excel_path):
        print(f"警告: 文件不存在 - {excel_path}")
        return {}
    
    wb = load_workbook(excel_path, read_only=True, data_only=True)
    ws = wb.active
    
    result_map = {}
    
    # 从第2行开始读取（跳过标题行）
    for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
        script_name = row[ord(script_col) - ord('A')].value
        result = row[ord(result_col) - ord('A')].value
        
        if script_name:
            script_name = str(script_name).strip()
            if script_name:
                result_map[script_name] = result if result else ''
    
    wb.close()
    print(f"从 {excel_path} 读取了 {len(result_map)} 个脚本结果")
    return result_map


def parse_m_column_scripts(m_value):
    """
    解析M列的脚本名（多个值用换行分隔）
    
    Args:
        m_value: M列的原始值
    
    Returns:
        list: 去重后的脚本名列表
    """
    if not m_value:
        return []
    
    # 处理换行分隔的多个值
    scripts = str(m_value).strip()
    
    # 支持多种换行符
    for sep in ['\n', '\r\n', '\r']:
        if sep in scripts:
            scripts = scripts.split(sep)
            break
    
    # 如果没有换行符，可能是单个值
    if isinstance(scripts, str):
        scripts = [scripts]
    
    # 清理和去重
    scripts = [s.strip() for s in scripts if s.strip()]
    scripts = list(set(scripts))  # 去重
    
    return scripts


def format_result_list(script_result_pairs):
    """
    格式化结果列表为 [脚本名, 结果] 格式
    
    Args:
        script_result_pairs: list of (script_name, result)
    
    Returns:
        str: 格式化后的字符串
    """
    if not script_result_pairs:
        return ''
    
    pairs_str = [f"[{script}, {result}]" for script, result in script_result_pairs]
    return ', '.join(pairs_str)


def fill_columns_a_to_i(ws):
    """
    填充A-I列
    规则：
    - A列：向下填充（空值用上一行非空值填充）
    - B-I列：基于填充后的前一列来判断
      当前行前一列（填充后）有非空值 且 和上一行前一列（填充后）的非空值相同 → 填充，否则留空
    
    注意：空值不算有值，原始数据中的空值会被填充；顺序依赖，每列填充依赖前一列填充结果
    
    Args:
        ws: openpyxl worksheet对象
    
    Returns:
        dict: 填充统计信息
    """
    stats = {
        'a_filled': 0,
        'b_i_filled': 0,
        'total_rows': 0
    }
    
    # 获取总行数
    max_row = ws.max_row
    if max_row <= 1:
        return stats  # 只有标题行或没有数据
    
    stats['total_rows'] = max_row - 1  # 数据行数
    
    # 保存原始数据（只保存非空值）
    original_data = {}
    for row_idx in range(2, max_row + 1):
        original_data[row_idx] = {}
        for col_idx in range(1, 10):  # A=1 到 I=9
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None and str(val).strip():
                original_data[row_idx][col_idx] = val
    
    # 处理A列（第1列）：向下填充
    last_a_value = None
    for row_idx in range(2, max_row + 1):
        if 1 in original_data[row_idx]:
            last_a_value = original_data[row_idx][1]
        elif last_a_value is not None:
            ws.cell(row=row_idx, column=1).value = last_a_value
            stats['a_filled'] += 1
    
    # 处理B-I列（第2-9列）：基于填充后的前一列判断
    # 顺序处理，每列依赖前一列的填充结果
    for col_idx in range(2, 10):  # B=2, C=3, ..., I=9
        prev_col_idx = col_idx - 1  # 前一列
        
        for row_idx in range(3, max_row + 1):  # 从第3行开始
            # 当前行前一列的值（填充后的值）
            current_prev_val = ws.cell(row=row_idx, column=prev_col_idx).value
            # 上一行前一列的值（填充后的值）
            last_prev_val = ws.cell(row=row_idx - 1, column=prev_col_idx).value
            # 上一行当前列的值（优先用原始值，否则用填充后的值）
            if col_idx in original_data[row_idx - 1]:
                last_current_val = original_data[row_idx - 1][col_idx]
            else:
                last_current_val = ws.cell(row=row_idx - 1, column=col_idx).value
            
            # 检查条件：前一列（填充后）有非空值 且 和上一行前一列（填充后）相同
            if current_prev_val is not None and str(current_prev_val).strip():
                if last_prev_val is not None and str(current_prev_val) == str(last_prev_val):
                    # 条件满足，填充上一行当前列的值
                    if last_current_val is not None and str(last_current_val).strip():
                        ws.cell(row=row_idx, column=col_idx).value = last_current_val
                        stats['b_i_filled'] += 1
    
    return stats


def main():
    if len(sys.argv) < 4:
        print("使用方法: python match_script_results.py <规格点Excel> <CR脚本结果Excel> <Simware脚本结果Excel>")
        print("示例: python match_script_results.py 规格点.xlsx CR结果.xlsx Simware结果.xlsx")
        sys.exit(1)
    
    spec_excel = sys.argv[1]
    cr_excel = sys.argv[2]
    simware_excel = sys.argv[3]
    
    # 检查规格点文件是否存在
    if not os.path.exists(spec_excel):
        print(f"错误: 规格点Excel文件不存在 - {spec_excel}")
        sys.exit(1)
    
    print("=" * 60)
    print("脚本结果匹配工具")
    print("=" * 60)
    print(f"规格点Excel: {spec_excel}")
    print(f"CR脚本结果Excel: {cr_excel}")
    print(f"Simware脚本结果Excel: {simware_excel}")
    print("=" * 60)
    
    # 构建CR和Simware的脚本结果映射
    cr_map = build_script_result_map(cr_excel)
    simware_map = build_script_result_map(simware_excel)
    
    # 打开规格点Excel进行修改
    wb = load_workbook(spec_excel)
    ws = wb.active
    
    # O列索引 = 15 (从1开始), P列索引 = 16
    o_col_idx = 15  # O列
    p_col_idx = 16  # P列
    
    match_stats = {
        'total_rows': 0,
        'cr_matched': 0,
        'simware_matched': 0,
        'cr_not_found': 0,
        'simware_not_found': 0
    }
    
    # 从第2行开始处理（跳过标题行）
    for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
        # M列索引 = 13 (从1开始)
        m_value = ws.cell(row=row_idx, column=13).value
        
        # 解析M列的脚本名列表
        scripts = parse_m_column_scripts(m_value)
        
        if not scripts:
            # 清空O和P列
            ws.cell(row=row_idx, column=o_col_idx).value = ''
            ws.cell(row=row_idx, column=p_col_idx).value = ''
            continue
        
        match_stats['total_rows'] += 1
        
        # 查找CR结果
        cr_results = []
        for script in scripts:
            if script in cr_map:
                cr_results.append((script, cr_map[script]))
                match_stats['cr_matched'] += 1
            else:
                match_stats['cr_not_found'] += 1
        
        # 查找Simware结果
        simware_results = []
        for script in scripts:
            if script in simware_map:
                simware_results.append((script, simware_map[script]))
                match_stats['simware_matched'] += 1
            else:
                match_stats['simware_not_found'] += 1
        
        # 写入O列和P列
        ws.cell(row=row_idx, column=o_col_idx).value = format_result_list(cr_results)
        ws.cell(row=row_idx, column=p_col_idx).value = format_result_list(simware_results)
    
    # 填充A-I列
    print("正在填充A-I列...")
    fill_stats = fill_columns_a_to_i(ws)
    
    # 生成输出文件名
    output_dir = os.path.dirname(spec_excel)
    base_name = os.path.splitext(os.path.basename(spec_excel))[0]
    output_file = os.path.join(output_dir, f"{base_name}_匹配结果.xlsx")
    
    # 保存结果
    wb.save(output_file)
    wb.close()
    
    # 打印统计信息
    print("=" * 60)
    print("处理完成!")
    print(f"输出文件: {output_file}")
    print("=" * 60)
    print("统计信息:")
    print(f"  处理行数: {match_stats['total_rows']}")
    print(f"  CR匹配成功: {match_stats['cr_matched']}")
    print(f"  CR未找到: {match_stats['cr_not_found']}")
    print(f"  Simware匹配成功: {match_stats['simware_matched']}")
    print(f"  Simware未找到: {match_stats['simware_not_found']}")
    print("=" * 60)
    print("填充统计:")
    print(f"  A列填充数: {fill_stats['a_filled']}")
    print(f"  B-I列填充数: {fill_stats['b_i_filled']}")
    print("=" * 60)


if __name__ == '__main__':
    main()