# -*- coding: UTF-8 -*-
"""
ITC任务执行结果导出脚本
根据任务ID列表导出所有执行记录到Excel，每个任务一个Sheet页
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from itcApi import itcTaskOperation
import pandas as pd
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


def timestamp_to_datetime(timestamp):
    """将时间戳转换为常规时间格式"""
    if not timestamp:
        return ''
    try:
        # 处理毫秒时间戳
        if isinstance(timestamp, (int, float)):
            if timestamp > 1000000000000:  # 毫秒时间戳
                timestamp = timestamp / 1000
            return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        return str(timestamp)
    except Exception as e:
        return str(timestamp)


def flatten_dict(d, parent_key='', sep='_'):
    """将嵌套字典扁平化"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def convert_timestamps_in_dict(data_dict):
    """将字典中的时间戳字段转换为常规时间"""
    timestamp_fields = ['startTime', 'endTime', 'createTime', 'updateTime', 
                        'execTime', 'finishTime', 'timestamp', 'time']
    
    # 明确排除的字段（这些字段虽然包含时间关键字，但不是时间戳）
    excluded_fields = ['totalRunTime', 'runTime', 'totalTime']
    
    result = {}
    for key, value in data_dict.items():
        # 首先检查是否在排除列表中
        if key in excluded_fields:
            result[key] = value
        # 检查字段名是否包含时间相关关键字
        elif any(field.lower() in key.lower() for field in timestamp_fields):
            result[key] = timestamp_to_datetime(value)
        else:
            result[key] = value
    return result


def get_task_all_results(task_id, itc_api):
    """获取任务的所有执行记录（不分页，直接获取全部）"""
    all_scripts = []
    
    # 使用较大的pageSize直接获取全部数据
    query_data = {
        'pageNum': 0,
        'pageSize': 10000  # 设置一个足够大的数，确保能获取全部
    }
    url = itc_api.get_taskId_url + f"?taskId={task_id}"
    
    import requests
    response = requests.get(url, data=query_data, headers=itc_api.headers, verify=False)
    
    try:
        result = response.json()
        scripts = result.get("result", [])
        all_scripts.extend(scripts)
        print(f"  任务 {task_id}: 共获取 {len(all_scripts)} 条记录")
    except Exception as e:
        print(f"  获取任务 {task_id} 数据失败: {e}")
    
    return all_scripts


def export_task_results_to_excel(task_id_list, output_file=None):
    """
    导出多个任务的执行结果到Excel
    
    Args:
        task_id_list: 任务ID列表
        output_file: 输出Excel文件路径，默认为当前时间命名
    """
    if not output_file:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f'task_results_export_{timestamp}.xlsx'
    
    # 确保输出路径是绝对路径
    if not os.path.isabs(output_file):
        output_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), output_file)
    
    print(f"开始导出 {len(task_id_list)} 个任务的执行结果...")
    print(f"输出文件: {output_file}")
    print("-" * 60)
    
    itc_api = itcTaskOperation()
    
    # 创建Excel writer
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        for idx, task_id in enumerate(task_id_list, 1):
            print(f"\n[{idx}/{len(task_id_list)}] 正在处理任务ID: {task_id}")
            
            try:
                # 获取任务基本信息
                task_info = itc_api.get_task_byid(task_id)
                task_name = task_info.get('taskName', f'Task_{task_id}') if task_info else f'Task_{task_id}'
                
                # 获取任务的所有脚本执行记录
                scripts = get_task_all_results(task_id, itc_api)
                
                if not scripts:
                    print(f"  警告: 任务 {task_id} 没有执行记录")
                    # 创建一个空Sheet，包含任务信息
                    df = pd.DataFrame([{'任务ID': task_id, '任务名称': task_name, '状态': '无执行记录'}])
                    sheet_name = f"Task_{task_id}"[:31]  # Excel sheet名最多31字符
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    continue
                
                print(f"  成功获取 {len(scripts)} 条执行记录")
                
                # 处理每条记录：扁平化字典并转换时间戳
                processed_scripts = []
                for script in scripts:
                    # 扁平化嵌套字典
                    flat_script = flatten_dict(script)
                    # 转换时间戳
                    processed_script = convert_timestamps_in_dict(flat_script)
                    processed_scripts.append(processed_script)
                
                # 创建DataFrame
                df = pd.DataFrame(processed_scripts)
                
                # 调整列顺序：将关键字段放在前面（只保留实际存在的列）
                priority_columns = ['scriptName', 'featureName', 'resultTypeName', 'startTime', 'endTime']
                existing_priority = [col for col in priority_columns if col in df.columns]
                other_columns = [col for col in df.columns if col not in priority_columns]
                df = df[existing_priority + other_columns]
                
                # 生成Sheet名称（使用任务ID，确保唯一性）
                sheet_name = f"Task_{task_id}"[:31]  # Excel sheet名最多31字符
                
                # 写入Excel
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                # 获取工作表对象以调整列宽
                worksheet = writer.sheets[sheet_name]
                
                # 自动调整列宽
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)  # 最大50
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                
                print(f"  ✓ Sheet '{sheet_name}' 导出成功 ({len(df)} 行, {len(df.columns)} 列)")
                
            except Exception as e:
                print(f"  ✗ 处理任务 {task_id} 失败: {e}")
                import traceback
                traceback.print_exc()
                continue
    
    print("\n" + "=" * 60)
    print(f"导出完成！文件保存至: {output_file}")
    return output_file


def main():
    """主函数 - 示例用法"""
    # ==================== 配置区域 ====================
    # 在这里填写需要导出的任务ID列表
    task_id_list = ['221320', '221321', '221322'
        # 示例任务ID，请替换为实际的任务ID
        # 218942,
        # 218943,
        # 218944,
    ]
    
    # 或者从命令行参数获取任务ID
    if len(sys.argv) > 1:
        # 支持逗号分隔或空格分隔的任务ID
        task_ids_str = ' '.join(sys.argv[1:])
        task_id_list = [int(tid.strip()) for tid in task_ids_str.replace(',', ' ').split() if tid.strip().isdigit()]
    
    if not task_id_list:
        print("请提供任务ID列表！")
        print("用法1: python export_task_results.py 218942 218943 218944")
        print("用法2: python export_task_results.py 218942,218943,218944")
        print("用法3: 修改脚本中的 task_id_list 变量")
        return
    
    # 输出文件路径（可选，默认自动生成）
    output_file = r'C:\Users\l18630\Desktop\task_results.xlsx'
    # output_file = r'C:\Users\l18630\Desktop\task_results.xlsx'
    
    # ==================== 执行导出 ====================
    export_task_results_to_excel(task_id_list, output_file)


if __name__ == '__main__':
    main()
