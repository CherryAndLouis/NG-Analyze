"""检查迁移状态"""

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    # 检查新数据库是否存在
    result = db.session.execute(text("SHOW DATABASES LIKE 'test_dashboard_all'")).fetchone()
    if result:
        print('[OK] 新数据库 test_dashboard_all 已存在')
        
        # 检查表数量
        tables = db.session.execute(text("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'test_dashboard_all'")).fetchone()
        print(f'[OK] 表数量: {tables[0]}')
        
        # 检查test_scripts表是否有数据
        count = db.session.execute(text("SELECT COUNT(*) FROM test_dashboard_all.test_scripts")).fetchone()
        print(f'[OK] test_scripts记录数: {count[0]}')
    else:
        print('[X] 新数据库不存在，需要先运行Step 1')