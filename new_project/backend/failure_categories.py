"""失败原因分类定义和分析 - 基于日志内容的硬编码匹配"""

# 失败原因分类 - 基于日志内容的精确匹配规则
# 格式: {日志关键字: 分类标签}
# 按优先级排序，从上到下匹配
# 重要：更具体的规则必须放在更通用的规则之前
LOG_BASED_CATEGORIES = {
    # 命令行不支持类
    'The number of Vsi Interface has exceeded the limit': '命令行不支持-vsi-interface limited',
    'Unrecognized command found': '命令行不支持-命令行未注册',
    'The operation is not supported': '命令行不支持-operation not supported',
    'Operation failed': '命令行不支持-Operation failed',
    # 参数错误的细分类（更具体的规则放在前面）
    ('Wrong parameter found', 'slot 1'): '命令行不支持-slot1下发失败',  # 组合匹配：同时包含两个关键字
    'Wrong parameter found': '命令行不支持-参数错误',  # 通用规则
    # 产品问题类
    'interface Tunnel': '产品问题-隧道DOWN',
    'cannot open shared object file: No such file or Directory': '产品问题-缺少SO文件',
    # 双主控环境限制类
    'placement reoptimize': '双主控环境限制-亲和力倒换',
    # 不支持特性类
    'dhcp': '不支持特性-DHCP',
}

# 动态 slot 匹配规则 - 用于提取 slot 号的正则表达式
# 格式: (主关键字, 次关键字, 正则提取模式, 分类模板)
DYNAMIC_SLOT_RULES = [
    # process restart name bgpd slot X + % Wrong parameter -> 提取 slot 号
    (
        r'process restart name \w+ slot (\d+)',
        r'% Wrong parameter',
        r'process restart name (\w+) slot (\d+)',
        '命令行不支持-{process}-slot{slot}下发失败'
    ),
]

def extract_first_error_from_log(log_content):
    """
    从日志中提取第一次报错的位置
    
    Args:
        log_content: 完整的日志内容（可能是TCL的XML日志或Python的文本日志）
        
    Returns:
        第一次报错的日志片段，如果没有找到则返回原始内容的最后部分
    """
    if not log_content:
        return None
    
    # 常见的错误标识符（按优先级排序）
    error_markers = [
        'ERROR',
        'Error',
        'error',
        'FAIL',
        'Fail', 
        'fail',
        'Exception',
        'Traceback',
        'AssertionError',
        'NG:',
        'FAILED',
        'Failed',
        'Unrecognized',
        'not supported',
        'Operation failed',
        'Wrong parameter'
    ]
    
    lines = log_content.split('\n')
    
    # 查找第一个包含错误标识的行
    for i, line in enumerate(lines):
        for marker in error_markers:
            if marker in line:
                # 返回错误行及其后续几行（最多10行）作为上下文
                error_context = '\n'.join(lines[i:min(i+10, len(lines))])
                return error_context
    
    # 如果没有找到明确的错误标识，返回最后几行（可能包含错误信息）
    if len(lines) > 20:
        return '\n'.join(lines[-20:])
    
    return log_content

import re

def classify_failure(error_log):
    """
    根据错误日志自动分类失败原因（仅使用硬编码规则）
    
    工作流程：
    1. 全局扫描整个日志内容（不只是第一次报错）
    2. 先尝试动态 slot 匹配规则（提取 slot 号）
    3. 再按优先级匹配LOG_BASED_CATEGORIES
    4. 如果没有匹配到任何规则，返回None（留空，等待AI分析）
    
    支持匹配模式：
    - 单关键字匹配：'keyword' -> 匹配包含该关键字的日志
    - 组合匹配：('keyword1', 'keyword2') -> 同时包含多个关键字才匹配
    - 动态 slot 匹配：正则提取 slot 号生成动态分类
    
    Args:
        error_log: 错误日志内容（完整日志，可能是TCL XML或Python文本）
        
    Returns:
        失败原因分类标签，如果没有匹配到则返回None
    """
    if not error_log:
        return None
    
    # 步骤1: 全局扫描动态 slot 匹配规则（优先级最高）
    for main_pattern, sub_pattern, extract_pattern, category_template in DYNAMIC_SLOT_RULES:
        # 检查是否同时满足主模式和次模式
        main_match = re.search(main_pattern, error_log)
        sub_match = re.search(sub_pattern, error_log)
        
        if main_match and sub_match:
            # 提取 process 名和 slot 号
            extract_match = re.search(extract_pattern, error_log)
            if extract_match:
                process_name = extract_match.group(1)
                slot_num = extract_match.group(2)
                # 生成动态分类标签
                category = category_template.format(process=process_name, slot=slot_num)
                return category
    
    # 步骤2: 基于日志内容的精确匹配（按照定义的顺序进行匹配）
    # 使用完整日志进行全局匹配，不只是第一次报错
    for log_pattern, category in LOG_BASED_CATEGORIES.items():
        # 支持两种匹配模式
        if isinstance(log_pattern, tuple):
            # 组合匹配：所有关键字都必须存在
            if all(keyword in error_log for keyword in log_pattern):
                return category
        else:
            # 单关键字匹配
            if log_pattern in error_log:
                return category
    
    # 步骤3: 如果没有匹配到任何规则，返回None（留空，后续会触发AI分析）
    return None

def get_category_name(category_code):
    """
    获取分类名称（直接返回分类代码）
    
    Args:
        category_code: 分类代码
        
    Returns:
        分类名称
    """
    if not category_code:
        return None
    return category_code

def get_all_categories():
    """
    获取所有分类
    
    Returns:
        所有分类的字典（值作为键）
    """
    all_categories = {}
    for pattern, category in LOG_BASED_CATEGORIES.items():
        all_categories[category] = category
    return all_categories

def add_log_based_category(log_pattern, category_label):
    """
    动态添加新的日志匹配规则
    
    Args:
        log_pattern: 日志中的关键字或模式
        category_label: 分类标签
        
    Example:
        add_log_based_category('Memory allocation failed', '产品问题-内存不足')
    """
    LOG_BASED_CATEGORIES[log_pattern] = category_label
    print(f"已添加新的分类规则: '{log_pattern}' -> '{category_label}'")

def get_log_based_categories():
    """
    获取所有基于日志的分类规则
    
    Returns:
        LOG_BASED_CATEGORIES字典的副本
    """
    return LOG_BASED_CATEGORIES.copy()
