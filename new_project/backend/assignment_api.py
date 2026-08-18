"""
脚本任务指派API
"""
from flask import Blueprint, request, jsonify
from models import db, ScriptAssignment, TestScript, NGAnalysis, User
from datetime import datetime, timedelta
from sqlalchemy import desc
import logging
from wechat_notification import send_assignment_notification
from notification_api import create_notification

logger = logging.getLogger(__name__)

# 创建蓝图
assignment_bp = Blueprint('assignment', __name__, url_prefix='/api/assignments')

@assignment_bp.route('/', methods=['GET'])
def get_assignments():
    """获取任务指派列表"""
    try:
        script_id = request.args.get('script_id', type=int)
        assignee = request.args.get('assignee')
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = ScriptAssignment.query
        
        if script_id:
            query = query.filter_by(script_id=script_id)
        if assignee:
            query = query.filter_by(assignee=assignee)
        if status:
            query = query.filter_by(status=status)
        
        pagination = query.order_by(desc(ScriptAssignment.assigned_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        assignments = [{
            'id': a.id,
            'script_id': a.script_id,
            'script_name': a.script.script_name if a.script else None,
            'assignee': a.assignee,
            'assigner': a.assigner,
            'problem_description': a.problem_description,
            'priority': a.priority,
            'status': a.status,
            'resolution': a.resolution,
            'resolution_type': a.resolution_type,
            'assigned_at': a.assigned_at.isoformat() if a.assigned_at else None,
            'started_at': a.started_at.isoformat() if a.started_at else None,
            'completed_at': a.completed_at.isoformat() if a.completed_at else None,
            'closed_at': a.closed_at.isoformat() if a.closed_at else None
        } for a in pagination.items]
        
        return jsonify({
            'success': True,
            'assignments': assignments,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
        
    except Exception as e:
        logger.error(f"获取任务指派列表失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@assignment_bp.route('/', methods=['POST'])
def create_assignment():
    """创建任务指派"""
    try:
        data = request.json
        
        # 验证必需字段
        required_fields = ['script_id', 'problem_description']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'缺少必需字段: {field}'}), 400
        
        # 检查脚本是否存在
        script = TestScript.query.get(data['script_id'])
        if not script:
            return jsonify({'success': False, 'error': '脚本不存在'}), 404
        
        # 查询该脚本的NG分析记录，获取修改人
        ng_analysis = NGAnalysis.query.filter_by(
            script_id=data['script_id'],
            status='analyzed'
        ).order_by(NGAnalysis.analyzed_at.desc()).first()
        
        # 优先使用传入的assignee（前端选择的分配人），如果没有则使用NG分析中的修改人
        assignee = data.get('assignee')
        if not assignee and ng_analysis and ng_analysis.assignee:
            assignee = ng_analysis.assignee
        if not assignee:
            assignee = '未指定'
        
        # 验证用户是否存在
        if assignee and assignee != '未指定':
            user = User.query.filter_by(username=assignee, status=1).first()
            if not user:
                return jsonify({
                    'success': False, 
                    'error': f'指派人 {assignee} 不存在或已被禁用，请先添加用户'
                }), 400
        
        # 更新NGAnalysis表的assignee字段（关键：同步修改人）
        if ng_analysis and assignee != '未指定':
            ng_analysis.assignee = assignee
            logger.info(f"更新NGAnalysis.assignee: script_id={data['script_id']}, assignee={assignee}")
        
        # 创建任务指派
        assignment = ScriptAssignment(
            script_id=data['script_id'],
            assignee=assignee,
            assigner=data.get('assigner', 'system'),
            problem_description=data['problem_description'],
            priority=data.get('priority', 'medium'),
            status='pending'
        )
        
        db.session.add(assignment)
        db.session.commit()
        
        logger.info(f"创建任务指派成功: {assignment.id}")
        
        # 创建系统通知
        try:
            # 查找被指派人用户
            assignee_user = User.query.filter_by(username=assignee, status=1).first()
            if assignee_user:
                create_notification(
                    user_id=assignee_user.id,
                    type='assignment',
                    title='新任务指派',
                    content=f'您有一个新的任务需要处理：{script.script_name}',
                    related_type='assignment',
                    related_id=assignment.id
                )
                logger.info(f"创建通知成功: 用户 {assignee}")
        except Exception as e:
            logger.error(f"创建通知失败: {e}")
        
        # 发送企业微信通知
        try:
            send_assignment_notification(
                assignee=assignee,
                script_name=script.script_name,
                problem_description=data['problem_description'],
                priority=data.get('priority', 'medium'),
                assigner=data.get('assigner', 'system'),
                assignment_id=assignment.id
            )
        except Exception as e:
            logger.error(f"发送企业微信通知失败: {e}")
            # 通知失败不影响任务创建
        
        return jsonify({
            'success': True,
            'assignment_id': assignment.id,
            'message': '任务指派成功'
        })
        
    except Exception as e:
        logger.error(f"创建任务指派失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@assignment_bp.route('/<int:assignment_id>', methods=['GET'])
def get_assignment(assignment_id):
    """获取单个任务指派详情"""
    try:
        assignment = ScriptAssignment.query.get(assignment_id)
        
        if not assignment:
            return jsonify({'success': False, 'error': '任务指派不存在'}), 404
        
        return jsonify({
            'success': True,
            'assignment': assignment.to_dict()
        })
        
    except Exception as e:
        logger.error(f"获取任务指派失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@assignment_bp.route('/<int:assignment_id>', methods=['PUT'])
def update_assignment(assignment_id):
    """更新任务指派"""
    try:
        assignment = ScriptAssignment.query.get(assignment_id)
        
        if not assignment:
            return jsonify({'success': False, 'error': '任务指派不存在'}), 404
        
        data = request.json
        
        # 更新字段
        if 'status' in data:
            old_status = assignment.status
            assignment.status = data['status']
            
            # 更新时间戳
            if data['status'] == 'in_progress' and old_status == 'pending':
                assignment.started_at = datetime.now()
            elif data['status'] == 'completed' and old_status != 'completed':
                assignment.completed_at = datetime.now()
            elif data['status'] == 'closed':
                assignment.closed_at = datetime.now()
        
        if 'resolution' in data:
            assignment.resolution = data['resolution']
        
        if 'resolution_type' in data:
            assignment.resolution_type = data['resolution_type']
        
        if 'priority' in data:
            assignment.priority = data['priority']
        
        db.session.commit()
        
        logger.info(f"更新任务指派成功: {assignment_id}")
        
        return jsonify({
            'success': True,
            'message': '任务更新成功'
        })
        
    except Exception as e:
        logger.error(f"更新任务指派失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@assignment_bp.route('/<int:assignment_id>', methods=['DELETE'])
def delete_assignment(assignment_id):
    """删除任务指派"""
    try:
        assignment = ScriptAssignment.query.get(assignment_id)
        
        if not assignment:
            return jsonify({'success': False, 'error': '任务指派不存在'}), 404
        
        db.session.delete(assignment)
        db.session.commit()
        
        logger.info(f"删除任务指派成功: {assignment_id}")
        
        return jsonify({
            'success': True,
            'message': '任务删除成功'
        })
        
    except Exception as e:
        logger.error(f"删除任务指派失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@assignment_bp.route('/stats', methods=['GET'])
def get_assignment_stats():
    """获取任务统计 - 使用原生SQL"""
    try:
        from sqlalchemy import text
        assignee = request.args.get('assignee')
        
        # 单次SQL查询获取所有统计
        params = {}
        where_clause = ""
        if assignee:
            where_clause = "WHERE assignee = :assignee"
            params['assignee'] = assignee
        
        stats_sql = text(f"""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'closed' THEN 1 ELSE 0 END) as closed
            FROM script_assignments
            {where_clause}
        """)
        
        stats = db.session.execute(stats_sql, params).first()
        
        return jsonify({
            'success': True,
            'stats': {
                'total': int(stats.total or 0),
                'pending': int(stats.pending or 0),
                'in_progress': int(stats.in_progress or 0),
                'completed': int(stats.completed or 0),
                'closed': int(stats.closed or 0)
            }
        })
        
    except Exception as e:
        logger.error(f"获取任务统计失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@assignment_bp.route('/users/search', methods=['GET'])
def search_users():
    """搜索用户（支持模糊搜索）"""
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = request.args.get('limit', 10, type=int)
        
        if not keyword:
            return jsonify({
                'success': True,
                'users': []
            })
        
        # 模糊搜索用户名和真实姓名
        users = User.query.filter(
            db.or_(
                User.username.like(f'%{keyword}%'),
                User.real_name.like(f'%{keyword}%')
            ),
            User.status == 1  # 只返回有效用户
        ).limit(limit).all()
        
        result = [{
            'id': u.id,
            'username': u.username,
            'name': u.real_name,
            'email': u.email,
            'department': u.team
        } for u in users]
        
        return jsonify({
            'success': True,
            'users': result
        })
        
    except Exception as e:
        logger.error(f"搜索用户失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@assignment_bp.route('/users/validate', methods=['GET'])
def validate_user():
    """验证用户是否存在"""
    try:
        username = request.args.get('username', '').strip()
        
        if not username:
            return jsonify({
                'success': False,
                'exists': False,
                'message': '用户名不能为空'
            })
        
        user = User.query.filter_by(username=username, status=1).first()
        
        if user:
            return jsonify({
                'success': True,
                'exists': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'name': user.real_name,
                    'email': user.email
                }
            })
        else:
            return jsonify({
                'success': True,
                'exists': False,
                'message': f'用户 {username} 不存在或已被禁用'
            })
        
    except Exception as e:
        logger.error(f"验证用户失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500
