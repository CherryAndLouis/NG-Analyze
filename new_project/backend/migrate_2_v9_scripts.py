"""
Step 2: 迁移V9版本所有active脚本 - 优化版
使用批量INSERT和参数化查询
"""

import sys
import time
from datetime import datetime
from app import app
from models import db
from sqlalchemy import text

def migrate_v9_scripts():
    """迁移V9版本所有active脚本"""
    
    with app.app_context():
        print("=" * 60)
        print("Step 2: 迁移V9版本脚本")
        print("=" * 60)
        
        # 1. 获取V9 active脚本总数
        result = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'V9' AND svn_status = 'active'
        """)).fetchone()
        total_count = result[0]
        print(f"\nV9 active脚本总数: {total_count}")
        
        if total_count == 0:
            print("没有需要迁移的脚本")
            return
        
        # 2. 使用INSERT INTO ... SELECT方式批量迁移
        # 先清空目标表（如果有数据）
        db.session.execute(text("TRUNCATE TABLE test_dashboard_all.test_scripts"))
        db.session.commit()
        
        print("\n使用批量INSERT INTO SELECT方式迁移...")
        start_time = time.time()
        
        # 直接使用SQL批量插入
        db.session.execute(text("""
            INSERT INTO test_dashboard_all.test_scripts 
            (id, point_id, product, script_name, script_path, status, execution_time, 
             error_message, failure_category, ai_reason, ai_category, last_run, 
             created_at, updated_at, execution_count, team_name, needs_rerun, 
             last_rerun_result, last_rerun_at, last_rerun_task_id, svn_status, 
             deleted_at, is_flaky, pass_rate)
            SELECT 
                id, point_id, 'V9' as product, script_name, script_path, status, execution_time,
                error_message, failure_category, ai_reason, ai_category, last_run,
                created_at, updated_at, execution_count, team_name, needs_rerun,
                last_rerun_result, last_rerun_at, last_rerun_task_id, svn_status,
                deleted_at, is_flaky, pass_rate
            FROM test_dashboard.test_scripts 
            WHERE version = 'V9' AND svn_status = 'active'
        """))
        db.session.commit()
        
        # 获取迁移数量
        migrated_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts")).fetchone()[0]
        print(f"已迁移: {migrated_count} 条记录")
        
        # 3. 写入version历史记录
        print("\n写入version历史记录...")
        db.session.execute(text("""
            INSERT INTO test_dashboard_all.script_version_history 
            (script_id, version, old_script_id, status, svn_status, created_at)
            SELECT 
                ts.id,
                'V9' as version,
                ts.id as old_script_id,
                ts.status,
                ts.svn_status,
                NOW()
            FROM test_dashboard_all.test_scripts ts
        """))
        db.session.commit()
        
        history_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.script_version_history")).fetchone()[0]
        print(f"历史记录数: {history_count}")
        
        # 4. 验证
        elapsed = time.time() - start_time
        print("\n" + "=" * 60)
        print("迁移完成!")
        print("=" * 60)
        print(f"新数据库test_scripts记录数: {migrated_count}")
        print(f"version历史记录数: {history_count}")
        print(f"总耗时: {elapsed:.1f}秒")

if __name__ == "__main__":
    migrate_v9_scripts()