"""
ITC执行任务API
支持自定义脚本筛选、动态Rack选择、任务创建等功能
"""
from flask import Blueprint, request, jsonify
from models import db, TestScript, RerunTask, RerunTaskScript
from sqlalchemy import text, func
from datetime import datetime
import requests
import json
import logging

logger = logging.getLogger(__name__)

itc_task_bp = Blueprint('itc_task', __name__, url_prefix='/api/itc-task')


@itc_task_bp.route('/get-versions', methods=['GET'])
def get_versions():
    """
    获取数据库中可用的版本列表
    
    返回各版本及其脚本数量
    """
    try:
        # 查询数据库中所有活跃版本的脚本数量
        result = db.session.execute(text("""
            SELECT version, COUNT(*) as script_count
            FROM test_scripts
            WHERE svn_status = 'active'
            GROUP BY version
            ORDER BY version
        """)).all()
        
        versions = [{'version': r[0], 'script_count': r[1]} for r in result]
        
        return jsonify({
            'success': True,
            'versions': versions
        })
        
    except Exception as e:
        logger.error(f'获取版本列表失败: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/get-teams', methods=['GET'])
def get_teams():
    """
    获取数据库中可用的小组列表
    
    返回各小组及其脚本数量
    """
    try:
        version = request.args.get('version', '')
        
        if version:
            result = db.session.execute(text("""
                SELECT team_name, COUNT(*) as script_count
                FROM test_scripts
                WHERE svn_status = 'active' AND FIND_IN_SET(:product, product)
                GROUP BY team_name
                ORDER BY team_name
            """), {'product': product}).all()
        else:
            result = db.session.execute(text("""
                SELECT team_name, COUNT(*) as script_count
                FROM test_scripts
                WHERE svn_status = 'active'
                GROUP BY team_name
                ORDER BY team_name
            """)).all()
        
        teams = [{'team_name': r[0] if r[0] else '未知', 'script_count': r[1]} for r in result]
        
        return jsonify({
            'success': True,
            'teams': teams
        })
        
    except Exception as e:
        logger.error(f'获取小组列表失败: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/get-racks', methods=['GET'])
def get_racks():
    """
    从ITC接口获取可用的Rack列表
    
    接口地址: http://10.41.38.25:8888/api/operations/racks/active
    """
    try:
        # 调用ITC接口获取Rack列表
        rack_api_url = "http://10.41.38.25:8888/api/operations/racks/active"
        
        response = requests.get(rack_api_url, timeout=30)
        
        if response.status_code != 200:
            logger.error(f'Rack接口返回错误: {response.status_code}')
            return jsonify({
                'success': False,
                'error': f'Rack接口返回错误: {response.status_code}'
            }), 500
        
        data = response.json()
        
        racks = []
        for rack in data.get('data', []):
            racks.append({
                'id': rack.get('id'),
                'rack_name': rack.get('rack_name'),
                'lab_id': rack.get('lab_id'),
                'lab_name': rack.get('lab_name'),
                'server_ip': rack.get('server_ip'),
                'status': rack.get('status'),
                'purpose': rack.get('purpose', ''),
                'manager': rack.get('manager', ''),
                'env_available': rack.get('env_available', False)
            })
        
        return jsonify({
            'success': True,
            'racks': racks,
            'total': len(racks)
        })
        
    except requests.exceptions.Timeout:
        logger.error('Rack接口超时')
        return jsonify({'success': False, 'error': 'Rack接口请求超时'}), 500
    except requests.exceptions.RequestException as e:
        logger.error(f'Rack接口请求失败: {e}')
        return jsonify({'success': False, 'error': f'Rack接口请求失败: {str(e)}'}), 500
    except Exception as e:
        logger.error(f'获取Rack列表失败: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/filter-scripts', methods=['POST'])
