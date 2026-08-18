"""
用户管理API
包含用户列表、创建、更新、删除等功能（管理员使用）
"""
from flask import Blueprint, request, jsonify
from models import db, User, UserLoginLog
from werkzeug.security import generate_password_hash
from datetime import datetime
from sqlalchemy import desc
import logging
from auth_api import admin_required

logger = logging.getLogger(__name__)

# 创建蓝图
user_bp = Blueprint('user', __name__, url_prefix='/api/users')


@user_bp.route('/', methods=['GET'])
@admin_required
def get_users(user):
    """获取用户列表"""
    try:
        # 查询参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '').strip()
        role = request.args.get('role', '')
        status_str = request.args.get('status', '')
        
        # 兼容字符串状态值（active/inactive）和数字（1/0）
        status = None
        if status_str == 'active':
            status = 1
        elif status_str == 'inactive':
            status = 0
        elif status_str.isdigit():
            status = int(status_str)
        
        # 构建查询
        query = User.query
        
        if search:
            query = query.filter(
                (User.username.contains(search)) |
                (User.real_name.contains(search)) |
                (User.email.contains(search))
            )
        
        if role:
            query = query.filter_by(role=role)
        
        if status is not None:
            query = query.filter_by(status=status)
        
        # 分页
        pagination = query.order_by(desc(User.created_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'success': True,
            'users': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page,
            'per_page': per_page
        })
        
    except Exception as e:
        logger.error(f'获取用户列表失败: {e}')
        return jsonify({'success': False, 'message': '获取用户列表失败'}), 500


@user_bp.route('/select-list', methods=['GET'])
def get_user_select_list():
    """获取用户选择列表（用于下拉选择）"""
    try:
        # 只返回启用的用户
        users = User.query.filter_by(status=1).order_by(User.real_name).all()
        
        return jsonify({
            'success': True,
            'users': [
                {
                    'id': u.id,
                    'username': u.username,
                    'real_name': u.real_name,
                    'display': f"{u.real_name} ({u.username})"
                }
                for u in users
            ]
        })
        
    except Exception as e:
        logger.error(f'获取用户选择列表失败: {e}')
        return jsonify({'success': False, 'message': '获取用户列表失败'}), 500


@user_bp.route('/<int:user_id>', methods=['GET'])
@admin_required
def get_user(user, user_id):
    """获取用户详情"""
    try:
        target_user = User.query.get(user_id)
        if not target_user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        # 获取最近登录记录
        recent_logs = UserLoginLog.query.filter_by(user_id=user_id)\
            .order_by(desc(UserLoginLog.login_time))\
            .limit(10).all()
        
        user_data = target_user.to_dict()
        user_data['recent_logs'] = [
            {
                'login_ip': log.login_ip,
                'login_time': log.login_time.isoformat() if log.login_time else None,
                'login_status': log.login_status
            }
            for log in recent_logs
        ]
        
        return jsonify({
            'success': True,
            'user': user_data
        })
        
    except Exception as e:
        logger.error(f'获取用户详情失败: {e}')
        return jsonify({'success': False, 'message': '获取用户详情失败'}), 500


