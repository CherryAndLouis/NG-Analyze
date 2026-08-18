from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from models import db, Specification, TestPoint, TestScript, ScriptExecution, ITCTask, NGAnalysis, NGFixed, NGAnalysisCategory, User, ScriptStatusHistory, ScriptAssignment, RerunTask, AIAnalysisResult
from config import Config
import requests
from datetime import datetime, timedelta
import urllib3
import time
import logging

# 禁用SSL警告（用于内部自签名证书）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 配置日志 - 使用统一日志模块
from log_config import setup_app_logger
logger = setup_app_logger()

app = Flask(__name__, 
            template_folder='../templates',
            static_folder='../static')

app.config.from_object(Config)
CORS(app)

db.init_app(app)

# 调试：打印数据库连接池配置
engine_opts = app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {})
logger.info(f"数据库连接池配置: pool_size={engine_opts.get('pool_size')}, max_overflow={engine_opts.get('max_overflow')}")

# 辅助函数：统一处理脚本状态
def normalize_status(status):
    """将各种状态值统一为标准状态"""
    if not status:
        return ''
    status_map = {
        'fail': 'NG',
        'pass': 'OK',
        'OK': 'OK',
        'NG': 'NG',
        'ERROR': 'ERROR',
        'NOT TEST': 'NOT TEST',
        'NOT SUPPORT': 'NOT SUPPORT'
    }
    return status_map.get(status, status)

# 注册重跑任务API蓝图
from rerun_api import rerun_bp
app.register_blueprint(rerun_bp)

# 注册任务管理API蓝图
from task_management_api import task_mgmt_bp
app.register_blueprint(task_mgmt_bp)

# 注册ITC执行任务API蓝图
from itc_task_api import itc_task_bp
app.register_blueprint(itc_task_bp)

# 注册AI训练API蓝图
from ai_training_api import ai_training_bp
app.register_blueprint(ai_training_bp)

# 注册任务指派API蓝图
from assignment_api import assignment_bp
app.register_blueprint(assignment_bp)

# 注册用户认证API蓝图
from auth_api import auth_bp
app.register_blueprint(auth_bp)

# 注册用户管理API蓝图
from user_api import user_bp
app.register_blueprint(user_bp)

# 注册通知提醒API蓝图
from notification_api import notification_bp
app.register_blueprint(notification_bp)

# 导入企业微信通知
from wechat_notification import send_ng_analysis_notification, is_webhook_configured

# 导入系统通知
from notification_api import create_notification

# 注册统计报表API蓝图
from statistics_api import statistics_bp
app.register_blueprint(statistics_bp)

# 注册BUG管理API蓝图
from bug_api import bug_bp
app.register_blueprint(bug_bp)

# 注册已删除脚本管理API蓝图
from deleted_scripts_api import deleted_scripts_bp
app.register_blueprint(deleted_scripts_bp)

# 注册Gerrit统计API蓝图
from gerrit_stats_api import gerrit_stats_bp
app.register_blueprint(gerrit_stats_bp)

@app.route('/login')
def login_page():
    """登录页面"""
    return render_template('login.html')

@app.route('/register')
def register_page():
    """注册页面"""
    return render_template('register.html')

@app.route('/')
def index():
    """首页 - 系统规范与规则"""
    return render_template('home.html')

@app.route('/specifications')
def specifications():
    """规格点管理页面"""
    return render_template('specifications.html')

@app.route('/dashboard')
def dashboard():
    """统计看板页面"""
    return render_template('dashboard.html')

@app.route('/scripts')
def scripts_list():
    """脚本列表页面"""
    return render_template('scripts.html')

@app.route('/rerun-tasks')
@app.route('/rerun_tasks')
def rerun_tasks():
    """重跑任务管理页面"""
    return render_template('rerun_tasks.html')

@app.route('/test-log')
def test_log():
    """测试日志查看页面 - 无缓存版本"""
    return render_template('test_log.html')

@app.route('/test-debug')
def test_debug():
    """测试调试功能页面"""
    return render_template('test_debug.html')

@app.route('/ng-analysis')
@app.route('/ng_analysis')
def ng_analysis():
    """NG情况分析页面"""
    return render_template('ng_analysis.html')

@app.route('/task-management')
@app.route('/task_management')
def task_management():
    """任务管理页面"""
    return render_template('task_management.html')

@app.route('/deleted-scripts')
def deleted_scripts():
    """已删除脚本管理页面"""
    return render_template('deleted_scripts.html')

@app.route('/bug-management')
@app.route('/bug_management')
def bug_management():
    """BUG管理页面"""
    return render_template('bug_management.html')

@app.route('/ai-analysis')
@app.route('/ai_analysis')
def ai_analysis():
    """AI分析页面"""
    return render_template('ai_analysis.html')

@app.route('/admin/users')
def admin_users():
    """用户管理后台页面"""
    return render_template('admin_users.html')

@app.route('/admin/statistics')
def admin_statistics():
    """管理统计报表页面"""
    return render_template('admin_statistics.html')

@app.route('/api/versions')
def get_versions():
    """获取所有版本列表 - 优化版本"""
    from sqlalchemy import text
    versions_sql = text("SELECT DISTINCT version FROM test_scripts WHERE version IS NOT NULL ORDER BY version DESC")
    versions = db.session.execute(versions_sql).all()
    return jsonify([v[0] for v in versions])

@app.route('/api/specifications')
def get_specifications():
    """获取规格点列表 - 优化版本：原生SQL"""
    version = request.args.get('version', 'V9')
    module = request.args.get('module')
    from sqlalchemy import text
    
    # 单次查询获取规格点和测试点统计
    if module:
        specs_sql = text("""
            SELECT s.id, s.spec_name, s.module, s.description,
                COUNT(tp.id) as total_points,
                SUM(CASE WHEN tp.is_automated = 1 THEN 1 ELSE 0 END) as automated_points
            FROM specifications s
            LEFT JOIN test_points tp ON s.id = tp.spec_id
            WHERE s.version = :v AND s.module = :m
            GROUP BY s.id, s.spec_name, s.module, s.description
            ORDER BY s.id
        """)
        specs = db.session.execute(specs_sql, {'v': version, 'm': module}).all()
    else:
        specs_sql = text("""
            SELECT s.id, s.spec_name, s.module, s.description,
                COUNT(tp.id) as total_points,
                SUM(CASE WHEN tp.is_automated = 1 THEN 1 ELSE 0 END) as automated_points
            FROM specifications s
            LEFT JOIN test_points tp ON s.id = tp.spec_id
            WHERE s.version = :v
            GROUP BY s.id, s.spec_name, s.module, s.description
            ORDER BY s.id
        """)
        specs = db.session.execute(specs_sql, {'v': version}).all()
    
    result = []
    for spec in specs:
        total_points = int(spec.total_points or 0)
        automated_points = int(spec.automated_points or 0)
        result.append({
            'id': spec.id,
            'spec_name': spec.spec_name,
            'module': spec.module,
            'description': spec.description,
            'total_points': total_points,
            'automated_points': automated_points,
            'automation_rate': round(automated_points / total_points * 100, 1) if total_points > 0 else 0
        })
    
    return jsonify(result)

@app.route('/api/specifications/<int:spec_id>')
def get_specification_detail(spec_id):
    """获取规格点详情 - 优化版本"""
    from sqlalchemy.orm import joinedload
    
    spec = Specification.query.options(
        joinedload(Specification.test_points).joinedload(TestPoint.scripts)
    ).get_or_404(spec_id)
    
    points = []
    for point in spec.test_points:
        scripts = []
        for script in point.scripts:
            scripts.append({
                'id': script.id,
                'name': script.script_name,
                'status': script.status,
                'execution_time': script.execution_time,
                'failure_category': script.failure_category,
                'last_run': script.last_run.isoformat() if script.last_run else None
            })
        
        points.append({
            'id': point.id,
            'name': point.point_name,
            'priority': point.priority,
            'is_automated': point.is_automated,
            'scripts': scripts
        })
    
    return jsonify({
        'id': spec.id,
        'spec_name': spec.spec_name,
        'module': spec.module,
        'description': spec.description,
        'test_points': points
    })

@app.route('/api/test-points/<int:point_id>')
def get_test_point_detail(point_id):
    """获取测试点详情"""
    point = TestPoint.query.get_or_404(point_id)
    
    scripts = []
    for script in point.scripts:
        scripts.append({
            'id': script.id,
            'name': script.script_name,
            'path': script.script_path,
            'status': script.status,
            'execution_time': script.execution_time,
            'last_run': script.last_run.isoformat() if script.last_run else None,
            'error_message': script.error_message
        })
    
    return jsonify({
        'id': point.id,
        'name': point.point_name,
        'priority': point.priority,
        'is_automated': point.is_automated,
        'specification': {
            'id': point.specification.id,
            'name': point.specification.spec_name,
            'module': point.specification.module
        },
        'scripts': scripts
    })

@app.route('/api/dashboard/recent-failures')
def get_recent_failures():
    """获取最近失败的脚本 - 优化版本"""
    version = request.args.get('version', 'V9')
    limit = request.args.get('limit', 10, type=int)
    
    from sqlalchemy.orm import joinedload
    
    # 查询最近失败的脚本（NG 或 ERROR 状态）
    failed_scripts = TestScript.query.options(
        joinedload(TestScript.test_point)
    ).filter(
        TestScript.version == version,
        TestScript.status.in_(['NG', 'ERROR'])
    ).order_by(
        TestScript.last_run.desc()
    ).limit(limit).all()
    
    return jsonify([{
        'id': s.id,
        'name': s.script_name,
        'status': normalize_status(s.status),
        'error_message': s.error_message,
        'failure_category': s.failure_category,
        'team_name': s.team_name,
        'last_run': s.last_run.isoformat() if s.last_run else None,
        'test_point': {
            'id': s.test_point.id,
            'name': s.test_point.point_name
        } if s.test_point else None
    } for s in failed_scripts])


@app.route('/api/dashboard/basic-stats')
def get_basic_stats():
    """获取基础统计数据 - 性能优化版本：单次查询获取所有数据
    
    优化：将8个SQL查询合并为1个，使用LEFT JOIN替代EXISTS子查询
    支持：新增脚本宽限期，未满指定天数且无有效结果的脚本不计入统计
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    from models import DashboardStatsCache
    from datetime import datetime, timedelta
    
    # 获取配置：是否排除新增脚本且无有效结果
    exclude_new = app.config.get('EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT', False)
    grace_days = app.config.get('NEW_SCRIPT_GRACE_DAYS', 3)
    
    # 尝试使用缓存（缓存有效期5分钟）
    # 注意：如果启用排除逻辑，缓存可能不准确，跳过缓存
    cache = DashboardStatsCache.query.filter_by(version=version).first()
    if cache and cache.computed_at and not exclude_new:
        cache_age = datetime.now() - cache.computed_at
        if cache_age < timedelta(minutes=5):
            # 缓存有效，直接返回缓存数据
            response_data = {
                'total': cache.total_scripts or 0,
                'ok': cache.passed_scripts or 0,
                'ng': cache.failed_scripts or 0,
                'error': 0,
                'not_test': 0,
                'not_support': 0,
                'never_run': 0,
                'real_ng': cache.failed_scripts or 0,
                'real_ok': cache.passed_scripts or 0,
                'flaky_count': 0,
                'bug_ng_count': 0,
                'cmd_not_support_count': 0,
                'passed': cache.passed_scripts or 0,
                'failed': cache.failed_scripts or 0,
                'notrun': 0,
                'exclude_new_enabled': exclude_new
            }
            return jsonify(response_data)
    
    # 构建 WHERE 条件：根据配置添加新增脚本宽限期过滤
    # 排除：新增未满 grace_days 天且 status 为 NULL 或空字符串的脚本
    if exclude_new:
        new_script_filter = """
            AND (
                -- 已超过宽限期
                ts.created_at < DATE_SUB(NOW(), INTERVAL :grace_days DAY)
                OR
                -- 或有有效结果（status不为空）
                (ts.status IS NOT NULL AND ts.status != '')
            )
        """
    else:
        new_script_filter = ""
    
    # 单次查询获取所有统计数据（使用LEFT JOIN替代EXISTS）
    # 一次性获取：基础统计 + BUG导致NG + 命令行不支持NG
    # 注意：使用 COUNT(DISTINCT ts.id) 避免 LEFT JOIN 导致的行数膨胀
    stats_sql = text(f"""
        SELECT 
            COUNT(DISTINCT ts.id) as total,
            COUNT(DISTINCT CASE WHEN ts.status = 'OK' THEN ts.id END) as ok,
            COUNT(DISTINCT CASE WHEN ts.status = 'NG' THEN ts.id END) as ng,
            COUNT(DISTINCT CASE WHEN ts.status = 'ERROR' THEN ts.id END) as error,
            COUNT(DISTINCT CASE WHEN ts.status = 'NOT TEST' THEN ts.id END) as not_test,
            COUNT(DISTINCT CASE WHEN ts.status = 'NOT SUPPORT' THEN ts.id END) as not_support,
            COUNT(DISTINCT CASE WHEN ts.status IS NULL OR ts.status = '' THEN ts.id END) as never_run,
            COUNT(DISTINCT CASE WHEN ts.is_flaky = 1 THEN ts.id END) as flaky_count,
            -- BUG导致NG统计（来自ng_analyses表）
            COUNT(DISTINCT CASE WHEN ts.status IN ('NG', 'ERROR') AND na_bug.category_name = 'BUG问题' AND na_bug.bug_ticket IS NOT NULL AND na_bug.bug_ticket != '' THEN ts.id END) as bug_ng_from_analysis,
            -- BUG导致NG统计（来自ng_fixed表）
            COUNT(DISTINCT CASE WHEN ts.status IN ('NG', 'ERROR') AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND nf.fix_type = 'bug_fix' AND nf_bug.script_id IS NULL THEN ts.id END) as bug_ng_from_fixed_only,
            -- 命令行不支持NG统计
            COUNT(DISTINCT CASE WHEN ts.status IN ('NG', 'ERROR') AND na_cmd.category_id = 10 THEN ts.id END) as cmd_not_support_count
        FROM test_scripts ts
        -- LEFT JOIN ng_analyses for BUG问题
        LEFT JOIN ng_analyses na_bug ON na_bug.script_id = ts.id AND na_bug.version = ts.version
            AND na_bug.category_name = 'BUG问题' AND na_bug.bug_ticket IS NOT NULL AND na_bug.bug_ticket != ''
        -- LEFT JOIN ng_fixed for bug_fix
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND nf.fix_type = 'bug_fix'
        LEFT JOIN ng_analyses nf_bug ON nf_bug.script_id = ts.id AND nf_bug.category_name = 'BUG问题' AND nf_bug.bug_ticket IS NOT NULL
        -- LEFT JOIN ng_analyses for category_id=10 (命令行不支持)
        LEFT JOIN ng_analyses na_cmd ON na_cmd.script_id = ts.id AND na_cmd.version = ts.version AND na_cmd.category_id = 10
        WHERE ts.version = :version AND ts.svn_status = 'active'
        {new_script_filter}
    """)
    
    # 执行查询，根据配置传递参数
    params = {'version': version}
    if exclude_new:
        params['grace_days'] = grace_days
    result = db.session.execute(stats_sql, params).first()
    
    # 计算BUG导致NG总数（去重）
    bug_ng_count = int(result.bug_ng_from_analysis or 0) + int(result.bug_ng_from_fixed_only or 0)
    cmd_not_support_count = int(result.cmd_not_support_count or 0)
    
    # 获取原始统计
    original_ng = int(result.ng or 0)
    original_error = int(result.error or 0)
    
    # 简化计算：NG和ERROR保持原值，BUG导致NG和命令行不支持NG单独显示
    # 不再调整NG和ERROR的值，避免复杂计算
    
    response_data = {
        'total': int(result.total or 0),
        'ok': int(result.ok or 0),
        'ng': original_ng,
        'error': original_error,
        'not_test': int(result.not_test or 0),
        'not_support': int(result.not_support or 0),
        'never_run': int(result.never_run or 0),
        'real_ng': original_ng + original_error,
        'real_ok': int(result.ok or 0),
        'flaky_count': int(result.flaky_count or 0),
        'bug_ng_count': bug_ng_count,
        'cmd_not_support_count': cmd_not_support_count,
        'passed': int(result.ok or 0),
        'failed': original_ng + original_error,
        'notrun': int(result.not_test or 0) + int(result.not_support or 0) + int(result.never_run or 0),
        'exclude_new_enabled': exclude_new
    }
    
    # 更新缓存
    try:
        if cache:
            cache.total_scripts = response_data['total']
            cache.passed_scripts = response_data['ok']
            cache.failed_scripts = response_data['ng'] + response_data['error']
            cache.computed_at = datetime.now()
            db.session.commit()
    except Exception as e:
        logger.warning(f"更新缓存失败: {e}")
    
    return jsonify(response_data)


@app.route('/api/flaky-scripts/update', methods=['POST'])
def update_flaky_scripts():
    """自动标记flaky脚本（最近10次有效执行通过率<90%）
    
    计算每个脚本的最近10次有效执行通过率，如果<90%则标记为flaky
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    try:
        # 计算并更新flaky状态（基于最近10次有效执行记录）
        update_sql = text("""
            WITH recent_executions AS (
                -- 获取每个脚本的最近10次有效执行记录
                SELECT 
                    script_id,
                    status,
                    ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                FROM script_executions
                WHERE status != 'NOT TEST' AND status IS NOT NULL
            ),
            script_pass_rate AS (
                -- 计算最近10次有效执行的通过率
                SELECT 
                    ts.id as script_id,
                    COUNT(re.status) as total_executions,
                    SUM(CASE WHEN re.status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                    CASE 
                        WHEN COUNT(re.status) >= 5 THEN 
                            (SUM(CASE WHEN re.status = 'OK' THEN 1 ELSE 0 END) * 100.0 / COUNT(re.status))
                        ELSE NULL
                    END as pass_rate
                FROM test_scripts ts
                LEFT JOIN recent_executions re ON ts.id = re.script_id AND re.rn <= 10
                WHERE ts.version = :version AND ts.svn_status = 'active'
                GROUP BY ts.id
            )
            UPDATE test_scripts
            SET 
                is_flaky = CASE WHEN pass_rate < 90 THEN 1 ELSE 0 END,
                pass_rate = pass_rate
            FROM script_pass_rate
            WHERE test_scripts.id = script_pass_rate.script_id
                AND test_scripts.version = :version
                AND test_scripts.svn_status = 'active'
        """)
        
        result = db.session.execute(update_sql, {'version': version})
        db.session.commit()
        
        # 统计更新结果
        flaky_count = TestScript.query.filter_by(version=version, svn_status='active', is_flaky=True).count()
        stable_count = TestScript.query.filter_by(version=version, svn_status='active', is_flaky=False).count()
        
        return jsonify({
            'success': True,
            'message': 'flaky脚本标记更新完成',
            'flaky_count': flaky_count,
            'stable_count': stable_count
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/flaky-scripts/list')
def get_flaky_scripts_list():
    """获取flaky脚本列表"""
    version = request.args.get('version', 'V9')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))
    
    # 查询flaky脚本
    scripts = TestScript.query.filter_by(
        version=version,
        svn_status='active',
        is_flaky=True
    ).order_by(TestScript.pass_rate.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'success': True,
        'scripts': [{
            'id': s.id,
            'script_name': s.script_name,
            'status': s.status,
            'pass_rate': round(s.pass_rate or 0, 1),
            'last_run': s.last_run.isoformat() if s.last_run else None,
            'error_message': s.error_message[:100] if s.error_message else None
        } for s in scripts.items],
        'total': scripts.total,
        'page': page,
        'per_page': per_page,
        'pages': scripts.pages
    })


@app.route('/api/dashboard/today-stats')
def get_today_stats():
    """获取当天脚本状态分布 - 优化版本：单次查询
    
    展示昨天执行的数据，状态已按Flaky规则同步到test_scripts表
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 获取昨天的日期范围
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    yesterday_start = datetime.combine(yesterday, datetime.min.time())
    yesterday_end = datetime.combine(yesterday, datetime.max.time())
    
    # 单次查询获取昨天执行的脚本状态统计
    # 统计口径：执行次数（不去重），一个脚本执行多次会累加多次
    stats_sql = text("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN se.status = 'OK' THEN 1 ELSE 0 END) as ok,
            SUM(CASE WHEN se.status IN ('NG', 'FAIL') THEN 1 ELSE 0 END) as ng,
            SUM(CASE WHEN se.status = 'ERROR' THEN 1 ELSE 0 END) as error,
            SUM(CASE WHEN se.status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test,
            SUM(CASE WHEN se.status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support,
            SUM(CASE WHEN na.id IS NOT NULL THEN 1 ELSE 0 END) as ng_analyzed
        FROM script_executions se
        JOIN test_scripts ts ON se.script_id = ts.id
        LEFT JOIN ng_analyses na ON ts.id = na.script_id
        WHERE ts.version = :version AND ts.svn_status = 'active'
            AND se.executed_at BETWEEN :start AND :end
    """)
    
    result = db.session.execute(stats_sql, {
        'version': version,
        'start': yesterday_start,
        'end': yesterday_end
    }).first()
    
    ok = int(result.ok or 0)
    ng = int(result.ng or 0)
    error = int(result.error or 0)
    not_test = int(result.not_test or 0)
    not_support = int(result.not_support or 0)
    ng_analyzed = int(result.ng_analyzed or 0)
    
    return jsonify({
        'date': yesterday.isoformat(),
        'total': int(result.total or 0),
        'ok': ok,
        'ng': ng,
        'error': error,
        'not_test': not_test,
        'not_support': not_support,
        'ng_analyzed': ng_analyzed,
        'ng_pending': ng + error - ng_analyzed if (ng + error) > ng_analyzed else 0
    })


