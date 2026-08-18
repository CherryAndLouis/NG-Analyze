"""
任务管理API - 手动同步、重跑、AI分析
"""
from flask import Blueprint, jsonify, request
from models import db, TestScript, ScriptExecution, RerunTask, RerunTaskScript, NGAnalysis, ScriptAssignment, NGFixed
from datetime import datetime
from sqlalchemy import desc, distinct
import logging
import json
from pytestlog_error_nav import render_full_error_tree

task_mgmt_bp = Blueprint('task_mgmt', __name__, url_prefix='/api/task-management')
logger = logging.getLogger(__name__)


@task_mgmt_bp.route('/versions', methods=['GET'])
def get_versions():
    """
    获取数据库中所有的版本列表
    用于前端下拉框选择
    """
    try:
        # 查询所有不同的version
        versions = db.session.query(distinct(TestScript.version)).filter(
            TestScript.svn_status == 'active'
        ).all()
        version_list = [v[0] for v in versions if v[0]]
        # 排序，V开头的版本优先
        version_list.sort(key=lambda x: (0 if x.startswith('V') else 1, x), reverse=True)
        
        return jsonify({
            'success': True,
            'versions': version_list
        })
    except Exception as e:
        logger.error(f'获取版本列表失败: {e}')
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def get_log_content_for_ai(execution):
    """
    获取执行记录的日志内容用于AI分析
    
    Args:
        execution: ScriptExecution对象
    
    Returns:
        str: 日志内容文本，如果获取失败返回error_message
    """
    import requests
    import xml.etree.ElementTree as ET
    
    try:
        # 获取脚本对象来判断脚本类型
        script = execution.script
        if not script:
            logger.warning(f"执行记录 {execution.id} 没有关联的脚本")
            return execution.error_message or ''
        
        script_name = script.script_name or ''
        is_tcl = script_name.endswith('.tcl')
        
        print(f"\n{'='*60}")
        print(f"获取日志用于AI分析")
        print(f"脚本名称: {script_name}")
        print(f"是否TCL: {is_tcl}")
        print(f"itc_log_file: {execution.itc_log_file}")
        print(f"{'='*60}\n")
        
        if is_tcl and execution.itc_log_file:
            # TCL脚本：从itc_log_file获取XML日志
            log_url = execution.itc_log_file
            if not log_url.startswith('http'):
                log_url = f'http://{log_url}'
            
            print(f"获取TCL日志: {log_url}")
            logger.info(f"获取TCL日志用于AI分析: {log_url}")
            response = requests.get(log_url, timeout=10)
            
            print(f"TCL日志响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                # 先将响应内容解码为字符串
                try:
                    xml_content = response.content.decode('utf-8')
                except UnicodeDecodeError:
                    # 如果UTF-8解码失败，尝试GBK
                    xml_content = response.content.decode('gbk', errors='ignore')
                
                print(f"TCL日志长度: {len(xml_content)} 字符")
                
                # 直接返回XML内容，不需要解析
                if xml_content:
                    return xml_content
                else:
                    logger.warning("TCL日志为空")
                    print("TCL日志为空")
                    return execution.error_message or ''
            else:
                logger.warning(f"获取TCL日志失败: {response.status_code}")
                print(f"获取TCL日志失败: {response.status_code}")
                return execution.error_message or ''
        
        elif not is_tcl and execution.itc_feature_name and execution.task_id and execution.itc_script_id:
            # Python脚本：调用ITC日志API
            log_url = 'http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/log'
            params = {
                'module': execution.itc_feature_name,
                'taskId': execution.task_id,
                'scriptIds': execution.itc_script_id
            }
            
            logger.info(f"获取Python日志用于AI分析: {params}")
            response = requests.get(log_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # 处理不同的返回格式
                log_text = None
                if isinstance(data, dict):
                    # 字典格式: {"code": 200, "data": "..."}
                    if data.get('code') == 200 and data.get('data'):
                        log_text = data['data']
                elif isinstance(data, list):
                    # 列表格式: 直接是日志内容列表
                    if len(data) > 0:
                        # 将列表转换为字符串
                        log_text = '\n'.join(str(item) for item in data)
                elif isinstance(data, str):
                    # 字符串格式: 直接是日志内容
                    log_text = data
                
                if log_text and len(log_text.strip()) > 0:
                    # 使用完整错误导航树处理（去重、压缩重复日志）
                    tree_content, topo_info = render_full_error_tree(str(log_text), compress_retry=True)
                    parts = [tree_content]
                    if topo_info:
                        parts.append(topo_info)
                    return "\n\n".join(parts)
                else:
                    logger.warning("Python日志为空")
                    return execution.error_message or ''
            else:
                logger.warning(f"获取Python日志失败: {response.status_code}")
                return execution.error_message or ''
        
        else:
            # 没有日志信息，返回error_message
            logger.info(f"脚本 {script_name} 没有可用的日志信息，使用error_message")
            return execution.error_message or ''
    
    except Exception as e:
        logger.error(f"获取日志内容失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return execution.error_message or ''


@task_mgmt_bp.route('/sync', methods=['POST'])
def manual_sync():
    """
    手动同步ITC结果
    
    Body参数:
    - version: 版本号
    - task_patterns: 任务名称模式列表（可选）
    - recent_count: 同步最近N次任务（默认10）
    """
    data = request.json
    version = data.get('version', 'V9')
    task_patterns = data.get('task_patterns')
    recent_count = data.get('recent_count', 10)
    
    try:
        # 导入同步函数
        from sync_itc_results import sync_all_results
        
        # 执行同步
        logger.info(f"手动触发同步: version={version}, recent_count={recent_count}")
        
        # 在后台线程执行同步（避免阻塞）
        import threading
        sync_thread = threading.Thread(
            target=sync_all_results,
            args=(version, task_patterns, recent_count)
        )
        sync_thread.start()
        
        return jsonify({
            'success': True,
            'message': '同步任务已启动，请稍后查看结果'
        })
        
    except Exception as e:
        logger.error(f"手动同步失败: {e}")
        return jsonify({'error': str(e)}), 500


# 手动单任务同步状态（模块级，防并发 + 存结果）
_sync_status = {'running': False, 'last_result': None, 'last_task_id': None}


@task_mgmt_bp.route('/sync-single-task', methods=['POST'])
def sync_single_task():
    """
    按具体ITC任务号手动同步

    Body参数:
    - task_id: ITC任务号（必填）
    - version: 版本号（默认V9）
    """
    data = request.json or {}
    task_id = str(data.get('task_id', '')).strip()
    version = data.get('version', 'V9')

    if not task_id:
        return jsonify({'success': False, 'error': '任务号不能为空'}), 400

    # 防止并发：同一时间只允许一个手动单任务同步
    if _sync_status.get('running'):
        return jsonify({
            'success': False,
            'error': f"已有同步任务在执行（任务号: {_sync_status.get('last_task_id')}），请稍后再试"
        }), 409

    # 后台线程执行（避免阻塞请求）
    import threading

    def run_sync(tid, ver):
        _sync_status['running'] = True
        _sync_status['last_task_id'] = tid
        _sync_status['last_result'] = None
        try:
            from manual_sync_service import sync_single_itc_task
            result = sync_single_itc_task(tid, ver)
            _sync_status['last_result'] = result
        except Exception as e:
            logger.error(f"手动单任务同步异常: {e}", exc_info=True)
            _sync_status['last_result'] = {'success': False, 'error': str(e)}
        finally:
            _sync_status['running'] = False

    t = threading.Thread(target=run_sync, args=(task_id, version), daemon=True)
    t.start()

    return jsonify({
        'success': True,
        'message': f'已启动任务 {task_id} 的同步，版本 {version}，请稍后查看结果'
    })


@task_mgmt_bp.route('/sync-single-task/status', methods=['GET'])
def sync_single_task_status():
    """查询手动单任务同步状态（前端可轮询此接口判断同步是否完成）"""
    return jsonify({
        'running': _sync_status.get('running', False),
        'last_task_id': _sync_status.get('last_task_id'),
        'last_result': _sync_status.get('last_result')
    })


@task_mgmt_bp.route('/rerun/trigger', methods=['POST'])
def trigger_rerun():
    """
    手动触发重跑任务
    
    Body参数:
    - version: 版本号
    - task_type: 任务类型 (failed/not_executed/not_executed_3days/all)
        - failed: 重跑失败的脚本
        - not_executed: 重跑未执行的脚本
        - not_executed_3days: 重跑超过三天未执行的脚本（不含暂不支持和Netconf）
        - all: 重跑所有需要重跑的脚本
    - script_ids: 指定脚本ID列表（可选）
    - min_fail_rate: 最小失败率阈值（可选，默认0.5）
    """
    data = request.json
    version = data.get('version', 'V9')
    task_type = data.get('task_type', 'failed')
    script_ids = data.get('script_ids', [])
    min_fail_rate = data.get('min_fail_rate', 0.5)
    
    try:
        logger.info(f"手动触发重跑: version={version}, task_type={task_type}, min_fail_rate={min_fail_rate}")
        
        if script_ids:
            # 指定脚本重跑
            scripts = TestScript.query.filter(TestScript.id.in_(script_ids)).all()
            script_infos = [{
                'script_id': s.id,
                'script_name': s.script_name,
                'script_path': s.script_path,
                'fail_rate': 0,
                'fail_count': 0,
                'total_count': 0
            } for s in scripts if s.script_path]
        else:
            # 自动识别需要重跑的脚本
            from auto_rerun_service import AutoRerunService, create_app
            from app import app as flask_app
            service = AutoRerunService(flask_app)
            
            script_infos = []
            if task_type in ['failed', 'all']:
                failed = service.get_failed_scripts(version, min_fail_rate)
                script_infos.extend(failed)
            
            if task_type in ['not_executed', 'all']:
                not_executed = service.get_not_executed_scripts(version)
                script_infos.extend(not_executed)
            
            if task_type == 'not_executed_3days':
                # 获取超过三天未执行的脚本（不含暂不支持和Netconf）
                not_executed_3days = service.get_not_executed_3days_scripts(version)
                script_infos.extend(not_executed_3days)
        
        if not script_infos:
            logger.warning("没有找到需要重跑的脚本")
            return jsonify({'error': '没有需要重跑的脚本'}), 400
        
        logger.info(f"找到 {len(script_infos)} 个需要重跑的脚本")
        
        # 创建任务记录
        task = RerunTask(
            task_type=task_type,
            status='pending',
            total_scripts=len(script_infos),
            retry_count=0
        )
        db.session.add(task)
        db.session.flush()
        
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
        
        logger.info(f"重跑任务已创建: task_id={task.id}, scripts={len(script_infos)}")
        
        # 立即提交任务到ITC（同步执行，确保状态正确更新）
        try:
            from auto_rerun_service import AutoRerunService
            from flask import current_app
            service = AutoRerunService(current_app._get_current_object())
            
            # 提取脚本路径
            script_paths = [info['script_path'] for info in script_infos if info.get('script_path')]
            
            if script_paths:
                logger.info(f"开始提交任务到ITC，脚本数: {len(script_paths)}")
                # 提交到ITC
                itc_task_ids = service.submit_rerun_task(script_paths, f'manual_{task_type}')
                
                logger.info(f"submit_rerun_task 返回: {itc_task_ids}, 类型: {type(itc_task_ids)}")
                
                if itc_task_ids:
                    logger.info(f"更新任务状态: task_id={task.id}, itc_task_ids={itc_task_ids}")
                    service.update_task_status(task.id, 'running', itc_task_ids)
                    
                    # 验证更新
                    db.session.refresh(task)
                    logger.info(f"任务提交成功: task_id={task.id}, status={task.status}, itc_task_id={task.itc_task_id}")
                    
                    return jsonify({
                        'success': True,
                        'task_id': task.id,
                        'total_scripts': len(script_infos),
                        'itc_task_ids': itc_task_ids,
                        'message': '重跑任务已创建并成功提交到ITC'
                    })
                else:
                    logger.error(f"任务提交失败: task_id={task.id}, itc_task_ids为空")
                    service.update_task_status(task.id, 'failed')
                    return jsonify({
                        'success': False,
                        'task_id': task.id,
                        'error': 'ITC任务提交失败，未返回任务ID'
                    }), 500
            else:
                logger.error("没有有效的脚本路径")
                service.update_task_status(task.id, 'failed')
                return jsonify({
                    'success': False,
                    'task_id': task.id,
                    'error': '没有有效的脚本路径'
                }), 400
                
        except Exception as e:
            logger.error(f"提交任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # 更新任务状态为失败
            try:
                task.status = 'failed'
                db.session.commit()
            except:
                pass
            
            return jsonify({
                'success': False,
                'task_id': task.id,
                'error': f'提交任务时发生异常: {str(e)}'
            }), 500
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"触发重跑失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@task_mgmt_bp.route('/rerun/tasks', methods=['GET'])
def get_all_rerun_tasks():
    """
    获取所有重跑任务列表
    
    Query参数:
    - status: 状态筛选
    - page: 页码
    - per_page: 每页数量
    """
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)  # 增加默认每页数量
    
    query = RerunTask.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    # 不分页，返回所有数据
    tasks = query.order_by(desc(RerunTask.created_at)).all()
    
    return jsonify([{
        'id': t.id,
        'task_type': t.task_type,
        'status': t.status,
        'itc_task_id': t.itc_task_id,
        'total_scripts': t.total_scripts,
        'completed_scripts': t.completed_scripts,
        'passed_scripts': t.passed_scripts,
        'failed_scripts': t.failed_scripts,
        'retry_count': t.retry_count,
        'created_at': t.created_at.isoformat() if t.created_at else None,
        'updated_at': t.updated_at.isoformat() if t.updated_at else None,
        'completed_at': t.completed_at.isoformat() if t.completed_at else None
    } for t in tasks])


@task_mgmt_bp.route('/rerun/stats', methods=['GET'])
def get_rerun_stats():
    """获取重跑任务统计 - 使用原生SQL"""
    from sqlalchemy import text
    
    stats_sql = text("""
        SELECT COUNT(*) as total,
               SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running,
               SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
               SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
        FROM rerun_tasks
    """)
    stats = db.session.execute(stats_sql).first()
    
    return jsonify({
        'total': int(stats.total or 0),
        'running': int(stats.running or 0),
        'completed': int(stats.completed or 0),
        'failed': int(stats.failed or 0)
    })


@task_mgmt_bp.route('/rerun/tasks/<int:task_id>', methods=['GET'])
def get_rerun_task_detail(task_id):
    """获取重跑任务详情，包含脚本执行信息"""
    task = RerunTask.query.get_or_404(task_id)
    
    # 获取脚本明细（包含执行历史）
    from sqlalchemy.orm import joinedload
    scripts = RerunTaskScript.query.options(
        joinedload(RerunTaskScript.script)
    ).filter_by(rerun_task_id=task_id).all()
    
    # 解析ITC任务ID列表
    itc_task_ids = []
    if task.itc_task_id:
        try:
            itc_task_ids = json.loads(task.itc_task_id)
            if not isinstance(itc_task_ids, list):
                itc_task_ids = [task.itc_task_id]
        except:
            itc_task_ids = [task.itc_task_id]
    
    script_details = []
    for s in scripts:
        # 获取该脚本在此任务期间的执行记录（查询所有ITC任务ID）
        task_executions = []
        if s.script and itc_task_ids:
            task_executions = ScriptExecution.query.filter(
                ScriptExecution.script_id == s.script_id,
                ScriptExecution.task_id.in_(itc_task_ids)
            ).order_by(ScriptExecution.executed_at.desc()).all()
        
        script_details.append({
            'id': s.id,
            'script_id': s.script_id,
            'script_name': s.script.script_name if s.script else None,
            'script_path': s.script_path,
            'status': s.status,
            'updated_at': s.updated_at.isoformat() if s.updated_at else None,
            'executions': [{
                'id': e.id,
                'status': e.status,
                'execution_time': e.execution_time,
                'error_message': e.error_message,
                'failure_category': e.failure_category,
                'executed_at': e.executed_at.isoformat(),
                'has_log': bool(e.itc_feature_name and e.task_id and e.itc_script_id)
            } for e in task_executions]
        })
    
    return jsonify({
        'id': task.id,
        'task_type': task.task_type,
        'status': task.status,
        'itc_task_id': task.itc_task_id,
        'total_scripts': task.total_scripts,
        'completed_scripts': task.completed_scripts,
        'passed_scripts': task.passed_scripts,
        'failed_scripts': task.failed_scripts,
        'retry_count': task.retry_count,
        'created_at': task.created_at.isoformat() if task.created_at else None,
        'updated_at': task.updated_at.isoformat() if task.updated_at else None,
        'completed_at': task.completed_at.isoformat() if task.completed_at else None,
        'scripts': script_details
    })




@task_mgmt_bp.route('/ai-analysis/trigger-flaky', methods=['POST'])
def trigger_flaky_ai_analysis():
    """
    触发Flaky脚本AI分析
    
    Body参数:
    - version: 版本号（可选，默认V9）
    - limit: 分析数量限制（可选，默认20）
    """
    data = request.json or {}
    version = data.get('version', 'V9')
    limit = data.get('limit', 20)
    
    try:
        from models import AIAnalysisResult
        
        # 查询is_flaky=1且status为NG/ERROR的脚本（区分version）
        flaky_scripts = TestScript.query.filter(
            TestScript.version == version,
            TestScript.svn_status == 'active',
            TestScript.status.in_(['NG', 'ERROR']),
            TestScript.is_flaky == 1
        ).limit(limit).all()
        
        if not flaky_scripts:
            return jsonify({'error': '没有需要分析的Flaky脚本'}), 400
        
        logger.info(f"开始Flaky AI分析 {len(flaky_scripts)} 个脚本")
        
        # 在后台线程执行AI分析
        import threading
        from integrated_ai_analysis import integrated_analysis
        
        def analyze_flaky_scripts():
            from app import app
            thread_name = threading.current_thread().name
            logger.info(f"[{thread_name}] 开始Flaky脚本AI分析")
            
            with app.app_context():
                for i, script in enumerate(flaky_scripts):
                    try:
                        logger.info(f"[{thread_name}] 分析Flaky脚本 {i+1}/{len(flaky_scripts)}: {script.script_name}")
                        
                        # 获取最新执行记录
                        recent_execution = ScriptExecution.query.filter(
                            ScriptExecution.script_id == script.id,
                            ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
                        ).order_by(desc(ScriptExecution.executed_at)).first()
                        
                        # 获取日志内容
                        log_content = None
                        if recent_execution:
                            log_content = get_log_content_for_ai(recent_execution)
                        
                        # 调用AI分析
                        result = integrated_analysis.analyze_failure(
                            script_name=script.script_name,
                            error_message=script.error_message,
                            log_content=log_content,
                            script_content=None,
                            script_id=script.id,
                            execution_id=recent_execution.id if recent_execution else None
                        )
                        
                        logger.info(f"[{thread_name}] Flaky脚本分析完成: {script.script_name}")
                        
                    except Exception as e:
                        logger.error(f"[{thread_name}] Flaky脚本分析失败: {script.script_name}, 错误: {e}")
        
        thread = threading.Thread(target=analyze_flaky_scripts)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'message': f'Flaky AI分析已启动，将分析 {len(flaky_scripts)} 个脚本',
            'count': len(flaky_scripts)
        })
        
    except Exception as e:
        logger.error(f"Flaky AI分析启动失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@task_mgmt_bp.route('/ai-analysis/trigger', methods=['POST'])
def trigger_ai_analysis():
    """
    触发AI分析失败脚本
    
    Body参数:
    - task_id: 重跑任务ID（可选）
    - script_ids: 指定脚本ID列表（可选）
    - script_id: 单个脚本ID（可选，用于测试）
    - version: 版本号（如果不指定task_id和script_ids）
    """
    data = request.json
    task_id = data.get('task_id')
    script_ids = data.get('script_ids', [])
    script_id = data.get('script_id')  # 单个脚本测试
    version = data.get('version', 'V9')
    
    try:
        from models import AIAnalysisResult
        
        # 收集需要分析的脚本
        scripts_to_analyze = []
        
        if script_id:
            # 单个脚本测试模式
            script = TestScript.query.get(script_id)
            if not script:
                return jsonify({'error': f'脚本ID {script_id} 不存在'}), 404
            
            # 检查脚本状态，不分析nottest和OK状态的脚本
            if script.status in ['nottest', 'OK']:
                return jsonify({'error': f'该脚本状态为{script.status}，无需AI分析'}), 400
            
            # 只分析NG或ERROR状态的脚本
            if script.status not in ['NG', 'ERROR', 'fail']:
                return jsonify({'error': f'该脚本状态为{script.status}，只能分析NG或ERROR状态的脚本'}), 400
            
            scripts_to_analyze = [script]
        elif task_id:
            # 分析指定任务中失败的脚本
            task_scripts = RerunTaskScript.query.filter(
                RerunTaskScript.rerun_task_id == task_id,
                RerunTaskScript.status.in_(['NG', 'ERROR', 'fail'])
            ).all()
            script_ids = [ts.script_id for ts in task_scripts]
        
        if not script_id and script_ids:
            # 查询指定的脚本
            scripts_to_analyze = TestScript.query.filter(
                TestScript.id.in_(script_ids)
            ).all()
            
        elif not script_id and not script_ids:
            # 分析所有失败的脚本（不再过滤已分析的，因为会覆盖旧记录）
            scripts_to_analyze = TestScript.query.filter(
                TestScript.version == version,
                TestScript.status.in_(['NG', 'ERROR'])  # 只分析NG或ERROR状态的脚本
            ).limit(10).all()  # 限制为10个
        
        if not scripts_to_analyze:
            return jsonify({'error': '没有需要分析的失败脚本'}), 400
        
        logger.info(f"开始AI分析 {len(scripts_to_analyze)} 个失败脚本（将覆盖旧的分析结果）")
        
        # 在后台线程执行AI分析
        import threading
        from integrated_ai_analysis import integrated_analysis
        
        def analyze_scripts():
            """后台分析脚本"""
            from app import app
            thread_name = threading.current_thread().name
            logger.info(f"[{thread_name}] 开始执行AI分析任务")
            
            with app.app_context():
                success_count = 0
                failed_count = 0
                
                for i, script in enumerate(scripts_to_analyze):
                    analysis = None
                    try:
                        # 每分析5个脚本，刷新数据库会话，避免长时间持有连接
                        if i > 0 and i % 5 == 0:
                            db.session.commit()  # 提交之前的更改
                            db.session.close()   # 关闭当前会话
                            logger.info(f"[{thread_name}] 已分析 {i}/{len(scripts_to_analyze)} 个脚本，刷新数据库会话")
                        
                        logger.info(f"[{thread_name}] 开始分析脚本 {i+1}/{len(scripts_to_analyze)}: {script.script_name}")
                        
                        # 删除该脚本的旧分析记录（保持数据库中每个脚本只有一条最新记录）
                        old_analyses = AIAnalysisResult.query.filter_by(script_id=script.id).all()
                        if old_analyses:
                            for old_analysis in old_analyses:
                                db.session.delete(old_analysis)
                            logger.info(f"[{thread_name}] 删除了 {len(old_analyses)} 条旧的分析记录")
                        
                        # 创建新的分析记录
                        analysis = AIAnalysisResult(
                            script_id=script.id,
                            error_message=script.error_message,
                            status='analyzing'
                        )
                        db.session.add(analysis)
                        db.session.commit()
                        
                        # 获取最近的执行记录
                        recent_execution = ScriptExecution.query.filter(
                            ScriptExecution.script_id == script.id,
                            ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
                        ).order_by(desc(ScriptExecution.executed_at)).first()
                        
                        # 获取日志内容
                        log_content = None
                        if recent_execution:
                            try:
                                logger.info(f"[{thread_name}] 获取日志: {script.script_name}")
                                log_content = get_log_content_for_ai(recent_execution)
                                logger.info(f"[{thread_name}] 日志获取完成，长度: {len(log_content) if log_content else 0}")
                            except Exception as log_error:
                                logger.error(f"[{thread_name}] 获取日志失败: {log_error}")
                                import traceback
                                logger.error(traceback.format_exc())
                        
                        logger.info(f"[{thread_name}] 调用集成分析: {script.script_name}")
                        
                        # 读取脚本内容
                        script_content = None
                        if script.script_path:
                            try:
                                logger.info(f"[{thread_name}] 读取脚本内容: {script.script_path}")
                                script_content = integrated_analysis.ai_service.read_script_content(script.script_path)
                                if script_content:
                                    logger.info(f"[{thread_name}] 脚本内容读取成功，长度: {len(script_content)}")
                                else:
                                    logger.warning(f"[{thread_name}] 脚本内容为空")
                            except Exception as script_error:
                                logger.error(f"[{thread_name}] 读取脚本内容失败: {script_error}")
                        
                        # 调用集成分析（规则+AI）
                        result = integrated_analysis.analyze_failure(
                            script_name=script.script_name,
                            error_message=script.error_message,
                            log_content=log_content,
                            script_content=script_content,
                            script_id=script.id,
                            execution_id=recent_execution.id if recent_execution else None
                        )
                        
                        logger.info(f"[{thread_name}] 分析完成: {script.script_name}, 类别: {result.get('category')}, 来源: {result.get('analysis_source')}")
                        
                        # 更新分析结果
                        analysis.category = result.get('category')
                        analysis.reason = result.get('reason')
                        analysis.suggestion = result.get('suggestion')
                        analysis.confidence = result.get('confidence', 0.0)
                        analysis.is_script_related = result.get('is_script_related', True)
                        analysis.error_code_location = result.get('error_code_location')
                        analysis.status = 'completed'
                        analysis.analyzed_at = datetime.now()  # 使用本地时间
                        
                        if recent_execution:
                            analysis.execution_id = recent_execution.id
                        
                        db.session.commit()
                        success_count += 1
                        logger.info(f"[{thread_name}] 分析结果已保存: {script.script_name} ({success_count}/{len(scripts_to_analyze)})")
                        
                    except Exception as e:
                        failed_count += 1
                        logger.error(f"[{thread_name}] 分析脚本失败 ({failed_count}): {script.script_name}")
                        logger.error(f"[{thread_name}] 错误: {e}")
                        import traceback
                        logger.error(traceback.format_exc())
                        
                        # 更新分析状态为失败
                        try:
                            if analysis:
                                analysis.status = 'failed'
                                db.session.commit()
                        except Exception as db_error:
                            logger.error(f"[{thread_name}] 更新失败状态时出错: {db_error}")
                            db.session.rollback()
                
                # 最终统计
                logger.info(f"[{thread_name}] AI分析任务完成: 成功 {success_count}, 失败 {failed_count}, 总计 {len(scripts_to_analyze)}")
        
        # 启动后台线程
        thread = threading.Thread(target=analyze_scripts, daemon=True)  # 设置为daemon线程
        thread.name = f"AI-Analysis-{datetime.now().strftime('%Y%m%d-%H%M%S')}"  # 设置线程名称便于调试
        thread.start()
        
        logger.info(f"后台分析线程已启动: {thread.name}, 分析 {len(scripts_to_analyze)} 个脚本")
        
        # 根据模式返回不同的消息
        if script_id:
            message = f'已启动AI分析测试，正在分析脚本: {scripts_to_analyze[0].script_name}'
        else:
            message = f'已启动AI分析任务，正在分析 {len(scripts_to_analyze)} 个脚本'
        
        return jsonify({
            'success': True,
            'message': message,
            'scripts_count': len(scripts_to_analyze),
            'thread_name': thread.name
        })
        
    except Exception as e:
        logger.error(f"触发AI分析失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@task_mgmt_bp.route('/ai-analysis/results', methods=['GET'])
def get_ai_analysis_results():
    """
    获取AI分析结果列表
    
    Query参数:
    - category: 失败类别筛选
    - status: 分析状态筛选
    - page: 页码
    - per_page: 每页数量
    """
    from models import AIAnalysisResult
    from sqlalchemy.orm import joinedload
    
    category = request.args.get('category')
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    query = AIAnalysisResult.query.options(
        joinedload(AIAnalysisResult.script)
    )
    
    if category:
        query = query.filter_by(category=category)
    
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(desc(AIAnalysisResult.analyzed_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'items': [{
            'id': r.id,
            'script_id': r.script_id,
            'script_name': r.script.script_name if r.script else None,
            'team_name': r.script.team_name if r.script else None,
            'category': r.category,
            'reason': r.reason,
            'suggestion': r.suggestion,
            'confidence': r.confidence,
            'error_message': r.error_message,
            'is_script_related': r.is_script_related,
            'error_code_location': r.error_code_location,
            'status': r.status,
            'created_at': r.created_at.isoformat() if r.created_at else None,
            'analyzed_at': r.analyzed_at.isoformat() if r.analyzed_at else None
        } for r in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })


@task_mgmt_bp.route('/ai-analysis/results/<int:analysis_id>', methods=['DELETE'])
def delete_ai_analysis_result(analysis_id):
    """删除AI分析结果"""
    try:
        from models import AIAnalysisResult
        
        analysis = AIAnalysisResult.query.get_or_404(analysis_id)
        db.session.delete(analysis)
        db.session.commit()
        
        logger.info(f"删除AI分析结果: {analysis_id}")
        return jsonify({'success': True, 'message': '删除成功'})
        
    except Exception as e:
        logger.error(f"删除AI分析结果失败: {e}")
        return jsonify({'error': str(e)}), 500


@task_mgmt_bp.route('/ai-analysis/statistics', methods=['GET'])
def get_ai_analysis_statistics():
    """获取AI分析统计信息 - 使用原生SQL"""
    from sqlalchemy import text
    from integrated_ai_analysis import integrated_analysis
    
    # 单次查询获取所有统计
    stats_sql = text("""
        SELECT 
            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as total_analyzed,
            SUM(CASE WHEN status = 'analyzing' THEN 1 ELSE 0 END) as analyzing,
            SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
            AVG(CASE WHEN status = 'completed' AND confidence IS NOT NULL THEN confidence ELSE NULL END) as avg_confidence
        FROM ai_analysis_results
    """)
    stats = db.session.execute(stats_sql).first()
    
    # 按类别统计
    category_sql = text("""
        SELECT category, COUNT(*) as count, AVG(confidence) as avg_confidence
        FROM ai_analysis_results WHERE status = 'completed'
        GROUP BY category
    """)
    category_stats = db.session.execute(category_sql).all()
    
    return jsonify({
        'total_analyzed': int(stats.total_analyzed or 0),
        'analyzing': int(stats.analyzing or 0),
        'failed': int(stats.failed or 0),
        'avg_confidence': round(float(stats.avg_confidence or 0), 2),
        'category_stats': [{
            'category': stat.category,
            'category_name': integrated_analysis.ai_service.get_category_name(stat.category),
            'count': stat.count,
            'avg_confidence': round(float(stat.avg_confidence or 0), 2)
        } for stat in category_stats]
    })


@task_mgmt_bp.route('/statistics', methods=['GET'])
def get_task_statistics():
    """获取任务管理统计信息 - 使用原生SQL"""
    from sqlalchemy import text
    from datetime import timedelta
    
    # 重跑任务统计 - 单次查询
    rerun_sql = text("""
        SELECT status, COUNT(*) as count,
               SUM(total_scripts) as total_scripts,
               SUM(passed_scripts) as passed_scripts,
               SUM(failed_scripts) as failed_scripts
        FROM rerun_tasks
        GROUP BY status
    """)
    rerun_stats = db.session.execute(rerun_sql).all()
    
    # 最近7天任务和总体成功率 - 单次查询
    summary_sql = text("""
        SELECT 
            SUM(CASE WHEN created_at >= :seven_days THEN 1 ELSE 0 END) as recent_tasks,
            SUM(CASE WHEN status = 'completed' THEN passed_scripts ELSE 0 END) as total_passed,
            SUM(CASE WHEN status = 'completed' THEN total_scripts ELSE 0 END) as total_tested
        FROM rerun_tasks
    """)
    seven_days_ago = datetime.now() - timedelta(days=7)
    summary = db.session.execute(summary_sql, {'seven_days': seven_days_ago}).first()
    
    total_passed = int(summary.total_passed or 0)
    total_tested = int(summary.total_tested or 0)
    success_rate = round(total_passed / total_tested * 100, 1) if total_tested > 0 else 0
    
    return jsonify({
        'rerun_stats': [{
            'status': stat.status,
            'count': stat.count,
            'total_scripts': int(stat.total_scripts or 0),
            'passed_scripts': int(stat.passed_scripts or 0),
            'failed_scripts': int(stat.failed_scripts or 0)
        } for stat in rerun_stats],
        'recent_tasks_7days': int(summary.recent_tasks or 0),
        'overall_success_rate': success_rate,
        'total_passed': total_passed,
        'total_tested': total_tested
    })



@task_mgmt_bp.route('/export/daily-report', methods=['GET'])
def export_daily_report():
    """
    导出今日测试报告（按版本分组）
    
    生成Excel文件，每个版本包含4个Sheet：
    1. {版本}概况 - 版本脚本总体情况（总数、成功、失败、未执行）
    2. {版本}小组统计 - 各小组脚本情况
    3. {版本}未执行脚本 - 未执行脚本详细列表
    4. {版本}失败脚本 - 失败脚本详细列表
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter
        from datetime import datetime, date
        from io import BytesIO
        from flask import send_file
        from sqlalchemy import distinct, func, text
        
        logger.info(f"开始导出今日报告...")
        
        # 清理Excel非法字符的函数
        import re
        def clean_excel_string(value):
            """清理Excel不支持的非法字符"""
            if value is None:
                return ''
            if not isinstance(value, str):
                return value
            # 移除Excel不支持的控制字符（保留换行、回车、制表符）
            # ASCII控制字符 0-31 中，只保留 9(Tab), 10(LF), 13(CR)
            cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', value)
            return cleaned
        
        # 样式定义
        title_font = Font(name='微软雅黑', size=16, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        title_alignment = Alignment(horizontal='center', vertical='center')
        
        header_font = Font(name='微软雅黑', size=12, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='5B9BD5', end_color='5B9BD5', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        
        data_font = Font(name='微软雅黑', size=11)
        data_alignment = Alignment(horizontal='center', vertical='center')
        data_alignment_left = Alignment(horizontal='left', vertical='center')
        
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 颜色定义
        success_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
        fail_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
        warning_fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
        
        # 获取所有版本
        versions = db.session.query(distinct(TestScript.version)).all()
        versions = [v[0] for v in versions if v[0]]  # 过滤空值
        versions.sort()  # 排序
        
        logger.info(f"发现 {len(versions)} 个版本: {versions}")
        
        # 性能优化：一次性批量查询所有版本的数据，避免循环内多次查询
        # 1. 查询所有NG/ERROR脚本的ID和版本
        all_ng_scripts_sql = text("""
            SELECT id, version FROM test_scripts
            WHERE svn_status = 'active' AND status IN ('NG', 'ERROR')
        """)
        all_ng_scripts = db.session.execute(all_ng_scripts_sql).all()
        all_ng_script_ids = [row.id for row in all_ng_scripts]
        ng_scripts_by_version = {}
        for row in all_ng_scripts:
            if row.version not in ng_scripts_by_version:
                ng_scripts_by_version[row.version] = []
            ng_scripts_by_version[row.version].append(row.id)
        
        # 2. 批量查询所有NGFixed记录
        all_ng_fixed_map = {}
        if all_ng_script_ids:
            all_ng_fixed = NGFixed.query.filter(NGFixed.script_id.in_(all_ng_script_ids)).all()
            for nf in all_ng_fixed:
                if nf.script_id not in all_ng_fixed_map:
                    all_ng_fixed_map[nf.script_id] = nf
        
        # 3. 批量查询所有NGAnalysis记录（有assignee的）
        all_ng_analysis_map = {}
        if all_ng_script_ids:
            all_ng_analysis = NGAnalysis.query.filter(
                NGAnalysis.script_id.in_(all_ng_script_ids),
                NGAnalysis.assignee.isnot(None),
                NGAnalysis.assignee != ''
            ).all()
            for na in all_ng_analysis:
                if na.script_id not in all_ng_analysis_map:
                    all_ng_analysis_map[na.script_id] = na
        
        # 4. 批量查询所有ScriptAssignment记录
        all_assignment_map = {}
        if all_ng_script_ids:
            all_assignments = ScriptAssignment.query.filter(
                ScriptAssignment.script_id.in_(all_ng_script_ids)
            ).all()
            for assign in all_assignments:
                if assign.script_id not in all_assignment_map:
                    all_assignment_map[assign.script_id] = assign
        
        # 5. 批量查询所有AIAnalysisResult记录
        from models import AIAnalysisResult
        all_ai_analysis_map = {}
        if all_ng_script_ids:
            all_ai_analysis = AIAnalysisResult.query.filter(
                AIAnalysisResult.script_id.in_(all_ng_script_ids),
                AIAnalysisResult.status == 'completed'
            ).all()
            for aa in all_ai_analysis:
                if aa.script_id not in all_ai_analysis_map:
                    all_ai_analysis_map[aa.script_id] = aa
        
        # 6. 批量查询所有版本的NGFixed记录（用于已修复详情Sheet）
        # 一次性查询所有版本的NGFixed，避免循环内多次查询
        all_version_fixed_records = {}
        all_ng_fixed_list = NGFixed.query.order_by(NGFixed.fixed_at.desc()).all()
        for nf in all_ng_fixed_list:
            if nf.version not in all_version_fixed_records:
                all_version_fixed_records[nf.version] = []
            all_version_fixed_records[nf.version].append(nf)
        
        # 7. 批量查询所有脚本执行统计（失败率）
        all_exec_stats_map = {}
        if all_ng_script_ids:
            exec_stats_sql = text("""
                SELECT script_id, COUNT(*) as total,
                       SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as fail_cnt
                FROM script_executions
                WHERE script_id IN :ids AND status != 'NOT TEST' AND status IS NOT NULL
                GROUP BY script_id
            """)
            exec_stats_rows = db.session.execute(exec_stats_sql, {'ids': tuple(all_ng_script_ids)}).all()
            for row in exec_stats_rows:
                all_exec_stats_map[row.script_id] = {'total': int(row.total or 0), 'fail': int(row.fail_cnt or 0)}
        
        # 8. 批量查询所有最新执行状态（简化查询）
        all_latest_exec_map = {}
        if all_ng_script_ids:
            # 使用更简单的查询：直接从test_scripts获取最新执行状态
            latest_exec_sql = text("""
                SELECT ts.id as script_id, se.status
                FROM test_scripts ts
                LEFT JOIN script_executions se ON ts.id = se.script_id AND se.executed_at = ts.last_run
                WHERE ts.id IN :ids AND ts.last_run IS NOT NULL
            """)
            latest_exec_rows = db.session.execute(latest_exec_sql, {'ids': tuple(all_ng_script_ids)}).all()
            for row in latest_exec_rows:
                if row.script_id and row.status:
                    all_latest_exec_map[row.script_id] = row.status
        
        logger.info(f"批量查询完成: NG脚本={len(all_ng_script_ids)}, NGFixed={len(all_ng_fixed_map)}, NGAnalysis={len(all_ng_analysis_map)}")
        
        # 创建Excel工作簿
        wb = Workbook()
        # 删除默认的sheet
        wb.remove(wb.active)
        
        # 遍历每个版本
        for version in versions:
            logger.info(f"处理版本: {version}")
            
            # 性能优化：使用原生SQL统计状态数量，避免加载所有脚本对象
            stats_sql = text("""
                SELECT 
                    COUNT(*) as total_scripts,
                    SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                    SUM(CASE WHEN status = 'NG' THEN 1 ELSE 0 END) as ng_count,
                    SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as error_count,
                    SUM(CASE WHEN status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test_count,
                    SUM(CASE WHEN status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support_count,
                    SUM(CASE WHEN status IS NULL OR status = '' THEN 1 ELSE 0 END) as never_run_count
                FROM test_scripts
                WHERE version = :version AND svn_status = 'active'
            """)
            stats_result = db.session.execute(stats_sql, {'version': version}).first()
            
            total_scripts = int(stats_result.total_scripts or 0)
            ok_count = int(stats_result.ok_count or 0)
            ng_count = int(stats_result.ng_count or 0)
            error_count = int(stats_result.error_count or 0)
            not_test_count = int(stats_result.not_test_count or 0)
            not_support_count = int(stats_result.not_support_count or 0)
            never_run_count = int(stats_result.never_run_count or 0)
            fail_count = ng_count + error_count
            
            if total_scripts == 0:
                continue
            
            # 从缓存获取该版本的NG/ERROR脚本ID
            ng_script_ids = ng_scripts_by_version.get(version, [])
            logger.info(f"{version}: NG脚本数={len(ng_script_ids)}")
            
            # 已分析判定：NGAnalysis中有assignee（修改人）且没有修复记录
            version_analyzed_sql = text("""
                SELECT COUNT(DISTINCT na.script_id)
                FROM ng_analyses na
                LEFT JOIN ng_fixed nf ON nf.script_id = na.script_id
                WHERE na.script_id IN :script_ids
                  AND na.version = :version
                  AND na.assignee IS NOT NULL AND na.assignee != ''
                  AND nf.id IS NULL
            """)
            version_analyzed = db.session.execute(version_analyzed_sql, {'script_ids': tuple(ng_script_ids) if len(ng_script_ids) > 1 else (ng_script_ids[0] if ng_script_ids else (0,)), 'version': version}).scalar() or 0
            
            # 已修复：NGFixed表记录数 - 使用原生SQL
            version_fixed_sql = text("SELECT COUNT(DISTINCT script_id) FROM ng_fixed WHERE version = :version")
            version_fixed = db.session.execute(version_fixed_sql, {'version': version}).scalar() or 0
            
            # 待分析：NG脚本数 - 已分析数
            version_pending = len(ng_script_ids) - version_analyzed
            
            # 缓存到全局统计（使用预先查询的已修复记录）
            if not hasattr(export_daily_report, 'ng_stats') or export_daily_report.ng_stats is None:
                export_daily_report.ng_stats = {}
            fixed_records = all_version_fixed_records.get(version, [])
            export_daily_report.ng_stats[version] = {
                'pending': version_pending,
                'analyzed': version_analyzed,
                'fixed': version_fixed,
                'fixed_records': fixed_records
            }
            
            # 失败脚本ID列表（用于后续Sheet）
            fail_script_ids = ng_script_ids
            
            # ==================== Sheet 1: 版本概况 ====================
            ws_summary = wb.create_sheet(title=f"{version}概况")
            
            # 标题
            ws_summary.merge_cells('A1:D1')
            cell = ws_summary['A1']
            cell.value = f'{version} 版本脚本概况 - {date.today().strftime("%Y年%m月%d日")}'
            cell.font = title_font
            cell.fill = title_fill
            cell.alignment = title_alignment
            ws_summary.row_dimensions[1].height = 35
            
            # 统计表头
            summary_headers = ['统计项', '数量', '占比', '说明']
            for col, header in enumerate(summary_headers, start=1):
                cell = ws_summary.cell(row=3, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 统计数据 - 5种ITC状态
            executed_count = ok_count + ng_count + error_count
            stats_data = [
                ['脚本总数', total_scripts, '100%', '该版本所有脚本'],
                ['OK', ok_count, f'{ok_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '执行成功'],
                ['NG', ng_count, f'{ng_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '执行失败'],
                ['ERROR', error_count, f'{error_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '执行错误'],
                ['NOT TEST', not_test_count, f'{not_test_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '结果待出'],
                ['NOT SUPPORT', not_support_count, f'{not_support_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '不支持执行'],
                ['从未执行', never_run_count, f'{never_run_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '尚未执行过'],
            ]
            
            for i, row_data in enumerate(stats_data, start=4):
                for col, value in enumerate(row_data, start=1):
                    cleaned_value = clean_excel_string(value)
                    cell = ws_summary.cell(row=i, column=col, value=cleaned_value)
                    cell.font = data_font
                    cell.alignment = data_alignment
                    cell.border = thin_border
                    
                    # 根据行设置背景色
                    if row_data[0] == 'OK':
                        cell.fill = success_fill
                    elif row_data[0] in ['NG', 'ERROR']:
                        cell.fill = fail_fill
                    elif row_data[0] in ['NOT TEST', 'NOT SUPPORT', '从未执行']:
                        cell.fill = warning_fill
            
            # 通过率 = OK数 / 总数（包含NOT TEST/NOT SUPPORT/从未执行）
            row = 4 + len(stats_data) + 1
            ws_summary.merge_cells(f'A{row}:D{row}')
            cell = ws_summary[f'A{row}']
            pass_rate = (ok_count / total_scripts * 100) if total_scripts > 0 else 0
            cell.value = f'通过率: {pass_rate:.2f}% (OK数/总数)'
            cell.font = Font(name='微软雅黑', size=14, bold=True, color='00B050' if pass_rate >= 80 else 'FF0000')
            cell.alignment = Alignment(horizontal='center', vertical='center')
            ws_summary.row_dimensions[row].height = 30
            
            # 设置列宽
            ws_summary.column_dimensions['A'].width = 15
            ws_summary.column_dimensions['B'].width = 12
            ws_summary.column_dimensions['C'].width = 12
            ws_summary.column_dimensions['D'].width = 25
            
            # ==================== Sheet 2: 小组统计 ====================
            ws_team = wb.create_sheet(title=f"{version}小组统计")
            
            # 标题
            ws_team.merge_cells('A1:I1')
            cell = ws_team['A1']
            cell.value = f'{version} 版本各小组脚本情况'
            cell.font = title_font
            cell.fill = title_fill
            cell.alignment = title_alignment
            ws_team.row_dimensions[1].height = 35
            
            # 按小组统计 - 使用原生SQL批量查询
            team_stats_sql = text("""
                SELECT 
                    COALESCE(team_name, '未分组') as team,
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok,
                    SUM(CASE WHEN status = 'NG' THEN 1 ELSE 0 END) as ng,
                    SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as error,
                    SUM(CASE WHEN status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test,
                    SUM(CASE WHEN status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support,
                    SUM(CASE WHEN status IS NULL OR status = '' THEN 1 ELSE 0 END) as never_run
                FROM test_scripts
                WHERE version = :version AND svn_status = 'active'
                GROUP BY COALESCE(team_name, '未分组')
            """)
            team_stats_result = db.session.execute(team_stats_sql, {'version': version}).all()
            team_stats = {row.team: {'total': int(row.total), 'ok': int(row.ok), 'ng': int(row.ng), 'error': int(row.error), 'not_test': int(row.not_test), 'not_support': int(row.not_support), 'never_run': int(row.never_run)} for row in team_stats_result}
            
            # 表头 - 6种状态
            team_headers = ['小组名称', '脚本总数', 'OK', 'NG', 'ERROR', 'NOT TEST', 'NOT SUPPORT', '从未执行', '通过率']
            for col, header in enumerate(team_headers, start=1):
                cell = ws_team.cell(row=3, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 写入小组数据
            row = 4
            for team, stats in sorted(team_stats.items()):
                # 通过率 = OK数 / 总数（包含NOT TEST/NOT SUPPORT/从未执行）
                team_pass_rate = (stats['ok'] / stats['total'] * 100) if stats['total'] > 0 else 0
                
                row_data = [
                    team,
                    stats['total'],
                    stats['ok'],
                    stats['ng'],
                    stats['error'],
                    stats['not_test'],
                    stats['not_support'],
                    stats['never_run'],
                    f'{team_pass_rate:.1f}%'
                ]
                
                for col, value in enumerate(row_data, start=1):
                    cleaned_value = clean_excel_string(value)
                    cell = ws_team.cell(row=row, column=col, value=cleaned_value)
                    cell.font = data_font
                    cell.alignment = data_alignment
                    cell.border = thin_border
                    
                    # 通过率列根据值设置颜色
                    if col == 9:
                        if team_pass_rate >= 80:
                            cell.font = Font(name='微软雅黑', size=11, color='00B050', bold=True)
                        elif team_pass_rate >= 50:
                            cell.font = Font(name='微软雅黑', size=11, color='FF9800', bold=True)
                        else:
                            cell.font = Font(name='微软雅黑', size=11, color='FF0000', bold=True)
                
                row += 1
            
            # 设置列宽
            ws_team.column_dimensions['A'].width = 25
            ws_team.column_dimensions['B'].width = 12
            ws_team.column_dimensions['C'].width = 8
            ws_team.column_dimensions['D'].width = 8
            ws_team.column_dimensions['E'].width = 8
            ws_team.column_dimensions['F'].width = 12
            ws_team.column_dimensions['G'].width = 14
            ws_team.column_dimensions['H'].width = 12
            ws_team.column_dimensions['I'].width = 10
            
            # ==================== Sheet 3: 未执行脚本 ====================
            # 使用原生SQL查询未执行脚本
            not_executed_sql = text("""
                SELECT script_name, script_path, team_name, status, last_run
                FROM test_scripts
                WHERE version = :version AND svn_status = 'active'
                  AND (status IN ('NOT TEST', 'NOT SUPPORT') OR status IS NULL OR status = '')
                ORDER BY script_name
            """)
            all_not_executed = db.session.execute(not_executed_sql, {'version': version}).all()
            not_executed_count = len(all_not_executed)
            ws_not_exec = wb.create_sheet(title=f"{version}未执行脚本")
            
            # 标题
            ws_not_exec.merge_cells('A1:F1')
            cell = ws_not_exec['A1']
            cell.value = f'{version} 版本未执行脚本 - 共 {not_executed_count} 个'
            cell.font = title_font
            cell.fill = PatternFill(start_color='FFC000', end_color='FFC000', fill_type='solid')
            cell.alignment = title_alignment
            ws_not_exec.row_dimensions[1].height = 35
            
            # 表头
            not_exec_headers = ['序号', '脚本名称', '脚本路径', '所属小组', '状态类型', '最后执行时间']
            for col, header in enumerate(not_exec_headers, start=1):
                cell = ws_not_exec.cell(row=3, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 写入未执行脚本数据
            for i, script in enumerate(all_not_executed, start=1):
                # 确定状态类型
                if script.status == 'NOT TEST':
                    status_type = 'NOT TEST'
                elif script.status == 'NOT SUPPORT':
                    status_type = 'NOT SUPPORT'
                else:
                    status_type = '从未执行'
                row_data = [
                    i,
                    script.script_name,
                    script.script_path or 'N/A',
                    script.team_name or '未分组',
                    status_type,
                    script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else '从未执行'
                ]
                
                for col, value in enumerate(row_data, start=1):
                    cleaned_value = clean_excel_string(value)
                    cell = ws_not_exec.cell(row=i+3, column=col, value=cleaned_value)
                    cell.font = data_font
                    cell.alignment = data_alignment_left if col in [2, 3] else data_alignment
                    cell.border = thin_border
                    # 状态类型列使用不同颜色
                    if col == 5:
                        if status_type == 'NOT TEST':
                            cell.fill = PatternFill(start_color='CCE5FF', end_color='CCE5FF', fill_type='solid')  # 蓝色 - 结果待出
                        elif status_type == 'NOT SUPPORT':
                            cell.fill = PatternFill(start_color='D4EDDA', end_color='D4EDDA', fill_type='solid')  # 绿色 - 不支持
                        else:
                            cell.fill = PatternFill(start_color='E2E3E5', end_color='E2E3E5', fill_type='solid')  # 灰色 - 从未执行
            
            # 设置列宽
            ws_not_exec.column_dimensions['A'].width = 8
            ws_not_exec.column_dimensions['B'].width = 50
            ws_not_exec.column_dimensions['C'].width = 60
            ws_not_exec.column_dimensions['D'].width = 20
            ws_not_exec.column_dimensions['E'].width = 14
            ws_not_exec.column_dimensions['F'].width = 20
            
            # ==================== Sheet 4: 失败脚本 ====================
            ws_fail = wb.create_sheet(title=f"{version}失败脚本")
            
            # 标题
            ws_fail.merge_cells('A1:O1')
            cell = ws_fail['A1']
            cell.value = f'{version} 版本失败脚本 - 共 {fail_count} 个 (NG: {ng_count}, ERROR: {error_count})'
            cell.font = title_font
            cell.fill = PatternFill(start_color='C00000', end_color='C00000', fill_type='solid')
            cell.alignment = title_alignment
            ws_fail.row_dimensions[1].height = 35
            
            # 表头 - 增加NG分析、指派信息、Gerrit状态、已修复状态、滞留时间列
            fail_headers = ['序号', '脚本名称', '脚本路径', '所属小组', '状态', '失败原因', '失败分类', 
                           '最后执行时间', '是否已分析', '分析分类', '分析原因', '分析人', '分析滞留(天)',
                           '修改人', '指派状态', 'Gerrit评审', '是否已修复', '修复时间', '修复滞留(天)',
                           '执行次数', '失败次数', '失败率']
            for col, header in enumerate(fail_headers, start=1):
                cell = ws_fail.cell(row=3, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 失败脚本ID列表已在前面定义（fail_script_ids = ng_script_ids）
            
            # 使用预先查询的全局缓存数据（性能优化：不再循环内查询）
            # ai_analysis_map = all_ai_analysis_map, ng_analysis_map = all_ng_analysis_map
            # assignment_map = all_assignment_map, ng_fixed_map = all_ng_fixed_map
            # exec_stats_map = all_exec_stats_map, latest_exec_map = all_latest_exec_map
            
            # 查询失败脚本详情（用于写入Excel）
            fail_scripts_sql = text("""
                SELECT id, script_name, script_path, team_name, status, error_message, last_run, failure_category
                FROM test_scripts
                WHERE version = :version AND svn_status = 'active' AND status IN ('NG', 'ERROR')
                ORDER BY script_name
            """)
            fail_scripts_data = db.session.execute(fail_scripts_sql, {'version': version}).all()
            
            # 写入失败脚本数据
            for i, script in enumerate(fail_scripts_data, start=1):
                script_id = script.id
                # 从全局缓存中获取AI分析记录（优先）
                ai_analysis = all_ai_analysis_map.get(script_id)
                # 从全局缓存中获取人工NG分析记录（补充）
                ng_analysis = all_ng_analysis_map.get(script_id)
                
                # 从全局缓存中获取指派记录
                assignment = all_assignment_map.get(script_id)
                
                # 从全局缓存获取执行统计
                exec_stat = all_exec_stats_map.get(script_id, {'total': 0, 'fail': 0})
                exec_total = exec_stat['total']
                exec_fail  = exec_stat['fail']
                fail_rate_val = round(exec_fail / exec_total * 100, 1) if exec_total > 0 else 0
                fail_rate_str = f'{fail_rate_val}%'
                
                error_msg = script.error_message[:100] if script.error_message else '无错误信息'
                
                # 准备数据 - 优先使用AI分析结果，如果没有则使用人工分析结果
                if ai_analysis:
                    is_analyzed = '是(AI)'
                    analysis_category = ai_analysis.category or '未分类'
                    analysis_reason = ai_analysis.reason[:50] if ai_analysis.reason else 'N/A'
                    analyst = 'AI'
                elif ng_analysis:
                    is_analyzed = '是(人工)'
                    analysis_category = ng_analysis.category_name or '未分类'
                    analysis_reason = ng_analysis.analysis_reason[:50] if ng_analysis.analysis_reason else 'N/A'
                    analyst = ng_analysis.analyst or '未知'
                else:
                    is_analyzed = '否'
                    analysis_category = 'N/A'
                    analysis_reason = 'N/A'
                    analyst = 'N/A'
                assignee = ng_analysis.assignee if ng_analysis and ng_analysis.assignee else '未指派'
                assign_status = {
                    'pending': '待处理',
                    'in_progress': '处理中', 
                    'completed': '已完成',
                    'closed': '已关闭'
                }.get(assignment.status, '待处理') if assignment else '未指派'
                
                # 计算分析滞留时间（从分析时间到今天的自然天）
                analysis_stay_days = ''
                if ng_analysis and ng_analysis.analyzed_at:
                    from datetime import date
                    analysis_stay_days = (date.today() - ng_analysis.analyzed_at.date()).days
                
                # 从全局缓存获取已修复状态和Gerrit评审状态
                ng_fixed = all_ng_fixed_map.get(script_id)
                is_fixed = '是' if ng_fixed else '否'
                fixed_time = ''
                fixed_stay_days = ''
                gerrit_status = '无评审'
                
                if ng_fixed:
                    # Gerrit评审状态 - 使用新的6种状态显示
                    if ng_fixed.gerrit_status:
                        from gerrit_api import get_display_gerrit_status
                        
                        # 获取ITC评分
                        itc_score = None
                        if ng_fixed.gerrit_status == 'approved':
                            itc_score = 1
                        elif ng_fixed.gerrit_status == 'rejected':
                            itc_score = -1
                        
                        # 从全局缓存获取最新执行状态
                        latest_script_status = all_latest_exec_map.get(script_id)
                        
                        # 获取显示状态
                        gerrit_status = get_display_gerrit_status(
                            ng_fixed.gerrit_status,
                            itc_score,
                            latest_script_status
                        )
                    
                    # 修复时间和滞留时间
                    if ng_fixed.fixed_at:
                        fixed_time = ng_fixed.fixed_at.strftime('%Y-%m-%d %H:%M:%S')
                        from datetime import date
                        fixed_stay_days = (date.today() - ng_fixed.fixed_at.date()).days
                
                row_data = [
                    i,
                    script.script_name,
                    script.script_path or 'N/A',
                    script.team_name or '未分组',
                    script.status,  # NG 或 ERROR
                    error_msg,
                    script.failure_category or '未分类',
                    script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else 'N/A',
                    is_analyzed,
                    analysis_category,
                    analysis_reason,
                    analyst,
                    analysis_stay_days,
                    assignee,
                    assign_status,
                    gerrit_status,
                    is_fixed,
                    fixed_time,
                    fixed_stay_days,
                    exec_total,
                    exec_fail,
                    fail_rate_str
                ]
                
                for col, value in enumerate(row_data, start=1):
                    # 清理Excel非法字符
                    cleaned_value = clean_excel_string(value)
                    cell = ws_fail.cell(row=i+3, column=col, value=cleaned_value)
                    cell.font = data_font
                    cell.alignment = data_alignment_left if col in [2, 3, 6, 11] else data_alignment
                    cell.border = thin_border
                    # 状态列使用不同颜色
                    if col == 5:
                        if value == 'NG':
                            cell.fill = PatternFill(start_color='FFCDD2', end_color='FFCDD2', fill_type='solid')  # 红色
                        elif value == 'ERROR':
                            cell.fill = PatternFill(start_color='FFAB91', end_color='FFAB91', fill_type='solid')  # 橙红色
                    # 是否已分析列
                    elif col == 9:
                        if value == '是':
                            cell.fill = PatternFill(start_color='C8E6C9', end_color='C8E6C9', fill_type='solid')  # 绿色
                        else:
                            cell.fill = PatternFill(start_color='FFF9C4', end_color='FFF9C4', fill_type='solid')  # 黄色
                    # 失败率列颜色 (列号已变)
                    elif col == 21:
                        if fail_rate_val >= 80:
                            cell.font = Font(name='微软雅黑', size=11, bold=True, color='C00000')  # 深红
                        elif fail_rate_val >= 50:
                            cell.font = Font(name='微软雅黑', size=11, bold=True, color='E65100')  # 橙色
                        else:
                            cell.font = Font(name='微软雅黑', size=11, color='333333')
            
            # 设置列宽
            ws_fail.column_dimensions['A'].width = 8
            ws_fail.column_dimensions['B'].width = 45
            ws_fail.column_dimensions['C'].width = 50
            ws_fail.column_dimensions['D'].width = 15
            ws_fail.column_dimensions['E'].width = 10
            ws_fail.column_dimensions['F'].width = 40
            ws_fail.column_dimensions['G'].width = 12
            ws_fail.column_dimensions['H'].width = 18
            ws_fail.column_dimensions['I'].width = 12
            ws_fail.column_dimensions['J'].width = 30
            ws_fail.column_dimensions['K'].width = 40
            ws_fail.column_dimensions['L'].width = 12
            ws_fail.column_dimensions['M'].width = 12  # 分析滞留天数
            ws_fail.column_dimensions['N'].width = 12
            ws_fail.column_dimensions['O'].width = 12
            ws_fail.column_dimensions['P'].width = 12  # Gerrit评审
            ws_fail.column_dimensions['Q'].width = 12  # 是否已修复
            ws_fail.column_dimensions['R'].width = 18  # 修复时间
            ws_fail.column_dimensions['S'].width = 12  # 修复滞留天数
            ws_fail.column_dimensions['T'].width = 10
            ws_fail.column_dimensions['U'].width = 10
            ws_fail.column_dimensions['V'].width = 10
        
        # ==================== NG分析状态统计 Sheet ====================
        if hasattr(export_daily_report, 'ng_stats') and export_daily_report.ng_stats:
            ws_ng = wb.create_sheet(title="NG分析状态统计")
            
            # 标题
            ws_ng.merge_cells('A1:D1')
            cell = ws_ng['A1']
            cell.value = f'NG分析状态统计 - {date.today().strftime("%Y年%m月%d日")}'
            cell.font = title_font
            cell.fill = title_fill
            cell.alignment = title_alignment
            ws_ng.row_dimensions[1].height = 35
            
            # 表头
            ng_headers = ['版本', '待分析', '已分析', '已修复']
            for col, header in enumerate(ng_headers, start=1):
                cell = ws_ng.cell(row=3, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 各版本数据
            row = 4
            total_pending = 0
            total_analyzed = 0
            total_fixed = 0
            
            for version, stats in sorted(export_daily_report.ng_stats.items()):
                row_data = [version, stats['pending'], stats['analyzed'], stats['fixed']]
                total_pending += stats['pending']
                total_analyzed += stats['analyzed']
                total_fixed += stats['fixed']
                
                for col, value in enumerate(row_data, start=1):
                    cell = ws_ng.cell(row=row, column=col, value=value)
                    cell.font = data_font
                    cell.alignment = data_alignment
                    cell.border = thin_border
                    
                    # 状态列着色
                    if col == 2 and value > 0:  # 待分析
                        cell.fill = fail_fill
                    elif col == 3 and value > 0:  # 已分析
                        cell.fill = warning_fill
                    elif col == 4 and value > 0:  # 已修复
                        cell.fill = success_fill
                row += 1
            
            # 合计行
            row_data = ['合计', total_pending, total_analyzed, total_fixed]
            for col, value in enumerate(row_data, start=1):
                cell = ws_ng.cell(row=row, column=col, value=value)
                cell.font = Font(name='微软雅黑', size=11, bold=True)
                cell.alignment = data_alignment
                cell.border = thin_border
                cell.fill = PatternFill(start_color='E2E3E5', end_color='E2E3E5', fill_type='solid')
            
            ws_ng.column_dimensions['A'].width = 15
            ws_ng.column_dimensions['B'].width = 12
            ws_ng.column_dimensions['C'].width = 12
            ws_ng.column_dimensions['D'].width = 12
            
            # 已修复详情（包含评审状态）
            row += 2
            ws_ng.merge_cells(f'A{row}:H{row}')
            cell = ws_ng[f'A{row}']
            cell.value = f'已修复详情 - 共 {total_fixed} 条'
            cell.font = header_font
            cell.fill = PatternFill(start_color='00B050', end_color='00B050', fill_type='solid')
            cell.alignment = header_alignment
            ws_ng.row_dimensions[row].height = 25
            
            fixed_headers = ['序号', '脚本名称', '版本', '修复人', '修复类型', '修复时间', '评审状态', '验证状态']
            for col, header in enumerate(fixed_headers, start=1):
                cell = ws_ng.cell(row=row+1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 写入已修复详情
            detail_row = row + 2
            seq = 1
            for version, stats in sorted(export_daily_report.ng_stats.items()):
                for fixed in stats['fixed_records']:
                    script = fixed.script
                    
                    # 计算显示状态
                    from gerrit_api import get_display_gerrit_status
                    itc_score = None
                    if fixed.gerrit_status == 'approved':
                        itc_score = 1
                    elif fixed.gerrit_status == 'rejected':
                        itc_score = -1
                    
                    latest_exec = ScriptExecution.query.filter_by(script_id=fixed.script_id).order_by(ScriptExecution.executed_at.desc()).first()
                    latest_status = latest_exec.status if latest_exec else None
                    display_status = get_display_gerrit_status(fixed.gerrit_status, itc_score, latest_status)
                    
                    row_data = [
                        seq,
                        script.script_name if script else 'N/A',
                        version,
                        fixed.fixer or 'N/A',
                        fixed.fix_type or 'N/A',
                        fixed.fixed_at.strftime('%Y-%m-%d %H:%M:%S') if fixed.fixed_at else 'N/A',
                        display_status or '无评审',
                        '已验证' if fixed.is_verified else '未验证'
                    ]
                    
                    for col, value in enumerate(row_data, start=1):
                        cleaned_value = clean_excel_string(value)
                        cell = ws_ng.cell(row=detail_row, column=col, value=cleaned_value)
                        cell.font = data_font
                        cell.alignment = data_alignment_left if col == 2 else data_alignment
                        cell.border = thin_border
                        
                        # 评审状态着色
                        if col == 7:
                            if value and 'itc执行成功' in str(value):
                                cell.fill = success_fill
                                cell.font = Font(name='微软雅黑', size=11, color='006100')
                            elif value and 'itc执行失败' in str(value):
                                cell.fill = fail_fill
                                cell.font = Font(name='微软雅黑', size=11, color='9C0006')
                            elif value and '评审中' in str(value):
                                cell.fill = warning_fill
                                cell.font = Font(name='微软雅黑', size=11, color='9C6500')
                        
                        # 验证状态着色
                        if col == 8:
                            if value == '已验证':
                                cell.fill = success_fill
                            elif value == '未验证':
                                cell.fill = fail_fill
                    
                    detail_row += 1
                    seq += 1
            
            ws_ng.column_dimensions['A'].width = 8
            ws_ng.column_dimensions['B'].width = 45
            ws_ng.column_dimensions['C'].width = 10
            ws_ng.column_dimensions['D'].width = 12
            ws_ng.column_dimensions['E'].width = 12
            ws_ng.column_dimensions['F'].width = 18
            ws_ng.column_dimensions['G'].width = 15
            ws_ng.column_dimensions['H'].width = 12
            
            # 清理统计缓存
            export_daily_report.ng_stats = None
        
        # ==================== 最近三天未执行脚本 ====================
        from datetime import timedelta
        
        ws_recent = wb.create_sheet(title="最近三天未执行")
        
        # 计算三天前的日期
        three_days_ago = datetime.now() - timedelta(days=3)
        
        # 查询所有版本的脚本
        all_scripts = TestScript.query.all()
        
        # 筛选最近三天未执行的脚本
        recent_not_executed = []
        for script in all_scripts:
            if script.last_run:
                if script.last_run < three_days_ago:
                    recent_not_executed.append(script)
            else:
                # 从未执行过的脚本也纳入
                recent_not_executed.append(script)
        
        # Sheet标题
        ws_recent.merge_cells('A1:G1')
        cell = ws_recent['A1']
        cell.value = f'最近三天未执行脚本 - 共 {len(recent_not_executed)} 个（截止时间: {three_days_ago.strftime("%Y-%m-%d %H:%M")}）'
        cell.font = title_font
        cell.fill = PatternFill(start_color='808080', end_color='808080', fill_type='solid')
        cell.alignment = title_alignment
        ws_recent.row_dimensions[1].height = 30
        
        # 表头
        headers = ['序号', '脚本名称', '版本', '小组', '当前状态', '最后执行时间', '距今天数']
        for col, header in enumerate(headers, start=1):
            cell = ws_recent.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # 数据行
        seq = 1
        for script in recent_not_executed:
            # 计算距今天数
            days_text = '从未执行'
            if script.last_run:
                days_diff = (datetime.now() - script.last_run).days
                days_text = f'{days_diff}天'
            
            row_data = [
                seq,
                script.script_name or 'N/A',
                script.version or 'N/A',
                script.team_name or 'N/A',
                script.status or '未执行',
                script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else '从未执行',
                days_text
            ]
            
            for col, value in enumerate(row_data, start=1):
                cleaned_value = clean_excel_string(value)
                cell = ws_recent.cell(row=seq+2, column=col, value=cleaned_value)
                cell.font = data_font
                cell.alignment = data_alignment_left if col == 2 else data_alignment
                cell.border = thin_border
                
                # 距今天数着色
                if col == 7:
                    if value == '从未执行':
                        cell.fill = fail_fill
                        cell.font = Font(name='微软雅黑', size=11, color='9C0006')
                    elif value and value.endswith('天'):
                        try:
                            days = int(value.replace('天', ''))
                            if days >= 7:
                                cell.fill = fail_fill
                            elif days >= 3:
                                cell.fill = warning_fill
                        except:
                            pass
            
            seq += 1
        
        # 设置列宽
        ws_recent.column_dimensions['A'].width = 8
        ws_recent.column_dimensions['B'].width = 45
        ws_recent.column_dimensions['C'].width = 10
        ws_recent.column_dimensions['D'].width = 15
        ws_recent.column_dimensions['E'].width = 12
        ws_recent.column_dimensions['F'].width = 20
        ws_recent.column_dimensions['G'].width = 12
        
        # 保存到内存
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # 生成文件名
        filename = f'测试报告_{date.today().strftime("%Y%m%d")}.xlsx'
        
        logger.info(f"报告生成成功: {filename}")
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except ImportError:
        logger.error("openpyxl库未安装")
        return jsonify({
            'error': 'Excel导出功能需要安装openpyxl库',
            'solution': 'pip install openpyxl'
        }), 500
    except Exception as e:
        logger.error(f"导出报告失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': f'导出失败: {str(e)}'}), 500


@task_mgmt_bp.route('/export/consecutive-ok-ng', methods=['GET'])
def export_consecutive_ok_then_ng():
    """
    导出连续N次OK后最近一次NG的脚本分析报告
    
    分析脚本在最近几次执行中的状态变化：
    - 找出最近一次NG，之前连续N次(3,4,5,6,7,8,9)OK的脚本
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from datetime import datetime, date
        from io import BytesIO
        from flask import send_file
        from sqlalchemy import text
        from collections import defaultdict
        import logging
        
        logger = logging.getLogger(__name__)
        
        version = request.args.get('version', 'V9')
        max_history = 10  # 最近10次执行（必须有10次）
        consecutive_ok_count = 9  # 前面必须有连续9次OK
        ng_keywords = ['ng', 'fail', 'error']
        ok_keywords = ['ok', 'pass']
        
        logger.info(f"导出连续N次OK后NG报告: version={version}")
        
        def is_ok(status):
            if not status:
                return False
            s = status.strip().lower()
            return any(kw in s for kw in ok_keywords)
        
        def is_ng(status):
            if not status:
                return False
            s = status.strip().lower()
            return any(kw in s for kw in ng_keywords)
        
        # 性能优化：先找出当前状态为NG的脚本，再检查执行历史
        # 大幅减少需要查询的脚本数量
        
        # Step 1: 找出当前状态为NG的active脚本（数量远少于全部脚本）
        ng_scripts_sql = text("""
            SELECT id, script_name, script_path, version, team_name
            FROM test_scripts
            WHERE version = :version 
              AND svn_status = 'active'
              AND LOWER(status) IN ('ng', 'fail', 'error')
        """)
        
        ng_scripts = db.session.execute(ng_scripts_sql, {'version': version}).fetchall()
        logger.info(f"找到 {len(ng_scripts)} 个当前NG状态的active脚本")
        
        results = []
        
        if not ng_scripts:
            logger.warning("没有找到NG状态的脚本")
        else:
            # Step 2: 批量查询这些脚本的最近10次执行记录
            script_ids = [s.id for s in ng_scripts]
            script_info = {s.id: (s.script_name, s.script_path, s.version, s.team_name) for s in ng_scripts}
            
            # 分批查询，每批1000个脚本
            batch_size = 1000
            all_execs = []
            
            for i in range(0, len(script_ids), batch_size):
                batch_ids = script_ids[i:i+batch_size]
                ids_str = ','.join(map(str, batch_ids))
                
                exec_sql = text(f"""
                    SELECT script_id, status, executed_at, task_id, itc_ng_reason, error_message
                    FROM script_executions
                    WHERE script_id IN ({ids_str})
                      AND status IS NOT NULL
                      AND status NOT IN ('NOT TEST', 'NOT SUPPORT')
                    ORDER BY script_id, executed_at DESC
                """)
                
                batch_execs = db.session.execute(exec_sql).fetchall()
                all_execs.extend(batch_execs)
            
            
            logger.info(f"查询到 {len(all_execs)} 条执行记录")
            
            # Step 3: 按script_id分组，取每个脚本最近10次
            script_execs = defaultdict(list)
            for row in all_execs:
                sid = row.script_id
                if len(script_execs[sid]) < max_history:
                    script_execs[sid].append(row)
            
            # Step 4: 分析每个脚本是否满足条件
            for sid, execs in script_execs.items():
                # 必须恰好10次执行记录
                if len(execs) != max_history:
                    continue
                
                # 最新一次必须是NG
                if not is_ng(execs[0].status):
                    continue
                
                # 检查前9次是否全部OK
                older = execs[1:max_history]
                if len(older) < consecutive_ok_count:
                    continue
                
                consecutive_slice = older[:consecutive_ok_count]
                if not all(is_ok(e.status) for e in consecutive_slice):
                    continue
                
                # 符合条件
                name, path, ver, team = script_info[sid]
                ok_start = consecutive_slice[-1].executed_at
                ok_end = consecutive_slice[0].executed_at
                ok_task_ids = ', '.join(filter(None, [getattr(e, 'task_id', '') for e in consecutive_slice]))
                
                results.append({
                    '脚本ID': sid,
                    '脚本名称': name or '',
                    '脚本路径': path or '',
                    '版本': ver or '',
                    '所属小组': team or '',
                    '连续OK次数': consecutive_ok_count,
                    '最近一次状态': execs[0].status or '',
                    '最近一次NG时间': execs[0].executed_at.strftime('%Y-%m-%d %H:%M:%S') if execs[0].executed_at else '',
                    '最近一次NG任务号': getattr(execs[0], 'task_id', '') or '',
                    '最近一次NG原因': (getattr(execs[0], 'itc_ng_reason', '') or getattr(execs[0], 'error_message', '') or '')[:200],
                    '前9次OK开始时间': ok_start.strftime('%Y-%m-%d %H:%M:%S') if ok_start else '',
                    '前9次OK结束时间': ok_end.strftime('%Y-%m-%d %H:%M:%S') if ok_end else '',
                    '前9次OK任务号': ok_task_ids,
                    '历史记录数': len(execs),
                })
        
        logger.info(f"分析完成: 共 {len(results)} 条符合条件的脚本")
        
        # 创建Excel
        wb = Workbook()
        title_font = Font(name='微软雅黑', size=16, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_font = Font(name='微软雅黑', size=12, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='5B9BD5', end_color='5B9BD5', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        data_font = Font(name='微软雅黑', size=11)
        data_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        
        # 只创建一个Sheet（连续9次OK后NG）
        ws = wb.active
        ws.title = f'连续{consecutive_ok_count}次OK后NG'
        ws.merge_cells('A1:L1')
        cell = ws['A1']
        cell.value = f'连续{consecutive_ok_count}次OK后最近一次NG的脚本 - 共 {len(results)} 条（必须有10次执行记录）'
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = header_alignment
        ws.row_dimensions[1].height = 30
        
        headers = ['脚本ID', '脚本名称', '脚本路径', '版本', '所属小组', '连续OK次数', '最近一次状态', '最近一次NG时间', '最近一次NG任务号', '最近一次NG原因', '前9次OK开始时间', '前9次OK结束时间']
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, row_data in enumerate(results, start=1):
            for col, key in enumerate(headers, start=1):
                cell = ws.cell(row=i+2, column=col, value=row_data.get(key, ''))
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
        
        for col_idx in range(1, 13):
            ws.column_dimensions[chr(64+col_idx)].width = 20
        
        logger.info(f"导出完成: 共 {len(results)} 条符合条件的脚本（10次执行记录，前9次OK，最近1次NG）")
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f'连续OK后NG分析_{version}_{date.today().strftime("%Y%m%d")}.xlsx'
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name=filename)
    
    except Exception as e:
        logger.error(f"导出连续OK后NG报告失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': f'导出失败: {str(e)}'}), 500


@task_mgmt_bp.route('/export/stable-then-fail', methods=['GET'])
def export_stable_then_fail():
    """
    导出连续3-9次OK后一直NG的脚本分析报告（从历史表）
    
    分析脚本在历史执行中的状态变化：
    - 找出曾经连续N次OK（稳定），之后一直NG的脚本
    - N从3到9，每个N的结果保存到不同的sheet页
    - 这些脚本可能存在潜在的bug或环境变化导致的问题
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from datetime import datetime, date
        from io import BytesIO
        from flask import send_file
        from sqlalchemy import text
        from collections import defaultdict
        import logging
        from models import ScriptExecutionHistory
        
        logger = logging.getLogger(__name__)
        
        version = request.args.get('version', 'V9')
        min_ok_count = 3  # 最少连续OK次数
        max_ok_count = 9  # 最多连续OK次数
        ng_keywords = ['ng', 'fail', 'error', 'not support']
        ok_keywords = ['ok', 'pass']
        
        logger.info(f"导出稳定后失败报告: version={version}, OK次数范围: {min_ok_count}-{max_ok_count}")
        
        def is_ok(status):
            if not status:
                return False
            s = status.strip().lower()
            return any(kw in s for kw in ok_keywords)
        
        def is_ng(status):
            if not status:
                return False
            s = status.strip().lower()
            return any(kw in s for kw in ng_keywords)
        
        def analyze_stable_then_fail(execs, script_info, stable_ok_count):
            """分析连续N次OK后持续NG的脚本"""
            results = []
            for sid, execs_list in execs.items():
                if len(execs_list) < stable_ok_count + 1:
                    continue
                
                # 排除最近执行记录是OK的脚本（可能问题已被解决）
                if is_ok(execs_list[-1].status):
                    continue
                
                # 寻找满足"连续N次OK后后续都是NG"的位置
                # 遍历所有位置，检查是否有连续N次OK且后续都是NG的情况
                found_stable_start_idx = -1
                for i in range(len(execs_list) - stable_ok_count + 1):
                    # 检查当前位置开始的N次是否都是OK
                    slice_execs = execs_list[i:i + stable_ok_count]
                    if all(is_ok(e.status) for e in slice_execs):
                        # 检查后续是否都是NG（后续必须有至少1次执行）
                        subsequent_execs = execs_list[i + stable_ok_count:]
                        if len(subsequent_execs) > 0 and all(is_ng(e.status) for e in subsequent_execs):
                            found_stable_start_idx = i
                            # 不break，继续找最后一个满足条件的位置（这样记录的稳定期是最晚的）
                
                if found_stable_start_idx == -1:
                    continue
                
                stable_end_idx = found_stable_start_idx + stable_ok_count - 1
                stable_execs = execs_list[found_stable_start_idx:stable_end_idx + 1]
                subsequent_execs = execs_list[stable_end_idx + 1:]
                
                name, path, ver, team, current_status = script_info[sid]
                stable_start_time = stable_execs[0].executed_at
                stable_end_time = stable_execs[-1].executed_at
                first_ng = subsequent_execs[0]
                first_ng_time = first_ng.executed_at
                first_ng_reason = first_ng.itc_ng_reason or first_ng.error_message or ''
                last_ng = subsequent_execs[-1]
                last_ng_time = last_ng.executed_at
                last_ng_reason = last_ng.itc_ng_reason or last_ng.error_message or ''
                ng_count = len(subsequent_execs)
                
                results.append({
                    '脚本ID': sid,
                    '脚本名称': name or '',
                    '脚本路径': path or '',
                    '版本': ver or '',
                    '所属小组': team or '',
                    '当前状态': current_status or '',
                    '稳定期开始时间': stable_start_time.strftime('%Y-%m-%d %H:%M:%S') if stable_start_time else '',
                    '稳定期结束时间': stable_end_time.strftime('%Y-%m-%d %H:%M:%S') if stable_end_time else '',
                    '稳定期OK次数': stable_ok_count,
                    '首次NG时间': first_ng_time.strftime('%Y-%m-%d %H:%M:%S') if first_ng_time else '',
                    '首次NG原因': first_ng_reason[:200] if first_ng_reason else '',
                    'NG持续次数': ng_count,
                    '最近NG时间': last_ng_time.strftime('%Y-%m-%d %H:%M:%S') if last_ng_time else '',
                    '最近NG原因': last_ng_reason[:200] if last_ng_reason else '',
                    '总执行记录数': len(execs_list),
                    '分析结论': f'脚本曾稳定运行{stable_ok_count}次，随后持续失败，可能存在代码缺陷或环境变化'
                })
            return results
        
        # 查询有效历史执行记录（NOT TEST和NOT SUPPORT不算次数，按时间升序）
        sql = text("""
            SELECT
                e.id AS exec_id,
                e.script_id,
                e.status,
                e.executed_at,
                e.itc_ng_reason,
                e.error_message,
                s.script_name,
                s.script_path,
                s.version,
                s.team_name,
                s.status AS current_status
            FROM script_executions_history e
            JOIN test_scripts s ON s.id = e.script_id
            WHERE s.version = :version
              AND e.status IS NOT NULL
              AND e.status != 'NOT TEST'
              AND e.status != 'NOT SUPPORT'
            ORDER BY e.script_id, e.executed_at ASC
        """)
        
        rows = db.session.execute(sql, {'version': version}).fetchall()
        logger.info(f"查询到 {len(rows)} 条历史执行记录")
        
        # 按 script_id 分组
        script_execs = defaultdict(list)
        script_info = {}
        
        for row in rows:
            script_execs[row.script_id].append(row)
            if row.script_id not in script_info:
                script_info[row.script_id] = (row.script_name, row.script_path, row.version, row.team_name, row.current_status)
        
        logger.info(f"共 {len(script_execs)} 个有历史记录的脚本")
        
        # 分析不同OK次数的结果
        all_results = {}
        for ok_count in range(min_ok_count, max_ok_count + 1):
            results = analyze_stable_then_fail(script_execs, script_info, ok_count)
            all_results[ok_count] = results
            logger.info(f"连续{ok_count}次OK后持续NG: 找到 {len(results)} 个脚本")
        
        # 创建Excel（多个sheet）
        wb = Workbook()
        # 删除默认sheet
        default_sheet = wb.active
        wb.remove(default_sheet)
        
        title_font = Font(name='微软雅黑', size=16, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='C00000', end_color='C00000', fill_type='solid')
        header_font = Font(name='微软雅黑', size=12, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='5B9BD5', end_color='5B9BD5', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        data_font = Font(name='微软雅黑', size=11)
        data_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        
        headers = ['脚本ID', '脚本名称', '脚本路径', '版本', '所属小组', '当前状态', '稳定期开始时间', '稳定期结束时间', '稳定期OK次数', '首次NG时间', '首次NG原因', 'NG持续次数', '最近NG时间', '最近NG原因', '总执行记录数', '分析结论']
        
        def write_sheet(ws, results, ok_count):
            """写入单个sheet的数据"""
            ws.merge_cells('A1:P1')
            cell = ws['A1']
            cell.value = f'连续{ok_count}次OK后持续NG的脚本 - 共 {len(results)} 条'
            cell.font = title_font
            cell.fill = title_fill
            cell.alignment = header_alignment
            ws.row_dimensions[1].height = 30
            
            for col, header in enumerate(headers, start=1):
                cell = ws.cell(row=2, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            for i, row_data in enumerate(results, start=1):
                for col, key in enumerate(headers, start=1):
                    cell = ws.cell(row=i+2, column=col, value=row_data.get(key, ''))
                    cell.font = data_font
                    cell.alignment = data_alignment
                    cell.border = thin_border
                    # NG持续次数着色
                    if col == 12:  # NG持续次数
                        try:
                            ng_count = int(row_data.get(key, 0))
                            if ng_count >= 5:
                                cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                                cell.font = Font(name='微软雅黑', size=11, color='9C0006')
                            elif ng_count >= 3:
                                cell.fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
                        except:
                            pass
            
            for col_idx in range(1, 17):
                ws.column_dimensions[chr(64+col_idx)].width = 20
            # Q列宽度调整
            ws.column_dimensions['P'].width = 40
        
        # 为每个OK次数创建sheet（按从多到少的顺序，9次最先显示）
        for ok_count in range(max_ok_count, min_ok_count - 1, -1):
            results = all_results[ok_count]
            ws = wb.create_sheet(title=f'连续{ok_count}次OK后NG')
            write_sheet(ws, results, ok_count)
        
        # 创建汇总sheet
        ws_summary = wb.create_sheet(title='汇总统计', index=0)
        ws_summary.merge_cells('A1:C1')
        cell = ws_summary['A1']
        cell.value = '稳定后失败分析汇总'
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = header_alignment
        ws_summary.row_dimensions[1].height = 30
        
        summary_headers = ['连续OK次数', '脚本数量', '分析说明']
        for col, header in enumerate(summary_headers, start=1):
            cell = ws_summary.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        total_scripts = 0
        for i, ok_count in enumerate(range(max_ok_count, min_ok_count - 1, -1), start=1):
            count = len(all_results[ok_count])
            total_scripts += count
            description = f'曾经连续{ok_count}次OK，之后所有执行都NG/ERROR/fail'
            
            cell = ws_summary.cell(row=i+2, column=1, value=f'{ok_count}次')
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border
            
            cell = ws_summary.cell(row=i+2, column=2, value=count)
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border
            if count > 0:
                cell.fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
            
            cell = ws_summary.cell(row=i+2, column=3, value=description)
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border
        
        # 添加总计行
        cell = ws_summary.cell(row=max_ok_count - min_ok_count + 4, column=1, value='总计')
        cell.font = Font(name='微软雅黑', size=11, bold=True)
        cell.alignment = data_alignment
        cell.border = thin_border
        
        cell = ws_summary.cell(row=max_ok_count - min_ok_count + 4, column=2, value=total_scripts)
        cell.font = Font(name='微软雅黑', size=11, bold=True)
        cell.alignment = data_alignment
        cell.border = thin_border
        
        cell = ws_summary.cell(row=max_ok_count - min_ok_count + 4, column=3, value='所有稳定后失败脚本的总数')
        cell.font = Font(name='微软雅黑', size=11, bold=True)
        cell.alignment = data_alignment
        cell.border = thin_border
        
        ws_summary.column_dimensions['A'].width = 15
        ws_summary.column_dimensions['B'].width = 12
        ws_summary.column_dimensions['C'].width = 50
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f'稳定后失败分析_{version}_{date.today().strftime("%Y%m%d")}.xlsx'
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name=filename)
    
    except Exception as e:
        logger.error(f"导出稳定后失败报告失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': f'导出失败: {str(e)}'}), 500


# ==================== SVN同步功能 ====================

import threading
import time

# SVN同步状态存储
_svn_sync_status = {
    'running': False,
    'start_time': None,
    'end_time': None,
    'result': None,
    'error': None,
    'progress': '',
    'log': []
}

def run_svn_sync_background():
    """后台执行SVN同步"""
    global _svn_sync_status
    
    try:
        from svn_incremental_sync import SVNIncrementalSync
        
        _svn_sync_status['running'] = True
        _svn_sync_status['start_time'] = datetime.now()
        _svn_sync_status['end_time'] = None
        _svn_sync_status['result'] = None
        _svn_sync_status['error'] = None
        _svn_sync_status['progress'] = '正在连接数据库...'
        _svn_sync_status['log'] = ['开始SVN同步...']
        
        sync = SVNIncrementalSync()
        
        _svn_sync_status['progress'] = '正在扫描SVN仓库...'
        _svn_sync_status['log'].append('扫描SVN仓库（约需30分钟）')
        
        # 执行同步（启用安全保护，未传 force 参数）
        diff_results = sync.run(add_new=True, preview=False)
        
        # 统计结果（to_mark_deleted和new_scripts是set类型，需要用len获取数量）
        total_deleted = sum(len(r.get('to_mark_deleted', set())) for r in diff_results)
        total_new = sum(len(r.get('new_scripts', set())) for r in diff_results)
        
        # 收集被跳过的版本信息
        skipped_versions = []
        for r in diff_results:
            if r.get('skipped'):
                skipped_versions.append({
                    'version': r.get('version'),
                    'reason': r.get('skip_reason', '未知原因'),
                    'svn_count': r.get('svn_count', 0),
                    'db_count': r.get('db_count', 0)
                })
        
        if skipped_versions:
            _svn_sync_status['log'].append(f"⚠️ 以下版本被跳过（安全保护）：")
            for sv in skipped_versions:
                _svn_sync_status['log'].append(
                    f"  - {sv['version']}: {sv['reason']} "
                    f"(SVN: {sv['svn_count']}, DB: {sv['db_count']})"
                )
        
        _svn_sync_status['result'] = {
            'deleted_count': total_deleted,
            'new_count': total_new,
            'skipped_versions': skipped_versions,
            'diff_results': diff_results
        }
        
        if skipped_versions:
            _svn_sync_status['progress'] = f'同步完成（跳过 {len(skipped_versions)} 个版本）！'
            _svn_sync_status['log'].append(
                f'同步完成：标记删除 {total_deleted} 个，SVN新增 {total_new} 个，'
                f'跳过 {len(skipped_versions)} 个版本（安全保护）'
            )
        else:
            _svn_sync_status['progress'] = '同步完成！'
            _svn_sync_status['log'].append(f'同步完成：标记删除 {total_deleted} 个，SVN新增 {total_new} 个')
        
    except Exception as e:
        import traceback
        _svn_sync_status['error'] = str(e)
        _svn_sync_status['progress'] = '同步失败'
        _svn_sync_status['log'].append(f'同步失败: {str(e)}')
        logger.error(f"SVN同步失败: {e}")
        logger.error(traceback.format_exc())
    
    finally:
        _svn_sync_status['running'] = False
        _svn_sync_status['end_time'] = datetime.now()


@task_mgmt_bp.route('/svn-sync/status', methods=['GET'])
def get_svn_sync_status():
    """获取SVN同步状态"""
    # 处理结果中的set类型，转换为list以便JSON序列化
    result = _svn_sync_status['result']
    if result and 'diff_results' in result:
        # 将diff_results中的set转换为list
        serializable_diff_results = []
        for r in result['diff_results']:
            serializable_r = {
                'version': r.get('version'),
                'to_mark_deleted': list(r.get('to_mark_deleted', set())),
                'new_scripts': list(r.get('new_scripts', set())),
                'already_deleted': list(r.get('already_deleted', set())),
                'svn_count': r.get('svn_count', 0),
                'db_count': r.get('db_count', 0),
                # 新增跳过信息
                'skipped': r.get('skipped', False),
                'skip_reason': r.get('skip_reason')
            }
            serializable_diff_results.append(serializable_r)
        result = {
            'deleted_count': result.get('deleted_count', 0),
            'new_count': result.get('new_count', 0),
            'skipped_versions': result.get('skipped_versions', []),
            'diff_results': serializable_diff_results
        }
    
    return jsonify({
        'running': _svn_sync_status['running'],
        'start_time': _svn_sync_status['start_time'].isoformat() if _svn_sync_status['start_time'] else None,
        'end_time': _svn_sync_status['end_time'].isoformat() if _svn_sync_status['end_time'] else None,
        'progress': _svn_sync_status['progress'],
        'result': result,
        'error': _svn_sync_status['error'],
        'log': _svn_sync_status['log'][-10:]  # 最近10条日志
    })


@task_mgmt_bp.route('/svn-sync/trigger', methods=['POST'])
def trigger_svn_sync():
    """触发SVN同步"""
    global _svn_sync_status
    
    if _svn_sync_status['running']:
        return jsonify({
            'success': False,
            'error': 'SVN同步正在进行中，请稍后再试'
        }), 400
    
    # 启动后台同步线程
    thread = threading.Thread(target=run_svn_sync_background)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'success': True,
        'message': 'SVN同步已启动，预计需要30-40分钟完成',
        'estimated_time': '30-40分钟'
    })


@task_mgmt_bp.route('/ai-analysis/by-name', methods=['POST'])
def analyze_by_script_name():
    """
    根据脚本名称批量分析AI
    
    Body参数:
    - script_names: 脚本名称列表（必填）
    - force: 是否强制分析（即使状态是OK，默认False）
    """
    data = request.json
    script_names = data.get('script_names', [])
    force = data.get('force', False)
    
    if not script_names:
        return jsonify({'error': '请提供脚本名称列表 script_names'}), 400
    
    if not isinstance(script_names, list):
        script_names = [script_names]
    
    try:
        from models import AIAnalysisResult
        
        results = []
        
        for script_name in script_names:
            # 根据脚本名称查找
            script = TestScript.query.filter(
                TestScript.script_name == script_name
            ).first()
            
            if not script:
                results.append({
                    'script_name': script_name,
                    'status': 'not_found',
                    'message': '脚本不存在'
                })
                continue
            
            # 检查状态
            if not force and script.status in ['nottest', 'OK']:
                results.append({
                    'script_name': script_name,
                    'script_id': script.id,
                    'status': 'skipped',
                    'message': f'脚本状态为{script.status}，无需AI分析'
                })
                continue
            
            # 获取最近执行记录
            recent_execution = ScriptExecution.query.filter(
                ScriptExecution.script_id == script.id,
                ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
            ).order_by(desc(ScriptExecution.executed_at)).first()
            
            # 获取日志
            log_content = None
            if recent_execution:
                log_content = get_log_content_for_ai(recent_execution)
            
            # 调用AI分析
            result = integrated_analysis.analyze_failure(
                script_name=script.script_name,
                error_message=script.error_message,
                log_content=log_content,
                script_content=None,
                script_id=script.id,
                execution_id=recent_execution.id if recent_execution else None
            )
            
            if result:
                results.append({
                    'script_name': script_name,
                    'script_id': script.id,
                    'status': 'success',
                    'category': result.get('category'),
                    'reason': result.get('reason', '')[:100],
                    'confidence': result.get('confidence')
                })
            else:
                results.append({
                    'script_name': script_name,
                    'script_id': script.id,
                    'status': 'failed',
                    'message': 'AI分析失败'
                })
        
        return jsonify({
            'success': True,
            'total': len(script_names),
            'results': results
        })
        
    except Exception as e:
        logger.error(f"按名称分析失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


# ITC任务AI分析状态
_itc_ai_analysis_status = {
    'running': False,
    'progress': '',
    'start_time': None,
    'result_file': None,
    'error': None
}


@task_mgmt_bp.route('/itc-ai-analysis/start', methods=['POST'])
def start_itc_ai_analysis():
    """
    启动ITC任务AI分析
    
    Body参数:
    - task_ids: 任务ID列表（逗号分隔）
    - only_stable: 是否只分析稳定脚本（默认false）
    - version: 版本号（当only_stable为true时必填）
    """
    global _itc_ai_analysis_status
    
    if _itc_ai_analysis_status['running']:
        return jsonify({
            'success': False,
            'error': 'AI分析正在进行中，请稍后再试',
            'status': _itc_ai_analysis_status
        }), 400
    
    data = request.json or {}
    task_ids_str = data.get('task_ids', '')
    only_stable = data.get('only_stable', False)
    version = data.get('version', 'V9')  # 获取version参数，默认V9
    
    if not task_ids_str:
        return jsonify({'success': False, 'error': '请提供任务ID列表'}), 400
    
    task_ids = [t.strip() for t in task_ids_str.split(',') if t.strip()]
    
    if not task_ids:
        return jsonify({'success': False, 'error': '任务ID列表为空'}), 400
    
    logger.info(f"启动ITC任务AI分析: task_ids={task_ids}, only_stable={only_stable}, version={version}")
    
    # 重置状态
    _itc_ai_analysis_status = {
        'running': True,
        'progress': '初始化...',
        'start_time': datetime.now().isoformat(),
        'result_file': None,
        'error': None,
        'task_ids': task_ids,
        'only_stable': only_stable,
        'version': version
    }
    
    # 启动后台分析线程
    import threading
    
    def run_itc_ai_analysis_background():
        global _itc_ai_analysis_status
        thread_name = threading.current_thread().name
        logger.info(f"[{thread_name}] 开始ITC任务AI分析")
        
        try:
            from app import app
            with app.app_context():
                # 导入分析脚本
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    "analyze_itc_tasks",
                    os.path.join(os.path.dirname(__file__), "ai分析itc", "analyze_itc_tasks.py")
                )
                analyze_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(analyze_module)
                
                # 执行分析
                _itc_ai_analysis_status['progress'] = '获取ITC任务数据...'                
                result_file = analyze_module.main_with_args(
                    task_ids=_itc_ai_analysis_status['task_ids'],
                    only_stable=_itc_ai_analysis_status['only_stable'],
                    version=_itc_ai_analysis_status['version']
                )
                
                _itc_ai_analysis_status['progress'] = '分析完成'
                _itc_ai_analysis_status['result_file'] = result_file
                _itc_ai_analysis_status['running'] = False
                logger.info(f"[{thread_name}] ITC任务AI分析完成: {result_file}")
                
        except Exception as e:
            logger.error(f"[{thread_name}] ITC任务AI分析失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            _itc_ai_analysis_status['error'] = str(e)
            _itc_ai_analysis_status['progress'] = '分析失败'
            _itc_ai_analysis_status['running'] = False
    
    thread = threading.Thread(target=run_itc_ai_analysis_background)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'success': True,
        'message': f'ITC任务AI分析已启动，将分析任务: {task_ids}',
        'task_count': len(task_ids),
        'only_stable': only_stable
    })


@task_mgmt_bp.route('/itc-ai-analysis/status', methods=['GET'])
def get_itc_ai_analysis_status():
    """获取ITC任务AI分析状态"""
    return jsonify(_itc_ai_analysis_status)


@task_mgmt_bp.route('/itc-ai-analysis/result', methods=['GET'])
def get_itc_ai_analysis_result():
    """获取ITC任务AI分析结果"""
    result_file = _itc_ai_analysis_status.get('result_file')
    
    if not result_file or not os.path.exists(result_file):
        return jsonify({'error': '结果文件不存在'}), 404
    
    try:
        import pandas as pd
        df = pd.read_excel(result_file)
        
        # 转换为JSON格式返回
        result_data = df.to_dict(orient='records')
        
        # 统计信息
        stats = {
            'total': len(df),
            'categories': df['AI分析分类'].value_counts().to_dict() if 'AI分析分类' in df.columns else {}
        }
        
        return jsonify({
            'success': True,
            'file': result_file,
            'stats': stats,
            'data': result_data[:100]  # 只返回前100条，避免响应过大
        })
        
    except Exception as e:
        logger.error(f"读取分析结果失败: {e}")
        return jsonify({'error': str(e)}), 500


@task_mgmt_bp.route('/itc-ai-analysis/download', methods=['GET'])
def download_itc_ai_analysis_result():
    """下载ITC任务AI分析结果Excel文件"""
    file_path = request.args.get('file', '')
    
    if not file_path:
        return jsonify({'error': '未指定文件路径'}), 400
    
    # 安全检查：确保文件路径在允许的目录内
    allowed_dir = os.path.join(os.path.dirname(__file__), 'ai分析itc')
    if not os.path.abspath(file_path).startswith(os.path.abspath(allowed_dir)):
        return jsonify({'error': '非法文件路径'}), 403
    
    if not os.path.exists(file_path):
        return jsonify({'error': '文件不存在'}), 404
    
    try:
        from flask import send_file
        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path)
        )
    except Exception as e:
        logger.error(f"下载文件失败: {e}")
        return jsonify({'error': str(e)}), 500
