"""
重跑任务API接口
提供Web界面来管理和监控重跑任务
"""
from flask import Blueprint, jsonify, request
from models import db, RerunTask, RerunTaskScript, TestScript
from datetime import datetime
from sqlalchemy import desc

rerun_bp = Blueprint('rerun', __name__, url_prefix='/api/rerun')


@rerun_bp.route('/tasks', methods=['GET'])
def get_rerun_tasks():
    """
    获取重跑任务列表
    
    Query参数:
    - status: 任务状态筛选
    - page: 页码
    - per_page: 每页数量
    """
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = RerunTask.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    pagination = query.order_by(desc(RerunTask.created_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    tasks = pagination.items
    
    return jsonify({
        'items': [{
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
            'completed_at': t.completed_at.isoformat() if t.completed_at else None,
            'progress': round(t.completed_scripts / t.total_scripts * 100, 1) if t.total_scripts > 0 else 0
        } for t in tasks],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })


@rerun_bp.route('/tasks/<int:task_id>', methods=['GET'])
def get_rerun_task_detail(task_id):
    """获取重跑任务详情"""
    task = RerunTask.query.get_or_404(task_id)
    
    # 获取脚本明细
    scripts = RerunTaskScript.query.filter_by(rerun_task_id=task_id).all()
    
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
        'scripts': [{
            'id': s.id,
            'script_id': s.script_id,
            'script_name': s.script.script_name if s.script else None,
            'script_path': s.script_path,
            'status': s.status,
            'rerun_result': s.rerun_result,
            'rerun_result_at': s.rerun_result_at.isoformat() if s.rerun_result_at else None,
            'rerun_error_msg': s.rerun_error_msg,
            'itc_script_id': s.itc_script_id,
            'itc_status': s.itc_status,
            'itc_result_type': s.itc_result_type,
            'itc_status_name': s.itc_status_name,
            'itc_ng_reason': s.itc_ng_reason,
            'updated_at': s.updated_at.isoformat() if s.updated_at else None
        } for s in scripts]
    })


@rerun_bp.route('/tasks/<int:task_id>/cancel', methods=['POST'])
def cancel_rerun_task(task_id):
    """取消重跑任务"""
    task = RerunTask.query.get_or_404(task_id)
    
    if task.status not in ['pending', 'running']:
        return jsonify({'error': '只能取消待执行或运行中的任务'}), 400
    
    task.status = 'cancelled'
    task.updated_at = datetime.now()
    db.session.commit()
    
    return jsonify({'success': True, 'message': '任务已取消'})


@rerun_bp.route('/tasks/<int:task_id>/retry', methods=['POST'])
def retry_rerun_task(task_id):
    """手动重试任务"""
    task = RerunTask.query.get_or_404(task_id)
    
    if task.status not in ['failed', 'completed']:
        return jsonify({'error': '只能重试失败或已完成的任务'}), 400
    
    task.status = 'retry_pending'
    task.updated_at = datetime.now()
    db.session.commit()
    
    return jsonify({'success': True, 'message': '任务已加入重试队列'})


