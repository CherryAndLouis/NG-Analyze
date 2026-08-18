"""
Task 273697 批量AI分析脚本
从ITC直接拉取NG/ERROR脚本，用MiniMax AI批量分析
日志内容来源：ITC ngReason字段（已含详细失败信息）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import json
import time
import csv
import re
from datetime import datetime
from collections import Counter


def get_ng_scripts_from_itc(task_id):
    """从ITC API获取指定任务的NG/ERROR脚本列表"""
    from itcApi import itcTaskOperation
    api = itcTaskOperation()
    
    print('从ITC拉取 task %s 的脚本列表...' % task_id)
    scripts = api.get_task_scripts(task_id)
    ng_scripts = [s for s in scripts if s.get('resultTypeName') in ['NG', 'ERROR']]
    print('总脚本: %d, NG/ERROR: %d' % (len(scripts), len(ng_scripts)))
    return ng_scripts


def get_pytestlog_metadata(log_file_url):
    """从pytestlog.json URL获取元数据"""
    if not log_file_url:
        return {}
    url = log_file_url
    if not url.startswith('http'):
        url = 'http://' + url
    url = url.replace(' ', '%20')
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            return json.loads(r.text)
    except:
        pass
    return {}


def get_script_source(svn_path):
    """从SVN读取脚本源码（带fallback：失败返回None不阻塞）"""
    if not svn_path:
        return None
    try:
        from ai_analysis_service_minimax import AIAnalysisServiceMiniMax
        # 复用服务的svn读源码逻辑
        service = AIAnalysisServiceMiniMax()
        content = service.read_script_content(script_path=svn_path)
        if content and len(content) > 10:
            return content
    except Exception as e:
        # 不打印失败 - 大部分脚本源码路径有问题
        pass
    return None


def strip_html(text):
    """去掉HTML标签"""
    if not text:
        return ''
    # 去掉<span style="color: red">...</span>
    text = re.sub(r'<[^>]+>', '', text)
    # 去掉多余空白
    text = re.sub(r'\s+', ' ', text).strip()
    return text



def call_minimax_ai(script_name, ng_reason, feature_name, case_index, module, level,
                    pytestlog_meta=None, script_content=None, max_retries=2):
    """调用MiniMax AI分析单个脚本
    - skills 由 service 内部自动加载
    - error_message 用清洗后的 ngReason
    - log_content 用 ngReason + pytestlog 元数据
    - script_content 用 SVN 读出来的源码（可能为 None）
    """
    from ai_analysis_service_minimax import AIAnalysisServiceMiniMax
    
    api_key = "sk-cp-vF8UvWBhoaFvs1dUdBAMGqzyinzAih1JY64ve5lboBzPFnLIuVGlcRfa7tJWV2eLVlH1xyXJoEU9GwwPMBQs8hAGBpHjg-FsW9IskaW7DaGRDehrmFrtZ3Y"
    service = AIAnalysisServiceMiniMax(api_key=api_key)
    
    # 清洗ngReason作为error_message
    clean_reason = strip_html(ng_reason)
    error_message = clean_reason[:2000] if clean_reason else ng_reason[:2000]
    
    # log_content = ngReason原文 + pytestlog 元数据
    log_content = ng_reason if ng_reason else None
    if pytestlog_meta and isinstance(pytestlog_meta, dict):
        meta_str = '\n'.join('%s: %s' % (k, str(v)[:200]) for k, v in pytestlog_meta.items()
                            if k not in ['Topo_map_result', 'Device_version', 'TestClass', 'Description'])
        log_content = (ng_reason + '\n\n=== 用例元数据 ===\n' + meta_str) if ng_reason else meta_str
    
    # 限制长度（避免超 32K 上下文）
    if log_content and len(log_content) > 30000:
        log_content = log_content[:20000] + '\n...[截断]...\n' + log_content[-10000:]
    
    try:
        result = service.analyze_failure(
            script_name=script_name,
            error_message=error_message,
            log_content=log_content,
            script_content=script_content
        )
        if result and result.get('success'):
            return result
    except Exception as e:
        print('  MiniMax异常: %s' % e)
    
    return None


def analyze_task(task_id='273697', max_count=None, delay=1.0):
    """批量分析任务的所有NG/ERROR脚本"""
    print('=' * 70)
    print('Task %s 批量AI分析' % task_id)
    print('开始时间: %s' % datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print('=' * 70)
    
    # 1. 获取NG脚本
    ng_scripts = get_ng_scripts_from_itc(task_id)
    if not ng_scripts:
        print('没有NG/ERROR脚本')
        return []
    
    if max_count:
        ng_scripts = ng_scripts[:max_count]
    
    print('准备分析 %d 个脚本' % len(ng_scripts))
    print()
    
    # 2. 逐个分析
    results = []
    for i, s in enumerate(ng_scripts, 1):
        script_name = s.get('scriptName', 'unknown')
        ng_reason = s.get('ngReason', '')
        feature_name = s.get('featureName', '')
        log_file = s.get('logFile', '')
        itc_script_id = s.get('id', '')
        svn_path = s.get('taskScriptDetail', {}).get('path', '')
        
        print('[%d/%d] %s' % (i, len(ng_scripts), script_name))
        
        # 获取pytestlog元数据
        metadata = {}
        if log_file:
            metadata = get_pytestlog_metadata(log_file)
        
        # 尝试获取源码（失败静默跳过）
        source = get_script_source(svn_path)
        if source:
            print('  源码: %d 字符' % len(source))
        else:
            print('  源码: 跳过（路径不可用）')
        
        case_index = metadata.get('caseIndex', '')
        module = metadata.get('Module', '')
        level = metadata.get('Level', '')
        
        # AI分析（带 skills + log + 源码）
        ai_result = call_minimax_ai(
            script_name, ng_reason, feature_name, case_index, module, level,
            pytestlog_meta=metadata, script_content=source
        )
        
        if ai_result and ai_result.get('success'):
            reason = ai_result.get('reason', '')
            category = ai_result.get('category', 'unknown')
            suggestion = ai_result.get('suggestion', '')
            confidence = ai_result.get('confidence', 0)
            print('  -> [%s] %s | %.1f' % (category, reason[:60] if reason else '无', confidence))
        else:
            reason = 'AI分析失败'
            category = 'unknown'
            suggestion = ''
            confidence = 0
            print('  -> [失败] AI分析无法完成')
        
        results.append({
            'script_name': script_name,
            'feature_name': feature_name,
            'case_index': case_index,
            'module': module,
            'ng_reason': strip_html(ng_reason)[:500],
            'has_source': 'yes' if source else 'no',
            'ai_reason': reason,
            'ai_suggestion': suggestion,
            'category': category,
            'confidence': confidence,
        })
        
        if i < len(ng_scripts):
            time.sleep(delay)
    
    print()
    print('=' * 70)
    print('分析完成！成功: %d/%d' % (
        sum(1 for r in results if r['ai_reason'] != 'AI分析失败'),
        len(results)
    ))
    
    # 3. 保存结果
    if results:
        save_results(results, task_id)
    
    return results


def save_results(results, task_id):
    """保存结果到CSV"""
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'captures')
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, 'ai_analysis_task%s_%s.csv' % (
        task_id,
        datetime.now().strftime('%Y%m%d_%H%M%S')
    ))
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'script_name', 'feature_name', 'case_index', 'module',
            'ng_reason', 'has_source', 'ai_reason', 'ai_suggestion', 'category', 'confidence'
        ])
        writer.writeheader()
        writer.writerows(results)
    
    print('结果已保存: %s' % output_file)
    
    # 分类统计
    cats = Counter(r['category'] for r in results if r['ai_reason'] != 'AI分析失败')
    print()
    print('失败分类统计:')
    for cat, cnt in cats.most_common():
        print('  %s: %d' % (cat, cnt))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--task-id', default='273697')
    parser.add_argument('--max', type=int, default=None)
    parser.add_argument('--delay', type=float, default=1.0)
    args = parser.parse_args()
    
    analyze_task(task_id=args.task_id, max_count=args.max, delay=args.delay)