@app.route('/api/dashboard/execution-quality')
def get_execution_quality():
    """获取执行质量统计 - 优化版本：直接从test_scripts表查询，无需JOIN
    支持：新增脚本宽限期，未满指定天数且无有效结果的脚本不计入统计
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 获取配置：是否排除新增脚本且无有效结果
    exclude_new = app.config.get('EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT', False)
    grace_days = app.config.get('NEW_SCRIPT_GRACE_DAYS', 3)
    
    # 构建 WHERE 条件：根据配置添加新增脚本宽限期过滤
    if exclude_new:
        new_script_filter = """
            AND (
                created_at < DATE_SUB(NOW(), INTERVAL :grace_days DAY)
                OR (status IS NOT NULL AND status != '')
            )
        """
    else:
        new_script_filter = ""
    
    # 简化查询：直接从test_scripts表计算，无需JOIN script_executions
    # 使用status字段和pass_rate字段来计算执行质量指标
    # "全部通过"定义：所有执行结果都是OK/pass（pass_rate=100）
    # "全部失败"定义：当前状态NG/ERROR且有执行记录
    quality_sql = text(f"""
        SELECT 
            -- 全部通过的脚本数 (pass_rate=100表示所有执行都是通过)
            SUM(CASE WHEN pass_rate = 100 AND execution_count > 0 THEN 1 ELSE 0 END) as always_pass,
            -- 全部失败的脚本数 (status='NG'或'ERROR'且执行次数>0)
            SUM(CASE WHEN status IN ('NG', 'ERROR') AND execution_count > 0 THEN 1 ELSE 0 END) as always_fail,
            -- 高失败率脚本数 (is_flaky=1)
            SUM(CASE WHEN is_flaky = 1 THEN 1 ELSE 0 END) as high_fail_rate,
            -- 平均通过率 (使用pass_rate字段的平均值，只计算有执行记录的脚本)
            AVG(CASE WHEN execution_count > 0 THEN COALESCE(pass_rate, 0) END) as avg_pass_rate,
            -- 有执行记录的脚本数
            SUM(CASE WHEN execution_count > 0 THEN 1 ELSE 0 END) as count_with_executions,
            -- 当前NG/ERROR状态的脚本数
            SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as triple_fail
        FROM test_scripts
        WHERE version = :version AND svn_status = 'active'
        {new_script_filter}
    """)
    
    # 执行查询，根据配置传递参数
    params = {'version': version}
    if exclude_new:
        params['grace_days'] = grace_days
    result = db.session.execute(quality_sql, params).first()
    
    count_with_executions = int(result.count_with_executions or 0)
    avg_pass_rate = float(result.avg_pass_rate or 0)
    
    return jsonify({
        'always_pass': int(result.always_pass or 0),
        'always_fail': int(result.always_fail or 0),
        'high_fail_rate': int(result.high_fail_rate or 0),
        'avg_pass_rate': round(avg_pass_rate, 2),
        'triple_fail': int(result.triple_fail or 0),
        'exclude_new_enabled': exclude_new
    })


@app.route('/api/dashboard/team-stats')
def get_team_stats():
    """获取小组统计数据 - 性能优化版本：使用LEFT JOIN替代EXISTS子查询
    支持：新增脚本宽限期，未满指定天数且无有效结果的脚本不计入统计
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 获取配置：是否排除新增脚本且无有效结果
    exclude_new = app.config.get('EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT', False)
    grace_days = app.config.get('NEW_SCRIPT_GRACE_DAYS', 3)
    
    # 构建 WHERE 条件：根据配置添加新增脚本宽限期过滤
    if exclude_new:
        new_script_filter = """
            AND (
                ts.created_at < DATE_SUB(NOW(), INTERVAL :grace_days DAY)
                OR (ts.status IS NOT NULL AND ts.status != '')
            )
        """
    else:
        new_script_filter = ""
    
    # 优化：使用LEFT JOIN替代EXISTS子查询
    team_sql = text(f"""
        SELECT 
            ts.team_name,
            COUNT(DISTINCT ts.id) as total,
            SUM(CASE WHEN ts.status = 'OK' THEN 1 ELSE 0 END) as ok,
            SUM(CASE WHEN ts.status = 'NG' THEN 1 ELSE 0 END) as ng,
            SUM(CASE WHEN ts.status = 'ERROR' THEN 1 ELSE 0 END) as error,
            SUM(CASE WHEN ts.status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test,
            SUM(CASE WHEN ts.status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support,
            SUM(CASE WHEN ts.status IS NULL OR ts.status = '' THEN 1 ELSE 0 END) as never_run,
            SUM(CASE WHEN ts.status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as failed,
            SUM(CASE WHEN ts.status IN ('NOT TEST', 'NOT SUPPORT', '') OR ts.status IS NULL THEN 1 ELSE 0 END) as notrun,
            -- BUG导致NG计数（去重）
            COUNT(DISTINCT CASE WHEN ts.status IN ('NG', 'ERROR') AND (na_bug.id IS NOT NULL OR nf.id IS NOT NULL) THEN ts.id END) as bug_ng_count
        FROM test_scripts ts
        -- LEFT JOIN for BUG导致NG from ng_analyses
        LEFT JOIN ng_analyses na_bug ON na_bug.script_id = ts.id AND na_bug.version = ts.version
            AND na_bug.category_name = 'BUG问题' AND na_bug.bug_ticket IS NOT NULL AND na_bug.bug_ticket != ''
        -- LEFT JOIN for BUG导致NG from ng_fixed
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND nf.fix_type = 'bug_fix'
        WHERE ts.version = :version AND ts.svn_status = 'active'
        {new_script_filter}
        GROUP BY ts.team_name
        ORDER BY failed DESC
    """)
    
    # 执行查询，根据配置传递参数
    params = {'version': version}
    if exclude_new:
        params['grace_days'] = grace_days
    results = db.session.execute(team_sql, params)
    
    data = []
    for row in results:
        bug_ng = int(row.bug_ng_count or 0)
        data.append({
            'team_name': row.team_name,
            'total': int(row.total or 0),
            'ok': int(row.ok or 0),
            'ng': int(row.ng or 0),
            'error': int(row.error or 0),
            'not_test': int(row.not_test or 0),
            'not_support': int(row.not_support or 0),
            'never_run': int(row.never_run or 0),
            'bug_ng_count': bug_ng,  # 新增：BUG导致NG的脚本数
            'passed': int(row.ok or 0),
            'failed': int(row.failed or 0),
            'notrun': int(row.notrun or 0)
        })
    
    return jsonify(data)


@app.route('/api/dashboard/category-stats')
def get_category_stats():
    """获取失败原因分类统计 - 优化版本：原生SQL + SQL排序"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 原生SQL按失败原因分类统计 - 在SQL中完成排序
    category_sql = text("""
        SELECT 
            failure_category as category,
            COUNT(*) as count
        FROM test_scripts
        WHERE version = :version AND svn_status = 'active'
            AND status IN ('NG', 'ERROR')
            AND failure_category IS NOT NULL
        GROUP BY failure_category
        ORDER BY count DESC
    """)
    
    results = db.session.execute(category_sql, {'version': version})
    
    data = []
    for row in results:
        data.append({
            'category': row.category,
            'count': int(row.count or 0)
        })
    
    return jsonify(data)


@app.route('/api/dashboard/stability-stats')
def get_stability_stats():
    """获取稳定性统计 - 使用预计算缓存"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    from models import DashboardStatsCache
    
    # 尝试从缓存读取
    cache = DashboardStatsCache.query.filter_by(version=version).first()
    
    if cache and cache.computed_at:
        # 缓存存在且有效，直接返回
        return jsonify({
            'stable': cache.stable_count,
            'frequent_fail': cache.frequent_fail_count,
            'ai_coverage_rate': cache.ai_coverage_rate,
            'unassigned': cache.unassigned_count,
            'cached_at': cache.computed_at.isoformat() if cache.computed_at else None
        })
    
    # 缓存不存在，返回默认值（后台会定时更新）
    return jsonify({
        'stable': 0,
        'frequent_fail': 0,
        'ai_coverage_rate': 0,
        'unassigned': 0,
        'cached_at': None,
        'message': '统计数据正在计算中，请稍后刷新'
    })


