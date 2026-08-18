"""
简化版测试：分析 script_executions 表 task_id=265507 重复问题
"""

import sys
import os

# 添加backend目录到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine, text
from config import Config

TASK_ID = '265507'

def main():
    # 直接创建数据库连接
    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
    
    print("=" * 70)
    print(f"分析 task_id={TASK_ID} 的数据重复问题")
    print("=" * 70)
    
    with engine.connect() as conn:
        # 1. 统计总记录数
        print("\n【1】基本统计")
        print("-" * 50)
        
        result = conn.execute(text("""
            SELECT COUNT(*) as total FROM script_executions WHERE task_id = :task_id
        """), {'task_id': TASK_ID})
        total = result.fetchone().total
        print(f"总记录数: {total}")
        
        # 2. 唯一script_id数量
        result = conn.execute(text("""
            SELECT COUNT(DISTINCT script_id) as cnt FROM script_executions WHERE task_id = :task_id
        """), {'task_id': TASK_ID})
        unique = result.fetchone().cnt
        print(f"唯一 script_id 数: {unique}")
        print(f"重复记录数: {total - unique}")
        
        # 3. 重复的script_id列表（前20个）
        print("\n【2】重复的 script_id（前20个）")
        print("-" * 50)
        
        result = conn.execute(text("""
            SELECT script_id, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = :task_id
            GROUP BY script_id
            HAVING COUNT(*) > 1
            ORDER BY COUNT(*) DESC
            LIMIT 20
        """), {'task_id': TASK_ID})
        
        dup_list = result.fetchall()
        print(f"共有 {len(dup_list)} 个重复的 script_id（仅显示前20）")
        
        for row in dup_list[:10]:
            print(f"  script_id={row.script_id}, 重复次数={row.cnt}")
        
        # 4. 查看一个具体重复案例
        if dup_list:
            sample_script_id = dup_list[0].script_id
            print(f"\n【3】具体案例: script_id={sample_script_id}")
            print("-" * 50)
            
            result = conn.execute(text("""
                SELECT id, script_id, status, execution_time, executed_at, test_env_ip, itc_script_id
                FROM script_executions
                WHERE task_id = :task_id AND script_id = :sid
                ORDER BY executed_at
            """), {'task_id': TASK_ID, 'sid': sample_script_id})
            
            rows = result.fetchall()
            for row in rows:
                print(f"  id={row.id}, status={row.status}, exec_time={row.execution_time}, "
                      f"executed_at={row.executed_at}, test_env_ip={row.test_env_ip}")
        
        # 5. 分析重复原因
        print("\n【4】重复原因分析")
        print("-" * 50)
        
        # 不同test_env_ip的数量
        result = conn.execute(text("""
            SELECT COUNT(DISTINCT test_env_ip) as cnt FROM script_executions 
            WHERE task_id = :task_id AND test_env_ip IS NOT NULL AND test_env_ip != ''
        """), {'task_id': TASK_ID})
        env_count = result.fetchone().cnt
        print(f"不同的测试环境IP数: {env_count}")
        
        # 不同执行时间的数量
        result = conn.execute(text("""
            SELECT COUNT(DISTINCT DATE(executed_at)) as cnt 
            FROM script_executions WHERE task_id = :task_id
        """), {'task_id': TASK_ID})
        date_count = result.fetchone().cnt
        print(f"不同执行日期数: {date_count}")
        
        # 6. 查看是否有相同script_id但不同状态
        print("\n【5】检查是否有相同脚本不同状态")
        print("-" * 50)
        
        result = conn.execute(text("""
            SELECT script_id, GROUP_CONCAT(DISTINCT status) as statuses, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = :task_id
            GROUP BY script_id
            HAVING COUNT(DISTINCT status) > 1
            LIMIT 10
        """), {'task_id': TASK_ID})
        
        diff_status = result.fetchall()
        if diff_status:
            print(f"有 {len(diff_status)} 个脚本存在不同状态:")
            for row in diff_status:
                print(f"  script_id={row.script_id}, 状态={row.statuses}, 次数={row.cnt}")
        else:
            print("没有发现同一脚本不同状态的情况")
    
    print("\n" + "=" * 70)
    print("分析完成")
    print("=" * 70)


if __name__ == '__main__':
    main()