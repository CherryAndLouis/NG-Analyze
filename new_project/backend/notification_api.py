"""
通知提醒API
包含通知查询、标记已读、创建通知等功能
"""
from flask import Blueprint, request, jsonify
from models import db, Notification, User, ScriptAssignment
from datetime import datetime, timedelta
from sqlalchemy import desc
import logging
from auth_api import login_required

logger = logging.getLogger(__name__)

# 创建蓝图
notification_bp = Blueprint('notification', __name__, url_prefix='/api/notifications')


def create_notification(user_id, type, title, content, related_type=None, related_id=None, is_popup=False):
    """
    创建通知
    
    Args:
        user_id: 接收通知的用户ID
        type: 通知类型 (new_task, deadline_warning, timeout, status_change)
        title: 通知标题
        content: 通知内容
        related_type: 关联类型 (assignment, analysis, fixed)
        related_id: 关联ID
        is_popup: 是否弹窗提醒
    """
    try:
        notification = Notification(
            user_id=user_id,
            type=type,
            title=title,
            content=content,
            related_type=related_type,
            related_id=related_id,
            is_popup=1 if is_popup else 0,
            is_read=0
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    except Exception as e:
        logger.error(f'创建通知失败: {e}')
        db.session.rollback()
        return None


def notify_new_assignment(assignment):
    """通知用户有新任务"""
    # 查找被指派人对应的用户
    assignee_user = User.query.filter_by(real_name=assignment.assignee, status=1).first()
    if not assignee_user:
        logger.warning(f'未找到被指派人对应的用户: {assignment.assignee}')
        return
    
    title = '新任务指派'
    content = f'您有新的任务需要处理\n脚本: {assignment.script.script_name if assignment.script else "未知"}\n优先级: {assignment.priority}\n指派时间: {assignment.assigned_at.strftime("%Y-%m-%d %H:%M")}'
    
    create_notification(
        user_id=assignee_user.id,
        type='new_task',
        title=title,
        content=content,
        related_type='assignment',
        related_id=assignment.id,
        is_popup=True
    )


def notify_deadline_warning(assignment, hours_remaining):
    """通知用户任务即将超时"""
    assignee_user = User.query.filter_by(real_name=assignment.assignee, status=1).first()
    if not assignee_user:
        return
    
    title = '任务即将超时'
    content = f'以下任务将在{hours_remaining}小时内超时\n脚本: {assignment.script.script_name if assignment.script else "未知"}\n请尽快处理！'
    
    create_notification(
        user_id=assignee_user.id,
        type='deadline_warning',
        title=title,
        content=content,
        related_type='assignment',
        related_id=assignment.id,
        is_popup=True
    )


def notify_timeout(assignment, days_overdue):
    """通知用户任务已超时"""
    assignee_user = User.query.filter_by(real_name=assignment.assignee, status=1).first()
    if not assignee_user:
        return
    
    title = '任务已超时'
    content = f'以下任务已超时{days_overdue}天，请尽快处理\n脚本: {assignment.script.script_name if assignment.script else "未知"}'
    
    create_notification(
        user_id=assignee_user.id,
        type='timeout',
        title=title,
        content=content,
        related_type='assignment',
        related_id=assignment.id,
        is_popup=True
    )


@notification_bp.route('/', methods=['GET'])
@login_required
def get_notifications(user):
    """获取我的通知列表 - 显示已分析但未修复的任务"""
    try:
        from models import TestScript, NGAnalysis, NGFixed
        
        # 查询 ng_analyses 表中 assignee=当前用户 的记录
        my_analyses = NGAnalysis.query.filter_by(
            assignee=user.username
        ).order_by(desc(NGAnalysis.analyzed_at)).limit(20).all()
        
        notifications = []
        for a in my_analyses:
            script = TestScript.query.get(a.script_id)
            # 检查是否已有修复记录
            has_fixed = NGFixed.query.filter_by(script_id=a.script_id).first() is not None
            
            # 只显示未修复的任务
            if not has_fixed:
                notifications.append({
                    'id': a.id,
                    'script_id': a.script_id,
                    'script_name': script.script_name if script else '未知脚本',
                    'category_name': a.category_name or '未分类',
                    'team_name': a.team_name or '-',
                    'analyzed_at': a.analyzed_at.isoformat() if a.analyzed_at else None,
                    'is_read': False,  # 未修复的任务视为未读
                    'type': 'analysis',
                    'title': '待处理NG分析任务',
                    'content': f'脚本: {script.script_name if script else "未知"} | 分类: {a.category_name or "未分类"}',
                    'related_type': 'analysis',
                    'related_id': a.id,
                    'created_at': a.analyzed_at.isoformat() if a.analyzed_at else None
                })
        
        return jsonify({
            'success': True,
            'notifications': notifications,
            'unread_count': len(notifications)
        })
        
    except Exception as e:
        logger.error(f'获取通知列表失败: {e}')
        return jsonify({'success': False, 'message': '获取通知列表失败'}), 500


@notification_bp.route('/unread-count', methods=['GET'])
@login_required
def get_unread_count(user):
    """获取未读通知数量 - 基于已分析任务"""
    try:
        from models import TestScript, NGAnalysis, NGFixed
        
        # 查询 ng_analyses 表中 assignee=当前用户 的记录
        my_analyses = NGAnalysis.query.filter_by(
            assignee=user.username
        ).all()
        
        count = 0
        for a in my_analyses:
            # 检查是否已有修复记录
            has_fixed = NGFixed.query.filter_by(script_id=a.script_id).first() is not None
            if not has_fixed:
                count += 1
        
        return jsonify({
            'success': True,
            'unread_count': count,
            'popup_notifications': []
        })
        
    except Exception as e:
        logger.error(f'获取未读通知数量失败: {e}')
        return jsonify({'success': False, 'message': '获取未读通知数量失败'}), 500


@notification_bp.route('/<int:notification_id>/read', methods=['PUT'])
@login_required
def mark_as_read(user, notification_id):
    """标记通知为已读"""
    try:
        notification = Notification.query.filter_by(
            id=notification_id, 
            user_id=user.id
        ).first()
        
        if not notification:
            return jsonify({'success': False, 'message': '通知不存在'}), 404
        
        notification.is_read = 1
        notification.read_at = datetime.now()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '已标记为已读'
        })
        
    except Exception as e:
        logger.error(f'标记通知已读失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '标记已读失败'}), 500


@notification_bp.route('/read-all', methods=['PUT'])
@login_required
def mark_all_as_read(user):
    """标记所有通知为已读"""
    try:
        Notification.query.filter_by(user_id=user.id, is_read=0).update({
            'is_read': 1,
            'read_at': datetime.now()
        })
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '已全部标记为已读'
        })
        
    except Exception as e:
        logger.error(f'标记全部已读失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '标记全部已读失败'}), 500


@notification_bp.route('/<int:notification_id>', methods=['DELETE'])
@login_required
def delete_notification(user, notification_id):
    """删除通知"""
    try:
        notification = Notification.query.filter_by(
            id=notification_id, 
            user_id=user.id
        ).first()
        
        if not notification:
            return jsonify({'success': False, 'message': '通知不存在'}), 404
        
        db.session.delete(notification)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '通知已删除'
        })
        
    except Exception as e:
        logger.error(f'删除通知失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': '删除通知失败'}), 500


