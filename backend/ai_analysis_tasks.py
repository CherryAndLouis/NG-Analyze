"""
AI分析定时任务模块

功能：
1. 定时任务执行AI分析
2. 从本地日志文件读取日志内容
3. 规则分析 + AI分析（MiniMax）
4. 保存结果到 ai_analysis_results 表

定时任务配置：
- 触发时间：每天 8:00
- 批次大小：每次最多400个脚本
- 循环执行直到所有NG脚本分析完成
"""

import os
import logging
from datetime import datetime
from sqlalchemy import desc
from typing import Optional, Dict, List

from models import db, TestScript, NGAnalysis, AIAnalysisResult, ScriptExecution
from task_management_api import get_log_content_for_ai
from integrated_ai_analysis import integrated_analysis

# 配置日志 - 使用统一日志模块
from log_config import setup_ai_analysis_logger
logger = setup_ai_analysis_logger()


def get_log_file_path(script_name: str, version: str = 'V9') -> Optional[str]:
    """
    获取脚本对应的日志文件路径

    Args:
        script_name: 脚本名称
        version: 版本号

    Returns:
        日志文件完整路径，不存在返回 None
    """
    # 项目根目录/log/{version}/
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    log_dir = os.path.join(project_root, 'log', version)

    # 安全化文件名
    safe_name = script_name.replace('/', '_').replace('\\', '_').replace(':', '_')
    safe_name = safe_name.replace('*', '_').replace('?', '_').replace('"', '_')
    safe_name = safe_name.replace('<', '_').replace('>', '_').replace('|', '_')

    # 尝试精确匹配
    log_file = os.path.join(log_dir, f"{safe_name}.log")
    if os.path.exists(log_file):
        return log_file

    # 模糊匹配
    base_name = os.path.splitext(safe_name)[0]
    try:
        if os.path.exists(log_dir):
            for f in os.listdir(log_dir):
                if f.startswith(base_name) and f.endswith('.log'):
                    return os.path.join(log_dir, f)
    except Exception as e:
        logger.warning(f"模糊匹配日志文件失败: {e}")

    return None


def is_tcl_script(script_name: str) -> bool:
    """判断是否为 TCL 脚本"""
    return script_name.lower().endswith('.tcl')


def get_pending_scripts(version: str = 'V9', limit: int = 400) -> List[TestScript]:
    """
    获取待分析的NG脚本列表

    从 test_scripts 表查询 status IN ('NG', 'ERROR') 的脚本，
    排除已经在 ng_analyses 表中有 assignee 的脚本

    Args:
        version: 版本号
        limit: 返回数量限制

    Returns:
        TestScript 对象列表
    """
    from sqlalchemy import text

    # 获取NG脚本ID
    ng_sql = text("""
        SELECT ts.id as script_id
        FROM test_scripts ts
        WHERE ts.version = :version
            AND ts.svn_status = 'active'
            AND ts.status IN ('NG', 'ERROR')
    """)

    result = db.session.execute(ng_sql, {'version': version})
    ng_script_ids = [row[0] for row in result]

    if not ng_script_ids:
        return []

    # 排除已分析的（有 assignee 的）
    analyzed_sql = text("""
        SELECT DISTINCT script_id FROM ng_analyses
        WHERE script_id IN :ids AND assignee IS NOT NULL AND assignee != ''
    """)
    ids_tuple = tuple(ng_script_ids) if len(ng_script_ids) > 1 else (ng_script_ids[0],)
    analyzed_result = db.session.execute(analyzed_sql, {'ids': ids_tuple})
    analyzed_ids = {row[0] for row in analyzed_result}

    # 排除今天已分析过的脚本（根据 analyzed_at 判断）
    from datetime import datetime
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_analyzed_sql = text("""
        SELECT DISTINCT script_id FROM ai_analysis_results
        WHERE script_id IN :ids 
            AND status = 'completed'
            AND analyzed_at >= :today_start
    """)
    today_result = db.session.execute(today_analyzed_sql, {'ids': ids_tuple, 'today_start': today_start})
    today_analyzed_ids = {row[0] for row in today_result}

    pending_ids = [sid for sid in ng_script_ids if sid not in analyzed_ids and sid not in today_analyzed_ids]

    if not pending_ids:
        return []

    # 返回待分析脚本
    return TestScript.query.filter(
        TestScript.id.in_(pending_ids[:limit])
    ).all()


