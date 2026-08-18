"""
脚本功能：
将已生成的匹配结果Excel与新规格点Excel进行对比合并
- 拼接A-I列作为匹配key
- M列有值的行在新文件中查找匹配
- O列结果写入AO列，AK列填入汇总结果（ok/FAIL/确定）
- P列结果写入新建的sheet页

输入：
- 结果文件：已填充的匹配结果Excel（包含O列CR结果、P列Simware结果）
- 新规格点文件：待填充的Excel

输出：
- 新规格点文件：
  - 原sheet页：AO列填入CR结果，AK列填入汇总结果
  - 新sheet页（副本）：AO列填入Simware结果，AK列填入汇总结果

使用方法：
python merge_script_results.py <结果文件> <新规格点文件>

示例：
python merge_script_results.py 规格点_匹配结果.xlsx 新规格点.xlsx
"""

import sys
import os
from openpyxl import load_workbook


def get_result_file_keys(ws, row_idx):
    """
    用于结果文件：获取匹配key列表（A-I拼接 + M列每个脚本名）
    结果文件的M列有脚本名，需要生成多个key
    
    Args:
        ws: worksheet对象
        row_idx: 行号
    
    Returns:
        list: key列表，每个key格式为 "A-I拼接||脚本名"
    """
    # 拼接A-I列
    values = []
    for col_idx in range(1, 10):  # A=1 到 I=9
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None and str(val).strip():
            values.append(str(val).strip())
    a_i_key = '|'.join(values) if values else ''
    
    # 获取M列脚本名（可能有多个，换行分隔）
    m_value = ws.cell(row=row_idx, column=13).value
    if not m_value or not str(m_value).strip():
        return []  # M列为空，不生成key
    
    # 解析M列脚本名列表
    scripts = str(m_value).strip()
    for sep in ['\n', '\r\n', '\r']:
        if sep in scripts:
            scripts = scripts.split(sep)
            break
    if isinstance(scripts, str):
        scripts = [scripts]
    scripts = [s.strip() for s in scripts if s.strip()]
    scripts = list(set(scripts))  # 去重
    
    # 生成复合key列表
    keys = []
    for script in scripts:
        keys.append(f"{a_i_key}||{script}")
    
    return keys


def get_new_file_key(ws, row_idx):
    """
    用于新文件：只获取A-I列拼接值作为匹配前缀
    新文件没有脚本名，用A-I拼接作为前缀匹配所有相关结果
    
    Args:
        ws: worksheet对象
        row_idx: 行号
    
    Returns:
        str: A-I列拼接值
    """
    values = []
    for col_idx in range(1, 10):  # A=1 到 I=9
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None and str(val).strip():
            values.append(str(val).strip())
    return '|'.join(values) if values else ''


def parse_result_string(result_str):
    """
    解析结果字符串，提取各个脚本的结果
    格式: [脚本名, 结果], [脚本名, 结果], ...
    
    Args:
        result_str: 结果字符串
    
    Returns:
        list: 结果列表 ['OK', 'NG', ...]
    """
    if not result_str or not str(result_str).strip():
        return []
    
    result_str = str(result_str).strip()
    results = []
    
    # 解析格式 [脚本名, 结果]
    import re
    pattern = r'\[([^,\]]+),\s*([^\]]+)\]'
    matches = re.findall(pattern, result_str)
    
    for match in matches:
        result = match[1].strip()
        results.append(result)
    
    return results


def calculate_summary_result(results):
    """
    根据结果列表计算汇总结果
    
    规则：
    - 所有都是OK → ok
    - 所有都是NG或ERROR → FAIL
    - 有OK也有NG/ERROR → 确定
    
    Args:
        results: 结果列表
    
    Returns:
        str: 汇总结果
    """
    if not results:
        return ''
    
    ok_count = 0
    fail_count = 0
    
    for r in results:
        r_upper = r.upper()
        if r_upper == 'OK':
            ok_count += 1
        elif r_upper in ['NG', 'ERROR']:
            fail_count += 1
    
    if ok_count > 0 and fail_count == 0:
        return 'ok'
    elif ok_count == 0 and fail_count > 0:
        return 'FAIL'
    elif ok_count > 0 and fail_count > 0:
        return '待确定'
    else:
        return ''