@rerun_bp.route('/start', methods=['POST'])
def start_rerun():
    """
    手动启动重跑任务 - 立即提交到ITC
    
    Body参数:
    - version: 版本号
    - task_type: 任务类型 (failed/not_executed/all)
    - script_ids: 指定脚本ID列表（可选）
    """
    data = request.json
    version = data.get('version', 'V9')
    task_type = data.get('task_type', 'failed')
    script_ids = data.get('script_ids', [])
    
    try:
        # 获取脚本信息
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
            app = create_app()
            service = AutoRerunService(app)
            
            script_infos = []
            if task_type in ['failed', 'all']:
                failed_scripts = service.get_failed_scripts(version)
                script_infos.extend(failed_scripts)
            if task_type in ['not_executed', 'all']:
                not_executed = service.get_not_executed_scripts(version)
                script_infos.extend(not_executed)
            
            if not script_infos:
                return jsonify({'error': '没有需要重跑的脚本'}), 400
        
        if not script_infos:
            return jsonify({'error': '没有需要重跑的脚本'}), 400
        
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
        task_id = task.id
        
        # ========== 立即提交到ITC ==========
        from auto_rerun_service import AutoRerunService
        from flask import current_app
        service = AutoRerunService(current_app._get_current_object())
        
        # 提取脚本路径
        script_paths = [info['script_path'] for info in script_infos if info.get('script_path')]
        
        if script_paths:
            # 提交到ITC
            import json
            itc_task_ids = service.submit_rerun_task(script_paths, f'manual_{task_type}')
            
            if itc_task_ids:
                # 更新任务状态为running
                task = RerunTask.query.get(task_id)
                task.itc_task_id = json.dumps(itc_task_ids) if isinstance(itc_task_ids, list) else str(itc_task_ids)
                task.status = 'running'
                task.updated_at = datetime.now()
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'task_id': task_id,
                    'itc_task_ids': itc_task_ids,
                    'total_scripts': len(script_infos),
                    'message': '重跑任务已创建并提交到ITC'
                })
            else:
                # ITC提交失败
                task = RerunTask.query.get(task_id)
                task.status = 'failed'
                task.updated_at = datetime.now()
                db.session.commit()
                return jsonify({'error': 'ITC任务提交失败', 'task_id': task_id}), 500
        else:
            return jsonify({'error': '没有有效的脚本路径'}), 400
        
    except Exception as e:
        db.session.rollback()
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@rerun_bp.route('/trigger', methods=['POST'])
def trigger_rerun():
    """
    触发重跑任务（支持多种策略）
    
    Body参数:
    - version: 版本号（默认V9）
    - strategy: 重跑策略
        - failed: 失败脚本重跑（最近一次NG，前三次OK）
        - not_executed: 未执行脚本重跑
        - not_executed_3days: 超过三天未执行的脚本（排除暂不支持和Netconf）
        - all: 所有需要重跑的脚本
    """
    data = request.json or {}
    version = data.get('version', 'V9')
    strategy = data.get('strategy', 'failed')  # 默认使用failed策略
    
    try:
        from auto_rerun_service import AutoRerunService, create_app as _create_app
        _app = _create_app()
        service = AutoRerunService(_app)
        
        # 根据策略获取脚本
        script_infos = []
        strategy_name = {
            'failed': '失败脚本重跑',
            'not_executed': '未执行脚本重跑',
            'not_executed_3days': '超过三天未执行的脚本',
            'all': '所有需要重跑的脚本'
        }
        
        if strategy == 'failed':
            script_infos = service.get_recent_ng_but_prev_ok_scripts(version)
        elif strategy == 'not_executed':
            script_infos = service.get_not_executed_scripts(version)
        elif strategy == 'not_executed_3days':
            script_infos = service.get_not_executed_3days_scripts(version)
        elif strategy == 'all':
            failed_scripts = service.get_recent_ng_but_prev_ok_scripts(version)
            not_executed = service.get_not_executed_scripts(version)
            script_infos = failed_scripts + not_executed
        else:
            return jsonify({'error': f'未知的策略: {strategy}'}), 400
        
        if not script_infos:
            return jsonify({'error': f'没有符合 "{strategy_name.get(strategy, strategy)}" 策略的脚本'}), 400
        
        # 创建重跑任务记录
        task = RerunTask(
            task_type=strategy,
            status='pending',
            total_scripts=len(script_infos),
            retry_count=0
        )
        db.session.add(task)
        db.session.flush()
        
        for info in script_infos:
            script_record = RerunTaskScript(
                rerun_task_id=task.id,
                script_id=info['script_id'],
                script_path=info['script_path'],
                status='pending'
            )
            db.session.add(script_record)
        
        db.session.commit()
        task_id = task.id
        
        # 提交到ITC
        script_paths = [s['script_path'] for s in script_infos]
        itc_task_ids = service.submit_rerun_task(script_paths, strategy)
        
        if itc_task_ids:
            import json as _json
            task_obj = RerunTask.query.get(task_id)
            task_obj.itc_task_id = _json.dumps(itc_task_ids)
            task_obj.status = 'running'
            task_obj.updated_at = datetime.now()
            db.session.commit()
        else:
            task_obj = RerunTask.query.get(task_id)
            task_obj.status = 'failed'
            db.session.commit()
            return jsonify({'error': '提交ITC任务失败', 'task_id': task_id}), 500
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'itc_task_ids': itc_task_ids,
            'total_scripts': len(script_infos),
            'message': f'已提交 {len(script_infos)} 个脚本的重跑任务'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@rerun_bp.route('/tasks/<int:task_id>/poll', methods=['POST'])
