"""从脚本看板.xlsx导入数据到ng_analyses和ng_fixed表"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from models import db, TestScript, NGAnalysis, NGFixed, NGAnalysisCategory
from config import Config
from datetime import datetime
import pandas as pd
import re

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# 原因分类映射
CATEGORY_MAPPING = {
    '脚本问题': '脚本代码问题',
    '环境问题': '环境问题',
    '用例问题': '用例设计问题',
    '被测功能问题': '被测功能问题',
    '数据问题': '数据问题',
    '依赖问题': '依赖问题',
    '超时问题': '超时问题',
    'BUG问题': 'BUG问题',
    '其他': '其他'
}

# 修复类型映射
FIX_TYPE_MAPPING = {
    '是': 'script_fix',
    '引入问题': 'bug_fix',
    '框架问题': 'env_fix',
    '版本问题': 'env_fix',
    '否': 'script_fix'
}


def extract_bug_ticket(text):
    """从文本中提取问题单号"""
    if not text or pd.isna(text):
        return None
    text = str(text)
    # 匹配12-14位数字（问题单号格式）
    match = re.search(r'(\d{12,14})', text)
    if match:
        return match.group(1)
    return None


def get_category_id(category_name):
    """获取分类ID"""
    if not category_name:
        return None
    mapped_name = CATEGORY_MAPPING.get(category_name, category_name)
    category = NGAnalysisCategory.query.filter_by(name=mapped_name, is_active=True).first()
    if category:
        return category.id, category.name
    # 默认返回"其他"
    other = NGAnalysisCategory.query.filter_by(name='其他', is_active=True).first()
    if other:
        return other.id, other.name
    return None, category_name


def import_data():
    with app.app_context():
        print('='*70)
        print('脚本看板数据导入')
        print('='*70)
        
        # 读取Excel
        excel_path = 'c:/Users/l18630/Desktop/lxy/Python/qoder/log/脚本看板.xlsx'
        print(f'\n读取文件: {excel_path}')
        df = pd.read_excel(excel_path, sheet_name='需导入数据')
        print(f'总行数: {len(df)}')
        
        # 统计
        stats = {
            'total': len(df),
            'script_not_found': 0,
            'analysis_created': 0,
            'analysis_updated': 0,
            'fixed_created': 0,
            'bug_tickets': 0
        }
        
        # 获取所有脚本名称映射
        scripts = TestScript.query.filter_by(version='V9').all()
        script_map = {s.script_name: s for s in scripts}
        print(f'数据库中V9脚本数量: {len(script_map)}')
        
        # 开始处理
        print('\n开始处理数据...')
        
        for idx, row in df.iterrows():
            script_name = row.get('脚本名称', '')
            if not script_name or pd.isna(script_name):
                continue
            
            # 清理脚本名称（可能有多余空格）
            script_name = script_name.strip()
            
            # 查找脚本
            script = script_map.get(script_name)
            if not script:
                # 尝试模糊匹配
                script = TestScript.query.filter(
                    TestScript.script_name.like(f'%{script_name}%'),
                    TestScript.version == 'V9'
                ).first()
            
            if not script:
                stats['script_not_found'] += 1
                print(f'  未找到脚本: {script_name}')
                continue
            
            # 获取分类
            category_input = row.get('原因分类', '')
            category_id, category_name = get_category_id(category_input)
            
            # 准备分析数据
            analysis_data = {
                'script_id': script.id,
                'version': 'V9',
                'category_id': category_id,
                'category_name': category_name,
                'analysis_reason': str(row.get('详细原因说明', '')) if pd.notna(row.get('详细原因说明')) else '',
                'suggestion': str(row.get('修改建议', '')) if pd.notna(row.get('修改建议')) else '',
                'team_name': str(row.get('责任小组', '')) if pd.notna(row.get('责任小组')) else '',
                'assignee': str(row.get('责任人', '')) if pd.notna(row.get('责任人')) else '',
                'analyst': str(row.get('分析人', '')) if pd.notna(row.get('分析人')) else '',
                'status': 'analyzed'
            }
            
            # 检查是否已存在分析记录
            existing_analysis = NGAnalysis.query.filter_by(
                script_id=script.id, 
                version='V9'
            ).first()
            
            if existing_analysis:
                # 更新
                for key, value in analysis_data.items():
                    if key not in ['script_id', 'version']:
                        setattr(existing_analysis, key, value)
                existing_analysis.updated_at = datetime.now()
                analysis = existing_analysis
                stats['analysis_updated'] += 1
            else:
                # 新建
                analysis = NGAnalysis(**analysis_data)
                db.session.add(analysis)
                db.session.flush()  # 获取ID
                stats['analysis_created'] += 1
            
            # 判断是否需要创建修复记录
            gerrit_url = row.get('评审电子流', '')
            fix_status = row.get('是否已合入主线', '')
            
            # 提取问题单号
            bug_ticket = None
            determine_status = str(row.get('确定情况（分析结果不对，请加否关键字）', ''))
            
            # 检查是否是BUG问题
            is_bug_issue = fix_status == '引入问题' or '引入问题' in determine_status
            if is_bug_issue:
                bug_ticket = extract_bug_ticket(determine_status)
                if bug_ticket:
                    stats['bug_tickets'] += 1
            
            # 有评审链接 或 是BUG问题 都创建修复记录
            has_gerrit = pd.notna(gerrit_url) and gerrit_url
            if has_gerrit or is_bug_issue:
                # 确定修复类型
                if is_bug_issue:
                    fix_type = 'bug_fix'
                else:
                    fix_type = FIX_TYPE_MAPPING.get(fix_status, 'script_fix')
                
                fix_data = {
                    'script_id': script.id,
                    'ng_analysis_id': analysis.id if analysis else None,
                    'version': 'V9',
                    'fix_description': str(row.get('详细原因说明', '')) if pd.notna(row.get('详细原因说明')) else '',
                    'fix_type': fix_type,
                    'bug_ticket': bug_ticket,
                    'team_name': str(row.get('责任小组', '')) if pd.notna(row.get('责任小组')) else '',
                    'fixer': str(row.get('修改人', '')) if pd.notna(row.get('修改人')) else '',
                    'gerrit_url': str(gerrit_url) if pd.notna(gerrit_url) else None,
                    'gerrit_change_id': str(int(row.get('评审ID', 0))) if pd.notna(row.get('评审ID')) else None,
                    'is_verified': fix_status == '是',
                    'gerrit_status': 'merged' if fix_status == '是' else 'pending'
                }
                
                # 检查是否已存在修复记录
                existing_fix = NGFixed.query.filter_by(
                    script_id=script.id,
                    version='V9'
                ).first()
                
                if existing_fix:
                    for key, value in fix_data.items():
                        if key not in ['script_id', 'version']:
                            setattr(existing_fix, key, value)
                    existing_fix.updated_at = datetime.now()
                else:
                    fix_record = NGFixed(**fix_data)
                    db.session.add(fix_record)
                    stats['fixed_created'] += 1
            
            # 每100行提交一次
            if (idx + 1) % 100 == 0:
                db.session.commit()
                print(f'  处理进度: {idx + 1}/{len(df)}')
        
        # 最终提交
        db.session.commit()
        
        # 打印统计
        print(f'\n{"="*70}')
        print('导入完成统计')
        print(f'{"="*70}')
        print(f'总行数: {stats["total"]}')
        print(f'未找到脚本: {stats["script_not_found"]}')
        print(f'分析记录新建: {stats["analysis_created"]}')
        print(f'分析记录更新: {stats["analysis_updated"]}')
        print(f'修复记录新建: {stats["fixed_created"]}')
        print(f'BUG问题单号提取: {stats["bug_tickets"]}')
        print('='*70)


if __name__ == '__main__':
    import_data()
    print('\n导入完成!')
