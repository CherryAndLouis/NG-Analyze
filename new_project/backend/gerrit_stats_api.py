# -*- coding: utf-8 -*-
"""
Gerrit规格补齐统计API
"""
from flask import Blueprint, jsonify, request, send_file
import logging
import threading
import os
import re
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)

gerrit_stats_bp = Blueprint('gerrit_stats', __name__, url_prefix='/api/gerrit-stats')

# Gerrit配置
GERRIT_URL = 'http://10.99.72.149:8080'
GERRIT_USER = 'admin'
GERRIT_PASSWORD = 'IYvGlhEbmzZzEjngHNqzRzyDlLChX18f+vKiKMhk/Q'
PROJECT_NAME = 'Pre-archiving-cmwtest'

# 存储统计任务状态
gerrit_stats_tasks = {}


def get_status_priority(status):
    """获取评审状态的优先级"""
    priority_map = {'MERGED': 3, 'OPEN': 2, 'ABANDONED': 1}
    return priority_map.get(status, 0)


def select_best_script_record(script_list):
    """从同一脚本的多次提交记录中选择最佳记录"""
    sorted_list = sorted(script_list, key=lambda x: (
        x['_status_priority'],
        x['submit_time'] if x['submit_time'] else '',
        x['merge_time'] if x['merge_time'] else ''
    ), reverse=True)
    best_record = sorted_list[0]
    del best_record['_status_priority']
    return best_record


def run_gerrit_stats_task(task_id, start_date, end_date, commit_keyword, output_dir):
    """后台执行Gerrit统计任务"""
    global gerrit_stats_tasks
    
    try:
        from pygerrit2 import GerritRestAPI, HTTPBasicAuth
        import pandas as pd
        
        gerrit_stats_tasks[task_id]['status'] = 'running'
        gerrit_stats_tasks[task_id]['progress'] = '正在连接Gerrit...'
        
        # 连接Gerrit
        auth = HTTPBasicAuth(GERRIT_USER, GERRIT_PASSWORD)
        rest = GerritRestAPI(url=GERRIT_URL, auth=auth)
        
        gerrit_stats_tasks[task_id]['progress'] = '获取评审记录...'
        
        # 获取changes
        all_changes = []
        
        # 获取merged记录
        merged_query = f"status:merged mergedafter:{start_date} mergedbefore:{end_date} project:{PROJECT_NAME}"
        merged_changes = rest.get(f'/changes/?q={merged_query}&o=CURRENT_REVISION&o=CURRENT_FILES')
        all_changes.extend(merged_changes)
        
        # 获取open记录
        open_changes = rest.get(f'/changes/?q=status:open project:{PROJECT_NAME}&o=CURRENT_REVISION&o=CURRENT_FILES')
        all_changes.extend(open_changes)
        
        # 获取abandoned记录 - 使用limit限制数量避免超时
        try:
            abandoned_query = f"status:abandoned project:{PROJECT_NAME} limit:500"
            abandoned_changes = rest.get(f'/changes/?q={abandoned_query}&o=CURRENT_REVISION&o=CURRENT_FILES')
            all_changes.extend(abandoned_changes)
        except Exception as e:
            logger.warning(f"获取abandoned记录超时，跳过: {e}")
            gerrit_stats_tasks[task_id]['progress'] = 'abandoned记录获取超时，已跳过...'
        
        gerrit_stats_tasks[task_id]['progress'] = f'获取到{len(all_changes)}条评审记录，开始分析...'
        gerrit_stats_tasks[task_id]['total_changes'] = len(all_changes)
        gerrit_stats_tasks[task_id]['processed_changes'] = 0
        
        # 分析changes
        script_dict = {}
        pattern = re.compile(r'^/test.*\\.py$')
        
        for i, change in enumerate(all_changes):
            gerrit_stats_tasks[task_id]['processed_changes'] = i + 1
            
            subject = change.get('subject', '')
            if commit_keyword not in subject:
                continue
            
            change_number = change.get('_number')
            status = change.get('status')
            owner = change.get('owner', {}).get('username', 'unknown')
            created = change.get('created', '')
            merged_time = ''
            if status == 'MERGED':
                merged_time = change.get('updated', '')
            
            # 获取文件列表
            revisions = change.get('revisions', {})
            current_revision = change.get('current_revision', '')
            if current_revision and current_revision in revisions:
                files = revisions[current_revision].get('files', {})
                for file_path in files.keys():
                    if pattern.match(file_path):
                        script_info = {
                            'script_path': file_path,
                            'script_name': os.path.basename(file_path),
                            'submitter': owner,
                            'submit_time': created,
                            'change_number': change_number,
                            'status': status,
                            'merge_time': merged_time,
                            'subject': subject,
                            '_status_priority': get_status_priority(status)
                        }
                        if file_path not in script_dict:
                            script_dict[file_path] = [script_info]
                        else:
                            script_dict[file_path].append(script_info)
        
        # 去重处理
        gerrit_stats_tasks[task_id]['progress'] = '去重处理...'
        script_details = []
        duplicate_count = 0
        merged_count = 0
        open_count = 0
        abandoned_count = 0
        
        for script_path, script_list in script_dict.items():
            if len(script_list) > 1:
                duplicate_count += len(script_list) - 1
            best_record = select_best_script_record(script_list)
            script_details.append(best_record)
            
            if best_record['status'] == 'MERGED':
                merged_count += 1
            elif best_record['status'] == 'OPEN':
                open_count += 1
            elif best_record['status'] == 'ABANDONED':
                abandoned_count += 1
        
        total_scripts = len(script_details)
        merge_rate = (merged_count / total_scripts * 100) if total_scripts > 0 else 0
        
        # 生成Excel报告
        gerrit_stats_tasks[task_id]['progress'] = '生成报告...'
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(output_dir, f'gerrit_stats_{timestamp}.xlsx')
        
        df = pd.DataFrame(script_details)
        if len(script_details) > 0:
            owner_stats = df.groupby('submitter').agg({
                'script_name': 'count',
                'status': lambda x: (x == 'MERGED').sum()
            }).reset_index()
            owner_stats.columns = ['submitter', 'total_scripts', 'merged_count']
            owner_stats['merge_rate'] = (owner_stats['merged_count'] / owner_stats['total_scripts'] * 100).round(2)
            owner_stats = owner_stats.sort_values('total_scripts', ascending=False)
        else:
            owner_stats = pd.DataFrame()
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='脚本详细列表', index=False)
            if len(owner_stats) > 0:
                owner_stats.to_excel(writer, sheet_name='按提交人统计', index=False)
            summary_df = pd.DataFrame([{
                '时间范围': f'{start_date} 至 {end_date}',
                '筛选关键词': commit_keyword,
                '原始评审记录数': len(script_details) + duplicate_count,
                '去重后脚本总数': total_scripts,
                '重复提交脚本数': duplicate_count,
                '已merge数': merged_count,
                '评审中': open_count,
                '已放弃': abandoned_count,
                '入库率': f'{merge_rate:.2f}%'
            }])
            summary_df.to_excel(writer, sheet_name='总体统计', index=False)
        
        gerrit_stats_tasks[task_id]['status'] = 'completed'
        gerrit_stats_tasks[task_id]['progress'] = '统计完成'
        gerrit_stats_tasks[task_id]['result'] = {
            'total_scripts': total_scripts,
            'merged_count': merged_count,
            'open_count': open_count,
            'abandoned_count': abandoned_count,
            'duplicate_count': duplicate_count,
            'merge_rate': round(merge_rate, 2),
            'output_file': output_file,
            'owner_stats': owner_stats.to_dict('records')[:20] if len(owner_stats) > 0 else []
        }
        
        if hasattr(rest, 'session'):
            rest.session.close()
        
        logger.info(f"Gerrit统计任务 {task_id} 完成")
        
    except Exception as e:
        logger.error(f"Gerrit统计任务 {task_id} 失败: {e}")
        gerrit_stats_tasks[task_id]['status'] = 'failed'
        gerrit_stats_tasks[task_id]['error'] = str(e)


