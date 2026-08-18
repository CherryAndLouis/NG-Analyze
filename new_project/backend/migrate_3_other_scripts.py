"""
Step 3: 迁移其他版本脚本并合并 - 批量SQL版本
"""

import time
from app import app
from models import db
from sqlalchemy import text

def migrate_other_versions():
    """迁移其他版本脚本并合并"""
    
    with app.app_context():
        print("=" * 60)
        print("Step 3: 迁移其他版本脚本并合并")
        print("=" * 60)
        
        start_time = time.time()
        
        # 1. 统计其他版本符合条件的脚本
        vpp_count = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'VPP' AND svn_status = 'active' AND status IN ('OK', 'pass')
        """)).fetchone()[0]
        print(f"\nVPP active且通过的脚本: {vpp_count}")
        
        cr_count = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'CR脚本' AND svn_status = 'active' AND status IN ('OK', 'pass')
        """)).fetchone()[0]
        print(f"CR active且通过的脚本: {cr_count}")
        
        # 2. 处理VPP版本 - 批量合并
        print("\n处理VPP版本...")
        process_version_batch('VPP', 'VPP')
        
        # 3. 处理CR版本
        print("\n处理CR版本...")
        process_version_batch('CR脚本', 'CR')
        
        # 4. 统计结果
        final_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts")).fetchone()[0]
        history_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.script_version_history")).fetchone()[0]
        
        # 统计各产品分布
        v9_only = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'V9'
        """)).fetchone()[0]
        vpp_only = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'VPP'
        """)).fetchone()[0]
        cr_only = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'CR'
        """)).fetchone()[0]
        multi_product = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product LIKE '%,%'
        """)).fetchone()[0]
        
        elapsed = time.time() - start_time
        print("\n" + "=" * 60)
        print("迁移完成!")
        print("=" * 60)
        print(f"新数据库test_scripts记录数: {final_count}")
        print(f"version历史记录数: {history_count}")
        print(f"\n产品分布:")
        print(f"  - 仅V9: {v9_only}")
        print(f"  - 仅VPP: {vpp_only}")
        print(f"  - 仅CR: {cr_only}")
        print(f"  - 多产品: {multi_product}")
        print(f"\n总耗时: {elapsed:.1f}秒")

def process_version_batch(source_version, target_product):
    """批量处理单个版本的迁移"""
    
    # 1. 合并已存在的脚本（更新product字段）
    print(f"  合并已存在的脚本...")
    merge_result = db.session.execute(text(f"""
        UPDATE test_dashboard_all.test_scripts target
        JOIN test_dashboard.test_scripts source ON target.script_name = source.script_name
        SET target.product = CONCAT(target.product, ',{target_product}')
        WHERE source.version = '{source_version}' 
        AND source.svn_status = 'active' 
        AND source.status IN ('OK', 'pass')
        AND target.product NOT LIKE '%{target_product}%'
    """))
    db.session.commit()
    merged_count = merge_result.rowcount
    print(f"    合并: {merged_count} 条")
    
    # 2. 插入不存在的脚本
    print(f"  插入新脚本...")
    db.session.execute(text(f"""
        INSERT INTO test_dashboard_all.test_scripts 
        (point_id, product, script_name, script_path, status, execution_time, 
         error_message, failure_category, ai_reason, ai_category, last_run, 
         created_at, updated_at, execution_count, team_name, needs_rerun, 
         last_rerun_result, last_rerun_at, last_rerun_task_id, svn_status, 
         deleted_at, is_flaky, pass_rate)
        SELECT 
            source.point_id, 
            '{target_product}', 
            source.script_name, 
            source.script_path, 
            source.status, 
            source.execution_time,
            source.error_message, 
            source.failure_category, 
            source.ai_reason, 
            source.ai_category, 
            source.last_run,
            source.created_at, 
            source.updated_at, 
            source.execution_count, 
            source.team_name, 
            source.needs_rerun,
            source.last_rerun_result, 
            source.last_rerun_at, 
            source.last_rerun_task_id, 
            source.svn_status,
            source.deleted_at, 
            source.is_flaky, 
            source.pass_rate
        FROM test_dashboard.test_scripts source
        WHERE source.version = '{source_version}' 
        AND source.svn_status = 'active' 
        AND source.status IN ('OK', 'pass')
        AND source.script_name NOT IN (
            SELECT script_name FROM test_dashboard_all.test_scripts
        )
    """))
    db.session.commit()
    
    # 获取新增数量
    new_count = db.session.execute(text(f"""
        SELECT COUNT(*) FROM test_dashboard_all.test_scripts 
        WHERE product = '{target_product}' OR product LIKE '%,{target_product}' OR product LIKE '{target_product},%'
    """)).fetchone()[0] - merged_count
    print(f"    新增: {new_count} 条")
    
    # 3. 写入version历史记录
    print(f"  写入历史记录...")
    db.session.execute(text(f"""
        INSERT INTO test_dashboard_all.script_version_history 
        (script_id, version, old_script_id, status, svn_status, created_at)
        SELECT 
            target.id,
            '{target_product}',
            source.id,
            'merged',
            'active',
            NOW()
        FROM test_dashboard_all.test_scripts target
        JOIN test_dashboard.test_scripts source ON target.script_name = source.script_name
        WHERE source.version = '{source_version}' 
        AND source.svn_status = 'active' 
        AND source.status IN ('OK', 'pass')
    """))
    db.session.commit()
    
    print(f"  {source_version} 处理完成")

if __name__ == "__main__":
    migrate_other_versions()