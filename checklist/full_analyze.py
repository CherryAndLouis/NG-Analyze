import pandas as pd
import warnings
warnings.filterwarnings('ignore')

output_file = 'analysis_result.txt'

with open(output_file, 'w', encoding='utf-8') as f:
    # 读取文件1 - 测试点
    f.write('='*80 + '\n')
    f.write('文件1 - 测试点 (1.xls)\n')
    f.write('='*80 + '\n')
    try:
        df1 = pd.read_excel('1.xls')
        f.write(f'列名: {list(df1.columns)}\n')
        f.write(f'行数: {len(df1)}\n')
        
        # 提取关键测试点
        # 尝试找到有用的列名
        cols = list(df1.columns)
        f.write(f'\n实际列名: {cols[:20]}...\n')
        
        # 提取测试用例相关信息
        test_cases = []
        for i, row in df1.iterrows():
            # 尝试提取测试用例编号和名称
            case_info = {}
            for col in cols:
                val = row[col]
                if pd.notna(val) and str(val).strip():
                    case_info[col] = str(val).strip()[:200]  # 截取前200字符
            if case_info:
                test_cases.append(case_info)
        
        f.write(f'\n提取的测试点数量: {len(test_cases)}\n')
        f.write('\n测试点列表:\n')
        for idx, case in enumerate(test_cases[:100]):  # 只显示前100个
            f.write(f'\n--- 测试点 {idx+1} ---\n')
            for key, val in case.items():
                f.write(f'{key}: {val}\n')
                
        # 添加统计
        f.write('\n\n=== 文件1所有测试点统计 ===\n')
        for idx, case in enumerate(test_cases):
            f.write(f'{idx+1}. ')
            # 尝试找到测试用例名称或内容
            name_col = None
            for col in cols:
                if '名称' in str(col) or '用例' in str(col) or '测试' in str(col):
                    name_col = col
                    break
            if name_col and name_col in case:
                f.write(case[name_col])
            else:
                f.write(str(list(case.values())[0])[:50])
            f.write('\n')
            
    except Exception as e:
        f.write(f'读取文件1出错: {e}\n')
        import traceback
        f.write(traceback.format_exc())

    f.write('\n\n')
    f.write('='*80 + '\n')
    f.write('文件2 - 测试点 (2.xlsx)\n')
    f.write('='*80 + '\n')
    try:
        df2 = pd.read_excel('2.xlsx')
        f.write(f'列名: {list(df2.columns)}\n')
        f.write(f'行数: {len(df2)}\n')
        f.write('\n所有数据:\n')
        f.write(df2.to_string())
    except Exception as e:
        f.write(f'读取文件2出错: {e}\n')

    f.write('\n\n')
    f.write('='*80 + '\n')
    f.write('文件3 - Checklist (3.xls)\n')
    f.write('='*80 + '\n')
    try:
        df3 = pd.read_excel('3.xls')
        f.write(f'列名: {list(df3.columns)}\n')
        f.write(f'行数: {len(df3)}\n')
        f.write('\n所有数据:\n')
        f.write(df3.to_string())
    except Exception as e:
        f.write(f'读取文件3出错: {e}\n')

    f.write('\n\n')
    f.write('='*80 + '\n')
    f.write('文件4 - Checklist (4.xlsx)\n')
    f.write('='*80 + '\n')
    try:
        df4 = pd.read_excel('4.xlsx')
        f.write(f'列名: {list(df4.columns)}\n')
        f.write(f'行数: {len(df4)}\n')
        
        # 提取检查项列表
        check_items = []
        for i, row in df4.iterrows():
            item = row.iloc[0] if pd.notna(row.iloc[0]) else None
            if item and '检查项' not in str(item):
                check_items.append(str(item))
        
        f.write('\n检查项列表:\n')
        for idx, item in enumerate(check_items):
            f.write(f'{idx+1}. {item}\n')
    except Exception as e:
        f.write(f'读取文件4出错: {e}\n')

print(f'分析结果已保存到 {output_file}')