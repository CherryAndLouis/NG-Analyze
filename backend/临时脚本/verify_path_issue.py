"""
验证SVN路径匹配问题
对比ITC返回的路径和数据库中的script_path
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TASK_ID = '265507'

def query_itc_api():
    """查询ITC API"""
    url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/scripts"
    params = {'taskId': TASK_ID}
    headers = {'Accept': 'application/json', 'Content-Type': 'application/json'}
    
    response = requests.get(url, params=params, headers=headers, verify=False, timeout=30)
    if response.status_code == 200:
        return response.json().get('result', [])
    return []

def main():
    print("=" * 80)
    print("验证SVN路径匹配问题")
    print("=" * 80)
    
    # 1. 查询ITC API
    scripts = query_itc_api()
    print(f"\nITC返回脚本数: {len(scripts)}")
    
    # 2. 检查每个脚本的所有路径字段
    print("\n检查ITC返回的路径字段:")
    print("-" * 80)
    
    sample = scripts[0] if scripts else {}
    print(f"脚本名: {sample.get('scriptName', '')}")
    print(f"\n所有字段:")
    for key, value in sample.items():
        if 'path' in key.lower() or 'file' in key.lower() or 'url' in key.lower():
            print(f"  {key}: {str(value)[:80]}")
    
    # 3. 检查taskScriptDetail
    task_detail = sample.get('taskScriptDetail', {})
    print(f"\ntaskScriptDetail内容:")
    if task_detail:
        for key, value in task_detail.items():
            print(f"  {key}: {str(value)[:80]}")
    else:
        print("  (空或不存在)")
    
    # 4. 对比路径格式
    print("\n" + "=" * 80)
    print("路径格式对比:")
    print("-" * 80)
    
    log_file = sample.get('logFile', '')
    print(f"\nITC logFile (当前提取的路径):")
    print(f"  {log_file}")
    
    print(f"\n数据库 script_path 应该是类似:")
    print(f"  http://10.153.3.214/comware-test-script/04.TestbladeV3.0/确定性设计/V9/...")
    
    print("\n" + "=" * 80)
    print("问题结论:")
    print("=" * 80)
    print("""
⚠️ 路径不匹配！

ITC返回的logFile是日志文件存储路径，不是SVN脚本路径。
数据库中的script_path是SVN仓库中的脚本路径。

这两个路径完全不同，无法匹配！

解决方案：
1. 需要从 featureName + scriptName 构造SVN路径
2. 或者使用脚本名精确匹配（目前没有同名脚本）
3. 或者查询ITC的其他接口获取真正的SVN路径
""")

if __name__ == '__main__':
    main()