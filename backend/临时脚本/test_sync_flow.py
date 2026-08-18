"""
测试同步流程 - 分析 task_id=265507 的数据同步情况
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from app import app
from models import db, TestScript, ScriptExecution, ScriptExecutionHistory
from collections import defaultdict
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TASK_ID = '265507'
VERSION = 'V9'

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
            print(f"ITC API返回: {len(scripts)}个脚本")
            return scripts
        else:
            print(f"API错误: {response.status_code}")
            return []
    except Exception as e:
        print(f"请求失败: {e}")
        return []

def analyze_script_matching(scripts, test_scripts_map):
    """分析脚本匹配情况"""
    matched = 0
    unmatched = 0
    svn_matched = 0
    name_matched = 0
    name_multi_matched = 0
    
    for script in scripts:
        script_name = script.get('scriptName', '')
        svn_path = script.get('svn_path')  # ITC可能没有返回svn_path
        
        # 策略0: SVN路径匹配
        if svn_path and svn_path in test_scripts_map['path']:
            svn_matched += 1
            matched += 1
            continue
        
        # 策略1: 脚本名匹配
        if script_name in test_scripts_map['name']:
            matched_scripts = test_scripts_map['name'][script_name]
            if len(matched_scripts) == 1:
                name_matched += 1
            else:
                name_multi_matched += 1
            matched += 1
        else:
            unmatched += 1
    
    print(f"\n脚本匹配分析:")
    print(f"  总数: {len(scripts)}")
    print(f"  SVN路径匹配: {svn_matched}")
    print(f"  脚本名唯一匹配: {name_matched}")
    print(f"  脚本名多匹配: {name_multi_matched}")
    print(f"  未匹配: {unmatched}")
    
    return matched, unmatched

def analyze_database_state():
    """分析数据库中的执行记录状态"""
    with app.app_context():
        # 1. script_executions表
        exec_total = db.session.query(ScriptExecution).filter(
            ScriptExecution.task_id == TASK_ID
        ).count()
        
        exec_unique_scripts = db.session.query(
            db.func.count(db.distinct(ScriptExecution.script_id))
        ).filter(ScriptExecution.task_id == TASK_ID).scalar()
        
        print(f"\nscript_executions表 (task_id={TASK_ID}):")
        print(f"  总记录数: {exec_total}")
        print(f"  唯一script_id数: {exec_unique_scripts}")
        print(f"  重复记录数: {exec_total - exec_unique_scripts}")
        
        # 2. 查找重复记录
        duplicates = db.session.query(
            ScriptExecution.script_id,
            db.func.count(ScriptExecution.id).label('cnt')
        ).filter(
            ScriptExecution.task_id == TASK_ID
        ).group_by(
            ScriptExecution.script_id
        ).having(
            db.func.count(ScriptExecution.id) > 1
        ).all()
        
        if duplicates:
            print(f"\n重复的script_id（前5个）:")
            for script_id, cnt in duplicates[:5]:
                print(f"  script_id={script_id}, 重复次数={cnt}")
        
        # 3. script_executions_history表
        history_total = db.session.query(ScriptExecutionHistory).filter(
            ScriptExecutionHistory.task_id == TASK_ID
        ).count()
        
        print(f"\nscript_executions_history表 (task_id={TASK_ID}):")
        print(f"  总记录数: {history_total}")
        
        return {
            'exec_total': exec_total,
            'exec_unique': exec_unique_scripts,
            'duplicates': len(duplicates),
            'history_total': history_total
        }

def analyze_script_executions_map():
    """分析同步过程中script_executions_map的构建逻辑"""
    print("\n" + "="*60)
    print("分析 script_executions_map 构建逻辑")
    print("="*60)
    
    # 模拟同步流程中的逻辑
    scripts = query_itc_api()
    
    # 按script_key分组
    script_executions_map = defaultdict(list)
    
    for script in scripts:
        script_name = script.get('scriptName', '')
        # 注意：ITC返回的数据可能没有svn_path
        # 在实际同步中，需要调用 get_script_svn_path() 获取
        
        # 模拟同步流程：使用 script_name 作为 key（因为没有svn_path）
        script_key = script_name  # 如果svn_path为空，使用script_name
        
        execution_record = {
            'task_id': TASK_ID,
            'script_name': script_name,
            'svn_path': None,  # ITC可能没有返回
            'status': script.get('resultTypeName', 'UNKNOWN'),
            'itc_script_id': str(script.get('id', '')),
            'executed_at': '2026-07-26',  # 简化
        }
        script_executions_map[script_key].append(execution_record)
    
    print(f"\nscript_executions_map:")
    print(f"  唯一key数: {len(script_executions_map)}")
    print(f"  总执行记录数: {sum(len(v) for v in script_executions_map.values())}")
    
    # 检查是否有同一个key对应多个execution的情况
    multi_exec_keys = {k: v for k, v in script_executions_map.items() if len(v) > 1}
    if multi_exec_keys:
        print(f"\n多个execution的key数: {len(multi_exec_keys)}")
        for key, executions in list(multi_exec_keys.items())[:3]:
            print(f"  {key}: {len(executions)}个执行记录")
    
    return script_executions_map

def main():
    print("="*60)
    print(f"测试同步流程 - task_id={TASK_ID}")
    print("="*60)
    
    # 1. 查询ITC API
    print("\n1. 查询ITC API...")
    scripts = query_itc_api()
    
    # 2. 加载test_scripts表数据
    print("\n2. 加载test_scripts表...")
    with app.app_context():
        test_scripts = TestScript.query.filter_by(version=VERSION).all()
        
        test_scripts_map = {
            'path': {},  # svn_path -> script
            'name': defaultdict(list),  # script_name -> [scripts]
        }
        
        for s in test_scripts:
            if s.svn_status == 'active':
                if s.script_path:
                    test_scripts_map['path'][s.script_path] = s
                if s.script_name:
                    test_scripts_map['name'][s.script_name].append(s)
        
        print(f"  active脚本数: {len([s for s in test_scripts if s.svn_status == 'active'])}")
        print(f"  有script_path的脚本数: {len(test_scripts_map['path'])}")
        print(f"  唯一script_name数: {len(test_scripts_map['name'])}")
    
    # 3. 分析匹配情况
    print("\n3. 分析脚本匹配...")
    analyze_script_matching(scripts, test_scripts_map)
    
    # 4. 分析数据库状态
    print("\n4. 分析数据库状态...")
    db_state = analyze_database_state()
    
    # 5. 分析script_executions_map构建
    script_executions_map = analyze_script_executions_map()
    
    # 6. 总结
    print("\n" + "="*60)
    print("问题分析总结")
    print("="*60)
    
    print("""
关键发现：
1. ITC返回的脚本数据中，svn_path通常为空（需要从其他字段构造）
2. 当svn_path为空时，使用script_name作为唯一key
3. 如果script_name匹配到多个test_scripts记录，会产生警告
4. script_executions表的唯一键是(script_id, task_id)
5. script_executions_history表的唯一键是(script_id, task_id, itc_script_id)

问题原因：
- 如果同一个script_id在同一个task_id下有多个不同itc_script_id的记录，
  history表会插入多条，但executions表只会保留一条
- executions表的新增记录数应该等于"脚本数×任务数"，但如果之前有数据，应该是更新

建议：
1. 检查SVN路径获取逻辑是否正确
2. 添加更多日志输出，记录每个脚本的匹配结果
3. 检查history表是否有唯一约束导致插入失败
""")

if __name__ == '__main__':
    main()