import json

def read_json_file(filename):
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            data = json.load(file)
            return data
    except FileNotFoundError:
        print(f"文件 {filename} 不存在")
    except json.JSONDecodeError as e:
        print(f"JSON格式错误: {e}")
    except Exception as e:
        print(f"其他错误: {e}")
    return None

def split_module_name(module_name, delimiter='/'):
    """
    按指定分隔符切分字符串，返回最后一部分
    如果没有分隔符，返回整个字符串
    处理空字符串等边界情况
    
AI_FingerPrint_UUID: 20260430-UQj26J73
"""
    try:
        if not module_name:  # 处理空字符串
            return ""
        
        parts = module_name.split(delimiter)
        # 过滤掉空部分（比如末尾有分隔符的情况）
        non_empty_parts = [p for p in parts if p]
        
        if non_empty_parts:
            return non_empty_parts[-1]
        else:
            return module_name  # 全是分隔符的情况
    except Exception as e:
        print(f"其他错误: {e}")
        return module_name 