@app.route('/api/dashboard/execution-efficiency')
def get_execution_efficiency():
    """获取执行效率统计 - 优化版本：原生SQL"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 单次查询统计执行效率
    stats_sql = text("""
        SELECT 
            AVG(se.execution_time) as avg_time,
            MIN(se.execution_time) as fastest_time,
            MAX(se.execution_time) as slowest_time,
            COUNT(se.id) as total_executions
        FROM script_executions se
        JOIN test_scripts ts ON se.script_id = ts.id
        WHERE ts.version = :v AND se.execution_time IS NOT NULL
    """)
    result = db.session.execute(stats_sql, {'v': version}).first()
    
    return jsonify({
        'avg_time': float(result.avg_time or 0),
        'fastest_time': float(result.fastest_time or 0),
        'slowest_time': float(result.slowest_time or 0),
        'total_executions': int(result.total_executions or 0)
    })


@app.route('/api/dashboard/trend-data')
def get_trend_data():
    """获取趋势数据 - 优化版本：原生SQL
    今天的数据：实时从TestScript表统计
    历史数据：从ScriptStatusHistory表读取
    支持：新增脚本宽限期，未满指定天数且无有效结果的脚本不计入统计
    """
    version = request.args.get('version', 'V9')
    days = request.args.get('days', 7, type=int)
    from sqlalchemy import text
    from datetime import datetime, timedelta, date

    # 获取配置：是否排除新增脚本且无有效结果
    exclude_new = app.config.get('EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT', False)
    grace_days = app.config.get('NEW_SCRIPT_GRACE_DAYS', 3)

    today = date.today()
    result = []

    # 构建过滤条件
    if exclude_new:
        new_script_filter = """
            AND (
                created_at < DATE_SUB(NOW(), INTERVAL :grace_days DAY)
                OR (status IS NOT NULL AND status != '')
            )
        """
    else:
        new_script_filter = ""

    # 1. 获取今天的数据（实时统计）
    today_sql = text(f"""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
            SUM(CASE WHEN status = 'NG' THEN 1 ELSE 0 END) as ng_count,
            SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as error_count,
            SUM(CASE WHEN status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test_count,
            SUM(CASE WHEN status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support_count,
            SUM(CASE WHEN status IS NULL THEN 1 ELSE 0 END) as never_executed_count
        FROM test_scripts
        WHERE version = :v AND svn_status != 'deleted'
        {new_script_filter}
    """)

    # 执行查询
    params = {'v': version}
    if exclude_new:
        params['grace_days'] = grace_days
    today_stats = db.session.execute(today_sql, params).first()

    if today_stats:
        result.append({
            'date': today.strftime('%m-%d'),
            'is_today': True,
            'total_scripts': int(today_stats.total or 0),
            'ok_scripts': int(today_stats.ok_count or 0),
            'ng_scripts': int(today_stats.ng_count or 0),
            'error_scripts': int(today_stats.error_count or 0),
            'not_test_scripts': int(today_stats.not_test_count or 0),
            'not_support_scripts': int(today_stats.not_support_count or 0),
            'never_executed_scripts': int(today_stats.never_executed_count or 0)
        })

    # 2. 获取历史数据
    start_date = today - timedelta(days=days - 1)
    history_sql = text("""
        SELECT record_date, total_count, ok_count, ng_count, error_count, not_test_count, not_support_count, never_executed_count
        FROM script_status_history
        WHERE version = :v AND record_date >= :start AND record_date < :today
        ORDER BY record_date DESC
        LIMIT :limit
    """)
    history_records = db.session.execute(history_sql, {'v': version, 'start': start_date, 'today': today, 'limit': days - 1})

    for record in reversed(list(history_records)):
        result.append({
            'date': record.record_date.strftime('%m-%d'),
            'is_today': False,
            'total_scripts': int(record.total_count or 0),
            'ok_scripts': int(record.ok_count or 0),
            'ng_scripts': int(record.ng_count or 0),
            'error_scripts': int(record.error_count or 0),
            'not_test_scripts': int(record.not_test_count or 0),
            'not_support_scripts': int(record.not_support_count or 0),
            'never_executed_scripts': int(record.never_executed_count or 0)
        })

    return jsonify(result)


@app.route('/api/dashboard/save-history', methods=['POST'])
def save_status_history():
    """保存当天的脚本状态统计到历史表 - 优化版本
    支持：新增脚本宽限期，未满指定天数且无有效结果的脚本不计入统计
    """
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    from datetime import date

    # 获取配置：是否排除新增脚本且无有效结果
    exclude_new = app.config.get('EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT', False)
    grace_days = app.config.get('NEW_SCRIPT_GRACE_DAYS', 3)

    today = date.today()

    # 检查今天是否已保存
    existing_sql = text("SELECT id FROM script_status_history WHERE version = :v AND record_date = :today LIMIT 1")
    existing = db.session.execute(existing_sql, {'v': version, 'today': today}).first()
    if existing:
        return jsonify({'success': True, 'message': '今天的数据已保存', 'id': existing.id})

    # 构建过滤条件
    if exclude_new:
        new_script_filter = """
            AND (
                created_at < DATE_SUB(NOW(), INTERVAL :grace_days DAY)
                OR (status IS NOT NULL AND status != '')
            )
        """
    else:
        new_script_filter = ""

    # 统计当前脚本状态
    stats_sql = text(f"""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
            SUM(CASE WHEN status = 'NG' THEN 1 ELSE 0 END) as ng_count,
            SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as error_count,
            SUM(CASE WHEN status = 'NOT TEST' THEN 1 ELSE 0 END) as not_test_count,
            SUM(CASE WHEN status = 'NOT SUPPORT' THEN 1 ELSE 0 END) as not_support_count,
            SUM(CASE WHEN status IS NULL THEN 1 ELSE 0 END) as never_executed_count
        FROM test_scripts WHERE version = :v AND svn_status != 'deleted'
        {new_script_filter}
    """)

    # 执行查询
    params = {'v': version}
    if exclude_new:
        params['grace_days'] = grace_days
    stats = db.session.execute(stats_sql, params).first()

    if not stats or not stats.total:
        return jsonify({'success': False, 'message': '无数据'})

    # 直接插入
    insert_sql = text("""
        INSERT INTO script_status_history (version, record_date, total_count, ok_count, ng_count, error_count, not_test_count, not_support_count, never_executed_count)
        VALUES (:v, :today, :total, :ok, :ng, :error, :not_test, :not_support, :never)
    """)
    db.session.execute(insert_sql, {
        'v': version, 'today': today,
        'total': int(stats.total or 0),
        'ok': int(stats.ok_count or 0),
        'ng': int(stats.ng_count or 0),
        'error': int(stats.error_count or 0),
        'not_test': int(stats.not_test_count or 0),
        'not_support': int(stats.not_support_count or 0),
        'never': int(stats.never_executed_count or 0)
    })
    db.session.commit()

    return jsonify({'success': True, 'message': '保存成功'})


@app.route('/api/dashboard/summary')
def dashboard_summary():
    """获取看板汇总数据 - 优化版本：优先使用缓存
    
    优先从缓存表读取，缓存不存在或过期时实时计算
    缓存有效期：5分钟
    """
    from models import DashboardStatsCache, RerunTask
    from sqlalchemy import text as sql_text
    
    version = request.args.get('version', 'V9')
    
    # 尝试从缓存读取
    cache = DashboardStatsCache.query.filter_by(version=version).first()
    cache_max_age = timedelta(minutes=5)  # 缓存有效期5分钟
    
    if cache and cache.computed_at:
        cache_age = datetime.now() - cache.computed_at
        if cache_age < cache_max_age:
            # 缓存有效，直接使用
            total_scripts = cache.total_scripts or 0
            passed_scripts = cache.passed_scripts or 0
            failed_scripts = cache.failed_scripts or 0
            pass_rate = cache.pass_rate or 0
            total_points = cache.total_points or 0
            automated_points = cache.automated_points or 0
            automation_rate = cache.automation_rate or 0
            logger.debug(f"dashboard_summary使用缓存数据，缓存年龄: {cache_age}")
        else:
            # 缓存过期，实时计算
            cache = None
    
    
    if not cache:
        # 缓存不存在或过期，实时计算
        # 单次查询统计脚本状态
        script_sql = sql_text("""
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
        
        # 单次查询统计测试点覆盖
        point_sql = sql_text("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_automated = 1 THEN 1 ELSE 0 END) as automated
            FROM test_points
            WHERE version = :version
        """)
        point_result = db.session.execute(point_sql, {'version': version}).first()
        
        total_points = int(point_result.total or 0)
        automated_points = int(point_result.automated or 0)
        automation_rate = (automated_points / total_points * 100) if total_points > 0 else 0
    
    # 获取最近一次重跑任务统计
    latest_rerun = RerunTask.query.order_by(RerunTask.created_at.desc()).first()
    
    rerun_stats = None
    if latest_rerun:
        rerun_stats = {
            'id': latest_rerun.id,
            'task_type': latest_rerun.task_type,
            'status': latest_rerun.status,
            'itc_task_id': latest_rerun.itc_task_id,
            'total_scripts': latest_rerun.total_scripts,
            'completed_scripts': latest_rerun.completed_scripts,
            'passed_scripts': latest_rerun.passed_scripts,
            'failed_scripts': latest_rerun.failed_scripts,
            'retry_count': latest_rerun.retry_count,
            'created_at': latest_rerun.created_at.isoformat() if latest_rerun.created_at else None,
            'updated_at': latest_rerun.updated_at.isoformat() if latest_rerun.updated_at else None,
            'progress': round(latest_rerun.completed_scripts / latest_rerun.total_scripts * 100, 1) if latest_rerun.total_scripts > 0 else 0
        }
    
    return jsonify({
        'scripts': {
            'total': total_scripts,
            'passed': passed_scripts,
            'failed': failed_scripts,
            'pass_rate': round(pass_rate, 2)
        },
        'coverage': {
            'total': total_points,
            'automated': automated_points,
            'automation_rate': round(automation_rate, 2)
        },
        'rerun': rerun_stats
    })

@app.route('/api/scripts')
def get_scripts():
    """获取脚本列表 - 优化版本，支持分页"""
    version = request.args.get('version', 'V9')
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)
    
    query = TestScript.query.filter_by(version=version)
    # 排除已删除的脚本
    query = query.filter(TestScript.svn_status != 'deleted')
    if status_filter:
        # 支持多个状态，用逗号分隔（如 status=NG,ERROR）
        statuses = status_filter.split(',')
        if len(statuses) > 1:
            query = query.filter(TestScript.status.in_(statuses))
        else:
            query = query.filter_by(status=status_filter)
    
    # 分页查询
    pagination = query.order_by(TestScript.last_run.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    scripts = pagination.items
    
    return jsonify({
        'items': [{
            'id': s.id,
            'version': s.version,
            'name': s.script_name,
            'path': s.script_path,
            'status': normalize_status(s.status),
            'execution_time': s.execution_time,
            'failure_category': s.failure_category,
            'last_run': s.last_run.isoformat() if s.last_run else None
        } for s in scripts],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@app.route('/api/scripts/<int:script_id>')
def get_script_detail(script_id):
    """获取脚本详情"""
    script = TestScript.query.get_or_404(script_id)
    
    # 获取执行历史
    executions = ScriptExecution.query.filter_by(script_id=script_id)\
        .order_by(ScriptExecution.executed_at.desc()).limit(20).all()
    
    # 判断最新执行记录是否来自重跑任务 - 优化：使用SQL查询替代全表查询
    latest_execution_is_rerun = False
    if executions and len(executions) > 0:
        latest_execution = executions[0]
        if latest_execution.task_id:
            try:
                # 使用SQL直接查询，避免全表扫描
                from sqlalchemy import text as sql_text
                check_rerun_sql = sql_text("""
                    SELECT 1 FROM rerun_tasks 
                    WHERE itc_task_id LIKE :task_id_pattern
                    LIMIT 1
                """)
                result = db.session.execute(check_rerun_sql, {
                    'task_id_pattern': f'%{latest_execution.task_id}%'
                }).first()
                latest_execution_is_rerun = result is not None
            except Exception as e:
                logger.warning(f"检查重跑任务失败: {e}")
    
    # 获取最近的AI分析结果
    ai_analysis = AIAnalysisResult.query.filter_by(
        script_id=script_id,
        status='completed'
    ).order_by(AIAnalysisResult.analyzed_at.desc()).first()
    
    # 获取任务指派记录
    assignments = ScriptAssignment.query.filter_by(script_id=script_id)\
        .order_by(ScriptAssignment.assigned_at.desc()).all()
    
    return jsonify({
        'id': script.id,
        'version': script.version,
        'name': script.script_name,
        'path': script.script_path,
        'status': normalize_status(script.status),
        'execution_time': script.execution_time,
        'execution_count': script.execution_count or 0,
        'error_message': script.error_message,
        'failure_category': script.failure_category,
        'team_name': script.team_name,
        'assignee': script.assignee or '',  # 脚本维护人
        'last_run': script.last_run.isoformat() if script.last_run else None,
        'last_rerun_result': script.last_rerun_result,
        'last_rerun_at': script.last_rerun_at.isoformat() if script.last_rerun_at else None,
        'last_rerun_task_id': script.last_rerun_task_id,
        'test_point': {
            'id': script.test_point.id,
            'name': script.test_point.point_name
        } if script.test_point else None,
        'ai_analysis': {
            'id': ai_analysis.id,
            'category': ai_analysis.category,
            'reason': ai_analysis.reason,
            'suggestion': ai_analysis.suggestion,
            'confidence': ai_analysis.confidence,
            'is_script_related': ai_analysis.is_script_related,
            'error_code_location': ai_analysis.error_code_location,
            'analyzed_at': ai_analysis.analyzed_at.isoformat()
        } if ai_analysis else None,
        'assignments': [{
            'id': a.id,
            'assignee': a.assignee,
            'assigner': a.assigner,
            'problem_description': a.problem_description,
            'priority': a.priority,
            'status': a.status,
            'resolution': a.resolution,
            'resolution_type': a.resolution_type,
            'assigned_at': a.assigned_at.isoformat() if a.assigned_at else None,
            'started_at': a.started_at.isoformat() if a.started_at else None,
            'completed_at': a.completed_at.isoformat() if a.completed_at else None,
            'closed_at': a.closed_at.isoformat() if a.closed_at else None
        } for a in assignments],
        'executions': [{
            'id': e.id,
            'status': e.status,
            'execution_time': e.execution_time,
            'error_message': e.error_message,
            'failure_category': e.failure_category,
            'task_id': e.task_id,
            'test_env_ip': e.test_env_ip,
            'executed_at': e.executed_at.isoformat() if e.executed_at else None,
            # ITC详细信息
            'itc_script_id': e.itc_script_id,
            'itc_feature_name': e.itc_feature_name,
            'itc_log_file': e.itc_log_file,
            'itc_executor': e.itc_executor,
            'itc_executor_ip': e.itc_executor_ip,
            'has_log': bool(e.itc_feature_name and e.task_id and e.itc_script_id),
            # 标记是否为重跑任务产生的记录（只有最新记录且来自重跑任务时才标记）
            'is_rerun': (e.id == executions[0].id and latest_execution_is_rerun) if executions else False
        } for e in executions]
    })


@app.route('/api/scripts/list')
def get_scripts_list():
    """获取脚本列表（支持多种筛选）- 优化版本"""
    version = request.args.get('version', 'V9')
    status = request.args.get('status')
    team = request.args.get('team')
    execution_type = request.args.get('execution_type')
    failure_category = request.args.get('failure_category')
    ng_analysis_status = request.args.get('ng_analysis_status')
    search = request.args.get('search', '').strip()  # 新增：搜索参数
    assignee = request.args.get('assignee', '').strip()  # 维护人过滤
    has_assignee = request.args.get('has_assignee', '')  # true/false/'' 用于过滤未指派
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    
    from sqlalchemy import func, and_, or_
    
    # 基础查询
    query = TestScript.query.filter_by(version=version)
    # 排除已删除的脚本
    query = query.filter(TestScript.svn_status != 'deleted')
    
    # 搜索筛选（模糊匹配脚本名称）
    if search:
        query = query.filter(TestScript.script_name.like(f'%{search}%'))
    
    # 维护人筛选（预计算分支 execution_type_ids 过滤同步生效）
    if has_assignee == 'false':
        query = query.filter(or_(TestScript.assignee.is_(None), TestScript.assignee == ''))
    elif assignee:
        query = query.filter(TestScript.assignee == assignee)
    
    # 状态筛选 - 支持新的ITC状态
    if status == 'all' or status == '':
        pass  # 不筛选
    elif status == 'notrun' or status == 'never_run':
        query = query.filter(or_(TestScript.status.is_(None), TestScript.status == ''))
    elif status in ['OK', 'NG', 'ERROR', 'NOT TEST', 'NOT SUPPORT']:
        query = query.filter_by(status=status)
    elif status == 'fail':
        # 兼容旧的fail状态，查询NG和ERROR
        query = query.filter(TestScript.status.in_(['NG', 'ERROR']))
    elif status == 'pass':
        # 兼容旧的pass状态，查询OK
        query = query.filter_by(status='OK')
    elif status:
        query = query.filter_by(status=status)
    
    # 小组筛选
    if team and team != 'N/A':
        query = query.filter_by(team_name=team)
    elif team == 'N/A':
        query = query.filter(TestScript.team_name.is_(None))
    
    # 失败分类筛选
    if failure_category:
        if failure_category == '未分类':
            query = query.filter(or_(TestScript.failure_category.is_(None), TestScript.failure_category == ''))
        else:
            query = query.filter_by(failure_category=failure_category)
    
    # 执行类型筛选 - 使用预计算表优化性能
    # 存储execution_type过滤结果，用于后续SQL查询
    execution_type_ids = None  # 存储符合条件的script_id列表
        
    if execution_type:
        from sqlalchemy import text as sql_text
            
        # 优先使用预计算表 script_stability_summary
        if execution_type in ['stable', 'frequent_fail', 'triple_fail']:
            # 使用预计算表查询，避免窗口函数全表扫描
            stability_sql = sql_text("""
                SELECT sss.script_id 
                FROM script_stability_summary sss
                JOIN test_scripts ts ON sss.script_id = ts.id
                WHERE ts.version = :version 
                  AND ts.svn_status != 'deleted'
            """)
                
            if execution_type == 'stable':
                stability_sql = sql_text("""
                    SELECT sss.script_id 
                    FROM script_stability_summary sss
                    JOIN test_scripts ts ON sss.script_id = ts.id
                    WHERE ts.version = :version 
                      AND ts.svn_status != 'deleted'
                      AND sss.is_stable = 1
                """)
            elif execution_type == 'frequent_fail':
                stability_sql = sql_text("""
                    SELECT sss.script_id 
                    FROM script_stability_summary sss
                    JOIN test_scripts ts ON sss.script_id = ts.id
                    WHERE ts.version = :version 
                      AND ts.svn_status != 'deleted'
                      AND sss.is_frequent_fail = 1
                """)
            elif execution_type == 'triple_fail':
                stability_sql = sql_text("""
                    SELECT sss.script_id 
                    FROM script_stability_summary sss
                    JOIN test_scripts ts ON sss.script_id = ts.id
                    WHERE ts.version = :version 
                      AND ts.svn_status != 'deleted'
                      AND sss.is_ng_script = 1
                """)
                
            result_proxy = db.session.execute(stability_sql, {'version': version})
            execution_type_ids = [row[0] for row in result_proxy]
                
            # 分页处理
            if execution_type_ids:
                start = (page - 1) * per_page
                end = start + per_page
                paged_ids = execution_type_ids[start:end]
                    
                scripts = query.filter(TestScript.id.in_(paged_ids)).all()
                script_dict = {s.id: s for s in scripts}
                filtered_scripts = [script_dict[sid] for sid in paged_ids if sid in script_dict]
                total = len(execution_type_ids)
            else:
                filtered_scripts = []
                total = 0
                
            return jsonify({
                'items': [{
                    'id': s.id,
                    'script_name': s.script_name,
                    'team_name': s.team_name,
                    'status': normalize_status(s.status),
                    'failure_category': s.failure_category,
                    'execution_count': s.execution_count or 0,
                    'needs_rerun': s.needs_rerun if hasattr(s, 'needs_rerun') else True,
                    'last_run': s.last_run.isoformat() if s.last_run else None,
                    'last_rerun_result': s.last_rerun_result,
                    'last_rerun_at': s.last_rerun_at.isoformat() if s.last_rerun_at else None,
                    'last_rerun_task_id': s.last_rerun_task_id,
                    'assignee': s.assignee or ''
                } for s in filtered_scripts],
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page if total > 0 else 0
            })
            
        # 以下类型仍使用原生SQL（预计算表未覆盖）
        if execution_type == 'always_pass':
            # 最近10次执行都通过
            subquery_sql = sql_text("""
                SELECT script_id FROM (
                    SELECT script_id, status,
                           ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                    FROM script_executions
                    WHERE status != 'NOT TEST' AND status IS NOT NULL
                ) ranked
                WHERE rn <= 10
                GROUP BY script_id
                HAVING COUNT(*) >= 10 AND SUM(CASE WHEN status NOT IN ('OK', 'pass') THEN 1 ELSE 0 END) = 0
            """)
            result_proxy = db.session.execute(subquery_sql)
            execution_type_ids = [row[0] for row in result_proxy]
            
        elif execution_type == 'always_fail':
            # 最近10次执行都失败
            subquery_sql = sql_text("""
                SELECT script_id FROM (
                    SELECT script_id, status,
                           ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                    FROM script_executions
                    WHERE status != 'NOT TEST' AND status IS NOT NULL
                ) ranked
                WHERE rn <= 10
                GROUP BY script_id
                HAVING COUNT(*) >= 10 AND SUM(CASE WHEN status IN ('OK', 'pass') THEN 1 ELSE 0 END) = 0
            """)
            result_proxy = db.session.execute(subquery_sql)
            execution_type_ids = [row[0] for row in result_proxy]
            
        elif execution_type == 'high_fail_rate':
            # 失败率>50%
            subquery_sql = sql_text("""
                SELECT script_id FROM script_executions
                WHERE status != 'NOT TEST' AND status IS NOT NULL
                GROUP BY script_id
                HAVING COUNT(*) > 0 AND SUM(CASE WHEN status IN ('NG', 'ERROR', 'fail', 'NOT SUPPORT') THEN 1 ELSE 0 END) / COUNT(*) > 0.5
            """)
            result_proxy = db.session.execute(subquery_sql)
            execution_type_ids = [row[0] for row in result_proxy]
        
    # execution_type_ids处理（非预计算类型）
    
    # 其他情况使用数据库分页 - MySQL兼容的排序
    # MySQL不支持NULLS LAST，使用CASE WHEN替代
    # 同时关联ng_analyses和ng_fixed表获取NG分析状态、分析责任人、修复方式
    # 【性能优化】移除first_fail_time子查询，改为对当前页单独查询
    from sqlalchemy import case, text
    
    # 使用原生SQL查询，关联NG分析信息
    scripts_sql = text("""
        SELECT 
            ts.id, ts.script_name, ts.team_name, ts.status, ts.failure_category,
            ts.execution_count, ts.needs_rerun, ts.last_run, ts.last_rerun_result,
            ts.last_rerun_at, ts.last_rerun_task_id, ts.assignee,
            -- NG分析状态（仅NG/ERROR状态脚本显示）
            CASE 
                WHEN ts.status NOT IN ('NG', 'ERROR') THEN NULL
                WHEN nf.id IS NOT NULL AND nf.gerrit_status IN ('merged', 'MERGED') THEN '已修复'
                WHEN nf.id IS NOT NULL THEN '修复中'
                WHEN na.id IS NOT NULL AND na.assignee IS NOT NULL AND na.assignee != '' THEN '已分析'
                WHEN na.id IS NOT NULL THEN '待分析'
                ELSE NULL
            END as ng_analysis_status,
            -- 分析责任人
            COALESCE(na.assignee, NULL) as ng_assignee,
            -- 修复方式
            COALESCE(nf.fix_type, NULL) as fix_type
        FROM test_scripts ts
        LEFT JOIN ng_analyses na ON na.script_id = ts.id AND na.version = ts.version
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id
        WHERE ts.version = :version AND ts.svn_status != 'deleted'
    """)
    
    # 构建WHERE条件
    where_conditions = []
    params = {'version': version, 'page': page, 'per_page': per_page}
    
    if search:
        where_conditions.append("ts.script_name LIKE :search")
        params['search'] = f'%{search}%'
    
    if status == 'all' or status == '':
        pass
    elif status == 'notrun' or status == 'never_run':
        where_conditions.append("(ts.status IS NULL OR ts.status = '')")
    elif status in ['OK', 'NG', 'ERROR', 'NOT TEST', 'NOT SUPPORT']:
        where_conditions.append("ts.status = :status")
        params['status'] = status
    elif status == 'fail':
        where_conditions.append("ts.status IN ('NG', 'ERROR')")
    elif status == 'pass':
        where_conditions.append("ts.status = 'OK'")
    elif status:
        where_conditions.append("ts.status = :status")
        params['status'] = status
    
    if team and team != 'N/A':
        where_conditions.append("ts.team_name = :team")
        params['team'] = team
    elif team == 'N/A':
        where_conditions.append("ts.team_name IS NULL")
    
    if failure_category:
        if failure_category == '未分类':
            where_conditions.append("(ts.failure_category IS NULL OR ts.failure_category = '')")
        else:
            where_conditions.append("ts.failure_category = :failure_category")
            params['failure_category'] = failure_category
    
    # 维护人过滤（未指派优先于具体维护人）
    if has_assignee == 'false':
        where_conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
    elif assignee:
        where_conditions.append("ts.assignee = :assignee")
        params['assignee'] = assignee
        
    # execution_type过滤：将过滤结果应用到SQL查询
    if execution_type_ids is not None:
        if len(execution_type_ids) > 0:
            where_conditions.append("ts.id IN :execution_type_ids")
            params['execution_type_ids'] = tuple(execution_type_ids) if len(execution_type_ids) > 1 else (execution_type_ids[0], execution_type_ids[0])
        else:
            # 没有符合条件的脚本，返回空结果
            where_conditions.append("ts.id IN (0)")  # 强制返回空结果
        
    # NG分析状态过滤（需要在子查询结果上过滤）
    ng_analysis_where = ""
    if ng_analysis_status:
        ng_analysis_where = " WHERE ng_analysis_status = :ng_analysis_status"
        params['ng_analysis_status'] = ng_analysis_status
        
    where_clause = " AND " + " AND " .join(where_conditions) if where_conditions else ""
        
    # 【性能优化】简化查询，减少子查询嵌套
    # 直接在主查询中添加WHERE条件和ORDER BY
    full_sql = text(f"""
        SELECT 
            ts.id, ts.script_name, ts.team_name, ts.status, ts.failure_category,
            ts.execution_count, ts.needs_rerun, ts.last_run, ts.last_rerun_result,
            ts.last_rerun_at, ts.last_rerun_task_id, ts.assignee,
            CASE 
                WHEN ts.status NOT IN ('NG', 'ERROR') THEN NULL
                WHEN nf.id IS NOT NULL AND nf.gerrit_status IN ('merged', 'MERGED') THEN '已修复'
                WHEN nf.id IS NOT NULL THEN '修复中'
                WHEN na.id IS NOT NULL AND na.assignee IS NOT NULL AND na.assignee != '' THEN '已分析'
                WHEN na.id IS NOT NULL THEN '待分析'
                ELSE NULL
            END as ng_analysis_status,
            COALESCE(na.assignee, NULL) as ng_assignee,
            COALESCE(nf.fix_type, NULL) as fix_type
        FROM test_scripts ts
        LEFT JOIN ng_analyses na ON na.script_id = ts.id AND na.version = ts.version
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id
        WHERE ts.version = :version AND ts.svn_status != 'deleted'
        {where_clause}
        ORDER BY CASE WHEN ts.last_run IS NULL THEN 1 ELSE 0 END, ts.last_run DESC
        LIMIT :per_page OFFSET :offset
    """)
    params['offset'] = (page - 1) * per_page
    
    # 计算总数 - 简化查询
    count_sql = text(f"""
        SELECT COUNT(*) FROM test_scripts ts
        WHERE ts.version = :version AND ts.svn_status != 'deleted'
        {where_clause}
    """)
    total = db.session.execute(count_sql, params).scalar() or 0
    
    # 执行查询
    results = db.session.execute(full_sql, params).all()
    
    # 【性能优化】批量查询当前页脚本的first_fail_time
    # 只对当前页的脚本查询，避免全表扫描
    script_ids = [row.id for row in results]
    first_fail_map = {}
    
    if script_ids:
        # 只查询NG/ERROR状态脚本的first_fail_time
        ng_error_ids = [row.id for row in results if row.status in ('NG', 'ERROR')]
        
        if ng_error_ids:
            first_fail_sql = text(f"""
                SELECT script_id, MIN(executed_at) as first_fail_time
                FROM (
                    SELECT script_id, executed_at, status,
                           ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                    FROM script_executions
                    WHERE script_id IN ({','.join(map(str, ng_error_ids))})
                      AND status != 'NOT TEST' AND status IS NOT NULL
                ) ranked
                WHERE rn <= 10 AND status IN ('NG', 'ERROR')
                GROUP BY script_id
            """)
            ff_results = db.session.execute(first_fail_sql).all()
            for ff_row in ff_results:
                first_fail_map[ff_row[0]] = ff_row[1]
    
    return jsonify({
        'items': [{
            'id': row.id,
            'script_name': row.script_name,
            'team_name': row.team_name,
            'status': normalize_status(row.status),
            'failure_category': row.failure_category,
            'execution_count': row.execution_count or 0,
            'needs_rerun': row.needs_rerun if row.needs_rerun else True,
            'last_run': row.last_run.isoformat() if row.last_run else None,
            'last_rerun_result': row.last_rerun_result,
            'last_rerun_at': row.last_rerun_at.isoformat() if row.last_rerun_at else None,
            'last_rerun_task_id': row.last_rerun_task_id,
            'ng_analysis_status': row.ng_analysis_status or '',
            'ng_assignee': row.ng_assignee or '',
            'fix_type': row.fix_type or '',
            'assignee': row.assignee or '',
            'first_fail_time': first_fail_map.get(row.id).isoformat() if first_fail_map.get(row.id) else None
        } for row in results],
        'total': int(total),
        'page': page,
        'per_page': per_page,
        'pages': (int(total) + per_page - 1) // per_page if total > 0 else 0
    })


@app.route('/api/scripts/<int:script_id>/assignee', methods=['PUT'])
def update_script_assignee(script_id):
    """更新脚本维护人"""
    try:
        data = request.json or {}
        assignee = (data.get('assignee') or '').strip()
        script = TestScript.query.get_or_404(script_id)
        script.assignee = assignee if assignee else None
        db.session.commit()
        return jsonify({'success': True, 'message': f'维护人已更新为: {assignee or "无"}', 'assignee': assignee})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scripts/<int:script_id>/needs-rerun', methods=['PUT'])
def update_script_needs_rerun(script_id):
    """更新脚本的需要重跑标志"""
    try:
        script = TestScript.query.get_or_404(script_id)
        
        data = request.get_json()
        needs_rerun = data.get('needs_rerun')
        
        if needs_rerun is None:
            return jsonify({'error': '缺少 needs_rerun 参数'}), 400
        
        script.needs_rerun = bool(needs_rerun)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'script_id': script_id,
            'needs_rerun': script.needs_rerun,
            'message': f'已{"启用" if script.needs_rerun else "禁用"}重跑'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/scripts/export')
def export_scripts_excel():
    """导出脚本列表为Excel文件"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from io import BytesIO
    from sqlalchemy import text
    
    # 获取筛选参数
    version = request.args.get('version', 'V9')
    status = request.args.get('status', '')
    team = request.args.get('team', '')
    execution_type = request.args.get('execution_type', '')
    failure_category = request.args.get('failure_category', '')
    ng_analysis_status = request.args.get('ng_analysis_status', '')
    search = request.args.get('search', '')
    assignee = request.args.get('assignee', '').strip()  # 维护人过滤
    has_assignee = request.args.get('has_assignee', '')  # true/false/''
    
    # 使用原生SQL查询，与list API相同的逻辑
    scripts_sql = text("""
        SELECT 
            ts.id, ts.script_name, ts.team_name, ts.status, ts.failure_category,
            ts.execution_count, ts.needs_rerun, ts.last_run, ts.last_rerun_result,
            ts.last_rerun_at, ts.last_rerun_task_id, ts.assignee,
            CASE 
                WHEN ts.status NOT IN ('NG', 'ERROR') THEN NULL
                WHEN nf.id IS NOT NULL AND nf.gerrit_status IN ('merged', 'MERGED') THEN '已修复'
                WHEN nf.id IS NOT NULL THEN '修复中'
                WHEN na.id IS NOT NULL AND na.assignee IS NOT NULL AND na.assignee != '' THEN '已分析'
                WHEN na.id IS NOT NULL THEN '待分析'
                ELSE NULL
            END as ng_analysis_status,
            COALESCE(na.assignee, NULL) as ng_assignee,
            COALESCE(nf.fix_type, NULL) as fix_type
        FROM test_scripts ts
        LEFT JOIN ng_analyses na ON na.script_id = ts.id AND na.version = ts.version
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id
        WHERE ts.version = :version AND ts.svn_status != 'deleted'
    """)
    
    # 构建WHERE条件
    where_conditions = []
    params = {'version': version}
    
    if search:
        where_conditions.append("ts.script_name LIKE :search")
        params['search'] = f'%{search}%'
    
    if status == 'all' or status == '':
        pass
    elif status == 'notrun' or status == 'never_run':
        where_conditions.append("(ts.status IS NULL OR ts.status = '')")
    elif status in ['OK', 'NG', 'ERROR', 'NOT TEST', 'NOT SUPPORT']:
        where_conditions.append("ts.status = :status")
        params['status'] = status
    elif status == 'fail':
        where_conditions.append("ts.status IN ('NG', 'ERROR')")
    elif status == 'pass':
        where_conditions.append("ts.status = 'OK'")
    elif status:
        where_conditions.append("ts.status = :status")
        params['status'] = status
    
    if team and team != 'N/A':
        where_conditions.append("ts.team_name = :team")
        params['team'] = team
    elif team == 'N/A':
        where_conditions.append("ts.team_name IS NULL")
    
    if failure_category:
        if failure_category == '未分类':
            where_conditions.append("(ts.failure_category IS NULL OR ts.failure_category = '')")
        else:
            where_conditions.append("ts.failure_category = :failure_category")
            params['failure_category'] = failure_category
    
    # 维护人过滤（未指派优先于具体维护人）
    if has_assignee == 'false':
        where_conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
    elif assignee:
        where_conditions.append("ts.assignee = :assignee")
        params['assignee'] = assignee
    
    # NG分析状态过滤（需要在子查询结果上过滤）
    ng_analysis_where = ""
    if ng_analysis_status:
        ng_analysis_where = " WHERE ng_analysis_status = :ng_analysis_status"
        params['ng_analysis_status'] = ng_analysis_status
    
    where_clause = " AND " + " AND ".join(where_conditions) if where_conditions else ""
    
    # 完整SQL
    full_sql = text(f"""
        SELECT * FROM (
            {scripts_sql.text}
            {where_clause}
        ) sub
        {ng_analysis_where}
        ORDER BY CASE WHEN last_run IS NULL THEN 1 ELSE 0 END, last_run DESC
    """)
    
    # 执行查询
    results = db.session.execute(full_sql, params).all()
    
    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "脚本列表"
    
    # 定义样式
    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_alignment = Alignment(horizontal='center', vertical='center')
    border = Side(border_style='thin', color='000000')
    cell_border = Border(left=border, right=border, top=border, bottom=border)
    
    # 表头
    headers = ['序号', '脚本名称', '小组', '状态', 'NG分析状态', '分析责任人', '修复方式', '失败分类', '执行次数', '需要重跑', '最后执行时间', '维护人']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = cell_border
    
    # 数据行
    for row_idx, row in enumerate(results, 2):
        ws.cell(row=row_idx, column=1, value=row_idx - 1).border = cell_border
        ws.cell(row=row_idx, column=2, value=row.script_name).border = cell_border
        ws.cell(row=row_idx, column=3, value=row.team_name or 'N/A').border = cell_border
        ws.cell(row=row_idx, column=4, value=normalize_status(row.status) or '从未执行').border = cell_border
        ws.cell(row=row_idx, column=5, value=row.ng_analysis_status or '-').border = cell_border
        ws.cell(row=row_idx, column=6, value=row.ng_assignee or '-').border = cell_border
        ws.cell(row=row_idx, column=7, value=row.fix_type or '-').border = cell_border
        ws.cell(row=row_idx, column=8, value=row.failure_category or '未分类').border = cell_border
        ws.cell(row=row_idx, column=9, value=row.execution_count or 0).border = cell_border
        ws.cell(row=row_idx, column=10, value='是' if row.needs_rerun else '否').border = cell_border
        last_run_str = row.last_run.strftime('%Y-%m-%d %H:%M:%S') if row.last_run else '未执行'
        ws.cell(row=row_idx, column=11, value=last_run_str).border = cell_border
        ws.cell(row=row_idx, column=12, value=row.assignee or '-').border = cell_border
    
    # 设置列宽
    ws.column_dimensions['A'].width = 6  # 序号
    ws.column_dimensions['B'].width = 50  # 脚本名称
    ws.column_dimensions['C'].width = 15  # 小组
    ws.column_dimensions['D'].width = 12  # 状态
    ws.column_dimensions['E'].width = 12  # NG分析状态
    ws.column_dimensions['F'].width = 12  # 分析责任人
    ws.column_dimensions['G'].width = 12  # 修复方式
    ws.column_dimensions['H'].width = 20  # 失败分类
    ws.column_dimensions['I'].width = 10  # 执行次数
    ws.column_dimensions['J'].width = 10  # 需要重跑
    ws.column_dimensions['K'].width = 20  # 最后执行时间
    ws.column_dimensions['L'].width = 15  # 维护人
    
    # 保存到BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    # 生成文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"scripts_{version}_{timestamp}.xlsx"
    
    # 返回文件
    from flask import send_file
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )


@app.route('/api/scripts/<int:script_id>/executions/<int:execution_id>/log')
def get_script_execution_log(script_id, execution_id):
    """获取脚本执行日志"""
    import base64
    import json
    import re
    
    execution = ScriptExecution.query.filter_by(
        id=execution_id,
        script_id=script_id
    ).first_or_404()
    
    # 获取脚本信息以判断脚本类型
    script = execution.script
    script_name = script.script_name if script else ''
    is_tcl_script = script_name.lower().endswith('.tcl')
    
    # 对于TCL脚本，直接使用itc_log_file字段的URL获取日志
    if is_tcl_script and execution.itc_log_file:
        try:
            # 如果URL不包含协议，添加http://前缀
            log_file_url = execution.itc_log_file
            if not log_file_url.startswith(('http://', 'https://')):
                log_file_url = 'http://' + log_file_url
            
            response = requests.get(log_file_url, timeout=30)
            
            if response.status_code == 200:
                # TCL脚本日志是XML格式，解析成结构化数据
                log_content = response.text
                log_entries = []
                
                try:
                    import xml.etree.ElementTree as ET
                    
                    # 解析XML
                    root = ET.fromstring(log_content)
                    
                    # 提取每条LOG记录
                    for log in root.findall('.//LOG'):
                        time_elem = log.find('TIME')
                        origin_elem = log.find('ORIGIN')
                        level_elem = log.find('LEVEL')
                        content_elem = log.find('CONTENT')
                        
                        # 提取内容
                        content_text = ''
                        content_type = content_elem.get('type') if content_elem is not None else 'text'
                        
                        if content_elem is not None:
                            if content_type == 'text':
                                # 纯文本内容
                                cdata = content_elem.find('.//CDATA')
                                if cdata is not None and cdata.text:
                                    content_text = cdata.text
                                elif content_elem.text:
                                    content_text = content_elem.text.strip()
                            elif content_type == 'custom':
                                # 自定义结构化内容
                                sections = []
                                for section in content_elem.findall('SECTION'):
                                    title_elem = section.find('TITLE')
                                    value_elem = section.find('VALUE')
                                    if title_elem is not None and value_elem is not None:
                                        title = title_elem.text or ''
                                        # 处理CDATA
                                        value_cdata = value_elem.find('.//CDATA')
                                        if value_cdata is not None and value_cdata.text:
                                            value = value_cdata.text
                                        else:
                                            value = value_elem.text or ''
                                        sections.append({'title': title, 'value': value})
                                
                                # 格式化为文本
                                content_text = '\n'.join([f"{s['title']}: {s['value']}" for s in sections])
                        
                        log_entries.append({
                            'time': time_elem.text if time_elem is not None else '',
                            'origin': origin_elem.text if origin_elem is not None else '',
                            'level': level_elem.text if level_elem is not None else '',
                            'content': content_text,
                            'content_type': content_type
                        })
                    
                    return jsonify({
                        'success': True,
                        'log_entries': log_entries,
                        'log_type': 'tcl_structured',
                        'log_file': log_file_url,
                        'script_type': 'tcl',
                        'execution_info': {
                            'script_name': script_name,
                            'status': execution.status,
                            'executed_at': execution.executed_at.isoformat() if execution.executed_at else None,
                            'execution_time': execution.execution_time,
                            'executor': execution.itc_executor,
                            'executor_ip': execution.itc_executor_ip
                        }
                    })
                    
                except Exception as xml_error:
                    # 如果XML解析失败，返回原始内容
                    app.logger.warning(f"XML解析失败: {xml_error}")
                    return jsonify({
                        'success': True,
                        'log_content': log_content,
                        'log_type': 'xml_raw',
                        'log_file': log_file_url,
                        'script_type': 'tcl',
                        'execution_info': {
                            'script_name': script_name,
                            'status': execution.status,
                            'executed_at': execution.executed_at.isoformat() if execution.executed_at else None,
                            'execution_time': execution.execution_time,
                            'executor': execution.itc_executor,
                            'executor_ip': execution.itc_executor_ip
                        }
                    })
            else:
                return jsonify({
                    'error': f'获取TCL日志失败: HTTP {response.status_code}',
                    'log_file': log_file_url
                }), 500
                
        except Exception as e:
            return jsonify({
                'error': f'获取TCL日志失败: {str(e)}',
                'log_file': execution.itc_log_file
            }), 500
    
    # 对于Python脚本，使用原有的API方式
    # 检查是否有ITC日志信息
    if not execution.itc_feature_name or not execution.task_id or not execution.itc_script_id:
        return jsonify({'error': '缺少日志查询所需信息'}), 400
    
    try:
        # 调用ITC日志API
        log_url = 'http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/log'
        params = {
            'module': execution.itc_feature_name,
            'taskId': execution.task_id,
            'scriptIds': execution.itc_script_id
        }
        
        response = requests.get(log_url, params=params, timeout=30)
        
        if response.status_code == 200:
            log_content = ''
            log_type = 'text'
            
            try:
                # 尝试解析为JSON
                json_data = response.json()
                
                # 递归解码JSON中的base64字段
                def decode_base64_in_json(obj):
                    """递归解码JSON中的base64编码字段"""
                    if isinstance(obj, dict):
                        result = {}
                        for key, value in obj.items():
                            result[key] = decode_base64_in_json(value)
                        return result
                    elif isinstance(obj, list):
                        # 列表也需要递归处理每个元素
                        return [decode_base64_in_json(item) for item in obj]
                    elif isinstance(obj, str):
                        # 检查是否是特殊格式的base64字段
                        # 格式: _HTML:b'...', _CMD:b'...', _JSON:b'...', _LINK:...
                        # 使用更准确的base64字符集匹配
                        match = re.match(r'_(HTML|CMD|JSON|LINK):b?[\'"]([A-Za-z0-9+/=]+)[\'"]', obj)
                        if match:
                            field_type, encoded_data = match.groups()
                            try:
                                # 尝试多种编码方式解码
                                try:
                                    decoded = base64.b64decode(encoded_data).decode('utf-8')
                                except UnicodeDecodeError:
                                    try:
                                        decoded = base64.b64decode(encoded_data).decode('gbk')
                                    except:
                                        decoded = base64.b64decode(encoded_data).decode('utf-8', errors='replace')
                                return f"[{field_type}] {decoded}"
                            except Exception as e:
                                print(f"Base64解码失败: {e}")
                                return obj
                        return obj
                    else:
                        return obj
                
                # 解码JSON数据
                decoded_json = decode_base64_in_json(json_data)
                
                # 处理不同的返回格式
                if isinstance(decoded_json, list):
                    # 如果是列表，转换为字符串（已经解码过了）
                    log_content = '\n'.join(str(item) for item in decoded_json)
                    log_type = 'text'
                elif isinstance(decoded_json, str):
                    # 如果是字符串，直接使用
                    log_content = decoded_json
                    log_type = 'text'
                else:
                    # 字典格式，美化JSON输出
                    log_content = json.dumps(decoded_json, indent=2, ensure_ascii=False)
                    log_type = 'json'
                        
            except json.JSONDecodeError:
                # 不是JSON，尝试直接base64解码
                try:
                    # 尝试多种编码方式
                    try:
                        decoded = base64.b64decode(response.text).decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            decoded = base64.b64decode(response.text).decode('gbk')
                        except:
                            decoded = base64.b64decode(response.text).decode('utf-8', errors='replace')
                    log_content = decoded
                    log_type = 'decoded'
                except:
                    # 如果base64解码失败，直接使用原文
                    # 尝试多种编码方式读取
                    try:
                        log_content = response.content.decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            log_content = response.content.decode('gbk')
                        except:
                            log_content = response.text
                    log_type = 'text'
            
            return jsonify({
                'success': True,
                'log_content': log_content,
                'log_type': log_type,
                'log_file': execution.itc_log_file,
                'script_type': 'python',
                'execution_info': {
                    'script_name': script_name,
                    'status': execution.status,
                    'executed_at': execution.executed_at.isoformat() if execution.executed_at else None,
                    'execution_time': execution.execution_time,
                    'executor': execution.itc_executor,
                    'executor_ip': execution.itc_executor_ip
                }
            })
        else:
            return jsonify({
                'error': f'获取日志失败: HTTP {response.status_code}',
                'log_file': execution.itc_log_file
            }), 500
            
    except Exception as e:
        return jsonify({
            'error': f'获取日志失败: {str(e)}',
            'log_file': execution.itc_log_file
        }), 500

@app.route('/api/scripts/<int:script_id>/executions')
def get_script_executions(script_id):
    """获取脚本执行历史"""
    limit = request.args.get('limit', 20, type=int)
    executions = ScriptExecution.query.filter_by(script_id=script_id)\
        .order_by(ScriptExecution.executed_at.desc()).limit(limit).all()
    
    return jsonify([{
        'id': e.id,
        'status': e.status,
        'execution_time': e.execution_time,
        'error_message': e.error_message,
        'failure_category': e.failure_category,
        'task_id': e.task_id,
        'test_env_ip': e.test_env_ip,
        'executed_at': e.executed_at.isoformat() if e.executed_at else None,
        # ITC详细信息
        'itc_script_id': e.itc_script_id,
        'itc_feature_name': e.itc_feature_name,
        'itc_log_file': e.itc_log_file,
        'itc_executor': e.itc_executor,
        'itc_executor_ip': e.itc_executor_ip,
        'has_log': bool(e.itc_feature_name and e.task_id and e.itc_script_id)
    } for e in executions])

@app.route('/api/scripts/<int:script_id>/executions/<int:execution_id>/debug-files')
def get_debug_files(script_id, execution_id):
    """获取脚本和topo文件内容用于调试"""
    import subprocess
    import os
    
    # SVN命令路径配置
    # 优先使用系统PATH中的svn，如果找不到则使用SlikSvn的完整路径
    SVN_COMMAND = 'svn'
    SLIKSVN_PATH = r'C:\Program Files\SlikSvn\bin\svn.exe'
    
    # 检查svn命令是否可用
    try:
        subprocess.run([SVN_COMMAND, '--version'], capture_output=True, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        # 如果系统PATH中没有svn，尝试使用SlikSvn
        if os.path.exists(SLIKSVN_PATH):
            SVN_COMMAND = SLIKSVN_PATH
            print(f"使用SlikSvn: {SLIKSVN_PATH}")
        else:
            print(f"警告: 找不到SVN命令行工具")
    
    execution = ScriptExecution.query.filter_by(
        id=execution_id,
        script_id=script_id
    ).first_or_404()
    
    script = execution.script
    if not script:
        return jsonify({'success': False, 'error': '脚本不存在'}), 404
    
    result = {
        'success': True,
        'script_content': None,
        'script_file': None,
        'topo_content': None,
        'topo_file': None
    }
    
    try:
        print(f"\n{'='*80}")
        print(f"获取调试文件: {script.script_name}")
        print(f"脚本路径: {script.script_path}")
        print(f"{'='*80}\n")
        
        # 方法1: 从SVN获取脚本内容
        if script.script_path and ('svn' in script.script_path.lower() or script.script_path.startswith('http://')):
            print(f"从SVN获取脚本内容...")
            
            # 尝试方法1a: 使用svn命令行工具
            try:
                cmd = [
                    SVN_COMMAND, 'cat', script.script_path,
                    '--username', 'l18630',
                    '--password', 'fkubth)0',
                    '--non-interactive',
                    '--trust-server-cert-failures=unknown-ca'
                ]
                
                svn_result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    encoding='utf-8',
                    errors='ignore'
                )
                
                if svn_result.returncode == 0 and svn_result.stdout:
                    result['script_content'] = svn_result.stdout
                    result['script_file'] = script.script_name
                    print(f"✓ 从SVN命令行获取脚本成功，大小: {len(svn_result.stdout)} 字节")
                else:
                    print(f"✗ SVN命令行失败: {svn_result.stderr}")
                    raise Exception("SVN命令行不可用")
            except Exception as e:
                print(f"✗ SVN命令行异常: {e}")
                
                # 尝试方法1b: 使用HTTP直接访问SVN
                try:
                    print(f"尝试通过HTTP直接访问SVN...")
                    from requests.auth import HTTPBasicAuth
                    
                    response = requests.get(
                        script.script_path,
                        auth=HTTPBasicAuth('l18630', 'fkubth)0'),
                        timeout=30,
                        verify=False
                    )
                    
                    if response.status_code == 200:
                        result['script_content'] = response.text
                        result['script_file'] = script.script_name
                        print(f"✓ 通过HTTP获取脚本成功，大小: {len(response.text)} 字节")
                    else:
                        print(f"✗ HTTP访问失败: {response.status_code}")
                except Exception as http_error:
                    print(f"✗ HTTP访问异常: {http_error}")
        
        # 方法2: 如果SVN失败，尝试从ITC获取
        if not result['script_content'] and execution.itc_feature_name and execution.task_id and execution.itc_script_id:
            print(f"从ITC获取脚本内容...")
            try:
                itc_script_url = f"http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/script/detail?taskId={execution.task_id}&scriptId={execution.itc_script_id}"
                
                response = requests.get(itc_script_url, timeout=30)
                if response.status_code == 200:
                    script_detail = response.json()
                    
                    script_content_url = script_detail.get('scriptContentUrl') or script_detail.get('scriptUrl')
                    if script_content_url:
                        if not script_content_url.startswith(('http://', 'https://')):
                            script_content_url = 'http://' + script_content_url
                        
                        script_response = requests.get(script_content_url, timeout=30)
                        if script_response.status_code == 200:
                            result['script_content'] = script_response.text
                            result['script_file'] = script.script_name
                            print(f"✓ 从ITC获取脚本成功，大小: {len(script_response.text)} 字节")
            except Exception as e:
                print(f"✗ ITC获取异常: {e}")
        
        # 获取topo文件
        # 尝试从脚本路径推断topo文件路径
        if script.script_path and result['script_content']:
            print(f"查找topo文件...")
            try:
                # topo文件通常在脚本同目录或上级目录
                script_dir = '/'.join(script.script_path.rsplit('/', 1)[:-1])
                
                # 尝试几个可能的topo文件名
                possible_topo_names = ['default.topox', 'topo.topox', 'topology.topox']
                
                for topo_name in possible_topo_names:
                    topo_path = f"{script_dir}/{topo_name}"
                    print(f"  尝试: {topo_path}")
                    
                    # 尝试方法1: SVN命令行
                    try:
                        cmd = [
                            SVN_COMMAND, 'cat', topo_path,
                            '--username', 'l18630',
                            '--password', 'fkubth)0',
                            '--non-interactive',
                            '--trust-server-cert-failures=unknown-ca'
                        ]
                        
                        topo_result = subprocess.run(
                            cmd,
                            capture_output=True,
                            text=True,
                            timeout=30,
                            encoding='utf-8',
                            errors='ignore'
                        )
                        
                        if topo_result.returncode == 0 and topo_result.stdout:
                            result['topo_content'] = topo_result.stdout
                            result['topo_file'] = topo_name
                            print(f"✓ 找到topo文件: {topo_name}，大小: {len(topo_result.stdout)} 字节")
                            break
                    except:
                        pass
                    
                    # 尝试方法2: HTTP直接访问
                    if not result['topo_content']:
                        try:
                            from requests.auth import HTTPBasicAuth
                            
                            response = requests.get(
                                topo_path,
                                auth=HTTPBasicAuth('l18630', 'fkubth)0'),
                                timeout=30,
                                verify=False
                            )
                            
                            if response.status_code == 200:
                                result['topo_content'] = response.text
                                result['topo_file'] = topo_name
                                print(f"✓ 通过HTTP找到topo文件: {topo_name}，大小: {len(response.text)} 字节")
                                break
                        except:
                            continue
            except Exception as e:
                print(f"✗ 查找topo文件异常: {e}")
        
        # 如果还是没有获取到脚本内容，使用占位符
        if not result['script_content']:
            result['script_content'] = f"# 脚本: {script.script_name}\n# 无法从SVN或ITC获取脚本内容\n# 脚本路径: {script.script_path}\n"
            result['script_file'] = script.script_name
            print(f"⚠ 使用占位符内容")
        
        # 如果没有topo文件，创建空模板
        if not result['topo_file']:
            result['topo_file'] = 'default.topox'
        
        if not result['topo_content']:
            result['topo_content'] = '<?xml version="1.0" encoding="UTF-8"?>\n<topology>\n  <!-- Topo文件内容 -->\n</topology>'
            print(f"⚠ 使用topo占位符")
        
        print(f"\n{'='*80}")
        print(f"获取完成:")
        print(f"  脚本: {result['script_file']} ({len(result['script_content'])} 字节)")
        print(f"  Topo: {result['topo_file']} ({len(result['topo_content'])} 字节)")
        print(f"{'='*80}\n")
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'获取调试文件失败: {str(e)}'
        }), 500

