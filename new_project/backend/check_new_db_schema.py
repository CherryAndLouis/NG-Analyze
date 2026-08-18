"""检查新数据库表结构"""

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    # 检查新数据库test_scripts表结构
    result = db.session.execute(text("""
        SELECT COLUMN_NAME, DATA_TYPE FROM information_schema.columns 
        WHERE table_schema = 'test_dashboard_all' AND table_name = 'test_scripts'
        ORDER BY ORDINAL_POSITION
    """)).fetchall()
    print('test_dashboard_all.test_scripts columns:')
    for col in result:
        print(f'  - {col[0]} ({col[1]})')
    
    # 检查是否有product字段
    has_product = any(col[0] == 'product' for col in result)
    has_version = any(col[0] == 'version' for col in result)
    print(f'\nhas product: {has_product}')
    print(f'has version: {has_version}')