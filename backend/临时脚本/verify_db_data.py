"""
验证数据库中的script_id匹配是否正确
直接查询数据库对比
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

# 直接使用pymysql，避免SQLAlchemy超时
import pymysql

DB_CONFIG = {
    'host': '55.96.80.202',
    'port': 3306,
    'user': 'comwaretest',
    'password': '123456',
    'database': 'test_dashboard',
    'charset': 'utf8mb4',
    'connect_timeout': 10,
    'read_timeout': 30
}

TASK_ID = '265507'
VERSION = 'V9'

def main():
    print("=" * 80)
    print(f"验证数据库中 task_id={TASK_ID} 的数据")
    print("=" * 80)
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 1. 查询script_executions表中的记录
        print(f"\n1. script_executions表 (task_id={TASK_ID}):")
        cursor.execute("""
            SELECT COUNT(*) FROM script_executions WHERE task_id = %s
        """, (TASK_ID,))
        exec_count = cursor.fetchone()[0]
        print(f"   总记录数: {exec_count}")
        
        # 2. 查询具体的脚本执行记录
        print(f"\n2. 具体执行记录（前10条）:")
        cursor.execute("""
            SELECT se.id, se.script_id, se.status, se.task_id, 
                   ts.script_name, ts.status as script_status
            FROM script_executions se
            LEFT JOIN test_scripts ts ON se.script_id = ts.id
            WHERE se.task_id = %s
            ORDER BY se.id
            LIMIT 10
        """, (TASK_ID,))
        
        rows = cursor.fetchall()
        print(f"   ID\t\tscript_id\tstatus\t\t脚本名\t\t\t\t脚本状态")
        print("   " + "-" * 70)
        for row in rows:
            script_name = row[4][:30] if row[4] else 'NULL'
            print(f"   {row[0]}\t{row[1]}\t\t{row[2]}\t\t{script_name}...\t{row[5]}")
        
        # 3. 检查是否有script_id重复
        print(f"\n3. 检查script_id重复:")
        cursor.execute("""
            SELECT script_id, COUNT(*) as cnt
            FROM script_executions
            WHERE task_id = %s
            GROUP BY script_id
            HAVING COUNT(*) > 1
        """, (TASK_ID,))
        
        dup_rows = cursor.fetchall()
        if dup_rows:
            print(f"   发现重复的script_id: {len(dup_rows)}个")
            for row in dup_rows[:5]:
                print(f"   script_id={row[0]}, 重复次数={row[1]}")
        else:
            print(f"   没有重复的script_id")
        
        # 4. 检查test_scripts表中是否有对应的脚本
        print(f"\n4. 检查test_scripts表中的AppProxy脚本:")
        cursor.execute("""
            SELECT id, script_name, script_path, status, svn_status
            FROM test_scripts
            WHERE version = %s AND script_name LIKE '%AppProxy%'
            LIMIT 5
        """, (VERSION,))
        
        script_rows = cursor.fetchall()
        print(f"   ID\t\t脚本名\t\t\t\t\t状态\t\tsvn_status")
        print("   " + "-" * 70)
        for row in script_rows:
            script_name = row[1][:40] if row[1] else 'NULL'
            print(f"   {row[0]}\t{script_name}...\t{row[3]}\t\t{row[4]}")
        
        # 5. 对比ITC返回的脚本名和数据库中的脚本名
        print(f"\n5. 脚本名匹配验证:")
        # 取一个ITC脚本名
        itc_script_name = "test_AppProxy_20_1_19_20009_T127_P195480_1.py"
        cursor.execute("""
            SELECT id, script_name, status FROM test_scripts
            WHERE version = %s AND script_name = %s
        """, (VERSION, itc_script_name))
        
        match_row = cursor.fetchone()
        if match_row:
            print(f"   ITC脚本 '{itc_script_name}' 匹配到:")
            print(f"   script_id={match_row[0]}, 脚本名={match_row[1]}, 状态={match_row[2]}")
        else:
            print(f"   ITC脚本 '{itc_script_name}' 未在数据库中找到")
        
        conn.close()
        
        print("\n" + "=" * 80)
        print("分析完成")
        print("=" * 80)
        
    except Exception as e:
        print(f"数据库操作失败: {e}")

if __name__ == '__main__':
    main()