@app.route('/api/workbench/upload', methods=['POST'])
def upload_to_workbench():
    """
    代理接口：上传文件到工作台
    避免前端CORS问题
    """
    try:
        data = request.json
        workbench_url = data.get('workbench_url')
        files = data.get('files', [])  # [{content, path, encoding}]
        
        if not workbench_url:
            return jsonify({'success': False, 'error': '缺少工作台地址'}), 400
        
        if not files:
            return jsonify({'success': False, 'error': '没有要上传的文件'}), 400
        
        # 构建write接口URL - 使用正确的API路径
        write_api_url = workbench_url.rstrip('/') + '/api/v1/files/write'
        
        print(f"代理上传到工作台: {write_api_url}")
        print(f"HTTP方法: POST")
        print(f"文件数量: {len(files)}")
        
        # 上传每个文件
        results = []
        for file_info in files:
            file_path = file_info.get('path')
            file_content = file_info.get('content')
            file_encoding = file_info.get('encoding', 'utf8')
            
            if not file_path or not file_content:
                results.append({
                    'path': file_path or 'unknown',
                    'success': False,
                    'error': '文件路径或内容为空'
                })
                continue
            
            payload = {
                'content': file_content,
                'path': file_path,
                'encoding': 'utf-8'  # 使用 utf-8 而不是 utf8
            }
            
            print(f"上传文件: {file_path} (大小: {len(file_content)} 字节)")
            print(f"Payload: {payload.keys()}")
            
            try:
                # 使用POST方法发送请求到工作台
                # 禁用SSL证书验证（适用于内部自签名证书）
                response = requests.post(
                    write_api_url,
                    json=payload,
                    headers={
                        'Content-Type': 'application/json',
                        'Accept': 'application/json'
                    },
                    timeout=30,
                    verify=False
                )
                
                print(f"工作台响应: {response.status_code}")
                print(f"响应内容: {response.text[:200] if response.text else 'empty'}")
                
                if response.status_code == 200:
                    results.append({
                        'path': file_path,
                        'success': True,
                        'response': response.json() if response.text else {}
                    })
                else:
                    results.append({
                        'path': file_path,
                        'success': False,
                        'error': f'HTTP {response.status_code}: {response.text}'
                    })
                    
            except requests.exceptions.RequestException as e:
                print(f"上传失败: {e}")
                results.append({
                    'path': file_path,
                    'success': False,
                    'error': str(e)
                })
        
        # 检查是否所有文件都上传成功
        all_success = all(r['success'] for r in results)
        
        return jsonify({
            'success': all_success,
            'results': results,
            'message': f"成功上传 {sum(1 for r in results if r['success'])}/{len(results)} 个文件"
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'上传失败: {str(e)}'
        }), 500

