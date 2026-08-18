import pandas as pd
import warnings
warnings.filterwarnings('ignore')

output = []

# 读取文件1 - 测试点 (.xls格式)
output.append('='*80)
output.append('文件1 - 测试点 (1.xls)')
output.append('='*80)
try:
    df1 = pd.read_excel('1.xls', engine='xlrd')
    output.append(f'列名: {list(df1.columns)}')
    output.append(f'行数: {len(df1)}')
    output.append('\n所有数据:')
    output.append(df1.to_string())
except Exception as e:
    output.append(f'读取文件1出错: {e}')

output.append('\n\n')
output.append('='*80)
output.append('文件2 - 测试点 (2.xlsx)')
output.append('='*80)
try:
    df2 = pd.read_excel('2.xlsx')
    output.append(f'列名: {list(df2.columns)}')
    output.append(f'行数: {len(df2)}')
    output.append('\n所有数据:')
    output.append(df2.to_string())
except Exception as e:
    output.append(f'读取文件2出错: {e}')

output.append('\n\n')
output.append('='*80)
output.append('文件3 - Checklist (3.xls)')
output.append('='*80)
try:
    df3 = pd.read_excel('3.xls', engine='xlrd')
    output.append(f'列名: {list(df3.columns)}')
    output.append(f'行数: {len(df3)}')
    output.append('\n所有数据:')
    output.append(df3.to_string())
except Exception as e:
    output.append(f'读取文件3出错: {e}')

output.append('\n\n')
output.append('='*80)
output.append('文件4 - Checklist (4.xlsx)')
output.append('='*80)
try:
    df4 = pd.read_excel('4.xlsx')
    output.append(f'列名: {list(df4.columns)}')
    output.append(f'行数: {len(df4)}')
    output.append('\n所有数据:')
    output.append(df4.to_string())
except Exception as e:
    output.append(f'读取文件4出错: {e}')

# 保存到文件
with open('checklist_content.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print('结果已保存到 checklist_content.txt')