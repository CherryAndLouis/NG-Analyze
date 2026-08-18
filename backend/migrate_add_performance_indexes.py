"""
性能优化索引迁移脚本
添加关键索引以提升查询性能

执行方式:
1. 直接运行: python migrate_add_performance_indexes.py
2. 或者在Flask应用上下文中执行

注意事项:
- 建议在低峰期执行，避免锁表影响业务
- 索引创建时间取决于数据量大小
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from datetime import datetime

# 索引定义
INDEXES = {
    'script_executions': [
        # 核心索引：优化窗口函数查询（script_id + executed_at DESC）
        {
            'name': 'idx_script_executions_script_executed',
            'sql': 'CREATE INDEX {name} ON script_executions(script_id, executed_at DESC)',
            'description': '优化ROW_NUMBER窗口函数查询'
        },
        # 状态过滤索引
        {
            'name': 'idx_script_executions_status',
            'sql': 'CREATE INDEX {name} ON script_executions(status)',
            'description': '优化状态过滤查询'
        },
        # 任务ID索引
        {
            'name': 'idx_script_executions_task_id',
            'sql': 'CREATE INDEX {name} ON script_executions(task_id)',
            'description': '优化任务ID查询'
        },
    ],
    'test_scripts': [
        # 版本+状态复合索引
        {
            'name': 'idx_test_scripts_version_status',
            'sql': 'CREATE INDEX {name} ON test_scripts(version, svn_status)',
            'description': '优化版本和状态组合查询'
        },
        # 状态索引
        {
            'name': 'idx_test_scripts_status',
            'sql': 'CREATE INDEX {name} ON test_scripts(status)',
            'description': '优化状态过滤查询'
        },
        # 脚本名索引
        {
            'name': 'idx_test_scripts_name',
            'sql': 'CREATE INDEX {name} ON test_scripts(script_name)',
            'description': '优化脚本名查询和匹配'
        },
        # 团队名索引
        {
            'name': 'idx_test_scripts_team',
            'sql': 'CREATE INDEX {name} ON test_scripts(team_name)',
            'description': '优化团队分组查询'
        },
        # 最后运行时间索引
        {
            'name': 'idx_test_scripts_last_run',
            'sql': 'CREATE INDEX {name} ON test_scripts(last_run DESC)',
            'description': '优化排序查询'
        },
    ],
    'ng_analyses': [
        # 脚本ID+版本复合索引
        {
            'name': 'idx_ng_analyses_script_version',
            'sql': 'CREATE INDEX {name} ON ng_analyses(script_id, version)',
            'description': '优化脚本分析查询'
        },
        # 分析责任人索引
        {
            'name': 'idx_ng_analyses_assignee',
            'sql': 'CREATE INDEX {name} ON ng_analyses(assignee)',
            'description': '优化责任人过滤查询'
        },
    ],
    'ng_fixed': [
        # 脚本ID索引
        {
            'name': 'idx_ng_fixed_script_id',
            'sql': 'CREATE INDEX {name} ON ng_fixed(script_id)',
            'description': '优化脚本关联查询'
        },
        # 修复时间索引
        {
            'name': 'idx_ng_fixed_fixed_at',
            'sql': 'CREATE INDEX {name} ON ng_fixed(fixed_at DESC)',
            'description': '优化排序查询'
        },
        # Gerrit状态索引
        {
            'name': 'idx_ng_fixed_gerrit_status',
            'sql': 'CREATE INDEX {name} ON ng_fixed(gerrit_status)',
            'description': '优化Gerrit状态过滤'
        },
    ],
    'script_executions_history': [
        # 历史表同样需要索引
        {
            'name': 'idx_seh_script_executed',
            'sql': 'CREATE INDEX {name} ON script_executions_history(script_id, executed_at DESC)',
            'description': '优化历史表查询'
        },
    ],
    'ai_analysis_results': [
        # AI分析结果索引
        {
            'name': 'idx_ai_results_script_status',
            'sql': 'CREATE INDEX {name} ON ai_analysis_results(script_id, status)',
            'description': '优化AI分析结果查询'
        },
    ],
    'script_assignments': [
        # 任务指派索引
        {
            'name': 'idx_assignments_script_status',
            'sql': 'CREATE INDEX {name} ON script_assignments(script_id, status)',
            'description': '优化指派任务查询'
        },
        {
            'name': 'idx_assignments_assignee',
            'sql': 'CREATE INDEX {name} ON script_assignments(assignee)',
            'description': '优化按责任人查询'
        },
    ],
}


def check_index_exists(db, table_name, index_name):
    """检查索引是否已存在"""
    sql = text("""
        SELECT COUNT(*) as cnt
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = :table_name
          AND index_name = :index_name
    """)
    result = db.session.execute(sql, {'table_name': table_name, 'index_name': index_name}).first()
    return result.cnt > 0


def create_indexes():
    """创建所有索引"""
    from app import app, db
    
    with app.app_context():
        print("=" * 80)
        print("性能优化索引迁移")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        total_created = 0
        total_skipped = 0
        total_failed = 0
        
        for table_name, indexes in INDEXES.items():
            print(f"\n处理表: {table_name}")
            print("-" * 40)
            
            for idx_info in indexes:
                idx_name = idx_info['name']
                idx_sql = idx_info['sql'].format(name=idx_name)
                description = idx_info['description']
                
                # 检查索引是否已存在
                if check_index_exists(db, table_name, idx_name):
                    print(f"  [跳过] {idx_name} - 已存在 ({description})")
                    total_skipped += 1
                    continue
                
                # 创建索引
                try:
                    print(f"  [创建] {idx_name} - {description}")
                    start_time = datetime.now()
                    db.session.execute(text(idx_sql))
                    db.session.commit()
                    elapsed = (datetime.now() - start_time).total_seconds()
                    print(f"        完成，耗时: {elapsed:.2f}秒")
                    total_created += 1
                except Exception as e:
                    print(f"        [失败] {str(e)}")
                    db.session.rollback()
                    total_failed += 1
        
        # 显示统计信息
        print("\n" + "=" * 80)
        print("迁移完成")
        print("=" * 80)
        print(f"创建成功: {total_created}")
        print(f"跳过(已存在): {total_skipped}")
        print(f"创建失败: {total_failed}")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return total_created, total_skipped, total_failed


def show_index_status():
    """显示所有表的索引状态"""
    from app import app, db
    
    with app.app_context():
        print("\n" + "=" * 80)
        print("当前索引状态")
        print("=" * 80)
        
        for table_name in INDEXES.keys():
            print(f"\n表: {table_name}")
            sql = text("""
                SELECT INDEX_NAME, COLUMN_NAME, SEQ_IN_INDEX
                FROM information_schema.statistics
                WHERE table_schema = DATABASE()
                  AND table_name = :table_name
                ORDER BY INDEX_NAME, SEQ_IN_INDEX
            """)
            results = db.session.execute(sql, {'table_name': table_name}).all()
            
            current_index = None
            columns = []
            for row in results:
                # 使用位置索引访问，避免列名大小写问题
                idx_name = row[0]  # INDEX_NAME
                col_name = row[1]  # COLUMN_NAME
                if idx_name != current_index:
                    if current_index and columns:
                        print(f"  {current_index}: ({', '.join(columns)})")
                    current_index = idx_name
                    columns = [col_name]
                else:
                    columns.append(col_name)
            
            if current_index and columns:
                print(f"  {current_index}: ({', '.join(columns)})")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='性能优化索引迁移脚本')
    parser.add_argument('--status', action='store_true', help='只显示索引状态，不创建索引')
    args = parser.parse_args()
    
    if args.status:
        show_index_status()
    else:
        create_indexes()
        print("\n")
        show_index_status()