"""
测试脚本：分析 script_executions 表中 task_id=265507 的数据重复问题

功能：
1. 统计该任务的记录总数
2. 找出重复的 script_id
3. 分析重复记录的具体内容差异
4. 调用ITC接口对比实际返回数据
"""

import sys
import os

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app import app
from models import db, ScriptExecution, TestScript
from sqlalchemy import text
import requests
from collections import Counter

# 配置
TASK_ID = '265507'
ITC_BASE_URL = "http://10.141.186.195:5000"  # 根据实际情况调整


def analyze_task_duplicates():
    """分析任务数据重复情况"""
    print("=" * 70)
    print(f"分析 task_id={TASK_ID} 的数据重复问题")
    print("=" * 70)
    
    # 1. 统计总记录数
    print("\n【1】统计基本信息")
    print("-" * 50)
    
    total_sql = text("""
        SELECT COUNT(*) as total
        FROM script_executions
        WHERE task_id = :task_id
    """)
    total_result = db.session.execute(total_sql, {'task_id': TASK_ID}).first()
    total_count = total_result.total
    print(f"该任务在 script_executions 表中的总记录数: {total_count}")
    
    # 2. 统计唯一 script_id 数量
    unique_sql = text("""
        SELECT COUNT(DISTINCT script_id) as unique_count
        FROM script_executions
        WHERE task_id = :task_id
    """)
    unique_result = db.session.execute(unique_sql, {'task_id': TASK_ID}).first()
    unique_count = unique_result.unique_count
    print(f"唯一 script_id 数量: {unique_count}")
    
    # 3. 计算重复数量
    duplicate_count = total_count - unique_count
    print(f"重复记录数: {duplicate_count}")
    
    if duplicate_count == 0:
        print("\n没有重复记录，数据正常。")
        return
    
    # 4. 找出所有重复的 script_id
    print("\n【2】查找重复的 script_id")
    print("-" * 50)
    
    dup_sql = text("""
        SELECT script_id, COUNT(*) as count
        FROM script_executions
        WHERE task_id = :task_id
        GROUP BY script_id
        HAVING COUNT(*) > 1
        ORDER BY COUNT(*) DESC
    """)
    dup_results = db.session.execute(dup_sql, {'task_id': TASK_ID}).fetchall()
    
    print(f"共有 {len(dup_results)} 个 script_id 存在重复")
    print("\n重复次数分布:")
    
    dup_distribution = Counter([r.count for r in dup_results])
    for times, count in sorted(dup_distribution.items(), reverse=True):
        print(f"  重复 {times} 次的 script_id 数量: {count}")
    
    # 5. 显示前10个重复的 script_id 及其记录详情
    print("\n【3】重复记录详情（前10个）")
    print("-" * 50)
    
    for i, dup in enumerate(dup_results[:10]):
        script_id = dup.script_id
        count = dup.count
        
        # 获取脚本名称
        script = TestScript.query.get(script_id)
        script_name = script.script_name if script else "未知"
        
        print(f"\n--- script_id={script_id} ({script_name}), 重复 {count} 次 ---")
        
        # 查询该 script_id 的所有记录
        records_sql = text("""
            SELECT id, status, execution_time, error_message, executed_at, 
                   itc_script_id, itc_feature_name, test_env_ip
            FROM script_executions
            WHERE task_id = :task_id AND script_id = :script_id
            ORDER BY executed_at
        """)
        records = db.session.execute(records_sql, {'task_id': TASK_ID, 'script_id': script_id}).fetchall()
        
        for j, rec in enumerate(records):
            print(f"  记录{j+1}: id={rec.id}, status={rec.status}, exec_time={rec.execution_time}, "
                  f"executed_at={rec.executed_at}, itc_script_id={rec.itc_script_id}, "
                  f"feature={rec.itc_feature_name}, test_env_ip={rec.test_env_ip}")
            if rec.error_message:
                error_preview = rec.error_message[:100] + "..." if len(rec.error_message) > 100 else rec.error_message
                print(f"           error: {error_preview}")
    
    # 6. 分析重复原因
    print("\n【4】重复原因分析")
    print("-" * 50)
    
    # 检查是否是不同测试环境IP
    env_sql = text("""
        SELECT script_id, COUNT(DISTINCT test_env_ip) as env_count
        FROM script_executions
        WHERE task_id = :task_id
        GROUP BY script_id
        HAVING COUNT(*) > 1
    """)
    env_results = db.session.execute(env_sql, {'task_id': TASK_ID}).fetchall()
    
    multi_env_count = sum(1 for r in env_results if r.env_count > 1)
    print(f"有 {multi_env_count} 个重复脚本涉及多个不同的测试环境IP")
    
    # 检查是否是不同执行时间
    time_sql = text("""
        SELECT script_id, COUNT(DISTINCT executed_at) as time_count
        FROM script_executions
        WHERE task_id = :task_id
        GROUP BY script_id
        HAVING COUNT(*) > 1
    """)
    time_results = db.session.execute(time_sql, {'task_id': TASK_ID}).fetchall()
    
    multi_time_count = sum(1 for r in time_results if r.time_count > 1)
    print(f"有 {multi_time_count} 个重复脚本有不同的执行时间")
    
    # 检查是否是不同状态
    status_sql = text("""
        SELECT script_id, COUNT(DISTINCT status) as status_count
        FROM script_executions
        WHERE task_id = :task_id
        GROUP BY script_id
        HAVING COUNT(*) > 1
    """)
    status_results = db.session.execute(status_sql, {'task_id': TASK_ID}).fetchall()
    
    multi_status_count = sum(1 for r in status_results if r.status_count > 1)
    print(f"有 {multi_status_count} 个重复脚本有不同的状态")
    
    return dup_results


