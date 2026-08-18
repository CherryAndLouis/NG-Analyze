import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# 读取文件1 - 测试点
print('='*80)
print('文件1 - 测试点 (1.xls)')
print('='*80)
try:
    df1 = pd.read_excel('1.xls')
    print(f'列名: {list(df1.columns)}')
    print(f'行数: {len(df1)}')
    # 提取关键列
    key_cols = ['用例编号', '用例名称', '测试内容', '测试类型', '优先级', '负责人']
    for col in key_cols:
        if col in df1.columns:
            print(f'\n{col}列的前20个值:')
            for i, val in enumerate(df1[col].head(20)):
                if pd.notna(val):
                    print(f'  {i}: {val}')
except Exception as e:
    print(f'读取文件1出错: {e}')

print('\n')
print('='*80)
print('文件2 - 测试点 (2.xlsx)')
print('='*80)
try:
    df2 = pd.read_excel('2.xlsx')
    print(f'列名: {list(df2.columns)}')
    print(f'行数: {len(df2)}')
    print('\n所有数据:')
    print(df2.to_string())
except Exception as e:
    print(f'读取文件2出错: {e}')

print('\n')
print('='*80)
print('文件3 - Checklist (3.xls)')
print('='*80)
try:
    df3 = pd.read_excel('3.xls')
    print(f'列名: {list(df3.columns)}')
    print(f'行数: {len(df3)}')
    print('\n所有数据:')
    print(df3.to_string())
except Exception as e:
    print(f'读取文件3出错: {e}')

print('\n')
print('='*80)
print('文件4 - Checklist (4.xlsx)')
print('='*80)
try:
    df4 = pd.read_excel('4.xlsx')
    print(f'列名: {list(df4.columns)}')
    print(f'行数: {len(df4)}')
    # 提取检查项列表
    check_items = []
    for i, row in df4.iterrows():
        item = row.iloc[0] if pd.notna(row.iloc[0]) else None
        if item and '检查项' not in str(item) and 'NaN' not in str(item):
            check_items.append(item)
    print('\n检查项列表:')
    for idx, item in enumerate(check_items):
        print(f'{idx+1}. {item}')
except Exception as e:
    print(f'读取文件4出错: {e}')