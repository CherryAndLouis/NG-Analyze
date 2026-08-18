"""
统计各组未使用token的用户（排除开发组）
"""

import pandas as pd
import yaml
from collections import defaultdict
import os

# 文件路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(SCRIPT_DIR, 'usage_stats_20260522_102445.xlsx')
YAML_FILE = os.path.join(SCRIPT_DIR, 'user_list.yml')

# 读取Excel
df = pd.read_excel(EXCEL_FILE)

# 获取已使用的令牌名称（去重）
used_tokens = df['令牌名称'].unique().tolist()
print(f"已使用令牌数量: {len(used_tokens)}")

# 读取用户列表
with open(YAML_FILE, 'r', encoding='utf-8') as f:
    user_data = yaml.safe_load(f)

user_group_map = user_data['module']
print(f"用户总数: {len(user_group_map)}")

# 匹配令牌到用户（后5位数字匹配）
def match_token_to_user(token):
    """令牌名称后5位匹配用户名后5位"""
    # 提取令牌中的数字部分
    digits = token[1:] if len(token) > 1 else token  # 去掉第一个字母
    for username, group in user_group_map.items():
        if username.endswith(digits):
            return username, group
    return None, None

# 获取已使用用户
used_users = set()
for token in used_tokens:
    username, group = match_token_to_user(token)
    if username:
        used_users.add(username)

print(f"已使用用户数: {len(used_users)}")

# 统计各组用户
group_all_users = defaultdict(list)  # 所有用户
group_used_users = defaultdict(list)  # 已使用用户

for username, group in user_group_map.items():
    group_all_users[group].append(username)
    if username in used_users:
        group_used_users[group].append(username)

# 排除开发组
exclude_groups = ['开发']

# 输出统计结果
print("\n" + "="*80)
print("各组Token使用统计（排除开发组）")
print("="*80)

results = []
for group in sorted(group_all_users.keys()):
    if group in exclude_groups:
        continue
    
    all_count = len(group_all_users[group])
    used_count = len(group_used_users[group])
    unused_count = all_count - used_count
    unused_users = [u for u in group_all_users[group] if u not in used_users]
    
    results.append({
        'group': group,
        'total': all_count,
        'used': used_count,
        'unused': unused_count,
        'unused_rate': round(unused_count / all_count * 100, 1) if all_count > 0 else 0,
        'unused_users': unused_users
    })
    
    print(f"\n【{group}组】")
    print(f"  总人数: {all_count}")
    print(f"  已使用: {used_count}")
    print(f"  未使用: {unused_count} ({round(unused_count / all_count * 100, 1)}%)")
    if unused_users:
        print(f"  未使用用户:")
        for user in unused_users:
            print(f"    - {user}")

# 汇总统计
print("\n" + "="*80)
print("汇总统计")
print("="*80)
total_all = sum(r['total'] for r in results)
total_used = sum(r['used'] for r in results)
total_unused = sum(r['unused'] for r in results)
print(f"总人数: {total_all}")
print(f"已使用: {total_used}")
print(f"未使用: {total_unused} ({round(total_unused / total_all * 100, 1)}%)")

# 导出Excel
output_file = os.path.join(SCRIPT_DIR, 'token_unused_stats.xlsx')
with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    # 汇总表
    summary_df = pd.DataFrame([{
        '分组': r['group'],
        '总人数': r['total'],
        '已使用': r['used'],
        '未使用': r['unused'],
        '未使用率(%)': r['unused_rate']
    } for r in results])
    summary_df.to_excel(writer, sheet_name='汇总', index=False)
    
    # 各组详细表
    for r in results:
        if r['unused_users']:
            detail_df = pd.DataFrame({'未使用用户': r['unused_users']})
            # 替换sheet名称中的非法字符
            sheet_name = r['group'].replace('/', '_').replace('\\', '_')
            detail_df.to_excel(writer, sheet_name=sheet_name, index=False)

print(f"\n已导出到: {output_file}")