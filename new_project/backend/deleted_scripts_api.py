"""
已删除脚本管理API
"""
from flask import Blueprint, jsonify, request
from models import db, TestScript, ScriptExecution, NGAnalysis, NGFixed, RerunTaskScript
from sqlalchemy import func, desc
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

deleted_scripts_bp = Blueprint('deleted_scripts', __name__, url_prefix='/api/deleted-scripts')


@deleted_scripts_bp.route('/stats', methods=['GET'])
def get_deleted_stats():
    """获取已删除脚本统计"""
    try:
        version = request.args.get('version', 'V9')
        
        # 单次SQL查询获取所有统计
        stats_sql = text("""
            SELECT 
                COUNT(*) as total_deleted,
                COUNT(DISTINCT CASE WHEN se.script_id IS NOT NULL THEN ts.id END) as with_executions,
                COUNT(DISTINCT CASE WHEN na.script_id IS NOT NULL THEN ts.id END) as with_ng_analysis,
                COUNT(DISTINCT CASE WHEN nf.script_id IS NOT NULL THEN ts.id END) as with_ng_fixed
            FROM test_scripts ts
            LEFT JOIN script_executions se ON ts.id = se.script_id
            LEFT JOIN ng_analyses na ON ts.id = na.script_id
            LEFT JOIN ng_fixed nf ON ts.id = nf.script_id
            WHERE ts.version = :version AND ts.svn_status = 'deleted'
        """)
        stats = db.session.execute(stats_sql, {'version': version}).first()
        
        return jsonify({
            'success': True,
            'total_deleted': int(stats.total_deleted or 0),
            'with_executions': int(stats.with_executions or 0),
            'with_ng_analysis': int(stats.with_ng_analysis or 0),
            'with_ng_fixed': int(stats.with_ng_fixed or 0)
        })
        
    except Exception as e:
        logger.error(f"获取已删除脚本统计失败: {e}")
        return jsonify({'error': str(e)}), 500


@deleted_scripts_bp.route('/list', methods=['GET'])
def get_deleted_scripts():
    """获取已删除脚本列表"""
    try:
        version = request.args.get('version', 'V9')
        team = request.args.get('team', '')
        search = request.args.get('search', '')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 30))
        
        # 构建查询
        query = TestScript.query.filter(
            TestScript.version == version,
            TestScript.svn_status == 'deleted'
        )
        
        if team:
            query = query.filter(TestScript.team_name == team)
        
        if search:
            query = query.filter(
                db.or_(
                    TestScript.script_name.contains(search),
                    TestScript.script_path.contains(search)
                )
            )
        
        # 排序：按删除时间倒序
        query = query.order_by(desc(TestScript.deleted_at))
        
        # 分页
        total = query.count()
        scripts = query.offset((page - 1) * per_page).limit(per_page).all()
        
        result = [{
            'id': s.id,
            'script_name': s.script_name,
            'script_path': s.script_path,
            'team_name': s.team_name or 'N/A',
            'status': s.status or '未执行',
            'last_run': s.last_run.strftime('%Y-%m-%d %H:%M:%S') if s.last_run else '从未执行',
            'deleted_at': s.deleted_at.strftime('%Y-%m-%d %H:%M:%S') if s.deleted_at else 'N/A',
            'execution_count': s.execution_count or 0,
            'failure_category': s.failure_category or ''
        } for s in scripts]
        
        return jsonify({
            'success': True,
            'scripts': result,
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        })
        
    except Exception as e:
        logger.error(f"获取已删除脚本列表失败: {e}")
        return jsonify({'error': str(e)}), 500


@deleted_scripts_bp.route('/detail/<int:script_id>', methods=['GET'])
def get_deleted_script_detail(script_id):
    """获取已删除脚本详情（包含关联数据）"""
    try:
        script = TestScript.query.filter(
            TestScript.id == script_id,
            TestScript.svn_status == 'deleted'
        ).first()
        
        if not script:
            return jsonify({'error': '脚本不存在或未删除'}), 404
        
        # 执行历史
        executions = ScriptExecution.query.filter_by(script_id=script_id).order_by(
            desc(ScriptExecution.executed_at)
        ).limit(10).all()
        
        # NG分析记录
        ng_analysis = NGAnalysis.query.filter_by(script_id=script_id).first()
        
        # 修复记录
        ng_fixed = NGFixed.query.filter_by(script_id=script_id).first()
        
        # 重跑任务记录
        rerun_tasks = RerunTaskScript.query.filter_by(script_id=script_id).all()
        
        return jsonify({
            'success': True,
            'script': {
                'id': script.id,
                'script_name': script.script_name,
                'script_path': script.script_path,
                'team_name': script.team_name,
                'version': script.version,
                'status': script.status,
                'last_run': script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else None,
                'deleted_at': script.deleted_at.strftime('%Y-%m-%d %H:%M:%S') if script.deleted_at else None,
                'svn_status': script.svn_status
            },
            'executions': [{
                'id': e.id,
                'status': e.status,
                'executed_at': e.executed_at.strftime('%Y-%m-%d %H:%M:%S') if e.executed_at else None,
                'execution_time': e.execution_time,
                'error_message': e.error_message
            } for e in executions],
            'ng_analysis': {
                'assignee': ng_analysis.assignee if ng_analysis else None,
                'analysis_result': ng_analysis.analysis_result if ng_analysis else None,
                'created_at': ng_analysis.created_at.strftime('%Y-%m-%d %H:%M:%S') if ng_analysis and ng_analysis.created_at else None
            },
            'ng_fixed': {
                'fixer': ng_fixed.fixer if ng_fixed else None,
                'fix_type': ng_fixed.fix_type if ng_fixed else None,
                'fixed_at': ng_fixed.fixed_at.strftime('%Y-%m-%d %H:%M:%S') if ng_fixed and ng_fixed.fixed_at else None
            },
            'rerun_count': len(rerun_tasks)
        })
        
    except Exception as e:
        logger.error(f"获取已删除脚本详情失败: {e}")
        return jsonify({'error': str(e)}), 500