# 定时任务：检查即将超时和已超时的任务
def check_timeout_tasks():
    """检查任务超时情况并发送提醒"""
    try:
        now = datetime.now()
        
        # 获取所有待处理和处理中的任务
        assignments = ScriptAssignment.query.filter(
            ScriptAssignment.status.in_(['pending', 'in_progress'])
        ).all()
        
        for assignment in assignments:
            # 计算截止时间
            if assignment.priority == 'high':
                deadline = assignment.assigned_at + timedelta(days=3)
            elif assignment.priority == 'medium':
                deadline = assignment.assigned_at + timedelta(days=7)
            else:
                deadline = assignment.assigned_at + timedelta(days=14)
            
            time_remaining = deadline - now
            
            # 即将超时（24小时内）
            if timedelta(0) < time_remaining <= timedelta(hours=24):
                # 检查是否已经发送过提醒
                existing = Notification.query.filter_by(
                    related_type='assignment',
                    related_id=assignment.id,
                    type='deadline_warning'
                ).filter(
                    Notification.created_at > now - timedelta(hours=12)
                ).first()
                
                if not existing:
                    notify_deadline_warning(assignment, int(time_remaining.total_seconds() / 3600))
            
            # 已超时
            elif time_remaining < timedelta(0):
                days_overdue = abs(time_remaining.days)
                
                # 检查今天是否已经发送过提醒
                existing = Notification.query.filter_by(
                    related_type='assignment',
                    related_id=assignment.id,
                    type='timeout'
                ).filter(
                    Notification.created_at > now - timedelta(hours=20)
                ).first()
                
                if not existing:
                    notify_timeout(assignment, days_overdue)
        
        logger.info('超时任务检查完成')
        
    except Exception as e:
        logger.error(f'检查超时任务失败: {e}')


# 定时任务：清理旧通知
def cleanup_old_notifications():
    """清理30天前的已读通知"""
    try:
        cutoff_date = datetime.now() - timedelta(days=30)
        
        old_notifications = Notification.query.filter(
            Notification.is_read == 1,
            Notification.created_at < cutoff_date
        ).all()
        
        for notification in old_notifications:
            db.session.delete(notification)
        
        db.session.commit()
        logger.info(f'清理了 {len(old_notifications)} 条旧通知')
        
    except Exception as e:
        logger.error(f'清理旧通知失败: {e}')
        db.session.rollback()


@notification_bp.route('/check-reminder', methods=['GET'])
@login_required
def check_task_reminder(user):
    """检查用户是否有待处理的已分析任务（修改人是本人且未修复）"""
    try:
        from models import TestScript, NGAnalysis, NGFixed
        
        # 查询 ng_analyses 表中 assignee=当前用户 的记录
        my_analyses = NGAnalysis.query.filter_by(
            assignee=user.username
        ).order_by(desc(NGAnalysis.analyzed_at)).limit(10).all()
        
        if my_analyses:
            tasks_data = []
            for a in my_analyses:
                script = TestScript.query.get(a.script_id)
                # 检查是否已有修复记录
                has_fixed = NGFixed.query.filter_by(script_id=a.script_id).first() is not None
                tasks_data.append({
                    'id': a.id,
                    'script_id': a.script_id,
                    'script_name': script.script_name if script else '未知脚本',
                    'category_name': a.category_name or '未分类',
                    'team_name': a.team_name or '-',
                    'analyzed_at': a.analyzed_at.isoformat() if a.analyzed_at else None,
                    'has_fixed': has_fixed
                })
            
            # 只返回未修复的任务
            pending_tasks = [t for t in tasks_data if not t['has_fixed']]
            
            return jsonify({
                'has_reminder': len(pending_tasks) > 0,
                'assignments': pending_tasks,
                'count': len(pending_tasks)
            })
        else:
            return jsonify({
                'has_reminder': False,
                'assignments': [],
                'count': 0
            })
            
    except Exception as e:
        logger.error(f'检查任务提醒失败: {e}')
        return jsonify({'has_reminder': False, 'assignments': [], 'count': 0, 'error': str(e)}), 500