def filter_scripts():
    """
    根据过滤条件获取脚本列表（支持分页）
    
    支持的过滤条件：
    - version: 版本列表（多选）
    - team_name: 小组列表（多选）
    - status: 脚本状态列表（多选）
    - execution_status: 执行状态（never_run/not_executed_3days/recent_failed）
    - is_flaky: 是否flaky
    - keyword: 关键词搜索
    - page: 页码（默认1）
    - per_page: 每页数量（默认50，可选10/20/50/100/200）
    """
    try:
        data = request.json or {}
        
        versions = data.get('version', [])
        team_names = data.get('team_name', [])
        statuses = data.get('status', [])
        execution_status = data.get('execution_status', '')
        is_flaky = data.get('is_flaky')
        keyword = data.get('keyword', '')
        page = data.get('page', 1)
        per_page = data.get('per_page', 50)  # 默认每页50条
        
        # 构建基础查询条件
        conditions = []
        params = {}
        
        # 版本过滤
        if versions and len(versions) > 0:
            if len(versions) == 1:
                conditions.append("FIND_IN_SET(:product, ts.product)")
                params['version_single'] = versions[0]
            else:
                conditions.append("ts.version IN :versions")
                params['versions'] = tuple(versions)
        
        # 小组过滤
        if team_names and len(team_names) > 0:
            if len(team_names) == 1:
                conditions.append("ts.team_name = :team_single")
                params['team_single'] = team_names[0]
            else:
                conditions.append("ts.team_name IN :team_names")
                params['team_names'] = tuple(team_names)
        
        # 状态过滤
        if statuses and len(statuses) > 0:
            if len(statuses) == 1:
                conditions.append("ts.status = :status_single")
                params['status_single'] = statuses[0]
            else:
                conditions.append("ts.status IN :statuses")
                params['statuses'] = tuple(statuses)
        
        # Flaky过滤
        if is_flaky is not None:
            if is_flaky:
                conditions.append("ts.is_flaky = 1")
            else:
                conditions.append("ts.is_flaky = 0")
        
        # 关键词搜索
        if keyword:
            conditions.append("ts.script_name LIKE :keyword")
            params['keyword'] = f'%{keyword}%'
        
        # 执行状态过滤
        if execution_status == 'never_run':
            conditions.append("(ts.last_run IS NULL OR ts.execution_count = 0)")
        elif execution_status == 'not_executed_3days':
            conditions.append("(ts.last_run IS NULL OR ts.last_run < DATE_SUB(NOW(), INTERVAL 3 DAY)) AND ts.team_name NOT IN ('暂不支持', 'Netconf')")
        elif execution_status == 'recent_failed':
            conditions.append("ts.status IN ('NG', 'ERROR')")  # 简化为查询当前状态
        
        # 构建WHERE条件
        where_clause = "ts.svn_status = 'active'"
        if conditions:
            where_clause += " AND " + " AND ".join(conditions)
        
        # 1. 先查询总数
        count_query = f"SELECT COUNT(*) FROM test_scripts ts WHERE {where_clause}"
        total_count = db.session.execute(text(count_query), params).scalar()
        
        # 计算总页数
        total_pages = (total_count + per_page - 1) // per_page if total_count > 0 else 0
        
        # 2. 分页查询数据
        offset = (page - 1) * per_page
        data_query = f"""
            SELECT ts.id, ts.script_name, ts.script_path, ts.team_name, ts.status, 
                   ts.last_run, ts.is_flaky, ts.version, ts.execution_count
            FROM test_scripts ts
            WHERE {where_clause}
            ORDER BY ts.team_name, ts.script_name
            LIMIT {per_page} OFFSET {offset}
        """
        
        result = db.session.execute(text(data_query), params).all()
        
        scripts = []
        for r in result:
            scripts.append({
                'script_id': r[0],
                'script_name': r[1],
                'script_path': r[2],
                'team_name': r[3] if r[3] else '未知',
                'status': r[4] if r[4] else 'NULL',
                'last_run': str(r[5]) if r[5] else '',
                'is_flaky': bool(r[6]),
                'version': r[7],
                'execution_count': r[8] if r[8] else 0
            })
        
        return jsonify({
            'success': True,
            'total_count': total_count,  # 总数量
            'total_pages': total_pages,  # 总页数
            'page': page,                # 当前页
            'per_page': per_page,        # 每页数量
            'scripts': scripts
        })
        
    except Exception as e:
        logger.error(f'过滤脚本失败: {e}')
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/create', methods=['POST'])
def create_task():
    """
    创建自定义ITC任务
    
    参数：
    - task_name: 任务名称
    - version: 版本号（从选中的脚本中提取主要版本）
    - script_ids: 选中的脚本ID列表
    - rack_ids: 选中的Rack ID列表
    - description: 任务描述（可选）
    """
    try:
        data = request.json or {}
        
        task_name = data.get('task_name', '')
        version = data.get('version', 'V9')
        script_ids = data.get('script_ids', [])
        rack_ids = data.get('rack_ids', [])
        description = data.get('description', '')
        
        if not script_ids:
            return jsonify({'success': False, 'error': '请选择要执行的脚本'}), 400
        
        if not rack_ids:
            return jsonify({'success': False, 'error': '请选择要使用的Rack'}), 400
        
        if not task_name:
            task_name = f'ITC任务_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
        
        logger.info(f'创建ITC任务: task_name={task_name}, scripts={len(script_ids)}, racks={len(rack_ids)}')
        
        # 获取脚本信息
        scripts = TestScript.query.filter(TestScript.id.in_(script_ids)).all()
        
        if not scripts:
            return jsonify({'success': False, 'error': '未找到有效的脚本'}), 400
        
        script_infos = [{
            'script_id': s.id,
            'script_name': s.script_name,
            'script_path': s.script_path,
            'version': s.version,
            'team_name': s.team_name
        } for s in scripts if s.script_path]
        
        # 获取Rack信息
        rack_api_url = "http://10.41.38.25:8888/api/operations/racks/active"
        rack_response = requests.get(rack_api_url, timeout=30)
        rack_data = rack_response.json().get('data', [])
        
        selected_racks = [r for r in rack_data if r.get('id') in rack_ids]
        
        # 构建rack_info JSON
        rack_info = json.dumps(selected_racks, ensure_ascii=False)
        
        # 创建任务记录
        task = RerunTask(
            task_type='custom',
            task_name=task_name,
            description=description,
            task_source='custom',
            rack_info=rack_info,
            status='pending',
            total_scripts=len(script_infos),
            retry_count=0
        )
        db.session.add(task)
        db.session.flush()
        
        task_id = task.id
        
        # 创建脚本明细记录
        for info in script_infos:
            script_record = RerunTaskScript(
                rerun_task_id=task_id,
                script_id=info['script_id'],
                script_path=info['script_path'],
                status='pending'
            )
            db.session.add(script_record)
        
        db.session.commit()
        
        logger.info(f'任务记录创建成功: task_id={task_id}')
        
        # 调用ITC提交任务
        try:
            from allNgRun import getScriptTaskIdWithDynamicRack
            
            script_paths = [s['script_path'] for s in script_infos]
            
            # 构建动态rack配置
            rack_list_for_itc = []
            for rack in selected_racks:
                rack_list_for_itc.append({
                    'lab': rack.get('lab_name', ''),
                    'rack': [rack.get('rack_name', '')]
                })
            
            itc_task_ids = getScriptTaskIdWithDynamicRack(
                script_paths, 
                version, 
                task_name, 
                rack_list_for_itc
            )
            
            if itc_task_ids:
                # 更新任务状态
                task.itc_task_id = json.dumps(itc_task_ids)
                task.status = 'running'
                task.updated_at = datetime.now()
                db.session.commit()
                
                logger.info(f'ITC任务提交成功: itc_task_ids={itc_task_ids}')
                
                return jsonify({
                    'success': True,
                    'task_id': task_id,
                    'itc_task_ids': itc_task_ids,
                    'total_scripts': len(script_infos),
                    'message': f'已提交 {len(script_infos)} 个脚本到ITC执行'
                })
            else:
                # ITC提交失败
                task.status = 'failed'
                task.updated_at = datetime.now()
                db.session.commit()
                
                return jsonify({
                    'success': False,
                    'error': 'ITC任务提交失败',
                    'task_id': task_id
                }), 500
                
        except Exception as e:
            logger.error(f'ITC任务提交异常: {e}')
            task.status = 'failed'
            task.updated_at = datetime.now()
            db.session.commit()
            
            return jsonify({
                'success': False,
                'error': f'ITC任务提交异常: {str(e)}',
                'task_id': task_id
            }), 500
            
    except Exception as e:
        logger.error(f'创建任务失败: {e}')
        import traceback
        logger.error(traceback.format_exc())
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/task-scripts/<int:task_id>', methods=['GET'])
def get_task_scripts(task_id):
    """
    获取任务关联的脚本列表
    
    参数：
    - task_id: 任务ID
    """
    try:
        task = RerunTask.query.get(task_id)
        
        if not task:
            return jsonify({'success': False, 'error': '任务不存在'}), 404
        
        scripts = RerunTaskScript.query.filter_by(rerun_task_id=task_id).all()
        
        script_list = []
        for s in scripts:
            # 获取脚本详情
            ts = TestScript.query.get(s.script_id)
            script_list.append({
                'id': s.id,
                'script_id': s.script_id,
                'script_name': ts.script_name if ts else '',
                'script_path': s.script_path,
                'status': s.status,
                'rerun_result': s.rerun_result,
                'rerun_error_msg': s.rerun_error_msg,
                'itc_status_name': s.itc_status_name
            })
        
        return jsonify({
            'success': True,
            'task': {
                'id': task.id,
                'task_name': task.task_name,
                'task_type': task.task_type,
                'status': task.status,
                'total_scripts': task.total_scripts,
                'completed_scripts': task.completed_scripts,
                'passed_scripts': task.passed_scripts,
                'failed_scripts': task.failed_scripts
            },
            'scripts': script_list
        })
        
    except Exception as e:
        logger.error(f'获取任务脚本失败: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500


# 注册蓝图到app.py时需要添加以下代码:
# from itc_task_api import itc_task_bp
# app.register_blueprint(itc_task_bp)