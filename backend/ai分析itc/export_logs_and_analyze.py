# -*- coding: utf-8 -*-
"""
完整的AI分析流程：
步骤3a：先导出日志内容（区分TCL和Python脚本）
步骤3b：进行AI分析

运行方法：
python export_logs_and_analyze.py

关键改进：
1. 区分TCL和Python脚本的日志获取方式
2. 先导出日志内容保存到本地
3. AI分析时传入日志内容
"""

import os
import sys
import json
import pandas as pd
import requests
import base64
import re
from datetime import datetime
from typing import Dict, Optional

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from ai_analysis_service_minimax import AIAnalysisServiceMiniMax

# 输出目录
OUTPUT_DIR = r"C:\Users\l18630\Desktop\lxy\Python\qoder\backend\ai分析itc"
LOG_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "exported_logs")

# ITC日志API地址（用于Python脚本）
ITC_LOG_API = "http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/log"

def find_latest_excel():
    """查找最新的ITC任务NG_ERROR分析Excel文件"""
    files = [f for f in os.listdir(OUTPUT_DIR) if f.startswith('ITC任务NG_ERROR分析_') and f.endswith('.xlsx')]
    if not files:
        return None
    files.sort(reverse=True)
    return os.path.join(OUTPUT_DIR, files[0])


def is_tcl_script(script_name: str) -> bool:
    """判断是否为TCL脚本"""
    return script_name.lower().endswith('.tcl')


def get_tcl_log_content(log_file_url: str, timeout: int = 30) -> str:
    """
    获取TCL脚本日志内容（XML格式解析）
    
    Args:
        log_file_url: 日志文件URL
        timeout: 请求超时时间
        
    Returns:
        str: 解析后的日志文本内容
    """
    if not log_file_url:
        return ""
    
    # 如果URL不包含协议，添加http://前缀
    if not log_file_url.startswith(('http://', 'https://')):
        log_file_url = 'http://' + log_file_url
    
    try:
        response = requests.get(log_file_url, timeout=timeout)
        
        if response.status_code != 200:
            return f"[获取日志失败: HTTP {response.status_code}]"
        
        log_content = response.text
        
        # 尝试解析XML格式日志
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(log_content)
            
            # 提取每条LOG记录并格式化
            log_lines = []
            for log in root.findall('.//LOG'):
                time_elem = log.find('TIME')
                origin_elem = log.find('ORIGIN')
                level_elem = log.find('LEVEL')
                content_elem = log.find('CONTENT')
                
                time_str = time_elem.text if time_elem is not None else ''
                origin_str = origin_elem.text if origin_elem is not None else ''
                level_str = level_elem.text if level_elem is not None else ''
                
                # 提取内容
                content_text = ''
                if content_elem is not None:
                    content_type = content_elem.get('type', 'text')
                    
                    if content_type == 'text':
                        cdata = content_elem.find('.//CDATA')
                        if cdata is not None and cdata.text:
                            content_text = cdata.text
                        elif content_elem.text:
                            content_text = content_elem.text.strip()
                    elif content_type == 'custom':
                        sections = []
                        for section in content_elem.findall('SECTION'):
                            title_elem = section.find('TITLE')
                            value_elem = section.find('VALUE')
                            if title_elem is not None and value_elem is not None:
                                title = title_elem.text or ''
                                value_cdata = value_elem.find('.//CDATA')
                                if value_cdata is not None and value_cdata.text:
                                    value = value_cdata.text
                                else:
                                    value = value_elem.text or ''
                                sections.append(f"{title}: {value}")
                        content_text = '\n'.join(sections)
                
                log_lines.append(f"[{time_str}] [{origin_str}] [{level_str}] {content_text}")
            
            return '\n'.join(log_lines)
            
        except Exception as xml_error:
            # XML解析失败，返回原始内容
            return log_content
            
    except requests.exceptions.Timeout:
        return "[获取日志超时]"
    except Exception as e:
        return f"[获取日志失败: {str(e)}]"


