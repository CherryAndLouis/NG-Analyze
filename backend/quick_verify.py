"""快速验证"""

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    # 基本统计
    new_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts")).fetchone()[0]
    history_count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.script_version_history")).fetchone()[0]
    
    v9_only = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'V9'")).fetchone()[0]
    vpp_only = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'VPP'")).fetchone()[0]
    cr_only = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product = 'CR'")).fetchone()[0]
    multi = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts WHERE product LIKE '%,%'")).fetchone()[0]
    
    print("=" * 50)
    print("迁移验证结果")
    print("=" * 50)
    print(f"test_scripts总数: {new_count}")
    print(f"script_version_history: {history_count}")
    print(f"\n产品分布:")
    print(f"  仅V9: {v9_only}")
    print(f"  仅VPP: {vpp_only}")
    print(f"  仅CR: {cr_only}")
    print(f"  多产品: {multi}")
    print(f"  合计: {v9_only + vpp_only + cr_only + multi}")
    print("=" * 50)
    print("迁移完成!")