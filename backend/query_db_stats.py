"""
查询数据库中各版本脚本数量
"""
from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    # 查询各版本脚本数量
    result = db.session.execute(text('''
        SELECT version, svn_status, COUNT(*) as count 
        FROM test_scripts 
        GROUP BY version, svn_status 
        ORDER BY version, svn_status
    ''')).fetchall()
    
    print('=== 各版本脚本数量 ===')
    for row in result:
        print(f'  {row[0]} - {row[1]}: {row[2]}')
    
    # 总数
    total = db.session.execute(text('SELECT COUNT(*) FROM test_scripts')).fetchone()[0]
    print(f'\n总脚本数: {total}')
    
    # active脚本数
    active = db.session.execute(text("SELECT COUNT(*) FROM test_scripts WHERE svn_status = 'active'")).fetchone()[0]
    print(f'active脚本数: {active}')
    
    # V9 active脚本数
    v9_active = db.session.execute(text("SELECT COUNT(*) FROM test_scripts WHERE version = 'V9' AND svn_status = 'active'")).fetchone()[0]
    print(f'V9 active脚本数: {v9_active}')
    
    # 其他版本active且通过的脚本数
    other_pass = db.session.execute(text("""
        SELECT COUNT(*) FROM test_scripts 
        WHERE version != 'V9' 
        AND svn_status = 'active' 
        AND status IN ('OK', 'pass')
    """)).fetchone()[0]
    print(f'其他版本active且通过的脚本数: {other_pass}')
    
    # 查看所有表
    tables = db.session.execute(text('SHOW TABLES')).fetchall()
    print(f'\n=== 数据库表列表 ({len(tables)}个) ===')
    for t in tables:
        print(f'  {t[0]}')