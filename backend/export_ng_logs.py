"""
导出NG脚本日志文件
将所有NG脚本的日志、错误信息、脚本内容导出到文件中，方便AI分析

使用方法:
    python backend/export_ng_logs.py [--version V9]

输出:
    log/{version}/脚本名.log
"""

import sys
import os
import re
import base64
import subprocess
from datetime import datetime

from pytestlog_error_nav import render_error_report_from_log_str, render_full_error_tree

# 添加backend目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from models import db, TestScript, ScriptExecution
from sqlalchemy import desc
import requests


def decode_log_content(log_content: str) -> str:
    """解码日志中的base64内容"""
    if not log_content:
        return ''
    
    def decode_base64_content(match):
        field_type = match.group(1)
        encoded_str = match.group(2)
        try:
            decoded = base64.b64decode(encoded_str).decode('utf-8', errors='ignore')
            return f"[{field_type}: {decoded}]"
        except:
            return f"[{field_type}解码失败]"
    
    cleaned = re.sub(r'_LINK:\[([^\]]+)\]', r'[LINK: \1]', log_content)
    cleaned = re.sub(
        r'_(HTML|CMD|JSON):b?[\'"]([^\'"]+)[\'"]',
        decode_base64_content,
        cleaned
    )
    return cleaned


def get_svn_command():
    """获取SVN命令路径"""
    SVN_COMMAND = 'svn'
    SLIKSVN_PATH = r'C:\Program Files\SlikSvn\bin\svn.exe'
    
    try:
        subprocess.run([SVN_COMMAND, '--version'], capture_output=True, timeout=5)
        return SVN_COMMAND
    except (FileNotFoundError, subprocess.TimeoutExpired):
        if os.path.exists(SLIKSVN_PATH):
            print(f"    使用SlikSvn: {SLIKSVN_PATH}")
            return SLIKSVN_PATH
        else:
            return SVN_COMMAND


