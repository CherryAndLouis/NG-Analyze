"""修复新数据库表结构 - 将version字段改为product"""

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    print("修改test_scripts表结构...")
    
    # 将version字段改名为product，并增加长度
    db.session.execute(text("""
        ALTER TABLE test_dashboard_all.test_scripts 
        CHANGE COLUMN version product VARCHAR(100) NOT NULL
    """))
    db.session.commit()
    
    print("修改完成!")
    
    # 验证
    result = db.session.execute(text("""
        SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH 
        FROM information_schema.columns 
        WHERE table_schema = 'test_dashboard_all' 
        AND table_name = 'test_scripts' 
        AND COLUMN_NAME = 'product'
    """)).fetchone()
    
    if result:
        print(f"product字段: {result[0]} ({result[1]}({result[2]}))")
    else:
        print("修改失败，product字段不存在")