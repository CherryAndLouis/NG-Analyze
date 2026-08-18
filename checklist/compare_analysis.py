import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# 读取文件2 - 测试点
df2 = pd.read_excel('2.xlsx')
test_cases = df2['测试用例名称'].dropna().tolist()

print('='*80)
print('文件2测试点统计')
print('='*80)
print(f'测试用例总数: {len(test_cases)}')

# 提取测试用例名称
for i, name in enumerate(test_cases):
    if name and str(name).strip():
        print(f'{i+1}. {name}')

# 读取文件4 - Checklist
df4 = pd.read_excel('4.xlsx')
check_items = []
for i, row in df4.iterrows():
    item = row.iloc[0] if pd.notna(row.iloc[0]) else None
    if item and '检查项' not in str(item):
        check_items.append(str(item))

print('\n')
print('='*80)
print('文件4 Checklist统计')
print('='*80)
print(f'检查项总数: {len(check_items)}')

# 分类检查项
categories = {
    '公有检查项': [],
    'BGP特有检查项': [],
    'IGP特有检查项': [],
    'MCAST特有检查项': [],
    'LSM特有检查项': [],
    'L2VPN特有检查项': []
}

current_category = '公有检查项'
for item in check_items:
    if '一、公有检查项' in item or '公有检查项' in item:
        current_category = '公有检查项'
        continue
    elif '二、BGP特有检查项' in item:
        current_category = 'BGP特有检查项'
        continue
    elif '三、IGP特有检查项' in item:
        current_category = 'IGP特有检查项'
        continue
    elif '四、MCAST特有检查项' in item:
        current_category = 'MCAST特有检查项'
        continue
    elif '五、LSM特有检查项' in item:
        current_category = 'LSM特有检查项'
        continue
    elif '六、L2VPN特有检查项' in item:
        current_category = 'L2VPN特有检查项'
        continue
    
    categories[current_category].append(item)

for cat, items in categories.items():
    print(f'\n{cat}: {len(items)}项')
    for i, item in enumerate(items):
        print(f'  {i+1}. {item[:60]}...' if len(item) > 60 else f'  {i+1}. {item}')

# 对照分析
print('\n')
print('='*80)
print('对照分析：测试点与Checklist覆盖情况')
print('='*80)

# 分析测试点覆盖的checklist项
covered_items = []
uncovered_items = []

# 关键词匹配
keywords_map = {
    '命令行': ['命令行功能测试', 'buildrun功能测试', 'Commit功能测试'],
    'netconf': ['netconf功能点测试'],
    'restful': ['netconf功能点测试'],
    'grpc': ['Grpc功能点覆盖'],
    'yang': ['netconf功能点测试'],
    '反射': ['是否和反射组合测试'],
    'BGP': ['是否测试BGP多实例', '是否测试bgp删除', '是否测试vpn组合测试'],
    '邻居': ['是否测试各种邻居类型', '是否测试路由震荡、邻居震荡'],
    'NSR': ['是否测试NSR'],
    'GR': ['是否测试GR'],
    'reset': ['是否测试reset、refresh bgp'],
    '进程': ['是否测试bgp进程shutdown、isolate', '是否测试进程shutdown、restart'],
    '压力': ['压力测试'],
    '内存': ['内存泄露测试'],
    '倒换': ['主备倒换测试'],
    '插拔': ['板卡插拔测试'],
    '异常': ['异常测试'],
    'vpn': ['是否测试vpn组合测试'],
    '路由': ['是否覆盖各种路由类型'],
    '聚合': ['是否覆盖各种路由类型'],
    '收敛': ['是否测试路由收敛性能'],
    'bfd': ['是否测试bfd联动'],
    'MIB': ['MIB功能点覆盖'],
    'RBAC': ['RBAC'],
    'ISSU': ['ISSU测试'],
    '配置恢复': ['功能测试：文本配置恢复'],
    '配置回滚': ['功能测试：文本配置恢复'],
    '安全': ['是否测试bgp安全功能'],
    '认证': ['是否测试认证', '是否测试bgp安全功能'],
    '定时器': ['是否测试BGP定时器'],
    '维护信息': ['是否测试维护信息和debug信息'],
    'debug': ['是否测试维护信息和debug信息'],
    '协议一致性': ['是否测试协议一致性'],
    '错误报文': ['是否测试错误报文'],
}

# 检查每个测试点覆盖了哪些checklist项
test_coverage = {}
for case in test_cases:
    if not case or not str(case).strip():
        continue
    case_str = str(case).lower()
    covered = []
    for keyword, checklist_items in keywords_map.items():
        if keyword.lower() in case_str:
            covered.extend(checklist_items)
    test_coverage[case] = covered

print('\n测试点覆盖分析:')
for case, covered in test_coverage.items():
    if covered:
        print(f'\n测试点: {case}')
        print(f'  可能覆盖的Checklist项: {covered}')

# 找出未覆盖的checklist项
all_covered = set()
for covered in test_coverage.values():
    all_covered.update(covered)

for item in check_items:
    item_str = str(item)
    is_covered = False
    for covered_item in all_covered:
        if covered_item in item_str or any(kw in item_str.lower() for kw in covered_item.lower().split()):
            is_covered = True
            break
    if not is_covered:
        uncovered_items.append(item)

print('\n')
print('='*80)
print('可能遗漏的Checklist项（需要补充测试点）')
print('='*80)
print(f'未覆盖项数量: {len(uncovered_items)}')
for i, item in enumerate(uncovered_items):
    print(f'{i+1}. {item}')