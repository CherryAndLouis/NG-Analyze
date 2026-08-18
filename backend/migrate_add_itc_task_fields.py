"""
数据库迁移脚本：为RerunTask表添加新字段
- task_name: 自定义任务名称
- description: 任务描述
- task_source: 任务来源 (auto/manual/custom)
- rack_info: 选中的Rack信息（JSON格式）
"""
import pymysql

# 数据库配置
db_config = {
    'host': '55.96.80.202',
    'port': 3306,
    'user': 'comwaretest',
    'password': '123456',
    'database': 'test_dashboard',
    'charset': 'utf8mb4'
}

print('=' * 80)
print('数据库迁移：RerunTask表添加新字段')
print('=' * 80)

conn = pymysql.connect(**db_config)
cursor = conn.cursor()

try:
    # 检查字段是否已存在
    cursor.execute("SHOW COLUMNS FROM rerun_tasks LIKE 'task_name'")
    if cursor.fetchone():
        print('字段 task_name 已存在，跳过')
    else:
        cursor.execute("ALTER TABLE rerun_tasks ADD COLUMN task_name VARCHAR(100)")
        print('添加字段 task_name 成功')
    
    cursor.execute("SHOW COLUMNS FROM rerun_tasks LIKE 'description'")
    if cursor.fetchone():
        print('字段 description 已存在，跳过')
    else:
        cursor.execute("ALTER TABLE rerun_tasks ADD COLUMN description TEXT")
        print('添加字段 description 成功')
    
    cursor.execute("SHOW COLUMNS FROM rerun_tasks LIKE 'task_source'")
    if cursor.fetchone():
        print('字段 task_source 已存在，跳过')
    else:
        cursor.execute("ALTER TABLE rerun_tasks ADD COLUMN task_source VARCHAR(20) DEFAULT 'auto'")
        print('添加字段 task_source 成功')
    
    cursor.execute("SHOW COLUMNS FROM rerun_tasks LIKE 'rack_info'")
    if cursor.fetchone():
        print('字段 rack_info 已存在，跳过')
    else:
        cursor.execute("ALTER TABLE rerun_tasks ADD COLUMN rack_info TEXT")
        print('添加字段 rack_info 成功')
    
    conn.commit()
    print('\n迁移完成')
    
    # 验证结果
    cursor.execute("DESCRIBE rerun_tasks")
    columns = cursor.fetchall()
    print('\n当前表结构:')
    for col in columns:
        print(f'  {col[0]}: {col[1]}')
    
finally:
    cursor.close()
    conn.close()

print('=' * 80)