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

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

def cleanup_old_executions(script_id, keep_count=10):
    """
    清理脚本的旧执行记录，只保留最近N条
    
    Args:
        script_id: 脚本ID
        keep_count: 保留记录数
    """
    try:
        # 查询该脚本的所有执行记录，按时间倒序
        all_executions = ScriptExecution.query.filter_by(
            script_id=script_id
        ).order_by(ScriptExecution.executed_at.desc()).all()
        
        # 如果记录数超过保留数量，删除多余的
        if len(all_executions) > keep_count:
            executions_to_delete = all_executions[keep_count:]
            for execution in executions_to_delete:
                db.session.delete(execution)
    except Exception as e:
        print(f"  警告: 清理旧记录失败: {e}")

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
                    
                    # 策略0: 优先使用SVN完整路径精确匹配（解决同名脚本问题）
                    db_script = None
                    if svn_path:
                        # 使用SVN路径精确匹配
                        db_script = TestScript.query.filter(
                            db.func.find_in_set(product, TestScript.product) > 0,
                            TestScript.script_path == svn_path,
                            TestScript.svn_status == 'active'
                        ).first()
                        
                        # 如果没有active的，检查deleted的
                        if not db_script:
                            db_script = TestScript.query.filter(
                                db.func.find_in_set(product, TestScript.product) > 0,
                                TestScript.script_path == svn_path,
                                TestScript.svn_status == 'deleted'
                            ).first()
                            if db_script:
                                print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                                logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                    
                    # 策略1: 如果SVN路径匹配失败，使用脚本名称匹配
                    if not db_script:
                        # 优先匹配active状态的脚本
                        db_script = TestScript.query.filter(
                            db.func.find_in_set(product, TestScript.product) > 0,
                            TestScript.script_name == script_name,
                            TestScript.svn_status == 'active'
                        ).first()
                        
                        # 如果没有active的，再查找deleted的
                        if not db_script:
                            db_script = TestScript.query.filter(
                                db.func.find_in_set(product, TestScript.product) > 0,
                                TestScript.script_name == script_name,
                                TestScript.svn_status == 'deleted'
                            ).first()
                            if db_script:
                                print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                                logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                    
                    # 策略2: 如果精确匹配失败，尝试basename匹配
                    if not db_script:
                        import os
                        script_basename = os.path.basename(script_name)
                        
                        # 查找basename匹配的脚本
                        candidates = TestScript.query.filter(
                            db.func.find_in_set(product, TestScript.product) > 0,
                            TestScript.svn_status == 'active'
                        ).all()
                        
                        for candidate in candidates:
                            candidate_basename = os.path.basename(candidate.script_name)
                            if candidate_basename == script_basename:
                                db_script = candidate
                                break
                            if candidate.script_path:
                                path_basename = os.path.basename(candidate.script_path)
                                if path_basename == script_basename:
                                    db_script = candidate
                                    break
                        
                        # 如果active中没有找到，检查deleted
                        if not db_script:
                            deleted_candidates = TestScript.query.filter(
                                db.func.find_in_set(product, TestScript.product) > 0,
                                TestScript.svn_status == 'deleted'
                            ).all()
                            
                            for candidate in deleted_candidates:
                                candidate_basename = os.path.basename(candidate.script_name)
                                if candidate_basename == script_basename:
                                    db_script = candidate
                                    print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                                    logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                                    break
                                if candidate.script_path:
                                    path_basename = os.path.basename(candidate.script_path)
                                    if path_basename == script_basename:
                                        db_script = candidate
                                        print(f"  ! 警告: 脚本 {script_name} 只有deleted状态记录，继续同步")
                                        logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                                        break
                    
                    if not db_script:
                        not_found_count += 1
                        print(f"  ! 未找到脚本: {script_name} (key={script_key})")
                        break  # 跳出重试循环，处理下一个脚本
                    
                    # 只保留最近N次执行记录
                    executions_sorted = sorted(executions, key=lambda x: x['executed_at'], reverse=True)[:recent_count]
                    
                    # 优化方案：先查询现有记录，能更新就更新，不能更新再插入
                    # 使用 (script_id, task_id, itc_script_id) 作为唯一标识
                    # 同一个脚本在同一个任务中可能有多次执行（重跑），用itc_script_id区分
                    existing_executions = {}
                    existing_count = 0
                    for e in ScriptExecution.query.filter_by(script_id=db_script.id).all():
                        # 构建复合键：task_id + itc_script_id
                        # 注意：itc_script_id可能是空字符串''，需要统一处理为'none'
                        itc_id = e.itc_script_id if e.itc_script_id else 'none'
                        key = f"{e.task_id}_{itc_id}"
                        if key in existing_executions:
                            print(f"    警告: 数据库中已存在重复记录: {script_name} @ 任务{e.task_id}")
                        else:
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
                        if not effective_execution:
                            db_executions = ScriptExecution.query.filter_by(script_id=db_script.id).order_by(
                                ScriptExecution.executed_at.desc()
                            ).limit(10).all()
                            
                            for db_exec in db_executions:
                                if db_exec.status and db_exec.status != 'NOT TEST':
                                    effective_execution = {
                                        'status': db_exec.status,
                                        'error_message': db_exec.error_message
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
                    
                    # 更新最后运行时间和执行时间
                    # 重要：需要同时查看数据库中已有的执行记录，取最新的时间
                    # 因为本次同步可能没有获取到最新的执行记录（如脚本不在最近10次任务中）
                    db_latest_executed_at = None
                    db_latest_execution_time = None
                    if existing_executions:
                        # 从数据库已有记录中找最新的执行时间
                        for key, exec_obj in existing_executions.items():
                            if exec_obj and exec_obj.executed_at:
                                if db_latest_executed_at is None or exec_obj.executed_at > db_latest_executed_at:
                                    db_latest_executed_at = exec_obj.executed_at
                                    db_latest_execution_time = exec_obj.execution_time
                    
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
                    # 使用 (task_id, itc_script_id) 作为唯一标识
                    update_count = 0
                    insert_count = 0
                    for execution in executions_sorted:
                        task_id = execution['task_id']
                        itc_script_id = execution.get('itc_script_id') or 'none'
                        key = f"{task_id}_{itc_script_id}"
                        existing_exec = existing_executions.get(key)
                        
                        # 检查对象是否还在session中（没有被删除）
                        if existing_exec:
                            try:
                                # 如果对象已被删除，session中会检测到
                                if existing_exec not in db.session or hasattr(existing_exec, '_sa_instance_state') and existing_exec._sa_instance_state.deleted:
                                    # 对象已被删除，跳过更新，改为插入新记录
                                    existing_exec = None
                                    existing_executions[key] = None  # 清除字典中的引用
                            except:
                                existing_exec = None
                                existing_executions[key] = None
                        
                        if existing_exec:
                            # 更新现有记录
                            existing_exec.status = execution['status']
                            existing_exec.execution_time = execution['execution_time']
                            existing_exec.error_message = execution.get('error_message')
                            # NG和ERROR状态需要分类（同步时跳过日志获取）
                            if execution['status'] in ['NG', 'ERROR']:
                                error_log = None
                                if not skip_log_fetch and script_name.endswith('.tcl') and execution.get('itc_log_file'):
                                    error_log = get_error_log_from_itc(
                                        {'logFile': execution.get('itc_log_file')},
                                        script_name
                                    )
                                existing_exec.failure_category = classify_failure(error_log or execution.get('error_message'))
                            else:
                                existing_exec.failure_category = None
                            existing_exec.test_env_ip = execution.get('test_env_ip')
                            existing_exec.executed_at = execution['executed_at']
                            # 更新ITC详细字段
                            existing_exec.itc_script_id = execution.get('itc_script_id')
                            existing_exec.itc_feature_id = execution.get('itc_feature_id')
                            existing_exec.itc_feature_name = execution.get('itc_feature_name')
                            existing_exec.itc_log_file = execution.get('itc_log_file')
                            existing_exec.itc_executor = execution.get('itc_executor')
                            existing_exec.itc_executor_ip = execution.get('itc_executor_ip')
                            existing_exec.itc_begin_time = execution.get('itc_begin_time')
                            existing_exec.itc_end_time = execution.get('itc_end_time')
                            existing_exec.itc_ng_reason = execution.get('itc_ng_reason')
                            existing_exec.itc_topo_file = execution.get('itc_topo_file')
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
                    
                    # 自动清理：只保留最近N条记录（异步清理，不阻塞）
                    try:
                        cleanup_old_executions(db_script.id, keep_count=keep_execution_count)
                    except Exception as cleanup_error:
                        logger.warning(f"清理旧记录失败: {cleanup_error}，继续处理")
                        # 清理失败不影响主流程
                    
                    # 每50个脚本提交一次（使用安全提交）
                    updated_count += 1
                    if updated_count % 50 == 0:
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
