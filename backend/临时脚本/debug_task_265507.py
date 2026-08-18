"""
调试任务265507的同步流程
逐步验证每一条数据的匹配和写入情况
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
    """直接查询ITC API获取脚本列表"""
    url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/scripts"
    params = {'taskId': TASK_ID}
    headers = {
        'Accept': 'application/json, text/plain, */*',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, verify=False, timeout=30)
        if response.status_code == 200:
            data = response.json()
            scripts = data.get('result', [])
            return scripts
        else:
            print(f"API错误: {response.status_code}")
            return []
    except Exception as e:
        print(f"请求失败: {e}")
        return []

def query_itc_task_info():
    """查询任务信息获取script_root_path"""
    url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/info"
    params = {'taskId': TASK_ID}
    headers = {
        'Accept': 'application/json, text/plain, */*',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, verify=False, timeout=30)
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"任务信息API错误: {response.status_code}")
            return {}
    except Exception as e:
        print(f"请求任务信息失败: {e}")
        return {}

def get_script_svn_path(script, script_root_path):
    """从脚本信息提取SVN路径"""
    import re
    
    # 方案1: taskScriptDetail.path
    task_detail = script.get('taskScriptDetail', {})
    full_path = task_detail.get('path', '') if task_detail else ''
    
    if full_path:
        return full_path, "taskScriptDetail.path"
    
    # 方案2: 从featureName构造
    feature_name = script.get('featureName', '')
    script_name = script.get('scriptName', '')
    
    if feature_name and script_name and script_root_path:
        match = re.match(r'\(([^)]+)\)(.+)', feature_name)
        if match:
            path_in_parens = match.group(1)
            dir_name = match.group(2).strip()
            full_path = f"{script_root_path}/{path_in_parens}/{dir_name}/{script_name}"
            return full_path, "featureName构造"
    
    # 方案3: logFile提取
    log_file = script.get('logFile', '')
    if log_file and 'pytestlog.json' in log_file:
        path = '/'.join(log_file.split('/')[:-1])
        return path, "logFile提取"
    
    return None, "无法获取"

def main():
    print("=" * 80)
    print(f"调试任务 {TASK_ID} 的同步流程")
    print("=" * 80)
    
    # 1. 查询任务信息获取script_root_path
    print("\n1. 查询任务信息...")
    task_info = query_itc_task_info()
    
    script_root_path = None
    if 'result' in task_info:
        version_info = task_info['result'].get('versionInfo', [])
        if version_info:
            script_root_path = version_info[0].get('scriptPath', '')
    
    print(f"   script_root_path: {script_root_path}")
    
    # 2. 查询ITC API获取脚本列表
    print("\n2. 查询ITC API获取脚本列表...")
    scripts = query_itc_api()
    print(f"   返回脚本数: {len(scripts)}")
    
    if not scripts:
        print("未获取到脚本数据")
        return
    
    # 3. 分析每条脚本的SVN路径获取情况
    print("\n3. 分析SVN路径获取情况...")
    svn_success = 0
    svn_failed = 0
    svn_by_method = {}
    
    print("\n前20条脚本详情:")
    print("-" * 80)
    
    for i, script in enumerate(scripts[:20]):
        script_name = script.get('scriptName', '')
        itc_script_id = script.get('id', '')
        status = script.get('resultTypeName', '')
        feature_name = script.get('featureName', '')
        
        svn_path, method = get_script_svn_path(script, script_root_path)
        
        if svn_path:
            svn_success += 1
            svn_by_method[method] = svn_by_method.get(method, 0) + 1
        else:
            svn_failed += 1
        
        print(f"[{i+1}] {script_name[:50]}...")
        print(f"    状态: {status}, itc_script_id: {itc_script_id}")
        print(f"    featureName: {feature_name[:40]}...")
        print(f"    SVN路径获取: {'成功' if svn_path else '失败'}")
        if svn_path:
            print(f"    SVN路径: {svn_path[:60]}...")
        print()
    
    # 统计剩余脚本
    for script in scripts[20:]:
        svn_path, method = get_script_svn_path(script, script_root_path)
        if svn_path:
            svn_success += 1
            svn_by_method[method] = svn_by_method.get(method, 0) + 1
        else:
            svn_failed += 1
    
    print("=" * 80)
    print("SVN路径获取统计:")
    print(f"  成功: {svn_success}")
    print(f"  失败: {svn_failed}")
    print(f"  成功率: {svn_success / len(scripts) * 100:.1f}%")
    print(f"\n获取方式分布:")
    for method, count in svn_by_method.items():
        print(f"  {method}: {count}")
    
    # 4. 分析脚本名称重复情况
    print("\n" + "=" * 80)
    print("脚本名称重复情况分析:")
    
    from collections import Counter
    script_names = [s.get('scriptName', '') for s in scripts]
    name_counts = Counter(script_names)
    duplicates = {k: v for k, v in name_counts.items() if v > 1}
    
    print(f"  总脚本数: {len(scripts)}")
    print(f"  唯一脚本名数: {len(name_counts)}")
    print(f"  有重复的脚本名数: {len(duplicates)}")
    
    if duplicates:
        print(f"\n重复最多的脚本名（前5个）:")
        sorted_dups = sorted(duplicates.items(), key=lambda x: -x[1])[:5]
        for name, count in sorted_dups:
            print(f"    {name[:50]}... : {count}次")
    
    # 5. 分析同名脚本的itc_script_id
    print("\n" + "=" * 80)
    print("同名脚本的itc_script_id分析:")
    
    if duplicates:
        sample_name = list(duplicates.keys())[0]
        same_name_scripts = [s for s in scripts if s.get('scriptName') == sample_name]
        
        print(f"\n示例: {sample_name}")
        for s in same_name_scripts[:5]:
            print(f"  itc_script_id={s.get('id')}, status={s.get('resultTypeName')}, feature={s.get('featureName', '')[:30]}")
    
    print("\n" + "=" * 80)
    print("问题诊断结论:")
    print("=" * 80)
    
    if svn_failed > len(scripts) * 0.5:
        print(f"\n⚠️ SVN路径获取失败率过高 ({svn_failed}/{len(scripts)})")
        print("   原因可能:")
        print("   1. taskScriptDetail.path 为空")
        print("   2. script_root_path 获取失败")
        print("   3. featureName 格式不匹配")
        print("\n   影响: 只能用脚本名匹配，可能导致同名脚本匹配错误")
    
    if len(duplicates) > 0:
        print(f"\n⚠️ 存在 {len(duplicates)} 个同名脚本")
        print("   影响: 同名脚本会被匹配到同一个script_id，导致数据混乱")
        print("\n   建议: SVN路径精确匹配必须成功，否则数据会错乱")

if __name__ == '__main__':
    main()