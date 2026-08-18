"""批量修改app.py中的version过滤为product过滤"""

import re

# 读取文件
with open('c:/Users/l18630/Desktop/lxy/Python/qoder/new_project/backend/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 替换规则
replacements = [
    # 变量名从version改为product
    ("version = request.args.get('version', 'V9')", "product = request.args.get('product', request.args.get('version', 'V9'))"),
    
    # SQL中的version = :version 改为 FIND_IN_SET(:product, product)
    ("WHERE version = :version AND svn_status", "WHERE FIND_IN_SET(:product, product) AND svn_status"),
    ("WHERE ts.version = :version", "WHERE FIND_IN_SET(:product, ts.product)"),
    ("AND ts.version = :version", "AND FIND_IN_SET(:product, ts.product)"),
    ("AND test_scripts.version = :version", "AND FIND_IN_SET(:product, test_scripts.product)"),
    
    # 参数绑定
    ("{'version': version}", "{'product': product}"),
    ("{'version': product}", "{'product': product}"),
    
    # ORM查询
    ("TestScript.version == version", "db.func.find_in_set(product, TestScript.product) > 0"),
]

for old, new in replacements:
    content = content.replace(old, new)

# 写回文件
with open('c:/Users/l18630/Desktop/lxy/Python/qoder/new_project/backend/app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("批量替换完成!")