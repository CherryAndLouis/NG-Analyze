"""批量修改后端文件中的version过滤"""

import os

files_to_fix = [
    'c:/Users/l18630/Desktop/lxy/Python/qoder/new_project/backend/sync_itc_results.py',
    'c:/Users/l18630/Desktop/lxy/Python/qoder/new_project/backend/task_management_api.py',
    'c:/Users/l18630/Desktop/lxy/Python/qoder/new_project/backend/itc_task_api.py',
]

# 替换规则
replacements = [
    # ORM查询
    ("TestScript.version == version", "db.func.find_in_set(product, TestScript.product) > 0"),
    
    # SQL查询
    ("WHERE svn_status = 'active' AND version = :version", "WHERE svn_status = 'active' AND FIND_IN_SET(:product, product)"),
    ("WHERE version = :version AND svn_status", "WHERE FIND_IN_SET(:product, product) AND svn_status"),
    ("AND na.version = :version", "AND FIND_IN_SET(:product, na.product)"),
    ("ts.version = :version_single", "FIND_IN_SET(:product, ts.product)"),
    
    # 参数绑定
    ("{'version': version}", "{'product': product}"),
    
    # 版本列表查询
    ("db.session.query(distinct(TestScript.version))", "db.session.query(db.func.distinct(TestScript.product))"),
    ("TestScript.version)).all()", "TestScript.product)).all()"),
]

for file_path in files_to_fix:
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        for old, new in replacements:
            content = content.replace(old, new)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"已修改: {file_path}")
    else:
        print(f"文件不存在: {file_path}")

print("\n批量修改完成!")