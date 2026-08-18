"""
自动重跑服务 - 专门用于重跑失败或未执行的脚本

功能特性:
1. 自动识别失败和未执行的脚本
2. 调用ITC API启动自动化任务
3. 定期查询任务执行结果
4. 超时保护机制
5. 自动重试机制
6. 任务状态追踪和日志记录
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from flask import Flask
from models import db, TestScript, ScriptExecution, RerunTask, RerunTaskScript
from config import Config
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import json
from itcApi import itcTaskOperation
from allNgRun import getScriptTaskId
import re

# 导入重跑配置
try:
    from rerun_config import (
        ITC_SUBMIT_API_URL,
        ITC_SUBMIT_PARAMS,
        ITC_RESPONSE_TASK_ID_KEY,
        CHECK_INTERVAL,
        TASK_TIMEOUT,
        MAX_RETRY_COUNT,
        MAX_CONCURRENT_TASKS,
        MIN_FAIL_RATE
    )
except ImportError:
    # 使用默认配置
    ITC_SUBMIT_API_URL = "http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/submit"
    ITC_SUBMIT_PARAMS = {
        "script_paths_key": "scriptPaths",
        "task_type_key": "taskType",
        "priority_key": "priority"
    }
    ITC_RESPONSE_TASK_ID_KEY = "taskId"
    CHECK_INTERVAL = 300
    TASK_TIMEOUT = 18000  # 5小时
    MAX_RETRY_COUNT = 3
    MAX_CONCURRENT_TASKS = 5
    MIN_FAIL_RATE = 0.5

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_rerun.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class AutoRerunService:
    """自动重跑服务"""
    
    def __init__(self, app=None):
        self.app = app
        self.scheduler = BackgroundScheduler()
        
        # 初始化ITC API操作类
        self.itc_api = itcTaskOperation()
        
        # 从配置文件加载配置
        self.itc_submit_url = ITC_SUBMIT_API_URL
        self.submit_params_config = ITC_SUBMIT_PARAMS
        self.response_task_id_key = ITC_RESPONSE_TASK_ID_KEY
        
        # 重跑配置
        self.check_interval = CHECK_INTERVAL
        self.task_timeout = TASK_TIMEOUT  # 固定5小时超时
        self.max_retry_count = MAX_RETRY_COUNT
        self.max_concurrent_tasks = MAX_CONCURRENT_TASKS
        self.min_fail_rate = MIN_FAIL_RATE
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """初始化Flask应用"""
        self.app = app
        with app.app_context():
            db.create_all()
    
    def get_failed_scripts(self, version: str = 'V9', min_fail_rate: float = None) -> List[Dict]:
        """
        获取需要重跑的失败脚本
        
        新策略：连续三次OK + 最近一次NG（重跑策略）
        
        判断逻辑：
        - 排除 NOT TEST 和 NULL 的无效记录后
        - 第1次（最近一次）状态为 NG 或 ERROR
        - 第2、3、4次（前三次有效执行）状态均为 pass 或 OK
        
        Args:
            version: 版本号
            min_fail_rate: 已废弃参数（保持接口兼容）
        
        Returns:
            脚本列表，包含脚本路径和相关信息
        """
        with self.app.app_context():
            from sqlalchemy import text
            
            # 使用SQL直接筛选符合条件的脚本
            # 注意：只查询 active 状态的脚本，排除 deleted
            sql = text("""
                WITH ranked AS (
                    SELECT se.script_id, se.status,
                           ROW_NUMBER() OVER (
                               PARTITION BY se.script_id
                               ORDER BY se.executed_at DESC
                           ) AS rn
                    FROM script_executions se
                    JOIN test_scripts ts ON se.script_id = ts.id
                    WHERE ts.version = :version
                      AND ts.svn_status = 'active'
                      AND se.status IS NOT NULL
                      AND se.status != 'NOT TEST'
                )
                SELECT script_id FROM ranked
                GROUP BY script_id
                HAVING
                    MAX(CASE WHEN rn = 1 AND status IN ('NG', 'fail', 'ERROR') THEN 1 ELSE 0 END) = 1
                    AND SUM(CASE WHEN rn IN (2, 3, 4) AND status IN ('pass', 'OK') THEN 1 ELSE 0 END) = 3
            """)
            
            rows = db.session.execute(sql, {'version': version}).fetchall()
            script_ids = [row[0] for row in rows]
            
            if not script_ids:
                logger.info("未找到符合条件的脚本（连续三次OK + 最近一次NG）")
                return []
            
            # 获取脚本详细信息
            scripts = TestScript.query.filter(
                TestScript.id.in_(script_ids),
                TestScript.script_path.isnot(None)
            ).all()
            
            result = []
            for script in scripts:
                result.append({
                    'script_id': script.id,
                    'script_name': script.script_name,
                    'script_path': script.script_path,
                    'fail_rate': 0.25,  # 1次NG / 4次执行
                    'fail_count': 1,
                    'total_count': 4
                })
            
            logger.info(f"找到 {len(result)} 个需要重跑的脚本（连续三次OK + 最近一次NG）")
            return result
    
    def get_recent_ng_but_prev_ok_scripts(self, version: str = 'V9') -> List[Dict]:
        """
        获取"最近一次NG，但前三次都是OK"的脚本（重跑策略）
        
        判断逻辑：
        - 排除 NOT TEST / NULL 的无效记录后
        - 第1次（最近一次）状态为 NG 或 fail
        - 第2、3、4次（前三次有效执行）状态均为 pass 或 OK
        
        Args:
            version: 版本号
        
        Returns:
            脚本信息列表
        """
        with self.app.app_context():
            from sqlalchemy import text
            sql = text("""
                WITH ranked AS (
                    SELECT se.script_id, se.status,
                        ROW_NUMBER() OVER (
                            PARTITION BY se.script_id
                            ORDER BY se.executed_at DESC
                        ) AS rn
                    FROM script_executions se
                    JOIN test_scripts ts ON se.script_id = ts.id
                    WHERE ts.version = :version
                      AND se.status IS NOT NULL
                      AND se.status != 'NOT TEST'
                )
                SELECT script_id FROM ranked
                GROUP BY script_id
                HAVING
                    MAX(CASE WHEN rn = 1 AND status IN ('NG', 'fail', 'ERROR') THEN 1 ELSE 0 END) = 1
                    AND SUM(CASE WHEN rn IN (2, 3, 4) AND status IN ('pass', 'OK') THEN 1 ELSE 0 END) = 3
            """)
            
            rows = db.session.execute(sql, {'version': version}).fetchall()
            script_ids = [r[0] for r in rows]
            
            if not script_ids:
                logger.info(f"未找到符合'最近一次NG前三次OK'策略的脚本 (version={version})")
                return []
            
            scripts = TestScript.query.filter(
                TestScript.id.in_(script_ids),
                TestScript.script_path.isnot(None)
            ).all()
            
            result = [{
                'script_id': s.id,
                'script_name': s.script_name,
                'script_path': s.script_path,
                'fail_rate': 0,
                'fail_count': 1,
                'total_count': 4
            } for s in scripts]
            
            logger.info(f"找到 {len(result)} 个'最近一次NG前三次OK'的脚本 (version={version})")
            return result
    
    def poll_and_update_rerun_results(self, rerun_task_id: int) -> Dict:
        """
        轮询ITC任务结果并更新数据库中的重跑结果
        
        Args:
            rerun_task_id: 重跑任务ID
        
        Returns:
            {'done': bool, 'passed': int, 'failed': int, 'pending': int}
        """
        with self.app.app_context():
            task = RerunTask.query.get(rerun_task_id)
            if not task:
                logger.error(f"重跑任务不存在: {rerun_task_id}")
                return {'done': False, 'error': '任务不存在'}
            
            if not task.itc_task_id:
                logger.warning(f"重跑任务 {rerun_task_id} 没有ITC任务ID，无法轮询")
                return {'done': False, 'error': '没有ITC任务ID'}
            
            # 支持多ITC任务（JSON数组存储）
            try:
                itc_task_ids = json.loads(task.itc_task_id)
                if not isinstance(itc_task_ids, list):
                    itc_task_ids = [str(task.itc_task_id)]
            except (json.JSONDecodeError, TypeError):
                itc_task_ids = [str(task.itc_task_id)]
            
            all_done = True
            total_pending = 0
            
            for itc_tid in itc_task_ids:
                try:
                    result = self.query_task_results(str(itc_tid))
                    if not result.get('success'):
                        all_done = False
                        continue
                    
                    scripts_data = result.get('scripts', [])
                    
                    for script_data in scripts_data:
                        script_name = script_data.get('scriptName', '')
                        
                        # 调试日志 - 打印ITC返回的原始数据
                        logger.info(f"ITC原始数据 - 脚本 {script_name}: {script_data}")
                        
                        # 找到对应的 RerunTaskScript 记录
                        task_script = RerunTaskScript.query.filter_by(
                            rerun_task_id=rerun_task_id
                        ).join(TestScript).filter(
                            TestScript.script_name == script_name
                        ).first()
                        
                        if not task_script:
                            logger.warning(f"未找到脚本记录: {script_name}")
                            continue
                        
                        # 直接存储ITC返回的所有原始字段
                        task_script.itc_script_id = str(script_data.get('id', ''))
                        task_script.itc_status = script_data.get('status')  # 1=待执行,2=执行中,3=执行完成
                        task_script.itc_result_type = script_data.get('resultType')  # 1=未执行,2=OK,3=NG,4=ERROR
                        task_script.itc_status_name = script_data.get('statusName') or script_data.get('scriptStatus')  # OK/NG/ERROR等
                        task_script.itc_ng_reason = script_data.get('ngReason', '') or ''
                        task_script.updated_at = datetime.now()
                        
                        # 判断执行状态：优先使用statusName，其次使用resultType
                        exec_status = script_data.get('status')
                        result_type = script_data.get('resultType')
                        status_name = script_data.get('statusName') or script_data.get('scriptStatus')
                        
                        # 标准化状态值函数
                        def normalize_status(status_val):
                            """将各种状态值统一为标准格式: OK/NG/ERROR"""
                            if not status_val:
                                return None
                            status_upper = str(status_val).upper().strip()
                            # 统一各种可能的状态值
                            if status_upper in ['OK', 'PASS', 'PASSED', 'SUCCESS']:
                                return 'OK'
                            elif status_upper in ['NG', 'FAIL', 'FAILED', 'FAILURE']:
                                return 'NG'
                            elif status_upper in ['ERROR', 'ERR', 'TIMEOUT']:
                                return 'ERROR'
                            return status_upper  # 保留原始值如果无法识别
                        
                        # 如果ITC返回了statusName，标准化后用作status
                        if status_name:
                            normalized_status = normalize_status(status_name)
                            task_script.status = normalized_status
                            task_script.rerun_result = normalized_status
                            task_script.rerun_result_at = datetime.now()
                            logger.info(f"脚本 {script_name} 状态标准化: {status_name} -> {normalized_status}")
                        # 如果resultType有值（不是1=未执行），根据resultType设置status
                        elif result_type is not None and result_type != 1:
                            result_map = {2: 'OK', 3: 'NG', 4: 'ERROR'}
                            status_value = result_map.get(result_type, 'UNKNOWN')
                            task_script.status = status_value
                            task_script.rerun_result = status_value
                            task_script.rerun_result_at = datetime.now()
                        else:
                            # 仍在执行中，不更新status，只记录pending
                            total_pending += 1
                            all_done = False
                            logger.info(f"脚本 {script_name} 仍在执行中")
                            continue
                        
                        # 同步更新 TestScript 冗余字段
                        test_script = TestScript.query.get(task_script.script_id)
                        if test_script:
                            test_script.last_rerun_result = task_script.status
                            test_script.last_rerun_at = datetime.now()
                            test_script.last_rerun_task_id = rerun_task_id
                        
                        # 如果重跑OK，同步到script_executions表
                        if task_script.status == 'OK':
                            self.sync_rerun_ok_to_executions(task_script, script_data, itc_tid)
                        
                        logger.info(f"脚本 {script_name} 状态已更新: status={task_script.status}")
                    
                except Exception as e:
                    logger.error(f"查询ITC任务 {itc_tid} 结果失败: {e}")
                    db.session.rollback()  # 发生异常时rollback，避免PendingRollbackError
                    all_done = False
            
            # 从数据库统计结果（避免重复计数）- 使用ITC原始状态
            total_passed = RerunTaskScript.query.filter(
                RerunTaskScript.rerun_task_id == rerun_task_id,
                RerunTaskScript.status == 'OK'
            ).count()
            
            total_failed = RerunTaskScript.query.filter(
                RerunTaskScript.rerun_task_id == rerun_task_id,
                RerunTaskScript.status.in_(['NG', 'ERROR'])
            ).count()
            
            # 更新重跑任务汇总统计
            task.passed_scripts = total_passed
            task.failed_scripts = total_failed
            task.completed_scripts = total_passed + total_failed
            task.updated_at = datetime.now()
            
            if all_done and total_pending == 0:
                task.status = 'completed'
                task.completed_at = datetime.now()
                logger.info(f"重跑任务 {rerun_task_id} 全部完成: 通过={total_passed}, 失败={total_failed}")
            
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                logger.error(f"保存重跑结果失败: {e}")
                return {'done': False, 'error': str(e)}
            
            # 按Flaky规则更新脚本状态（不依赖任务完成状态，只更新OK的脚本）
            try:
                self.update_script_status_by_flaky(rerun_task_id)
            except Exception as e:
                logger.error(f"Flaky状态更新失败: {e}")
            
            return {
                'done': all_done and total_pending == 0,
                'passed': total_passed,
                'failed': total_failed,
                'pending': total_pending
            }
    
    def sync_rerun_ok_to_executions(self, task_script, script_data, itc_task_id):
        """
        将重跑OK的脚本结果同步到script_executions表
        同一个ITC任务ID不重复刷新
        """
        try:
            # 检查是否已存在相同的执行记录（同一个ITC任务ID）
            existing = ScriptExecution.query.filter_by(
                script_id=task_script.script_id,
                task_id=str(itc_task_id)
            ).first()
            
            if existing:
                logger.info(f"脚本 {task_script.script_id} 在任务 {itc_task_id} 中已有执行记录，跳过")
                return
            
            # 创建新的执行记录
            execution = ScriptExecution(
                script_id=task_script.script_id,
                status='OK',
                execution_time=0,  # 重跑记录可能没有执行时间
                task_id=str(itc_task_id),
                test_env_ip='',  # 可从script_data中获取如果有
                executed_at=datetime.now(),
                itc_script_id=str(script_data.get('id', '')),
                itc_feature_id=script_data.get('featureId'),
                itc_feature_name=script_data.get('featureName'),
                itc_log_file=script_data.get('logFile'),
                itc_executor=script_data.get('executor'),
                itc_executor_ip=script_data.get('executorIp'),
                itc_begin_time=script_data.get('beginTime'),
                itc_end_time=script_data.get('endTime'),
                itc_ng_reason=''  # OK状态没有NG原因
            )
            db.session.add(execution)
            
            # 同步更新test_scripts表
            test_script = TestScript.query.get(task_script.script_id)
            if test_script:
                # 不在这里设置status，由update_script_status_by_flaky统一处理
                test_script.last_run = datetime.now()
                test_script.execution_count = (test_script.execution_count or 0) + 1
                # 标记为重跑OK
                test_script.last_rerun_result = 'OK'
                test_script.last_rerun_at = datetime.now()
            
            logger.info(f"脚本 {task_script.script_id} 重跑OK结果已同步到script_executions")
            
        except Exception as e:
            logger.error(f"同步重跑OK结果到script_executions失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def update_script_status_by_flaky(self, rerun_task_id: int):
        """
        按Flaky规则更新脚本状态
        
        Args:
            rerun_task_id: 重跑任务ID
        
        规则：
        1. 本次运行OK → status='OK'
        2. 本次运行NG → status='NG'（NG独立处理）
        3. 本次运行ERROR → status='ERROR'（ERROR独立处理）
        4. flaky脚本连续3次NG → status='NG'
        5. flaky脚本非连续3次NG → 状态不变
        """
        from sqlalchemy import text
        
        with self.app.app_context():
            # 获取重跑任务中所有脚本
            task_scripts = RerunTaskScript.query.filter_by(rerun_task_id=rerun_task_id).all()
            script_ids = [ts.script_id for ts in task_scripts]
            
            if not script_ids:
                return
            
            logger.info(f"开始按Flaky规则更新{len(script_ids)}个脚本状态")
            
            # 获取每个脚本的最近执行记录和flaky状态
            scripts_data = db.session.execute(text("""
                SELECT 
                    ts.id as script_id,
                    ts.is_flaky,
                    ts.status as current_status,
                    latest.status as latest_status,
                    recent3.ng_count,
                    recent3.ok_count
                FROM test_scripts ts
                LEFT JOIN (
                    SELECT script_id, status,
                           ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                    FROM script_executions
                    WHERE status != 'NOT TEST' AND status IS NOT NULL
                ) latest ON ts.id = latest.script_id AND latest.rn = 1
                LEFT JOIN (
                    SELECT script_id,
                           SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as ng_count,
                           SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count
                    FROM (
                        SELECT script_id, status,
                               ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                        FROM script_executions
                        WHERE status != 'NOT TEST' AND status IS NOT NULL
                    ) ranked WHERE rn <= 3
                    GROUP BY script_id
                ) recent3 ON ts.id = recent3.script_id
                WHERE ts.id IN :script_ids
            """), {'script_ids': script_ids}).fetchall()
            
            # 只更新OK状态的脚本，失败情况不更新表项
            updated_count = 0
            for row in scripts_data:
                script_id = row[0]
                is_flaky = row[1] or 0
                current_status = row[2]
                latest_status = row[3]
                ng_count_3 = row[4] or 0
                ok_count_3 = row[5] or 0
                
                new_status = current_status  # 默认保持不变
                
                if latest_status:
                    if latest_status == 'OK':
                        new_status = 'OK'
                    elif latest_status == 'ERROR':
                        # ERROR独立处理，保持ERROR状态
                        new_status = 'ERROR'
                    elif latest_status == 'NG':
                        # NG独立处理
                        # flaky脚本需要检查连续3次NG规则
                        if is_flaky:
                            if ng_count_3 >= 3:
                                new_status = 'NG'  # 连续3次NG
                            # else: 状态不变（保持current_status）
                        else:
                            # 非flaky脚本，NG直接更新
                            new_status = 'NG'
                
                if new_status != current_status:
                    db.session.execute(text("""
                        UPDATE test_scripts SET status = :status WHERE id = :id
                    """), {'status': new_status, 'id': script_id})
                    updated_count += 1
            
            db.session.commit()
            logger.info(f"Flaky状态更新完成: 更新了{updated_count}个脚本")
    
    def get_not_executed_scripts(self, version: str = 'V9') -> List[Dict]:
        """
        获取未执行的脚本
        
        Args:
            version: 版本号
        
        Returns:
            脚本列表
        """
        with self.app.app_context():
            # 查询没有执行记录或状态为空的脚本
            # 注意：只查询 active 状态的脚本，排除 deleted
            not_executed = TestScript.query.filter(
                TestScript.version == version,
                TestScript.svn_status == 'active',
                TestScript.script_path.isnot(None),
                db.or_(
                    TestScript.status.is_(None),
                    TestScript.status == '',
                    TestScript.execution_count == 0
                )
            ).all()
            
            result = [{
                'script_id': s.id,
                'script_name': s.script_name,
                'script_path': s.script_path,
                'fail_rate': 0,
                'fail_count': 0,
                'total_count': 0
            } for s in not_executed]
            
            logger.info(f"找到 {len(result)} 个未执行的脚本")
            return result
    
    def get_not_executed_3days_scripts(self, version: str = 'V9') -> List[Dict]:
        """
        获取超过三天未执行的脚本（不含暂不支持和Netconf）
        
        筛选条件：
        1. 最后执行时间在三天之前
        2. 排除状态为 "NOT SUPPORT" 的脚本
        3. 排除脚本名称包含 "Netconf" 或 "netconf" 的脚本
        
        Args:
            version: 版本号
        
        Returns:
            脚本列表
        """
        from datetime import datetime, timedelta
        
        with self.app.app_context():
            # 计算三天前的日期
            three_days_ago = datetime.now() - timedelta(days=3)
            
            # 查询超过三天未执行的脚本
            # 排除NOT SUPPORT状态和Netconf相关脚本
            # 注意：只查询 active 状态的脚本，排除 deleted
            scripts = TestScript.query.filter(
                TestScript.version == version,
                TestScript.svn_status == 'active',
                TestScript.script_path.isnot(None),
                TestScript.script_path != '',
                # 排除NOT SUPPORT状态
                TestScript.status != 'NOT SUPPORT',
                # 排除Netconf相关脚本
                db.not_(TestScript.script_name.ilike('%netconf%')),
                db.not_(TestScript.script_path.ilike('%netconf%')),
                # 最后执行时间在三天之前
                db.or_(
                    TestScript.last_run.is_(None),
                    TestScript.last_run < three_days_ago
                )
            ).all()
            
            result = [{
                'script_id': s.id,
                'script_name': s.script_name,
                'script_path': s.script_path,
                'last_run': s.last_run.strftime('%Y-%m-%d %H:%M:%S') if s.last_run else '从未执行',
                'days_since_run': (datetime.now() - s.last_run).days if s.last_run else None,
                'fail_rate': 0,
                'fail_count': 0,
                'total_count': 0
            } for s in scripts]
            
            logger.info(f"找到 {len(result)} 个超过三天未执行的脚本（已排除暂不支持和Netconf）")
            return result
    
    def _group_scripts_by_svn_base(self, script_paths: List[str]) -> Dict[str, List[str]]:
        """
        将脚本路径按SVN基础路径分组
        
        Args:
            script_paths: 完整脚本路径列表
            例如: ['http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9/WAN_QACL/.../test.py']
        
        Returns:
            分组后的字典，key为SVN基础路径，value为相对路径列表
            例如: {
                'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9/': 
                    ['WAN_QACL/.../test.py', ...]
            }
        """
        grouped = {}
        
        # SVN基础路径的正则模式
        # 匹配到 V9/08.simwarev9/ 或 确定性设计/V9/ 这样的路径
        base_pattern = re.compile(r'(http://[^/]+/[^/]+/[^/]+/[^/]+/[^/]+/)')
        
        for full_path in script_paths:
            match = base_pattern.match(full_path)
            if match:
                base_path = match.group(1)
                relative_path = full_path.replace(base_path, '')
                
                if base_path not in grouped:
                    grouped[base_path] = []
                grouped[base_path].append(relative_path)
            else:
                logger.warning(f"无法解析脚本路径的SVN基础路径: {full_path}")
        
        logger.info(f"脚本分组完成，共 {len(grouped)} 个SVN基础路径")
        for base, scripts in grouped.items():
            logger.debug(f"  {base}: {len(scripts)} 个脚本")
        
        return grouped
    
    def submit_rerun_task(self, script_paths: List[str], task_type: str = 'auto_rerun') -> Optional[List[str]]:
        """
        提交重跑任务到ITC - 使用allNgRun.py的getScriptTaskId接口
        
        Args:
            script_paths: 脚本完整路径列表
            task_type: 任务类型
        
        Returns:
            任务ID列表，失败返回None
        """
        if not script_paths:
            logger.warning("脚本路径列表为空，无法提交任务")
            return None
        
        try:
            logger.info(f"开始提交重跑任务，脚本数量: {len(script_paths)}")
            logger.debug(f"脚本路径示例: {script_paths[:3]}")
            
            # 将脚本路径按SVN基础路径分组
            # getScriptTaskId 接收 Dict[str, List[str]] 格式参数
            # 格式: {'http://10.153.3.214/.../V9/08.simwarev9/': ['WAN_QACL/.../test.py', ...]}
            svn_path_dict = self._group_scripts_by_svn_base(script_paths)
            
            if not svn_path_dict:
                logger.error("无法解析脚本路径的SVN基础路径")
                return None
            
            logger.info(f"脚本分组完成，共 {len(svn_path_dict)} 个SVN基础路径")
            for base, scripts in svn_path_dict.items():
                logger.info(f"  {base}: {len(scripts)} 个脚本")
            
            # 调用旧版本的 getScriptTaskId（Carbon协议）
            logger.info("调用 getScriptTaskId 接口（Carbon协议）...")
            task_ids = getScriptTaskId(svn_path_dict)
            
            logger.info(f"getScriptTaskId 返回结果: {task_ids}, 类型: {type(task_ids)}")
            
            if task_ids and len(task_ids) > 0:
                # 确保所有任务ID都是字符串
                task_ids = [str(tid) for tid in task_ids if tid]
                logger.info(f"任务提交成功，任务ID列表: {task_ids}")
                return task_ids
            else:
                logger.error(f"任务提交失败，未返回有效任务ID，返回值: {task_ids}")
                return None
                
        except Exception as e:
            logger.error(f"提交任务时发生异常: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def query_task_results(self, task_id: str) -> Dict:
        """
        查询任务执行结果 - 使用现有的itcApi
        
        Args:
            task_id: 任务ID
        
        Returns:
            任务结果字典
        """
        try:
            # 使用itcApi获取任务信息
            task_info = self.itc_api.get_task_byid(task_id)
            
            if not task_info:
                logger.error(f"查询任务信息失败，任务ID: {task_id}")
                return {'success': False, 'error': '任务不存在或查询失败'}
            
            # 获取任务脚本列表
            scripts = self.itc_api.get_task_scripts(task_id)
            
            if scripts is None:
                logger.error(f"查询任务脚本失败，任务ID: {task_id}")
                return {'success': False, 'error': '查询脚本列表失败'}
            
            # 统计结果
            total = len(scripts)
            
            # status: 1=待执行, 2=执行中, 3=执行完成
            # resultType: 1=未执行, 2=OK, 3=NG, 4=ERROR
            completed = sum(1 for s in scripts if s.get('status') == 3)
            passed = sum(1 for s in scripts if s.get('resultType') == 2)
            failed = sum(1 for s in scripts if s.get('resultType') in [3, 4])
            
            logger.info(f"任务 {task_id} 状态: 总数={total}, 完成={completed}, 通过={passed}, 失败={failed}")
            
            return {
                'success': True,
                'total': total,
                'completed': completed,
                'passed': passed,
                'failed': failed,
                'scripts': scripts,
                'task_info': task_info
            }
                
        except Exception as e:
            logger.error(f"查询任务结果时发生异常: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {'success': False, 'error': str(e)}
    
    def create_rerun_task(self, script_infos: List[Dict], task_type: str = 'failed') -> Optional[int]:
        """
        创建重跑任务记录
        
        Args:
            script_infos: 脚本信息列表
            task_type: 任务类型 (failed/not_executed)
        
        Returns:
            任务记录ID
        """
        with self.app.app_context():
            try:
                # 创建任务记录
                task = RerunTask(
                    task_type=task_type,
                    status='pending',
                    total_scripts=len(script_infos),
                    retry_count=0
                )
                db.session.add(task)
                db.session.flush()  # 获取任务ID
                
                # 创建脚本记录
                for info in script_infos:
                    script_record = RerunTaskScript(
                        rerun_task_id=task.id,
                        script_id=info['script_id'],
                        script_path=info['script_path'],
                        status='pending'
                    )
                    db.session.add(script_record)
                
                db.session.commit()
                logger.info(f"创建重跑任务记录，ID: {task.id}, 脚本数: {len(script_infos)}")
                return task.id
                
            except Exception as e:
                db.session.rollback()
                logger.error(f"创建重跑任务记录失败: {e}")
                return None
    
    def update_task_status(self, task_id: int, status: str, itc_task_ids: Optional[List[str]] = None):
        """更新任务状态"""
        try:
            task = RerunTask.query.get(task_id)
            if task:
                task.status = status
                task.updated_at = datetime.now()
                if itc_task_ids:
                    # 将多个任务ID存储为JSON字符串
                    task.itc_task_id = json.dumps(itc_task_ids)
                    logger.info(f"设置ITC任务IDs: {itc_task_ids}, JSON: {task.itc_task_id}")
                if status == 'completed':
                    task.completed_at = datetime.now()
                db.session.commit()
                logger.info(f"更新任务状态成功: {task_id} -> {status}, ITC任务IDs: {itc_task_ids}")
        except Exception as e:
            db.session.rollback()
            logger.error(f"更新任务状态失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def process_task_results(self, task_id: int, all_results: List[Dict]):
        """
        处理任务结果，更新数据库 - 支持多个ITC任务的结果
        
        Args:
            task_id: 重跑任务ID
            all_results: 多个ITC任务返回的结果列表
        """
        with self.app.app_context():
            try:
                task = RerunTask.query.get(task_id)
                if not task:
                    logger.error(f"任务不存在: {task_id}")
                    return
                
                # 合并所有任务的脚本结果和统计
                all_scripts = []
                total_completed = 0
                total_passed = 0
                total_failed = 0
                
                for results in all_results:
                    if results.get('success'):
                        scripts = results.get('scripts', [])
                        all_scripts.extend(scripts)
                        # 直接使用ITC返回的统计数据
                        total_completed += results.get('completed', 0)
                        total_passed += results.get('passed', 0)
                        total_failed += results.get('failed', 0)
                
                # 处理每个脚本的结果
                for script_data in all_scripts:
                    script_name = script_data.get('scriptName')
                    
                    # 查找对应的脚本记录
                    task_script = RerunTaskScript.query.filter_by(
                        rerun_task_id=task_id
                    ).join(TestScript).filter(
                        TestScript.script_name == script_name
                    ).first()
                    
                    if not task_script:
                        continue
                    
                    # 获取ITC返回的状态和结果
                    result_type = script_data.get('resultType')  # 1=未执行,2=OK,3=NG,4=ERROR
                    exec_status = script_data.get('status')      # 1=待执行,2=执行中,3=执行完成
                    
                    # 直接写入ITC返回的原始状态
                    # result_type: 1=未执行, 2=OK, 3=NG, 4=ERROR
                    # exec_status: 1=待执行, 2=执行中, 3=执行完成
                    status_map = {1: 'NOT TEST', 2: 'OK', 3: 'NG', 4: 'ERROR'}
                    task_script.status = status_map.get(result_type, 'UNKNOWN')
                    
                    # 只有执行完成的才写入重跑结果
                    if exec_status == 3:
                        task_script.rerun_result = status_map.get(result_type, 'UNKNOWN')
                        task_script.rerun_result_at = datetime.now()
                    
                    # 保存ITC返回的其他字段
                    task_script.itc_script_id = str(script_data.get('id', ''))
                    task_script.rerun_error_msg = script_data.get('ngReason', '') or script_data.get('errorMessage', '') or ''
                    task_script.updated_at = datetime.now()
                    
                    # 更新TestScript表（只有执行完成的才更新）
                    test_script = TestScript.query.get(task_script.script_id)
                    if test_script and exec_status == 3:
                        # 直接写入ITC返回的原始状态
                        itc_status = status_map.get(result_type, 'UNKNOWN')
                        
                        # 不在这里设置status，由update_script_status_by_flaky统一处理
                        test_script.last_run = datetime.now()
                        test_script.execution_time = script_data.get('totalRunTime')
                        
                        # 获取当前ITC任务ID
                        current_itc_task_id = script_data.get('taskId', '')
                        
                        # 创建执行记录
                        execution = ScriptExecution(
                            script_id=test_script.id,
                            status=itc_status,
                            execution_time=script_data.get('totalRunTime'),
                            task_id=str(current_itc_task_id),
                            itc_script_id=str(script_data.get('id')),
                            itc_feature_name=script_data.get('featureName'),
                            itc_log_file=script_data.get('logFile'),
                            itc_executor=script_data.get('executor'),
                            itc_executor_ip=script_data.get('executorIp'),
                            executed_at=datetime.now()
                        )
                        db.session.add(execution)
                        
                        # 自动清理：只保留最近10条记录
                        self._cleanup_old_executions(test_script.id, keep_count=10)
                
                # 更新任务统计（直接使用ITC返回的数据）
                task.completed_scripts = total_completed
                task.passed_scripts = total_passed
                task.failed_scripts = total_failed
                task.updated_at = datetime.now()
                
                db.session.commit()
                logger.info(f"任务结果已更新: {task_id}, 完成={total_completed}, 通过={total_passed}, 失败={total_failed}")
                
            except Exception as e:
                db.session.rollback()
                logger.error(f"处理任务结果失败: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
    def _cleanup_old_executions(self, script_id: int, keep_count: int = 10):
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
                logger.debug(f"清理脚本 {script_id} 的旧记录，删除 {len(executions_to_delete)} 条")
        except Exception as e:
            logger.warning(f"清理旧记录失败: {e}")
    
    def check_task_timeout(self, task_id: int) -> bool:
        """
        检查任务是否超时
        
        Args:
            task_id: 任务ID
        
        Returns:
            是否超时
        """
        with self.app.app_context():
            task = RerunTask.query.get(task_id)
            if not task:
                return False
            
            # 固定5小时超时（18000秒），不管脚本数量
            timeout_seconds = 18000  # 5小时 = 5 * 60 * 60
            elapsed = (datetime.now() - task.created_at).total_seconds()
            
            is_timeout = elapsed > timeout_seconds
            if is_timeout:
                logger.warning(f"任务超时: {task_id}, 已运行 {elapsed:.0f}秒 ({elapsed/3600:.1f}小时), 超时阈值 {timeout_seconds}秒 (5小时)")
            
            return is_timeout
    
    def handle_timeout_task(self, task_id: int):
        """
        处理超时任务 - 5小时后标记为失败
        
        Args:
            task_id: 任务ID
        """
        with self.app.app_context():
            try:
                task = RerunTask.query.get(task_id)
                if not task:
                    return
                
                # 将所有未完成的脚本（pending和running）标记为超时失败
                pending_scripts = RerunTaskScript.query.filter(
                    RerunTaskScript.rerun_task_id == task_id,
                    RerunTaskScript.status.in_(['pending', 'running'])
                ).all()
                
                timeout_count = 0
                for script in pending_scripts:
                    script.status = 'failed'  # 标记为失败，不仅是timeout
                    script.updated_at = datetime.now()
                    timeout_count += 1
                    
                    # 不再更新TestScript表的error_message
                    # 原因：会导致状态不一致（status=OK但error_message不为空）
                    # 重跑超时只记录到rerun_task_scripts表，由下次同步更新状态
                    # test_script = TestScript.query.get(script.script_id)
                    # if test_script:
                    #     test_script.error_message = '任务超时（5小时），未获取到执行结果'
                    #     test_script.last_run = datetime.now()
                
                # 更新任务状态为失败（不再重试）
                task.status = 'failed'
                task.completed_at = datetime.now()
                task.failed_scripts = (task.failed_scripts or 0) + timeout_count
                
                logger.warning(f"任务超时失败: {task_id}, 超时脚本数: {timeout_count}, 原因: 5小时内未完成")
                
                db.session.commit()
                
            except Exception as e:
                db.session.rollback()
                logger.error(f"处理超时任务失败: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
    def monitor_running_tasks(self):
        """监控正在运行的任务 - 支持多个ITC任务ID"""
        with self.app.app_context():
            try:
                # 查询正在运行的任务
                running_tasks = RerunTask.query.filter_by(status='running').all()
                
                for task in running_tasks:
                    logger.info(f"检查任务状态: {task.id}, ITC任务ID: {task.itc_task_id}")
                    
                    # 检查超时
                    if self.check_task_timeout(task.id):
                        self.handle_timeout_task(task.id)
                        continue
                    
                    # 查询任务结果 - 支持多个任务ID
                    if task.itc_task_id:
                        try:
                            # 解析任务ID列表
                            itc_task_ids = json.loads(task.itc_task_id)
                            if not isinstance(itc_task_ids, list):
                                itc_task_ids = [task.itc_task_id]
                        except:
                            # 兼容旧格式（单个任务ID字符串）
                            itc_task_ids = [task.itc_task_id]
                        
                        # 使用新的轮询方法更新结果
                        poll_result = self.poll_and_update_rerun_results(task.id)
                        
                        if poll_result.get('error'):
                            logger.error(f"轮询任务 {task.id} 结果失败: {poll_result['error']}")
                            continue
                        
                        # 检查是否所有任务都完成
                        if poll_result.get('done'):
                            logger.info(f"任务完成: {task.id}, 通过={poll_result['passed']}, 失败={poll_result['failed']}")
                
            except Exception as e:
                db.session.rollback()  # 发生异常时rollback，避免后续操作失败
                logger.error(f"监控任务时发生异常: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
    def process_retry_tasks(self):
        """处理需要重试的任务 - 支持多个ITC任务ID"""
        with self.app.app_context():
            try:
                retry_tasks = RerunTask.query.filter_by(status='retry_pending').all()
                
                for task in retry_tasks:
                    logger.info(f"重试任务: {task.id}, 重试次数: {task.retry_count}")
                    
                    # 获取失败和超时的脚本
                    failed_scripts = RerunTaskScript.query.filter(
                        RerunTaskScript.rerun_task_id == task.id,
                        RerunTaskScript.status.in_(['NG', 'ERROR', 'timeout'])
                    ).all()
                    
                    if not failed_scripts:
                        task.status = 'completed'
                        db.session.commit()
                        continue
                    
                    # 提取脚本路径
                    script_paths = [s.script_path for s in failed_scripts if s.script_path]
                    
                    if script_paths:
                        # 提交新任务 - 返回任务ID列表
                        itc_task_ids = self.submit_rerun_task(script_paths, 'retry')
                        
                        if itc_task_ids:
                            task.itc_task_id = json.dumps(itc_task_ids)
                            task.status = 'running'
                            
                            # 重置脚本状态
                            for script in failed_scripts:
                                script.status = 'pending'
                            
                            db.session.commit()
                            logger.info(f"重试任务已提交: {task.id}, ITC任务IDs: {itc_task_ids}")
                        else:
                            logger.error(f"重试任务提交失败: {task.id}")
                
            except Exception as e:
                db.session.rollback()
                logger.error(f"处理重试任务时发生异常: {e}")
    
    def start_rerun_job(self, version: str = 'V9', task_type: str = 'failed'):
        """
        启动重跑任务
        
        Args:
            version: 版本号
            task_type: 任务类型 (failed/not_executed/not_executed_3days/all)
        """
        logger.info("=" * 80)
        logger.info(f"启动重跑任务: 版本={version}, 类型={task_type}")
        logger.info("=" * 80)
        
        try:
            # 所有数据库操作都需要在app_context中
            with self.app.app_context():
                # 检查并发任务数
                running_count = RerunTask.query.filter_by(status='running').count()
                if running_count >= self.max_concurrent_tasks:
                    logger.warning(f"当前运行任务数({running_count})已达上限({self.max_concurrent_tasks})")
                    return
                
                # 获取需要重跑的脚本
                scripts_to_rerun = []
                
                if task_type in ['failed', 'all']:
                    failed_scripts = self.get_failed_scripts(version)
                    scripts_to_rerun.extend(failed_scripts)
                
                if task_type in ['not_executed', 'all']:
                    not_executed = self.get_not_executed_scripts(version)
                    scripts_to_rerun.extend(not_executed)
                
                # 新增：超过三天未执行的脚本（不含暂不支持和Netconf）
                if task_type == 'not_executed_3days':
                    not_executed_3days = self.get_not_executed_3days_scripts(version)
                    scripts_to_rerun.extend(not_executed_3days)
                
                if not scripts_to_rerun:
                    logger.info("没有需要重跑的脚本")
                    return
                
                # 创建任务记录
                task_id = self.create_rerun_task(scripts_to_rerun, task_type)
                if not task_id:
                    logger.error("创建任务记录失败")
                    return
            
            # 提取脚本路径
            script_paths = [s['script_path'] for s in scripts_to_rerun]
            
            # 提交到ITC - 返回任务ID列表（ITC API调用不需要app_context）
            itc_task_ids = self.submit_rerun_task(script_paths, f'auto_rerun_{task_type}')
            
            # 更新任务状态需要app_context
            with self.app.app_context():
                if itc_task_ids:
                    self.update_task_status(task_id, 'running', itc_task_ids)
                    logger.info(f"重跑任务已启动: 任务ID={task_id}, ITC任务IDs={itc_task_ids}")
                else:
                    self.update_task_status(task_id, 'failed')
                    logger.error("提交ITC任务失败")
        
        except Exception as e:
            logger.error(f"启动重跑任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def start_scheduler(self):
        """启动调度器"""
        # 添加监控任务 - 每5分钟检查一次
        self.scheduler.add_job(
            self.monitor_running_tasks,
            IntervalTrigger(seconds=self.check_interval),
            id='monitor_tasks',
            name='监控运行中的任务',
            replace_existing=True
        )
        
        # 添加重试任务处理 - 每10分钟检查一次
        self.scheduler.add_job(
            self.process_retry_tasks,
            IntervalTrigger(seconds=600),
            id='process_retry',
            name='处理重试任务',
            replace_existing=True
        )
        
        # Gerrit状态检查已由 scheduler.py 统一处理（每天上午9点）
        # 此处注释掉，避免重复调用和并发冲突
        # self.scheduler.add_job(
        #     self.check_gerrit_reviews,
        #     IntervalTrigger(seconds=1800),
        #     id='check_gerrit',
        #     name='检查Gerrit评审状态',
        #     replace_existing=True
        # )
        
        self.scheduler.start()
        logger.info("调度器已启动")
    
    def check_gerrit_reviews(self):
        """检查所有未完成的Gerrit评审状态"""
        with self.app.app_context():
            try:
                from models import NGFixed
                from gerrit_api import check_gerrit_review_status
                from datetime import datetime, timedelta
                
                # 查询有待检查Gerrit链接的记录（最近7天内，且状态不是approved的）
                since = datetime.now() - timedelta(days=7)
                pending_fixes = NGFixed.query.filter(
                    NGFixed.gerrit_change_id.isnot(None),
                    NGFixed.gerrit_status != 'approved',
                    NGFixed.fixed_at >= since
                ).all()
                
                logger.info(f"开始检查 {len(pending_fixes)} 个Gerrit评审状态")
                
                for fix in pending_fixes:
                    try:
                        # 添加请求间隔，避免触发Gerrit限流
                        import time
                        time.sleep(0.5)
                        
                        result = check_gerrit_review_status(fix.gerrit_change_id)
                        
                        # 检查是否成功获取状态
                        if not result.get('success', False):
                            logger.warning(f"Gerrit API调用失败 {fix.gerrit_change_id}，跳过更新，保留原状态")
                            continue
                        
                        # 更新数据库
                        fix.gerrit_status = result['status']
                        fix.gerrit_checked_at = result['checked_at']
                        
                        logger.info(f"Gerrit {fix.gerrit_change_id}: {result['status']} (ITC评分: {result['itc_score']})")
                        
                    except Exception as e:
                        logger.error(f"检查Gerrit {fix.gerrit_change_id} 失败: {e}")
                
                db.session.commit()
                logger.info("Gerrit评审状态检查完成")
                
            except Exception as e:
                logger.error(f"检查Gerrit评审状态任务失败: {e}")
                db.session.rollback()
    
    def stop_scheduler(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("调度器已停止")


def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    return app


if __name__ == '__main__':
    # 创建应用
    app = create_app()
    
    # 创建服务实例
    service = AutoRerunService(app)
    
    # 启动调度器
    service.start_scheduler()
    
    logger.info("\n" + "=" * 80)
    logger.info("自动重跑服务已启动")
    logger.info("配置信息:")
    logger.info(f"  - 查询间隔: {service.check_interval}秒")
    logger.info(f"  - 任务超时: {service.task_timeout}秒 ({service.task_timeout//3600}小时)")
    logger.info(f"  - 最大重试次数: {service.max_retry_count}")
    logger.info(f"  - 最大并发任务: {service.max_concurrent_tasks}")
    logger.info("按 Ctrl+C 停止服务")
    logger.info("=" * 80 + "\n")
    
    try:
        # 保持服务运行
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        logger.info("\n正在停止服务...")
        service.stop_scheduler()
        logger.info("服务已停止")
