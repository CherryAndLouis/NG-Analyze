"""
BUG管理API
提供BUG统计、导入、导出等功能
"""

from flask import Blueprint, request, jsonify, send_file
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_, desc
import pandas as pd
import io
import os
import logging

from models import db, BugInfo, TestScript, NGFixed, NGAnalysis
from auth_api import login_required

logger = logging.getLogger(__name__)

bug_bp = Blueprint('bug', __name__, url_prefix='/api/bug')


@bug_bp.route('/statistics', methods=['GET'])
def get_bug_statistics():
    """获取BUG统计数据
    新增：BUG导致NG的脚本数（NGAnalysis中category_name='BUG问题'且有bug_ticket）
    """
    try:
        version = request.args.get('version', 'V9')
        from sqlalchemy import text, func
        
        # 基础统计（按bug_ticket去重，一个问题单号只算一次）
        if version:
            base_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version)
        else:
            base_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket)))
        
        total_bugs = base_query.scalar() or 0
        
        # 按状态统计（去重）
        if version:
            open_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version, BugInfo.status == 'open')
            in_progress_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version, BugInfo.status == 'in_progress')
            resolved_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version, BugInfo.status == 'resolved')
            closed_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version, BugInfo.status == 'closed')
        else:
            open_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).filter(BugInfo.status == 'open')
            in_progress_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).filter(BugInfo.status == 'in_progress')
            resolved_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).filter(BugInfo.status == 'resolved')
            closed_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).filter(BugInfo.status == 'closed')
        
        open_bugs = open_query.scalar() or 0
        in_progress_bugs = in_progress_query.scalar() or 0
        resolved_bugs = resolved_query.scalar() or 0
        closed_bugs = closed_query.scalar() or 0
        
        # 本月新增（去重）
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if version:
            month_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).join(TestScript).filter(TestScript.version == version, BugInfo.discovered_at >= month_start)
        else:
            month_query = db.session.query(func.count(func.distinct(BugInfo.bug_ticket))).filter(BugInfo.discovered_at >= month_start)
        month_new = month_query.scalar() or 0
        
        # BUG导致NG的脚本数（不去重，统计NGAnalysis记录数）
        bug_ng_sql = text("""
            SELECT COUNT(*) as bug_ng_scripts
            FROM ng_analyses na
            JOIN test_scripts ts ON na.script_id = ts.id AND na.version = ts.version
            WHERE ts.version = :version
              AND ts.svn_status = 'active'
              AND ts.status IN ('NG', 'ERROR')
              AND na.category_name = 'BUG问题'
              AND na.bug_ticket IS NOT NULL
              AND na.bug_ticket != ''
        """)
        bug_ng_result = db.session.execute(bug_ng_sql, {'version': version}).first()
        bug_ng_scripts = int(bug_ng_result.bug_ng_scripts or 0)
        
        # 按小组统计
        team_stats = db.session.query(
            BugInfo.team_name,
            func.count(BugInfo.id).label('count')
        ).group_by(BugInfo.team_name).all()
        
        by_team = {stat.team_name or '未知': stat.count for stat in team_stats}
        
        # 按严重程度统计
        severity_stats = db.session.query(
            BugInfo.severity,
            func.count(BugInfo.id).label('count')
        ).group_by(BugInfo.severity).all()
        
        by_severity = {stat.severity or '未分类': stat.count for stat in severity_stats}
        
        # 按月份统计（最近6个月）
        month_stats = []
        for i in range(6):
            month_date = datetime.now() - timedelta(days=30*i)
            month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if i < 5:
                month_end = (month_start + timedelta(days=32)).replace(day=1)
            else:
                month_end = datetime.now()
            
            count = BugInfo.query.filter(
                BugInfo.discovered_at >= month_start,
                BugInfo.discovered_at < month_end
            ).count()
            
            month_stats.append({
                'month': month_start.strftime('%Y-%m'),
                'count': count
            })
        
        return jsonify({
            'success': True,
            'total_bugs': total_bugs,
            'open_bugs': open_bugs,
            'in_progress_bugs': in_progress_bugs,
            'resolved_bugs': resolved_bugs,
            'closed_bugs': closed_bugs,
            'month_new': month_new,
            'bug_ng_scripts': bug_ng_scripts,  # 新增：BUG导致NG的脚本数
            'by_team': by_team,
            'by_severity': by_severity,
            'by_month': month_stats
        })
        
    except Exception as e:
        logger.error(f'获取BUG统计失败: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/list', methods=['GET'])
