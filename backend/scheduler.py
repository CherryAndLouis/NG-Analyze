"""
定时任务调度器 - 自动同步ITC执行结果
使用APScheduler实现定时同步
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import logging

# 导入同步脚本 - 使用独立连接池版本
from sync_itc_results import sync_all_results_with_isolated_pool
from sync_config import get_all_configs

# 导入Gerrit状态刷新
try:
    from refresh_gerrit_status import refresh_all_gerrit_status
except ImportError:
    refresh_all_gerrit_status = None

# 导入统计缓存更新
try:
    from stats_cache_service import update_all_stats_cache
except ImportError:
    update_all_stats_cache = None

# 配置日志 - 使用统一日志模块
from log_config import setup_scheduler_logger
logger = setup_scheduler_logger()

# SVN路径域名标准化 - 统一为10.153.3.214
SVN_DOMAIN_MAPPING = {
    'h3cbj27-svn.h3c.com': '10.153.3.214',
    '10.153.3.214': '10.153.3.214',
}

def normalize_svn_path(svn_path: str) -> str:
    """
    标准化SVN路径，统一域名为10.153.3.214
    用于匹配ITC构造的路径和数据库中的script_path
    """
    if not svn_path:
        return svn_path
    for old_domain, new_domain in SVN_DOMAIN_MAPPING.items():
        if old_domain in svn_path:
            return svn_path.replace(old_domain, new_domain)
    return svn_path

def sync_job():
    """定时同步任务 - 支持多版本库"""
    try:
        logger.info("=" * 80)
        logger.info("开始定时同步任务")
        logger.info("=" * 80)
        
        # 获取所有同步配置
        configs = get_all_configs()
        logger.info(f"共有 {len(configs)} 个版本库需要同步")
        
        # 遍历每个配置进行同步
        for idx, config in enumerate(configs, 1):
            try:
                version = config['version']
                name = config.get('name', version)
                task_patterns = config['task_patterns']
                recent_count = config.get('recent_count', 10)
                keep_task_count = config.get('keep_task_count', 100)
                keep_execution_count = config.get('keep_execution_count', 20)  # script_executions表保留记录数
                skip_log_fetch = config.get('skip_log_fetch', True)  # 跳过日志获取以提升性能
                
                logger.info(f"\n[{idx}/{len(configs)}] 同步版本库: {name} ({version})")
                logger.info(f"  任务模式: {', '.join(task_patterns)}")
                logger.info(f"  同步数量: 最近 {recent_count} 次任务")
                logger.info(f"  ITCTask保留: {keep_task_count} 条")
                logger.info(f"  执行记录保留: {keep_execution_count} 条")
                logger.info(f"  跳过日志获取: {skip_log_fetch} (提升同步性能)")
                
                # 执行同步 - 使用独立连接池
                sync_all_results_with_isolated_pool(
                    version=version,
                    task_patterns=task_patterns,
                    recent_count=recent_count,
                    keep_task_count=keep_task_count,
                    keep_execution_count=keep_execution_count,
                    skip_log_fetch=skip_log_fetch
                )
                
                logger.info(f"  [OK] {name} 同步完成")
                
            except Exception as e:
                logger.error(f"  [ERROR] {name} 同步失败: {e}")
                import traceback
                logger.error(traceback.format_exc())
                # 继续同步下一个版本库
                continue
        
        logger.info("\n" + "=" * 80)
        logger.info("所有版本库同步任务完成")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"定时同步任务失败: {e}")
        import traceback
        logger.error(traceback.format_exc())

def save_status_history_job():
    """定时保存脚本状态历史数据"""
    from app import app
    from models import db, TestScript, ScriptStatusHistory
    from sqlalchemy import func
    from datetime import date
    
    try:
        logger.info("=" * 80)
        logger.info("开始保存脚本状态历史数据")
        logger.info("=" * 80)
        
        with app.app_context():
            from sqlalchemy import text
            today = date.today()
                
            # 获取所有版本
            versions_sql = text("SELECT DISTINCT version FROM test_scripts WHERE version IS NOT NULL")
            versions = db.session.execute(versions_sql).all()
                
            for v in versions:
                version = v[0]
                # 检查今天是否已保存
                existing_sql = text("SELECT id FROM script_status_history WHERE version = :v AND record_date = :today LIMIT 1")
                existing = db.session.execute(existing_sql, {'v': version, 'today': today}).first()
                if existing:
                    logger.info(f"  [{version}] 今天的数据已保存，跳过")
                    continue
                    
                # 统计当前脚本状态
                stats_sql = text("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                        SUM(CASE WHEN status = 'NG' THEN 1 ELSE 0 END) as ng_count,
                        SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as error_count,
                        SUM(CASE WHEN status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test_count,
                        SUM(CASE WHEN status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support_count,
                        SUM(CASE WHEN status IS NULL THEN 1 ELSE 0 END) as never_executed_count
                    FROM test_scripts WHERE version = :v AND svn_status != 'deleted'
                """)
                stats = db.session.execute(stats_sql, {'v': version}).first()
                    
                if stats and stats.total:
                    # 直接插入
                    insert_sql = text("""
                        INSERT INTO script_status_history (version, record_date, total_count, ok_count, ng_count, error_count, not_test_count, not_support_count, never_executed_count)
                        VALUES (:v, :today, :total, :ok, :ng, :error, :not_test, :not_support, :never)
                    """)
                    db.session.execute(insert_sql, {
                        'v': version, 'today': today,
                        'total': int(stats.total or 0),
                        'ok': int(stats.ok_count or 0),
                        'ng': int(stats.ng_count or 0),
                        'error': int(stats.error_count or 0),
                        'not_test': int(stats.not_test_count or 0),
                        'not_support': int(stats.not_support_count or 0),
                        'never': int(stats.never_executed_count or 0)
                    })
                    db.session.commit()
                    logger.info(f"  [{version}] OK:{stats.ok_count}, NG:{stats.ng_count}, ERROR:{stats.error_count}, 总计:{stats.total}")
                else:
                    logger.warning(f"  [{version}] 无数据")
        
        logger.info("脚本状态历史数据保存完成")
        
    except Exception as e:
        logger.error(f"保存脚本状态历史失败: {e}")
        import traceback
        logger.error(traceback.format_exc())