def get_python_log_content(feature_name: str, task_id: int, script_id: str, timeout: int = 30) -> str:
    """
    获取Python脚本日志内容（通过ITC API）
    
    Args:
        feature_name: 模块名称（ITC feature_name）
        task_id: 任务ID
        script_id: 脚本ID
        timeout: 请求超时时间
        
    Returns:
        str: 解析后的日志文本内容
    """
    if not feature_name or not task_id or not script_id:
        return "[缺少日志查询所需信息]"
    
    try:
        params = {
            'module': feature_name,
            'taskId': task_id,
            'scriptIds': script_id
        }
        
        response = requests.get(ITC_LOG_API, params=params, timeout=timeout)
        
        if response.status_code != 200:
            return f"[获取日志失败: HTTP {response.status_code}]"
        
        log_content = ''
        
        try:
            # 尝试解析为JSON
            json_data = response.json()
            
            # 递归解码JSON中的base64字段
            def decode_base64_in_json(obj):
                if isinstance(obj, dict):
                    result = {}
                    for key, value in obj.items():
                        result[key] = decode_base64_in_json(value)
                    return result
                elif isinstance(obj, list):
                    return [decode_base64_in_json(item) for item in obj]
                elif isinstance(obj, str):
                    # 检查是否是特殊格式的base64字段
                    match = re.match(r'_(HTML|CMD|JSON|LINK):b?[\'"]([A-Za-z0-9+/=]+)[\'"]', obj)
                    if match:
                        field_type, encoded_data = match.groups()
                        try:
                            try:
                                decoded = base64.b64decode(encoded_data).decode('utf-8')
                            except UnicodeDecodeError:
                                decoded = base64.b64decode(encoded_data).decode('gbk')
                            return f"[{field_type}] {decoded}"
                        except:
                            return obj
                    return obj
                else:
                    return obj
            
            decoded_json = decode_base64_in_json(json_data)
            
            # 处理不同的返回格式
            if isinstance(decoded_json, list):
                log_content = '\n'.join(str(item) for item in decoded_json)
            elif isinstance(decoded_json, str):
                log_content = decoded_json
            else:
                log_content = json.dumps(decoded_json, indent=2, ensure_ascii=False)
                
        except json.JSONDecodeError:
            # 不是JSON，尝试直接base64解码
            try:
                try:
                    decoded = base64.b64decode(response.text).decode('utf-8')
                except UnicodeDecodeError:
                    decoded = base64.b64decode(response.text).decode('gbk')
                log_content = decoded
            except:
                # 如果base64解码失败，直接使用原文
                log_content = response.text
        
        return log_content
        
    except requests.exceptions.Timeout:
        return "[获取日志超时]"
    except Exception as e:
        return f"[获取日志失败: {str(e)}]"


