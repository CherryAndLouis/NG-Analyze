"""
将VPP版本中重复脚本的status为null的记录标记为deleted

逻辑：
1. 查找VPP版本中status为null的脚本
2. 检查是否存在同名脚本且status不为null
3. 如果存在，将status为null的脚本svn_status更新为'deleted'
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from models import db, TestScript
from sqlalchemy import text

def mark_vpp_duplicate_null_as_deleted():
    """将VPP版本中重复脚本的null状态记录标记为deleted"""
    
    with app.app_context():
        print("=" * 60)
        print("VPP版本重复脚本null状态清理")
        print("=" * 60)
        
        # 1. 查询VPP版本中status为null的脚本
        null_scripts_sql = text("""
            SELECT id, script_name, svn_status
            FROM test_scripts
            WHERE version = 'VPP' AND status IS NULL
        """)
        null_scripts = db.session.execute(null_scripts_sql).all()
        
        print(f"\nVPP版本中status为null的脚本数: {len(null_scripts)}")
        
        # 2. 查询VPP版本中status不为null的脚本名列表
        non_null_names_sql = text("""
            SELECT DISTINCT script_name
            FROM test_scripts
            WHERE version = 'VPP' AND status IS NOT NULL
        """)
        non_null_names = db.session.execute(non_null_names_sql).all()
        non_null_name_set = {row.script_name for row in non_null_names}
        
        print(f"VPP版本中status不为null的脚本名数: {len(non_null_name_set)}")
        
        # 3. 找出需要标记为deleted的脚本
        to_delete_ids = []
        for script in null_scripts:
            if script.script_name in non_null_name_set:
                # 存在同名脚本且status不为null，标记此记录为deleted
                to_delete_ids.append(script.id)
                print(f"  - ID={script.id}, script_name={script.script_name} -> 将标记为deleted")
        
        print(f"\n需要标记为deleted的记录数: {len(to_delete_ids)}")
        
        if not to_delete_ids:
            print("没有需要处理的记录")
            return
        
        # 4. 执行更新
        update_sql = text("""
            UPDATE test_scripts
            SET svn_status = 'deleted'
            WHERE id IN :ids
        """)
        
        db.session.execute(update_sql, {'ids': tuple(to_delete_ids)})
        db.session.commit()
        
        print(f"\n成功更新 {len(to_delete_ids)} 条记录的svn_status为'deleted'")
        
        # 5. 验证结果
        verify_sql = text("""
            SELECT COUNT(*) as cnt
            FROM test_scripts
            WHERE version = 'VPP' AND status IS NULL AND svn_status = 'deleted'
        """)
        verify_result = db.session.execute(verify_sql).scalar()
        print(f"\n验证: VPP版本status为null且svn_status为deleted的记录数 = {verify_result}")

if __name__ == '__main__':
    mark_vpp_duplicate_null_as_deleted()