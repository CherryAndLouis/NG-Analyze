import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# 读取文件2 - 测试点
df2 = pd.read_excel('2.xlsx')
test_cases = df2['测试用例名称'].dropna().tolist()

# 读取测试步骤描述
test_descs = df2['测试步骤描述'].dropna().tolist()

print('='*80)
print('BGP项目测试点详细分析')
print('='*80)
print(f'测试用例总数: {len(test_cases)}')

# 合并测试点名称和描述
all_test_content = []
for i in range(len(df2)):
    name = df2.iloc[i]['测试用例名称'] if pd.notna(df2.iloc[i]['测试用例名称']) else ''
    desc = df2.iloc[i]['测试步骤描述'] if pd.notna(df2.iloc[i]['测试步骤描述']) else ''
    if name or desc:
        all_test_content.append(str(name) + ' ' + str(desc))

# 分析已覆盖的测试内容
covered_keywords = set()
for content in all_test_content:
    content = str(content).lower()
    # 命令行相关
    if '命令' in content or 'buildrun' in content or 'commit' in content:
        covered_keywords.add('命令行功能测试')
        covered_keywords.add('buildrun功能测试')
        covered_keywords.add('Commit功能测试')
    if '配置恢复' in content or '二进制' in content or '文本' in content:
        covered_keywords.add('配置恢复测试')
    if '回滚' in content:
        covered_keywords.add('配置回滚测试')
    if 'rbac' in content:
        covered_keywords.add('RBAC权限测试')
    if '缺省' in content or 'default' in content or 'undo' in content:
        covered_keywords.add('缺省值测试')
    if '边界值' in content or '特殊字符' in content:
        covered_keywords.add('边界值测试')
    # netconf相关
    if 'netconf' in content or 'yang' in content:
        covered_keywords.add('netconf功能点测试')
    if 'grpc' in content:
        covered_keywords.add('Grpc功能点覆盖')
    if 'restful' in content:
        covered_keywords.add('restful测试')
    # BGP相关
    if '反射' in content or 'reflect' in content:
        covered_keywords.add('反射组合测试')
    if '邻居' in content:
        covered_keywords.add('邻居测试')
    if '路由' in content:
        covered_keywords.add('路由测试')
    if 'vpn' in content:
        covered_keywords.add('VPN组合测试')
    if 'nsr' in content:
        covered_keywords.add('NSR测试')
    if 'gr' in content or '优雅重启' in content:
        covered_keywords.add('GR测试')
    if 'reset' in content:
        covered_keywords.add('reset bgp测试')
    if 'refresh' in content:
        covered_keywords.add('refresh bgp测试')
    if '进程' in content:
        covered_keywords.add('进程测试')
    if '压力' in content or '大规格' in content or '反复' in content:
        covered_keywords.add('压力测试')
    if '内存' in content or '泄漏' in content:
        covered_keywords.add('内存泄露测试')
    if '倒换' in content:
        covered_keywords.add('主备倒换测试')
    if '插拔' in content:
        covered_keywords.add('板卡插拔测试')
    if '异常' in content:
        covered_keywords.add('异常测试')
    if ' bfd' in content:
        covered_keywords.add('BFD联动测试')
    if '安全' in content or '认证' in content or 'md5' in content:
        covered_keywords.add('安全功能测试')
    if '收敛' in content:
        covered_keywords.add('路由收敛性能测试')
    if '定时器' in content:
        covered_keywords.add('BGP定时器测试')
    if '维护信息' in content or 'debug' in content:
        covered_keywords.add('维护信息debug测试')
    if '协议一致性' in content:
        covered_keywords.add('协议一致性测试')
    if '错误报文' in content:
        covered_keywords.add('错误报文测试')
    if '操作日志' in content:
        covered_keywords.add('操作日志测试')
    if 'mib' in content:
        covered_keywords.add('MIB功能点覆盖')
    if 'web' in content:
        covered_keywords.add('web测试')
    if 'issu' in content or '升级' in content or '降级' in content:
        covered_keywords.add('ISSU测试')

print(f'\n已覆盖的关键词: {covered_keywords}')

# BGP项目相关检查项（从文件4筛选）
bgp_related_checklist = [
    # 公有检查项 - 基础功能
    '命令行功能测试：需求实现的基本命令下发、配置保存、bulidrun等功能',
    '功能测试：文本配置恢复、二进制配置恢复、配置回滚测试',
    'RBAC：新增命令需要测试RBAC权限',
    '缺省值：关注缺省情况是否一致，undo配置后是否恢复缺省',
    '板卡插拔测试',
    '主备倒换测试',
    'ISSU测试',
    '内存泄露测试',
    '压力测试',
    'Commit功能测试',
    'buildrun功能测试',
    '操作日志测试',
    'netconf功能点测试',
    'Grpc功能点覆盖',
    
    # BGP特有检查项
    '是否测试BGP多实例',
    '是否测试bgp删除、地址族删除、邻居删除和恢复',
    '是否测试vpn组合测试',
    '是否测试路由震荡、邻居震荡',
    '是否和路由优选组合测试',
    '是否和路由属性变化、离散路由组合测试',
    '是否和add-path组合测试',
    '是否测试支持的各个地址族功能',
    '是否覆盖典型组网测试',
    '是否和反射组合测试',
    '是否覆盖各种路由类型',
    '是否和等价、等价条件变化、frr组合测试',
    '是否和dampening组合测试',
    '是否测试路由生成、删除、发布、接收、插入',
    '是否测试各种邻居类型',
    '是否测试BGP定时器',
    '是否测试维护信息和debug信息',
    '是否测试NSR',
    '是否测试GR',
    '是否测试路由重生成',
    '是否测试reset、refresh bgp',
    '是否测试bgp进程shutdown、isolate',
    '是否和相关模块组合测试',
    '是否和路由迭代组合测试',
    '是否和各种能力组合测试',
    '是否测试bgp安全功能',
    '是否测试bfd联动',
    '是否测试路由收敛性能',
    '是否测试错误报文',
    '是否测试协议一致性',
]