def check_itc_api_results():
    """检查ITC接口返回的数据"""
    print("\n" + "=" * 70)
    print("检查 ITC 接口返回数据")
    print("=" * 70)
    
    # 尝试调用ITC接口获取任务结果
    try:
        # 调用后端API获取ITC任务结果
        url = f"{ITC_BASE_URL}/api/itc/task-results"
        params = {'task_id': TASK_ID}
        
        print(f"\n请求URL: {url}")
        print(f"参数: {params}")
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n接口返回成功")
            
            if isinstance(data, list):
                print(f"返回记录数: {len(data)}")
                
                # 检查是否有重复的脚本
                script_names = [r.get('script_name') or r.get('name') for r in data if r.get('script_name') or r.get('name')]
                if script_names:
                    script_counter = Counter(script_names)
                    duplicates = {k: v for k, v in script_counter.items() if v > 1}
                    if duplicates:
                        print(f"\n接口返回中也有重复脚本:")
                        for name, count in duplicates.items():
                            print(f"  {name}: {count} 次")
                    else:
                        print("\n接口返回中没有重复脚本")
            else:
                print(f"返回数据类型: {type(data)}")
                print(f"数据预览: {str(data)[:500]}")
        else:
            print(f"接口返回错误: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"调用接口失败: {e}")


def check_sync_logic():
    """检查同步逻辑"""
    print("\n" + "=" * 70)
    print("检查同步逻辑")
    print("=" * 70)
    
    # 查找同步脚本
    print("\n查找 ITC 同步相关代码...")
    
    sync_files = ['sync_itc_results.py', 'itcApi.py', 'task_management_api.py']
    for f in sync_files:
        file_path = os.path.join(backend_dir, f)
        if os.path.exists(file_path):
            print(f"\n检查 {f}...")
            
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                
                # 查找插入 script_executions 的逻辑
                if 'script_executions' in content and 'INSERT' in content:
                    print(f"  找到 INSERT 操作")
                    
                    # 显示相关代码片段
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if 'INSERT' in line and 'script_executions' in line:
                            print(f"\n  INSERT 语句位置: 第 {i+1} 行")
                            # 显示前后几行
                            start = max(0, i - 2)
                            end = min(len(lines), i + 10)
                            for j in range(start, end):
                                marker = ">>>" if j == i else "   "
                                print(f"  {marker} {j+1}: {lines[j][:100]}")
                            break


def main():
    """主函数"""
    with app.app_context():
        # 分析数据库中的重复数据
        dup_results = analyze_task_duplicates()
        
        # 检查ITC接口
        check_itc_api_results()
        
        # 检查同步逻辑
        check_sync_logic()
        
        print("\n" + "=" * 70)
        print("分析完成")
        print("=" * 70)


if __name__ == '__main__':
    main()