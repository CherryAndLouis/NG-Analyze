"""检查script_executions表结构"""

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    # 源表结构
    print("源表 test_dashboard.script_executions:")
    result = db.session.execute(text("""
        SELECT COLUMN_NAME, DATA_TYPE 
        FROM information_schema.columns 
        WHERE table_schema = 'test_dashboard' AND table_name = 'script_executions'
        ORDER BY ORDINAL_POSITION
    """)).fetchall()
    for col in result:
        print(f'  - {col[0]} ({col[1]})')
    
    print("\n新表 test_dashboard_all.script_executions:")
    result = db.session.execute(text("""
        SELECT COLUMN_NAME, DATA_TYPE 
        FROM information_schema.columns 
        WHERE table_schema = 'test_dashboard_all' AND table_name = 'script_executions'
        ORDER BY ORDINAL_POSITION
    """)).fetchall()
    for col in result:
        print(f'  - {col[0]} ({col[1]})')