def gerrit_refresh_job():
    """定时刷新Gerrit评审状态"""
    if refresh_all_gerrit_status is None:
        logger.warning("Gerrit刷新模块未加载，跳过")
        return
    
    try:
        logger.info("=" * 80)
        logger.info("开始刷新Gerrit评审状态")
        logger.info("=" * 80)
        
        result = refresh_all_gerrit_status(version='V9')
        logger.info(f"刷新结果: 更新 {result['updated']} 条，失败 {result['failed']} 条")
        
        logger.info("Gerrit状态刷新完成")
        
    except Exception as e:
        logger.error(f"Gerrit状态刷新失败: {e}")
        import traceback
        logger.error(traceback.format_exc())


def stats_cache_update_job():
    """定时更新统计缓存"""
    if update_all_stats_cache is None:
        logger.warning("统计缓存更新模块未加载，跳过")
        return
    
    try:
        logger.info("=" * 80)
        logger.info("开始更新统计缓存")
        logger.info("=" * 80)
        
        result = update_all_stats_cache()
        logger.info(f"更新结果: 总耗时 {result.get('elapsed', 0):.2f} 秒")
        
        logger.info("统计缓存更新完成")
        
    except Exception as e:
        logger.error(f"统计缓存更新失败: {e}")
        import traceback
        logger.error(traceback.format_exc())


# 配置参数
EXECUTION_HISTORY_COUNT = 20  # 每个版本查询的最近任务数
EXECUTION_HISTORY_PARALLEL_WORKERS = 5  # 并行获取任务数据的线程数
DEFAULT_KEEP_EXECUTION_COUNT = 20  # script_executions表默认保留记录数


def _fetch_task_scripts(itc_api, task, get_china_now, timestamp_to_china_time):
    """获取单个任务的脚本列表（用于并行调用）"""
    task_id = task['id']
    created_at = get_china_now()
    if 'createTime' in task and task['createTime']:
        try:
            created_at = timestamp_to_china_time(task['createTime'])
            if not created_at:
                created_at = get_china_now()
        except Exception:
            pass
    
    script_list = itc_api.get_task_scripts(task_id)
    return task_id, created_at, script_list


