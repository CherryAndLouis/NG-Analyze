"""
清理 script_executions 表中的重复数据
规则：每个 (script_id, task_id) 组合只保留最新的一条记录
"""
import pymysql
from collections import defaultdict

DB_CONFIG = {
    'host': '55.96.80.202',
    'port': 3306,
    'user': 'comwaretest',
    'password': '123456',
    'database': 'test_dashboard',
    'charset': 'utf8mb4',
    'connect_timeout': 10,
    'read_timeout': 60
}

def analyze_duplicates():
    """分析重复数据"""
    print("=" * 60)
    print("分析 script_executions 表重复数据")
    print("=" * 60)
    
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    try:
        # 1. 统计总数
        cursor.execute("SELECT COUNT(*) FROM script_executions")
        total = cursor.fetchone()[0]
        print(f"\n总记录数: {total}")
        
        # 2. 统计唯一(script_id, task_id)数
        cursor.execute("""
            SELECT COUNT(DISTINCT CONCAT(script_id, '_', task_id))
            FROM script_executions
        """)
        unique_pairs = cursor.fetchone()[0]
        print(f"唯一(script_id, task_id)对数: {unique_pairs}")
        print(f"重复记录数: {total - unique_pairs}")
        
        # 3. 查找所有重复的(script_id, task_id)
        cursor.execute("""
            SELECT script_id, task_id, COUNT(*) as cnt
            FROM script_executions
            GROUP BY script_id, task_id
            HAVING COUNT(*) > 1
            ORDER BY cnt DESC
        """)
        
        duplicates = cursor.fetchall()
        print(f"\n重复的(script_id, task_id)对数: {len(duplicates)}")
        
        if duplicates:
            print("\n重复最多的前10个:")
            for i, (script_id, task_id, cnt) in enumerate(duplicates[:10]):
                print(f"  [{i+1}] script_id={script_id}, task_id={task_id}, 重复次数={cnt}")
        
        # 4. 计算需要删除的记录数
        total_to_delete = sum(cnt - 1 for _, _, cnt in duplicates)
        print(f"\n需要删除的记录数: {total_to_delete}")
        
        return len(duplicates), total_to_delete
        
    finally:
        conn.close()


def cleanup_duplicates(dry_run=True):
    """
    清理重复数据
    dry_run=True: 只显示将要删除的记录，不实际删除
    dry_run=False: 实际执行删除
    """
    print("\n" + "=" * 60)
    print(f"{'【预览模式】' if dry_run else '【执行模式】'}清理重复数据")
    print("=" * 60)
    
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    try:
        # 查找所有重复的(script_id, task_id)
        cursor.execute("""
            SELECT script_id, task_id, COUNT(*) as cnt
            FROM script_executions
            GROUP BY script_id, task_id
            HAVING COUNT(*) > 1
        """)
        
        duplicates = cursor.fetchall()
        
        if not duplicates:
            print("\n没有发现重复数据")
            return
        
        deleted_count = 0
        
        for script_id, task_id, cnt in duplicates:
            # 查看该(script_id, task_id)的所有记录
            cursor.execute("""
                SELECT id, script_id, task_id, status, executed_at, itc_script_id
                FROM script_executions
                WHERE script_id = %s AND task_id = %s
                ORDER BY executed_at DESC, id DESC
            """, (script_id, task_id))
            
            records = cursor.fetchall()
            
            if dry_run:
                print(f"\nscript_id={script_id}, task_id={task_id} ({len(records)}条记录):")
                for i, r in enumerate(records):
                    action = "[保留]" if i == 0 else "[删除]"
                    print(f"  {action} id={r[0]}, status={r[3]}, executed_at={r[4]}, itc_script_id={r[5]}")
            
            if not dry_run:
                # 保留最新的记录（executed_at最大），删除其他的
                keep_id = records[0][0]
                delete_ids = [r[0] for r in records[1:]]
                
                if delete_ids:
                    cursor.execute("""
                        DELETE FROM script_executions
                        WHERE id IN (%s)
                    """ % ','.join(str(id) for id in delete_ids))
                    deleted_count += len(delete_ids)
        
        if not dry_run:
            conn.commit()
            print(f"\n已删除 {deleted_count} 条重复记录")
        else:
            print(f"\n预览完成，共 {len(duplicates)} 组重复数据")
            print("如需执行删除，请设置 dry_run=False")
        
    finally:
        conn.close()


if __name__ == '__main__':
    # 第一步：分析重复数据
    dup_count, to_delete = analyze_duplicates()
    
    # 第二步：预览将要删除的数据
    if dup_count > 0:
        print("\n")
        cleanup_duplicates(dry_run=False)
        
        print("\n" + "=" * 60)
        print("确认删除？")
        print("如果确认无误，请修改代码: cleanup_duplicates(dry_run=False)")
        print("=" * 60)
        
        # 第三步：执行删除（取消注释以下行来执行）
        # cleanup_duplicates(dry_run=False)