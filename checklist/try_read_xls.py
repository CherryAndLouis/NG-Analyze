import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# 尝试不同引擎读取文件1
print('尝试读取文件1 (1.xls)')
try:
    # 使用xlrd引擎
    df1 = pd.read_excel('1.xls', engine='xlrd')
    print(f'成功读取，列名: {list(df1.columns)[:10]}')
    print(f'行数: {len(df1)}')
    # 保存关键内容
    df1.to_csv('file1_content.csv', index=False, encoding='utf-8-sig')
    print('已保存到 file1_content.csv')
except Exception as e1:
    print(f'xlrd引擎失败: {e1}')
    try:
        # 使用openpyxl
        df1 = pd.read_excel('1.xls', engine='openpyxl')
        print(f'openpyxl成功读取')
        df1.to_csv('file1_content.csv', index=False, encoding='utf-8-sig')
    except Exception as e2:
        print(f'openpyxl引擎失败: {e2}')

# 尝试读取文件3
print('\n尝试读取文件3 (3.xls)')
try:
    df3 = pd.read_excel('3.xls', engine='xlrd')
    print(f'成功读取，列名: {list(df3.columns)[:10]}')
    print(f'行数: {len(df3)}')
    df3.to_csv('file3_content.csv', index=False, encoding='utf-8-sig')
    print('已保存到 file3_content.csv')
except Exception as e1:
    print(f'xlrd引擎失败: {e1}')
    try:
        df3 = pd.read_excel('3.xls', engine='openpyxl')
        print(f'openpyxl成功读取')
        df3.to_csv('file3_content.csv', index=False, encoding='utf-8-sig')
    except Exception as e2:
        print(f'openpyxl引擎失败: {e2}')