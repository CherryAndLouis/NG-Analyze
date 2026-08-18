"""
通过API查询 script_executions 表 task_id=265507 数据
"""

import requests
import json

API_BASE_URL = "http://10.141.186.195:5000"
TASK_ID = '265507'

def main():
    print("=" * 70)
    print(f"通过API查询 task_id={TASK_ID} 的数据")
    print("=" * 70)
    
    # 尝试不同的API端点
    endpoints = [
        f"/api/scripts/executions?task_id={TASK_ID}",
        f"/api/task/{TASK_ID}/executions",
        f"/api/script-executions?task_id={TASK_ID}",
    ]
    
    for endpoint in endpoints:
        url = f"{API_BASE_URL}{endpoint}"
        print(f"\n尝试: {url}")
        try:
            response = requests.get(url, timeout=30)
            print(f"状态码: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"返回数据类型: {type(data)}")
                if isinstance(data, list):
                    print(f"记录数: {len(data)}")
                    if data:
                        print(f"第一条记录: {json.dumps(data[0], indent=2, ensure_ascii=False)[:500]}")
                elif isinstance(data, dict):
                    print(f"返回数据: {json.dumps(data, indent=2, ensure_ascii=False)[:500]}")
            else:
                print(f"错误: {response.text[:200]}")
        except Exception as e:
            print(f"请求失败: {e}")
    
    # 尝试查询脚本列表并过滤
    print("\n" + "=" * 70)
    print("尝试查询脚本列表")
    print("=" * 70)
    
    try:
        # 查询脚本列表
        url = f"{API_BASE_URL}/api/scripts"
        params = {'page': 1, 'per_page': 10}
        response = requests.get(url, params=params, timeout=30)
        print(f"脚本列表状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"返回数据: {json.dumps(data, indent=2, ensure_ascii=False)[:500]}")
    except Exception as e:
        print(f"请求失败: {e}")


if __name__ == '__main__':
    main()