@user_bp.route('/', methods=['POST'])
@admin_required
def create_user(user):
    """创建用户（管理员）"""
    try:
        data = request.json
        
        # 验证必填字段
        required_fields = ['username', 'password', 'real_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'{field}不能为空'}), 400
        
        username = data['username'].strip()
        password = data['password']
        real_name = data['real_name'].strip()
        email = data.get('email', '').strip()
        role = data.get('role', 'user')
        
        # 验证用户名格式
        import re
        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', username):
            return jsonify({'success': False, 'message': '用户名必须是3-20位字母、数字或下划线'}), 400
        
        # 验证密码格式
        if len(password) < 8 or len(password) > 20:
            return jsonify({'success': False, 'message': '密码长度必须是8-20位'}), 400
        
        # 验证角色
        if role not in ['admin', 'manager', 'user', 'readonly']:
            return jsonify({'success': False, 'message': '无效的角色'}), 400
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': '用户名已存在'}), 400
        
        # 检查邮箱是否已存在
        if email and User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': '邮箱已被注册'}), 400
        
        # 创建用户
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password),
            email=email if email else None,
            real_name=real_name,
            role=role,
            status=1
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        logger.info(f'管理员 {user.username} 创建用户: {username}')
        
        return jsonify({
            'success': True,
            'message': '用户创建成功',
            'user': new_user.to_dict()
        })
        
    except Exception as e:
        logger.error(f'创建用户失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '创建用户失败'}), 500


@user_bp.route('/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user, user_id):
    """更新用户信息"""
    try:
        target_user = User.query.get(user_id)
        if not target_user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        # 不能修改自己的角色（防止管理员把自己降级）
        if user_id == user.id and 'role' in request.json:
            return jsonify({'success': False, 'message': '不能修改自己的角色'}), 400
        
        data = request.json
        
        # 更新字段
        if 'real_name' in data:
            if not data['real_name'].strip():
                return jsonify({'success': False, 'message': '真实姓名不能为空'}), 400
            target_user.real_name = data['real_name'].strip()
        
        if 'email' in data:
            email = data['email'].strip()
            if email:
                import re
                if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                    return jsonify({'success': False, 'message': '邮箱格式不正确'}), 400
                existing = User.query.filter(User.email == email, User.id != user_id).first()
                if existing:
                    return jsonify({'success': False, 'message': '邮箱已被其他用户使用'}), 400
            target_user.email = email if email else None
        
        if 'role' in data:
            if data['role'] not in ['admin', 'manager', 'user', 'readonly']:
                return jsonify({'success': False, 'message': '无效的角色'}), 400
            target_user.role = data['role']
        
        # 更新密码（如果提供了新密码）
        if 'password' in data and data['password']:
            password = data['password'].strip()
            if len(password) < 6:
                return jsonify({'success': False, 'message': '密码长度不能少于6位'}), 400
            from werkzeug.security import generate_password_hash
            target_user.password_hash = generate_password_hash(password)
            # 重置登录失败计数和锁定状态
            target_user.login_fail_count = 0
            target_user.login_lock_until = None
        
        target_user.updated_at = datetime.now()
        db.session.commit()
        
        logger.info(f'管理员 {user.username} 更新用户 {target_user.username}')
        
        return jsonify({
            'success': True,
            'message': '用户信息已更新',
            'user': target_user.to_dict()
        })
        
    except Exception as e:
        logger.error(f'更新用户失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '更新用户失败'}), 500


@user_bp.route('/<int:user_id>/status', methods=['PUT'])
@admin_required
def update_user_status(user, user_id):
    """修改用户状态（启用/禁用）"""
    try:
        target_user = User.query.get(user_id)
        if not target_user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        # 不能禁用自己
        if user_id == user.id:
            return jsonify({'success': False, 'message': '不能禁用自己的账号'}), 400
        
        data = request.json
        status = data.get('status')
        
        if status not in [0, 1]:
            return jsonify({'success': False, 'message': '无效的状态值'}), 400
        
        target_user.status = status
        target_user.updated_at = datetime.now()
        db.session.commit()
        
        status_text = '启用' if status == 1 else '禁用'
        logger.info(f'管理员 {user.username} {status_text}用户 {target_user.username}')
        
        return jsonify({
            'success': True,
            'message': f'用户已{status_text}'
        })
        
    except Exception as e:
        logger.error(f'修改用户状态失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '修改用户状态失败'}), 500


@user_bp.route('/<int:user_id>/reset-password', methods=['PUT'])
@admin_required
def reset_user_password(user, user_id):
    """重置用户密码"""
    try:
        target_user = User.query.get(user_id)
        if not target_user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        data = request.json
        new_password = data.get('new_password', '')
        
        # 验证密码格式
        if len(new_password) < 8 or len(new_password) > 20:
            return jsonify({'success': False, 'message': '密码长度必须是8-20位'}), 400
        
        target_user.password_hash = generate_password_hash(new_password)
        target_user.updated_at = datetime.now()
        db.session.commit()
        
        logger.info(f'管理员 {user.username} 重置用户 {target_user.username} 密码')
        
        return jsonify({
            'success': True,
            'message': '密码已重置'
        })
        
    except Exception as e:
        logger.error(f'重置密码失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '重置密码失败'}), 500


@user_bp.route('/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user, user_id):
    """删除用户（仅超级管理员）"""
    try:
        # 检查权限（只有admin可以删除用户，manager不能删除）
        if user.role != 'admin':
            return jsonify({'success': False, 'message': '权限不足，只有超级管理员可以删除用户'}), 403
        
        target_user = User.query.get(user_id)
        if not target_user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        # 不能删除自己
        if user_id == user.id:
            return jsonify({'success': False, 'message': '不能删除自己的账号'}), 400
        
        # 不能删除其他管理员
        if target_user.role == 'admin':
            return jsonify({'success': False, 'message': '不能删除管理员账号'}), 400
        
        username = target_user.username
        
        # 先删除关联数据，避免外键约束报错
        try:
            from models import UserLoginLog, Notification, AssignmentHistory
            UserLoginLog.query.filter_by(user_id=user_id).delete()
            Notification.query.filter_by(user_id=user_id).delete()
            AssignmentHistory.query.filter_by(user_id=user_id).delete()
        except Exception as e:
            logger.warning(f'清理用户关联数据时部分失败（可忽略）: {e}')
        
        db.session.delete(target_user)
        db.session.commit()
        
        logger.info(f'管理员 {user.username} 删除用户 {username}')
        
        return jsonify({
            'success': True,
            'message': '用户已删除'
        })
        
    except Exception as e:
        logger.error(f'删除用户失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '删除用户失败'}), 500


@user_bp.route('/stats', methods=['GET'])
@admin_required
def get_user_stats(user):
    """获取用户统计信息"""
    try:
        from sqlalchemy import func
        
        # 单次SQL查询获取所有用户统计
        from sqlalchemy import text
        stats_sql = text("""
            SELECT 
                COUNT(*) as total_users,
                SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) as active_users,
                SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) as disabled_users,
                SUM(CASE WHEN DATE(last_login) = CURDATE() THEN 1 ELSE 0 END) as today_login_users
            FROM users
        """)
        stats = db.session.execute(stats_sql).first()
        
        total_users = int(stats.total_users or 0)
        active_users = int(stats.active_users or 0)
        disabled_users = int(stats.disabled_users or 0)
        today_login_users = int(stats.today_login_users or 0)
        
        # 各角色用户数
        role_sql = text("SELECT role, COUNT(*) as count FROM users GROUP BY role")
        role_stats = db.session.execute(role_sql).all()
        
        # 最近7天每天的新注册用户 - 单次查询
        from datetime import date, timedelta
        today = date.today()
        week_sql = text("""
            SELECT DATE(created_at) as day, COUNT(*) as count
            FROM users WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)
            GROUP BY DATE(created_at)
        """)
        week_result = db.session.execute(week_sql).all()
        day_counts = {row.day: row.count for row in week_result}
        last_7_days = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            last_7_days.append({'date': day.isoformat(), 'count': day_counts.get(day, 0)})
        
        return jsonify({
            'success': True,
            'stats': {
                'total_users': total_users,
                'active_users': active_users,
                'disabled_users': disabled_users,
                'today_login_users': today_login_users,
                'role_distribution': {role: count for role, count in role_stats},
                'recent_registrations': last_7_days
            }
        })
        
    except Exception as e:
        logger.error(f'获取用户统计失败: {e}')
        return jsonify({'success': False, 'message': '获取用户统计失败'}), 500
