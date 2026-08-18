"""
统计缓存服务

定时预计算看板和NG分析统计数据，存储到缓存表
解决窗口函数全表扫描导致的性能问题

执行方式:
1. 手动执行: python stats_cache_service.py
2. 定时任务: 在scheduler.py中调用 update_all_stats_cache()
"""

import json
import logging
from datetime import datetime
from sqlalchemy import text

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def update_dashboard_stats_cache(version='V9'):
    """更新看板统计数据缓存"""
    from app import app
    from models import db, DashboardStatsCache
    
    with app.app_context():
        logger.info(f"开始更新看板统计数据缓存 [{version}]")
        start_time = datetime.now()
        
        try:
            # 1. 脚本状态统计
            script_sql = text("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as passed,
                    SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as failed
                FROM test_scripts
                WHERE version = :version AND svn_status != 'deleted'
            """)
            script_result = db.session.execute(script_sql, {'version': version}).first()
            
            total_scripts = int(script_result.total or 0)
            passed_scripts = int(script_result.passed or 0)
            failed_scripts = int(script_result.failed or 0)
            pass_rate = (passed_scripts / total_scripts * 100) if total_scripts > 0 else 0
            
            # 2. 测试点覆盖统计
            point_sql = text("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN is_automated = 1 THEN 1 ELSE 0 END) as automated
                FROM test_points WHERE version = :version
            """)
            point_result = db.session.execute(point_sql, {'version': version}).first()
            
            total_points = int(point_result.total or 0)
            automated_points = int(point_result.automated or 0)
            automation_rate = (automated_points / total_points * 100) if total_points > 0 else 0
            
            # 3. NG总数
            total_ng = db.session.execute(text("""
                SELECT COUNT(*) FROM test_scripts 
                WHERE version = :version AND svn_status = 'active' AND status IN ('NG', 'ERROR')
            """), {'version': version}).scalar() or 0
            
            # 4. 已分析数（排除OK状态脚本，与列表显示一致）
            analyzed_count = db.session.execute(text("""
                SELECT COUNT(*) FROM ng_analyses na
                JOIN test_scripts ts ON na.script_id = ts.id
                WHERE ts.version = :version AND ts.svn_status = 'active'
                    AND na.assignee IS NOT NULL AND na.assignee != ''
                    AND NOT EXISTS (SELECT 1 FROM ng_fixed WHERE ng_analysis_id = na.id)
                    AND ts.status != 'OK'
            """), {'version': version}).scalar() or 0
            
            # 5. 已分析数（ng_analyses中有assignee且无ng_fixed记录，使用script_id关联）
            # 排除所有有ng_fixed记录的脚本（无论ng_analysis_id是否为NULL），且排除OK状态脚本
            analyzed_in_ng = db.session.execute(text("""
                SELECT COUNT(*) FROM ng_analyses na
                JOIN test_scripts ts ON na.script_id = ts.id
                WHERE ts.version = :version AND ts.svn_status = 'active'
                    AND na.assignee IS NOT NULL AND na.assignee != ''
                    AND NOT EXISTS (SELECT 1 FROM ng_fixed WHERE script_id = ts.id)
                    AND ts.status != 'OK'
            """), {'version': version}).scalar() or 0
            
            # 6. 已修复数（每个脚本取最新ng_fixed记录，使用页面API判定逻辑）
            # 使用test_scripts.status代替script_executions最新执行状态（性能优化）
            fixed_count = db.session.execute(text("""
                SELECT COUNT(*) FROM (
                    SELECT nf.id, nf.script_id, nf.gerrit_status, nf.fix_type, nf.bug_ticket, ts.status as script_status,
                           CASE 
                               WHEN nf.gerrit_status IN ('merged', 'MERGED') THEN 'fixed'
                               WHEN nf.gerrit_status = 'approved' AND ts.status = 'OK' THEN 'fixed'
                               WHEN (nf.fix_type = 'env_fix' OR nf.fix_type = '环境问题' OR nf.fix_type = '环境') AND ts.status = 'OK' THEN 'fixed'
                               WHEN nf.fix_type = 'bug_fix' AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND ts.status = 'OK' THEN 'fixed'
                               WHEN nf.fix_type = 'version_bug' AND ts.status = 'OK' THEN 'fixed'
                               ELSE 'fixing'
                           END as status_class,
                           ROW_NUMBER() OVER (PARTITION BY nf.script_id ORDER BY nf.fixed_at DESC) as script_rn
                    FROM ng_fixed nf
                    JOIN test_scripts ts ON nf.script_id = ts.id
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                ) t WHERE status_class = 'fixed' AND script_rn = 1
            """), {'version': version}).scalar() or 0
            
            # 7. 修复中数（每个脚本取最新ng_fixed记录，判定为fixing的）
            fixing_count = db.session.execute(text("""
                SELECT COUNT(*) FROM (
                    SELECT nf.id, nf.script_id, nf.gerrit_status, nf.fix_type, nf.bug_ticket, ts.status as script_status,
                           CASE 
                               WHEN nf.gerrit_status IN ('merged', 'MERGED') THEN 'fixed'
                               WHEN nf.gerrit_status = 'approved' AND ts.status = 'OK' THEN 'fixed'
                               WHEN (nf.fix_type = 'env_fix' OR nf.fix_type = '环境问题' OR nf.fix_type = '环境') AND ts.status = 'OK' THEN 'fixed'
                               WHEN nf.fix_type = 'bug_fix' AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND ts.status = 'OK' THEN 'fixed'
                               WHEN nf.fix_type = 'version_bug' AND ts.status = 'OK' THEN 'fixed'
                               ELSE 'fixing'
                           END as status_class,
                           ROW_NUMBER() OVER (PARTITION BY nf.script_id ORDER BY nf.fixed_at DESC) as script_rn
                    FROM ng_fixed nf
                    JOIN test_scripts ts ON nf.script_id = ts.id
                    WHERE ts.version = :version AND ts.svn_status = 'active'
                ) t WHERE status_class = 'fixing' AND script_rn = 1
            """), {'version': version}).scalar() or 0
            
            # 8. 高优数（从预计算表获取）
            high_priority_count = db.session.execute(text("""
                SELECT COUNT(*) FROM script_stability_summary sss
                JOIN test_scripts ts ON sss.script_id = ts.id
                WHERE ts.version = :version AND ts.svn_status = 'active'
                    AND sss.is_high_priority = 1
                    AND NOT EXISTS (SELECT 1 FROM ng_analyses WHERE script_id = ts.id AND assignee IS NOT NULL AND assignee != '')
                    AND NOT EXISTS (SELECT 1 FROM ng_fixed WHERE script_id = ts.id)
            """), {'version': version}).scalar() or 0
            
            # 9. 稳定/频繁失败（从预计算表获取）
            stable_count = db.session.execute(text("""
                SELECT COUNT(*) FROM script_stability_summary sss
                JOIN test_scripts ts ON sss.script_id = ts.id
                WHERE ts.version = :version AND ts.svn_status = 'active' AND sss.is_stable = 1
            """), {'version': version}).scalar() or 0
            
            frequent_fail_count = db.session.execute(text("""
                SELECT COUNT(*) FROM script_stability_summary sss
                JOIN test_scripts ts ON sss.script_id = ts.id
                WHERE ts.version = :version AND ts.svn_status = 'active' AND sss.is_frequent_fail = 1
            """), {'version': version}).scalar() or 0
            
            # 10. AI分析覆盖
            ai_analyzed_count = db.session.execute(text("""
                SELECT COUNT(DISTINCT ar.script_id) FROM ai_analysis_results ar
                JOIN test_scripts ts ON ar.script_id = ts.id
                WHERE ts.version = :version AND ar.status = 'completed'
                    AND ts.svn_status = 'active' AND ts.status IN ('NG', 'ERROR')
            """), {'version': version}).scalar() or 0
            ai_coverage_rate = (ai_analyzed_count / total_ng * 100) if total_ng > 0 else 0
            
            # 11. 未指派数
            unassigned_count = db.session.execute(text("""
                SELECT COUNT(*) FROM test_scripts ts
                WHERE ts.version = :version AND ts.svn_status = 'active' AND ts.status IN ('NG', 'ERROR')
                    AND NOT EXISTS (SELECT 1 FROM script_assignments WHERE script_id = ts.id)
            """), {'version': version}).scalar() or 0
            
            # 12. 待分析数（当前NG脚本中无assignee的）
            pending_ng = db.session.execute(text("""
                SELECT COUNT(*) FROM test_scripts ts
                WHERE ts.version = :version AND ts.svn_status = 'active' AND ts.status IN ('NG', 'ERROR')
                    AND NOT EXISTS (SELECT 1 FROM ng_analyses WHERE script_id = ts.id AND assignee IS NOT NULL AND assignee != '')
            """), {'version': version}).scalar() or 0
            
            # 更新缓存
            cache = DashboardStatsCache.query.filter_by(version=version).first()
            if not cache:
                cache = DashboardStatsCache(version=version)
                db.session.add(cache)
            
            cache.total_scripts = total_scripts
            cache.passed_scripts = passed_scripts
            cache.failed_scripts = failed_scripts
            cache.pass_rate = round(pass_rate, 2)
            cache.total_points = total_points
            cache.automated_points = automated_points
            cache.automation_rate = round(automation_rate, 2)
            cache.stable_count = stable_count
            cache.frequent_fail_count = frequent_fail_count
            cache.ai_coverage_rate = round(ai_coverage_rate, 2)
            cache.unassigned_count = unassigned_count
            cache.total_ng = int(total_ng)
            cache.analyzed_ng = int(analyzed_count)
            cache.pending_ng = int(pending_ng)
            cache.fixed_count = int(fixed_count)
            cache.fixing_count = int(fixing_count)
            cache.high_priority_count = int(high_priority_count)
            cache.computed_at = datetime.now()
            
            db.session.commit()
            
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"看板缓存更新完成 [{version}]，耗时 {elapsed:.2f} 秒")
            return {'version': version, 'elapsed': elapsed, 'success': True}
            
        except Exception as e:
            logger.error(f"更新看板缓存失败: {e}")
            db.session.rollback()
            return {'version': version, 'success': False, 'error': str(e)}