def get_bug_list():
    """获取BUG列表"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        status = request.args.get('status')
        team = request.args.get('team')
        severity = request.args.get('severity')
        search = request.args.get('search')
        version = request.args.get('version')
        
        query = BugInfo.query
        
        if status:
            query = query.filter(BugInfo.status == status)
        if team:
            query = query.filter(BugInfo.team_name == team)
        if severity:
            query = query.filter(BugInfo.severity == severity)
        if version:
            query = query.join(TestScript).filter(TestScript.version == version)
        if search:
            query = query.filter(
                or_(
                    BugInfo.bug_ticket.contains(search),
                    BugInfo.script_name.contains(search),
                    BugInfo.title.contains(search)
                )
            )
        
        query = query.order_by(desc(BugInfo.discovered_at))
        
        total = query.count()
        bugs = query.offset((page - 1) * per_page).limit(per_page).all()
        
        # 获取每个bug关联的脚本当前状态
        items = []
        for bug in bugs:
            script = TestScript.query.get(bug.script_id) if bug.script_id else None
            script_status = script.status if script else None
            
            items.append({
                'id': bug.id,
                'bug_ticket': bug.bug_ticket,
                'script_id': bug.script_id,
                'script_name': bug.script_name,
                'script_status': script_status,  # 新增：脚本当前状态
                'discovery_source': bug.discovery_source,
                'discovered_at': bug.discovered_at.isoformat() if bug.discovered_at else None,
                'discoverer': bug.discoverer,
                'title': bug.title,
                'severity': bug.severity,
                'status': bug.status,
                'team_name': bug.team_name,
                'fix_type': bug.fix_type,
                'external_system': bug.external_system,
                'external_url': bug.external_url,
                'resolved_at': bug.resolved_at.isoformat() if bug.resolved_at else None
            })
        
        return jsonify({
            'success': True,
            'items': items,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        })
        
    except Exception as e:
        logger.error(f'获取BUG列表失败: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/<int:bug_id>', methods=['GET'])
def get_bug_detail(bug_id):
    """获取BUG详情"""
    try:
        bug = BugInfo.query.get(bug_id)
        if not bug:
            return jsonify({'success': False, 'message': 'BUG记录不存在'}), 404
        
        return jsonify({
            'success': True,
            'bug': {
                'id': bug.id,
                'bug_ticket': bug.bug_ticket,
                'script_id': bug.script_id,
                'script_name': bug.script_name,
                'discovery_source': bug.discovery_source,
                'ng_analysis_id': bug.ng_analysis_id,
                'ng_fixed_id': bug.ng_fixed_id,
                'discovered_at': bug.discovered_at.isoformat() if bug.discovered_at else None,
                'discoverer': bug.discoverer,
                'title': bug.title,
                'description': bug.description,
                'severity': bug.severity,
                'status': bug.status,
                'team_name': bug.team_name,
                'fix_type': bug.fix_type,
                'external_system': bug.external_system,
                'external_url': bug.external_url,
                'resolved_at': bug.resolved_at.isoformat() if bug.resolved_at else None,
                'resolver': bug.resolver,
                'resolution_note': bug.resolution_note,
                'created_at': bug.created_at.isoformat() if bug.created_at else None,
                'updated_at': bug.updated_at.isoformat() if bug.updated_at else None
            }
        })
        
    except Exception as e:
        logger.error(f'获取BUG详情失败: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/create', methods=['POST'])
@login_required
def create_bug(user):
    """手动创建BUG记录"""
    try:
        data = request.json
        
        bug_ticket = data.get('bug_ticket')
        if not bug_ticket:
            return jsonify({'success': False, 'message': 'BUG单号必填'}), 400
        
        # 检查是否已存在
        existing = BugInfo.query.filter_by(bug_ticket=bug_ticket).first()
        if existing:
            return jsonify({'success': False, 'message': 'BUG单号已存在'}), 400
        
        bug = BugInfo(
            bug_ticket=bug_ticket,
            script_id=data.get('script_id'),
            script_name=data.get('script_name'),
            discovery_source='manual_import',
            discovered_at=datetime.now(),
            discoverer=user.username,
            title=data.get('title'),
            description=data.get('description'),
            severity=data.get('severity'),
            status=data.get('status', 'open'),
            team_name=data.get('team_name'),
            fix_type=data.get('fix_type'),
            external_system=data.get('external_system'),
            external_url=data.get('external_url')
        )
        
        db.session.add(bug)
        db.session.commit()
        
        logger.info(f'创建BUG记录: {bug_ticket}')
        return jsonify({'success': True, 'message': '创建成功', 'bug_id': bug.id})
        
    except Exception as e:
        logger.error(f'创建BUG失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/<int:bug_id>/status', methods=['PUT'])
@login_required
def update_bug_status(user, bug_id):
    """更新BUG状态"""
    try:
        bug = BugInfo.query.get(bug_id)
        if not bug:
            return jsonify({'success': False, 'message': 'BUG记录不存在'}), 404
        
        data = request.json
        new_status = data.get('status')
        
        if new_status not in ['open', 'in_progress', 'resolved', 'closed']:
            return jsonify({'success': False, 'message': '无效状态'}), 400
        
        bug.status = new_status
        
        if new_status in ['resolved', 'closed']:
            bug.resolved_at = datetime.now()
            bug.resolver = user.username
            if data.get('resolution_note'):
                bug.resolution_note = data.get('resolution_note')
        
        db.session.commit()
        
        logger.info(f'更新BUG状态: {bug.bug_ticket} -> {new_status}')
        return jsonify({'success': True, 'message': '状态更新成功'})
        
    except Exception as e:
        logger.error(f'更新BUG状态失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/import-excel', methods=['POST'])
@login_required
def import_bugs_from_excel(user):
    """从Excel导入BUG"""
    try:
        file = request.files.get('file')
        if not file:
            return jsonify({'success': False, 'message': '未上传文件'}), 400
        
        logger.info(f'开始导入Excel文件: {file.filename}')
        
        # 读取Excel
        try:
            df = pd.read_excel(file, sheet_name=0)
            logger.info(f'Excel读取成功， 共{len(df)}行， 列: {list(df.columns)}')
        except Exception as e:
            logger.error(f'读取Excel失败: {e}')
            return jsonify({'success': False, 'message': '读取Excel失败: ' + str(e)}), 400
        
        # 必须包含的列
        required_columns = ['bug_ticket']
        for col in required_columns:
            if col not in df.columns:
                return jsonify({'success': False, 'message': '缺少必填列: ' + col}), 400
        
        created_count = 0
        updated_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                bug_ticket = str(row['bug_ticket']).strip()
                if not bug_ticket or bug_ticket == 'nan':
                    continue
                
                # 查找现有记录
                existing = BugInfo.query.filter_by(bug_ticket=bug_ticket).first()
                
                if existing:
                    # 更新现有记录
                    if 'script_name' in df.columns and row.get('script_name'):
                        existing.script_name = str(row['script_name']).strip()
                    if 'status' in df.columns and row.get('status'):
                        existing.status = str(row['status']).strip()
                    if 'title' in df.columns and row.get('title'):
                        existing.title = str(row['title']).strip()
                    if 'severity' in df.columns and row.get('severity'):
                        existing.severity = str(row['severity']).strip()
                    if 'team_name' in df.columns and row.get('team_name'):
                        existing.team_name = str(row['team_name']).strip()
                    if 'description' in df.columns and row.get('description'):
                        existing.description = str(row['description']).strip()
                    updated_count += 1
                else:
                    # 创建新记录
                    bug = BugInfo(
                        bug_ticket=bug_ticket,
                        script_name=str(row.get('script_name', '')).strip() if 'script_name' in df.columns else None,
                        title=str(row.get('title', '')).strip() if 'title' in df.columns else None,
                        description=str(row.get('description', '')).strip() if 'description' in df.columns else None,
                        severity=str(row.get('severity', '')).strip() if 'severity' in df.columns else None,
                        status=str(row.get('status', 'open')).strip() if 'status' in df.columns else 'open',
                        team_name=str(row.get('team_name', '')).strip() if 'team_name' in df.columns else None,
                        discovery_source='excel_import',
                        discovered_at=datetime.now(),
                        discoverer=user.username
                    )
                    db.session.add(bug)
                    created_count += 1
                    
            except Exception as e:
                logger.error(f'处理行失败: {e}')
                error_count += 1
        
        db.session.commit()
        
        logger.info(f'Excel导入完成: 创建{created_count}, 更新{updated_count}, 失败{error_count}')
        return jsonify({
            'success': True,
            'message': '导入完成',
            'created': created_count,
            'updated': updated_count,
            'errors': error_count
        })
        
    except Exception as e:
        logger.error(f'Excel导入失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/export', methods=['GET'])
def export_bugs():
    """导出BUG数据"""
    try:
        status = request.args.get('status')
        team = request.args.get('team')
        
        query = BugInfo.query
        
        if status:
            query = query.filter(BugInfo.status == status)
        if team:
            query = query.filter(BugInfo.team_name == team)
        
        bugs = query.order_by(desc(BugInfo.discovered_at)).all()
        
        # 创建DataFrame
        data = [{
            'BUG单号': bug.bug_ticket,
            '脚本名称': bug.script_name,
            '发现时间': bug.discovered_at.strftime('%Y-%m-%d') if bug.discovered_at else '',
            '状态': bug.status,
            '严重程度': bug.severity,
            '责任小组': bug.team_name,
            '标题': bug.title,
            '描述': bug.description,
            '来源': bug.discovery_source,
            '解决时间': bug.resolved_at.strftime('%Y-%m-%d') if bug.resolved_at else '',
            '解决人': bug.resolver
        } for bug in bugs]
        
        df = pd.DataFrame(data)
        
        # 导出为Excel
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='BUG列表')
        
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'bug_report_{datetime.now().strftime("%Y%m%d")}.xlsx'
        )
        
    except Exception as e:
        logger.error(f'导出BUG失败: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/filter-options', methods=['GET'])
def get_filter_options():
    """获取过滤选项"""
    try:
        # 获取所有小组
        teams = db.session.query(BugInfo.team_name).distinct().all()
        team_list = [t[0] for t in teams if t[0]]
        
        # 获取所有严重程度
        severities = db.session.query(BugInfo.severity).distinct().all()
        severity_list = [s[0] for s in severities if s[0]]
        
        # 状态列表
        status_list = ['open', 'in_progress', 'resolved', 'closed']
        
        return jsonify({
            'success': True,
            'teams': team_list,
            'severities': severity_list,
            'statuses': status_list
        })
        
    except Exception as e:
        logger.error(f'获取过滤选项失败: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/sync-from-ng', methods=['POST'])
@login_required
def sync_bugs_from_ng(user):
    """从NG分析和NG修复记录同步BUG
    同一个bug_ticket可以对应多个脚本，检查bug_ticket+script_id组合
    """
    try:
        created_count = 0
        skipped_count = 0
        
        # 从NGFixed同步
        ng_fixed_with_bug = NGFixed.query.filter(
            NGFixed.bug_ticket.isnot(None),
            NGFixed.bug_ticket != ''
        ).all()
        
        for nf in ng_fixed_with_bug:
            # 检查bug_ticket+script_id组合是否已存在（允许同一bug_ticket对应不同脚本）
            existing = BugInfo.query.filter_by(bug_ticket=nf.bug_ticket, script_id=nf.script_id).first()
            if existing:
                skipped_count += 1
                continue
            
            script = TestScript.query.get(nf.script_id)
            
            bug = BugInfo(
                bug_ticket=nf.bug_ticket,
                script_id=nf.script_id,
                script_name=script.script_name if script else None,
                discovery_source='ng_fixed',
                ng_fixed_id=nf.id,
                discovered_at=nf.fixed_at or nf.created_at,
                team_name=script.team_name if script else None,
                fix_type=nf.fix_type,
                status='resolved' if nf.gerrit_status == 'merged' else 'open'
            )
            db.session.add(bug)
            created_count += 1
        
        # 从NGAnalysis同步（category_name='BUG问题'且有bug_ticket）
        ng_analysis_with_bug = NGAnalysis.query.filter(
            NGAnalysis.category_name == 'BUG问题',
            NGAnalysis.bug_ticket.isnot(None),
            NGAnalysis.bug_ticket != ''
        ).all()
        
        for na in ng_analysis_with_bug:
            # 检查bug_ticket+script_id组合是否已存在
            existing = BugInfo.query.filter_by(bug_ticket=na.bug_ticket, script_id=na.script_id).first()
            if existing:
                skipped_count += 1
                continue
            
            script = TestScript.query.get(na.script_id)
            
            bug = BugInfo(
                bug_ticket=na.bug_ticket,
                script_id=na.script_id,
                script_name=script.script_name if script else None,
                discovery_source='ng_analysis',
                ng_analysis_id=na.id,
                discovered_at=na.analyzed_at or na.created_at,
                team_name=script.team_name if script else None,
                status='open'
            )
            db.session.add(bug)
            created_count += 1
        
        db.session.commit()
        
        logger.info(f'同步BUG完成: 创建{created_count}条，跳过{skipped_count}条已存在')
        return jsonify({
            'success': True,
            'message': '同步完成',
            'created': created_count,
            'skipped': skipped_count
        })
        
    except Exception as e:
        logger.error(f'同步BUG失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@bug_bp.route('/refresh-status', methods=['POST'])
@login_required
def refresh_bug_status(user):
    """刷新BUG状态：根据脚本当前状态更新bug状态
    当同一bug_ticket对应的所有脚本状态都是OK时，bug状态更新为resolved
    """
    try:
        updated_count = 0
        
        # 查询所有bug_ticket
        bug_tickets = db.session.query(BugInfo.bug_ticket).distinct().all()
        
        for ticket in bug_tickets:
            bug_ticket = ticket[0]
            
            # 获取该bug_ticket对应的所有BugInfo记录
            bug_records = BugInfo.query.filter_by(bug_ticket=bug_ticket).all()
            
            # 检查所有关联脚本的状态
            all_ok = True
            for bug in bug_records:
                script = TestScript.query.get(bug.script_id) if bug.script_id else None
                if script and script.status != 'OK':
                    all_ok = False
                    break
            
            # 如果所有脚本都是OK，更新所有bug记录状态为resolved
            if all_ok and bug_records:
                for bug in bug_records:
                    if bug.status != 'resolved':
                        bug.status = 'resolved'
                        bug.resolved_at = datetime.now()
                        bug.resolver = user.username
                        updated_count += 1
        
        db.session.commit()
        
        logger.info(f'刷新BUG状态完成: 更新{updated_count}条')
        return jsonify({
            'success': True,
            'message': '刷新完成',
            'updated': updated_count
        })
        
    except Exception as e:
        logger.error(f'刷新BUG状态失败: {e}')
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500