def get_all_ng_scripts_for_reanalysis(version: str = 'V9', limit: int = 400) -> List[TestScript]:
    """
    获取所有NG脚本（用于重新AI分析，已分析的也会包含）

    与 get_pending_scripts 的区别：不排除 ng_analyses 有 assignee 的脚本
    只排除今天已经 AI 分析过的脚本（防止重复调用 API）

    Args:
        version: 版本号
        limit: 返回数量限制

    Returns:
        TestScript 对象列表
    """
    from sqlalchemy import text

    # 获取NG脚本ID
    ng_sql = text("""
        SELECT ts.id as script_id
        FROM test_scripts ts
        WHERE ts.version = :version
            AND ts.svn_status = 'active'
            AND ts.status IN ('NG', 'ERROR')
    """)

    result = db.session.execute(ng_sql, {'version': version})
    ng_script_ids = [row[0] for row in result]

    if not ng_script_ids:
        return []

    # 不排除 ng_analyses 有 assignee 的脚本（与 get_pending_scripts 的区别）

    # 只排除今天已分析过的脚本
    from datetime import datetime
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    ids_tuple = tuple(ng_script_ids) if len(ng_script_ids) > 1 else (ng_script_ids[0],)
    today_analyzed_sql = text("""
        SELECT DISTINCT script_id FROM ai_analysis_results
        WHERE script_id IN :ids
            AND status = 'completed'
            AND analyzed_at >= :today_start
    """)
    today_result = db.session.execute(today_analyzed_sql, {'ids': ids_tuple, 'today_start': today_start})
    today_analyzed_ids = {row[0] for row in today_result}

    pending_ids = [sid for sid in ng_script_ids if sid not in today_analyzed_ids]

    if not pending_ids:
        return []

    return TestScript.query.filter(
        TestScript.id.in_(pending_ids[:limit])
    ).all()


def analyze_script(script: TestScript, version: str = 'V9') -> Optional[Dict]:
    """
    对单个脚本进行AI分析（从ITC API获取日志，不再依赖本地文件）

    分析流程：
    1. 查最近失败执行记录，从ITC API获取日志
    2. 规则分析
    3. 置信度 >= 0.9 → 保存规则结果
    4. 其他情况 → 调用 MiniMax AI 分析

    Args:
        script: TestScript 对象
        version: 版本号

    Returns:
        分析结果字典，失败返回 None
    """
    from smart_batch_analyzer import analyze_log_content
    from sqlalchemy import desc

    script_name = script.script_name

    # 1. 获取最近失败执行记录
    recent_execution = ScriptExecution.query.filter(
        ScriptExecution.script_id == script.id,
        ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
    ).order_by(desc(ScriptExecution.executed_at)).first()

    if not recent_execution:
        logger.info(f"没有失败执行记录，跳过: {script_name}")
        return None

    # 2. 从ITC API获取日志（不再依赖本地文件）
    logger.info(f"从ITC API获取日志: {script_name}")
    log_content = get_log_content_for_ai(recent_execution)
    if not log_content:
        logger.warning(f"日志内容为空，使用error_message: {script_name}")
        log_content = script.error_message or ''

    # 3. 规则分析
    try:
        rule_result = analyze_log_content(log_content, script_name)
    except Exception as e:
        logger.error(f"规则分析失败: {script_name}, 错误: {e}")
        rule_result = None

    # 4. 判断是否需要AI分析
    if rule_result and rule_result.get('confidence', 0) >= 0.9:
        # 置信度足够，保存规则结果
        result_data = {
            'category': rule_result.get('main_category') or rule_result.get('category') or '未知',
            'reason': rule_result.get('reason', ''),
            'suggestion': rule_result.get('suggestion', ''),
            'confidence': rule_result.get('confidence', 0.9),
            'source': 'rule'
        }
    else:
        # 置信度不足，调用MiniMax AI分析
        logger.info(f"置信度不足，调用MiniMax AI分析: {script_name}")
        script_content = None
        if script.script_path and os.path.exists(script.script_path):
            try:
                with open(script.script_path, 'r', encoding='utf-8', errors='ignore') as f:
                    script_content = f.read()
                logger.info(f"读取脚本内容: {script_name}, 长度: {len(script_content) if script_content else 0}")
            except Exception as e:
                logger.warning(f"读取脚本失败: {script_name}, 错误: {e}")
        result_data = call_minimax_ai(script_name, log_content, rule_result, script_content)

    if not result_data:
        return None

    # 5. 保存到 ai_analysis_results 表
    save_ai_analysis_result(script.id, result_data)

    # 6. 输出调试信息：分析完成
    print(f"[AI分析完成] 脚本: {script_name}")
    print(f"  ├─ 分类: {result_data.get('category', '未知')}")
    print(f"  ├─ 原因: {result_data.get('reason', '')[:80]}{'...' if len(result_data.get('reason', '')) > 80 else ''}")
    print(f"  ├─ 置信度: {result_data.get('confidence', 0):.2f}")
    print(f"  └─ 来源: {result_data.get('source', 'unknown')}")

    return result_data