def sync_combined_job(history_count=EXECUTION_HISTORY_COUNT, keep_execution_count=DEFAULT_KEEP_EXECUTION_COUNT):
    """合并同步任务 - 一次获取数据，同时写入两个表
    
    script_executions表：保留最近N条记录（需清理）
    script_executions_history表：无限制（不清理，用于历史分析）
    
    Args:
        history_count: 每个版本查询的最近任务数，默认20个
        keep_execution_count: script_executions表保留记录数，默认20条
    """
    from app import app
    from models import db, TestScript, ScriptExecution, ScriptExecutionHistory
    from datetime import datetime
    from collections import defaultdict
    from timezone_utils import get_china_now, timestamp_to_china_time
    from sqlalchemy import text  # 统一在函数开头导入，避免作用域问题
    import sys
    import os
    
    # 导入ITC API
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    try:
        from itcApi import itcTaskOperation
        from itc_query import ITCQuery
        itc_api = itcTaskOperation()
        itc_query = ITCQuery()
    except ImportError:
        logger.error("ITC API导入失败，跳过同步")
        return
    
    try:
        logger.info(f"开始同步 (查询{history_count}个任务, script_executions保留{keep_execution_count}条)")
        
        with app.app_context():
            configs = get_all_configs()
            
            # 遍历每个配置进行同步
            for idx, config in enumerate(configs, 1):
                try:
                    version = config['version']
                    name = config.get('name', version)
                    task_patterns = config['task_patterns']
                    recent_count = config.get('history_count', history_count)  # 历史同步使用 history_count，默认20
                    skip_log_fetch = config.get('skip_log_fetch', True)  # 跳过日志获取以提升性能
                    
                    logger.info(f"[{idx}/{len(configs)}] {name} ({version}) - 查询{recent_count}个任务")
                    
                    # 【性能优化】预加载当前版本的所有脚本到内存
                    # 优先匹配active状态，避免同步到deleted脚本
                    # 注意：只使用精确匹配（SVN路径、脚本名），不使用basename模糊匹配
                    # 使用原生SQL查询只加载需要的字段，减少内存占用
                    # 注意：text在函数开头已导入，这里不再重复导入（避免作用域问题）
                    scripts_sql = text("""
                        SELECT id, script_name, script_path, svn_status
                        FROM test_scripts WHERE version = :version
                    """)
                    all_version_scripts = db.session.execute(scripts_sql, {'version': version}).all()
                    
                    script_name_map = defaultdict(list)  # script_name -> [脚本信息列表]
                    script_name_deleted_map = defaultdict(list)  # script_name -> [deleted脚本列表]
                    script_path_map = {}  # script_path (SVN路径) -> 脚本信息（优先active）
                    script_path_deleted_map = {}  # script_path -> deleted脚本信息（备用）
                    
                    for s in all_version_scripts:
                        # 创建轻量级字典对象
                        script_info = {
                            'id': s.id,
                            'script_name': s.script_name,
                            'script_path': s.script_path,
                            'svn_status': s.svn_status
                        }
                        
                        if s.svn_status == 'active':
                            # active脚本优先
                            script_name_map[s.script_name].append(script_info)
                            # SVN路径映射（用于精确匹配同名脚本）- 标准化域名
                            if s.script_path:
                                normalized_path = normalize_svn_path(s.script_path)
                                script_path_map[normalized_path] = script_info
                        elif s.svn_status == 'deleted':
                            # deleted脚本存入备用map
                            script_name_deleted_map[s.script_name].append(script_info)
                            # SVN路径映射（备用）- 标准化域名
                            if s.script_path:
                                normalized_path = normalize_svn_path(s.script_path)
                                script_path_deleted_map[normalized_path] = script_info
                    
                    # 用于存储脚本的执行记录
                    script_executions_map = defaultdict(list)
                    svn_path_success = 0  # SVN路径获取成功数
                    svn_path_failed = 0   # SVN路径获取失败数
                    
                    # 遍历每个任务模式
                    for task_pattern in task_patterns:
                        try:
                            # 从ITC获取最近N次任务
                            task_list = itc_api.get_custom_task(task_pattern, pageSize=recent_count)
                            
                            if not task_list:
                                continue
                            
                            # 【性能优化】并行获取所有任务的脚本列表
                            from concurrent.futures import ThreadPoolExecutor, as_completed
                            
                            # 保持原始task_list的顺序（ITC API已按taskId降序返回）
                            task_order = {task['id']: idx for idx, task in enumerate(task_list)}
                            task_scripts_results = [None] * len(task_list)  # 按顺序存储结果
                            
                            with ThreadPoolExecutor(max_workers=EXECUTION_HISTORY_PARALLEL_WORKERS) as executor:
                                futures = {
                                    executor.submit(_fetch_task_scripts, itc_api, task, get_china_now, timestamp_to_china_time): task
                                    for task in task_list
                                }
                                for future in as_completed(futures):
                                    try:
                                        task_id, created_at, script_list = future.result()
                                        # 按原始顺序存储结果
                                        idx = task_order.get(task_id)
                                        if idx is not None:
                                            task_scripts_results[idx] = (task_id, created_at, script_list)
                                    except Exception as e:
                                        task = futures[future]
                                        logger.error(f"  任务{task['id']}获取失败: {e}")
                            
                            # 按原始顺序输出日志并处理结果
                            for result in task_scripts_results:
                                if result is None:
                                    continue
                                task_id, created_at, script_list = result
                                logger.info(f"  任务{task_id}: {len(script_list)}个脚本")
                            
                            # 处理所有任务的脚本
                            for result in task_scripts_results:
                                if result is None:
                                    continue
                                task_id, created_at, script_list = result
                                
                                # 获取任务的脚本根路径（用于构造SVN完整路径）
                                script_root_path = itc_query.get_task_script_root(task_id)
                                
                                for script in script_list:
                                    script_name = script['scriptName']
                                    
                                    # 获取SVN完整路径（用于精确匹配同名脚本）
                                    svn_path = itc_query.get_script_svn_path(script, script_root_path)
                                    
                                    # 统计SVN路径获取情况
                                    if svn_path:
                                        svn_path_success += 1
                                    else:
                                        svn_path_failed += 1
                                    
                                    # 跳过特定特性
                                    if '千行百业场景化验证' in script.get('featureName', ''):
                                        continue
                                    
                                    # 解析脚本状态
                                    result_type = script['resultTypeName']
                                    error_message = None
                                    
                                    if result_type == 'OK':
                                        status = 'OK'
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
                                        status = 'NOT SUPPORT'
                                    elif result_type == 'fail':
                                        status = 'NG'
                                        error_message = f"NG: {script.get('ngReason', '脚本执行失败')}"
                                    else:
                                        status = result_type
                                    
                                    # 解析执行时间
                                    execution_time = float(script.get('totalRunTime', 0))
                                    test_env_ip = script.get('executorIp') or script.get('deviceIp') or script.get('ip')
                                    
                                    # 解析执行时间戳
                                    executed_at = created_at
                                    if 'beginTime' in script and script['beginTime']:
                                        try:
                                            script_time = timestamp_to_china_time(script['beginTime'])
                                            if script_time:
                                                executed_at = script_time
                                        except Exception:
                                            pass
                                    elif 'endTime' in script and script['endTime']:
                                        try:
                                            script_time = timestamp_to_china_time(script['endTime'])
                                            if script_time:
                                                executed_at = script_time
                                        except Exception:
                                            pass
                                    
                                    if not executed_at:
                                        executed_at = get_china_now()
                                    
                                    # 构建执行记录
                                    execution_record = {
                                        'task_id': task_id,
                                        'status': status,
                                        'execution_time': execution_time,
                                        'error_message': error_message,
                                        'test_env_ip': test_env_ip,
                                        'executed_at': executed_at,
                                        'itc_script_id': str(script.get('id', '')),
                                        'itc_feature_id': str(script.get('featureId', '')),
                                        'itc_feature_name': script.get('featureName', ''),
                                        'itc_log_file': script.get('logFile', ''),
                                        'itc_executor': script.get('executor', ''),
                                        'itc_executor_ip': script.get('executorIp', ''),
                                        'itc_begin_time': script.get('beginTime'),
                                        'itc_end_time': script.get('endTime'),
                                        'itc_ng_reason': script.get('ngReason', ''),
                                        'itc_topo_file': script.get('topoFile'),
                                        'script_name': script_name,
                                        'svn_path': svn_path  # SVN完整路径（用于精确匹配）
                                    }
                                    
                                    # 使用SVN路径作为唯一key（优先），解决同名脚本问题
                                    script_key = svn_path if svn_path else script_name
                                    script_executions_map[script_key].append(execution_record)
                                    
                        except Exception as e:
                            logger.error(f"  处理任务模式 {task_pattern} 失败: {e}")
                            continue
                    
                    # 输出SVN路径获取统计
                    logger.info(f"  [{version}] SVN路径统计: 成功={svn_path_success}, 失败={svn_path_failed}, 总计={svn_path_success + svn_path_failed}")
                    
                    # 【性能优化】批量更新数据库 - 同时写入两个表
                    # 优化点1: 先收集所有需要处理的script_id
                    # 优化点2: 批量查询现有记录（一次查询代替N次查询）
                    # 优化点3: 批量commit（每100个脚本commit一次）
                    # 优化点4: 批量清理旧记录（一次SQL代替N次SQL）
                    
                    batch_size = 100  # 批量处理大小
                    history_synced = 0
                    exec_synced = 0
                    scripts_to_process = []  # 收集需要处理的脚本信息
                    
                    # Step 1: 收集所有需要处理的脚本及其ID
                    # 优先匹配active状态，避免同步到deleted脚本
                    svn_matched = 0  # SVN路径匹配成功数
                    name_matched = 0  # 脚本名匹配成功数
                    name_multi_matched = 0  # 脚本名多匹配数
                    not_matched = 0  # 未匹配数
                    
                    for script_key, executions in script_executions_map.items():
                        # 从executions中获取svn_path和script_name
                        script_name = executions[0].get('script_name', script_key)
                        svn_path = executions[0].get('svn_path')
                        
                        # 策略0: 优先使用SVN完整路径精确匹配（解决同名脚本问题）
                        db_script = None
                        if svn_path:
                            db_script = script_path_map.get(svn_path)
                            if db_script:
                                svn_matched += 1
                            elif not db_script:
                                deleted_script = script_path_deleted_map.get(svn_path)
                                if deleted_script:
                                    db_script = deleted_script
                                    svn_matched += 1
                                    logger.warning(f"脚本 {script_name} SVN路径 {svn_path} 只有deleted状态记录，继续同步")
                        
                        # 策略1: 精确匹配script_name（优先active）
                        if not db_script:
                            matched_scripts = script_name_map.get(script_name, [])
                            
                            if len(matched_scripts) == 1:
                                # 唯一匹配，正常处理
                                db_script = matched_scripts[0]
                                name_matched += 1
                            elif len(matched_scripts) > 1:
                                # 多个同名脚本，记录警告日志，使用第一个
                                matched_ids = [s['id'] for s in matched_scripts]
                                logger.warning(f"[同名脚本警告] ITC脚本 {script_name} 在版本 {version} 中有 {len(matched_scripts)} 个同名记录，script_ids={matched_ids}，使用id={matched_scripts[0]['id']}")
                                db_script = matched_scripts[0]
                                name_multi_matched += 1
                            else:
                                # active中没有找到，检查deleted的
                                matched_deleted = script_name_deleted_map.get(script_name, [])
                                if len(matched_deleted) == 1:
                                    db_script = matched_deleted[0]
                                    name_matched += 1
                                    logger.warning(f"脚本 {script_name} 只有deleted状态记录，继续同步")
                                elif len(matched_deleted) > 1:
                                    matched_ids = [s['id'] for s in matched_deleted]
                                    logger.warning(f"[同名脚本警告-Deleted] ITC脚本 {script_name} 在版本 {version} 中有 {len(matched_deleted)} 个deleted状态的同名记录，script_ids={matched_ids}，使用id={matched_deleted[0]['id']}")
                                    db_script = matched_deleted[0]
                                    name_multi_matched += 1
                                else:
                                    # 未找到匹配
                                    not_matched += 1
                        
                        if db_script:
                            scripts_to_process.append((db_script, script_name, executions))
                    
                    # 输出匹配统计
                    logger.info(f"  [{version}] 脚本匹配统计: SVN匹配={svn_matched}, 名称匹配={name_matched}, 多匹配={name_multi_matched}, 未匹配={not_matched}")
                    
                    if not scripts_to_process:
                        logger.info(f"  [{version}] 无匹配脚本，跳过")
                        continue
                    
                    # Step 2: 批量查询两个表的现有记录（一次查询代替N次查询）
                    script_ids = [s[0]['id'] for s in scripts_to_process]
                    
                    # 批量查询script_executions_history表
                    all_existing_history = ScriptExecutionHistory.query.filter(
                        ScriptExecutionHistory.script_id.in_(script_ids)
                    ).all()
                    # 构建 {script_id: {task_id_itc_script_id: record}} 的嵌套字典
                    history_map_by_script = defaultdict(dict)
                    for r in all_existing_history:
                        key = f"{r.task_id}_{r.itc_script_id or 'none'}"
                        history_map_by_script[r.script_id][key] = r
                    
                    # 批量查询script_executions表
                    all_existing_exec = ScriptExecution.query.filter(
                        ScriptExecution.script_id.in_(script_ids)
                    ).all()
                    # 构建 {script_id: {task_id: record}} 的嵌套字典
                    # 注意：script_executions表的唯一键是(script_id, task_id)，不包含itc_script_id
                    # 如果存在重复记录，保留executed_at最新的那条，删除其他的
                    exec_map_by_script = defaultdict(dict)
                    duplicate_records_to_delete = []  # 需要删除的重复记录
                    
                    for r in all_existing_exec:
                        script_id = r.script_id
                        task_id = r.task_id
                        
                        if task_id in exec_map_by_script[script_id]:
                            # 发现重复记录，比较executed_at，保留最新的
                            existing = exec_map_by_script[script_id][task_id]
                            if r.executed_at and existing.executed_at:
                                if r.executed_at > existing.executed_at:
                                    # 当前记录更新，旧记录需要删除
                                    duplicate_records_to_delete.append(existing)
                                    exec_map_by_script[script_id][task_id] = r
                                else:
                                    # 当前记录较旧，需要删除
                                    duplicate_records_to_delete.append(r)
                            else:
                                # 没有executed_at，保留id较大的（较新）
                                if r.id > existing.id:
                                    duplicate_records_to_delete.append(existing)
                                    exec_map_by_script[script_id][task_id] = r
                                else:
                                    duplicate_records_to_delete.append(r)
                        else:
                            exec_map_by_script[script_id][task_id] = r
                    
                    # 删除重复记录
                    if duplicate_records_to_delete:
                        logger.warning(f"  [{version}] 发现 {len(duplicate_records_to_delete)} 条重复记录，正在清理...")
                        for r in duplicate_records_to_delete:
                            db.session.delete(r)
                        db.session.commit()
                        logger.info(f"  [{version}] 已清理 {len(duplicate_records_to_delete)} 条重复记录")
                    
                    logger.info(f"  [{version}] 批量查询完成: history {len(all_existing_history)}条, exec {len(all_existing_exec)}条")
                    
                    # Step 3: 批量处理脚本（每batch_size个commit一次）
                    now = datetime.now()
                    scripts_need_cleanup = []  # 需要清理旧记录的脚本ID
                    
                    for idx, (script_info, script_name, executions) in enumerate(scripts_to_process):
                        try:
                            script_id = script_info['id']
                            
                            # 在需要更新时查询ORM对象（仅查询一次）
                            db_script = TestScript.query.get(script_id)
                            if not db_script:
                                logger.warning(f"脚本ID {script_id} 未找到，跳过")
                                continue
                            
                            history_map = history_map_by_script.get(script_id, {})
                            exec_map = exec_map_by_script.get(script_id, {})
                            new_exec_count = 0  # 该脚本新增的exec记录数
                            
                            for execution in executions:
                                task_id = execution['task_id']
                                # script_executions表按(script_id, task_id)作为唯一键
                                # 同一个脚本在同一个任务中只保留一条记录（最新的）
                                                            
                                # 1. 写入script_executions_history表（不限制，不清理）
                                # history表保留所有执行记录，按(task_id, itc_script_id)作为唯一键
                                hist_key = f"{task_id}_{execution.get('itc_script_id') or 'none'}"
                                hist_record = history_map.get(hist_key)
                                if hist_record:
                                    # 更新现有记录
                                    hist_record.status = execution['status']
                                    hist_record.execution_time = execution['execution_time']
                                    hist_record.error_message = execution.get('error_message')
                                    hist_record.test_env_ip = execution.get('test_env_ip')
                                    hist_record.executed_at = execution['executed_at']
                                    hist_record.itc_script_id = execution.get('itc_script_id')
                                    hist_record.itc_feature_id = execution.get('itc_feature_id')
                                    hist_record.itc_feature_name = execution.get('itc_feature_name')
                                    hist_record.itc_log_file = execution.get('itc_log_file')
                                    hist_record.itc_executor = execution.get('itc_executor')
                                    hist_record.itc_executor_ip = execution.get('itc_executor_ip')
                                    hist_record.itc_begin_time = execution.get('itc_begin_time')
                                    hist_record.itc_end_time = execution.get('itc_end_time')
                                    hist_record.itc_ng_reason = execution.get('itc_ng_reason')
                                    hist_record.itc_topo_file = execution.get('itc_topo_file')
                                    hist_record.synced_at = now
                                else:
                                    # 新增记录
                                    history = ScriptExecutionHistory(
                                        script_id=script_id,
                                        status=execution['status'],
                                        execution_time=execution['execution_time'],
                                        error_message=execution.get('error_message'),
                                        task_id=task_id,
                                        test_env_ip=execution.get('test_env_ip'),
                                        executed_at=execution['executed_at'],
                                        itc_script_id=execution.get('itc_script_id'),
                                        itc_feature_id=execution.get('itc_feature_id'),
                                        itc_feature_name=execution.get('itc_feature_name'),
                                        itc_log_file=execution.get('itc_log_file'),
                                        itc_executor=execution.get('itc_executor'),
                                        itc_executor_ip=execution.get('itc_executor_ip'),
                                        itc_begin_time=execution.get('itc_begin_time'),
                                        itc_end_time=execution.get('itc_end_time'),
                                        itc_ng_reason=execution.get('itc_ng_reason'),
                                        itc_topo_file=execution.get('itc_topo_file'),
                                        synced_at=now
                                    )
                                    db.session.add(history)
                                    history_synced += 1
                                                            
                                # 2. 写入script_executions表（使用upsert避免并发重复）
                                # 使用 INSERT ... ON DUPLICATE KEY UPDATE 确保并发安全
                                exec_record = exec_map.get(task_id)
                                if exec_record:
                                    # 已在exec_map中，说明数据库有记录，直接更新ORM对象
                                    exec_record.status = execution['status']
                                    exec_record.execution_time = execution['execution_time']
                                    exec_record.error_message = execution.get('error_message')
                                    exec_record.test_env_ip = execution.get('test_env_ip')
                                    exec_record.executed_at = execution['executed_at']
                                    exec_record.itc_script_id = execution.get('itc_script_id')
                                    exec_record.itc_feature_id = execution.get('itc_feature_id')
                                    exec_record.itc_feature_name = execution.get('itc_feature_name')
                                    exec_record.itc_log_file = execution.get('itc_log_file')
                                    exec_record.itc_executor = execution.get('itc_executor')
                                    exec_record.itc_executor_ip = execution.get('itc_executor_ip')
                                    exec_record.itc_begin_time = execution.get('itc_begin_time')
                                    exec_record.itc_end_time = execution.get('itc_end_time')
                                    exec_record.itc_ng_reason = execution.get('itc_ng_reason')
                                    exec_record.itc_topo_file = execution.get('itc_topo_file')
                                else:
                                    # 不在exec_map中，使用upsert插入（并发安全）
                                    upsert_sql = text("""
                                        INSERT INTO script_executions 
                                        (script_id, task_id, status, execution_time, error_message, 
                                         test_env_ip, executed_at, itc_script_id, itc_feature_id, 
                                         itc_feature_name, itc_log_file, itc_executor, itc_executor_ip,
                                         itc_begin_time, itc_end_time, itc_ng_reason, itc_topo_file)
                                        VALUES 
                                        (:script_id, :task_id, :status, :execution_time, :error_message,
                                         :test_env_ip, :executed_at, :itc_script_id, :itc_feature_id,
                                         :itc_feature_name, :itc_log_file, :itc_executor, :itc_executor_ip,
                                         :itc_begin_time, :itc_end_time, :itc_ng_reason, :itc_topo_file)
                                        ON DUPLICATE KEY UPDATE
                                            status = VALUES(status),
                                            execution_time = VALUES(execution_time),
                                            error_message = VALUES(error_message),
                                            test_env_ip = VALUES(test_env_ip),
                                            executed_at = VALUES(executed_at),
                                            itc_script_id = VALUES(itc_script_id),
                                            itc_feature_id = VALUES(itc_feature_id),
                                            itc_feature_name = VALUES(itc_feature_name),
                                            itc_log_file = VALUES(itc_log_file),
                                            itc_executor = VALUES(itc_executor),
                                            itc_executor_ip = VALUES(itc_executor_ip),
                                            itc_begin_time = VALUES(itc_begin_time),
                                            itc_end_time = VALUES(itc_end_time),
                                            itc_ng_reason = VALUES(itc_ng_reason),
                                            itc_topo_file = VALUES(itc_topo_file)
                                    """)
                                    db.session.execute(upsert_sql, {
                                        'script_id': script_id,
                                        'task_id': str(task_id),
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
                                    exec_synced += 1
                                    new_exec_count += 1
                            
                            # 更新test_scripts表的last_run字段
                            # 重要：需要同时查看数据库中已有的执行记录，取最新的时间
                            # 因为本次同步可能没有获取到最新的执行记录
                            if executions:
                                # 从本次同步获取的执行记录中找最新的
                                sync_latest = max(executions, key=lambda x: x['executed_at'])
                                sync_latest_at = sync_latest['executed_at']
                                sync_latest_time = sync_latest['execution_time']
                                
                                # 从数据库已有记录中找最新的
                                db_latest_at = None
                                db_latest_time = None
                                if exec_map:
                                    for key, exec_obj in exec_map.items():
                                        if exec_obj and exec_obj.executed_at:
                                            if db_latest_at is None or exec_obj.executed_at > db_latest_at:
                                                db_latest_at = exec_obj.executed_at
                                                db_latest_time = exec_obj.execution_time
                                
                                # 取两者中最新的时间
                                if db_latest_at and sync_latest_at:
                                    if db_latest_at > sync_latest_at:
                                        db_script.last_run = db_latest_at
                                        db_script.execution_time = db_latest_time
                                    else:
                                        db_script.last_run = sync_latest_at
                                        db_script.execution_time = sync_latest_time
                                elif db_latest_at:
                                    db_script.last_run = db_latest_at
                                    db_script.execution_time = db_latest_time
                                elif sync_latest_at:
                                    db_script.last_run = sync_latest_at
                                    db_script.execution_time = sync_latest_time
                            
                            # 如果有新增记录，该脚本需要清理旧记录
                            if new_exec_count > 0:
                                scripts_need_cleanup.append(script_id)
                            
                            # 批量commit（每batch_size个脚本commit一次）
                            if (idx + 1) % batch_size == 0:
                                db.session.commit()
                                logger.info(f"  [{version}] 已处理 {idx + 1}/{len(scripts_to_process)} 个脚本")
                        
                        except Exception as e:
                            logger.error(f"  处理脚本 {script_name} 失败: {e}")
                            continue
                    
                    # Step 4: 最终commit（处理剩余脚本）
                    db.session.commit()
                    
                    # Step 5: 批量清理script_executions表的旧记录
                    # 使用单次SQL批量清理，代替每个脚本单独清理
                    if scripts_need_cleanup:
                        # text已在函数开头导入，这里不重复导入
                        cleanup_ids_str = ','.join(map(str, scripts_need_cleanup))
                        
                        # 先找出要删除的execution_id
                        to_delete_ids_sql = text(f"""
                            SELECT id FROM (
                                SELECT id, script_id,
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions 
                                WHERE script_id IN ({cleanup_ids_str})
                            ) ranked
                            WHERE rn > {keep_execution_count}
                        """)
                        to_delete_result = db.session.execute(to_delete_ids_sql)
                        to_delete_ids = [row[0] for row in to_delete_result]
                        
                        if to_delete_ids:
                            to_delete_ids_str = ','.join(map(str, to_delete_ids))
                            
                            # 先删除ai_analysis_results中关联的记录（外键约束）
                            delete_ai_sql = text(f"""
                                DELETE FROM ai_analysis_results 
                                WHERE execution_id IN ({to_delete_ids_str})
                            """)
                            db.session.execute(delete_ai_sql)
                            
                            # 再删除script_executions记录
                            delete_exec_sql = text(f"""
                                DELETE FROM script_executions 
                                WHERE id IN ({to_delete_ids_str})
                            """)
                            db.session.execute(delete_exec_sql)
                            
                            db.session.commit()
                            logger.info(f"  [{version}] 批量清理完成: {len(scripts_need_cleanup)} 个脚本, 删除 {len(to_delete_ids)} 条执行记录")
                        else:
                            logger.info(f"  [{version}] 无需清理: {len(scripts_need_cleanup)} 个脚本都在保留范围内")
                    
                    logger.info(f"[{version}] 完成: executions新增{exec_synced}条, history新增{history_synced}条")
                except Exception as e:
                    logger.error(f"[{name}] 同步失败: {e}")
                    continue
            
            logger.info(f"同步完成: executions新增{exec_synced}条, history新增{history_synced}条")
            
            # 更新flaky脚本标记
            try:
                # text已在函数开头导入，这里不重复导入
                flaky_updated = 0
                flaky_total = 0
                for config in configs:
                    version = config['version']
                    # 使用UPDATE JOIN批量更新（MySQL兼容）
                    # 计算flaky状态（基于最近10次有效执行记录）
                    update_sql = text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            WITH recent_executions AS (
                                SELECT script_id, status,
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            )
                            SELECT 
                                ts2.id as script_id,
                                CASE 
                                    WHEN COUNT(re.status) >= 5 THEN 
                                        (SUM(CASE WHEN re.status = 'OK' THEN 1 ELSE 0 END) * 100.0 / COUNT(re.status))
                                    ELSE NULL
                                END as pass_rate
                            FROM test_scripts ts2
                            LEFT JOIN recent_executions re ON ts2.id = re.script_id AND re.rn <= 10
                            WHERE ts2.version = :version AND ts2.svn_status = 'active'
                            GROUP BY ts2.id
                        ) pr ON ts.id = pr.script_id
                        SET 
                            ts.is_flaky = CASE WHEN pr.pass_rate < 90 THEN 1 ELSE 0 END,
                            ts.pass_rate = pr.pass_rate
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                    """)
                    db.session.execute(update_sql, {'version': version})
                    db.session.commit()
                    
                    # 统计flaky数量
                    flaky_count = TestScript.query.filter_by(version=version, svn_status='active', is_flaky=True).count()
                    flaky_updated += 1
                    flaky_total += flaky_count
                    logger.info(f"[{version}] flaky标记更新完成: {flaky_count}个flaky脚本")
                
                logger.info(f"Flaky标记更新完成: 共{flaky_total}个flaky脚本")
            except Exception as e:
                logger.error(f"Flaky标记更新失败: {e}")
            
            # 按Flaky规则更新脚本状态
            try:
                logger.info("开始按Flaky规则更新脚本状态...")
                status_updated = 0
                for config in configs:
                    version = config['version']
                    # 批量更新脚本状态
                    # 1. 最近执行OK的脚本 → 设置为OK
                    db.session.execute(text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            SELECT script_id, status
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn = 1
                        ) latest ON ts.id = latest.script_id
                        SET ts.status = 'OK'
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                            AND latest.status = 'OK'
                    """), {'version': version})
                    
                    # 2. 非flaky脚本最近执行NG/ERROR → 设置为最近一次失败状态（NG或ERROR）
                    db.session.execute(text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            SELECT script_id, status
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn = 1
                        ) latest ON ts.id = latest.script_id
                        SET ts.status = latest.status
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                            AND latest.status IN ('NG', 'ERROR')
                            AND ts.is_flaky = 0
                    """), {'version': version})
                    
                    # 3. flaky脚本连续3次失败 → 设置为最近一次失败状态（NG或ERROR或NOT SUPPORT）
                    # NOT SUPPORT也计入失败状态
                    db.session.execute(text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            SELECT script_id, status
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn = 1
                        ) latest ON ts.id = latest.script_id
                        INNER JOIN (
                            SELECT script_id
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn <= 3
                            GROUP BY script_id
                            HAVING SUM(CASE WHEN status IN ('NG', 'ERROR', 'NOT SUPPORT') THEN 1 ELSE 0 END) >= 3
                                AND SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) = 0
                        ) ng3 ON ts.id = ng3.script_id
                        SET ts.status = latest.status
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                            AND ts.is_flaky = 1
                            AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                    """), {'version': version})
                    
                    # 4. flaky脚本最近3次有一次OK → 设置为OK（补充逻辑）
                    # 条件：Flaky脚本 + 最近一次NG/ERROR/NOT SUPPORT + 最近3次有一次OK
                    # 这是之前遗漏的场景：flaky脚本虽然最近一次失败，但最近3次有OK表现
                    # 注意：需要处理status为NULL的情况（NULL != 'OK'不返回TRUE）
                    db.session.execute(text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            SELECT script_id, status
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn = 1
                        ) latest ON ts.id = latest.script_id
                        INNER JOIN (
                            SELECT script_id
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn <= 3
                            GROUP BY script_id
                            HAVING SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) >= 1
                        ) ok3 ON ts.id = ok3.script_id
                        SET ts.status = 'OK'
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                            AND ts.is_flaky = 1
                            AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                            AND (ts.status IS NULL OR ts.status != 'OK')
                    """), {'version': version})
                    
                    # 5. flaky脚本兜底更新规则：无论满足什么条件，都更新为最新有效执行状态
                    # 这是flaky脚本的最终保障规则，确保状态总是最新的
                    # 注意：需要处理status为NULL的情况（NULL NOT IN (...)不返回TRUE）
                    db.session.execute(text("""
                        UPDATE test_scripts ts
                        INNER JOIN (
                            SELECT script_id, status
                            FROM (
                                SELECT script_id, status, 
                                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                                FROM script_executions
                                WHERE status != 'NOT TEST' AND status IS NOT NULL
                            ) ranked WHERE rn = 1
                        ) latest ON ts.id = latest.script_id
                        SET ts.status = latest.status
                        WHERE ts.version = :version AND ts.svn_status = 'active'
                            AND ts.is_flaky = 1
                            AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                            AND (ts.status IS NULL OR ts.status NOT IN ('OK', latest.status))
                    """), {'version': version})
                    
                    db.session.commit()
                    
                    # 统计结果
                    ok_count = TestScript.query.filter_by(version=version, svn_status='active', status='OK').count()
                    ng_count = TestScript.query.filter_by(version=version, svn_status='active', status='NG').count()
                    logger.info(f"[{version}] 状态更新完成: OK={ok_count}, NG={ng_count}")
                
                logger.info("脚本状态更新完成")
            except Exception as e:
                logger.error(f"脚本状态更新失败: {e}")
        
        logger.info("脚本执行历史同步完成")
        
    except Exception as e:
        logger.error(f"脚本执行历史同步失败: {e}")
        import traceback
        logger.error(traceback.format_exc())


def main():
    """启动调度器"""
    # 首次启动立即执行一次同步
    logger.info("首次启动，立即执行同步任务...")
    sync_combined_job()
    
    scheduler = BlockingScheduler()
    
    # 配置定时任务 - 每天凌晨5点执行合并同步（同时写入两个表）
    scheduler.add_job(
        sync_combined_job,
        CronTrigger(hour=5, minute=0),
        id='sync_combined',
        name='同步ITC执行结果(合并)',
        replace_existing=True
    )
    
    # 配置定时任务 - 每天上午9点刷新Gerrit状态
    if refresh_all_gerrit_status:
        scheduler.add_job(
            gerrit_refresh_job,
            CronTrigger(hour=9, minute=0),
            id='refresh_gerrit_status',
            name='刷新Gerrit评审状态',
            replace_existing=True
        )
    
    # 配置定时任务 - 每天23:55保存脚本状态历史（记录当天最后状态）
    scheduler.add_job(
        save_status_history_job,
        CronTrigger(hour=23, minute=55),
        id='save_status_history',
        name='保存脚本状态历史数据',
        replace_existing=True
    )
    
    # 配置定时任务 - 每小时更新统计缓存
    if update_all_stats_cache:
        scheduler.add_job(
            stats_cache_update_job,
            CronTrigger(minute=30),  # 每小时30分执行
            id='update_stats_cache',
            name='更新统计缓存',
            replace_existing=True
        )
    
    logger.info("\n" + "=" * 80)
    logger.info("调度器已启动")
    logger.info("定时任务配置:")
    logger.info("  - 每天凌晨5点自动同步ITC执行结果(合并: executions+history)")
    if refresh_all_gerrit_status:
        logger.info("  - 每天上午9点自动刷新Gerrit评审状态")
    logger.info("  - 每天23:55保存脚本状态历史")
    if update_all_stats_cache:
        logger.info("  - 每小时30分自动更新统计缓存")
    logger.info("  - 首次启动已完成同步")
    logger.info("按 Ctrl+C 停止调度器")
    logger.info("=" * 80 + "\n")
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("\n调度器已停止")

if __name__ == '__main__':
    main()