@gerrit_stats_bp.route('/start', methods=['POST'])
def start_gerrit_stats():
    """启动Gerrit规格补齐统计任务"""
    try:
        data = request.get_json()
        start_date = data.get('start_date', '')
        end_date = data.get('end_date', '')
        commit_keyword = data.get('commit_keyword', '规格补齐')
        
        if not start_date or not end_date:
            return jsonify({'success': False, 'error': '请指定时间范围'}), 400
        
        task_id = str(uuid.uuid4())[:8]
        
        output_dir = os.path.join(os.path.dirname(__file__), 'gerrit_stats_output')
        os.makedirs(output_dir, exist_ok=True)
        
        gerrit_stats_tasks[task_id] = {
            'status': 'pending',
            'progress': '',
            'start_date': start_date,
            'end_date': end_date,
            'commit_keyword': commit_keyword,
            'start_time': datetime.now().isoformat()
        }
        
        thread = threading.Thread(
            target=run_gerrit_stats_task,
            args=(task_id, start_date, end_date, commit_keyword, output_dir)
        )
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'message': '统计任务已启动'
        })
        
    except Exception as e:
        logger.error(f"启动Gerrit统计失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@gerrit_stats_bp.route('/status/<task_id>', methods=['GET'])
def get_gerrit_stats_status(task_id):
    """获取Gerrit统计任务状态"""
    if task_id not in gerrit_stats_tasks:
        return jsonify({'success': False, 'error': '任务不存在'}), 404
    
    task_info = gerrit_stats_tasks[task_id]
    return jsonify({
        'success': True,
        'task': task_info
    })


@gerrit_stats_bp.route('/download', methods=['GET'])
def download_gerrit_stats_result():
    """下载Gerrit统计结果Excel文件"""
    file_path = request.args.get('file', '')
    
    if not file_path:
        return jsonify({'error': '未指定文件路径'}), 400
    
    allowed_dir = os.path.join(os.path.dirname(__file__), 'gerrit_stats_output')
    if not os.path.abspath(file_path).startswith(os.path.abspath(allowed_dir)):
        return jsonify({'error': '非法文件路径'}), 403
    
    if not os.path.exists(file_path):
        return jsonify({'error': '文件不存在'}), 404
    
    try:
        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path)
        )
    except Exception as e:
        logger.error(f"下载文件失败: {e}")
        return jsonify({'error': str(e)}), 500