def call_minimax_ai(script_name: str, log_content: str,
                    rule_result: Optional[Dict] = None, script_content: str = None) -> Optional[Dict]:
    """
    调用 MiniMax AI 进行分析

    Args:
        script_name: 脚本名称
        log_content: 日志内容
        rule_result: 规则分析结果（包含 error_message 等）

    Returns:
        AI分析结果字典
    """
    from ai_analysis_service_minimax import AIAnalysisServiceMiniMax

    # 获取错误信息
    error_message = ''
    if rule_result:
        error_message = rule_result.get('error_message', '')

    try:
        # 创建AI服务实例
        ai_service = AIAnalysisServiceMiniMax(use_training=True)

        # 调用AI分析
        ai_result = ai_service.analyze_failure(
            script_name=script_name,
            error_message=error_message,
            log_content=log_content,
            script_content=script_content
        )

        if ai_result and ai_result.get('success'):
            return {
                'category': ai_result.get('category', '未知'),
                'reason': ai_result.get('reason', ''),
                'suggestion': ai_result.get('suggestion', ''),
                'confidence': ai_result.get('confidence', 0.5),
                'source': 'ai'
            }
        else:
            logger.warning(f"AI分析返回失败: {script_name}")
            return None

    except Exception as e:
        logger.error(f"AI分析异常: {script_name}, 错误: {e}")
        return None


def save_ai_analysis_result(script_id: int, result_data: Dict):
    """
    保存或更新 AI 分析结果到 ai_analysis_results 表

    同时同步更新 test_scripts 表的 failure_category 和 error_message 字段，
    确保前端页面能正确显示AI分析结果

    Args:
        script_id: 脚本ID
        result_data: 分析结果数据
    """
    existing = AIAnalysisResult.query.filter_by(script_id=script_id).first()

    if existing:
        # 更新现有记录
        existing.category = result_data.get('category', '')
        existing.reason = result_data.get('reason', '')
        existing.suggestion = result_data.get('suggestion', '')
        existing.confidence = result_data.get('confidence', 0)
        existing.status = 'completed'
        existing.analyzed_at = datetime.now()
    else:
        # 创建新记录
        new_result = AIAnalysisResult(
            script_id=script_id,
            category=result_data.get('category', ''),
            reason=result_data.get('reason', ''),
            suggestion=result_data.get('suggestion', ''),
            confidence=result_data.get('confidence', 0),
            status='completed',
            created_at=datetime.now(),
            analyzed_at=datetime.now()
        )
        db.session.add(new_result)

    db.session.commit()
    logger.info(f"保存AI分析结果成功: script_id={script_id}, category={result_data.get('category')}")