def poll_rerun_task(task_id):
    """
    手动触发一次结果查询（调试/应急用）
    
    返回当前各脚本状态快照
    """
    try:
        from auto_rerun_service import AutoRerunService, create_app as _create_app
        _app = _create_app()
        service = AutoRerunService(_app)
        
        result = service.poll_and_update_rerun_results(task_id)
        
        if result.get('error'):
            return jsonify({'error': result['error']}), 400
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'done': result.get('done', False),
            'passed': result.get('passed', 0),
            'failed': result.get('failed', 0),
            'pending': result.get('pending', 0)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@rerun_bp.route('/preview', methods=['GET'])
def preview_rerun():
    """
    预览"最近一次NG前三次OK"策略命中的脚本（不提交任务）
    
    Query参数:
    - version: 版本号（默认V9）
    """
    version = request.args.get('version', 'V9')
    
    try:
        from auto_rerun_service import AutoRerunService, create_app as _create_app
        _app = _create_app()
        service = AutoRerunService(_app)
        
        script_infos = service.get_recent_ng_but_prev_ok_scripts(version)
        
        return jsonify({
            'total': len(script_infos),
            'version': version,
            'scripts': [{
                'script_id': s['script_id'],
                'script_name': s['script_name'],
                'script_path': s['script_path']
            } for s in script_infos]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@rerun_bp.route('/statistics', methods=['GET'])
def get_rerun_statistics():
    """获取重跑任务统计信息 - 使用原生SQL"""
    from sqlalchemy import text
    
    # 单次查询获取所有统计
    stats_sql = text("""
        SELECT 
            SUM(CASE WHEN status = 'completed' THEN passed_scripts ELSE 0 END) as total_passed,
            SUM(CASE WHEN status = 'completed' THEN total_scripts ELSE 0 END) as total_tested,
            SUM(total_scripts) as total_scripts,
            GROUP_CONCAT(DISTINCT status) as statuses
        FROM rerun_tasks
    """)
    stats = db.session.execute(stats_sql).first()
    
    # 统计各状态任务数
    status_sql = text("SELECT status, COUNT(*) as count FROM rerun_tasks GROUP BY status")
    status_stats = db.session.execute(status_sql).all()
    
    total_passed = int(stats.total_passed or 0)
    total_tested = int(stats.total_tested or 0)
    success_rate = round(total_passed / total_tested * 100, 1) if total_tested > 0 else 0
    
    return jsonify({
        'status_distribution': {stat.status: stat.count for stat in status_stats},
        'total_scripts': int(stats.total_scripts or 0),
        'total_passed': total_passed,
        'total_tested': total_tested,
        'success_rate': success_rate
    })


@rerun_bp.route('/stats', methods=['GET'])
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


@rerun_bp.route('/tasks/statuses', methods=['GET'])
def get_task_statuses():
    """获取数据库中实际存在的所有任务状态 - 使用原生SQL"""
    from sqlalchemy import text
    
    status_sql = text("SELECT status, COUNT(*) as count FROM rerun_tasks GROUP BY status")
    status_counts = db.session.execute(status_sql).all()
    
    status_map = {
        'pending': '待执行',
        'running': '运行中',
        'completed': '已完成',
        'failed': '失败',
        'retry_pending': '等待重试',
        'cancelled': '已取消'
    }
    
    return jsonify({
        'statuses': [
            {
                'value': s.status,
                'label': status_map.get(s.status, s.status),
                'count': s.count
            }
            for s in status_counts if s.status
        ]
    })
