"""
直接连接MySQL分析 script_executions 表 task_id=265507 重复问题
"""

import pymysql
from pymysql.cursors import DictCursor

# 数据库配置
DB_CONFIG = {
    'host': '55.96.80.202',
    'port': 3306,
    'user': 'comwaretest',
    'password': '123456',
    'database': 'test_dashboard',
    'charset': 'utf8mb4'
}

TASK_ID = '265507'

def main():
    print("=" * 70)
    print(f"分析 task_id={TASK_ID} 的数据重复问题")
    print("=" * 70)
    
    conn = pymysql.connect(**DB_CONFIG, cursorclass=DictCursor)
    cursor = conn.cursor()
    
    try:
        # 1. 统计总记录数
        print("\n【1】基本统计")
        print("-" * 50)
        
        cursor.execute("SELECT COUNT(*) as total FROM script_executions WHERE task_id = %s", (TASK_ID,))
        total = cursor.fetchone()['total']
        print(f"总记录数: {total}")
        
        # 2. 唯一script_id数量
        cursor.execute("SELECT COUNT(DISTINCT script_id) as cnt FROM script_executions WHERE task_id = %s", (TASK_ID,))
        unique = cursor.fetchone()['cnt']
        print(f"唯一 script_id 数: {unique}")
        print(f"重复记录数: {total - unique}")
        
        # 3. 重复的script_id列表（前20个）
        print("\n【2】重复的 script_id（前20个）")
        print("-" * 50)
        
        cursor.execute("""
            SELECT script_id, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = %s
            GROUP BY script_id
            HAVING COUNT(*) > 1
            ORDER BY COUNT(*) DESC
            LIMIT 20
        """, (TASK_ID,))
        
        dup_list = cursor.fetchall()
        print(f"共有 {len(dup_list)} 个重复的 script_id（仅显示前20）")
        
        for row in dup_list[:10]:
            print(f"  script_id={row['script_id']}, 重复次数={row['cnt']}")
        
        # 4. 查看一个具体重复案例
        if dup_list:
            sample_script_id = dup_list[0]['script_id']
            print(f"\n【3】具体案例: script_id={sample_script_id}")
            print("-" * 50)
            
            cursor.execute("""
                SELECT id, script_id, status, execution_time, executed_at, test_env_ip, itc_script_id
                FROM script_executions
                WHERE task_id = %s AND script_id = %s
                ORDER BY executed_at
            """, (TASK_ID, sample_script_id))
            
            rows = cursor.fetchall()
            for row in rows:
                print(f"  id={row['id']}, status={row['status']}, exec_time={row['execution_time']}, "
                      f"executed_at={row['executed_at']}, test_env_ip={row['test_env_ip']}")
        
        # 5. 分析重复原因 - 不同test_env_ip
        print("\n【4】重复原因分析")
        print("-" * 50)
        
        cursor.execute("""
            SELECT COUNT(DISTINCT test_env_ip) as cnt FROM script_executions 
            WHERE task_id = %s AND test_env_ip IS NOT NULL AND test_env_ip != ''
        """, (TASK_ID,))
        env_count = cursor.fetchone()['cnt']
        print(f"不同的测试环境IP数: {env_count}")
        
        # 不同执行时间
        cursor.execute("""
            SELECT COUNT(DISTINCT DATE(executed_at)) as cnt 
            FROM script_executions WHERE task_id = %s
        """, (TASK_ID,))
        date_count = cursor.fetchone()['cnt']
        print(f"不同执行日期数: {date_count}")
        
        # 6. 查看是否有相同script_id但不同状态
        print("\n【5】检查是否有相同脚本不同状态")
        print("-" * 50)
        
        cursor.execute("""
            SELECT script_id, GROUP_CONCAT(DISTINCT status) as statuses, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = %s
            GROUP BY script_id
            HAVING COUNT(DISTINCT status) > 1
            LIMIT 10
        """, (TASK_ID,))
        
        diff_status = cursor.fetchall()
        if diff_status:
            print(f"有 {len(diff_status)} 个脚本存在不同状态:")
            for row in diff_status:
                print(f"  script_id={row['script_id']}, 状态={row['statuses']}, 次数={row['cnt']}")
        else:
            print("没有发现同一脚本不同状态的情况")
        
        # 7. 检查itc_script_id是否相同
        print("\n【6】检查 itc_script_id")
        print("-" * 50)
        
        if dup_list:
            sample_script_id = dup_list[0]['script_id']
            cursor.execute("""
                SELECT id, itc_script_id, itc_feature_name
                FROM script_executions
                WHERE task_id = %s AND script_id = %s
            """, (TASK_ID, sample_script_id))
            
            rows = cursor.fetchall()
            itc_ids = [r['itc_script_id'] for r in rows if r['itc_script_id']]
            print(f"同一script_id={sample_script_id}的itc_script_id:")
            for r in rows:
                print(f"  id={r['id']}, itc_script_id={r['itc_script_id']}, itc_feature_name={r['itc_feature_name']}")
        
        # 8. 查看重复记录的插入时间分布
        print("\n【7】重复记录的时间分布")
        print("-" * 50)
        
        cursor.execute("""
            SELECT DATE(executed_at) as date, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = %s
            GROUP BY DATE(executed_at)
            ORDER BY date
        """, (TASK_ID,))
        
        dates = cursor.fetchall()
        for d in dates:
            print(f"  {d['date']}: {d['cnt']} 条")
    
    finally:
        conn.close()
    
    print("\n" + "=" * 70)
    print("分析完成")
    print("=" * 70)


if __name__ == '__main__':
    main()