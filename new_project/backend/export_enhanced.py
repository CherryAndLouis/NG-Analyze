"""
增强版导出功能 - 替换 task_management_api.py 中的 export_daily_report 函数
"""

def export_daily_report_enhanced():
    """
    导出今日测试报告（增强版）
    
    生成Excel文件，包含：
    1. 概况统计（今日执行情况、通过率、失败率等）
    2. 小组统计（各小组执行情况）
    3. 失败原因分类统计
    4. 执行质量统计（全部通过、全部失败、高失败率等）
    5. 失败脚本详情（包含AI分析、需要重跑标志等）
    6. 通过脚本详情
    7. NG分析状态统计
    8. 未执行脚本详情
    9. 最近三天未执行脚本（标注最后执行时间和距今天数）
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter
        from datetime import datetime, date, timedelta
        from io import BytesIO
        from flask import send_file, request, jsonify
        from sqlalchemy import func
        from models import TestScript, ScriptExecution, AIAnalysis, db, NGAnalysis, NGFixed
        from gerrit_api import get_display_gerrit_status
        import logging
        
        logger = logging.getLogger(__name__)
        
        # 获取版本参数
        version = request.args.get('version', 'V9')
        
        # 获取今天的日期范围
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_end = datetime.combine(date.today(), datetime.max.time())
        
        logger.info(f"导出今日报告: {today_start} 到 {today_end}, 版本: {version}")
        
        # 查询今日执行的脚本
        today_executions = ScriptExecution.query.filter(
            ScriptExecution.executed_at >= today_start,
            ScriptExecution.executed_at <= today_end
        ).all()
        
        # 统计数据
        total_executed = len(today_executions)
        passed_count = sum(1 for e in today_executions if e.status == 'pass')
        failed_count = sum(1 for e in today_executions if e.status == 'fail')
        skipped_count = sum(1 for e in today_executions if e.status == 'skip')
        
        # 获取今日执行过的脚本ID
        executed_script_ids = set(e.script_id for e in today_executions)
        
        # 获取所有脚本
        all_scripts = TestScript.query.filter_by(version=version).all()
        total_scripts = len(all_scripts)
        
        # 未执行的脚本
        not_executed_scripts = [s for s in all_scripts if s.id not in executed_script_ids]
        not_executed_count = len(not_executed_scripts)
        
        # 获取失败和通过的脚本详情
        failed_executions = [e for e in today_executions if e.status == 'fail']
        passed_executions = [e for e in today_executions if e.status == 'pass']
        
        # 小组统计
        team_stats = {}
        for script in all_scripts:
            team = script.team_name or 'N/A'
            if team not in team_stats:
                team_stats[team] = {'total': 0, 'pass': 0, 'fail': 0, 'not_run': 0}
            team_stats[team]['total'] += 1
            
            if script.id in executed_script_ids:
                script_today_execs = [e for e in today_executions if e.script_id == script.id]
                if script_today_execs:
                    last_exec = script_today_execs[-1]
                    if last_exec.status == 'pass':
                        team_stats[team]['pass'] += 1
                    elif last_exec.status == 'fail':
                        team_stats[team]['fail'] += 1
            else:
                team_stats[team]['not_run'] += 1
        
        # 失败原因分类统计
        category_stats = {}
        for execution in failed_executions:
            category = execution.failure_category or '未分类'
            category_stats[category] = category_stats.get(category, 0) + 1
        
        # 执行质量统计
        always_pass_scripts = []
        always_fail_scripts = []
        high_fail_rate_scripts = []
        
        for script in all_scripts:
            if script.id in executed_script_ids:
                script_execs = [e for e in today_executions if e.script_id == script.id]
                if len(script_execs) > 0:
                    pass_count_script = sum(1 for e in script_execs if e.status == 'pass')
                    fail_count_script = sum(1 for e in script_execs if e.status == 'fail')
                    
                    if pass_count_script == len(script_execs):
                        always_pass_scripts.append(script)
                    elif fail_count_script == len(script_execs):
                        always_fail_scripts.append(script)
                    elif fail_count_script / len(script_execs) > 0.5:
                        high_fail_rate_scripts.append((script, fail_count_script / len(script_execs)))
        
        # 需要重跑的脚本统计
        needs_rerun_count = sum(1 for s in all_scripts if hasattr(s, 'needs_rerun') and s.needs_rerun and s.status == 'fail')
        
        # 创建Excel工作簿
        wb = Workbook()
        
        # 样式定义
        title_font = Font(name='微软雅黑', size=16, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        title_alignment = Alignment(horizontal='center', vertical='center')
        
        header_font = Font(name='微软雅黑', size=12, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='5B9BD5', end_color='5B9BD5', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        
        data_font = Font(name='微软雅黑', size=11)
        data_alignment = Alignment(horizontal='center', vertical='center')
        
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # ==================== Sheet 1: 概况统计 ====================
        ws_summary = wb.active
        ws_summary.title = "概况统计"
        
        # 标题
        ws_summary.merge_cells('A1:E1')
        cell = ws_summary['A1']
        cell.value = f'今日测试报告 - {date.today().strftime("%Y年%m月%d日")} - {version}版本'
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = title_alignment
        ws_summary.row_dimensions[1].height = 30
        
        # 执行统计
        row = 3
        ws_summary.merge_cells(f'A{row}:E{row}')
        cell = ws_summary[f'A{row}']
        cell.value = '执行统计'
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        
        stats_data = [
            ['统计项', '数量', '占比', '说明', '状态'],
            ['脚本总数', total_scripts, '100%', '系统中所有脚本', ''],
            ['今日已执行', total_executed, f'{total_executed/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '今日运行的脚本数', ''],
            ['执行成功', passed_count, f'{passed_count/total_executed*100:.1f}%' if total_executed > 0 else '0%', '执行通过的脚本', 'V'],
            ['执行失败', failed_count, f'{failed_count/total_executed*100:.1f}%' if total_executed > 0 else '0%', '执行失败的脚本', 'X'],
            ['跳过执行', skipped_count, f'{skipped_count/total_executed*100:.1f}%' if total_executed > 0 else '0%', '跳过的脚本', '-'],
            ['未执行', not_executed_count, f'{not_executed_count/total_scripts*100:.1f}%' if total_scripts > 0 else '0%', '今日未运行的脚本', ''],
            ['需要重跑', needs_rerun_count, f'{needs_rerun_count/failed_count*100:.1f}%' if failed_count > 0 else '0%', '标记为需要重跑的失败脚本', 'R']
        ]
        
        for i, row_data in enumerate(stats_data, start=row+1):
            for col, value in enumerate(row_data, start=1):
                cell = ws_summary.cell(row=i, column=col, value=value)
                cell.font = header_font if i == row+1 else data_font
                cell.fill = header_fill if i == row+1 else PatternFill()
                cell.alignment = data_alignment
                cell.border = thin_border
                
                # 根据状态设置颜色
                if col == 5 and i > row+1:
                    if value == 'V':
                        cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='006100')
                    elif value == 'X':
                        cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='9C0006')
        
        # 设置列宽
        ws_summary.column_dimensions['A'].width = 20
        ws_summary.column_dimensions['B'].width = 15
        ws_summary.column_dimensions['C'].width = 15
        ws_summary.column_dimensions['D'].width = 30
        ws_summary.column_dimensions['E'].width = 10
        
        # 通过率信息
        row = row + len(stats_data) + 2
        ws_summary.merge_cells(f'A{row}:E{row}')
        cell = ws_summary[f'A{row}']
        pass_rate = (passed_count / total_executed * 100) if total_executed > 0 else 0
        cell.value = f'今日通过率: {pass_rate:.2f}%'
        cell.font = Font(name='微软雅黑', size=14, bold=True, color='00B050' if pass_rate >= 80 else 'FF0000')
        cell.alignment = Alignment(horizontal='center', vertical='center')
        ws_summary.row_dimensions[row].height = 25
        
        # 执行质量统计
        row += 2
        ws_summary.merge_cells(f'A{row}:E{row}')
        cell = ws_summary[f'A{row}']
        cell.value = '执行质量统计'
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        
        quality_data = [
            ['质量指标', '数量', '说明'],
            ['全部通过', len(always_pass_scripts), '今日所有执行都通过的脚本'],
            ['全部失败', len(always_fail_scripts), '今日所有执行都失败的脚本'],
            ['高失败率', len(high_fail_rate_scripts), '今日失败率>50%的脚本']
        ]
        
        for i, row_data in enumerate(quality_data, start=row+1):
            for col, value in enumerate(row_data, start=1):
                cell = ws_summary.cell(row=i, column=col, value=value)
                cell.font = header_font if i == row+1 else data_font
                cell.fill = header_fill if i == row+1 else PatternFill()
                cell.alignment = data_alignment
                cell.border = thin_border
        
        # ==================== Sheet 2: 小组统计 ====================
        ws_team = wb.create_sheet(title="小组统计")
        
        ws_team.merge_cells('A1:F1')
        cell = ws_team['A1']
        cell.value = f'小组执行统计'
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = title_alignment
        ws_team.row_dimensions[1].height = 30
        
        team_headers = ['小组名称', '脚本总数', '通过数', '失败数', '未执行数', '通过率']
        for col, header in enumerate(team_headers, start=1):
            cell = ws_team.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, (team, stats) in enumerate(sorted(team_stats.items()), start=1):
            executed = stats['pass'] + stats['fail']
            pass_rate = (stats['pass'] / executed * 100) if executed > 0 else 0
            row_data = [
                team,
                stats['total'],
                stats['pass'],
                stats['fail'],
                stats['not_run'],
                f'{pass_rate:.1f}%'
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_team.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
        
        ws_team.column_dimensions['A'].width = 20
        for col in ['B', 'C', 'D', 'E', 'F']:
            ws_team.column_dimensions[col].width = 15
        
        # ==================== Sheet 3: 失败原因分类 ====================
        ws_category = wb.create_sheet(title="失败原因分类")
        
        ws_category.merge_cells('A1:C1')
        cell = ws_category['A1']
        cell.value = f'失败原因分类统计'
        cell.font = title_font
        cell.fill = PatternFill(start_color='C00000', end_color='C00000', fill_type='solid')
        cell.alignment = title_alignment
        ws_category.row_dimensions[1].height = 30
        
        category_headers = ['失败原因', '数量', '占比']
        for col, header in enumerate(category_headers, start=1):
            cell = ws_category.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, (category, count) in enumerate(sorted(category_stats.items(), key=lambda x: x[1], reverse=True), start=1):
            percentage = (count / failed_count * 100) if failed_count > 0 else 0
            row_data = [category, count, f'{percentage:.1f}%']
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_category.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
        
        ws_category.column_dimensions['A'].width = 25
        ws_category.column_dimensions['B'].width = 15
        ws_category.column_dimensions['C'].width = 15
        
        # ==================== Sheet 4: 失败脚本详情 ====================
        ws_failed = wb.create_sheet(title="失败脚本详情")
        
        ws_failed.merge_cells('A1:J1')
        cell = ws_failed['A1']
        cell.value = f'失败脚本详情 - 共 {failed_count} 个'
        cell.font = title_font
        cell.fill = PatternFill(start_color='C00000', end_color='C00000', fill_type='solid')
        cell.alignment = title_alignment
        ws_failed.row_dimensions[1].height = 30
        
        failed_headers = ['序号', '脚本名称', '小组', '失败原因', '执行时间(秒)', '失败类别', '需要重跑', 'AI分析', '执行次数', '执行时间']
        for col, header in enumerate(failed_headers, start=1):
            cell = ws_failed.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, execution in enumerate(failed_executions, start=1):
            script = execution.script
            
            # 获取AI分析
            ai_analysis = None
            if script:
                ai_analysis = AIAnalysis.query.filter_by(script_id=script.id).order_by(AIAnalysis.analyzed_at.desc()).first()
            
            row_data = [
                i,
                script.script_name if script else 'N/A',
                script.team_name if script and script.team_name else 'N/A',
                execution.error_message[:100] if execution.error_message else '无错误信息',
                round(execution.execution_time, 2) if execution.execution_time else 0,
                execution.failure_category or '未分类',
                '是' if script and hasattr(script, 'needs_rerun') and script.needs_rerun else '否',
                ai_analysis.failure_reason[:50] if ai_analysis and ai_analysis.failure_reason else '未分析',
                script.execution_count if script and script.execution_count else 0,
                execution.executed_at.strftime('%Y-%m-%d %H:%M:%S') if execution.executed_at else ''
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_failed.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment if col != 4 else Alignment(horizontal='left', vertical='center')
                cell.border = thin_border
                
                # 需要重跑列着色
                if col == 7:
                    if value == '是':
                        cell.fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')
        
        ws_failed.column_dimensions['A'].width = 8
        ws_failed.column_dimensions['B'].width = 40
        ws_failed.column_dimensions['C'].width = 15
        ws_failed.column_dimensions['D'].width = 50
        ws_failed.column_dimensions['E'].width = 15
        ws_failed.column_dimensions['F'].width = 15
        ws_failed.column_dimensions['G'].width = 12
        ws_failed.column_dimensions['H'].width = 40
        ws_failed.column_dimensions['I'].width = 12
        ws_failed.column_dimensions['J'].width = 20
        
        # ==================== Sheet 5: 通过脚本详情 ====================
        ws_passed = wb.create_sheet(title="通过脚本详情")
        
        ws_passed.merge_cells('A1:F1')
        cell = ws_passed['A1']
        cell.value = f'通过脚本详情 - 共 {passed_count} 个'
        cell.font = title_font
        cell.fill = PatternFill(start_color='00B050', end_color='00B050', fill_type='solid')
        cell.alignment = title_alignment
        ws_passed.row_dimensions[1].height = 30
        
        passed_headers = ['序号', '脚本名称', '小组', '执行时间(秒)', '执行次数', '执行时间']
        for col, header in enumerate(passed_headers, start=1):
            cell = ws_passed.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, execution in enumerate(passed_executions, start=1):
            script = execution.script
            row_data = [
                i,
                script.script_name if script else 'N/A',
                script.team_name if script and script.team_name else 'N/A',
                round(execution.execution_time, 2) if execution.execution_time else 0,
                script.execution_count if script and script.execution_count else 0,
                execution.executed_at.strftime('%Y-%m-%d %H:%M:%S') if execution.executed_at else ''
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_passed.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
        
        ws_passed.column_dimensions['A'].width = 8
        ws_passed.column_dimensions['B'].width = 40
        ws_passed.column_dimensions['C'].width = 15
        ws_passed.column_dimensions['D'].width = 15
        ws_passed.column_dimensions['E'].width = 12
        ws_passed.column_dimensions['F'].width = 20
        
        # ==================== Sheet 6: NG分析状态统计 ====================
        ws_ng_status = wb.create_sheet(title="NG分析状态统计")
        
        # 查询NG分析数据
        pending_count = 0  # 待分析
        analyzed_count = 0  # 已分析（未修复）
        fixed_count = 0    # 已修复
        
        # 待分析：NG脚本但未在ng_analyses表中
        ng_scripts = TestScript.query.filter_by(version=version, status='NG').all()
        analyzed_script_ids = set(a.script_id for a in NGAnalysis.query.filter_by(version=version).all())
        pending_scripts = [s for s in ng_scripts if s.id not in analyzed_script_ids]
        pending_count = len(pending_scripts)
        
        # 已分析：在ng_analyses表中但未修复
        analyzed_records = NGAnalysis.query.filter_by(version=version).all()
        fixed_script_ids = set(f.script_id for f in NGFixed.query.filter_by(version=version).all())
        analyzed_only = [a for a in analyzed_records if a.script_id not in fixed_script_ids]
        analyzed_count = len(analyzed_only)
        
        # 已修复：在ng_fixed表中
        fixed_records = NGFixed.query.filter_by(version=version).order_by(NGFixed.fixed_at.desc()).all()
        fixed_count = len(fixed_records)
        
        ws_ng_status.merge_cells('A1:D1')
        cell = ws_ng_status['A1']
        cell.value = f'NG分析状态统计 - {version}版本'
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = title_alignment
        ws_ng_status.row_dimensions[1].height = 30
        
        # 统计概览
        ng_summary_headers = ['状态', '数量', '占比', '说明']
        for col, header in enumerate(ng_summary_headers, start=1):
            cell = ws_ng_status.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        total_ng = pending_count + analyzed_count + fixed_count
        ng_summary_data = [
            ['待分析', pending_count, f'{pending_count/total_ng*100:.1f}%' if total_ng > 0 else '0%', 'NG脚本但尚未分析'],
            ['已分析', analyzed_count, f'{analyzed_count/total_ng*100:.1f}%' if total_ng > 0 else '0%', '已分析原因但尚未修复'],
            ['已修复', fixed_count, f'{fixed_count/total_ng*100:.1f}%' if total_ng > 0 else '0%', '修复完成并提交'],
            ['NG总数', total_ng, '100%', '所有NG脚本']
        ]
        
        for i, row_data in enumerate(ng_summary_data, start=3):
            for col, value in enumerate(row_data, start=1):
                cell = ws_ng_status.cell(row=i, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
                
                # 状态列着色
                if col == 1:
                    if value == '待分析':
                        cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                    elif value == '已分析':
                        cell.fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
                    elif value == '已修复':
                        cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
        
        ws_ng_status.column_dimensions['A'].width = 15
        ws_ng_status.column_dimensions['B'].width = 12
        ws_ng_status.column_dimensions['C'].width = 12
        ws_ng_status.column_dimensions['D'].width = 25
        
        # 已修复详情（包含Gerrit评审状态）
        row = 8
        ws_ng_status.merge_cells(f'A{row}:H{row}')
        cell = ws_ng_status[f'A{row}']
        cell.value = f'已修复详情 - 共 {fixed_count} 条'
        cell.font = header_font
        cell.fill = PatternFill(start_color='00B050', end_color='00B050', fill_type='solid')
        cell.alignment = header_alignment
        ws_ng_status.row_dimensions[row].height = 25
        
        fixed_headers = ['序号', '脚本名称', '修复人', '修复类型', '修复时间', 'Gerrit链接', '评审状态', '验证状态']
        for col, header in enumerate(fixed_headers, start=1):
            cell = ws_ng_status.cell(row=row+1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, fixed in enumerate(fixed_records, start=1):
            script = fixed.script
            
            # 计算显示状态
            itc_score = None
            if fixed.gerrit_status == 'approved':
                itc_score = 1
            elif fixed.gerrit_status == 'rejected':
                itc_score = -1
            
            # 查询最近执行状态
            latest_exec = ScriptExecution.query.filter_by(script_id=fixed.script_id).order_by(ScriptExecution.executed_at.desc()).first()
            latest_status = latest_exec.status if latest_exec else None
            
            display_status = get_display_gerrit_status(fixed.gerrit_status, itc_score, latest_status)
            
            row_data = [
                i,
                script.script_name if script else 'N/A',
                fixed.fixer or 'N/A',
                fixed.fix_type or 'N/A',
                fixed.fixed_at.strftime('%Y-%m-%d %H:%M:%S') if fixed.fixed_at else 'N/A',
                fixed.gerrit_url or '无',
                display_status or 'N/A',
                '已验证' if fixed.is_verified else '未验证'
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_ng_status.cell(row=row+1+i, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
                
                # Gerrit状态着色
                if col == 7:
                    if value and 'itc执行成功' in str(value):
                        cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='006100')
                    elif value and 'itc执行失败' in str(value):
                        cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='9C0006')
                    elif value and '评审中' in str(value):
                        cell.fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='9C6500')
                
                # 验证状态着色
                if col == 8:
                    if value == '已验证':
                        cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
                    elif value == '未验证':
                        cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
        
        for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
            ws_ng_status.column_dimensions[col].width = 18 if col != 'B' else 40
        
        # ==================== Sheet 7: 未执行脚本详情 ====================
        ws_not_executed = wb.create_sheet(title="未执行脚本详情")
        
        ws_not_executed.merge_cells('A1:F1')
        cell = ws_not_executed['A1']
        cell.value = f'未执行脚本详情 - 共 {not_executed_count} 个'
        cell.font = title_font
        cell.fill = PatternFill(start_color='FFC000', end_color='FFC000', fill_type='solid')
        cell.alignment = title_alignment
        ws_not_executed.row_dimensions[1].height = 30
        
        not_exec_headers = ['序号', '脚本名称', '小组', '脚本路径', '最后执行状态', '最后执行时间']
        for col, header in enumerate(not_exec_headers, start=1):
            cell = ws_not_executed.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, script in enumerate(not_executed_scripts, start=1):
            row_data = [
                i,
                script.script_name,
                script.team_name or 'N/A',
                script.script_path or 'N/A',
                script.status or '未执行',
                script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else '从未执行'
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_not_executed.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
        
        ws_not_executed.column_dimensions['A'].width = 8
        ws_not_executed.column_dimensions['B'].width = 40
        ws_not_executed.column_dimensions['C'].width = 15
        ws_not_executed.column_dimensions['D'].width = 50
        ws_not_executed.column_dimensions['E'].width = 15
        ws_not_executed.column_dimensions['F'].width = 20
        
        # ==================== Sheet 8: 最近三天未执行脚本 ====================
        ws_recent_not_executed = wb.create_sheet(title="最近三天未执行")
        
        # 计算三天前的日期
        three_days_ago = datetime.now() - timedelta(days=3)
        
        # 查询最近三天未执行的脚本：最后执行时间在三天之前的脚本
        recent_not_executed_scripts = []
        for script in all_scripts:
            # 检查是否有执行记录
            if script.last_run:
                # 最后执行时间在三天之前
                if script.last_run < three_days_ago:
                    recent_not_executed_scripts.append(script)
            else:
                # 从未执行过的脚本也纳入
                recent_not_executed_scripts.append(script)
        
        recent_not_executed_count = len(recent_not_executed_scripts)
        
        ws_recent_not_executed.merge_cells('A1:G1')
        cell = ws_recent_not_executed['A1']
        cell.value = f'最近三天未执行脚本 - 共 {recent_not_executed_count} 个（截止时间: {three_days_ago.strftime("%Y-%m-%d %H:%M")}）'
        cell.font = title_font
        cell.fill = PatternFill(start_color='808080', end_color='808080', fill_type='solid')
        cell.alignment = title_alignment
        ws_recent_not_executed.row_dimensions[1].height = 30
        
        recent_not_exec_headers = ['序号', '脚本名称', '小组', '脚本路径', '当前状态', '最后执行时间', '距今天数']
        for col, header in enumerate(recent_not_exec_headers, start=1):
            cell = ws_recent_not_executed.cell(row=2, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for i, script in enumerate(recent_not_executed_scripts, start=1):
            # 计算距今天数
            days_since_exec = '从未执行'
            if script.last_run:
                days_diff = (datetime.now() - script.last_run).days
                days_since_exec = f'{days_diff}天'
            
            row_data = [
                i,
                script.script_name,
                script.team_name or 'N/A',
                script.script_path or 'N/A',
                script.status or '未执行',
                script.last_run.strftime('%Y-%m-%d %H:%M:%S') if script.last_run else '从未执行',
                days_since_exec
            ]
            
            for col, value in enumerate(row_data, start=1):
                cell = ws_recent_not_executed.cell(row=i+2, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
                
                # 距今天数着色
                if col == 7:
                    if value == '从未执行':
                        cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                        cell.font = Font(name='微软雅黑', size=11, color='9C0006')
                    elif value and value.endswith('天'):
                        try:
                            days = int(value.replace('天', ''))
                            if days >= 7:
                                cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                            elif days >= 3:
                                cell.fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
                        except:
                            pass
        
        ws_recent_not_executed.column_dimensions['A'].width = 8
        ws_recent_not_executed.column_dimensions['B'].width = 40
        ws_recent_not_executed.column_dimensions['C'].width = 15
        ws_recent_not_executed.column_dimensions['D'].width = 50
        ws_recent_not_executed.column_dimensions['E'].width = 15
        ws_recent_not_executed.column_dimensions['F'].width = 20
        ws_recent_not_executed.column_dimensions['G'].width = 12
        
        # 保存到内存
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # 生成文件名
        filename = f'测试报告_{version}_{date.today().strftime("%Y%m%d")}.xlsx'
        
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