@app.route('/api/execute-itc', methods=['POST'])
def execute_itc():
    """执行ITC任务"""
    data = request.json
    script_ids = data.get('script_ids', [])
    point_ids = data.get('point_ids', [])
    spec_ids = data.get('spec_ids', [])
    
    # 收集所有需要执行的脚本
    all_script_ids = set(script_ids)
    
    # 从测试点获取脚本
    if point_ids:
        for point_id in point_ids:
            point = db.session.get(TestPoint, point_id)
            if point:
                all_script_ids.update([s.id for s in point.scripts])
    
    # 从规格点获取脚本
    if spec_ids:
        for spec_id in spec_ids:
            spec = db.session.get(Specification, spec_id)
            if spec:
                for point in spec.test_points:
                    all_script_ids.update([s.id for s in point.scripts])
    
    if not all_script_ids:
        return jsonify({'error': '没有可执行的脚本'}), 400
    
    # 获取脚本信息
    scripts = TestScript.query.filter(TestScript.id.in_(all_script_ids)).all()
    script_paths = [s.script_path for s in scripts if s.script_path]
    
    # 调用ITC接口
    try:
        response = requests.post(
            Config.ITC_API_URL,
            json={'scripts': script_paths},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            task_id = result.get('task_id', f'TASK-{datetime.now().strftime("%Y%m%d%H%M%S")}')
            
            # 保存任务记录
            task = ITCTask(
                task_id=task_id,
                version=scripts[0].version if scripts else 'V9',
                status='pending',
                total_scripts=len(all_script_ids)
            )
            db.session.add(task)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'task_id': task_id,
                'total_scripts': len(all_script_ids)
            })
        else:
            return jsonify({'error': 'ITC接口调用失败'}), 500
    except Exception as e:
        # 如果ITC接口不可用，返回模拟的任务号
        task_id = f'TASK-{datetime.now().strftime("%Y%m%d%H%M%S")}'
        task = ITCTask(
            task_id=task_id,
            version=scripts[0].version if scripts else 'V9',
            status='pending',
            total_scripts=len(all_script_ids)
        )
        db.session.add(task)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'total_scripts': len(all_script_ids),
            'note': '演示模式：ITC接口未配置'
        })

@app.route('/api/ng-analysis')
def get_ng_analysis():
    """获取NG情况分析 - 待分析列表（性能优化版）
    
    使用单个JOIN查询替代多次独立查询，数据库层面分页
    """
    try:
        version = request.args.get('version', 'V9')
        search = request.args.get('search', '').strip()
        team = request.args.get('team', '').strip()
        min_fail_rate = request.args.get('min_fail_rate', '', type=str).strip()
        exclude_analyzed = request.args.get('exclude_analyzed', 'true').lower() == 'true'
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 30, type=int)
        # 维护人过滤参数
        assignee = request.args.get('assignee', '').strip()
        has_assignee = request.args.get('has_assignee', '')  # true/false/'' 用于过滤未指派

        from sqlalchemy import text
        from collections import defaultdict

        # 构建WHERE条件
        where_conditions = [
            "ts.version = :version",
            "ts.svn_status = 'active'",
            "ts.status IN ('NG', 'ERROR')"
        ]
        params = {'version': version}

        # 排除已分析的（有assignee的）
        if exclude_analyzed:
            where_conditions.append("NOT EXISTS (SELECT 1 FROM ng_analyses na WHERE na.script_id = ts.id AND na.assignee IS NOT NULL AND na.assignee != '')")

        # 搜索筛选
        if search:
            where_conditions.append("ts.script_name LIKE :search")
            params['search'] = f'%{search}%'

        # 小组筛选
        if team:
            where_conditions.append("ts.team_name = :team")
            params['team'] = team

        # 维护人过滤（未指派优先于具体维护人）
        if has_assignee == 'false':
            where_conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
        elif assignee:
            where_conditions.append("ts.assignee = :assignee")
            params['assignee'] = assignee

        where_clause = " AND " .join(where_conditions)

        # 通过率筛选条件
        pass_rate_filter = ""
        if min_fail_rate:
            try:
                min_rate_val = float(min_fail_rate) * 100
                # 筛选通过率低于阈值的脚本（待分析通常是低通过率）
                pass_rate_filter = f" AND (stats.ok_count * 100.0 / NULLIF(stats.total_count, 0) < {min_rate_val} OR stats.total_count = 0)"
            except:
                pass

        # 单次查询获取总数和脚本信息+通过率统计
        # 使用子查询预计算通过率，避免在主查询中重复计算
        count_sql = text(f"""
            SELECT COUNT(*)
            FROM test_scripts ts
            LEFT JOIN (
                SELECT script_id,
                       SUM(CASE WHEN status != 'NOT TEST' AND status IS NOT NULL THEN 1 ELSE 0 END) as total_count,
                       SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                       SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as fail_count
                FROM script_executions
                GROUP BY script_id
            ) stats ON ts.id = stats.script_id
            WHERE {where_clause}{pass_rate_filter}
        """)
        total = db.session.execute(count_sql, params).scalar() or 0

        if total == 0:
            return jsonify({'items': [], 'total': 0, 'page': page, 'per_page': per_page, 'pages': 0})

        total_pages = max(1, (total + per_page - 1) // per_page)

        # 查询脚本列表（数据库层面分页）
        offset = (page - 1) * per_page
        params['limit'] = per_page
        params['offset'] = offset

        list_sql = text(f"""
            SELECT ts.id as script_id, ts.script_name, ts.status, ts.error_message,
                   ts.failure_category, ts.team_name, ts.last_run, ts.point_id, ts.assignee,
                   stats.total_count, stats.ok_count, stats.fail_count,
                   ROUND(stats.ok_count * 100.0 / NULLIF(stats.total_count, 0), 1) as pass_rate
            FROM test_scripts ts
            LEFT JOIN (
                SELECT script_id,
                       SUM(CASE WHEN status != 'NOT TEST' AND status IS NOT NULL THEN 1 ELSE 0 END) as total_count,
                       SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                       SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as fail_count
                FROM script_executions
                GROUP BY script_id
            ) stats ON ts.id = stats.script_id
            WHERE {where_clause}{pass_rate_filter}
            ORDER BY pass_rate ASC, ts.last_run DESC
            LIMIT :limit OFFSET :offset
        """)

        rows = list(db.session.execute(list_sql, params))

        if not rows:
            return jsonify({'items': [], 'total': total, 'page': page, 'per_page': per_page, 'pages': total_pages})

        # 提取当前页的脚本ID
        page_script_ids = [row.script_id for row in rows]

        # 批量查询最近3次执行状态（使用子查询替代ROW_NUMBER，更高效）
        recent_sql = text("""
            SELECT se1.script_id, se1.status
            FROM script_executions se1
            WHERE se1.script_id IN :ids
              AND se1.status != 'NOT TEST'
              AND se1.status IS NOT NULL
              AND se1.executed_at >= COALESCE(
                  (SELECT MAX(se2.executed_at) FROM script_executions se2 
                   WHERE se2.script_id = se1.script_id AND se2.status != 'NOT TEST' AND se2.status IS NOT NULL
                   AND se2.executed_at < se1.executed_at LIMIT 2 OFFSET 0),
                  '1970-01-01'
              )
            ORDER BY se1.script_id, se1.executed_at DESC
        """)
        recent_result = db.session.execute(recent_sql, {'ids': tuple(page_script_ids)})
        exec_map = defaultdict(list)
        for row in recent_result:
            if len(exec_map[row.script_id]) < 3:
                exec_map[row.script_id].append(row.status)

        # 批量查询itc_script_id
        itc_sql = text("""
            SELECT script_id, itc_script_id FROM script_executions
            WHERE script_id IN :ids AND itc_script_id IS NOT NULL
            ORDER BY script_id, executed_at DESC
        """)
        itc_result = db.session.execute(itc_sql, {'ids': tuple(page_script_ids)})
        latest_itc_script_ids = {}
        for row in itc_result:
            if row.script_id not in latest_itc_script_ids:  # 只取第一条（最新的）
                latest_itc_script_ids[row.script_id] = row.itc_script_id

        # 批量查询AI分析结果
        ai_analysis_map = {}
        if page_script_ids:
            ai_sql = text("""
                SELECT script_id, category, reason, confidence, analyzed_at
                FROM ai_analysis_results
                WHERE script_id IN :ids AND status = 'completed'
            """)
            ai_result = db.session.execute(ai_sql, {'ids': tuple(page_script_ids)})
            for row in ai_result:
                ai_analysis_map[row.script_id] = {
                    'ai_category': row.category,
                    'ai_reason': row.reason,
                    'ai_confidence': row.confidence,
                    'ai_analyzed_at': row.analyzed_at.isoformat() if row.analyzed_at else None
                }

        # 批量查询测试点和规格点
        test_point_ids = [row.point_id for row in rows if row.point_id]
        test_point_dict = {}
        spec_dict = {}
        if test_point_ids:
            tp_result = db.session.execute(
                text("SELECT id, point_name, spec_id FROM test_points WHERE id IN :ids"),
                {'ids': tuple(test_point_ids)}
            )
            for row in tp_result:
                test_point_dict[row.id] = {'name': row.point_name, 'spec_id': row.spec_id}

            spec_ids = [row.spec_id for row in tp_result if row.spec_id]
            if spec_ids:
                spec_result = db.session.execute(
                    text("SELECT id, spec_name FROM specifications WHERE id IN :ids"),
                    {'ids': tuple(spec_ids)}
                )
                for row in spec_result:
                    spec_dict[row.id] = row.spec_name

        # 组装最终结果
        result = []
        for row in rows:
            pass_rate = row.pass_rate or 0
            tp_info = None
            if row.point_id and row.point_id in test_point_dict:
                tp = test_point_dict[row.point_id]
                tp_info = {
                    'id': row.point_id,
                    'name': tp['name'],
                    'spec_id': tp['spec_id'],
                    'spec_name': spec_dict.get(tp['spec_id']) if tp['spec_id'] else None
                }

            ai_info = ai_analysis_map.get(row.script_id, {})

            result.append({
                'script_id': row.script_id,
                'script_name': row.script_name,
                'status': row.status,
                'error_message': row.error_message,
                'failure_category': row.failure_category,
                'team_name': row.team_name,
                'assignee': row.assignee or '',  # 脚本维护人
                'last_run': row.last_run.isoformat() if row.last_run else None,
                'point_id': row.point_id,
                'pass_rate': pass_rate,
                'fail_rate': 100 - pass_rate,
                'recent_fail_count': row.fail_count or 0,
                'itc_script_id': latest_itc_script_ids.get(row.script_id),
                'recent_executions': exec_map.get(row.script_id, []),
                'test_point': tp_info,
                'ai_category': ai_info.get('ai_category'),
                'ai_reason': ai_info.get('ai_reason'),
                'ai_confidence': ai_info.get('ai_confidence'),
                'ai_analyzed_at': ai_info.get('ai_analyzed_at')
            })

        return jsonify({
            'items': result,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': total_pages
        })
    except Exception as e:
        import logging
        logging.error(f"get_ng_analysis error: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return jsonify({'items': [], 'total': 0, 'page': 1, 'per_page': 100, 'pages': 1, 'error': str(e)}), 500


@app.route('/api/ng-analysis/teams')
def get_ng_analysis_teams():
    """获取该版本下所有小组列表（用于NG分析页小组过滤）- 只统计active状态"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    teams_sql = text("""
        SELECT DISTINCT team_name FROM test_scripts
        WHERE version = :v AND svn_status = 'active' AND team_name IS NOT NULL AND team_name != ''
        ORDER BY team_name
    """)
    result_proxy = db.session.execute(teams_sql, {'v': version})
    return jsonify([row[0] for row in result_proxy])


@app.route('/api/scripts/assignees')
def get_scripts_assignees():
    """获取该版本下所有脚本维护人列表（用于脚本列表页/任务管理页维护人过滤）- 只统计active状态"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    assignees_sql = text("""
        SELECT DISTINCT assignee FROM test_scripts
        WHERE version = :v AND svn_status = 'active' AND assignee IS NOT NULL AND assignee != ''
        ORDER BY assignee
    """)
    result_proxy = db.session.execute(assignees_sql, {'v': version})
    return jsonify([row[0] for row in result_proxy])


@app.route('/api/failure-categories')
def get_failure_categories():
    """获取失败原因分类统计 - 基于NGAnalysis表已分析的category_name"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    
    # 从NGAnalysis表统计各原因分类的数量 - 只统计active状态
    category_sql = text("""
        SELECT na.category_name, COUNT(*) as count
        FROM ng_analyses na
        JOIN test_scripts ts ON na.script_id = ts.id
        WHERE ts.version = :v AND ts.svn_status = 'active'
          AND na.category_name IS NOT NULL AND na.category_name != ''
        GROUP BY na.category_name
        ORDER BY count DESC
    """)
    
    result_proxy = db.session.execute(category_sql, {'v': version})
    result = [{'code': row.category_name, 'name': row.category_name, 'count': row.count} 
              for row in result_proxy if row.count > 0]
    
    return jsonify(result)

@app.route('/script/<int:script_id>')
def script_detail(script_id):
    """脚本详情页面"""
    return render_template('script_detail.html', script_id=script_id)

@app.route('/coverage')
def coverage_detail():
    """覆盖率详情页面"""
    return render_template('coverage_detail.html')


# ==================== NG分析管理API ====================

@app.route('/api/ng-analysis/categories')
def get_ng_analysis_categories():
    """获取NG分析原因分类列表"""
    categories = NGAnalysisCategory.query.filter_by(is_active=True).order_by(NGAnalysisCategory.sort_order).all()
    
    # 如果没有分类，添加默认分类
    if not categories:
        default_categories = [
            {'name': '脚本代码问题', 'description': '脚本自身逻辑或代码错误', 'is_system': True, 'sort_order': 1},
            {'name': '环境问题', 'description': '测试环境配置或资源问题', 'is_system': True, 'sort_order': 2},
            {'name': '用例设计问题', 'description': '测试用例设计不合理', 'is_system': True, 'sort_order': 3},
            {'name': '被测功能问题', 'description': '被测功能本身存在Bug', 'is_system': True, 'sort_order': 4},
            {'name': '数据问题', 'description': '测试数据配置或准备问题', 'is_system': True, 'sort_order': 5},
            {'name': '依赖问题', 'description': '外部依赖服务或模块问题', 'is_system': True, 'sort_order': 6},
            {'name': '超时问题', 'description': '执行超时导致的失败', 'is_system': True, 'sort_order': 7},
            {'name': '其他', 'description': '其他原因', 'is_system': True, 'sort_order': 99},
        ]
        for cat_data in default_categories:
            cat = NGAnalysisCategory(**cat_data)
            db.session.add(cat)
        db.session.commit()
        categories = NGAnalysisCategory.query.filter_by(is_active=True).order_by(NGAnalysisCategory.sort_order).all()
    
    return jsonify([{
        'id': c.id,
        'name': c.name,
        'description': c.description,
        'is_system': c.is_system
    } for c in categories])


@app.route('/api/ng-analysis/categories', methods=['POST'])
def create_ng_analysis_category():
    """新增自定义NG分析原因分类"""
    data = request.json
    name = data.get('name', '').strip()
    
    if not name:
        return jsonify({'success': False, 'message': '分类名称不能为空'}), 400
    
    # 检查是否已存在
    existing = NGAnalysisCategory.query.filter_by(name=name).first()
    if existing:
        return jsonify({'success': False, 'message': '分类名称已存在'}), 400
    
    category = NGAnalysisCategory(
        name=name,
        description=data.get('description', ''),
        is_system=False,
        sort_order=data.get('sort_order', 50)
    )
    db.session.add(category)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'category': {
            'id': category.id,
            'name': category.name,
            'description': category.description
        }
    })



# NG分析导出导入API代码片段
# 此文件仅用于保存代码，需要合并到app.py中

