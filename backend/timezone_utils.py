"""时区工具函数 - 使用系统本地时间（中国重庆时区）"""
from datetime import datetime

def get_china_now():
    """
    获取当前本地时间（系统时区，应该已经设置为中国时区）
    
    Returns:
        datetime对象（无时区信息）
    """
    return datetime.now()

def timestamp_to_china_time(timestamp):
    """
    将时间戳转换为本地时间（自动检测秒级或毫秒级）
    
    规则：
    - 如果时间戳 > 1e12（13位以上），认为是毫秒级，需要除以1000
    - 如果时间戳 <= 1e12（10位或以下），认为是秒级，直接使用
    
    Args:
        timestamp: 时间戳（秒级或毫秒级）
        
    Returns:
        datetime对象（本地时区）
    """
    if not timestamp:
        return None
    
    try:
        # 自动检测时间戳单位
        # 毫秒级时间戳（13位）示例：1640000000000
        # 秒级时间戳（10位）示例：1640000000
        if timestamp > 1e12:
            # 毫秒级，转换为秒
            timestamp_sec = timestamp / 1000
        else:
            # 秒级，直接使用
            timestamp_sec = timestamp
        
        # 使用本地时区转换
        return datetime.fromtimestamp(timestamp_sec)
    except Exception as e:
        print(f"时间戳转换失败: {timestamp}, 错误: {e}")
        return None

def format_china_time(dt, format_str='%Y-%m-%d %H:%M:%S'):
    """
    格式化时间为字符串
    
    Args:
        dt: datetime对象
        format_str: 格式化字符串
        
    Returns:
        格式化的时间字符串
    """
    if not dt:
        return None
    
    return dt.strftime(format_str)

# 为了兼容性，提供一个替代datetime.utcnow()的函数
def china_now():
    """
    替代datetime.utcnow()，返回当前本地时间
    
    这个函数应该在所有需要获取当前时间的地方使用
    """
    return get_china_now()