def update_script_stability_summary(version='V9'):
    """更新脚本稳定性汇总表
    
    预计算每个脚本的稳定性标记，避免实时计算窗口函数
    """
    from app import app
    from models import db, TestScript, ScriptStabilitySummary
    
    with app.app_context():
        logger.info(f"开始更新脚本稳定性汇总 [{version}]")
        start_time = datetime.now()
        
        try:
            # 获取所有active脚本
            scripts = TestScript.query.filter_by(version=version, svn_status='active').all()
            script_ids = [s.id for s in scripts]
            
            if not script_ids:
                logger.info(f"没有需要处理的脚本 [{version}]")
                return {'version': version, 'success': True, 'processed': 0}
            
            logger.info(f"共有 {len(script_ids)} 个脚本需要处理")
            
            # 1. 批量获取最近10次有效执行记录（用于高优判定）
            # NOT TEST 和 NOT SUPPORT 不算次数
            recent_10_sql = text("""
                SELECT script_id, status, rn
                FROM (
                    SELECT 
                        se.script_id,
                        se.status,
                        ROW_NUMBER() OVER (PARTITION BY se.script_id ORDER BY se.executed_at DESC) as rn
                    FROM script_executions se
                    WHERE se.script_id IN :ids
                      AND se.status IS NOT NULL
                      AND se.status != 'NOT TEST'
                      AND se.status != 'NOT SUPPORT'
                ) sub
                WHERE rn <= 10
                ORDER BY script_id, rn
            """)
            
            # 分批处理，避免参数过多
            batch_size = 500
            all_executions = {}
            
            for i in range(0, len(script_ids), batch_size):
                batch_ids = script_ids[i:i+batch_size]
                result = db.session.execute(recent_10_sql, {'ids': tuple(batch_ids)})
                
                for row in result:
                    if row.script_id not in all_executions:
                        all_executions[row.script_id] = []
                    all_executions[row.script_id].append({'status': row.status, 'rn': row.rn})
            
            # 2. 批量获取总体统计
            stats_sql = text("""
                SELECT script_id, 
                       COUNT(*) as total_count,
                       SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as fail_count
                FROM script_executions
                WHERE script_id IN :ids
                GROUP BY script_id
            """)
            
            all_stats = {}
            for i in range(0, len(script_ids), batch_size):
                batch_ids = script_ids[i:i+batch_size]
                result = db.session.execute(stats_sql, {'ids': tuple(batch_ids)})
                for row in result:
                    all_stats[row.script_id] = {'total': row.total_count, 'fail': row.fail_count}
            
            # 3. 更新每个脚本的稳定性汇总
            processed = 0
            for script in scripts:
                executions = all_executions.get(script.id, [])
                stats = all_stats.get(script.id, {'total': 0, 'fail': 0})
                
                # 计算最近5次状态
                recent_5_statuses = [e['status'] for e in executions if e['rn'] <= 5]
                recent_5_ok_count = sum(1 for s in recent_5_statuses if s in ('OK', 'pass'))
                recent_5_fail_count = len(recent_5_statuses) - recent_5_ok_count
                
                # 稳定判定：最近5次全OK且有5次记录
                is_stable = len(recent_5_statuses) >= 5 and recent_5_ok_count == 5
                
                # 频繁失败判定：最近5次失败率>=80%且有>=3次记录
                is_frequent_fail = len(recent_5_statuses) >= 3 and (recent_5_fail_count / len(recent_5_statuses)) >= 0.8
                
                # 高优判定：连续9次OK后失败（最近1次非OK，之前9次OK）
                is_high_priority = False
                if len(executions) >= 10:
                    # 最近1次非OK
                    first_not_ok = executions[0]['status'] not in ('OK', 'pass')
                    # 之后9次全OK
                    next_9_ok = all(e['status'] in ('OK', 'pass') for e in executions[1:10] if e['rn'] <= 10)
                    is_high_priority = first_not_ok and next_9_ok
                
                # NG脚本判定：最近3次全非OK
                recent_3_statuses = [e['status'] for e in executions if e['rn'] <= 3]
                is_ng_script = len(recent_3_statuses) >= 1 and all(s not in ('OK', 'pass') for s in recent_3_statuses)
                
                # 失败率
                fail_rate = (stats['fail'] / stats['total'] * 100) if stats['total'] > 0 else 0
                
                # 更新或创建汇总记录
                summary = ScriptStabilitySummary.query.filter_by(script_id=script.id).first()
                if not summary:
                    summary = ScriptStabilitySummary(script_id=script.id, version=version)
                    db.session.add(summary)
                
                summary.version = version
                summary.recent_5_executions = json.dumps(recent_5_statuses)
                summary.recent_5_ok_count = recent_5_ok_count
                summary.recent_5_fail_count = recent_5_fail_count
                summary.is_stable = is_stable
                summary.is_frequent_fail = is_frequent_fail
                summary.is_high_priority = is_high_priority
                summary.is_ng_script = is_ng_script
                summary.total_executions = stats['total']
                summary.fail_rate = round(fail_rate, 1)
                summary.computed_at = datetime.now()
                
                processed += 1
                if processed % 1000 == 0:
                    logger.info(f"已处理 {processed} 个脚本")
                    db.session.commit()
            
            db.session.commit()
            
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"脚本稳定性汇总更新完成 [{version}]，处理 {processed} 个脚本，耗时 {elapsed:.2f} 秒")
            return {'version': version, 'processed': processed, 'elapsed': elapsed, 'success': True}
            
        except Exception as e:
            logger.error(f"更新脚本稳定性汇总失败: {e}")
            db.session.rollback()
            return {'version': version, 'success': False, 'error': str(e)}


def update_all_stats_cache():
    """更新所有版本的统计缓存
    
    作为定时任务的入口函数
    """
    logger.info("========== 开始更新所有统计缓存 ==========")
    start_time = datetime.now()
    
    results = []
    
    # 获取所有版本
    from app import app
    from models import db
    
    with app.app_context():
        versions = db.session.execute(text("""
            SELECT DISTINCT version FROM test_scripts WHERE svn_status = 'active'
        """)).all()
        version_list = [v[0] for v in versions]
    
    logger.info(f"需要处理的版本: {version_list}")
    
    # 先更新脚本稳定性汇总（依赖看板统计）
    for version in version_list:
        result = update_script_stability_summary(version)
        results.append({'type': 'stability', 'version': version, 'result': result})
    
    # 再更新看板统计缓存（依赖稳定性汇总）
    for version in version_list:
        result = update_dashboard_stats_cache(version)
        results.append({'type': 'dashboard', 'version': version, 'result': result})
    
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"========== 所有统计缓存更新完成，总耗时 {elapsed:.2f} 秒 ==========")
    
    return {'elapsed': elapsed, 'results': results}


if __name__ == '__main__':
    # 手动执行时更新所有版本
    update_all_stats_cache()