@app.route('/api/ng-analysis/export')
def export_ng_analysis_excel():
    """导出NG分析待分析列表为Excel"""
    try:
        version = request.args.get('version', 'V9')
        search = request.args.get('search', '').strip()
        team = request.args.get('team', '').strip()
        category = request.args.get('category', '').strip()
        min_fail_rate = request.args.get('min_fail_rate', '', type=str).strip()
        exclude_analyzed = request.args.get('exclude_analyzed', 'true').lower() == 'true'
        
        from sqlalchemy import text
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from datetime import datetime
        
        # 构建WHERE条件 - 与待分析列表相同逻辑
        where_conditions = [
            "ts.version = :version",
            "ts.svn_status = 'active'",
            "ts.status IN ('NG', 'ERROR')"
        ]
        params = {'version': version}
        
        # 排除已分析的（有assignee的）
        if exclude_analyzed:
            where_conditions.append("NOT EXISTS (SELECT 1 FROM ng_analyses na WHERE na.script_id = ts.id AND na.assignee IS NOT NULL AND na.assignee != '')")
        
        # 搜索筛选
        if search:
            where_conditions.append("ts.script_name LIKE :search")
            params['search'] = f'%{search}%'
        
        # 小组筛选
        if team:
            where_conditions.append("ts.team_name = :team")
            params['team'] = team
        
        # 原因分类筛选
        if category:
            where_conditions.append("(SELECT na.category_name FROM ng_analyses na WHERE na.script_id = ts.id AND na.version = ts.version ORDER BY na.analyzed_at DESC LIMIT 1) = :category")
            params['category'] = category
        
        where_clause = " AND ".join(where_conditions)
        
        # 通过率筛选条件
        pass_rate_filter = ""
        if min_fail_rate:
            try:
                min_rate_val = float(min_fail_rate) * 100
                pass_rate_filter = f" AND (stats.ok_count * 100.0 / NULLIF(stats.total_count, 0) < {min_rate_val} OR stats.total_count = 0)"
            except:
                pass
        
        # 查询所有符合条件的脚本（不分页）
        list_sql = text(f"""
            SELECT ts.id as script_id, ts.script_name, ts.status, ts.error_message,
                   ts.failure_category, ts.team_name, ts.last_run, ts.point_id,
                   ts.assignee as script_assignee,
                   stats.total_count, stats.ok_count, stats.fail_count,
                   ROUND(stats.ok_count * 100.0 / NULLIF(stats.total_count, 0), 1) as pass_rate,
                   (SELECT na.category_name FROM ng_analyses na WHERE na.script_id = ts.id AND na.version = ts.version ORDER BY na.analyzed_at DESC LIMIT 1) as existing_category,
                   (SELECT na.analysis_reason FROM ng_analyses na WHERE na.script_id = ts.id AND na.version = ts.version ORDER BY na.analyzed_at DESC LIMIT 1) as existing_reason,
                   (SELECT na.suggestion FROM ng_analyses na WHERE na.script_id = ts.id AND na.version = ts.version ORDER BY na.analyzed_at DESC LIMIT 1) as existing_suggestion
            FROM test_scripts ts
            LEFT JOIN (
                SELECT script_id,
                       SUM(CASE WHEN status != 'NOT TEST' AND status IS NOT NULL THEN 1 ELSE 0 END) as total_count,
                       SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) as ok_count,
                       SUM(CASE WHEN status IN ('NG', 'ERROR') THEN 1 ELSE 0 END) as fail_count
                FROM script_executions
                GROUP BY script_id
            ) stats ON ts.id = stats.script_id
            WHERE {where_clause}{pass_rate_filter}
            ORDER BY pass_rate ASC, ts.last_run DESC
        """)
        
        rows = list(db.session.execute(list_sql, params))
        
        if not rows:
            return jsonify({'success': False, 'message': '没有符合条件的数据'}), 400
        
        # 批量查询最近3次执行状态
        script_ids = [row.script_id for row in rows]
        recent_sql = text("""
            SELECT se1.script_id, se1.status
            FROM script_executions se1
            WHERE se1.script_id IN :ids
              AND se1.status != 'NOT TEST'
              AND se1.status IS NOT NULL
            ORDER BY se1.script_id, se1.executed_at DESC
        """)
        recent_result = db.session.execute(recent_sql, {'ids': tuple(script_ids)})
        
        # 整理最近3次状态
        from collections import defaultdict
        recent_status_map = defaultdict(list)
        for row in recent_result:
            recent_status_map[row.script_id].append(row.status)
        
        # 创建Excel
        wb = Workbook()
        ws = wb.active
        ws.title = 'NG分析待分析列表'
        
        # 设置表头样式
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 表头
        headers = ['序号', '脚本ID', '脚本名称', '当前状态', '责任小组', '脚本维护人(可修改)', '修改人(可填写)', '原因分类(可选择)', '详细原因(可填写)', '修改建议(可填写)', '通过率', '最近3次', '错误信息', 'point_id']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # 数据行
        for idx, row in enumerate(rows, 1):
            recent_3 = recent_status_map.get(row.script_id, [])[:3]
            recent_3_str = ', '.join(recent_3) if recent_3 else '无记录'
            pass_rate_val = row.pass_rate if row.pass_rate else 0
            
            ws.cell(row=idx+1, column=1, value=idx).border = thin_border
            ws.cell(row=idx+1, column=2, value=row.script_id).border = thin_border
            ws.cell(row=idx+1, column=3, value=row.script_name).border = thin_border
            ws.cell(row=idx+1, column=4, value=row.status).border = thin_border
            ws.cell(row=idx+1, column=5, value=row.team_name or '').border = thin_border
            ws.cell(row=idx+1, column=6, value=row.script_assignee or '').border = thin_border  # 脚本维护人
            ws.cell(row=idx+1, column=7, value='').border = thin_border  # 修改人（用户填写）
            ws.cell(row=idx+1, column=8, value=row.existing_category or '').border = thin_border
            ws.cell(row=idx+1, column=9, value=row.existing_reason or '').border = thin_border
            ws.cell(row=idx+1, column=10, value=row.existing_suggestion or '').border = thin_border
            ws.cell(row=idx+1, column=11, value=f'{pass_rate_val}%').border = thin_border
            ws.cell(row=idx+1, column=12, value=recent_3_str).border = thin_border
            ws.cell(row=idx+1, column=13, value=row.error_message or '').border = thin_border
            ws.cell(row=idx+1, column=14, value=row.point_id or '').border = thin_border
        
        # 设置列宽
        column_widths = [8, 12, 40, 12, 15, 15, 15, 20, 30, 30, 10, 15, 40, 15]
        for col, width in enumerate(column_widths, 1):
            ws.column_dimensions[chr(64 + col) if col <= 26 else 'A' + chr(64 + col - 26)].width = width
        
        # 生成文件名
        filename = f'NG分析待分析列表_{version}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        # 返回文件
        from io import BytesIO
        from flask import send_file
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logger.error(f"导出NG分析Excel失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/ng-analysis/batch-import', methods=['POST'])
def batch_import_ng_analysis():
    """批量导入NG分析数据"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': '没有上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': '没有选择文件'}), 400
        
        # 检查文件扩展名
        if not file.filename.endswith('.xlsx') and not file.filename.endswith('.xls'):
            return jsonify({'success': False, 'message': '请上传xlsx或xls格式文件'}), 400
        
        from openpyxl import load_workbook
        from datetime import datetime
        from flask import session
        
        # 读取Excel
        wb = load_workbook(file)
        ws = wb.active
        
        # 获取当前登录用户
        current_user = session.get('username', 'system')
        version = request.form.get('version', 'V9')
        
        # 获取所有原因分类
        categories = {c.name: c.id for c in NGAnalysisCategory.query.filter_by(is_active=True).all()}
        
        updated_count = 0
        failed_count = 0
        errors = []
        
        # 从第2行开始读取数据（第1行是表头）
        for row_idx in range(2, ws.max_row + 1):
            try:
                script_id = ws.cell(row=row_idx, column=2).value  # 脚本ID
                team_name = ws.cell(row=row_idx, column=5).value  # 责任小组
                script_assignee = ws.cell(row=row_idx, column=6).value  # 脚本维护人（可修改）
                assignee = ws.cell(row=row_idx, column=7).value  # 修改人
                category_name = ws.cell(row=row_idx, column=8).value  # 原因分类
                analysis_reason = ws.cell(row=row_idx, column=9).value  # 详细原因
                suggestion = ws.cell(row=row_idx, column=10).value  # 修改建议
                
                # 验证必填字段
                if not script_id:
                    errors.append({'row': row_idx, 'error': '脚本ID为空'})
                    failed_count += 1
                    continue
                
                # 检查脚本是否存在
                script = TestScript.query.filter_by(id=int(script_id), version=version, svn_status='active').first()
                if not script:
                    errors.append({'row': row_idx, 'error': f'脚本ID {script_id} 不存在或已删除'})
                    failed_count += 1
                    continue
                
                # 处理脚本维护人修改（如果填写了脚本维护人）
                script_assignee_changed = False
                if script_assignee and str(script_assignee).strip():
                    new_assignee = str(script_assignee).strip()
                    if script.assignee != new_assignee:
                        script.assignee = new_assignee
                        script_assignee_changed = True
                
                # 如果修改人有值，才进行NG分析处理
                if assignee and str(assignee).strip():
                    assignee = str(assignee).strip()
                    
                    # 查找现有NGAnalysis记录
                    existing = NGAnalysis.query.filter_by(script_id=int(script_id), version=version).order_by(NGAnalysis.analyzed_at.desc()).first()
                    
                    if existing:
                        # 更新现有记录
                        existing.assignee = assignee
                        existing.team_name = team_name or existing.team_name or script.team_name
                        existing.analyst = current_user
                        existing.analyzed_at = datetime.now()
                        existing.status = 'analyzed'
                        
                        if category_name and str(category_name).strip():
                            cat_name = str(category_name).strip()
                            existing.category_name = cat_name
                            if cat_name in categories:
                                existing.category_id = categories[cat_name]
                        
                        if analysis_reason and str(analysis_reason).strip():
                            existing.analysis_reason = str(analysis_reason).strip()
                        
                        if suggestion and str(suggestion).strip():
                            existing.suggestion = str(suggestion).strip()
                    else:
                        # 创建新记录
                        category_id = None
                        cat_name = ''
                        if category_name and str(category_name).strip():
                            cat_name = str(category_name).strip()
                            if cat_name in categories:
                                category_id = categories[cat_name]
                        
                        new_analysis = NGAnalysis(
                            script_id=int(script_id),
                            version=version,
                            assignee=assignee,
                            team_name=team_name or script.team_name,
                            category_id=category_id,
                            category_name=cat_name,
                            analysis_reason=str(analysis_reason).strip() if analysis_reason else '',
                            suggestion=str(suggestion).strip() if suggestion else '',
                            analyst=current_user,
                            status='analyzed',
                            analyzed_at=datetime.now(),
                            error_message=script.error_message
                        )
                        db.session.add(new_analysis)
                    
                    updated_count += 1
                elif script_assignee_changed:
                    # 只修改了脚本维护人，也算更新成功
                    updated_count += 1
                
            except Exception as e:
                errors.append({'row': row_idx, 'error': str(e)})
                failed_count += 1
                continue
        
        # 批量提交
        db.session.commit()
        
        return jsonify({
            'success': True,
            'updated_count': updated_count,
            'failed_count': failed_count,
            'errors': errors[:20]  # 只返回前20个错误
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"批量导入NG分析失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/ng-analysis/stats')
def get_ng_analysis_stats():
    """获取NG分析统计数据 - 使用预计算缓存"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import text
    from models import DashboardStatsCache
    
    # 尝试从缓存读取
    cache = DashboardStatsCache.query.filter_by(version=version).first()
    
    if cache and cache.computed_at:
        # 缓存存在且有效，直接返回
        return jsonify({
            'total_ng': cache.total_ng,
            'analyzed': cache.analyzed_ng,
            'pending': cache.pending_ng,
            'fixed': cache.fixed_count,
            'fixing': cache.fixing_count,
            'high_priority': cache.high_priority_count,
            'cached_at': cache.computed_at.isoformat() if cache.computed_at else None
        })
    
    # 缓存不存在，返回默认值
    return jsonify({
        'total_ng': 0,
        'analyzed': 0,
        'pending': 0,
        'fixed': 0,
        'fixing': 0,
        'high_priority': 0,
        'cached_at': None,
        'message': '统计数据正在计算中，请稍后刷新'
    })


@app.route('/api/ng-analysis/records')
def get_ng_analysis_records():
    """获取已分析的NG记录列表 - 性能优化版本
    使用原生SQL避免ORM的开销和复杂的has()子查询
    
    显示历史已分析记录，不限制当前NG状态
    """
    version = request.args.get('version', 'V9')
    status = request.args.get('status')  # analyzed, fixing, fixed
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    # 过滤参数
    assignee = request.args.get('assignee', '').strip()  # 修改人过滤（ng_analyses.assignee）
    analyst = request.args.get('analyst', '').strip()
    team = request.args.get('team', '').strip()
    category = request.args.get('category', '').strip()
    script_name = request.args.get('script_name', '').strip()
    has_assignee = request.args.get('has_assignee', '')  # true/false/''
    has_bug_ticket = request.args.get('has_bug_ticket', '')  # 1/'' 用于BUG导致NG过滤
    script_status = request.args.get('script_status', '').strip()  # NG/ERROR 用于过滤脚本状态
    # 脚本维护人过滤（test_scripts.assignee）
    script_assignee = request.args.get('script_assignee', '').strip()
    script_has_assignee = request.args.get('script_has_assignee', '')  # true/false/''
    
    from sqlalchemy import text
    
    # 构建WHERE条件（显示历史记录，不限制当前NG）
    where_conditions = ["ts.version = :version", "ts.svn_status = 'active'"]
    params = {'version': version}
    
    # BUG导致NG过滤时，不限制状态（包括analyzed和fixing）
    # 正常已分析列表过滤时，才应用status限制
    if status and has_bug_ticket != '1':
        where_conditions.append("na.status = :status")
        params['status'] = status
        # 已分析列表：排除有修复记录的，且必须有修改人，且排除脚本当前状态为OK的
        if status == 'analyzed':
            where_conditions.append("nf.id IS NULL")
            where_conditions.append("na.assignee IS NOT NULL AND na.assignee != ''")
            where_conditions.append("ts.status != 'OK'")
    
    if assignee:
        where_conditions.append("na.assignee LIKE :assignee")
        params['assignee'] = f'%{assignee}%'
    if analyst:
        where_conditions.append("na.analyst LIKE :analyst")
        params['analyst'] = f'%{analyst}%'
    if team:
        where_conditions.append("na.team_name = :team")
        params['team'] = team
    if category:
        where_conditions.append("na.category_name = :category")
        params['category'] = category
    if script_name:
        where_conditions.append("ts.script_name LIKE :script_name")
        params['script_name'] = f'%{script_name}%'
    
    if has_assignee == 'true':
        where_conditions.append("na.assignee IS NOT NULL AND na.assignee != ''")
    elif has_assignee == 'false':
        where_conditions.append("(na.assignee IS NULL OR na.assignee = '')")
        
    # BUG导致NG过滤：双表联合查询
    # ng_analyses表：category_name='BUG问题' AND bug_ticket不为空
    # ng_fixed表：bug_ticket不为空 AND fix_type='bug_fix'
    # 只显示NG/ERROR状态的脚本
    if has_bug_ticket == '1':
        where_conditions.append("ts.status IN ('NG', 'ERROR')")
        # 使用子查询检查两个表的条件
        bug_condition = """(
            EXISTS (SELECT 1 FROM ng_analyses na2 WHERE na2.script_id = ts.id AND na2.version = ts.version AND na2.category_name = 'BUG问题' AND na2.bug_ticket IS NOT NULL AND na2.bug_ticket != '')
            OR EXISTS (SELECT 1 FROM ng_fixed nf2 WHERE nf2.script_id = ts.id AND nf2.bug_ticket IS NOT NULL AND nf2.bug_ticket != '' AND nf2.fix_type = 'bug_fix')
        )"""
        where_conditions.append(bug_condition)
    
    # 脚本维护人过滤（test_scripts.assignee）
    if script_has_assignee == 'false':
        where_conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
    elif script_assignee:
        where_conditions.append("ts.assignee = :script_assignee")
        params['script_assignee'] = script_assignee
        
    where_clause = " AND ".join(where_conditions)
    
    # 查询总数
    count_sql = text(f"""
        SELECT COUNT(DISTINCT na.id)
        FROM ng_analyses na
        JOIN test_scripts ts ON ts.id = na.script_id
        LEFT JOIN ng_fixed nf ON nf.ng_analysis_id = na.id
        WHERE {where_clause}
    """)
    total = db.session.execute(count_sql, params).scalar() or 0
    
    # 分页查询
    offset = (page - 1) * per_page
    params['limit'] = per_page
    params['offset'] = offset
    
    records_sql = text(f"""
        SELECT 
            na.id, na.script_id, na.category_name, na.analysis_reason, na.suggestion,
            na.team_name, na.assignee, na.analyst, na.status, na.analyzed_at,
            ts.script_name, ts.status as script_status, ts.assignee as script_assignee,
            nf.id as fixed_id, nf.gerrit_url, nf.gerrit_status
        FROM ng_analyses na
        JOIN test_scripts ts ON ts.id = na.script_id
        LEFT JOIN ng_fixed nf ON nf.ng_analysis_id = na.id
        WHERE {where_clause}
        ORDER BY na.analyzed_at DESC
        LIMIT :limit OFFSET :offset
    """)
    
    result_proxy = db.session.execute(records_sql, params)
    rows = list(result_proxy)
    
    # 批量获取itc_script_id - 使用原生SQL窗口函数
    script_ids = [row.script_id for row in rows]
    latest_itc_script_ids = {}
    if script_ids:
        itc_sql = text("""
            SELECT script_id, itc_script_id FROM (
                SELECT script_id, itc_script_id,
                       ROW_NUMBER() OVER (PARTITION BY script_id ORDER BY executed_at DESC) as rn
                FROM script_executions
                WHERE script_id IN :ids AND itc_script_id IS NOT NULL
            ) sub WHERE rn = 1
        """)
        itc_result = db.session.execute(itc_sql, {'ids': tuple(script_ids)})
        for row in itc_result:
            latest_itc_script_ids[row.script_id] = row.itc_script_id
    
    result = []
    for row in rows:
        fixed = None
        if row.fixed_id:
            fixed = {
                'id': row.fixed_id,
                'gerrit_url': row.gerrit_url,
                'gerrit_status': row.gerrit_status
            }
        
        result.append({
            'id': row.id,
            'script_id': row.script_id,
            'script_name': row.script_name,
            'itc_script_id': latest_itc_script_ids.get(row.script_id),  # ITC脚本ID，用于跳转
            'script_status': row.script_status,
            'script_assignee': row.script_assignee or '',  # 脚本维护人
            'category_name': row.category_name,
            'analysis_reason': row.analysis_reason,
            'suggestion': row.suggestion,
            'team_name': row.team_name,
            'assignee': row.assignee,
            'analyst': row.analyst,
            'status': row.status,
            'analyzed_at': row.analyzed_at.isoformat() if row.analyzed_at else None,
            'fixed': fixed
        })
    
    total_pages = max(1, (total + per_page - 1) // per_page) if total > 0 else 1
    
    return jsonify({
        'items': result,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': total_pages
    })


@app.route('/api/ng-analysis/high-priority')
def get_high_priority_analysis():
    """获取高优分析列表（性能优化版）
    使用JOIN查询替代N+1查询，数据库层面分页
    """
    try:
        version = request.args.get('version', 'V9')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 30, type=int)
        # 维护人过滤参数
        assignee = request.args.get('assignee', '').strip()
        has_assignee = request.args.get('has_assignee', '')  # true/false/'' 用于过滤未指派
        from sqlalchemy import text
        import json
        
        # 构建WHERE条件
        where_conditions = [
            "ts.version = :version",
            "ts.svn_status = 'active'",
            "sss.is_high_priority = 1",
            "sss.version = :version",
            "NOT EXISTS (SELECT 1 FROM ng_analyses WHERE script_id = ts.id AND assignee IS NOT NULL AND assignee != '')",
            "NOT EXISTS (SELECT 1 FROM ng_fixed WHERE script_id = ts.id)"
        ]
        params = {'version': version}
        
        # 维护人过滤（未指派优先于具体维护人）
        if has_assignee == 'false':
            where_conditions.append("(ts.assignee IS NULL OR ts.assignee = '')")
        elif assignee:
            where_conditions.append("ts.assignee = :assignee")
            params['assignee'] = assignee
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询总数
        count_sql = text(f"""
            SELECT COUNT(*)
            FROM script_stability_summary sss
            JOIN test_scripts ts ON sss.script_id = ts.id
            WHERE {where_clause}
        """)
        total = db.session.execute(count_sql, params).scalar() or 0
        
        if total == 0:
            return jsonify({'items': [], 'total': 0, 'page': page, 'per_page': per_page, 'pages': 0})
        
        total_pages = max(1, (total + per_page - 1) // per_page)
        offset = (page - 1) * per_page
        params['limit'] = per_page
        params['offset'] = offset
        
        # 单次JOIN查询获取所有数据，包括itc_script_id和assignee
        # 使用子查询获取每个脚本最新的itc_script_id
        list_sql = text(f"""
            SELECT sss.script_id, sss.recent_5_executions, sss.fail_rate, sss.total_executions,
                   ts.script_name, ts.status, ts.error_message, ts.failure_category, 
                   ts.team_name, ts.last_run, ts.point_id, ts.assignee,
                   latest_itc.itc_script_id
            FROM script_stability_summary sss
            JOIN test_scripts ts ON sss.script_id = ts.id
            LEFT JOIN (
                SELECT se_inner.script_id, se_inner.itc_script_id
                FROM script_executions se_inner
                INNER JOIN (
                    SELECT script_id, MAX(executed_at) as max_executed_at
                    FROM script_executions
                    WHERE itc_script_id IS NOT NULL
                    GROUP BY script_id
                ) latest ON se_inner.script_id = latest.script_id AND se_inner.executed_at = latest.max_executed_at
                WHERE se_inner.itc_script_id IS NOT NULL
            ) latest_itc ON latest_itc.script_id = ts.id
            WHERE {where_clause}
            ORDER BY sss.fail_rate DESC
            LIMIT :limit OFFSET :offset
        """)
        
        rows = list(db.session.execute(list_sql, params))
        
        if not rows:
            return jsonify({'items': [], 'total': total, 'page': page, 'per_page': per_page, 'pages': total_pages})
        
        # 批量查询测试点和规格点
        test_point_ids = [row.point_id for row in rows if row.point_id]
        test_point_dict = {}
        spec_dict = {}
        if test_point_ids:
            tp_result = db.session.execute(
                text("SELECT id, point_name, spec_id FROM test_points WHERE id IN :ids"),
                {'ids': tuple(test_point_ids)}
            )
            for tp_row in tp_result:
                test_point_dict[tp_row.id] = {'name': tp_row.point_name, 'spec_id': tp_row.spec_id}
            
            spec_ids = [tp_row.spec_id for tp_row in tp_result if tp_row.spec_id]
            if spec_ids:
                spec_result = db.session.execute(
                    text("SELECT id, spec_name FROM specifications WHERE id IN :ids"),
                    {'ids': tuple(spec_ids)}
                )
                for spec_row in spec_result:
                    spec_dict[spec_row.id] = spec_row.spec_name
        
        # 组装结果
        result = []
        for row in rows:
            recent_executions = json.loads(row.recent_5_executions or '[]')
            
            tp_info = None
            if row.point_id and row.point_id in test_point_dict:
                tp = test_point_dict[row.point_id]
                tp_info = {
                    'id': row.point_id,
                    'name': tp['name'],
                    'spec_id': tp['spec_id'],
                    'spec_name': spec_dict.get(tp['spec_id']) if tp['spec_id'] else None
                }
            
            # 计算通过率（fail_rate是不通过率）
            fail_rate = round(row.fail_rate, 1) if row.fail_rate else 0
            pass_rate = 100 - fail_rate
            
            result.append({
                'script_id': row.script_id,
                'script_name': row.script_name,
                'itc_script_id': row.itc_script_id,
                'status': row.status,
                'error_message': row.error_message,
                'failure_category': row.failure_category,
                'team_name': row.team_name,
                'assignee': row.assignee or '',  # 脚本维护人
                'last_run': row.last_run.isoformat() if row.last_run else None,
                'pass_rate': pass_rate,
                'fail_rate': fail_rate,
                'recent_fail_count': row.total_executions,
                'recent_executions': recent_executions[:10],
                'test_point': tp_info,
                'is_high_priority': True
            })
        
        return jsonify({
            'items': result,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': total_pages
        })
    except Exception as e:
        import logging
        logging.error(f"get_high_priority_analysis error: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return jsonify({'items': [], 'total': 0, 'page': 1, 'per_page': 30, 'pages': 1, 'error': str(e)}), 500


@app.route('/api/ng-analysis/submit', methods=['POST'])
def submit_ng_analysis():
    """提交NG分析"""
    data = request.json
    script_id = data.get('script_id')
    
    if not script_id:
        return jsonify({'success': False, 'message': '脚本ID不能为空'}), 400
    
    script = db.session.get(TestScript, script_id)
    if not script:
        return jsonify({'success': False, 'message': '脚本不存在'}), 404
    
    # 验证修改人是否在用户列表中
    assignee = data.get('assignee', '')
    if assignee:
        assignee_user = User.query.filter_by(username=assignee, status=1).first()
        if not assignee_user:
            return jsonify({'success': False, 'message': f'修改人 "{assignee}" 不在用户列表中，请从下拉列表中选择'}), 400
    
    # 检查是否已分析
    existing = NGAnalysis.query.filter_by(script_id=script_id, version=script.version).first()
    if existing:
        # 更新已有记录
        existing.category_id = data.get('category_id')
        existing.category_name = data.get('category_name', '')
        existing.analysis_reason = data.get('analysis_reason', '')
        existing.suggestion = data.get('suggestion', '')
        existing.team_name = data.get('team_name', '')
        existing.assignee = data.get('assignee', '')
        existing.analyst = data.get('analyst', '')
        existing.bug_ticket = data.get('bug_ticket', '')
        existing.error_message = script.error_message
        existing.analyzed_at = datetime.now()
        existing.updated_at = datetime.now()
        
        # 更新关联的任务指派状态为completed
        pending_assignment = ScriptAssignment.query.filter_by(
            script_id=script_id,
            assignee=assignee,
            status='pending'
        ).first()
        if pending_assignment:
            pending_assignment.status = 'completed'
            pending_assignment.completed_at = datetime.now()
            logger.info(f'已将任务指派状态更新为completed: script_id={script_id}, assignee={assignee}')
        
        db.session.commit()
        
        # 创建系统通知和企业微信通知（如果有修改人）
        if assignee:
            # 查找修改人对应的用户
            assignee_user = User.query.filter_by(username=assignee, status=1).first()
            if assignee_user:
                try:
                    create_notification(
                        user_id=assignee_user.id,
                        type='new_task',
                        title='NG分析任务',
                        content=f'您有新的NG脚本需要处理：{script.script_name}\n分类：{data.get("category_name", "未分类")}',
                        related_type='analysis',
                        related_id=existing.id,
                        is_popup=True
                    )
                except Exception as e:
                    app.logger.error(f'创建NG分析通知失败: {e}')
            
            # 发送企业微信通知
            try:
                send_ng_analysis_notification(
                    assignee=assignee,
                    script_name=script.script_name,
                    category_name=data.get('category_name', ''),
                    analysis_reason=data.get('analysis_reason', ''),
                    analysis_id=existing.id
                )
            except Exception as e:
                app.logger.error(f'发送NG分析通知失败: {e}')
        
        return jsonify({
            'success': True,
            'message': '分析记录已更新',
            'analysis_id': existing.id
        })
    
    # 创建新记录 - 使用try-except处理并发冲突
    try:
        analysis = NGAnalysis(
            script_id=script_id,
            version=script.version,
            category_id=data.get('category_id'),
            category_name=data.get('category_name', ''),
            analysis_reason=data.get('analysis_reason', ''),
            suggestion=data.get('suggestion', ''),
            team_name=data.get('team_name', ''),
            assignee=data.get('assignee', ''),
            analyst=data.get('analyst', ''),
            bug_ticket=data.get('bug_ticket', ''),
            error_message=script.error_message,
            status='analyzed'
        )
        db.session.add(analysis)
        
        # 更新关联的任务指派状态为completed
        pending_assignment = ScriptAssignment.query.filter_by(
            script_id=script_id,
            assignee=assignee,
            status='pending'
        ).first()
        if pending_assignment:
            pending_assignment.status = 'completed'
            pending_assignment.completed_at = datetime.now()
            logger.info(f'已将任务指派状态更新为completed: script_id={script_id}, assignee={assignee}')
        
        db.session.commit()
    except Exception as e:
        # 检查是否为唯一约束冲突（并发提交导致）
        error_str = str(e).lower()
        if 'unique' in error_str or 'duplicate' in error_str or 'integrity' in error_str:
            # 并发冲突：rollback后重新查询并更新
            db.session.rollback()
            existing = NGAnalysis.query.filter_by(script_id=script_id, version=script.version).first()
            if existing:
                existing.category_id = data.get('category_id')
                existing.category_name = data.get('category_name', '')
                existing.analysis_reason = data.get('analysis_reason', '')
                existing.suggestion = data.get('suggestion', '')
                existing.team_name = data.get('team_name', '')
                existing.assignee = data.get('assignee', '')
                existing.analyst = data.get('analyst', '')
                existing.bug_ticket = data.get('bug_ticket', '')
                existing.error_message = script.error_message
                existing.analyzed_at = datetime.now()
                existing.updated_at = datetime.now()
                db.session.commit()
                analysis = existing
                app.logger.info(f'NG分析并发冲突，改为更新: script_id={script_id}')
            else:
                # 理论上不应该发生，但以防万一
                raise e
        else:
            raise e
    
    # 创建系统通知和企业微信通知（如果有修改人）
    if assignee:
        # 查找修改人对应的用户
        assignee_user = User.query.filter_by(username=assignee, status=1).first()
        if assignee_user:
            try:
                create_notification(
                    user_id=assignee_user.id,
                    type='new_task',
                    title='NG分析任务',
                    content=f'您有新的NG脚本需要处理：{script.script_name}\n分类：{data.get("category_name", "未分类")}',
                    related_type='analysis',
                    related_id=analysis.id,
                    is_popup=True
                )
            except Exception as e:
                app.logger.error(f'创建NG分析通知失败: {e}')
        
        
        # 发送企业微信通知
        try:
            send_ng_analysis_notification(
                assignee=assignee,
                script_name=script.script_name,
                category_name=data.get('category_name', ''),
                analysis_reason=data.get('analysis_reason', ''),
                analysis_id=analysis.id
            )
        except Exception as e:
            app.logger.error(f'发送NG分析通知失败: {e}')
    
    return jsonify({
        'success': True,
        'message': '分析记录已保存',
        'analysis_id': analysis.id
    })


@app.route('/api/ng-analysis/<int:analysis_id>')
def get_ng_analysis_detail(analysis_id):
    """获取单个NG分析详情"""
    analysis = db.session.get(NGAnalysis, analysis_id)
    if not analysis:
        return jsonify({'success': False, 'message': '分析记录不存在'}), 404
    
    return jsonify({
        'id': analysis.id,
        'script_id': analysis.script_id,
        'script_name': analysis.script.script_name if analysis.script else None,
        'version': analysis.version,
        'category_id': analysis.category_id,
        'category_name': analysis.category_name,
        'analysis_reason': analysis.analysis_reason,
        'suggestion': analysis.suggestion,
        'team_name': analysis.team_name,
        'assignee': analysis.assignee,
        'analyst': analysis.analyst,
        'bug_ticket': analysis.bug_ticket,
        'error_message': analysis.error_message,
        'status': analysis.status,
        'analyzed_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
    })


@app.route('/api/ng-analysis/script/<int:script_id>')
def get_script_ng_analysis(script_id):
    """获取脚本的NG分析记录"""
    script = db.session.get(TestScript, script_id)
    if not script:
        return jsonify({'success': False, 'message': '脚本不存在'}), 404
    
    analysis = NGAnalysis.query.filter_by(script_id=script_id, version=script.version).first()
    
    if not analysis:
        return jsonify({
            'exists': False,
            'script_id': script_id,
            'script_name': script.script_name
        })
    
    return jsonify({
        'exists': True,
        'id': analysis.id,
        'script_id': analysis.script_id,
        'script_name': script.script_name,
        'category_id': analysis.category_id,
        'category_name': analysis.category_name,
        'analysis_reason': analysis.analysis_reason,
        'suggestion': analysis.suggestion,
        'team_name': analysis.team_name,
        'assignee': analysis.assignee,
        'analyst': analysis.analyst,
        'status': analysis.status,
        'analyzed_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
    })


# ==================== NG修复完成API ====================

@app.route('/api/ng-fixed/submit', methods=['POST'])
def submit_ng_fixed():
    """提交NG修复完成"""
    data = request.json
    script_id = data.get('script_id')
    
    if not script_id:
        return jsonify({'success': False, 'message': '脚本ID不能为空'}), 400
    
    script = db.session.get(TestScript, script_id)
    if not script:
        return jsonify({'success': False, 'message': '脚本不存在'}), 404
    
    # 查找对应的分析记录（可选）
    analysis = NGAnalysis.query.filter_by(script_id=script_id, version=script.version).first()
    
    # 解析Gerrit链接获取change ID和revision
    gerrit_url = data.get('gerrit_url', '')
    gerrit_change_id = None
    gerrit_revision = None
    if gerrit_url:
        # 从URL解析，支持多种Gerrit URL格式:
        # 格式1: http://10.99.72.149/c/Pre-archiving-cmwtest/+/7925
        # 格式2: http://10.99.72.149:8080/c/7925
        # 格式3: http://10.99.72.149:8080/#/c/7925
        # 格式4: http://10.99.72.149:8080/c/7925/1 (带revision)
        import re
        # 匹配 /+/数字 或 (/#/)c/数字 格式
        match = re.search(r'(/\+/|/#?c/)(\d+)(?:/(\d+))?', gerrit_url)
        if match:
            gerrit_change_id = match.group(2)
            gerrit_revision = match.group(3) or '1'
    
    # 检查是否已有修复记录（取最新的记录）
    if analysis:
        existing = NGFixed.query.filter_by(script_id=script_id, ng_analysis_id=analysis.id).order_by(NGFixed.fixed_at.desc()).first()
    else:
        existing = NGFixed.query.filter_by(script_id=script_id, version=script.version).order_by(NGFixed.fixed_at.desc()).first()
    if existing:
        # 更新已有记录
        existing.fix_description = data.get('fix_description', '')
        existing.fix_type = data.get('fix_type', '')
        existing.fixer = data.get('fixer', '')
        existing.team_name = data.get('team_name', existing.team_name or '')
        existing.bug_ticket = data.get('bug_ticket', '')
        existing.gerrit_url = gerrit_url or None
        # 只有成功解析到新的change_id才更新，否则保留原有值（防止无效URL清空原有数据）
        if gerrit_change_id:
            existing.gerrit_change_id = gerrit_change_id
            existing.gerrit_revision = gerrit_revision
        existing.fixed_at = datetime.now()
        existing.updated_at = datetime.now()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '修复记录已更新',
            'fixed_id': existing.id
        })
    
    # 创建新的修复记录
    fixed = NGFixed(
        script_id=script_id,
        ng_analysis_id=analysis.id if analysis else None,
        version=script.version,
        fix_description=data.get('fix_description', ''),
        fix_type=data.get('fix_type', ''),
        fixer=data.get('fixer', ''),
        team_name=data.get('team_name', analysis.team_name if analysis else None),
        bug_ticket=data.get('bug_ticket', ''),
        gerrit_url=gerrit_url or None,
        gerrit_change_id=gerrit_change_id,
        gerrit_revision=gerrit_revision
    )
    db.session.add(fixed)
    
    # 更新分析记录状态（如果有）
    if analysis:
        analysis.status = 'fixed'
        analysis.updated_at = datetime.now()
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': '修复记录已保存',
        'fixed_id': fixed.id
    })