def read_script_content(script_path: str) -> str:
    """读取脚本内容（支持SVN路径和本地路径）"""
    if not script_path:
        return None
    
    try:
        # 如果是SVN路径
        if script_path.startswith('http://') or script_path.startswith('https://'):
            print(f"    从SVN读取: {script_path}")
            svn_cmd = get_svn_command()
            
            result = subprocess.run(
                [svn_cmd, 'cat', script_path],
                capture_output=True,
                timeout=30
            )
            
            if result.returncode == 0:
                try:
                    content = result.stdout.decode('utf-8')
                    return content
                except UnicodeDecodeError:
                    try:
                        content = result.stdout.decode('gbk')
                        return content
                    except UnicodeDecodeError:
                        content = result.stdout.decode('utf-8', errors='ignore')
                        return content
            else:
                error_msg = result.stderr.decode('utf-8', errors='ignore')
                print(f"    SVN读取失败: {error_msg}")
                return None
        
        # 如果是本地路径
        else:
            if os.path.exists(script_path):
                print(f"    从本地读取: {script_path}")
                with open(script_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
            else:
                print(f"    本地路径不存在: {script_path}")
                return None
                
    except Exception as e:
        print(f"    读取脚本内容失败: {e}")
        return None

def get_log_content(execution):
    """获取执行记录的日志内容"""
    try:
        script = execution.script
        if not script:
            return decode_log_content(execution.error_message or '')
        
        script_name = script.script_name or ''
        is_tcl = script_name.endswith('.tcl')
        
        if is_tcl and execution.itc_log_file:
            # TCL脚本：从itc_log_file获取XML日志
            log_url = execution.itc_log_file
            if not log_url.startswith('http'):
                log_url = f'http://{log_url}'
            
            response = requests.get(log_url, timeout=10)
            
            if response.status_code == 200:
                try:
                    content = response.content.decode('utf-8')
                    return decode_log_content(content)
                except UnicodeDecodeError:
                    content = response.content.decode('gbk', errors='ignore')
                    return decode_log_content(content)
            else:
                return decode_log_content(execution.error_message or '')
        
        elif not is_tcl and execution.itc_feature_name and execution.task_id and execution.itc_script_id:
            # Python脚本：调用ITC日志API
            log_url = 'http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/log'
            params = {
                'module': execution.itc_feature_name,
                'taskId': execution.task_id,
                'scriptIds': execution.itc_script_id
            }
            
            response = requests.get(log_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # 处理不同类型的返回数据
                log_data = None
                if isinstance(data, dict):
                    # 可能是 {code: 200, data: {...}} 或直接的dict
                    if data.get('code') == 200 and data.get('data'):
                        log_data = data['data']
                    else:
                        # 尝试将整个dict转为字符串
                        import ast
                        try:
                            # 转为Python repr格式字符串以便解析
                            log_data = str(data)
                        except Exception:
                            log_data = str(data)
                elif isinstance(data, list):
                    # list类型：直接转为字符串
                    import ast
                    try:
                        # 转为Python list的repr字符串
                        log_data = str(data)
                    except Exception:
                        log_data = '\n'.join(str(item) for item in data)
                elif isinstance(data, str):
                    log_data = data
                
                if log_data and len(str(log_data).strip()) > 0:
                    # 使用完整错误导航树函数
                    log_str = str(log_data)
                    tree_content, topo_info = render_full_error_tree(log_str, compress_retry=True)
                    
                    # 组装输出：错误导航树 + 拓扑信息
                    parts = [tree_content]
                    if topo_info:
                        parts.append(topo_info)
                    return "\n\n".join(parts)
                else:
                    return decode_log_content(execution.error_message or '')
            else:
                return decode_log_content(execution.error_message or '')
        else:
            return decode_log_content(execution.error_message or '')
    
    except Exception as e:
        print(f"    [警告] 获取日志失败: {e}")
        return decode_log_content(execution.error_message or '')


def export_ng_logs(version='V9', max_scripts=None):
    """导出NG脚本日志"""
    
    with app.app_context():
        print("=" * 80)
        print(f"导出NG脚本日志 - 版本: {version}")
        print("=" * 80)
        print()
        
        # 创建输出目录
        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'log', version)
        os.makedirs(output_dir, exist_ok=True)
        print(f"输出目录: {output_dir}")
        print()
        
        # 查询所有NG和ERROR状态的脚本
        query = TestScript.query.filter(
            TestScript.version == version,
            TestScript.status.in_(['NG', 'ERROR'])
        )
        
        if max_scripts:
            query = query.limit(max_scripts)
        
        ng_scripts = query.all()
        print(f"找到 {len(ng_scripts)} 个NG/ERROR脚本")
        print()
        
        success_count = 0
        fail_count = 0
        
        for i, script in enumerate(ng_scripts, 1):
            try:
                print(f"[{i}/{len(ng_scripts)}] 处理: {script.script_name}")
                
                # 获取最近的失败执行记录
                recent_execution = ScriptExecution.query.filter(
                    ScriptExecution.script_id == script.id,
                    ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
                ).order_by(desc(ScriptExecution.executed_at)).first()
                
                # 获取日志内容
                log_content = ''
                if recent_execution:
                    print(f"  → 获取日志...")
                    log_content = get_log_content(recent_execution)
                
                # 获取错误信息
                error_message = script.error_message or ''
                
                # 获取脚本内容
                print(f"  → 读取脚本内容...")
                script_content = read_script_content(script.script_path)
                
                # 构建文件内容
                file_content = f"""{'=' * 80}
脚本名称: {script.script_name}
脚本路径: {script.script_path or 'N/A'}
脚本状态: {script.status}
版本: {script.version}
导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'=' * 80}

{'─' * 80}
【错误信息】
{'─' * 80}

{error_message if error_message else '无错误信息'}

{'─' * 80}
【执行日志】
{'─' * 80}

{log_content if log_content else '无日志内容'}

{'─' * 80}
【脚本源码】
{'─' * 80}

{script_content if script_content else '无法读取脚本源码'}
"""
                
                # 生成文件名（替换特殊字符）
                safe_name = script.script_name.replace('/', '_').replace('\\', '_').replace(':', '_')
                safe_name = safe_name.replace('*', '_').replace('?', '_').replace('"', '_')
                safe_name = safe_name.replace('<', '_').replace('>', '_').replace('|', '_')
                
                # 限制文件名长度
                if len(safe_name) > 200:
                    safe_name = safe_name[:200]
                
                output_file = os.path.join(output_dir, f"{safe_name}.log")
                
                # 写入文件
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(file_content)
                
                print(f"  ✓ 已导出: {output_file}")
                success_count += 1
                
            except Exception as e:
                print(f"  ✗ 导出失败: {e}")
                fail_count += 1
        
        print()
        print("=" * 80)
        print("导出完成")
        print("=" * 80)
        print(f"总计: {len(ng_scripts)} 个脚本")
        print(f"成功: {success_count} 个")
        print(f"失败: {fail_count} 个")
        print(f"输出目录: {output_dir}")
        print("=" * 80)


def export_triple_fail_logs(version='V9', max_scripts=None):
    """
    导出最近三次有效执行都是NG/ERROR的脚本日志
    这类脚本属于高优先级需要关注的问题
    """
    from collections import defaultdict
    from sqlalchemy import text
    
    with app.app_context():
        print("=" * 80)
        print(f"导出最近三次都失败的脚本日志 - 版本: {version}")
        print("=" * 80)
        print()
        
        # 创建输出目录
        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'log-cr-3fail', version, 'triple_fail')
        os.makedirs(output_dir, exist_ok=True)
        print(f"输出目录: {output_dir}")
        print()
        
        # 使用窗口函数获取每个脚本的最近3条有效执行记录
        recent_exec_sql = text("""
            WITH ranked_executions AS (
                SELECT 
                    se.script_id,
                    se.status,
                    ROW_NUMBER() OVER (PARTITION BY se.script_id ORDER BY se.executed_at DESC) as rn
                FROM script_executions se
                JOIN test_scripts ts ON se.script_id = ts.id
                WHERE ts.version = :version
                  AND se.status != 'NOT TEST' 
                  AND se.status IS NOT NULL
            )
            SELECT script_id, status
            FROM ranked_executions
            WHERE rn <= 3
        """)
        
        result_proxy = db.session.execute(recent_exec_sql, {'version': version})
        
        exec_map = defaultdict(list)
        for row in result_proxy:
            exec_map[row.script_id].append(row.status)
        
        # 找出最近有效执行都非OK的脚本
        # 规则：最近有效执行都不过（最多看3条，少也可以）
        triple_fail_ids = []
        for sid, recent in exec_map.items():
            if len(recent) >= 1 and all(s not in ['OK', 'pass'] for s in recent):
                triple_fail_ids.append(sid)
        
        print(f"找到 {len(triple_fail_ids)} 个最近三次都失败的脚本")
        print()
        
        if max_scripts:
            triple_fail_ids = triple_fail_ids[:max_scripts]
            print(f"限制导出前 {max_scripts} 个脚本")
            print()
        
        # 查询脚本详情
        scripts = TestScript.query.filter(TestScript.id.in_(triple_fail_ids)).all()
        script_dict = {s.id: s for s in scripts}
        
        success_count = 0
        fail_count = 0
        
        for i, sid in enumerate(triple_fail_ids, 1):
            script = script_dict.get(sid)
            if not script:
                print(f"[{i}/{len(triple_fail_ids)}] 跳过: 脚本ID {sid} 不存在")
                fail_count += 1
                continue
                
            try:
                print(f"[{i}/{len(triple_fail_ids)}] 处理: {script.script_name}")
                
                # 获取最近的失败执行记录
                recent_execution = ScriptExecution.query.filter(
                    ScriptExecution.script_id == script.id,
                    ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
                ).order_by(desc(ScriptExecution.executed_at)).first()
                
                # 获取日志内容
                log_content = ''
                if recent_execution:
                    print(f"  → 获取日志...")
                    log_content = get_log_content(recent_execution)
                
                # 获取错误信息
                error_message = script.error_message or ''
                
                # 获取脚本内容
                print(f"  → 读取脚本内容...")
                script_content = read_script_content(script.script_path)
                
                # 获取最近三次执行记录用于展示
                recent_three = ScriptExecution.query.filter(
                    ScriptExecution.script_id == script.id,
                    ScriptExecution.status != 'NOT TEST'
                ).order_by(desc(ScriptExecution.executed_at)).limit(3).all()
                
                exec_history = '\n'.join([
                    f"  执行{i+1}: {e.status} @ {e.executed_at.strftime('%Y-%m-%d %H:%M:%S') if e.executed_at else 'N/A'}"
                    for i, e in enumerate(recent_three)
                ])
                
                # 构建文件内容
                file_content = f"""{'=' * 80}
脚本名称: {script.script_name}
脚本路径: {script.script_path or 'N/A'}
脚本状态: {script.status}
版本: {script.version}
导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
标记: 【最近三次执行均失败 - 高优先级关注】
{'=' * 80}

最近三次执行记录:
{exec_history}

{'─' * 80}
【错误信息】
{'─' * 80}

{error_message if error_message else '无错误信息'}

{'─' * 80}
【执行日志】
{'─' * 80}

{log_content if log_content else '无日志内容'}

{'─' * 80}
【脚本内容】
{'─' * 80}

{script_content if script_content else '无法读取脚本内容'}

{'=' * 80}
"""
                
                # 写入文件
                safe_name = re.sub(r'[\\/*?:"<>|]', '_', script.script_name)
                output_file = os.path.join(output_dir, f"{safe_name}.log")
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(file_content)
                
                print(f"  ✓ 已导出: {output_file}")
                success_count += 1
                
            except Exception as e:
                print(f"  ✗ 导出失败: {e}")
                fail_count += 1
        
        print()
        print("=" * 80)
        print("导出完成")
        print("=" * 80)
        print(f"总计: {len(triple_fail_ids)} 个脚本")
        print(f"成功: {success_count} 个")
        print(f"失败: {fail_count} 个")
        print(f"输出目录: {output_dir}")
        print("=" * 80)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='导出NG脚本日志')
    parser.add_argument('--version', '-v', default='CR脚本', help='版本号（默认V9）')
    parser.add_argument('--max', '-m', type=int, default=None, help='最大导出数量（可选）')
    parser.add_argument('--mode', choices=['ng', 'triple', 'all'], default='triple',
                        help='导出模式: ng=所有NG/ERROR脚本, triple=最近三次都失败的脚本, all=全部导出')
    
    args = parser.parse_args()
    
    if args.mode == 'ng':
        export_ng_logs(version=args.version, max_scripts=args.max)
    elif args.mode == 'triple':
        export_triple_fail_logs(version=args.version, max_scripts=args.max)
    elif args.mode == 'all':
        print("导出所有NG/ERROR脚本日志...")
        export_ng_logs(version=args.version, max_scripts=args.max)
        print("\n导出最近三次都失败的脚本日志...")
        export_triple_fail_logs(version=args.version, max_scripts=args.max)