@deleted_scripts_bp.route('/restore/<int:script_id>', methods=['POST'])
def restore_deleted_script(script_id):
    """恢复已删除脚本"""
    try:
        script = TestScript.query.filter(
            TestScript.id == script_id,
            TestScript.svn_status == 'deleted'
        ).first()
        
        if not script:
            return jsonify({'error': '脚本不存在或未删除'}), 404
        
        script.svn_status = 'active'
        script.deleted_at = None
        db.session.commit()
        
        logger.info(f"脚本 {script_id} 已恢复")
        
        return jsonify({
            'success': True,
            'message': f'脚本 {script.script_name} 已恢复'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"恢复脚本失败: {e}")
        return jsonify({'error': str(e)}), 500


@deleted_scripts_bp.route('/teams', methods=['GET'])
def get_deleted_teams():
    """获取已删除脚本的小组列表 - 使用原生SQL"""
    try:
        from sqlalchemy import text
        version = request.args.get('version', 'V9')
        
        teams_sql = text("""
            SELECT team_name, COUNT(*) as count
            FROM test_scripts
            WHERE version = :version AND svn_status = 'deleted' AND team_name IS NOT NULL
            GROUP BY team_name
        """)
        teams = db.session.execute(teams_sql, {'version': version}).all()
        result = [{'team': row.team_name or 'N/A', 'count': row.count} for row in teams]
        
        return jsonify({
            'success': True,
            'teams': result
        })
        
    except Exception as e:
        logger.error(f"获取小组列表失败: {e}")
        return jsonify({'error': str(e)}), 500


@deleted_scripts_bp.route('/export', methods=['GET'])
def export_deleted_scripts():
    """导出已删除脚本报告"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from io import BytesIO
        from flask import send_file
        
        version = request.args.get('version', 'V9')
        team = request.args.get('team', '')
        search = request.args.get('search', '')
        
        # 构建查询
        query = TestScript.query.filter(
            TestScript.version == version,
            TestScript.svn_status == 'deleted'
        )
        
        if team:
            query = query.filter(TestScript.team_name == team)
        
        if search:
            query = query.filter(
                db.or_(
                    TestScript.script_name.contains(search),
                    TestScript.script_path.contains(search)
                )
            )
        
        scripts = query.order_by(desc(TestScript.deleted_at)).all()
        
        # 创建Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "已删除脚本"
        
        # 样式定义
        title_font = Font(name='微软雅黑', size=16, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='dc3545', end_color='dc3545', fill_type='solid')
        header_font = Font(name='微软雅黑', size=12, bold=True)
        header_fill = PatternFill(start_color='f8d7da', end_color='f8d7da', fill_type='solid')
        data_font = Font(name='微软雅黑', size=11)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 标题
        ws.merge_cells('A1:G1')
        ws['A1'] = f'已删除脚本报告 - {version}版本 - 共{len(scripts)}个'
        ws['A1'].font = title_font
        ws['A1'].fill = title_fill
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
        ws.row_dimensions[1].height = 30
        
        # 表头
        headers = ['序号', '脚本名称', '小组', '脚本路径', '最后状态', '最后执行时间', '删除时间']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border
        
        # 数据行
        for i, script in enumerate(scripts, 1):
            row_data = [
                i,
                script.script_name,
                script.team_name or 'N/A',
                script.script_path or 'N/A',
                script.status or '未执行',
                script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else '从未执行',
                script.deleted_at.strftime('%Y-%m-%d %H:%M:%S') if script.deleted_at else 'N/A'
            ]
            
            for col, value in enumerate(row_data, 1):
                cell = ws.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = Alignment(horizontal='center' if col in [1, 5] else 'left', vertical='center')
                cell.border = thin_border
        
        # 设置列宽
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 40
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 50
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 20
        ws.column_dimensions['G'].width = 20
        
        # 保存到内存
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        filename = f'已删除脚本报告_{version}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logger.error(f"导出已删除脚本失败: {e}")
        return jsonify({'error': str(e)}), 500