def export_logs_and_analyze(input_excel: str):
    """
    导出日志并进行AI分析
    
    Args:
        input_excel: 输入Excel文件路径
    """
    print("=" * 60)
    print("完整AI分析流程：导出日志 + AI分析")
    print("=" * 60)
    
    # 创建日志输出目录
    if not os.path.exists(LOG_OUTPUT_DIR):
        os.makedirs(LOG_OUTPUT_DIR)
        print(f"创建日志输出目录: {LOG_OUTPUT_DIR}")
    
    # 读取Excel获取非Flaky脚本
    df = pd.read_excel(input_excel, sheet_name='NG_ERROR脚本详情')
    
    # 筛选非Flaky脚本
    non_flaky_df = df[df['Flaky标记'] == '非Flaky'].copy()
    # 重置索引，使进度计数正确
    non_flaky_df = non_flaky_df.reset_index(drop=True)
    
    total_count = len(non_flaky_df)
    print(f"共有 {total_count} 个非Flaky脚本需要处理")
    
    if total_count == 0:
        print("没有非Flaky脚本，无需进行AI分析")
        return
    
    # 统计TCL和Python脚本数量
    tcl_count = sum(1 for name in non_flaky_df['脚本名称'] if is_tcl_script(name))
    py_count = total_count - tcl_count
    print(f"  - TCL脚本: {tcl_count} 个")
    print(f"  - Python脚本: {py_count} 个")
    
    # 初始化AI分析服务
    print("\n初始化AI分析服务...")
    ai_service = AIAnalysisServiceMiniMax()
    
    # 分析结果列表
    ai_results = []
    log_export_results = []
    
    success_count = 0
    fail_count = 0
    log_success_count = 0
    log_fail_count = 0
    
    print("\n" + "=" * 60)
    print("步骤3a：导出日志内容")
    print("=" * 60)
    
    for idx, row in non_flaky_df.iterrows():
        script_name = row['脚本名称']
        ng_reason = row['NG原因'] if pd.notna(row['NG原因']) else ''
        log_file = row['日志文件'] if pd.notna(row['日志文件']) else ''
        task_id = row['所属任务ID']
        script_id = row['脚本ID'] if pd.notna(row['脚本ID']) else ''
        feature_name = row['模块名称'] if pd.notna(row['模块名称']) else ''
        feature_id = row['模块ID'] if pd.notna(row['模块ID']) else ''
        
        # 进度显示（使用正确的序号）
        print(f"\n[{idx + 1}/{total_count}] 正在处理脚本: {script_name}")
        
        # 判断脚本类型并获取日志
        is_tcl = is_tcl_script(script_name)
        
        # Python脚本需要模块名称、任务ID和脚本ID
        # 注意：脚本ID可能为空，需要检查
        script_id = row['脚本ID'] if pd.notna(row['脚本ID']) and row['脚本ID'] else ''
        feature_name_raw = row['模块名称'] if pd.notna(row['模块名称']) else ''
        # 模块名称格式可能是: (xxx)yyy，需要提取feature_name部分
        if feature_name_raw.startswith('(') and ')' in feature_name_raw:
            feature_name = feature_name_raw.split(')')[-1].strip()
        else:
            feature_name = feature_name_raw
        
        if is_tcl:
            print(f"  类型: TCL脚本")
            print(f"  日志URL: {log_file[:80]}..." if len(log_file) > 80 else f"  日志URL: {log_file or '无'}")
            log_content = get_tcl_log_content(log_file)
        else:
            print(f"  类型: Python脚本")
            print(f"  模块: {feature_name}, 任务ID: {task_id}, 脚本ID: {script_id}")
            if script_id:
                log_content = get_python_log_content(feature_name, task_id, script_id)
            else:
                log_content = "[缺少脚本ID，无法获取Python日志]"
        
        # 判断日志是否获取成功
        # TCL日志解析后以[时间]开头，Python日志可能以[xxx]开头
        # 只要内容长度足够，且不是以"[获取日志失败"、"[获取日志超时"、"[缺少日志"开头，就认为成功
        log_fail_indicators = ['[获取日志失败', '[获取日志超时', '[缺少日志']
        log_success = (len(log_content) > 50) and not any(log_content.startswith(indicator) for indicator in log_fail_indicators)
        
        if log_success:
            log_success_count += 1
            print(f"  ✓ 日志获取成功: {len(log_content)} 字符")
            
            # 保存日志到文件
            log_filename = f"{script_name.replace('.', '_')}_log.txt"
            log_filepath = os.path.join(LOG_OUTPUT_DIR, log_filename)
            try:
                with open(log_filepath, 'w', encoding='utf-8') as f:
                    f.write(log_content)
                print(f"  日志已保存: {log_filename}")
            except Exception as e:
                print(f"  日志保存失败: {e}")
        else:
            log_fail_count += 1
            print(f"  ✗ 日志获取失败: {log_content[:100]}")
        
        log_export_results.append({
            '脚本名称': script_name,
            '脚本类型': 'TCL' if is_tcl else 'Python',
            '日志获取状态': '成功' if log_success else '失败',
            '日志内容长度': len(log_content),
            '日志文件路径': os.path.join(LOG_OUTPUT_DIR, log_filename) if log_success else ''
        })
        
        # 进行AI分析
        print(f"  正在进行AI分析...")
        
        try:
            result = ai_service.analyze_failure(
                script_name=script_name,
                error_message=ng_reason,
                log_content=log_content if log_success else None,
                script_content=None
            )
            
            ai_results.append({
                '所属任务ID': row['所属任务ID'],
                '所有任务ID': row['所有任务ID'],
                '重复次数': row['重复次数'],
                '脚本名称': script_name,
                '脚本类型': 'TCL' if is_tcl else 'Python',
                '模块名称': row['模块名称'],
                '执行结果': row['执行结果'],
                'NG原因': ng_reason,
                '日志获取状态': '成功' if log_success else '失败',
                '日志内容长度': len(log_content),
                'AI分析分类': ai_service.get_category_name(result.get('category', 'unknown')),
                'AI分析置信度': result.get('confidence', 0),
                'AI分析建议': result.get('suggestion', ''),
                'AI分析详情': json.dumps(result, ensure_ascii=False)
            })
            
            print(f"  ✓ AI分析完成: {ai_service.get_category_name(result.get('category', 'unknown'))}")
            success_count += 1
            
        except Exception as e:
            print(f"  ✗ AI分析失败: {e}")
            ai_results.append({
                '所属任务ID': row['所属任务ID'],
                '所有任务ID': row['所有任务ID'],
                '重复次数': row['重复次数'],
                '脚本名称': script_name,
                '脚本类型': 'TCL' if is_tcl else 'Python',
                '模块名称': row['模块名称'],
                '执行结果': row['执行结果'],
                'NG原因': ng_reason,
                '日志获取状态': '成功' if log_success else '失败',
                '日志内容长度': len(log_content),
                'AI分析分类': '分析失败',
                'AI分析置信度': 0,
                'AI分析建议': str(e),
                'AI分析详情': ''
            })
            fail_count += 1
    
    # 保存结果
    print("\n" + "=" * 60)
    print("保存结果")
    print("=" * 60)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 保存日志导出统计
    log_export_df = pd.DataFrame(log_export_results)
    log_export_path = os.path.join(OUTPUT_DIR, f'日志导出统计_{timestamp}.xlsx')
    with pd.ExcelWriter(log_export_path, engine='openpyxl') as writer:
        log_export_df.to_excel(writer, sheet_name='日志导出统计', index=False)
        
        # 添加统计
        type_stats = log_export_df.groupby('脚本类型').size().reset_index(name='脚本数量')
        type_stats.to_excel(writer, sheet_name='脚本类型统计', index=False)
        
        status_stats = log_export_df.groupby('日志获取状态').size().reset_index(name='脚本数量')
        status_stats.to_excel(writer, sheet_name='日志获取状态统计', index=False)
    
    print(f"\n日志导出统计已保存: {log_export_path}")
    
    # 保存AI分析结果
    ai_df = pd.DataFrame(ai_results)
    ai_excel_path = os.path.join(OUTPUT_DIR, f'完整AI分析结果_{timestamp}.xlsx')
    
    with pd.ExcelWriter(ai_excel_path, engine='openpyxl') as writer:
        ai_df.to_excel(writer, sheet_name='AI分析结果', index=False)
        
        # 添加分类统计
        category_stats = ai_df.groupby('AI分析分类').size().reset_index(name='脚本数量')
        category_stats.to_excel(writer, sheet_name='分类统计', index=False)
        
        # 添加脚本类型与分类交叉统计
        cross_stats = ai_df.groupby(['脚本类型', 'AI分析分类']).size().reset_index(name='脚本数量')
        cross_stats.to_excel(writer, sheet_name='类型分类交叉统计', index=False)
        
        # 添加日志状态与分类交叉统计
        log_status_stats = ai_df.groupby(['日志获取状态', 'AI分析分类']).size().reset_index(name='脚本数量')
        log_status_stats.to_excel(writer, sheet_name='日志状态分类统计', index=False)
    
    print(f"\nAI分析结果已保存: {ai_excel_path}")
    
    # 打印总结
    print("\n" + "=" * 60)
    print("执行总结")
    print("=" * 60)
    print(f"总计处理: {total_count} 个脚本")
    print(f"  - TCL脚本: {tcl_count} 个")
    print(f"  - Python脚本: {py_count} 个")
    print(f"\n日志导出:")
    print(f"  - 成功: {log_success_count} 个")
    print(f"  - 失败: {log_fail_count} 个")
    print(f"\nAI分析:")
    print(f"  - 成功: {success_count} 个")
    print(f"  - 失败: {fail_count} 个")


def main():
    """主函数"""
    print("=" * 60)
    print("完整AI分析流程：导出日志 + AI分析")
    print("=" * 60)
    
    INPUT_EXCEL = find_latest_excel()
    
    if not INPUT_EXCEL:
        print("错误：未找到输入Excel文件")
        return
    
    print(f"输入文件: {INPUT_EXCEL}")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"日志目录: {LOG_OUTPUT_DIR}")
    print()
    
    if not os.path.exists(INPUT_EXCEL):
        print(f"错误：输入文件不存在 {INPUT_EXCEL}")
        return
    
    export_logs_and_analyze(INPUT_EXCEL)
    
    print("\n" + "=" * 60)
    print("处理完成！")
    print("=" * 60)


if __name__ == '__main__':
    main()