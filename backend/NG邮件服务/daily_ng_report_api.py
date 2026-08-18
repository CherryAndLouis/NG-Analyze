"""
每日NG情况统计报告 - 独立运行版本
通过调用API接口获取数据，生成JSON供Jenkins发送邮件

使用方法：
    python daily_ng_report_api.py
    
环境要求：
    - Python 3.x
    - requests库 (pip install requests)
    
配置：
    - API_BASE_URL: 后端服务地址
    - VERSIONS: 要统计的版本列表
"""

import requests
import json
import os
from datetime import datetime
from typing import Dict, Any

# ==================== 配置区 ====================
API_BASE_URL = "http://10.141.186.195:5000"  # 后端服务地址
VERSIONS = ['V9', 'VPP', 'CR', 'Version_notsupport']          # 要统计的版本
OUTPUT_FILE = "ng_report_data.json"     # 输出JSON文件名
# ================================================


def get_basic_stats(version: str) -> Dict[str, Any]:
    """
    获取指定版本的基础统计数据
    
    Args:
        version: 版本名称 (V9, VPP, CR)
    
    Returns:
        基础统计数据字典
    """
    try:
        url = f"{API_BASE_URL}/api/dashboard/basic-stats"
        params = {'version': version}
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        return response.json()
        
    except Exception as e:
        print(f"  [错误] 获取基础统计失败: {e}")
        return {}


def get_ng_analysis_stats(version: str) -> Dict[str, Any]:
    """
    获取指定版本的NG分析统计数据
    
    Args:
        version: 版本名称
    
    Returns:
        NG分析统计数据
    """
    try:
        url = f"{API_BASE_URL}/api/ng-analysis/stats"
        params = {'version': version}
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        return response.json()
        
    except Exception as e:
        print(f"  [警告] 获取NG分析统计失败: {e}")
        return {}


def get_version_stats(version: str) -> Dict[str, Any]:
    """
    获取指定版本的完整统计数据
    
    Args:
        version: 版本名称
    
    Returns:
        完整统计数据字典
    """
    # 获取基础统计
    basic_stats = get_basic_stats(version)
    
    # 获取NG分析统计
    ng_stats = get_ng_analysis_stats(version)
    
    # 合并数据
    total = basic_stats.get('total', 0)
    ok = basic_stats.get('ok', 0)
    ng = basic_stats.get('ng', 0)
    error = basic_stats.get('error', 0)
    
    # 计算通过率
    pass_rate = round(ok / max(total, 1) * 100, 1) if total > 0 else 0
    
    return {
        'version': version,
        'total': total,
        'ok': ok,
        'ng': ng,
        'error': error,
        'not_test': basic_stats.get('not_test', 0),
        'not_support': basic_stats.get('not_support', 0),
        'never_run': basic_stats.get('never_run', 0),
        'flaky_count': basic_stats.get('flaky_count', 0),
        'bug_ng_count': basic_stats.get('bug_ng_count', 0),
        'cmd_not_support_count': basic_stats.get('cmd_not_support_count', 0),
        'analyzed_count': ng_stats.get('analyzed_count', 0),
        'pending_count': ng_stats.get('pending_count', 0),
        'pass_rate': pass_rate
    }


def generate_report_data() -> Dict[str, Any]:
    """
    生成完整的报告数据
    
    Returns:
        完整的报告数据字典
    """
    stats_list = []
    
    for version in VERSIONS:
        print(f"正在统计 {version} 版本...")
        stats = get_version_stats(version)
        stats_list.append(stats)
        print(f"  总数: {stats['total']}, OK: {stats['ok']}, NG: {stats['ng']}, ERROR: {stats['error']}, 通过率: {stats['pass_rate']}%")
    
    # 计算总体统计
    total_scripts = sum(s.get('total', 0) for s in stats_list)
    total_ok = sum(s.get('ok', 0) for s in stats_list)
    total_ng = sum(s.get('ng', 0) for s in stats_list)
    total_error = sum(s.get('error', 0) for s in stats_list)
    total_bug_ng = sum(s.get('bug_ng_count', 0) for s in stats_list)
    total_analyzed = sum(s.get('analyzed_count', 0) for s in stats_list)
    total_pending = sum(s.get('pending_count', 0) for s in stats_list)
    
    # 构建返回数据
    result = {
        'success': True,
        'report_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'api_base_url': API_BASE_URL,
        'summary': {
            'total_scripts': total_scripts,
            'total_ok': total_ok,
            'total_ng': total_ng,
            'total_error': total_error,
            'total_bug_ng': total_bug_ng,
            'total_analyzed': total_analyzed,
            'total_pending': total_pending
        },
        'versions': stats_list
    }
    
    return result


def check_api_health() -> bool:
    """
    检查API服务是否可用
    
    Returns:
        是否可用
    """
    try:
        # 尝试调用一个简单的API来检查服务状态
        url = f"{API_BASE_URL}/api/dashboard/basic-stats"
        response = requests.get(url, params={'version': 'V9'}, timeout=5)
        return response.status_code == 200
    except:
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("每日NG情况统计报告")
    print("=" * 60)
    print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API地址: {API_BASE_URL}")
    print()
    
    # 检查API服务是否可用
    if not check_api_health():
        print("[警告] API服务可能不可用，请确保后端服务正在运行")
        print(f"[提示] 请检查 {API_BASE_URL} 是否可访问")
    else:
        print("[信息] API服务连接正常")
    
    print()
    
    # 生成报告数据
    result = generate_report_data()
    
    # 输出JSON到文件
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, OUTPUT_FILE)
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print()
    print("=" * 60)
    print(f"JSON数据已保存到: {json_path}")
    print(f"脚本总数: {result['summary']['total_scripts']}")
    print(f"OK: {result['summary']['total_ok']}, NG: {result['summary']['total_ng']}, ERROR: {result['summary']['total_error']}")
    print("=" * 60)
    
    return result


if __name__ == '__main__':
    main()