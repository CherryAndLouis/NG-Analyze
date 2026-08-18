"""从ITC API同步脚本执行结果到数据库 - 优化版本"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import TestScript, ScriptExecution, ITCTask
from failure_categories import classify_failure
from timezone_utils import get_china_now, timestamp_to_china_time
from collections import defaultdict
from datetime import datetime
import requests
import base64
import time
import logging

# 导入智能分析模块
try:
    from smart_batch_analyzer import analyze_log_content, LogParser, RuleBasedAnalyzer
    SMART_ANALYZER_AVAILABLE = True
except ImportError:
    SMART_ANALYZER_AVAILABLE = False

# 配置日志 - 使用统一日志模块
from log_config import setup_sync_logger
logger = setup_sync_logger()

# 死锁重试配置
DEADLOCK_MAX_RETRIES = 3
DEADLOCK_RETRY_DELAY = 0.5  # 秒

# 导入ITC API
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from itcApi import itcTaskOperation
from itc_query import ITCQuery

# 初始化ITC API
itc_api = itcTaskOperation()
itc_query = ITCQuery()

def get_error_log_from_itc(script_data, script_name):
    """
    从ITC获取错误日志用于失败原因分类
    
    Args:
        script_data: ITC返回的脚本数据字典
        script_name: 脚本名称（用于判断是TCL还是Python）
        
    Returns:
        str: 错误日志内容，如果获取失败返回None
    """
    try:
        is_tcl = script_name.endswith('.tcl')
        
        if is_tcl and script_data.get('logFile'):
            # TCL脚本：从logFile获取XML日志
            log_url = script_data['logFile']
            if not log_url.startswith('http'):
                log_url = f'http://{log_url}'
            
            response = requests.get(log_url, timeout=5)
            if response.status_code == 200:
                try:
                    return response.content.decode('utf-8')
                except UnicodeDecodeError:
                    return response.content.decode('gbk', errors='ignore')
        
        elif not is_tcl and script_data.get('featureName') and script_data.get('id'):
            # Python脚本：调用ITC日志API
            # 注意：这里需要task_id，但在sync时我们有task_id
            # 为了避免过多的API调用，我们在这里先不获取Python日志
            # 只在需要时（AI分析时）才获取
            pass
        
    except Exception as e:
        print(f"  警告: 获取日志失败: {e}")
    
    return None

def cleanup_old_executions_batch(script_ids, keep_count=10):
    """
    【性能优化】批量清理多个脚本的旧执行记录
    
    使用单条SQL删除，避免逐条删除的性能问题
    
    Args:
        script_ids: 脚本ID列表
        keep_count: 每个脚本保留记录数
    """
    if not script_ids:
        return
    
    try:
        from sqlalchemy import text
        
        # 使用单条SQL删除：保留每个脚本最近的N条记录，删除其余的
        # 使用ROW_NUMBER窗口函数识别要删除的记录
        delete_sql = text(f"""
            DELETE FROM script_executions 
            WHERE id IN (
                SELECT id FROM (
                    SELECT id, 
                           ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                    FROM script_executions
                    WHERE script_id IN ({','.join(map(str, script_ids))})
                ) ranked
                WHERE rn > {keep_count}
            )
        """)
        
        result = db.session.execute(delete_sql)
        deleted_count = result.rowcount
        db.session.commit()
        
        if deleted_count > 0:
            logger.debug(f"批量清理了 {deleted_count} 条旧执行记录")
            
    except Exception as e:
        logger.warning(f"批量清理旧记录失败: {e}")
        db.session.rollback()


def cleanup_old_executions(script_id, keep_count=10):
    """
    清理脚本的旧执行记录，只保留最近N条
    
    注意：此函数已废弃，建议使用 cleanup_old_executions_batch 进行批量清理
    
    Args:
        script_id: 脚本ID
        keep_count: 保留记录数
    """
    try:
        from sqlalchemy import text
        
        # 使用单条SQL删除，性能更优
        delete_sql = text(f"""
            DELETE FROM script_executions 
            WHERE script_id = :script_id 
            AND id NOT IN (
                SELECT id FROM (
                    SELECT id
                    FROM script_executions
                    WHERE script_id = :script_id
                    ORDER BY executed_at DESC
                    LIMIT :keep_count
                ) recent
            )
        """)
        
        result = db.session.execute(delete_sql, {'script_id': script_id, 'keep_count': keep_count})
        deleted_count = result.rowcount
        
        if deleted_count > 0:
            logger.debug(f"清理了 {deleted_count} 条旧执行记录")
            
    except Exception as e:
        logger.warning(f"清理旧记录失败: {e}")

def sync_all_results(version='V9', task_patterns=None, recent_count=10, keep_task_count=100, keep_execution_count=20, skip_log_fetch=True):
    """
    高效同步：先获取ITC任务列表，再批量更新数据库
    
    Args:
        version: 版本号
        task_patterns: ITC任务名称模式列表
        recent_count: 同步最近N次任务（从ITC获取）
        keep_task_count: ITCTask表保留的记录数
        keep_execution_count: 每个脚本保留的执行记录数（script_executions表）
        skip_log_fetch: 是否跳过日志获取（默认True，同步时不获取日志以提升性能）
    """
    print("=" * 80)
    print(f"从ITC同步脚本执行结果 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # 默认任务模式
    if not task_patterns:
        task_patterns = [
            '遍历_TB脚本优化V9_Simware9_V9_',
            '遍历_TB脚本优化V9_确定性_V9_'
        ]
    
    with app.app_context():
        print(f"\n版本: {version}")
        print(f"同步最近 {recent_count} 次任务")
        print(f"ITCTask表保留 {keep_task_count} 条记录")
        print(f"任务模式: {', '.join(task_patterns)}")
        print("-" * 80)
        
        # 用于存储所有脚本的执行记录
        # 格式: {script_name: [execution1, execution2, ...]}
        script_executions_map = defaultdict(list)
        
        # 存储任务统计信息
        task_statistics = []
        
        # 步骤1: 遍历每个任务模式
        for task_pattern in task_patterns:
            print(f"\n处理任务模式: {task_pattern}")
            print("-" * 80)
            
            try:
                # 获取最近N次任务
                print(f"获取最近 {recent_count} 次任务...")
                task_list = itc_api.get_custom_task(task_pattern, pageSize=recent_count)
                
                if not task_list:
                    print(f"  未找到任务")
                    continue
                
                print(f"  找到 {len(task_list)} 个任务")
                
                # 步骤2: 遍历每个任务
                for idx, task in enumerate(task_list, 1):
                    task_id = task['id']
                    print(f"\n  [{idx}/{len(task_list)}] 任务 {task_id}")
                    
                    # 获取任务中的所有脚本
                    script_list = itc_api.get_task_scripts(task_id)
                    print(f"    - 包含 {len(script_list)} 个脚本")
                    
                    # 获取任务的脚本根路径（用于构造SVN完整路径）
                    script_root_path = itc_query.get_task_script_root(task_id)
                    
                    # 统计任务信息
                    total_scripts = len(script_list)
                    passed_scripts = sum(1 for s in script_list if s['resultTypeName'] == 'OK')
                    failed_scripts = sum(1 for s in script_list if s['resultTypeName'] in ['NG', 'ERROR', 'fail'])
                    
                    # 解析任务状态
                    status_map = {
                        '执行完毕': 'completed',
                        '执行中': 'running',
                        '等待执行': 'pending',
                        '执行失败': 'failed'
                    }
                    task_status = status_map.get(task.get('status', ''), 'unknown')
                    
                    # 解析创建时间（使用中国时区）
                    created_at = get_china_now()
                    if 'createTime' in task and task['createTime']:
                        try:
                            # ITC返回的createTime时间戳（自动检测秒级/毫秒级）
                            timestamp = task['createTime']
                            created_at = timestamp_to_china_time(timestamp)
                            if not created_at:
                                created_at = get_china_now()
                        except Exception as e:
                            print(f"    警告: 解析任务创建时间失败: {e}")
                            created_at = get_china_now()
                    
                    # 保存任务统计
                    task_statistics.append({
                        'task_id': task_id,
                        'version': version,
                        'status': task_status,
                        'total_scripts': total_scripts,
                        'passed_scripts': passed_scripts,
                        'failed_scripts': failed_scripts,
                        'created_at': created_at
                    })
                    
                    # 步骤3: 处理任务中的每个脚本
                    for script in script_list:
                        script_name = script['scriptName']
                        
                        # 获取SVN完整路径（用于精确匹配同名脚本）
                        svn_path = itc_query.get_script_svn_path(script, script_root_path)
                        
                        # 跳过特定特性
                        if '千行百业场景化验证' in script.get('featureName', ''):
                            continue
                        
                        # 解析脚本状态 - 保持与ITC一致的5种状态
                        # OK, NG, ERROR, NOT TEST, NOT SUPPORT
                        result_type = script['resultTypeName']
                        error_message = None
                        
                        if result_type == 'OK':
                            status = 'OK'
                            # 检查未清除告警
                            if script.get('unclearConfig') == 1:
                                error_message = "存在未清除告警"
                        elif result_type == 'NG':
                            status = 'NG'
                            error_message = f"NG: {script.get('ngReason', '脚本执行失败')}"
                        elif result_type == 'ERROR':
                            status = 'ERROR'
                            error_message = f"ERROR: {script.get('ngReason', '脚本执行错误')}"
                        elif result_type in ['NOT TEST', 'NOTTEST', 'NotTest', 'nottest', 'Not Test']:
                            status = 'NOT TEST'
                        elif result_type in ['NOT SUPPORT', 'NOTSUPPORT', 'NotSupport', 'notsupport', 'Not Support']:
                            status = 'NOT SUPPORT'
                        elif result_type == 'SKIP':
                            # SKIP也归类为NOT SUPPORT
                            status = 'NOT SUPPORT'
                        elif result_type == 'fail':
                            # fail状态统一转换为NG
                            status = 'NG'
                            error_message = f"NG: {script.get('ngReason', '脚本执行失败')}"
                        else:
                            # 其他未知状态，保留原值
                            status = result_type
                        
                        # 解析执行时间
                        execution_time = float(script.get('totalRunTime', 0))
                        
                        # 获取测试环境IP地址
                        test_env_ip = script.get('executorIp') or script.get('deviceIp') or script.get('ip')
                        
                        # 解析执行时间戳 - 优先使用任务的created_at（中国时区）
                        # 这样所有脚本的执行时间都是任务创建时间
                        executed_at = created_at
                        
                        # 如果脚本有自己的执行时间，也可以使用（但通常使用任务时间更准确）
                        # 优先使用脚本的beginTime（实际开始执行时间）
                        if 'beginTime' in script and script['beginTime']:
                            try:
                                script_time = timestamp_to_china_time(script['beginTime'])
                                if script_time:
                                    executed_at = script_time
                            except Exception as e:
                                print(f"    警告: 解析beginTime失败: {e}")
                        # 如果没有beginTime，尝试使用endTime
                        elif 'endTime' in script and script['endTime']:
                            try:
                                script_time = timestamp_to_china_time(script['endTime'])
                                if script_time:
                                    executed_at = script_time
                            except Exception as e:
                                print(f"    警告: 解析endTime失败: {e}")
                        # 如果都没有，使用executeTime
                        elif 'executeTime' in script and script['executeTime']:
                            try:
                                script_time = timestamp_to_china_time(script['executeTime'])
                                if script_time:
                                    executed_at = script_time
                            except Exception as e:
                                print(f"    警告: 解析executeTime失败: {e}")
                        
                        # 确保executed_at不为None
                        if not executed_at:
                            executed_at = get_china_now()
                            print(f"    警告: 无法解析执行时间，使用当前时间")
                                                
                        # 构建执行记录
                        execution_record = {
                            'task_id': task_id,
                            'status': status,
                            'execution_time': execution_time,
                            'error_message': error_message,
                            'test_env_ip': test_env_ip,
                            'executed_at': executed_at,
                            'script_name': script_name,  # 保留脚本名称
                            'svn_path': svn_path,  # SVN完整路径（用于精确匹配）
                            # ITC详细字段
                            'itc_script_id': str(script.get('id', '')),
                            'itc_feature_id': str(script.get('featureId', '')),
                            'itc_feature_name': script.get('featureName', ''),
                            'itc_log_file': script.get('logFile', ''),
                            'itc_executor': script.get('executor', ''),
                            'itc_executor_ip': script.get('executorIp', ''),
                            'itc_begin_time': script.get('beginTime'),
                            'itc_end_time': script.get('endTime'),
                            'itc_ng_reason': script.get('ngReason', ''),
                            'itc_topo_file': script.get('topoFile')
                        }
                                                
                        # 使用SVN路径作为唯一key（优先），解决同名脚本问题
                        # 如果没有SVN路径，则使用script_name
                        script_key = svn_path if svn_path else script_name
                                                
                        # 检查是否已存在相同的执行记录（更新而非跳过）
                        # 使用 (task_id, itc_script_id) 作为唯一键
                        existing_idx = None
                        for idx, e in enumerate(script_executions_map[script_key]):
                            e_key = (e['task_id'], e['itc_script_id'] if e['itc_script_id'] else 'none')
                            new_key = (task_id, execution_record['itc_script_id'] if execution_record['itc_script_id'] else 'none')
                            if e_key == new_key:
                                existing_idx = idx
                                break
                                                
                        if existing_idx is None:
                            # 新记录，添加到列表
                            script_executions_map[script_key].append(execution_record)
                        else:
                            # 已存在，更新记录（保留最新的数据）
                            script_executions_map[script_key][existing_idx] = execution_record
                            print(f"    更新记录: {script_name} @ 任务{task_id}")
                
            except Exception as e:
                print(f"  处理任务模式失败: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        # 步骤4: 批量更新数据库
        print("\n" + "=" * 80)
        print("开始更新数据库...")
        print("=" * 80)
        
        # 4.1 更新itc_tasks表（保留最近N条记录）
        print(f"\n更新任务统计表 (itc_tasks)...")
        try:
            # 更新或创建任务记录
            for task_data in task_statistics:
                existing_task = ITCTask.query.filter_by(task_id=task_data['task_id']).first()
                
                if existing_task:
                    existing_task.status = task_data['status']
                    existing_task.total_scripts = task_data['total_scripts']
                    existing_task.passed_scripts = task_data['passed_scripts']
                    existing_task.failed_scripts = task_data['failed_scripts']
                    existing_task.updated_at = datetime.now()
                else:
                    new_task = ITCTask(
                        task_id=task_data['task_id'],
                        version=task_data['version'],
                        status=task_data['status'],
                        total_scripts=task_data['total_scripts'],
                        passed_scripts=task_data['passed_scripts'],
                        failed_scripts=task_data['failed_scripts'],
                        created_at=task_data['created_at']
                    )
                    db.session.add(new_task)
            
            # 只保留每个版本最近N条记录
            # 获取当前版本所有任务，按task_id降序排列
            all_tasks = ITCTask.query.filter_by(version=version).order_by(
                ITCTask.task_id.desc()
            ).all()
            
            if len(all_tasks) > keep_task_count:
                # 删除超出的记录
                tasks_to_delete = all_tasks[keep_task_count:]
                for task in tasks_to_delete:
                    db.session.delete(task)
                print(f"  清理了 {len(tasks_to_delete)} 条旧任务记录")
            
            db.session.commit()
            print(f"  ✓ 更新了 {len(task_statistics)} 个任务记录，当前保留 {min(len(all_tasks), keep_task_count)} 条")
        except Exception as e:
            print(f"  ✗ 更新任务统计失败: {e}")
            db.session.rollback()
        
        # 4.2 更新test_scripts和script_executions表
        print(f"\n更新脚本执行记录...")
        
        # 【性能优化】预加载当前版本的所有脚本到内存，减少循环内查询
        from sqlalchemy import text as sql_text
        
        scripts_sql = sql_text("""
            SELECT id, script_name, script_path, svn_status
            FROM test_scripts WHERE version = :version
        """)
        all_version_scripts = db.session.execute(scripts_sql, {'version': version}).all()
        
        # 构建脚本查找映射（支持多种匹配策略）
        script_path_map = {}      # script_path -> script_info
        script_name_map = defaultdict(list)  # script_name -> [script_info]
        
        for s in all_version_scripts:
            script_info = {
                'id': s.id,
                'script_name': s.script_name,
                'script_path': s.script_path,
                'svn_status': s.svn_status
            }
            # SVN路径映射
            if s.script_path:
                script_path_map[s.script_path] = script_info
            # 脚本名映射
            script_name_map[s.script_name].append(script_info)
        
        
        logger.info(f"预加载了 {len(all_version_scripts)} 个脚本记录")
        
        # 【性能优化】预加载当前版本的所有执行记录到内存
        # 避免在每个脚本循环中查询数据库
        print("预加载执行记录...")
        
        # 获取当前版本所有脚本ID
        all_script_ids = [s.id for s in all_version_scripts]
        
        # 批量查询所有执行记录（只查询必要字段）
        all_executions_sql = sql_text(f"""
            SELECT id, script_id, task_id, status, executed_at, execution_time, 
                   error_message, failure_category, test_env_ip,
                   itc_script_id, itc_feature_id, itc_log_file, itc_ng_reason
            FROM script_executions
            WHERE script_id IN ({','.join(map(str, all_script_ids))})
        """)
        
        all_executions_raw = db.session.execute(all_executions_sql).fetchall()
        
        # 构建script_id到执行记录的映射
        script_executions_db = defaultdict(list)
        for e in all_executions_raw:
            script_executions_db[e.script_id].append({
                'id': e.id,
                'task_id': e.task_id,
                'status': e.status,
                'executed_at': e.executed_at,
                'execution_time': e.execution_time,
                'error_message': e.error_message,
                'failure_category': e.failure_category,
                'test_env_ip': e.test_env_ip,
                'itc_script_id': e.itc_script_id,
                'itc_feature_id': e.itc_feature_id,
                'itc_log_file': e.itc_log_file,
                'itc_ng_reason': e.itc_ng_reason
            })
        
        
        logger.info(f"预加载了 {len(all_executions_raw)} 条执行记录")
        
        # 【性能优化】收集需要清理旧记录的脚本ID，最后批量处理
        scripts_to_cleanup = []
        
        updated_count = 0
        not_found_count = 0
        error_count = 0
                
        def is_deadlock_error(e):
            """检查是否为死锁错误"""
            error_str = str(e).lower()
            return 'deadlock' in error_str or '1213' in error_str or 'lock' in error_str
                
        def safe_commit():
            """安全提交事务，处理可能的死锁"""
            for retry in range(DEADLOCK_MAX_RETRIES):
                try:
                    db.session.commit()
                    return True
                except Exception as e:
                    if is_deadlock_error(e) and retry < DEADLOCK_MAX_RETRIES - 1:
                        logger.warning(f"检测到死锁，第{retry + 1}次重试...")
                        db.session.rollback()
                        time.sleep(DEADLOCK_RETRY_DELAY * (retry + 1))  # 指数退避
                        continue
                    else:
                        raise
            return False
        
        for script_key, executions in script_executions_map.items():
            # 每个脚本处理使用独立事务，失败后可重试
            script_updated = False
            for retry in range(DEADLOCK_MAX_RETRIES):
                try:
                    # 从execution_record获取svn_path和script_name
                    # executions列表中第一条记录包含这些信息
                    first_execution = executions[0] if executions else {}
                    svn_path = first_execution.get('svn_path', '')
                    script_name = first_execution.get('script_name', script_key)  # 从记录中获取或使用key
                    
                    # 【性能优化】使用预加载的映射查找脚本，避免循环内数据库查询
                    script_info = None
                    
                    # 策略0: 优先使用SVN完整路径精确匹配（解决同名脚本问题）
                    if svn_path:
                        script_info = script_path_map.get(svn_path)
                        if script_info and script_info['svn_status'] != 'active':
                            # deleted状态，允许继续但记录警告
                            print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                            logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                    
                    # 策略1: 如果SVN路径匹配失败，使用脚本名称精确匹配
                    if not script_info:
                        matched_scripts = script_name_map.get(script_name, [])
                        
                        # 过滤active状态的脚本
                        active_matches = [s for s in matched_scripts if s['svn_status'] == 'active']
                        
                        if len(active_matches) == 1:
                            # 唯一匹配，正常处理
                            script_info = active_matches[0]
                        elif len(active_matches) > 1:
                            # 多个同名脚本，记录警告日志，使用第一个
                            matched_ids = [s['id'] for s in active_matches]
                            log_msg = f"[同名脚本警告] ITC脚本 {script_name} 在版本 {version} 中有 {len(active_matches)} 个同名记录，script_ids={matched_ids}，使用id={active_matches[0]['id']}"
                            print(f"  ! {log_msg}")
                            logger.warning(log_msg)
                            script_info = active_matches[0]
                        else:
                            # active中没有找到，检查deleted
                            deleted_matches = [s for s in matched_scripts if s['svn_status'] == 'deleted']
                            if len(deleted_matches) >= 1:
                                script_info = deleted_matches[0]
                                print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                                logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                                if len(deleted_matches) > 1:
                                    matched_ids = [s['id'] for s in deleted_matches]
                                    logger.warning(f"[同名脚本警告-Deleted] ITC脚本 {script_name} 在版本 {version} 中有 {len(deleted_matches)} 个deleted状态的同名记录，script_ids={matched_ids}，使用id={deleted_matches[0]['id']}")
                    
                    # 如果找到匹配的脚本信息，查询ORM对象用于后续操作
                    db_script = None
                    if script_info:
                        # 使用SQLAlchemy 2.0推荐的session.get()方法
                        db_script = db.session.get(TestScript, script_info['id'])
                    
                    if not db_script:
                        not_found_count += 1
                        log_msg = f"[未匹配] ITC脚本 {script_name} 在版本 {version} 中未找到对应记录，svn_path={svn_path}"
                        print(f"  ! {log_msg}")
                        logger.warning(log_msg)
                        break  # 跳出重试循环，处理下一个脚本
                    
                    # 只保留最近N次执行记录
                    executions_sorted = sorted(executions, key=lambda x: x['executed_at'], reverse=True)[:recent_count]
                    
                    # 【性能优化】使用预加载的执行记录，避免循环内数据库查询
                    existing_executions = {}
                    existing_count = 0
                    
                    # 从预加载的数据中获取该脚本的执行记录
                    db_execs = script_executions_db.get(db_script.id, [])
                    
                    for e in db_execs:
                        key = e['task_id']
                        existing_executions[key] = e
                        existing_count += 1
                    
                    if existing_count > 0:
                        print(f"    数据库中已有 {existing_count} 条执行记录")
                    
                    # 记录实际运行次数
                    db_script.execution_count = len(executions_sorted)
                    
                    # 更新test_scripts表：基于最近一次有效执行结果判断状态
                    # 有效结果: OK, NG, ERROR, NOT SUPPORT（不包括NOT TEST）
                    # 重要：优先使用本次同步的最新记录来判断状态
                    if executions_sorted:
                        # 查找最近一次有效的执行结果（NOT TEST不算有效结果）
                        # 优先从本次同步的记录中查找（最新的数据）
                        effective_execution = None
                        not_test_count = 0
                        
                        # 先从本次同步的记录中查找（优先使用最新数据）
                        for execution in executions_sorted[:10]:  # 最多检查最近10次
                            if execution['status'] != 'NOT TEST':
                                effective_execution = execution
                                break
                            not_test_count += 1
                        
                        # 如果本次同步的记录中没有有效执行，再从数据库已有记录中查找
                        # 【性能优化】使用预加载的数据，避免数据库查询
                        if not effective_execution:
                            # 从预加载的数据库记录中查找
                            db_execs_sorted = sorted(db_execs, key=lambda x: x['executed_at'] or datetime.min, reverse=True)[:10]
                            
                            for db_exec in db_execs_sorted:
                                if db_exec['status'] and db_exec['status'] != 'NOT TEST':
                                    effective_execution = {
                                        'status': db_exec['status'],
                                        'error_message': db_exec['error_message']
                                    }
                                    break
                                not_test_count += 1
                        
                        if effective_execution:
                            # 找到了有效的执行结果
                            latest_status = effective_execution['status']
                            
                            if latest_status == 'OK':
                                db_script.status = 'OK'
                                db_script.failure_category = None
                                db_script.error_message = None
                            elif latest_status == 'NG':
                                db_script.status = 'NG'
                                db_script.error_message = effective_execution.get('error_message')
                                # 尝试获取错误日志进行智能分类（同步时跳过以提升性能）
                                error_log = None
                                if not skip_log_fetch and script_name.endswith('.tcl') and effective_execution.get('itc_log_file'):
                                    error_log = get_error_log_from_itc(
                                        {'logFile': effective_execution.get('itc_log_file')},
                                        script_name
                                    )
                                # 使用智能分析进行分类
                                if SMART_ANALYZER_AVAILABLE and error_log:
                                    try:
                                        analysis = analyze_log_content(error_log, script_name)
                                        db_script.failure_category = analysis.get('sub_category_desc', '未知问题')
                                        if analysis.get('reason'):
                                            db_script.error_message = analysis['reason'][:500]
                                    except Exception as e:
                                        logger.warning(f"智能分析失败: {e}")
                                        db_script.failure_category = classify_failure(error_log or db_script.error_message)
                                else:
                                    db_script.failure_category = classify_failure(error_log or db_script.error_message)
                            elif latest_status == 'ERROR':
                                db_script.status = 'ERROR'
                                db_script.error_message = effective_execution.get('error_message')
                                error_log = None
                                if not skip_log_fetch and script_name.endswith('.tcl') and effective_execution.get('itc_log_file'):
                                    error_log = get_error_log_from_itc(
                                        {'logFile': effective_execution.get('itc_log_file')},
                                        script_name
                                    )
                                # 使用智能分析进行分类
                                if SMART_ANALYZER_AVAILABLE and error_log:
                                    try:
                                        analysis = analyze_log_content(error_log, script_name)
                                        db_script.failure_category = analysis.get('sub_category_desc', '未知问题')
                                        if analysis.get('reason'):
                                            db_script.error_message = analysis['reason'][:500]
                                    except Exception as e:
                                        logger.warning(f"智能分析失败: {e}")
                                        db_script.failure_category = classify_failure(error_log or db_script.error_message)
                                else:
                                    db_script.failure_category = classify_failure(error_log or db_script.error_message)
                            elif latest_status == 'NOT SUPPORT':
                                db_script.status = 'NOT SUPPORT'
                                db_script.failure_category = None
                                db_script.error_message = None
                            elif latest_status == 'fail':
                                # fail状态统一转换为NG
                                db_script.status = 'NG'
                                db_script.error_message = effective_execution.get('error_message') or '脚本执行失败'
                            else:
                                # 其他状态
                                db_script.status = latest_status
                        else:
                            # 最近10次全部是NOT TEST（结果待出）
                            db_script.status = 'NOT TEST'
                            db_script.failure_category = None
                            db_script.error_message = None
                        
                        # 【兜底检查】确保状态和error_message一致性
                        # 如果状态是OK/NOT TEST/NOT SUPPORT，但error_message不为空，则清空
                        # 这可以修复之前auto_rerun_service.py遗留的脏数据
                        if db_script.status in ('OK', 'NOT TEST', 'NOT SUPPORT') and db_script.error_message:
                            logger.info(f"修复状态不一致: {script_name} status={db_script.status} 但 error_message 不为空")
                            db_script.error_message = None
                    
                    # 更新最后运行时间和执行时间
                    # 【性能优化】使用预加载的数据计算最新时间
                    db_latest_executed_at = None
                    db_latest_execution_time = None
                    if existing_executions:
                        # 从预加载的数据中找最新的执行时间
                        for key, exec_data in existing_executions.items():
                            if exec_data and exec_data.get('executed_at'):
                                exec_at = exec_data['executed_at']
                                if db_latest_executed_at is None or exec_at > db_latest_executed_at:
                                    db_latest_executed_at = exec_at
                                    db_latest_execution_time = exec_data.get('execution_time')
                    
                    # 合并本次同步获取的执行记录和数据库已有记录，取最新的
                    sync_latest_executed_at = executions_sorted[0]['executed_at'] if executions_sorted else None
                    sync_latest_execution_time = executions_sorted[0]['execution_time'] if executions_sorted else None
                    
                    # 取两者中最新的时间
                    if db_latest_executed_at and sync_latest_executed_at:
                        if db_latest_executed_at > sync_latest_executed_at:
                            db_script.last_run = db_latest_executed_at
                            db_script.execution_time = db_latest_execution_time
                        else:
                            db_script.last_run = sync_latest_executed_at
                            db_script.execution_time = sync_latest_execution_time
                    elif db_latest_executed_at:
                        db_script.last_run = db_latest_executed_at
                        db_script.execution_time = db_latest_execution_time
                    elif sync_latest_executed_at:
                        db_script.last_run = sync_latest_executed_at
                        db_script.execution_time = sync_latest_execution_time
                    
                    # 保存执行记录到script_executions表
                    # 使用 task_id 作为唯一标识（script_id已固定）
                    update_count = 0
                    insert_count = 0
                    for execution in executions_sorted:
                        task_id = execution['task_id']
                        # 检查是否有现有记录
                        existing_exec_data = existing_executions.get(task_id)
                        
                        if existing_exec_data:
                            # 【性能优化】使用SQL批量更新，避免ORM查询
                            # 直接使用执行记录ID进行更新
                            from sqlalchemy import text as update_text
                            
                            update_sql = update_text("""
                                UPDATE script_executions SET
                                    status = :status,
                                    execution_time = :execution_time,
                                    error_message = :error_message,
                                    test_env_ip = :test_env_ip,
                                    executed_at = :executed_at,
                                    itc_script_id = :itc_script_id,
                                    itc_feature_id = :itc_feature_id,
                                    itc_feature_name = :itc_feature_name,
                                    itc_log_file = :itc_log_file,
                                    itc_executor = :itc_executor,
                                    itc_executor_ip = :itc_executor_ip,
                                    itc_begin_time = :itc_begin_time,
                                    itc_end_time = :itc_end_time,
                                    itc_ng_reason = :itc_ng_reason,
                                    itc_topo_file = :itc_topo_file
                                WHERE id = :id
                            """)
                            
                            db.session.execute(update_sql, {
                                'id': existing_exec_data['id'],
                                'status': execution['status'],
                                'execution_time': execution['execution_time'],
                                'error_message': execution.get('error_message'),
                                'test_env_ip': execution.get('test_env_ip'),
                                'executed_at': execution['executed_at'],
                                'itc_script_id': execution.get('itc_script_id'),
                                'itc_feature_id': execution.get('itc_feature_id'),
                                'itc_feature_name': execution.get('itc_feature_name'),
                                'itc_log_file': execution.get('itc_log_file'),
                                'itc_executor': execution.get('itc_executor'),
                                'itc_executor_ip': execution.get('itc_executor_ip'),
                                'itc_begin_time': execution.get('itc_begin_time'),
                                'itc_end_time': execution.get('itc_end_time'),
                                'itc_ng_reason': execution.get('itc_ng_reason'),
                                'itc_topo_file': execution.get('itc_topo_file')
                            })
                            update_count += 1
                        else:
                            # 插入新记录
                            failure_category = None
                            if execution['status'] in ['NG', 'ERROR']:
                                error_log = None
                                if not skip_log_fetch and script_name.endswith('.tcl') and execution.get('itc_log_file'):
                                    error_log = get_error_log_from_itc(
                                        {'logFile': execution.get('itc_log_file')},
                                        script_name
                                    )
                                failure_category = classify_failure(error_log or execution.get('error_message'))
                            
                            new_execution = ScriptExecution(
                                script_id=db_script.id,
                                status=execution['status'],
                                execution_time=execution['execution_time'],
                                error_message=execution.get('error_message'),
                                failure_category=failure_category,
                                task_id=execution['task_id'],
                                test_env_ip=execution.get('test_env_ip'),
                                executed_at=execution['executed_at'],
                                # ITC详细字段
                                itc_script_id=execution.get('itc_script_id'),
                                itc_feature_id=execution.get('itc_feature_id'),
                                itc_feature_name=execution.get('itc_feature_name'),
                                itc_log_file=execution.get('itc_log_file'),
                                itc_executor=execution.get('itc_executor'),
                                itc_executor_ip=execution.get('itc_executor_ip'),
                                itc_begin_time=execution.get('itc_begin_time'),
                                itc_end_time=execution.get('itc_end_time'),
                                itc_ng_reason=execution.get('itc_ng_reason'),
                                itc_topo_file=execution.get('itc_topo_file')
                            )
                            db.session.add(new_execution)
                            insert_count += 1
                    
                    if update_count > 0 or insert_count > 0:
                        print(f"    更新{update_count}条, 新增{insert_count}条执行记录")
                    
                    # 【性能优化】收集需要清理的脚本ID，最后批量处理
                    scripts_to_cleanup.append(db_script.id)
                    
                    # 每200个脚本提交一次（从50增大到200，减少提交次数）
                    updated_count += 1
                    if updated_count % 200 == 0:
                        safe_commit()
                        print(f"  已更新 {updated_count} 个脚本...")
                    
                    script_updated = True
                    break  # 成功处理，跳出重试循环
                    
                except Exception as e:
                    # 检查是否为死锁错误
                    if is_deadlock_error(e) and retry < DEADLOCK_MAX_RETRIES - 1:
                        logger.warning(f"脚本 {script_name} 遇到死锁，第{retry + 1}次重试...")
                        db.session.rollback()
                        time.sleep(DEADLOCK_RETRY_DELAY * (retry + 1))
                        continue
                    else:
                        # 非死锁错误或重试次数用尽
                        logger.error(f"更新脚本 {script_name} 失败: {e}")
                        db.session.rollback()
                        error_count += 1
                        break
            
            # 如果脚本未被成功处理（未找到也算成功处理）
            if not script_updated:
                # 确保事务状态正常
                try:
                    db.session.rollback()
                except:
                    pass

        # 最终提交（使用安全提交）
        safe_commit()
        
        # 【性能优化】批量清理旧执行记录
        if scripts_to_cleanup:
            print(f"\n批量清理旧执行记录（{len(scripts_to_cleanup)} 个脚本）...")
            try:
                # 分批清理，每批1000个脚本
                cleanup_batch_size = 1000
                for i in range(0, len(scripts_to_cleanup), cleanup_batch_size):
                    batch_ids = scripts_to_cleanup[i:i+cleanup_batch_size]
                    cleanup_old_executions_batch(batch_ids, keep_count=keep_execution_count)
                    print(f"  已清理 {min(i+cleanup_batch_size, len(scripts_to_cleanup))}/{len(scripts_to_cleanup)} 个脚本的旧记录")
                print("  ✓ 批量清理完成")
            except Exception as cleanup_error:
                logger.warning(f"批量清理旧记录失败: {cleanup_error}")
        
        # 输出统计
        print("\n" + "=" * 80)
        print("同步完成！")
        print("=" * 80)
        print(f"ITC任务数: {len(task_statistics)}")
        print(f"ITC脚本数: {len(script_executions_map)}")
        print(f"成功更新: {updated_count}")
        print(f"未找到匹配: {not_found_count}")
        print(f"更新失败: {error_count}")
        print("=" * 80)

# if __name__ == '__main__':
#     import argparse
#
#     parser = argparse.ArgumentParser(description='从ITC同步脚本执行结果')
#     parser.add_argument('--version', default='V9', help='版本号 (默认: V9)')
#     parser.add_argument('--count', type=int, default=10, help='同步最近N次结果 (默认: 10)')
#     parser.add_argument('--patterns', nargs='+', help='任务名称模式列表')
#
#     args = parser.parse_args()
#
#     try:
#         sync_all_results(
#             version=args.version,
#             task_patterns=args.patterns,
#             recent_count=args.count
#         )
#     except KeyboardInterrupt:
#         print("\n\n用户中断操作")
#         sys.exit(0)
#     except Exception as e:
#         print(f"\n\n同步失败: {e}")
#         import traceback
#         traceback.print_exc()
#         sys.exit(1)


def sync_all_results_with_isolated_pool(version='V9', task_patterns=None, recent_count=10, 
                                         keep_task_count=100, keep_execution_count=20, skip_log_fetch=True):
    """
    使用独立连接池执行同步（推荐scheduler调用此函数）
    
    与sync_all_results的区别：
    - 使用独立的数据库连接池（sync_db_config.py）
    - 不占用Web服务的连接池资源
    - 同步期间不会阻塞Web请求
    
    连接分配：
    - Web服务池: 30个（config.py）
    - 同步服务池: 10个（sync_db_config.py）
    """
    from sync_db_config import get_sync_session, close_sync_session, sync_engine
    from sqlalchemy import text
    
    logger.info("使用独立连接池执行同步任务")
    
    # 使用独立的session
    sync_session = get_sync_session()
    
    try:
        # 临时替换全局db.session为sync_session
        # 这样sync_all_results内部使用的db.session会指向sync_session
        import models
        from app import db as app_db
        
        # 保存原始session
        original_session = app_db.session
        
        # 替换为同步session
        app_db.session = sync_session
        
        try:
            # 调用原始同步函数
            result = sync_all_results(
                version=version,
                task_patterns=task_patterns,
                recent_count=recent_count,
                keep_task_count=keep_task_count,
                keep_execution_count=keep_execution_count,
                skip_log_fetch=skip_log_fetch
            )
            return result
        finally:
            # 恢复原始session
            app_db.session = original_session
            
    finally:
        # 确保释放连接
        sync_session.close()
        close_sync_session()
        logger.info("同步完成，连接已释放回独立连接池")