print('\n')
print('='*80)
print('BGP项目相关Checklist项')
print('='*80)

# 检查已覆盖和未覆盖的项目相关检查项
need_supplement = []
already_covered = []

for item in bgp_related_checklist:
    item_lower = item.lower()
    is_covered = False
    
    # 检查是否已覆盖
    for kw in covered_keywords:
        if kw.lower() in item_lower:
            is_covered = True
            already_covered.append(item)
            break
    
    if not is_covered:
        # 检查测试内容中是否有相关描述
        for content in all_test_content:
            content = str(content).lower()
            # 更详细的匹配
            if any(kw in item_lower for kw in ['命令行', 'buildrun', 'commit']) and ('命令' in content or 'buildrun' in content):
                is_covered = True
                break
            if 'rbac' in item_lower and 'rbac' in content:
                is_covered = True
                break
            if '缺省' in item_lower and ('缺省' in content or 'default' in content):
                is_covered = True
                break
            if '插拔' in item_lower and '插拔' in content:
                is_covered = True
                break
            if '倒换' in item_lower and '倒换' in content:
                is_covered = True
                break
            if 'issu' in item_lower and 'issu' in content:
                is_covered = True
                break
            if '日志' in item_lower and '日志' in content:
                is_covered = True
                break
            if '反射' in item_lower and ('反射' in content or 'reflect' in content):
                is_covered = True
                break
            if '定时器' in item_lower and '定时器' in content:
                is_covered = True
                break
            if '维护' in item_lower or 'debug' in item_lower:
                if '维护' in content or 'debug' in content:
                    is_covered = True
                    break
            if '安全' in item_lower or '认证' in item_lower:
                if '安全' in content or '认证' in content or 'md5' in content:
                    is_covered = True
                    break
            if '收敛' in item_lower and '收敛' in content:
                is_covered = True
                break
            if '协议一致性' in item_lower and '协议一致性' in content:
                is_covered = True
                break
            if '错误报文' in item_lower and '错误报文' in content:
                is_covered = True
                break
    
    if not is_covered:
        need_supplement.append(item)

print('\n已覆盖的检查项:')
for i, item in enumerate(already_covered):
    print(f'{i+1}. {item}')

print('\n')
print('='*80)
print('需要补充的测试点（依据Checklist）')
print('='*80)
print(f'需补充项数量: {len(need_supplement)}')

for i, item in enumerate(need_supplement):
    print(f'{i+1}. {item}')
    
# 分析补充测试点的依据
print('\n')
print('='*80)
print('补充测试点建议')
print('='*80)

supplement_suggestions = {
    'ISSU测试': '当前测试点缺少ISSU升级降级测试，这是公有检查项中必须覆盖的测试项',
    '操作日志测试': '当前测试点未涉及操作日志测试，需要验证所有配置操作是否支持操作日志',
    'RBAC权限测试': '测试点描述中提到需要测试RBAC，但未找到具体测试用例',
    'MIB功能点覆盖': '当前测试点未涉及MIB功能测试',
    '是否测试BGP定时器': '当前测试点未涉及BGP定时器测试（如keepalive、holdtime等）',
    '是否测试维护信息和debug信息': '当前测试点未涉及维护信息和debug信息测试',
    '是否测试bgp安全功能': '当前测试点未涉及BGP安全功能测试（md5认证、GTSM、keychain等）',
    '是否测试路由收敛性能': '当前测试点提到bgp converge log enable，但未涉及实际路由收敛性能测试',
    '是否测试协议一致性': '当前测试点未涉及协议一致性测试',
    '是否测试错误报文': '当前测试点未涉及错误报文测试',
    '是否和dampening组合测试': '当前测试点未涉及BGP dampening功能组合测试',
    '是否和等价、等价条件变化、frr组合测试': '当前测试点未涉及等价路由、FRR组合测试',
    '是否和路由优选组合测试': '当前测试点未涉及路由优选组合测试',
    '是否和路由属性变化、离散路由组合测试': '当前测试点未涉及路由属性变化组合测试',
    '是否和add-path组合测试': '当前测试点未涉及add-path组合测试',
    '是否和路由迭代组合测试': '当前测试点提到vpn下一跳迭代变化，但未涉及完整路由迭代组合测试',
}

for item, reason in supplement_suggestions.items():
    print(f'\n建议补充测试点: {item}')
    print(f'依据: {reason}')