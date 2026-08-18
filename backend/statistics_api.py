"""
管理统计报表API
提供任务处理时效、超时统计、Gerrit入库时间等统计功能
"""

from flask import Blueprint, request, jsonify, send_file
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_
from sqlalchemy.orm import joinedload
import pandas as pd
import io
import os

from models import db, ScriptAssignment, TestScript, User, NGFixed
from auth_api import admin_required

statistics_bp = Blueprint('statistics', __name__, url_prefix='/api/statistics')


@statistics_bp.route('/summary', methods=['GET'])
@admin_required
def get_statistics_summary():
    """获取统计概览数据 - 使用原生SQL优化"""
    try:
        from sqlalchemy import text
        
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        version = request.args.get('version')
        assignee = request.args.get('assignee')
        
        # 构建基础查询条件
        params = {}
        conditions = []
        
        if start_date:
            conditions.append("sa.assigned_at >= :start")
            params['start'] = start_date
        if end_date:
            conditions.append("sa.assigned_at <= :end")
            params['end'] = end_date + ' 23:59:59'
        if version:
            conditions.append("ts.version = :version")
            params['version'] = version
        if assignee:
            conditions.append("sa.assignee = :assignee")
            params['assignee'] = assignee
        
        where_clause = " AND " + " AND " .join(conditions) if conditions else ""
        
        # 单次SQL查询获取所有统计
        summary_sql = text(f"""
            SELECT 
                COUNT(*) as total_assigned,
                SUM(CASE WHEN sa.status = 'completed' THEN 1 ELSE 0 END) as total_completed,
                SUM(CASE WHEN sa.deadline IS NOT NULL AND sa.deadline < NOW() 
                         AND sa.status IN ('pending', 'in_progress') THEN 1 ELSE 0 END) as overdue_count,
                AVG(CASE WHEN sa.status = 'completed' AND sa.completed_at IS NOT NULL 
                    THEN TIMESTAMPDIFF(HOUR, sa.assigned_at, sa.completed_at) ELSE NULL END) as avg_hours
            FROM script_assignments sa
            LEFT JOIN test_scripts ts ON sa.script_id = ts.id
            WHERE 1=1{where_clause}
        """)
        
        result = db.session.execute(summary_sql, params).first()
        
        total_assigned = int(result.total_assigned or 0)
        total_completed = int(result.total_completed or 0)
        overdue_count = int(result.overdue_count or 0)
        avg_hours = result.avg_hours
        avg_process_time = f"{avg_hours:.1f}小时" if avg_hours else '-'
        
        # Gerrit相关统计暂时跳过
        avg_gerrit_time = None
        
        # 获取趋势数据
        trend = get_process_time_trend(start_date, end_date, version, assignee)
        
        # 获取人员统计
        assignee_stats = get_assignee_statistics(start_date, end_date, version)
        
        # 获取超时任务明细
        overdue_tasks = get_overdue_tasks_detail(version, assignee)
        
        # 获取Gerrit统计
        gerrit_stats = get_gerrit_statistics(start_date, end_date, version, assignee)
        
        return jsonify({
            'success': True,
            'summary': {
                'total_assigned': total_assigned,
                'total_completed': total_completed,
                'overdue_count': overdue_count,
                'avg_process_time': avg_process_time or '-',
                'avg_gerrit_time': avg_gerrit_time or '-'
            },
            'trend': trend,
            'assignee_stats': assignee_stats,
            'overdue_tasks': overdue_tasks,
            'gerrit_stats': gerrit_stats
        })
        
    except Exception as e:
        import traceback
        print(f"获取统计概览失败: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500


def get_process_time_trend(start_date, end_date, version=None, assignee=None):
    """获取处理时效趋势数据 - 优化版本：单次查询"""
    try:
        from sqlalchemy import text
        
        # 构建日期范围
        if not start_date:
            start = datetime.now() - timedelta(days=30)
        else:
            start = datetime.strptime(start_date, '%Y-%m-%d')
        
        if not end_date:
            end = datetime.now()
        else:
            end = datetime.strptime(end_date, '%Y-%m-%d')
        
        # 单次查询获取所有日期的数据
        trend_sql = text("""
            SELECT 
                DATE(assigned_at) as date,
                COUNT(*) as count,
                AVG(CASE WHEN status = 'completed' AND completed_at IS NOT NULL 
                    THEN TIMESTAMPDIFF(HOUR, assigned_at, completed_at) ELSE NULL END) as avg_hours
            FROM script_assignments
            WHERE assigned_at >= :start AND assigned_at <= :end
            GROUP BY DATE(assigned_at)
            ORDER BY date
        """)
        
        params = {'start': start.strftime('%Y-%m-%d'), 'end': end.strftime('%Y-%m-%d 23:59:59')}
        results = db.session.execute(trend_sql, params).all()
        
        trend = []
        for row in results:
            trend.append({
                'date': row.date,
                'count': int(row.count or 0),
                'avg_hours': round(float(row.avg_hours or 0), 1)
            })
        
        return trend
        
    except Exception as e:
        print(f"获取趋势数据失败: {str(e)}")
        return []


def get_assignee_statistics(start_date, end_date, version=None):
    """获取各人员的任务处理统计 - 优化版本：单次查询"""
    try:
        from sqlalchemy import text
        
        # 单次查询获取人员统计和超时数量
        stats_sql = text("""
            SELECT 
                assignee,
                COUNT(*) as total,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN deadline IS NOT NULL AND deadline < NOW() AND status IN ('pending', 'in_progress') THEN 1 ELSE 0 END) as overdue
            FROM script_assignments
            WHERE 1=1
            GROUP BY assignee
            ORDER BY completed DESC
        """)
        
        params = {}
        conditions = []
        
        if start_date:
            conditions.append("assigned_at >= :start")
            params['start'] = start_date
        if end_date:
            conditions.append("assigned_at <= :end")
            params['end'] = end_date + ' 23:59:59'
        
        if conditions:
            stats_sql = text(stats_sql.text.replace("WHERE 1=1", "WHERE " + " AND " .join(conditions)))
        
        results = db.session.execute(stats_sql, params).all()
        
        stats = []
        for row in results:
            stats.append({
                'assignee': row.assignee,
                'total': int(row.total or 0),
                'completed': int(row.completed or 0),
                'overdue': int(row.overdue or 0)
            })
        
        return stats
        
    except Exception as e:
        print(f"获取人员统计失败: {str(e)}")
        return []


def get_overdue_tasks_detail(version=None, assignee=None):
    """获取超时任务明细 - 优化版本"""
    try:
        from sqlalchemy import text
        
        # 原生SQL查询
        overdue_sql = text("""
            SELECT sa.id, ts.script_name as name, sa.assignee, sa.assigned_at, sa.deadline, sa.status
            FROM script_assignments sa
            LEFT JOIN test_scripts ts ON sa.script_id = ts.id
            WHERE sa.deadline IS NOT NULL AND sa.deadline < NOW() AND sa.status IN ('pending', 'in_progress')
            ORDER BY sa.deadline ASC
            LIMIT 50
        """)
        
        params = {}
        conditions = []
        
        if version:
            conditions.append("ts.version = :version")
            params['version'] = version
        if assignee:
            conditions.append("sa.assignee = :assignee")
            params['assignee'] = assignee
        
        if conditions:
            overdue_sql = text(overdue_sql.text.replace("WHERE sa.deadline", "WHERE " + " AND " .join(conditions) + " AND sa.deadline"))
        
        tasks = db.session.execute(overdue_sql, params).all()
        
        result = []
        for task in tasks:
            result.append({
                'id': task.id,
                'script_name': task.name or 'Unknown',
                'assignee': task.assignee,
                'assigned_at': task.assigned_at.isoformat() if task.assigned_at else None,
                'deadline': task.deadline.isoformat() if task.deadline else None,
                'status': task.status
            })
        
        return result
        
    except Exception as e:
        print(f"获取超时任务失败: {str(e)}")
        return []


def get_gerrit_statistics(start_date, end_date, version=None, assignee=None):
    """获取Gerrit入库时间统计（暂时返回空列表，需要添加Gerrit模型后实现）"""
    # TODO: 实现Gerrit统计功能
    return []


@statistics_bp.route('/export', methods=['GET'])
@admin_required
def export_statistics():
    """导出统计报表"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        version = request.args.get('version')
        assignee = request.args.get('assignee')
        
        # 创建Excel文件
        output = io.BytesIO()
        writer = pd.ExcelWriter(output, engine='openpyxl')
        
        # 1. 概览数据 - 使用原生SQL
        from sqlalchemy import text
        params = {}
        conditions = []
        
        if start_date:
            conditions.append("sa.assigned_at >= :start")
            params['start'] = start_date
        if end_date:
            conditions.append("sa.assigned_at <= :end")
            params['end'] = end_date + ' 23:59:59'
        if version:
            conditions.append("ts.version = :version")
            params['version'] = version
        if assignee:
            conditions.append("sa.assignee = :assignee")
            params['assignee'] = assignee
        
        where_clause = " AND " + " AND " .join(conditions) if conditions else ""
        
        overview_sql = text(f"""
            SELECT 
                COUNT(*) as total_assigned,
                SUM(CASE WHEN sa.status = 'completed' THEN 1 ELSE 0 END) as total_completed
            FROM script_assignments sa
            LEFT JOIN test_scripts ts ON sa.script_id = ts.id
            WHERE 1=1{where_clause}
        """)
        
        result = db.session.execute(overview_sql, params).first()
        total_assigned = int(result.total_assigned or 0)
        total_completed = int(result.total_completed or 0)
        
        overview_data = {
            '指标': ['总指派任务', '已完成任务', '完成率'],
            '数值': [
                total_assigned,
                total_completed,
                f"{(total_completed/total_assigned*100):.1f}%" if total_assigned > 0 else '0%'
            ]
        }
        pd.DataFrame(overview_data).to_excel(writer, sheet_name='概览', index=False)
        
        # 2. 人员统计
        assignee_stats = get_assignee_statistics(start_date, end_date, version)
        if assignee_stats:
            pd.DataFrame(assignee_stats).to_excel(writer, sheet_name='人员统计', index=False)
        
        # 3. 超时任务
        overdue_tasks = get_overdue_tasks_detail(version, assignee)
        if overdue_tasks:
            pd.DataFrame(overdue_tasks).to_excel(writer, sheet_name='超时任务', index=False)
        
        # 4. Gerrit统计
        gerrit_stats = get_gerrit_statistics(start_date, end_date, version, assignee)
        if gerrit_stats:
            pd.DataFrame(gerrit_stats).to_excel(writer, sheet_name='Gerrit入库统计', index=False)
        
        writer.close()
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'统计报表_{start_date}_{end_date}.xlsx'
        )
        
    except Exception as e:
        import traceback
        print(f"导出报表失败: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500


# 辅助函数
from sqlalchemy import case
