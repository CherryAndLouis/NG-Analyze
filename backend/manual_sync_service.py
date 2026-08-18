# -*- coding: UTF-8 -*-
"""
手动单任务同步服务 - 按具体ITC任务号同步执行结果

逻辑严格参照 scheduler.py 的 sync_combined_job 核心流程，
只处理单个 taskId，不碰自动同步代码。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
from datetime import datetime
from collections import defaultdict
from sqlalchemy import text

logger = logging.getLogger('manual_sync')
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(asctime)s - manual_sync - %(levelname)s - %(message)s'))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# SVN路径域名标准化 - 统一为10.153.3.214（与 scheduler.py 保持一致）
SVN_DOMAIN_MAPPING = {
    'h3cbj27-svn.h3c.com': '10.153.3.214',
    '10.153.3.214': '10.153.3.214',
}


def normalize_svn_path(svn_path):
    """标准化SVN路径，统一域名用于匹配"""
    if not svn_path:
        return svn_path
    for old_domain, new_domain in SVN_DOMAIN_MAPPING.items():
        if old_domain in svn_path:
            return svn_path.replace(old_domain, new_domain)
    return svn_path


def sync_single_itc_task(task_id, version, keep_execution_count=20):
    """
    同步单个ITC任务的脚本执行结果

    Args:
        task_id: ITC任务号（字符串）
        version: 版本号（用于匹配 test_scripts 表）
        keep_execution_count: script_executions 表保留最近N条，默认20

    Returns:
        dict: {success, task_id, version, total_scripts, matched, history_new, exec_new, cleaned, ok_count, ng_count}
    """
    logger.info(f"[手动同步] 开始同步任务 {task_id}, 版本 {version}, 保留{keep_execution_count}条")

    # 延迟导入（避免循环依赖）
    from app import app
    from models import db, TestScript, ScriptExecution, ScriptExecutionHistory
    from timezone_utils import get_china_now, timestamp_to_china_time
    from itcApi import itcTaskOperation
    from itc_query import ITCQuery

    # 初始化 ITC API
    try:
        itc_api = itcTaskOperation()
        itc_query = ITCQuery()
    except Exception as e:
        logger.error(f"[手动同步] 初始化ITC API失败: {e}")
        return {'success': False, 'error': f'初始化ITC API失败: {e}'}

    # 1. 获取脚本列表（已修复分页，能拿全）
    try:
        script_list = itc_api.get_task_scripts(task_id)
    except Exception as e:
        logger.error(f"[手动同步] 获取任务脚本失败: {e}")
        return {'success': False, 'error': f'获取任务脚本失败: {e}'}

    if not script_list:
        logger.error(f"[手动同步] 任务 {task_id} 无脚本数据或任务不存在")
        return {'success': False, 'error': f'任务 {task_id} 无脚本数据或任务不存在'}

    total_scripts = len(script_list)
    logger.info(f"[手动同步] 任务 {task_id} 获取到 {total_scripts} 个脚本")

    # 2. 获取任务根路径（用于构造 SVN 完整路径）
    script_root_path = itc_query.get_task_script_root(task_id)

    # 3. 获取任务创建时间（用作 executed_at 的兜底默认值）
    created_at = get_china_now()
    try:
        task_info = itc_api.get_task_byid(task_id)
        if task_info and task_info.get('createTime'):
            try:
                t = timestamp_to_china_time(task_info['createTime'])
                if t:
                    created_at = t
            except Exception:
                pass
    except Exception:
        pass

    with app.app_context():
        try:
            # 4. 预加载该 version 的所有 TestScript（构建匹配 map）
            scripts_sql = text("""
                SELECT id, script_name, script_path, svn_status
                FROM test_scripts WHERE version = :version
            """)
            all_version_scripts = db.session.execute(scripts_sql, {'version': version}).all()

            script_name_map = defaultdict(list)          # script_name -> [active脚本列表]
            script_name_deleted_map = defaultdict(list)  # script_name -> [deleted脚本列表]
            script_path_map = {}                          # SVN路径 -> active脚本信息
            script_path_deleted_map = {}                  # SVN路径 -> deleted脚本信息

            for s in all_version_scripts:
                script_info = {
                    'id': s.id,
                    'script_name': s.script_name,
                    'script_path': s.script_path,
                    'svn_status': s.svn_status
                }
                if s.svn_status == 'active':
                    script_name_map[s.script_name].append(script_info)
                    if s.script_path:
                        normalized = normalize_svn_path(s.script_path)
                        script_path_map[normalized] = script_info
                elif s.svn_status == 'deleted':
                    script_name_deleted_map[s.script_name].append(script_info)
                    if s.script_path:
                        normalized = normalize_svn_path(s.script_path)
                        script_path_deleted_map[normalized] = script_info

            active_count = sum(len(v) for v in script_name_map.values())
            deleted_count = sum(len(v) for v in script_name_deleted_map.values())
            logger.info(f"[手动同步] 版本 {version} 预加载 {len(all_version_scripts)} 个脚本 (active={active_count}, deleted={deleted_count})")

            # 5. 遍历脚本，构建 execution_record
            script_executions_map = defaultdict(list)
            svn_path_success = 0
            svn_path_failed = 0

            for script in script_list:
                script_name = script.get('scriptName', '')
                svn_path = itc_query.get_script_svn_path(script, script_root_path)

                if svn_path:
                    svn_path_success += 1
                else:
                    svn_path_failed += 1

                # 跳过特定特性
                if '千行百业场景化验证' in script.get('featureName', ''):
                    continue

                # 解析脚本状态（与 scheduler.py 完全一致）
                result_type = script.get('resultTypeName', '')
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

                execution_time = float(script.get('totalRunTime', 0))
                test_env_ip = script.get('executorIp') or script.get('deviceIp') or script.get('ip')

                # 解析执行时间戳
                executed_at = created_at
                if script.get('beginTime'):
                    try:
                        t = timestamp_to_china_time(script['beginTime'])
                        if t:
                            executed_at = t
                    except Exception:
                        pass
                elif script.get('endTime'):
                    try:
                        t = timestamp_to_china_time(script['endTime'])
                        if t:
                            executed_at = t
                    except Exception:
                        pass
                if not executed_at:
                    executed_at = get_china_now()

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
                    'svn_path': svn_path
                }

                script_key = svn_path if svn_path else script_name
                script_executions_map[script_key].append(execution_record)

            logger.info(f"[手动同步] SVN路径统计: 成功={svn_path_success}, 失败={svn_path_failed}")

            # 6. 脚本匹配（SVN路径优先 → 脚本名 active → 脚本名 deleted）
            scripts_to_process = []
            svn_matched = 0
            name_matched = 0
            name_multi_matched = 0
            not_matched = 0

            for script_key, executions in script_executions_map.items():
                script_name = executions[0].get('script_name', script_key)
                svn_path = executions[0].get('svn_path')

                db_script = None
                # 策略0: SVN路径精确匹配
                if svn_path:
                    db_script = script_path_map.get(svn_path)
                    if db_script:
                        svn_matched += 1
                    else:
                        deleted_script = script_path_deleted_map.get(svn_path)
                        if deleted_script:
                            db_script = deleted_script
                            svn_matched += 1
                            logger.warning(f"[手动同步] 脚本 {script_name} SVN路径只有deleted记录，继续同步")

                # 策略1: 脚本名匹配
                if not db_script:
                    matched_scripts = script_name_map.get(script_name, [])
                    if len(matched_scripts) == 1:
                        db_script = matched_scripts[0]
                        name_matched += 1
                    elif len(matched_scripts) > 1:
                        logger.warning(f"[手动同步] [同名脚本警告] {script_name} 有 {len(matched_scripts)} 个同名记录，使用id={matched_scripts[0]['id']}")
                        db_script = matched_scripts[0]
                        name_multi_matched += 1
                    else:
                        matched_deleted = script_name_deleted_map.get(script_name, [])
                        if len(matched_deleted) == 1:
                            db_script = matched_deleted[0]
                            name_matched += 1
                            logger.warning(f"[手动同步] 脚本 {script_name} 只有deleted状态记录，继续同步")
                        elif len(matched_deleted) > 1:
                            logger.warning(f"[手动同步] [同名脚本警告-Deleted] {script_name} 有 {len(matched_deleted)} 个deleted同名记录，使用id={matched_deleted[0]['id']}")
                            db_script = matched_deleted[0]
                            name_multi_matched += 1
                        else:
                            not_matched += 1

                if db_script:
                    scripts_to_process.append((db_script, script_name, executions))

            matched = len(scripts_to_process)
            logger.info(f"[手动同步] 脚本匹配统计: SVN匹配={svn_matched}, 名称匹配={name_matched}, 多匹配={name_multi_matched}, 未匹配={not_matched}, 已匹配={matched}")

            if not scripts_to_process:
                logger.info(f"[手动同步] 无匹配脚本，同步结束")
                return {
                    'success': True, 'task_id': task_id, 'version': version,
                    'total_scripts': total_scripts, 'matched': 0,
                    'history_new': 0, 'exec_new': 0, 'cleaned': 0,
                    'ok_count': 0, 'ng_count': 0, 'message': '无匹配脚本'
                }

            # 7. 批量查询两表现有记录 + 重复记录清理
            script_ids = [s[0]['id'] for s in scripts_to_process]

            all_existing_history = ScriptExecutionHistory.query.filter(
                ScriptExecutionHistory.script_id.in_(script_ids)
            ).all()
            history_map_by_script = defaultdict(dict)
            for r in all_existing_history:
                key = f"{r.task_id}_{r.itc_script_id or 'none'}"
                history_map_by_script[r.script_id][key] = r

            all_existing_exec = ScriptExecution.query.filter(
                ScriptExecution.script_id.in_(script_ids)
            ).all()
            exec_map_by_script = defaultdict(dict)
            duplicate_records_to_delete = []

            for r in all_existing_exec:
                sid = r.script_id
                tid = r.task_id
                if tid in exec_map_by_script[sid]:
                    existing = exec_map_by_script[sid][tid]
                    if r.executed_at and existing.executed_at:
                        if r.executed_at > existing.executed_at:
                            duplicate_records_to_delete.append(existing)
                            exec_map_by_script[sid][tid] = r
                        else:
                            duplicate_records_to_delete.append(r)
                    else:
                        if r.id > existing.id:
                            duplicate_records_to_delete.append(existing)
                            exec_map_by_script[sid][tid] = r
                        else:
                            duplicate_records_to_delete.append(r)
                else:
                    exec_map_by_script[sid][tid] = r

            if duplicate_records_to_delete:
                logger.warning(f"[手动同步] 发现 {len(duplicate_records_to_delete)} 条重复记录，正在清理...")
                for r in duplicate_records_to_delete:
                    db.session.delete(r)
                db.session.commit()
                logger.info(f"[手动同步] 已清理 {len(duplicate_records_to_delete)} 条重复记录")

            # 8. 批量 upsert（每 batch_size 个脚本 commit 一次）
            batch_size = 100
            history_synced = 0
            exec_synced = 0
            now = datetime.now()
            scripts_need_cleanup = []

            for idx, (script_info, script_name, executions) in enumerate(scripts_to_process):
                try:
                    script_id = script_info['id']
                    db_script = TestScript.query.get(script_id)
                    if not db_script:
                        logger.warning(f"[手动同步] 脚本ID {script_id} 未找到，跳过")
                        continue

                    history_map = history_map_by_script.get(script_id, {})
                    exec_map = exec_map_by_script.get(script_id, {})
                    new_exec_count = 0

                    for execution in executions:
                        tid_val = execution['task_id']

                        # 8.1 写入 script_executions_history 表（不清理，按 task_id+itc_script_id 唯一键）
                        hist_key = f"{tid_val}_{execution.get('itc_script_id') or 'none'}"
                        hist_record = history_map.get(hist_key)
                        if hist_record:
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
                            history = ScriptExecutionHistory(
                                script_id=script_id, status=execution['status'],
                                execution_time=execution['execution_time'],
                                error_message=execution.get('error_message'),
                                task_id=tid_val,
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

                        # 8.2 写入 script_executions 表（按 script_id+task_id 唯一键，INSERT...ON DUPLICATE KEY UPDATE）
                        exec_record = exec_map.get(tid_val)
                        if exec_record:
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
                                'script_id': script_id, 'task_id': str(tid_val),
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

                    # 8.3 更新 TestScript.last_run（取本次同步和DB已有记录中最新的）
                    if executions:
                        sync_latest = max(executions, key=lambda x: x['executed_at'])
                        sync_latest_at = sync_latest['executed_at']
                        sync_latest_time = sync_latest['execution_time']
                        db_latest_at = None
                        db_latest_time = None
                        if exec_map:
                            for key, exec_obj in exec_map.items():
                                if exec_obj and exec_obj.executed_at:
                                    if db_latest_at is None or exec_obj.executed_at > db_latest_at:
                                        db_latest_at = exec_obj.executed_at
                                        db_latest_time = exec_obj.execution_time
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

                    # 有新增记录的脚本需要清理
                    if new_exec_count > 0:
                        scripts_need_cleanup.append(script_id)

                    if (idx + 1) % batch_size == 0:
                        db.session.commit()
                        logger.info(f"[手动同步] 已处理 {idx + 1}/{len(scripts_to_process)} 个脚本")

                except Exception as e:
                    logger.error(f"[手动同步] 处理脚本 {script_name} 失败: {e}")
                    continue

            # 9. 最终 commit
            db.session.commit()
            logger.info(f"[手动同步] 数据写入完成: history新增{history_synced}条, exec新增{exec_synced}条")

            # 10. 清理 script_executions 表（保留最近 keep_execution_count 条）
            cleaned = 0
            if scripts_need_cleanup:
                cleanup_ids_str = ','.join(map(str, scripts_need_cleanup))
                to_delete_ids_sql = text(f"""
                    SELECT id FROM (
                        SELECT id, script_id,
                               ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                        FROM script_executions
                        WHERE script_id IN ({cleanup_ids_str})
                    ) ranked
                    WHERE rn > {keep_execution_count}
                """)
                to_delete_ids = [row[0] for row in db.session.execute(to_delete_ids_sql)]

                if to_delete_ids:
                    to_delete_ids_str = ','.join(map(str, to_delete_ids))
                    # 先删除 ai_analysis_results 外键记录
                    db.session.execute(text(f"DELETE FROM ai_analysis_results WHERE execution_id IN ({to_delete_ids_str})"))
                    # 再删除 script_executions 记录
                    db.session.execute(text(f"DELETE FROM script_executions WHERE id IN ({to_delete_ids_str})"))
                    db.session.commit()
                    cleaned = len(to_delete_ids)
                    logger.info(f"[手动同步] 清理完成: {len(scripts_need_cleanup)} 个脚本, 删除 {cleaned} 条执行记录")
                else:
                    logger.info(f"[手动同步] 无需清理: {len(scripts_need_cleanup)} 个脚本都在保留范围内")

            # 11. flaky 标记更新
            try:
                db.session.execute(text("""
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
                """), {'version': version})
                db.session.commit()
                flaky_count = TestScript.query.filter_by(version=version, svn_status='active', is_flaky=True).count()
                logger.info(f"[手动同步] flaky标记更新完成: {flaky_count}个flaky脚本")
            except Exception as e:
                logger.error(f"[手动同步] flaky标记更新失败: {e}")

            # 12. 脚本状态更新（5条规则）
            ok_count = 0
            ng_count = 0
            try:
                # 规则1: 最近执行OK → OK
                db.session.execute(text("""
                    UPDATE test_scripts ts
                    INNER JOIN (
                        SELECT script_id, status FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn = 1
                    ) latest ON ts.id = latest.script_id
                    SET ts.status = 'OK'
                    WHERE ts.version = :version AND ts.svn_status = 'active' AND latest.status = 'OK'
                """), {'version': version})

                # 规则2: 非flaky最近NG/ERROR → 最新失败状态
                db.session.execute(text("""
                    UPDATE test_scripts ts
                    INNER JOIN (
                        SELECT script_id, status FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn = 1
                    ) latest ON ts.id = latest.script_id
                    SET ts.status = latest.status
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                        AND latest.status IN ('NG', 'ERROR') AND ts.is_flaky = 0
                """), {'version': version})

                # 规则3: flaky连续3次失败
                db.session.execute(text("""
                    UPDATE test_scripts ts
                    INNER JOIN (
                        SELECT script_id, status FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn = 1
                    ) latest ON ts.id = latest.script_id
                    INNER JOIN (
                        SELECT script_id FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn <= 3
                        GROUP BY script_id
                        HAVING SUM(CASE WHEN status IN ('NG', 'ERROR', 'NOT SUPPORT') THEN 1 ELSE 0 END) >= 3
                            AND SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) = 0
                    ) ng3 ON ts.id = ng3.script_id
                    SET ts.status = latest.status
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                        AND ts.is_flaky = 1 AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                """), {'version': version})

                # 规则4: flaky最近3次有一次OK → OK
                db.session.execute(text("""
                    UPDATE test_scripts ts
                    INNER JOIN (
                        SELECT script_id, status FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn = 1
                    ) latest ON ts.id = latest.script_id
                    INNER JOIN (
                        SELECT script_id FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn <= 3
                        GROUP BY script_id
                        HAVING SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) >= 1
                    ) ok3 ON ts.id = ok3.script_id
                    SET ts.status = 'OK'
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                        AND ts.is_flaky = 1 AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                        AND (ts.status IS NULL OR ts.status != 'OK')
                """), {'version': version})

                # 规则5: flaky兜底
                db.session.execute(text("""
                    UPDATE test_scripts ts
                    INNER JOIN (
                        SELECT script_id, status FROM (
                            SELECT script_id, status,
                                   ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                            FROM script_executions WHERE status != 'NOT TEST' AND status IS NOT NULL
                        ) ranked WHERE rn = 1
                    ) latest ON ts.id = latest.script_id
                    SET ts.status = latest.status
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                        AND ts.is_flaky = 1 AND latest.status IN ('NG', 'ERROR', 'NOT SUPPORT')
                        AND (ts.status IS NULL OR ts.status NOT IN ('OK', latest.status))
                """), {'version': version})

                db.session.commit()
                ok_count = TestScript.query.filter_by(version=version, svn_status='active', status='OK').count()
                ng_count = TestScript.query.filter_by(version=version, svn_status='active', status='NG').count()
                logger.info(f"[手动同步] 状态更新完成: OK={ok_count}, NG={ng_count}")
            except Exception as e:
                logger.error(f"[手动同步] 状态更新失败: {e}")

            result = {
                'success': True, 'task_id': task_id, 'version': version,
                'total_scripts': total_scripts, 'matched': matched,
                'history_new': history_synced, 'exec_new': exec_synced,
                'cleaned': cleaned, 'ok_count': ok_count, 'ng_count': ng_count
            }
            logger.info(f"[手动同步] 同步完成: {result}")
            return result

        except Exception as e:
            db.session.rollback()
            logger.error(f"[手动同步] 同步失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {'success': False, 'error': str(e)}
