"""
用户认证API
包含注册、登录、登出、Token刷新等功能
"""
from flask import Blueprint, request, jsonify, current_app
from models import db, User, UserLoginLog
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import jwt
import re
import logging

logger = logging.getLogger(__name__)

# 创建蓝图
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

# JWT配置
JWT_SECRET = 'your-secret-key-change-in-production'
JWT_EXPIRATION = 24 * 60 * 60  # 24小时


def generate_token(user_id):
    """生成JWT Token"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(seconds=JWT_EXPIRATION),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')


def decode_token(token):
    """解码JWT Token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_current_user():
    """获取当前登录用户"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None
    
    try:
        token = auth_header.split(' ')[1]
        payload = decode_token(token)
        if not payload:
            return None
        return User.query.get(payload['user_id'])
    except:
        return None


def login_required(f):
    """登录验证装饰器"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'success': False, 'message': '请先登录'}), 401
        if user.status != 1:
            return jsonify({'success': False, 'message': '账号已被禁用'}), 403
        return f(user, *args, **kwargs)
    
    return decorated_function


def admin_required(f):
    """管理员权限验证装饰器"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'success': False, 'message': '请先登录'}), 401
        if user.status != 1:
            return jsonify({'success': False, 'message': '账号已被禁用'}), 403
        if user.role not in ['admin', 'manager']:
            return jsonify({'success': False, 'message': '权限不足'}), 403
        return f(user, *args, **kwargs)
    
    return decorated_function


@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册"""
    try:
        data = request.json
        
        # 验证必填字段
        required_fields = ['username', 'password', 'confirm_password', 'real_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'{field}不能为空'}), 400
        
        username = data['username'].strip()
        password = data['password']
        confirm_password = data['confirm_password']
        real_name = data['real_name'].strip()
        email = data.get('email', '').strip() or None  # 空字符串转为None
        team = data.get('team', '').strip() or None  # 所属团队
        
        # 验证用户名格式
        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', username):
            return jsonify({'success': False, 'message': '用户名必须是3-20位字母、数字或下划线'}), 400
        
        # 验证密码格式
        if len(password) < 8 or len(password) > 20:
            return jsonify({'success': False, 'message': '密码长度必须是8-20位'}), 400
        if not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            return jsonify({'success': False, 'message': '密码必须包含字母和数字'}), 400
        
        # 验证密码一致性
        if password != confirm_password:
            return jsonify({'success': False, 'message': '两次输入的密码不一致'}), 400
        
        # 验证邮箱格式
        if email and not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            return jsonify({'success': False, 'message': '邮箱格式不正确'}), 400
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': '用户名已存在'}), 400
        
        # 检查邮箱是否已存在
        if email and User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': '邮箱已被注册'}), 400
        
        # 创建用户
        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            email=email,
            real_name=real_name,
            team=team,
            role='user',  # 默认普通用户
            status=1
        )
        
        db.session.add(user)
        db.session.commit()
        
        logger.info(f'用户注册成功: {username}')
        
        return jsonify({
            'success': True,
            'message': '注册成功',
            'user': user.to_dict()
        })
        
    except Exception as e:
        logger.error(f'用户注册失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '注册失败，请稍后重试'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
        
        # 查找用户（支持用户名或邮箱登录）
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if not user:
            return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
        
        # 检查账号是否被锁定
        if user.login_lock_until and user.login_lock_until > datetime.now():
            remaining = (user.login_lock_until - datetime.now()).seconds // 60
            return jsonify({'success': False, 'message': f'账号已锁定，请{remaining}分钟后重试'}), 403
        
        # 验证密码
        if not check_password_hash(user.password_hash, password):
            # 记录登录失败
            user.login_fail_count += 1
            
            # 失败3次锁定5分钟
            if user.login_fail_count >= 3:
                user.login_lock_until = datetime.now() + timedelta(minutes=5)
                db.session.commit()
                return jsonify({'success': False, 'message': '登录失败次数过多，账号已锁定5分钟'}), 403
            
            db.session.commit()
            
            # 记录失败日志
            log = UserLoginLog(
                user_id=user.id,
                login_ip=request.remote_addr,
                login_status=0,
                user_agent=request.headers.get('User-Agent')
            )
            db.session.add(log)
            db.session.commit()
            
            return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
        
        # 检查账号状态
        if user.status != 1:
            return jsonify({'success': False, 'message': '账号已被禁用，请联系管理员'}), 403
        
        # 登录成功，重置失败次数
        user.login_fail_count = 0
        user.login_lock_until = None
        user.last_login = datetime.now()
        db.session.commit()
        
        # 记录成功日志
        log = UserLoginLog(
            user_id=user.id,
            login_ip=request.remote_addr,
            login_status=1,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(log)
        db.session.commit()
        
        # 生成Token
        token = generate_token(user.id)
        
        logger.info(f'用户登录成功: {user.username}')
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'token': token,
            'user': user.to_dict()
        })
        
    except Exception as e:
        logger.error(f'用户登录失败: {e}')
        return jsonify({'success': False, 'message': '登录失败，请稍后重试'}), 500


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout(user):
    """用户登出"""
    # JWT无状态，客户端删除Token即可
    # 这里可以记录登出日志
    logger.info(f'用户登出: {user.username}')
    return jsonify({'success': True, 'message': '登出成功'})