def main():
    if len(sys.argv) < 3:
        print("使用方法: python merge_script_results.py <结果文件> <新规格点文件>")
        print("示例: python merge_script_results.py 规格点_匹配结果.xlsx 新规格点.xlsx")
        sys.exit(1)
    
    result_file = sys.argv[1]
    new_file = sys.argv[2]
    
    # 检查文件是否存在
    if not os.path.exists(result_file):
        print(f"错误: 结果文件不存在 - {result_file}")
        sys.exit(1)
    
    if not os.path.exists(new_file):
        print(f"错误: 新规格点文件不存在 - {new_file}")
        sys.exit(1)
    
    print("=" * 60)
    print("结果合并工具")
    print("=" * 60)
    print(f"结果文件: {result_file}")
    print(f"新规格点文件: {new_file}")
    print("=" * 60)
    
    # 读取结果文件，构建匹配映射
    wb_result = load_workbook(result_file)
    ws_result = wb_result.active
    
    # 构建映射：{A-I拼接: {scripts: [], o_results: [], p_results: []}}
    # scripts、o_results、p_results 三个列表一一对应
    a_i_map = {}
    
    for row_idx in range(2, ws_result.max_row + 1):
        # 获取A-I拼接作为key
        a_i_key = get_new_file_key(ws_result, row_idx)
        if not a_i_key:
            continue
        
        # 获取M列脚本名
        m_value = ws_result.cell(row=row_idx, column=13).value
        script_name = str(m_value).strip() if m_value and str(m_value).strip() else ''
        
        # 获取O列和P列结果
        o_result = ws_result.cell(row=row_idx, column=15).value  # O列
        p_result = ws_result.cell(row=row_idx, column=16).value  # P列
        
        # 添加到映射
        if a_i_key not in a_i_map:
            a_i_map[a_i_key] = {
                'scripts': [],
                'o_results': [],
                'p_results': []
            }
        a_i_map[a_i_key]['scripts'].append(script_name)
        a_i_map[a_i_key]['o_results'].append(o_result if o_result else '')
        a_i_map[a_i_key]['p_results'].append(p_result if p_result else '')
    
    wb_result.close()
    total_scripts = sum(len(item['scripts']) for item in a_i_map.values())
    print(f"从结果文件读取了 {total_scripts} 条脚本记录，{len(a_i_map)} 个A-I组合")
    
    # 打开新规格点文件进行修改
    wb_new = load_workbook(new_file)
    ws_new = wb_new.active
    
    # AO列索引 = 41, AK列索引 = 37
    ao_col_idx = 41  # AO列
    ak_col_idx = 37  # AK列
    
    stats = {
        'matched': 0,
        'not_matched': 0,
        'o_filled': 0,
        'p_filled': 0
    }
    
    # 处理原sheet页（填充O列结果）
    for row_idx in range(2, ws_new.max_row + 1):
        # 新文件只用A-I拼接作为匹配key
        a_i_key = get_new_file_key(ws_new, row_idx)
        if not a_i_key:
            continue
        
        # 用A-I拼接匹配
        if a_i_key in a_i_map:
            stats['matched'] += 1
            matched_data = a_i_map[a_i_key]
            
            # scripts、o_results、p_results 三列表一一对应
            # 合并所有O列结果
            o_results_list = []
            merged_parts = []
            
            for i in range(len(matched_data['scripts'])):
                o_result = matched_data['o_results'][i]
                if o_result:
                    # 解析并添加到结果列表
                    parsed = parse_result_string(o_result)
                    o_results_list.extend(parsed)
                    merged_parts.append(o_result)
            
            if merged_parts:
                # 合并结果字符串
                merged_result = ', '.join(merged_parts)
                
                # 写入AO列
                ws_new.cell(row=row_idx, column=ao_col_idx).value = merged_result
                
                # 计算汇总结果并写入AK列
                summary = calculate_summary_result(o_results_list)
                ws_new.cell(row=row_idx, column=ak_col_idx).value = summary
                
                stats['o_filled'] += 1
        else:
            stats['not_matched'] += 1
    
    print(f"原sheet页处理完成，匹配 {stats['matched']} 条")
    
    # 创建新sheet页（复制原sheet结构，填充P列结果）
    # 新sheet名称：原sheet名 + "_Simware"
    new_sheet_name = ws_new.title + "_Simware"
    
    # 复制sheet
    ws_simware = wb_new.copy_worksheet(ws_new)
    ws_simware.title = new_sheet_name
    
    # 在新sheet页中填充P列结果
    for row_idx in range(2, ws_simware.max_row + 1):
        # 新文件只用A-I拼接作为匹配key
        a_i_key = get_new_file_key(ws_simware, row_idx)
        if not a_i_key:
            continue
        
        # 用A-I拼接匹配
        if a_i_key in a_i_map:
            matched_data = a_i_map[a_i_key]
            
            # scripts、o_results、p_results 三列表一一对应
            # 合并所有P列结果
            p_results_list = []
            merged_parts = []
            
            for i in range(len(matched_data['scripts'])):
                p_result = matched_data['p_results'][i]
                if p_result:
                    # 解析并添加到结果列表
                    parsed = parse_result_string(p_result)
                    p_results_list.extend(parsed)
                    merged_parts.append(p_result)
            
            if merged_parts:
                # 合并结果字符串
                merged_result = ', '.join(merged_parts)
                
                # 写入AO列
                ws_simware.cell(row=row_idx, column=ao_col_idx).value = merged_result
                
                # 计算汇总结果并写入AK列
                summary = calculate_summary_result(p_results_list)
                ws_simware.cell(row=row_idx, column=ak_col_idx).value = summary
                
                stats['p_filled'] += 1
    
    print(f"Simware sheet页处理完成")
    
    # 生成输出文件名
    output_dir = os.path.dirname(new_file)
    base_name = os.path.splitext(os.path.basename(new_file))[0]
    output_file = os.path.join(output_dir, f"{base_name}_合并结果.xlsx")
    
    # 保存结果
    wb_new.save(output_file)
    wb_new.close()
    
    # 打印统计信息
    print("=" * 60)
    print("处理完成!")
    print(f"输出文件: {output_file}")
    print("=" * 60)
    print("统计信息:")
    print(f"  匹配成功: {stats['matched']}")
    print(f"  未匹配: {stats['not_matched']}")
    print(f"  O列(CR)填充数: {stats['o_filled']}")
    print(f"  P列(Simware)填充数: {stats['p_filled']}")
    print(f"  Sheet页: {ws_new.title} (CR结果), {new_sheet_name} (Simware结果)")
    print("=" * 60)


if __name__ == '__main__':
    main()