def run_ai_analysis_batch(version: str = 'V9', batch_size: int = 400) -> Dict:
    """
    执行一批AI分析任务

    Args:
        version: 版本号
        batch_size: 每批处理数量

    Returns:
        执行统计信息
    """
    stats = {
        'total': 0,
        'success': 0,
        'skipped': 0,
        'failed': 0
    }

    logger.info(f"开始AI分析批次任务: version={version}, batch_size={batch_size}")

    # 获取待分析脚本（多获取一些，避免TCL跳过后不够）
    scripts = get_pending_scripts(version, batch_size * 3)
    stats['total'] = len(scripts)

    for i, script in enumerate(scripts, 1):
        # 达到指定成功数量时停止
        if stats['success'] >= batch_size:
            print(f"\n[AI分析完成] 已达到指定的 {batch_size} 个成功分析，停止批次")
            break
        
        try:
            print(f"\n[AI分析进度] {i}/{len(scripts)} - 正在分析: {script.script_name}")
            result = analyze_script(script, version)
            if result:
                stats['success'] += 1
                print(f"[Flaky AI分析完成] {script.script_name}: {result.get('category')} - {result.get('reason')}")
            else:
                stats['skipped'] += 1
        except Exception as e:
            logger.error(f"分析脚本失败: {script.script_name}, 错误: {e}")
            print(f"[AI分析错误] 脚本: {script.script_name}, 错误: {e}")
            stats['failed'] += 1

    logger.info(f"AI分析批次完成: {stats}")
    return stats


def schedule_ai_analysis_task(app, version: str = 'V9', batch_size: int = 400):
    """
    创建定时任务调度的装饰器函数

    使用方式（在 app.py 中）：
    scheduler.add_job(
        func=schedule_ai_analysis_task,
        trigger='cron',
        hour=8,
        minute=0,
        id='ai_analysis_daily',
        args=[app, version, batch_size],
        replace_existing=True
    )

    注意：这个函数需要配合 Flask-APScheduler 使用
    """
    with app.app_context():
        run_ai_analysis_batch(version, batch_size)


def get_flaky_pending_scripts(version: str = 'V9', limit: int = 20) -> List:
    """
    获取待分析的Flaky NG脚本列表
    
    排除条件：
    - 已在 ai_analysis_results 表中有记录的脚本（今天已分析的）
    
    Args:
        version: 版本号
        limit: 返回数量限制
    
    Returns:
        TestScript 对象列表
    """
    from datetime import datetime, timedelta
    
    # 获取3天内已分析的脚本ID
    three_days_ago = datetime.now() - timedelta(days=3)
    analyzed_recently = db.session.query(AIAnalysisResult.script_id).filter(
        AIAnalysisResult.status == 'completed',
        AIAnalysisResult.analyzed_at >= three_days_ago
    ).distinct().all()
    analyzed_ids = {r[0] for r in analyzed_recently}
    
    # 查询待分析脚本，排除3天内已分析的
    query = TestScript.query.filter(
        TestScript.version == version,
        TestScript.svn_status == 'active',
        TestScript.status.in_(['NG', 'ERROR']),
        TestScript.is_flaky == 1
    )
    
    if analyzed_ids:
        query = query.filter(~TestScript.id.in_(analyzed_ids))
    
    return query.limit(limit).all()