@auth_bp.route('/refresh', methods=['POST'])
@login_required
def refresh_token(user):
    """刷新Token"""
    new_token = generate_token(user.id)
    return jsonify({
        'success': True,
        'token': new_token,
        'user': user.to_dict()
    })


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile(user):
    """获取个人信息"""
    return jsonify({
        'success': True,
        'user': user.to_dict()
    })


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile(user):
    """更新个人信息"""
    try:
        data = request.json
        
        # 可更新的字段
        if 'real_name' in data:
            if not data['real_name'].strip():
                return jsonify({'success': False, 'message': '真实姓名不能为空'}), 400
            user.real_name = data['real_name'].strip()
        
        if 'email' in data:
            email = data['email'].strip()
            if email:
                if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                    return jsonify({'success': False, 'message': '邮箱格式不正确'}), 400
                # 检查邮箱是否已被其他用户使用
                existing = User.query.filter(User.email == email, User.id != user.id).first()
                if existing:
                    return jsonify({'success': False, 'message': '邮箱已被其他用户使用'}), 400
            user.email = email if email else None
        
        user.updated_at = datetime.now()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '个人信息已更新',
            'user': user.to_dict()
        })
        
    except Exception as e:
        logger.error(f'更新个人信息失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '更新失败，请稍后重试'}), 500


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password(user):
    """修改密码"""
    try:
        data = request.json
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')
        
        # 验证原密码
        if not check_password_hash(user.password_hash, old_password):
            return jsonify({'success': False, 'message': '原密码错误'}), 400
        
        # 验证新密码格式
        if len(new_password) < 8 or len(new_password) > 20:
            return jsonify({'success': False, 'message': '新密码长度必须是8-20位'}), 400
        if not re.search(r'[A-Za-z]', new_password) or not re.search(r'\d', new_password):
            return jsonify({'success': False, 'message': '新密码必须包含字母和数字'}), 400
        
        # 验证密码一致性
        if new_password != confirm_password:
            return jsonify({'success': False, 'message': '两次输入的新密码不一致'}), 400
        
        # 更新密码
        user.password_hash = generate_password_hash(new_password)
        user.updated_at = datetime.now()
        db.session.commit()
        
        logger.info(f'用户修改密码: {user.username}')
        
        return jsonify({
            'success': True,
            'message': '密码修改成功，请使用新密码重新登录'
        })
        
    except Exception as e:
        logger.error(f'修改密码失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '修改失败，请稍后重试'}), 500
