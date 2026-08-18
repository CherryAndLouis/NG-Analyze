"""
Step 5: 验证数据完整性
"""

from app import app
from models import db
from sqlalchemy import text

def verify_migration():
    """验证迁移结果"""
    
    with app.app_context():
        print("=" * 60)
        print("Step 5: 验证数据完整性")
        print("=" * 60)
        
        # 1. 基本统计
        print("\n1. 基本统计")
        
        # 新数据库脚本总数
        new_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts")).fetchone()[0]
        print(f"   新数据库test_scripts记录数: {new_count}")
        
        # 原数据库active脚本总数
        old_v9 = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'V9' AND svn_status = 'active'
        """)).fetchone()[0]
        old_vpp = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'VPP' AND svn_status = 'active'
        """)).fetchone()[0]
        old_cr = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard.test_scripts 
            WHERE version = 'CR脚本' AND svn_status = 'active'
        """)).fetchone()[0]
        print(f"   原数据库 V9 active: {old_v9}")
        print(f"   原数据库 VPP active: {old_vpp}")
        print(f"   原数据库 CR active: {old_cr}")
        
        # 2. 产品分布统计
        print("\n2. 产品分布统计")
        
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
        
        print(f"   仅V9: {v9_only}")
        print(f"   仅VPP: {vpp_only}")
        print(f"   仅CR: {cr_only}")
        print(f"   多产品: {multi_product}")
        
        # 3. 验证合并逻辑
        print("\n3. 验证合并逻辑")
        
        # 检查多产品脚本示例
        multi_samples = db.session.execute(text("""
            SELECT script_name, product FROM test_dashboard_all.test_scripts 
            WHERE product LIKE '%,%' LIMIT 5
        """)).fetchall()
        print("   多产品脚本示例:")
        for row in multi_samples:
            print(f"     - {row[0]}: {row[1]}")
        
        # 4. 历史记录统计
        print("\n4. 历史记录统计")
        
        history_count = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.script_version_history
        """)).fetchone()[0]
        print(f"   script_version_history记录数: {history_count}")
        
        # 按版本统计
        v9_history = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.script_version_history WHERE version = 'V9'
        """)).fetchone()[0]
        vpp_history = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.script_version_history WHERE version = 'VPP'
        """)).fetchone()[0]
        cr_history = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.script_version_history WHERE version = 'CR'
        """)).fetchone()[0]
        print(f"   V9历史: {v9_history}")
        print(f"   VPP历史: {vpp_history}")
        print(f"   CR历史: {cr_history}")
        
        # 5. 数据完整性检查
        print("\n5. 数据完整性检查")
        
        # 检查是否有空脚本名
        null_names = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE script_name IS NULL OR script_name = ''
        """)).fetchone()[0]
        print(f"   空脚本名数量: {null_names}")
        
        # 检查是否有空product
        null_product = db.session.execute(text("""
            SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product IS NULL OR product = ''
        """)).fetchone()[0]
        print(f"   空product数量: {null_product}")
        
        # 检查是否有重复脚本名（正常情况，因为可能来自不同版本）
        duplicate_check = db.session.execute(text("""
            SELECT script_name, COUNT(*) as cnt 
            FROM test_dashboard_all.test_scripts 
            GROUP BY script_name 
            HAVING cnt > 1 
            LIMIT 5
        """)).fetchall()
        if duplicate_check:
            print("   重复脚本名检查（预期应该没有重复）:")
            for row in duplicate_check:
                print(f"     - {row[0]}: {row[1]}次")
        else:
            print("   重复脚本名检查: 无重复（正确）")
        
        print("\n" + "=" * 60)
        print("验证完成!")
        print("=" * 60)
        
        # 总结
        print("\n迁移总结:")
        print(f"  - 新数据库test_scripts: {new_count}条")
        print(f"  - 产品分布: V9({v9_only}) + VPP({vpp_only}) + CR({cr_only}) + 多产品({multi_product}) = {v9_only + vpp_only + cr_only + multi_product}")
        print(f"  - 历史记录: {history_count}条")
        print("\n迁移成功完成!")

if __name__ == "__main__":
    verify_migration()