def run_flaky_ai_analysis_batch(batch_size: int = 20) -> Dict:
    """
    执行一批Flaky脚本AI分析任务
    
    Args:
        batch_size: 每批处理数量
    
    Returns:
        执行统计信息
    """
    stats = {
        'total': 0,
        'success': 0,
        'skipped': 0,
        'failed': 0
    }
    
    logger.info(f"开始Flaky AI分析批次任务: batch_size={batch_size}")
    
    # 获取待分析Flaky脚本
    scripts = get_flaky_pending_scripts(batch_size)
    stats['total'] = len(scripts)
    
    if not scripts:
        logger.info("没有需要分析的Flaky脚本")
        return stats
    
    for i, script in enumerate(scripts, 1):
        try:
            print(f"\n[Flaky AI分析进度] {i}/{len(scripts)} - 正在分析: {script.script_name}")
            
            # 获取最新执行记录
            recent_execution = ScriptExecution.query.filter(
                ScriptExecution.script_id == script.id,
                ScriptExecution.status.in_(['NG', 'ERROR', 'fail'])
            ).order_by(desc(ScriptExecution.executed_at)).first()
            
            # 获取日志内容
            log_content = None
            if recent_execution:
                log_content = get_log_content_for_ai(recent_execution)
            
            # 调用AI分析
            result = integrated_analysis.analyze_failure(
                script_name=script.script_name,
                error_message=script.error_message,
                log_content=log_content,
                script_content=None,
                script_id=script.id,
                execution_id=recent_execution.id if recent_execution else None
            )
            
            if result:
                stats['success'] += 1
                print(f"[Flaky AI分析完成] {script.script_name}: {result.get('category')} - {result.get('reason')}")
            else:
                stats['skipped'] += 1
                
        except Exception as e:
            logger.error(f"分析Flaky脚本失败: {script.script_name}, 错误: {e}")
            print(f"[Flaky AI分析错误] 脚本: {script.script_name}, 错误: {e}")
            stats['failed'] += 1
    
    logger.info(f"Flaky AI分析批次完成: {stats}")
    return stats


def schedule_flaky_ai_analysis_task(app, batch_size: int = 20):
    """
    Flaky脚本AI分析定时任务
    
    使用方式（在 app.py 中）：
    scheduler.add_job(
        func=schedule_flaky_ai_analysis_task,
        trigger='cron',
        hour=8, minute=0,
        args=[app, batch_size],
        replace_existing=True
    )
    """
    with app.app_context():
        run_flaky_ai_analysis_batch(batch_size)


def run_ai_reanalysis_batch(version: str = 'V9', batch_size: int = 400) -> Dict:
    """
    执行一批AI重新分析任务（包含已分析的脚本）

    与 run_ai_analysis_batch 的区别：不排除 ng_analyses 有 assignee 的脚本

    Args:
        version: 版本号
        batch_size: 每批处理数量

    Returns:
        执行统计信息
    """
    stats = {
        'total': 0,
        'success': 0,
        'skipped': 0,
        'failed': 0
    }

    logger.info(f"开始AI重新分析批次任务: version={version}, batch_size={batch_size}")

    scripts = get_all_ng_scripts_for_reanalysis(version, batch_size * 3)
    stats['total'] = len(scripts)

    for i, script in enumerate(scripts, 1):
        if stats['success'] >= batch_size:
            print(f"\n[AI重新分析完成] 已达到指定的 {batch_size} 个成功分析，停止批次")
            break

        try:
            print(f"\n[AI重新分析进度] {i}/{len(scripts)} - 正在分析: {script.script_name}")
            result = analyze_script(script, version)
            if result:
                stats['success'] += 1
                print(f"[AI重新分析完成] {script.script_name}: {result.get('category')} - {result.get('reason')}")
            else:
                stats['skipped'] += 1
        except Exception as e:
            logger.error(f"重新分析脚本失败: {script.script_name}, 错误: {e}")
            print(f"[AI重新分析错误] 脚本: {script.script_name}, 错误: {e}")
            stats['failed'] += 1

    logger.info(f"AI重新分析批次完成: {stats}")
    return stats


def schedule_ai_reanalysis_task(app, version: str = 'V9', batch_size: int = 400):
    """
    AI重新分析定时任务（包含已分析的脚本）

    使用方式（在 app.py 中）：
    scheduler.add_job(
        func=schedule_ai_reanalysis_task,
        trigger='cron',
        hour=9, minute=0,
        args=[app, version, batch_size],
        replace_existing=True
    )
    """
    with app.app_context():
        run_ai_reanalysis_batch(version, batch_size)
