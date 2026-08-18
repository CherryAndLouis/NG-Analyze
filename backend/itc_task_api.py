"""
ITC执行任务API
支持自定义脚本筛选、动态Rack选择、任务创建等功能
"""
from flask import Blueprint, request, jsonify, send_file
from models import db, TestScript, RerunTask, RerunTaskScript
from sqlalchemy import text, func
from datetime import datetime
import requests
import json
import logging
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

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
                WHERE svn_status = 'active' AND version = :version
                GROUP BY team_name
                ORDER BY team_name
            """), {'version': version}).all()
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


@itc_task_bp.route('/download-template', methods=['GET'])
def download_template():
    """
    下载Excel导入模板
    
    模板包含两列：版本、脚本名称
    提供一个示例行供参考
    """
    try:
        # 创建工作簿
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '脚本列表'
        
        # 设置表头样式
        header_font = Font(bold=True, color='FFFFFF', size=11)
        header_fill = PatternFill(start_color='3F51B5', end_color='3F51B5', fill_type='solid')
        header_align = Alignment(horizontal='center', vertical='center')
        
        # 表头
        headers = ['版本', '脚本名称']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align
        
        # 示例行（仅作参考，用户需删除后填写）
        ws.cell(row=2, column=1, value='V9')
        ws.cell(row=2, column=2, value='test_BGP_IP46_40_01_01_02_T166_P67494_1_0_1.py')
        
        # 设置列宽
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 60
        
        # 添加说明sheet
        ws2 = wb.create_sheet('说明')
        instructions = [
            ['ITC任务脚本导入模板说明', ''],
            ['', ''],
            ['1. 填写规则:', ''],
            ['', '   - 版本: 数据库中存在的版本，如 V9、VPP、CR脚本、Version_notsupport'],
            ['', '   - 脚本名称: 数据库中 test_scripts 表的 script_name 字段值'],
            ['', '   - 两列都必须填写，不能为空'],
            ['', ''],
            ['2. 校验规则:', ''],
            ['', '   - 系统会校验 脚本名称 + 版本 在数据库中是否存在'],
            ['', '   - 仅匹配 active 状态的脚本（deleted 状态不匹配）'],
            ['', '   - 重复的脚本会自动去重'],
            ['', ''],
            ['3. 示例:', ''],
            ['版本', '脚本名称'],
            ['V9', 'test_BGP_IP46_40_01_01_02_T166_P67494_1_0_1.py'],
            ['VPP', 'test_xxx.py'],
            ['', ''],
            ['4. 注意:', ''],
            ['', '   - 请删除示例行后再上传'],
            ['', '   - 脚本名称区分大小写'],
            ['', '   - 文件格式为 .xlsx'],
        ]
        for row_data in instructions:
            ws2.append(row_data)
        ws2.column_dimensions['A'].width = 30
        ws2.column_dimensions['B'].width = 70
        
        # 保存到内存
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name='ITC任务脚本导入模板.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        logger.error(f'下载模板失败: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500


@itc_task_bp.route('/import-scripts', methods=['POST'])
def import_scripts():
    """
    从Excel导入脚本列表
    
    接收Excel文件，解析其中的 脚本名称 + 版本 列，
    校验数据库中是否存在，返回校验结果和可用的脚本列表
    """
    try:
        # 检查文件上传
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '未找到上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '文件名为空'}), 400
        
        # 检查文件扩展名
        if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
            return jsonify({'success': False, 'error': '只支持 .xlsx 或 .xls 格式文件'}), 400
        
        # 读取Excel文件
        try:
            wb = openpyxl.load_workbook(file, data_only=True)
        except Exception as e:
            return jsonify({'success': False, 'error': f'Excel文件读取失败: {str(e)}'}), 400
        
        # 获取第一个sheet
        ws = wb.active
        
        # 读取表头，定位列索引
        header_row = [cell.value for cell in ws[1]]
        version_col = None
        name_col = None
        
        for idx, h in enumerate(header_row):
            if h is None:
                continue
            h_str = str(h).strip()
            if h_str in ('版本', 'version', 'Version'):
                version_col = idx
            elif h_str in ('脚本名称', '脚本名', 'script_name', 'script name', 'Script Name'):
                name_col = idx
        
        if version_col is None or name_col is None:
            return jsonify({
                'success': False,
                'error': '未找到“版本”或“脚本名称”列，请使用模板上传'
            }), 400
        
        # 收集Excel中的脚本数据
        imported_items = []  # [{version, script_name, row_num}]
        seen_keys = set()  # 去重 (version, script_name)
        
        for row_idx in range(2, ws.max_row + 1):
            version_val = ws.cell(row=row_idx, column=version_col + 1).value
            name_val = ws.cell(row=row_idx, column=name_col + 1).value
            
            if version_val is None and name_val is None:
                continue  # 空行跳过
            
            version_str = str(version_val).strip() if version_val is not None else ''
            name_str = str(name_val).strip() if name_val is not None else ''
            
            if not version_str or not name_str:
                # 缺失字段，记录为错误
                imported_items.append({
                    'version': version_str,
                    'script_name': name_str,
                    'row_num': row_idx,
                    'status': 'invalid',
                    'error': '版本或脚本名称为空'
                })
                continue
            
            key = (version_str, name_str)
            if key in seen_keys:
                continue  # 重复跳过
            seen_keys.add(key)
            
            imported_items.append({
                'version': version_str,
                'script_name': name_str,
                'row_num': row_idx,
                'status': 'pending'
            })
        
        if not imported_items:
            return jsonify({'success': False, 'error': 'Excel中没有有效数据行'}), 400
        
        # 批量查询数据库校验
        # 收集所有 version + name 组合
        versions_set = set(item['version'] for item in imported_items if item['status'] == 'pending')
        names_set = set(item['script_name'] for item in imported_items if item['status'] == 'pending')
        
        if versions_set and names_set:
            # 使用动态构造 IN 子句的占位符（SQLAlchemy 1.x/2.x 兼容写法）
            version_params = {f'v{i}': v for i, v in enumerate(versions_set)}
            name_params = {f'n{i}': n for i, n in enumerate(names_set)}
            version_placeholders = ','.join([':' + k for k in version_params.keys()])
            name_placeholders = ','.join([':' + k for k in name_params.keys()])
            
            params = {**version_params, **name_params}
            
            # 一次性查询所有匹配的脚本（仅 active 状态，与 filter-scripts 一致）
            db_result = db.session.execute(text(f"""
                SELECT id, script_name, script_path, team_name, status, 
                       last_run, is_flaky, version, execution_count, svn_status, assignee
                FROM test_scripts
                WHERE version IN ({version_placeholders})
                  AND script_name IN ({name_placeholders})
                  AND svn_status = 'active'
            """), params).all()
            
            # 构建 (version, name) -> script_info 映射
            db_map = {}
            for r in db_result:
                key = (r[7], r[1])  # (version, script_name)
                db_map[key] = {
                    'script_id': r[0],
                    'script_name': r[1],
                    'script_path': r[2],
                    'team_name': r[3] if r[3] else '未知',
                    'status': r[4] if r[4] else 'NULL',
                    'last_run': str(r[5]) if r[5] else '',
                    'is_flaky': bool(r[6]),
                    'version': r[7],
                    'execution_count': r[8] if r[8] else 0,
                    'svn_status': r[9],
                    'assignee': r[10] if r[10] else ''
                }
        else:
            db_map = {}
        
        # 构建返回结果
        matched_scripts = []  # 校验通过、可用的脚本
        unmatched_items = []  # 校验失败、数据库中不存在
        invalid_items = []  # 数据不完整
        
        for item in imported_items:
            if item['status'] == 'invalid':
                invalid_items.append(item)
                continue
            
            key = (item['version'], item['script_name'])
            db_script = db_map.get(key)
            
            if db_script:
                # 校验通过
                script_info = {
                    **db_script,
                    'row_num': item['row_num'],
                    'match_status': 'matched'
                }
                matched_scripts.append(script_info)
            else:
                # 校验失败
                unmatched_items.append({
                    'version': item['version'],
                    'script_name': item['script_name'],
                    'row_num': item['row_num'],
                    'match_status': 'unmatched',
                    'error': '数据库中未找到该脚本（版本+名称不匹配）'
                })
        
        logger.info(f'Excel导入校验完成: 总计{len(imported_items)}个, 匹配{len(matched_scripts)}个, 未匹配{len(unmatched_items)}个, 无效{len(invalid_items)}个')
        
        return jsonify({
            'success': True,
            'total_count': len(imported_items),
            'matched_count': len(matched_scripts),
            'unmatched_count': len(unmatched_items),
            'invalid_count': len(invalid_items),
            'matched_scripts': matched_scripts,
            'unmatched_items': unmatched_items,
            'invalid_items': invalid_items,
            'message': f'导入完成：匹配 {len(matched_scripts)} 个，未匹配 {len(unmatched_items)} 个，无效 {len(invalid_items)} 个'
        })
        
    except Exception as e:
        logger.error(f'Excel导入失败: {e}')
        import traceback
        logger.error(traceback.format_exc())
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
        assignee = (data.get('assignee') or '').strip()  # 维护人过滤
        has_assignee = data.get('has_assignee', '')  # true/false/''
        page = data.get('page', 1)
        per_page = data.get('per_page', 50)  # 默认每页50条
        
        # 构建基础查询条件
        conditions = []
        params = {}
        
        # 版本过滤
        if versions and len(versions) > 0:
            if len(versions) == 1:
                conditions.append("ts.version = :version_single")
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
        
        # 维护人过滤（未指派优先于具体维护人）
        if has_assignee == 'false':
            conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
        elif assignee:
            conditions.append("ts.assignee = :assignee")
            params['assignee'] = assignee
        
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
                   ts.last_run, ts.is_flaky, ts.version, ts.execution_count, ts.assignee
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
                'execution_count': r[8] if r[8] else 0,
                'assignee': r[9] if r[9] else ''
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


@itc_task_bp.route('/get-all-script-ids', methods=['POST'])
def get_all_script_ids():
    """
    根据过滤条件获取所有匹配的脚本ID（不分页）
    
    用于"全选所有页"功能，返回完整的script_id列表
    """
    try:
        data = request.json or {}
        
        versions = data.get('version', [])
        team_names = data.get('team_name', [])
        statuses = data.get('status', [])
        execution_status = data.get('execution_status', '')
        is_flaky = data.get('is_flaky')
        keyword = data.get('keyword', '')
        assignee = (data.get('assignee') or '').strip()  # 维护人过滤
        has_assignee = data.get('has_assignee', '')  # true/false/''
        
        # 构建查询条件（与filter-scripts完全一致，但不分页）
        conditions = []
        params = {}
        
        if versions and len(versions) > 0:
            if len(versions) == 1:
                conditions.append("ts.version = :version_single")
                params['version_single'] = versions[0]
            else:
                conditions.append("ts.version IN :versions")
                params['versions'] = tuple(versions)
        
        if team_names and len(team_names) > 0:
            if len(team_names) == 1:
                conditions.append("ts.team_name = :team_single")
                params['team_single'] = team_names[0]
            else:
                conditions.append("ts.team_name IN :team_names")
                params['team_names'] = tuple(team_names)
        
        if statuses and len(statuses) > 0:
            if len(statuses) == 1:
                conditions.append("ts.status = :status_single")
                params['status_single'] = statuses[0]
            else:
                conditions.append("ts.status IN :statuses")
                params['statuses'] = tuple(statuses)
        
        if is_flaky is not None:
            if is_flaky:
                conditions.append("ts.is_flaky = 1")
            else:
                conditions.append("ts.is_flaky = 0")
        
        if keyword:
            conditions.append("ts.script_name LIKE :keyword")
            params['keyword'] = f'%{keyword}%'
        
        # 维护人过滤（未指派优先于具体维护人）
        if has_assignee == 'false':
            conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
        elif assignee:
            conditions.append("ts.assignee = :assignee")
            params['assignee'] = assignee
        
        if execution_status == 'never_run':
            conditions.append("(ts.last_run IS NULL OR ts.execution_count = 0)")
        elif execution_status == 'not_executed_3days':
            conditions.append("(ts.last_run IS NULL OR ts.last_run < DATE_SUB(NOW(), INTERVAL 3 DAY)) AND ts.team_name NOT IN ('暂不支持', 'Netconf')")
        elif execution_status == 'recent_failed':
            conditions.append("ts.status IN ('NG', 'ERROR')")
        
        where_clause = "ts.svn_status = 'active'"
        if conditions:
            where_clause += " AND " + " AND ".join(conditions)
        
        # 只查询ID，不分页，性能好
        id_query = f"SELECT ts.id FROM test_scripts ts WHERE {where_clause}"
        result = db.session.execute(text(id_query), params).all()
        script_ids = [r[0] for r in result]
        
        logger.info(f'获取全部脚本ID: 过滤条件匹配 {len(script_ids)} 个脚本')
        
        return jsonify({
            'success': True,
            'script_ids': script_ids,
            'total_count': len(script_ids)
        })
        
    except Exception as e:
        logger.error(f'获取全部脚本ID失败: {e}')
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
    - username: 执行任务的域账号（可选，默认使用系统配置的l18630）
    """
    try:
        data = request.json or {}
        
        task_name = data.get('task_name', '')
        version = data.get('version', 'V9')
        script_ids = data.get('script_ids', [])
        rack_ids = data.get('rack_ids', [])
        description = data.get('description', '')
        username = data.get('username', '').strip()
        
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
            from allNgRun import getScriptTaskIdWithRacks
            import re
            
            script_paths = [s['script_path'] for s in script_infos]
            
            # 构建动态rack配置
            rack_list_for_itc = []
            for rack in selected_racks:
                rack_list_for_itc.append({
                    'lab': rack.get('lab_name', ''),
                    'rack': [rack.get('rack_name', '')]
                })
            
            # 将脚本路径按SVN基础路径分组
            # getScriptTaskIdWithRacks 接收 Dict[str, List[str]] 格式
            svn_path_dict = {}
            base_pattern = re.compile(r'(http://[^/]+/[^/]+/[^/]+/[^/]+/[^/]+/)')
            for full_path in script_paths:
                match = base_pattern.match(full_path)
                if match:
                    base_path = match.group(1)
                    relative_path = full_path.replace(base_path, '')
                    if base_path not in svn_path_dict:
                        svn_path_dict[base_path] = []
                    svn_path_dict[base_path].append(relative_path)
                else:
                    logger.warning(f'无法解析脚本路径的SVN基础路径: {full_path}')
            
            if not svn_path_dict:
                raise Exception('无法解析任何脚本路径的SVN基础路径')
            
            logger.info(f'脚本分组完成，共 {len(svn_path_dict)} 个SVN基础路径')
            
            itc_task_ids = getScriptTaskIdWithRacks(
                svn_path_dict,
                rack_list_for_itc if rack_list_for_itc else None,
                username if username else None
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