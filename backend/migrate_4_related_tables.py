"""
Step 4: 迁移关联表数据 - 分批处理版本
"""

import time
from app import app
from models import db
from sqlalchemy import text

def migrate_related_tables():
    """迁移关联表数据"""
    
    with app.app_context():
        print("=" * 60)
        print("Step 4: 迁移关联表数据")
        print("=" * 60)
        
        start_time = time.time()
        
        # 1. 创建ID映射临时表
        print("\n创建script_id映射表...")
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS test_dashboard_all.script_id_mapping (
                old_id INT NOT NULL,
                new_id INT NOT NULL,
                old_version VARCHAR(50),
                INDEX idx_old_id (old_id),
                INDEX idx_new_id (new_id)
            )
        """))
        db.session.commit()
        
        # 清空并重新填充映射数据
        db.session.execute(text("TRUNCATE TABLE test_dashboard_all.script_id_mapping"))
        db.session.execute(text("""
            INSERT INTO test_dashboard_all.script_id_mapping (old_id, new_id, old_version)
            SELECT old_script_id, script_id, version 
            FROM test_dashboard_all.script_version_history
        """))
        db.session.commit()
        
        mapping_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.script_id_mapping")).fetchone()[0]
        print(f"  映射记录数: {mapping_count}")
        
        # 2. 迁移script_executions（分批）
        print("\n迁移script_executions...")
        migrate_script_executions_batch()
        
        # 3. 迁移ng_analyses
        print("\n迁移ng_analyses...")
        migrate_ng_analyses()
        
        elapsed = time.time() - start_time
        print("\n" + "=" * 60)
        print("关联表迁移完成!")
        print("=" * 60)
        print(f"总耗时: {elapsed:.1f}秒")

def migrate_script_executions_batch():
    """分批迁移script_executions表"""
    
    # 获取源表记录数
    source_count = db.session.execute(text("""
        SELECT COUNT(*) FROM test_dashboard.script_executions se
        JOIN test_dashboard_all.script_id_mapping m ON se.script_id = m.old_id
        WHERE m.old_version = 'V9'
    """)).fetchone()[0]
    print(f"  需迁移记录数: {source_count}")
    
    # 分批迁移，每批10万条
    batch_size = 100000
    offset = 0
    migrated = 0
    
    while offset < source_count:
        db.session.execute(text(f"""
            INSERT INTO test_dashboard_all.script_executions
            (script_id, status, execution_time, error_message, executed_at, 
             failure_category, task_id, test_env_ip, itc_script_id, itc_feature_id,
             itc_feature_name, itc_log_file, itc_executor, itc_executor_ip,
             itc_begin_time, itc_end_time, itc_ng_reason, itc_topo_file)
            SELECT 
                m.new_id,
                se.status,
                se.execution_time,
                se.error_message,
                se.executed_at,
                se.failure_category,
                se.task_id,
                se.test_env_ip,
                se.itc_script_id,
                se.itc_feature_id,
                se.itc_feature_name,
                se.itc_log_file,
                se.itc_executor,
                se.itc_executor_ip,
                se.itc_begin_time,
                se.itc_end_time,
                se.itc_ng_reason,
                se.itc_topo_file
            FROM test_dashboard.script_executions se
            JOIN test_dashboard_all.script_id_mapping m ON se.script_id = m.old_id
            WHERE m.old_version = 'V9'
            LIMIT {batch_size} OFFSET {offset}
        """))
        db.session.commit()
        
        migrated += batch_size
        offset += batch_size
        print(f"  已迁移: {min(migrated, source_count)}/{source_count}")
    
    target_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.script_executions")).fetchone()[0]
    print(f"  最终记录数: {target_count}")

def migrate_ng_analyses():
    """迁移ng_analyses表"""
    
    # 获取源表记录数
    source_count = db.session.execute(text("""
        SELECT COUNT(*) FROM test_dashboard.ng_analyses
    """)).fetchone()[0]
    print(f"  源表记录数: {source_count}")
    
    # 检查ng_analyses新表结构
    columns_result = db.session.execute(text("""
        SELECT COLUMN_NAME FROM information_schema.columns 
        WHERE table_schema = 'test_dashboard_all' AND table_name = 'ng_analyses'
        ORDER BY ORDINAL_POSITION
    """)).fetchall()
    columns = [col[0] for col in columns_result]
    print(f"  新表字段: {', '.join(columns)}")
    
    # 迁移NG分析记录（通过映射表）
    try:
        db.session.execute(text("""
            INSERT INTO test_dashboard_all.ng_analyses
            SELECT na.* FROM test_dashboard.ng_analyses na
            JOIN test_dashboard_all.script_id_mapping m ON na.script_id = m.old_id
            WHERE m.old_version = 'V9'
        """))
        db.session.commit()
        
        target_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.ng_analyses")).fetchone()[0]
        print(f"  已迁移记录数: {target_count}")
    except Exception as e:
        print(f"  迁移失败: {e}")

if __name__ == "__main__":
    migrate_related_tables()