@app.route('/api/ng-fixed/records')
def get_ng_fixed_records():
    """获取已修复/修复中的NG记录列表 - 支持过滤（优化版本）
    
    显示历史修复记录，不限制当前NG状态
    
    status_type参数：
    - 'fixed': 已修复（merged + 已通过）
    - 'fixing': 修复中（其他状态）
    - 默认返回所有记录
    """
    from sqlalchemy import text, func
    from sqlalchemy.orm import joinedload
    from gerrit_api import get_display_gerrit_status
    
    version = request.args.get('version', 'V9')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status_type = request.args.get('status_type', '').strip()  # fixed / fixing
    
    # 过滤参数
    fixer = request.args.get('fixer', '').strip()
    gerrit_status = request.args.get('gerrit_status', '').strip()  # 显示状态（中文）
    fix_type = request.args.get('fix_type', '').strip()  # 中文显示值
    team = request.args.get('team', '').strip()
    script_name = request.args.get('script_name', '').strip()
    # 脚本维护人过滤（test_scripts.assignee）
    assignee = request.args.get('assignee', '').strip()
    has_assignee = request.args.get('has_assignee', '')  # true/false/''
    
    # 修复类型映射：中文 -> 原始值
    fix_type_reverse_map = {
        '脚本修复': 'script_fix',
        '环境修复': 'env_fix',
        '用例修复': 'case_fix',
        'BUG修复': 'bug_fix',
        '其他': 'other'
    }
    fix_type_raw = fix_type_reverse_map.get(fix_type, fix_type)
    
    # ========== 构建主查询 ==========
    # 如果有status_type参数，需要先确定符合条件的记录
    # 显示历史记录，不限制当前NG状态
    if status_type in ['fixed', 'fixing']:
        # 使用CASE表达式在SQL中分类，并按脚本去重（取最新记录）
        # 直接使用test_scripts.status字段（已过滤NOT TEST等无效状态）
        status_classify_sql = text("""
            SELECT nf.id, nf.script_id, nf.gerrit_status, nf.fix_type, nf.bug_ticket, ts.status as latest_exec_status,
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
        """)
        
        classify_result = db.session.execute(status_classify_sql, {'version': version})
        # 只取每个脚本的最新记录（script_rn = 1）
        target_ids = [row.id for row in classify_result if row.status_class == status_type and row.script_rn == 1]
        
        if not target_ids:
            # 没有符合条件的记录
            return jsonify({
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            })
        
        # 使用符合条件的ID进行分页查询
        query = NGFixed.query.options(
            joinedload(NGFixed.script)
        ).join(TestScript, NGFixed.script_id == TestScript.id).filter(NGFixed.id.in_(target_ids))
    else:
        query = NGFixed.query.options(
            joinedload(NGFixed.script)
        ).join(TestScript).filter(TestScript.version == version, TestScript.svn_status == 'active')
    
    # SQL层面过滤
    if fixer:
        query = query.filter(NGFixed.fixer.like(f'%{fixer}%'))
    if fix_type_raw:
        query = query.filter(NGFixed.fix_type == fix_type_raw)
    if team:
        query = query.filter(NGFixed.team_name == team)
    if script_name:
        query = query.filter(TestScript.script_name.like(f'%{script_name}%'))
    # 脚本维护人过滤
    if has_assignee == 'false':
        query = query.filter((TestScript.assignee == None) | (TestScript.assignee == ''))
    elif assignee:
        query = query.filter(TestScript.assignee == assignee)
    
    # ========== 处理评审状态过滤 ==========
    # 显示状态映射：根据原始状态和可能的执行结果判断
    # 简化逻辑：大多数情况可以直接从gerrit_status判断
    if gerrit_status:
        # 映射显示状态到可能的原始状态
        display_to_raw_map = {
            '评审中': ['pending', None, ''],
            'itc执行成功': ['approved'],
            'itc执行失败': ['rejected'],
            'merged': ['MERGED', 'merged'],
            'abandon': ['ABANDONED', 'abandoned'],
            '已通过': ['MERGED', 'merged'],  # 需要额外检查脚本执行状态
        }
        raw_statuses = display_to_raw_map.get(gerrit_status, [gerrit_status])
        if gerrit_status == '已通过':
            # 已通过需要同时满足：merged + 最新脚本执行OK
            # 这里简化处理，先过滤merged的，再在Python层面检查
            query = query.filter(NGFixed.gerrit_status.in_(['MERGED', 'merged']))
        elif raw_statuses and raw_statuses[0]:
            query = query.filter(NGFixed.gerrit_status.in_(raw_statuses))
    
    # ========== 先获取分页数据 ==========
    pagination = query.order_by(NGFixed.fixed_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # ========== 直接从test_scripts获取脚本状态（已过滤NOT TEST等无效状态） ==========
    script_ids = [record.script_id for record in pagination.items]
    
    # 直接使用test_scripts.status字段，不查询script_executions
    latest_statuses = {}
    if script_ids:
        from sqlalchemy import text
        status_sql = text("""
            SELECT id, status FROM test_scripts WHERE id IN :ids
        """)
        status_result = db.session.execute(status_sql, {'ids': tuple(script_ids)})
        for row in status_result:
            latest_statuses[row.id] = row.status
    
    # ========== 构建结果 ==========
    result = []
    for record in pagination.items:
        latest_script_status = latest_statuses.get(record.script_id)
            
        # 获取ITC评分
        itc_score = None
        if record.gerrit_status == 'approved':
            itc_score = 1
        elif record.gerrit_status == 'rejected':
            itc_score = -1
            
        display_status = get_display_gerrit_status(
            record.gerrit_status, 
            itc_score, 
            latest_script_status
        )
            
        # 如果有"已通过"过滤条件，需要在Python层面再次检查
        if gerrit_status == '已通过' and display_status != '已通过':
            continue
            
        # 计算is_fixed用于显示（已在SQL层面过滤，此处不再过滤）
        is_fixed = record.gerrit_status == 'merged' or display_status == '已通过'
            
        result.append({
            'id': record.id,
            'script_id': record.script_id,
            'script_name': record.script.script_name if record.script else None,
            'script_assignee': record.script.assignee if record.script else '',  # 脚本维护人
            'ng_analysis_id': record.ng_analysis_id,
            'fix_description': record.fix_description,
            'fix_type': record.fix_type,
            'fixer': record.fixer,
            'team_name': record.team_name,
            'is_verified': record.is_verified,
            'fixed_at': record.fixed_at.isoformat() if record.fixed_at else None,
            'gerrit_url': record.gerrit_url,
            'gerrit_status': record.gerrit_status,
            'gerrit_change_id': record.gerrit_change_id,
            'bug_ticket': record.bug_ticket,
            'gerrit_checked_at': record.gerrit_checked_at.isoformat() if record.gerrit_checked_at else None,
            'display_gerrit_status': display_status,
            'latest_script_status': latest_script_status,  # 脚本最新执行状态
            'is_fixed': is_fixed  # 是否真正已修复
        })
    
    return jsonify({
        'items': result,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })


@app.route('/api/ng-fixed/script/<int:script_id>')
def get_script_ng_fixed(script_id):
    """获取脚本的修复记录"""
    script = db.session.get(TestScript, script_id)
    if not script:
        return jsonify({'success': False, 'message': '脚本不存在'}), 404
    
    # 取最新的修复记录（按fixed_at降序）
    fixed = NGFixed.query.filter_by(script_id=script_id, version=script.version).order_by(NGFixed.fixed_at.desc()).first()
    
    if not fixed:
        return jsonify({
            'exists': False,
            'script_id': script_id
        })
    
    # 计算显示状态
    from gerrit_api import get_display_gerrit_status
    
    # 从gerrit_status推断itc_score
    itc_score = None
    if fixed.gerrit_status == 'approved':
        itc_score = 1
    elif fixed.gerrit_status == 'rejected':
        itc_score = -1
    
    # 查询最近一次脚本执行状态
    latest_execution = ScriptExecution.query.filter_by(
        script_id=script_id
    ).order_by(ScriptExecution.executed_at.desc()).first()
    latest_script_status = latest_execution.status if latest_execution else None
    
    display_status = get_display_gerrit_status(
        fixed.gerrit_status, 
        itc_score, 
        latest_script_status
    )
    
    return jsonify({
        'exists': True,
        'id': fixed.id,
        'script_id': fixed.script_id,
        'fix_description': fixed.fix_description,
        'fix_type': fixed.fix_type,
        'fixer': fixed.fixer,
        'team_name': fixed.team_name,
        'is_verified': fixed.is_verified,
        'fixed_at': fixed.fixed_at.isoformat() if fixed.fixed_at else None,
        'gerrit_url': fixed.gerrit_url,
        'gerrit_status': fixed.gerrit_status,
        'display_gerrit_status': display_status,
        'gerrit_checked_at': fixed.gerrit_checked_at.isoformat() if fixed.gerrit_checked_at else None
    })


@app.route('/api/ng-fixed/<int:fixed_id>/check-gerrit', methods=['POST'])
def check_gerrit_status(fixed_id):
    """检查Gerrit评审状态"""
    fixed = NGFixed.query.get_or_404(fixed_id)
    
    if not fixed.gerrit_change_id:
        return jsonify({'success': False, 'message': '没有关联的Gerrit变更'}), 400
    
    try:
        from gerrit_api import check_gerrit_review_status, get_display_gerrit_status
        result = check_gerrit_review_status(fixed.gerrit_change_id)
        
        # 检查是否成功获取状态
        if not result.get('success', False):
            # Gerrit API调用失败，不更新数据库状态
            return jsonify({
                'success': False,
                'message': 'Gerrit API调用失败，可能是认证问题或网络问题，状态未更新'
            }), 500
        
        # 更新数据库
        fixed.gerrit_status = result['status']
        fixed.gerrit_checked_at = result['checked_at']
        db.session.commit()
        
        # 查询最近一次脚本执行状态
        latest_execution = ScriptExecution.query.filter_by(
            script_id=fixed.script_id
        ).order_by(ScriptExecution.executed_at.desc()).first()
        latest_script_status = latest_execution.status if latest_execution else None
        
        # 计算显示状态
        display_status = get_display_gerrit_status(
            result['status'],
            result['itc_score'],
            latest_script_status
        )
        
        return jsonify({
            'success': True,
            'status': result['status'],
            'display_status': display_status,
            'itc_score': result['itc_score'],
            'itc_name': result['itc_name'],
            'checked_at': result['checked_at'].isoformat()
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/ng-fixed/batch-refresh-gerrit', methods=['POST'])
def batch_refresh_gerrit_status():
    """批量刷新Gerrit状态 - 每条记录单独处理，避免事务锁问题"""
    from datetime import datetime
    from sqlalchemy import text
    import logging
    
    version = request.json.get('version', 'V9') if request.json else 'V9'
    status_type = request.json.get('status_type', 'all') if request.json else 'all'  # all / fixing
    
    # 获取所有有Gerrit变更ID的记录（按脚本去重取最新）
    # 刷新所有有gerrit_change_id的记录，包括gerrit_status为NULL的记录
    refresh_sql = text("""
        SELECT id, gerrit_change_id FROM (
            SELECT nf.id, nf.gerrit_change_id,
                   ROW_NUMBER() OVER (PARTITION BY nf.script_id ORDER BY nf.fixed_at DESC) as rn
            FROM ng_fixed nf
            JOIN test_scripts ts ON nf.script_id = ts.id
            WHERE ts.version = :version
              AND nf.gerrit_change_id IS NOT NULL
              AND nf.gerrit_change_id != ''
        ) ranked
        WHERE rn = 1
    """)
    result = db.session.execute(refresh_sql, {'version': version})
    # 直接获取id和gerrit_change_id，避免后续ORM访问问题
    records_to_refresh = [(row.id, row.gerrit_change_id) for row in result]
    
    if not records_to_refresh:
        return jsonify({'success': True, 'updated': 0, 'message': '没有需要刷新的记录'})
    
    updated = 0
    failed = 0
    results = []
    
    for fixed_id, gerrit_change_id in records_to_refresh:
        if not gerrit_change_id:
            continue
        try:
            from gerrit_api import check_gerrit_review_status
            result = check_gerrit_review_status(gerrit_change_id)
            
            # 检查是否成功获取状态
            if not result.get('success', False):
                # Gerrit API调用失败，不更新数据库状态
                failed += 1
                logging.warning(f"Gerrit API调用失败 {fixed_id}，跳过更新，保留原状态")
                results.append({
                    'id': fixed_id,
                    'status': 'api_failed',
                    'message': 'Gerrit API调用失败，保留原状态'
                })
                continue
            
            # 每条记录单独更新和commit，避免长时间持有锁
            try:
                fixed = db.session.get(NGFixed, fixed_id)
                if fixed:
                    fixed.gerrit_status = result['status']
                    fixed.gerrit_checked_at = datetime.now()
                    fixed.updated_at = datetime.now()
                    db.session.commit()
                    updated += 1
                    results.append({
                        'id': fixed_id,
                        'status': result['status']
                    })
                else:
                    failed += 1
                    logging.error(f"刷新Gerrit状态失败: 记录ID {fixed_id} 不存在")
            except Exception as db_error:
                db.session.rollback()
                failed += 1
                logging.error(f"刷新Gerrit状态数据库更新失败 {fixed_id}: {db_error}")
                
        except Exception as e:
            failed += 1
            logging.error(f"刷新Gerrit状态失败 {fixed_id}: {e}")
    
    return jsonify({
        'success': True,
        'updated': updated,
        'failed': failed,
        'total': len(records_to_refresh),
        'results': results
    })


@app.route('/api/ng-fixed/filter-options')
def get_ng_fixed_filter_options():
    """获取已修复记录的过滤选项（优化版本）"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import func
    from gerrit_api import get_display_gerrit_status
    
    # 获取所有修复人
    fixers = db.session.query(NGFixed.fixer).join(TestScript).filter(
        TestScript.version == version,
        NGFixed.fixer != None,
        NGFixed.fixer != ''
    ).distinct().all()
    fixers = sorted([f[0] for f in fixers])
    
    # 获取所有评审状态（转换为显示状态）- 批量查询优化
    fixed_records = NGFixed.query.join(TestScript).filter(
        TestScript.version == version,
        NGFixed.gerrit_url != None,
        NGFixed.gerrit_url != ''
    ).all()
    
    # 批量获取所有script_id的最新执行状态
    script_ids = [r.script_id for r in fixed_records]
    latest_statuses = {}
    if script_ids:
        exec_results = db.session.query(
            ScriptExecution.script_id,
            ScriptExecution.status
        ).filter(
            ScriptExecution.script_id.in_(script_ids)
        ).order_by(
            ScriptExecution.script_id,
            ScriptExecution.executed_at.desc()
        ).all()
        # 只取每个script_id的第一条（最新的）
        seen_ids = set()
        for er in exec_results:
            if er.script_id not in seen_ids:
                latest_statuses[er.script_id] = er.status
                seen_ids.add(er.script_id)
    
    display_statuses = set()
    for record in fixed_records:
        latest_script_status = latest_statuses.get(record.script_id)
        
        # 获取ITC评分（从gerrit_status字段推断）
        itc_score = None
        if record.gerrit_status == 'approved':
            itc_score = 1
        elif record.gerrit_status == 'rejected':
            itc_score = -1
        
        display_status = get_display_gerrit_status(
            record.gerrit_status, 
            itc_score, 
            latest_script_status
        )
        display_statuses.add(display_status)
    
    # 排序显示状态
    status_order = ['评审中', 'itc执行成功', 'itc执行失败', 'merged', 'abandon', '已通过']
    gerrit_statuses = sorted([s for s in display_statuses if s], key=lambda x: status_order.index(x) if x in status_order else 99)
    
    # 修复类型使用固定选项（与修复弹窗一致）
    fix_types = ['脚本修复', '环境修复', '用例修复', 'BUG修复', '其他']
    
    # 获取所有责任小组（从NGFixed和NGAnalysis表合并查询，以及User表）
    teams_from_fixed = db.session.query(NGFixed.team_name).join(TestScript).filter(
        TestScript.version == version,
        NGFixed.team_name != None,
        NGFixed.team_name != ''
    ).distinct().all()
    teams_from_analysis = db.session.query(NGAnalysis.team_name).join(TestScript).filter(
        TestScript.version == version,
        NGAnalysis.team_name != None,
        NGAnalysis.team_name != ''
    ).distinct().all()
    teams_from_users = db.session.query(User.team).filter(
        User.team != None,
        User.team != ''
    ).distinct().all()
    all_teams = set()
    for t in teams_from_fixed:
        if t[0]: all_teams.add(t[0])
    for t in teams_from_analysis:
        if t[0]: all_teams.add(t[0])
    for t in teams_from_users:
        if t[0]: all_teams.add(t[0])
    teams = sorted([t for t in all_teams])
    
    return jsonify({
        'fixers': fixers,
        'gerrit_statuses': gerrit_statuses,
        'fix_types': fix_types,
        'teams': teams
    })


@app.route('/api/ng-analysis/filter-options')
def get_ng_analysis_filter_options():
    """获取已分析记录的过滤选项 - 只返回有修改人(assignee)的已分析记录"""
    version = request.args.get('version', 'V9')
    from sqlalchemy import func
    import logging
    
    # 先统计各种情况的数量（用于调试）
    total_with_assignee = db.session.query(NGAnalysis).join(TestScript).filter(
        TestScript.version == version,
        NGAnalysis.assignee != None,
        NGAnalysis.assignee != ''
    ).count()
    
    total_with_fixed = db.session.query(NGAnalysis).join(TestScript).outerjoin(
        NGFixed, NGFixed.ng_analysis_id == NGAnalysis.id
    ).filter(
        TestScript.version == version,
        NGAnalysis.assignee != None,
        NGAnalysis.assignee != '',
        NGFixed.id != None
    ).count()
    
    logging.info(f"[filter-options] version={version}, total_with_assignee={total_with_assignee}, total_with_fixed={total_with_fixed}")
    
    # 基础查询条件：有修改人才算已分析，且没有修复记录
    # 注：ng_fixed通过script_id关联，而非仅靠ng_analysis_id（防止ng_analysis_id为NULL导致关联失败）
    from sqlalchemy import text
    fixed_script_ids = db.session.execute(
        text("SELECT DISTINCT script_id FROM ng_fixed WHERE version = :version"),
        {'version': version}
    ).fetchall()
    fixed_ids = [row[0] for row in fixed_script_ids]
    
    base_query = db.session.query(NGAnalysis).join(TestScript).filter(
        TestScript.version == version,
        NGAnalysis.assignee != None,
        NGAnalysis.assignee != ''
    )
    if fixed_ids:
        base_query = base_query.filter(NGAnalysis.script_id.notin_(fixed_ids))
    
    # 获取所有修改人
    assignees = base_query.with_entities(NGAnalysis.assignee).distinct().all()
    assignees = sorted([a[0] for a in assignees if a[0]])
    
    # 获取所有分析人（只从已分析记录中获取）
    analysts = base_query.with_entities(NGAnalysis.analyst).distinct().all()
    analysts = sorted([a[0] for a in analysts if a[0]])
    
    # 获取所有责任小组（只从已分析记录中获取）
    teams = base_query.with_entities(NGAnalysis.team_name).distinct().all()
    teams = sorted([t[0] for t in teams if t[0]])
    
    # 获取所有原因分类（只从已分析记录中获取）
    categories = base_query.with_entities(NGAnalysis.category_name).distinct().all()
    categories = sorted([c[0] for c in categories if c[0]])
    
    logging.info(f"[filter-options] result: assignees={len(assignees)}, analysts={len(analysts)}, teams={len(teams)}, categories={len(categories)}")
    
    return jsonify({
        'assignees': assignees,
        'analysts': analysts,
        'teams': teams,
        'categories': categories
    })


# ==================== 任务统计管理API ====================

@app.route('/task-list')
def task_list_page():
    """任务统计列表页面"""
    return render_template('task_list.html')

@app.route('/task/<task_id>')
def task_detail_page(task_id):
    """任务详情页面"""
    return render_template('task_detail.html', task_id=task_id)

@app.route('/rerun/task/<int:task_id>')
def rerun_task_detail_page(task_id):
    """重跑任务详情页面"""
    return render_template('rerun_task_detail.html', task_id=task_id)

@app.route('/api/tasks')
def get_tasks():
    """获取任务列表及统计信息（以 script_executions 中的 task_id 为主数据源）"""
    try:
        from sqlalchemy import func, case

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        version = request.args.get('version', '')

        # 以 script_executions 为主，按 task_id 聚合统计
        stats_query = db.session.query(
            ScriptExecution.task_id,
            func.count(ScriptExecution.id).label('total'),
            func.sum(case((ScriptExecution.status == 'OK', 1), else_=0)).label('ok_count'),
            func.sum(case((ScriptExecution.status == 'NG', 1), else_=0)).label('ng_count'),
            func.sum(case((ScriptExecution.status == 'ERROR', 1), else_=0)).label('error_count'),
            func.sum(case((ScriptExecution.status == 'NOT TEST', 1), else_=0)).label('not_test_count'),
            func.sum(case((ScriptExecution.status == 'NOT SUPPORT', 1), else_=0)).label('not_support_count'),
            func.max(ScriptExecution.executed_at).label('last_executed_at')
        ).filter(
            ScriptExecution.task_id.isnot(None)
        ).group_by(ScriptExecution.task_id)

        # 获取所有行用于分页（先全量聚合，再手动分页）
        all_stats = stats_query.order_by(func.max(ScriptExecution.executed_at).desc()).all()

        # 从 itc_tasks 构建辅助信息字典（版本、状态等）
        itc_map = {}
        itc_tasks_all = ITCTask.query.all()
        for t in itc_tasks_all:
            itc_map[t.task_id] = t

        # 版本筛选（通过 itc_tasks 的 version 字段）
        if version:
            all_stats = [row for row in all_stats if itc_map.get(row.task_id) and itc_map[row.task_id].version == version]

        total = len(all_stats)
        total_pages = max(1, (total + per_page - 1) // per_page)
        paged_stats = all_stats[(page - 1) * per_page: page * per_page]

        tasks = []
        for row in paged_stats:
            itc = itc_map.get(row.task_id)
            tasks.append({
                'task_id': row.task_id,
                'version': itc.version if itc else 'N/A',
                'status': itc.status if itc else 'N/A',
                'total_scripts': int(row.total or 0),
                'ok_count': int(row.ok_count or 0),
                'ng_count': int(row.ng_count or 0),
                'error_count': int(row.error_count or 0),
                'not_test_count': int((row.not_test_count or 0) + (row.not_support_count or 0)),
                'created_at': itc.created_at.isoformat() if itc and itc.created_at else (
                    row.last_executed_at.isoformat() if row.last_executed_at else None
                ),
            })

        return jsonify({
            'tasks': tasks,
            'total': total,
            'pages': total_pages,
            'current_page': page
        })
    except Exception as e:
        import traceback
        print(f"获取任务列表失败: {e}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<task_id>/scripts')
def get_task_scripts(task_id):
    """获取指定任务下的所有脚本执行详情"""
    try:
        from sqlalchemy import func, case
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        status = request.args.get('status', '')
        
        # 先用 SQL 聚合统计该任务所有执行记录的各状态数量（不受筛选影响）
        stats_row = db.session.query(
            func.count(ScriptExecution.id).label('total'),
            func.sum(case((ScriptExecution.status == 'OK', 1), else_=0)).label('ok_count'),
            func.sum(case((ScriptExecution.status == 'NG', 1), else_=0)).label('ng_count'),
            func.sum(case((ScriptExecution.status == 'ERROR', 1), else_=0)).label('error_count'),
            func.sum(case((ScriptExecution.status == 'NOT TEST', 1), else_=0)).label('not_test_count'),
            func.sum(case((ScriptExecution.status == 'NOT SUPPORT', 1), else_=0)).label('not_support_count')
        ).filter(ScriptExecution.task_id == task_id).one()
        
        summary = {
            'total': int(stats_row.total or 0),
            'ok_count': int(stats_row.ok_count or 0),
            'ng_count': int(stats_row.ng_count or 0),
            'error_count': int(stats_row.error_count or 0),
            'not_test_count': int((stats_row.not_test_count or 0) + (stats_row.not_support_count or 0))
        }
        
        # 查询该任务的执行记录（带筛选和分页）
        query = ScriptExecution.query.filter_by(task_id=task_id)
        if status:
            query = query.filter_by(status=status)
        
        pagination = query.order_by(ScriptExecution.executed_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        scripts = []
        for execution in pagination.items:
            test_script = execution.script
            scripts.append({
                'execution_id': execution.id,
                'script_id': execution.script_id,
                'script_name': test_script.script_name if test_script else '未知脚本',
                'script_path': test_script.script_path if test_script else 'N/A',
                'team_name': test_script.team_name if test_script else '未分组',
                'status': execution.status or 'NOT TEST',
                'execution_time': execution.execution_time,
                'error_message': execution.error_message[:200] if execution.error_message else '',
                'test_env_ip': execution.test_env_ip,
                'executed_at': execution.executed_at.isoformat() if execution.executed_at else None,
                'itc_feature_name': execution.itc_feature_name,
                'itc_executor': execution.itc_executor
            })
        
        # 获取任务信息
        task = ITCTask.query.filter_by(task_id=task_id).first()
        
        return jsonify({
            'task': {
                'task_id': task_id,
                'version': task.version if task else 'N/A',
                'created_at': task.created_at.isoformat() if task else None
            },
            'summary': summary,
            'scripts': scripts,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
    except Exception as e:
        import traceback
        print(f"获取任务脚本失败: {e}\n{traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


# ============================================================
# AI分析定时任务配置
# ============================================================
from ai_analysis_tasks import schedule_ai_analysis_task, schedule_flaky_ai_analysis_task, schedule_ai_reanalysis_task

# 创建调度器（延迟初始化，避免循环导入）
scheduler_instance = None

def init_scheduler(app):
    """初始化定时任务调度器"""
    global scheduler_instance

    if scheduler_instance is not None:
        return scheduler_instance

    from apscheduler.schedulers.background import BackgroundScheduler

    # ============================================================
    # AI分析配置
    # ============================================================
    
    # 普通NG脚本AI分析配置
    NG_AI_ENABLED = True
    NG_AI_BATCH_SIZE = 500
    VESION_ALL = True
    
    # Flaky脚本AI分析配置
    FLAKY_AI_ENABLED = False
    FLAKY_AI_BATCH_SIZE = 700

    # 包括已分析脚本重新AI分析配置
    REANALYSIS_ENABLED = False
    REANALYSIS_BATCH_SIZE = 700
    
    # ============================================================
    # 以下代码不需要修改
    # ============================================================

    scheduler_instance = BackgroundScheduler()

    # 普通NG脚本AI分析定时任务
    if NG_AI_ENABLED:
        if VESION_ALL:
            version_list = ['V9','VPP','CR脚本']
        else:
            version_list = ['V9',]
        for version in version_list:
            scheduler_instance.add_job(
                func=lambda v=version: schedule_ai_analysis_task(app, v, NG_AI_BATCH_SIZE),
                trigger='cron',
                hour=12,
                minute=0,
                id=f'ai_analysis_{version}',
                name=f'AI分析任务-{version}',
                replace_existing=True
            )
            print(f"✓ AI分析定时任务已启动（每天12:00 执行，版本：{version}，{NG_AI_BATCH_SIZE}个脚本/批）")

    # Flaky脚本AI分析定时任务（启动后1分钟执行）
    if FLAKY_AI_ENABLED:
        from datetime import datetime, timedelta
        flaky_run_time = datetime.now() + timedelta(minutes=1)
        
        scheduler_instance.add_job(
            func=lambda: schedule_flaky_ai_analysis_task(app, FLAKY_AI_BATCH_SIZE),
            trigger='date',
            run_date=flaky_run_time,
            id='flaky_ai_analysis_test',
            name='Flaky AI分析测试任务',
            replace_existing=True
        )
        print(f"✓ Flaky AI分析定时任务已启动（{flaky_run_time.strftime('%H:%M:%S')} 执行，{FLAKY_AI_BATCH_SIZE}个脚本/批）")

    # 已分析脚本重新AI分析任务（每天12:05执行）
    if REANALYSIS_ENABLED:
        if VESION_ALL:
            reanalysis_version_list = ['V9', 'VPP', 'CR脚本']
        else:
            reanalysis_version_list = ['V9', ]
        for version in reanalysis_version_list:
            scheduler_instance.add_job(
                func=lambda v=version: schedule_ai_reanalysis_task(app, v, REANALYSIS_BATCH_SIZE),
                trigger='cron',
                hour=12,
                minute=0,
                id=f'ai_reanalysis_{version}',
                name=f'AI重新分析任务-{version}',
                replace_existing=True
            )
            print(f"✓ AI重新分析定时任务已启动（每天12:05 执行，版本：{version}，{REANALYSIS_BATCH_SIZE}个脚本/批）")

    scheduler_instance.start()
    return scheduler_instance



@app.route('/bug-ng-scripts')
def bug_ng_scripts_page():
    """BUG导致NG脚本列表页面"""
    return render_template('bug_ng_scripts.html')

@app.route('/api/bug-ng-scripts/list')
def get_bug_ng_scripts_list():
    """获取BUG导致NG脚本列表
    双表联合查询：
    - ng_analyses表：category_name='BUG问题' AND bug_ticket不为空
    - ng_fixed表：bug_ticket不为空 AND fix_type='bug_fix'
    只显示脚本状态为NG或ERROR的脚本
    """
    version = request.args.get('version', 'V9')
    team = request.args.get('team', '').strip()  # 支持按小组过滤
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    from sqlalchemy import text
    
    # 构建参数
    params = {'version': version, 'per_page': per_page, 'offset': (page - 1) * per_page}
    if team:
        params['team'] = team
    
    # 统计总数和来源分布
    team_filter = "AND ts.team_name = :team" if team else ""
    stats_sql = text(f"""
        SELECT 
            COUNT(DISTINCT ts.id) as total,
            SUM(CASE WHEN na.id IS NOT NULL AND nf.id IS NULL THEN 1 ELSE 0 END) as from_analyses,
            SUM(CASE WHEN nf.id IS NOT NULL AND na.id IS NULL THEN 1 ELSE 0 END) as from_fixed,
            SUM(CASE WHEN na.id IS NOT NULL AND nf.id IS NOT NULL THEN 1 ELSE 0 END) as from_both,
            SUM(CASE WHEN nf.id IS NOT NULL AND nf.gerrit_status NOT IN ('merged', 'MERGED', 'approved') THEN 1 ELSE 0 END) as fixing_count
        FROM test_scripts ts
        LEFT JOIN ng_analyses na ON na.script_id = ts.id AND na.version = ts.version AND na.category_name = 'BUG问题' AND na.bug_ticket IS NOT NULL AND na.bug_ticket != ''
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND nf.fix_type = 'bug_fix'
        WHERE ts.version = :version AND ts.svn_status = 'active'
          AND ts.status IN ('NG', 'ERROR')
          {team_filter}
          AND (na.id IS NOT NULL OR nf.id IS NOT NULL)
    """)
    stats_result = db.session.execute(stats_sql, params).first()
    
    # 查询详细列表（包含两个表的信息）
    list_sql = text(f"""
        SELECT 
            ts.id as script_id,
            ts.script_name,
            ts.status as script_status,
            ts.team_name,
            MAX(CASE WHEN na.bug_ticket IS NOT NULL THEN na.bug_ticket ELSE NULL END) as na_bug_ticket,
            MAX(CASE WHEN nf.bug_ticket IS NOT NULL THEN nf.bug_ticket ELSE NULL END) as nf_bug_ticket,
            MAX(CASE WHEN na.assignee IS NOT NULL THEN na.assignee ELSE NULL END) as na_assignee,
            MAX(CASE WHEN nf.fixer IS NOT NULL THEN nf.fixer ELSE NULL END) as nf_fixer,
            MAX(CASE WHEN na.analyzed_at IS NOT NULL THEN na.analyzed_at ELSE NULL END) as analyzed_at,
            MAX(CASE WHEN nf.fixed_at IS NOT NULL THEN nf.fixed_at ELSE NULL END) as fixed_at,
            MAX(CASE WHEN nf.gerrit_status IS NOT NULL THEN nf.gerrit_status ELSE NULL END) as gerrit_status,
            MAX(CASE WHEN nf.id IS NOT NULL THEN 1 ELSE 0 END) as has_nf,
            MAX(CASE WHEN na.id IS NOT NULL THEN 1 ELSE 0 END) as has_na,
            MAX(CASE WHEN nf.id IS NOT NULL AND nf.gerrit_status NOT IN ('merged', 'MERGED', 'approved') THEN 1 ELSE 0 END) as has_fixing
        FROM test_scripts ts
        LEFT JOIN ng_analyses na ON na.script_id = ts.id AND na.version = ts.version AND na.category_name = 'BUG问题' AND na.bug_ticket IS NOT NULL AND na.bug_ticket != ''
        LEFT JOIN ng_fixed nf ON nf.script_id = ts.id AND nf.bug_ticket IS NOT NULL AND nf.bug_ticket != '' AND nf.fix_type = 'bug_fix'
        WHERE ts.version = :version AND ts.svn_status = 'active'
          AND ts.status IN ('NG', 'ERROR')
          {team_filter}
          AND (na.id IS NOT NULL OR nf.id IS NOT NULL)
        GROUP BY ts.id, ts.script_name, ts.status, ts.team_name
        ORDER BY COALESCE(MAX(na.analyzed_at), MAX(nf.fixed_at)) DESC
        LIMIT :per_page OFFSET :offset
    """)
    list_result = db.session.execute(list_sql, params).all()
    
    # 处理数据
    items = []
    for row in list_result:
        # 合并bug_ticket（优先显示）
        bug_ticket = row.na_bug_ticket or row.nf_bug_ticket or ''
        # 合并修复人
        fixer = row.nf_fixer or row.na_assignee or ''
        # 数据来源
        if row.has_na and row.has_nf:
            source = 'both'
        elif row.has_na:
            source = 'ng_analyses'
        else:
            source = 'ng_fixed'
        # 时间
        time_display = row.analyzed_at or row.fixed_at or None
        
        items.append({
            'script_id': row.script_id,
            'script_name': row.script_name,
            'script_status': row.script_status,
            'bug_ticket': bug_ticket,
            'team_name': row.team_name or '',
            'fixer': fixer,
            'source': source,
            'gerrit_status': row.gerrit_status or '',
            'time_display': time_display.isoformat() if time_display else ''
        })
    
    # 计算总页数
    total = stats_result.total or 0
    pages = (total + per_page - 1) // per_page if total > 0 else 1
    
    return jsonify({
        'success': True,
        'items': items,
        'total': int(total),
        'page': page,
        'per_page': per_page,
        'pages': int(pages),
        'stats': {
            'total': int(stats_result.total or 0),
            'from_ng_analyses': int(stats_result.from_analyses or 0) + int(stats_result.from_both or 0),
            'from_ng_fixed': int(stats_result.from_fixed or 0) + int(stats_result.from_both or 0),
            'fixing_count': int(stats_result.fixing_count or 0)
        }
    })


if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            print("✓ 数据库表创建成功！")
        except Exception as e:
            print(f"数据库表创建失败: {e}")
    
    # 启动AI分析定时任务
    init_scheduler(app)
    
    app.run(debug=False, host='0.0.0.0', port=5000)



