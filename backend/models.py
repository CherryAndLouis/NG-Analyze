from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Specification(db.Model):
    """规格点表"""
    __tablename__ = 'specifications'
    
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(50), nullable=False)
    spec_name = db.Column(db.String(200), nullable=False)
    module = db.Column(db.String(100))
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    test_points = db.relationship('TestPoint', backref='specification', lazy=True)

class TestPoint(db.Model):
    """测试点表"""
    __tablename__ = 'test_points'
    
    id = db.Column(db.Integer, primary_key=True)
    spec_id = db.Column(db.Integer, db.ForeignKey('specifications.id'), nullable=False)
    version = db.Column(db.String(50), nullable=False)
    point_name = db.Column(db.String(200), nullable=False)
    priority = db.Column(db.String(20))  # high, medium, low
    is_automated = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    scripts = db.relationship('TestScript', backref='test_point', lazy=True)

class TestScript(db.Model):
    """测试脚本表"""
    __tablename__ = 'test_scripts'
    
    id = db.Column(db.Integer, primary_key=True)
    point_id = db.Column(db.Integer, db.ForeignKey('test_points.id'), nullable=True)
    version = db.Column(db.String(50), nullable=False)
    script_name = db.Column(db.String(200), nullable=False)
    script_path = db.Column(db.String(500))
    status = db.Column(db.String(20))  # pass, fail, skip
    execution_time = db.Column(db.Float)
    error_message = db.Column(db.Text)
    failure_category = db.Column(db.String(50))  # 最近一次失败原因分类
    execution_count = db.Column(db.Integer, default=0)  # 最近运行次数
    team_name = db.Column(db.String(100))  # 所属小组名称
    needs_rerun = db.Column(db.Boolean, default=True)  # 是否需要重跑
    last_run = db.Column(db.DateTime)
    # SVN同步状态标记
    svn_status = db.Column(db.String(20), default='active')  # active/deleted/moved
    deleted_at = db.Column(db.DateTime)  # SVN删除标记时间
    # 重跑结果冗余字段（便于列表页直接读取）
    last_rerun_result = db.Column(db.String(20))   # 最近一次重跑结果: pass/ng/error/timeout
    last_rerun_at = db.Column(db.DateTime)         # 最近一次重跑时间
    last_rerun_task_id = db.Column(db.Integer)     # 关联的重跑任务ID
    # Flaky脚本标记
    is_flaky = db.Column(db.Boolean, default=False)  # 是否为flaky脚本（最近10次有效执行通过率<90%）
    pass_rate = db.Column(db.Float)                  # 历史通过率（最近N次执行）
    assignee = db.Column(db.String(100))  # 脚本维护人
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    executions = db.relationship('ScriptExecution', backref='script', lazy=True)

class ScriptExecution(db.Model):
    """脚本执行历史表"""
    __tablename__ = 'script_executions'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    status = db.Column(db.String(20))  # pass, fail, skip
    execution_time = db.Column(db.Float)
    error_message = db.Column(db.Text)
    failure_category = db.Column(db.String(50))  # 失败原因分类
    task_id = db.Column(db.String(100))  # ITC任务号
    test_env_ip = db.Column(db.String(100))  # 测试环境IP地址
    executed_at = db.Column(db.DateTime, default=datetime.now)
    
    # ITC脚本详细信息字段
    itc_script_id = db.Column(db.String(50))  # ITC脚本ID
    itc_feature_id = db.Column(db.String(50))  # ITC特性ID
    itc_feature_name = db.Column(db.String(200))  # ITC模块名
    itc_log_file = db.Column(db.String(500))  # 日志文件路径
    itc_executor = db.Column(db.String(100))  # 执行器名称
    itc_executor_ip = db.Column(db.String(100))  # 执行器IP
    itc_begin_time = db.Column(db.Integer)  # 开始时间戳
    itc_end_time = db.Column(db.Integer)  # 结束时间戳
    itc_ng_reason = db.Column(db.Text)  # NG原因
    itc_topo_file = db.Column(db.String(500))  # 拓扑文件

class ScriptExecutionHistory(db.Model):
    """脚本执行历史备份表 - 用于长期保存执行记录"""
    __tablename__ = 'script_executions_history'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    status = db.Column(db.String(20))  # pass, fail, skip
    execution_time = db.Column(db.Float)
    error_message = db.Column(db.Text)
    failure_category = db.Column(db.String(50))  # 失败原因分类
    task_id = db.Column(db.String(100))  # ITC任务号
    test_env_ip = db.Column(db.String(100))  # 测试环境IP地址
    executed_at = db.Column(db.DateTime, default=datetime.now)
    
    # ITC脚本详细信息字段
    itc_script_id = db.Column(db.String(50))  # ITC脚本ID
    itc_feature_id = db.Column(db.String(50))  # ITC特性ID
    itc_feature_name = db.Column(db.String(200))  # ITC模块名
    itc_log_file = db.Column(db.String(500))  # 日志文件路径
    itc_executor = db.Column(db.String(100))  # 执行器名称
    itc_executor_ip = db.Column(db.String(100))  # 执行器IP
    itc_begin_time = db.Column(db.Integer)  # 开始时间戳
    itc_end_time = db.Column(db.Integer)  # 结束时间戳
    itc_ng_reason = db.Column(db.Text)  # NG原因
    itc_topo_file = db.Column(db.String(500))  # 拓扑文件
    
    # 同步时间
    synced_at = db.Column(db.DateTime, default=datetime.now)  # 同步到历史表的时间


class ITCTask(db.Model):
    """ITC执行任务表"""
    __tablename__ = 'itc_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.String(100), unique=True, nullable=False)
    version = db.Column(db.String(50))
    status = db.Column(db.String(20))  # pending, running, completed, failed
    total_scripts = db.Column(db.Integer, default=0)
    passed_scripts = db.Column(db.Integer, default=0)
    failed_scripts = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class RerunTask(db.Model):
    """自动重跑任务表"""
    __tablename__ = 'rerun_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    task_type = db.Column(db.String(50), nullable=False)  # failed, not_executed, all, custom
    task_name = db.Column(db.String(100))  # 自定义任务名称
    description = db.Column(db.Text)  # 任务描述
    task_source = db.Column(db.String(20), default='auto')  # auto, manual, custom
    rack_info = db.Column(db.Text)  # 选中的Rack信息（JSON格式）
    status = db.Column(db.String(20), default='pending')  # pending, running, completed, failed, retry_pending
    itc_task_id = db.Column(db.String(100))  # ITC任务ID
    total_scripts = db.Column(db.Integer, default=0)
    completed_scripts = db.Column(db.Integer, default=0)
    passed_scripts = db.Column(db.Integer, default=0)
    failed_scripts = db.Column(db.Integer, default=0)
    retry_count = db.Column(db.Integer, default=0)  # 重试次数
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    completed_at = db.Column(db.DateTime)  # 完成时间
    
    scripts = db.relationship('RerunTaskScript', backref='rerun_task', lazy=True)

class RerunTaskScript(db.Model):
    """重跑任务脚本明细表"""
    __tablename__ = 'rerun_task_scripts'
    
    id = db.Column(db.Integer, primary_key=True)
    rerun_task_id = db.Column(db.Integer, db.ForeignKey('rerun_tasks.id'), nullable=False)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    script_path = db.Column(db.String(500))
    status = db.Column(db.String(20), default='pending')  # ITC原始状态: OK/NG/ERROR/NOTTEST/NOTSUPPORT等
    
    # 重跑执行结果字段
    rerun_result = db.Column(db.String(20))      # 重跑结果: OK/NG/ERROR等
    rerun_result_at = db.Column(db.DateTime)     # 结果入库时间
    rerun_error_msg = db.Column(db.Text)         # 重跑失败时的错误信息
    
    # ITC原始字段（直接存储ITC返回的数据）
    itc_script_id = db.Column(db.String(50))     # ITC子脚本ID
    itc_status = db.Column(db.Integer)           # ITC status: 1=待执行,2=执行中,3=执行完成
    itc_result_type = db.Column(db.Integer)      # ITC resultType: 1=未执行,2=OK,3=NG,4=ERROR
    itc_status_name = db.Column(db.String(20))   # ITC statusName: OK/NG/ERROR/NOTTEST等
    itc_ng_reason = db.Column(db.Text)           # ITC ngReason: 失败原因
    
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 添加与TestScript的关系
    script = db.relationship('TestScript', backref='rerun_task_scripts', lazy=True)

class AIAnalysisResult(db.Model):
    """AI分析结果表"""
    __tablename__ = 'ai_analysis_results'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    execution_id = db.Column(db.Integer, db.ForeignKey('script_executions.id'), nullable=True)
    
    # AI分析结果
    category = db.Column(db.String(50))  # 失败类别
    reason = db.Column(db.Text)  # 失败原因描述
    suggestion = db.Column(db.Text)  # 修复建议
    confidence = db.Column(db.Float)  # 置信度 0-1
    
    # 错误代码位置
    error_code_location = db.Column(db.Text)  # 错误代码位置（行号、代码块等）
    is_script_related = db.Column(db.Boolean, default=True)  # 是否与脚本代码相关
    
    # 原始数据
    error_message = db.Column(db.Text)  # 错误信息
    log_excerpt = db.Column(db.Text)  # 日志摘要
    
    # AI响应
    ai_response = db.Column(db.Text)  # AI原始响应
    
    # 状态
    status = db.Column(db.String(20), default='pending')  # pending, analyzing, completed, failed
    
    # 时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    analyzed_at = db.Column(db.DateTime)
    
    # 关系
    script = db.relationship('TestScript', backref='ai_analyses', lazy=True)
    execution = db.relationship('ScriptExecution', backref='ai_analysis', lazy=True)


class AITrainingCase(db.Model):
    """AI训练案例表 - 存储人工标注的正确案例"""
    __tablename__ = 'ai_training_cases'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'))
    execution_id = db.Column(db.Integer, db.ForeignKey('script_executions.id'))
    
    # 输入数据
    script_name = db.Column(db.String(200))
    error_message = db.Column(db.Text)
    log_excerpt = db.Column(db.Text)
    
    # 自然语言描述（可选）
    natural_language_description = db.Column(db.Text)  # 用户输入的原始自然语言描述
    
    # 正确的标注
    correct_category = db.Column(db.String(50), nullable=False)
    correct_reason = db.Column(db.Text, nullable=False)
    correct_suggestion = db.Column(db.Text)
    
    # 元数据
    annotator = db.Column(db.String(100))  # 标注人
    annotation_date = db.Column(db.DateTime)
    source = db.Column(db.String(50))  # manual, feedback, verified
    confidence = db.Column(db.Float, default=1.0)
    
    # 使用统计
    used_count = db.Column(db.Integer, default=0)
    last_used = db.Column(db.DateTime)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    script = db.relationship('TestScript', backref='training_cases', lazy=True)
    execution = db.relationship('ScriptExecution', backref='training_cases', lazy=True)

class AIFeedback(db.Model):
    """AI分析反馈表 - 用户对AI分析结果的反馈"""
    __tablename__ = 'ai_feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('ai_analysis_results.id'), nullable=False)
    
    # 原始分析结果
    original_category = db.Column(db.String(50))
    original_reason = db.Column(db.Text)
    original_suggestion = db.Column(db.Text)
    
    # 用户反馈
    feedback_type = db.Column(db.String(20), nullable=False)  # correct, incorrect, partial
    corrected_category = db.Column(db.String(50))
    corrected_reason = db.Column(db.Text)
    corrected_suggestion = db.Column(db.Text)
    
    # 反馈详情
    feedback_comment = db.Column(db.Text)
    user_name = db.Column(db.String(100))
    
    # 处理状态
    status = db.Column(db.String(20), default='pending')  # pending, reviewed, applied
    reviewed_by = db.Column(db.String(100))
    reviewed_at = db.Column(db.DateTime)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # 关系
    analysis = db.relationship('AIAnalysisResult', backref='feedbacks', lazy=True)

class AIKnowledgeBase(db.Model):
    """AI知识库表 - 存储总结的规则和模式"""
    __tablename__ = 'ai_knowledge_base'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # 规则信息
    rule_name = db.Column(db.String(200), nullable=False)
    rule_type = db.Column(db.String(50), nullable=False)  # pattern, keyword, example, semantic
    category = db.Column(db.String(50), nullable=False)
    
    # 规则内容
    pattern = db.Column(db.Text)
    description = db.Column(db.Text)
    example_input = db.Column(db.Text)
    example_output = db.Column(db.Text)
    
    # 元数据
    priority = db.Column(db.Integer, default=0)
    confidence = db.Column(db.Float, default=0.8)
    source = db.Column(db.String(100))  # manual, learned
    
    # 统计
    match_count = db.Column(db.Integer, default=0)
    success_count = db.Column(db.Integer, default=0)
    accuracy = db.Column(db.Float)
    
    # 状态
    is_active = db.Column(db.Boolean, default=True)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    last_used = db.Column(db.DateTime)

class ScriptAssignment(db.Model):
    """脚本任务指派表 - 失败脚本的处理跟踪"""
    __tablename__ = 'script_assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    
    # 指派信息
    assignee = db.Column(db.String(100), nullable=False)  # 处理人
    assigner = db.Column(db.String(100))  # 指派人
    problem_description = db.Column(db.Text, nullable=False)  # 问题描述
    priority = db.Column(db.String(20), default='medium')  # high, medium, low
    
    # 处理状态
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, completed, closed
    resolution = db.Column(db.Text)  # 处理结果
    resolution_type = db.Column(db.String(50))  # fixed, wont_fix, duplicate, not_reproducible
    
    # 时间跟踪
    assigned_at = db.Column(db.DateTime, default=datetime.now)
    started_at = db.Column(db.DateTime)  # 开始处理时间
    completed_at = db.Column(db.DateTime)  # 完成时间
    closed_at = db.Column(db.DateTime)  # 关闭时间
    
    # 关系
    script = db.relationship('TestScript', backref='assignments', lazy=True)


class NGAnalysisCategory(db.Model):
    """NG分析原因分类表 - 支持自定义分类"""
    __tablename__ = 'ng_analysis_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)  # 分类名称
    description = db.Column(db.String(500))  # 分类描述
    is_system = db.Column(db.Boolean, default=False)  # 是否为系统预置
    is_active = db.Column(db.Boolean, default=True)  # 是否启用
    sort_order = db.Column(db.Integer, default=0)  # 排序
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class NGAnalysis(db.Model):
    """NG分析记录表 - 存储已分析的NG脚本信息"""
    __tablename__ = 'ng_analyses'
    __table_args__ = (
        db.UniqueConstraint('script_id', 'version', name='uq_script_version'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    version = db.Column(db.String(50), nullable=False)  # 版本号
    
    # 分析信息
    category_id = db.Column(db.Integer, db.ForeignKey('ng_analysis_categories.id'))  # 原因分类
    category_name = db.Column(db.String(100))  # 原因分类名称（冗余存储）
    analysis_reason = db.Column(db.Text)  # 详细原因说明
    suggestion = db.Column(db.Text)  # 修改建议
    bug_ticket = db.Column(db.String(100))  # BUG问题单号（当原因分类为BUG时必填）
    
    # 责任信息
    team_name = db.Column(db.String(100))  # 责任小组
    assignee = db.Column(db.String(100))  # 修改人
    
    # 脚本执行信息（分析时的快照）
    error_message = db.Column(db.Text)  # 错误信息
    execution_id = db.Column(db.Integer, db.ForeignKey('script_executions.id'))  # 关联的执行记录
    
    # 状态
    status = db.Column(db.String(20), default='analyzed')  # analyzed, fixing, fixed
    
    # 分析人信息
    analyst = db.Column(db.String(100))  # 分析人
    analyzed_at = db.Column(db.DateTime, default=datetime.now)  # 分析时间
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    script = db.relationship('TestScript', backref='ng_analyses', lazy=True)
    category = db.relationship('NGAnalysisCategory', backref='analyses', lazy=True)
    execution = db.relationship('ScriptExecution', backref='ng_analysis', lazy=True)
    fixed_record = db.relationship('NGFixed', backref='analysis', uselist=False, lazy=True)


class NGFixed(db.Model):
    """NG修复完成记录表 - 存储已修改完成的脚本信息"""
    __tablename__ = 'ng_fixed'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False)
    ng_analysis_id = db.Column(db.Integer, db.ForeignKey('ng_analyses.id'), nullable=True)  # 关联的分析记录（可选）
    version = db.Column(db.String(50), nullable=False)  # 版本号
    
    # 修复信息
    fix_description = db.Column(db.Text)  # 修复说明
    fix_type = db.Column(db.String(50))  # 修复类型: script_fix, env_fix, case_fix, bug_fix, other
    bug_ticket = db.Column(db.String(100))  # BUG问题单号（当修复类型为bug_fix时必填）
    
    # 修复人信息
    fixer = db.Column(db.String(100))  # 修复人
    team_name = db.Column(db.String(100))  # 修复小组
    
    # 验证信息
    is_verified = db.Column(db.Boolean, default=False)  # 是否已验证通过
    verified_at = db.Column(db.DateTime)  # 验证时间
    verified_by = db.Column(db.String(100))  # 验证人
    
    # Gerrit评审信息
    gerrit_url = db.Column(db.String(500))  # Gerrit评审链接
    gerrit_status = db.Column(db.String(20))  # Gerrit评审状态: pending/approved/rejected
    gerrit_checked_at = db.Column(db.DateTime)  # 上次检查Gerrit状态时间
    gerrit_change_id = db.Column(db.String(100))  # Gerrit Change-Id
    gerrit_revision = db.Column(db.String(50))  # Gerrit Revision
    
    # 时间戳
    fixed_at = db.Column(db.DateTime, default=datetime.now)  # 修复时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    script = db.relationship('TestScript', backref='ng_fixes', lazy=True)
    # 注：与NGAnalysis的关系已在NGAnalysis模型中通过fixed_record定义，此处不再重复定义


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=True)  # 允许为空，空值不参与唯一约束
    real_name = db.Column(db.String(50), nullable=False)
    team = db.Column(db.String(100))  # 所属团队
    avatar = db.Column(db.String(255))
    role = db.Column(db.String(20), default='user')  # admin, manager, user, readonly
    status = db.Column(db.Integer, default=1)  # 0:禁用, 1:启用
    last_login = db.Column(db.DateTime)
    login_fail_count = db.Column(db.Integer, default=0)
    login_lock_until = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def to_dict(self):
        """转换为字典（不包含敏感信息）"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'real_name': self.real_name,
            'team': self.team,
            'avatar': self.avatar,
            'role': self.role,
            'status': self.status,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class UserLoginLog(db.Model):
    """用户登录日志表"""
    __tablename__ = 'user_login_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    login_ip = db.Column(db.String(50))
    login_time = db.Column(db.DateTime, default=datetime.now)
    login_status = db.Column(db.Integer, default=1)  # 0:失败, 1:成功
    user_agent = db.Column(db.Text)
    
    # 关系
    user = db.relationship('User', backref='login_logs', lazy=True)


class Notification(db.Model):
    """通知提醒表"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type = db.Column(db.String(50), nullable=False)  # new_task, deadline_warning, timeout, status_change
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    related_type = db.Column(db.String(50))  # assignment, analysis, fixed
    related_id = db.Column(db.Integer)
    is_read = db.Column(db.Integer, default=0)  # 0:未读, 1:已读
    is_popup = db.Column(db.Integer, default=0)  # 0:普通, 1:弹窗提醒
    created_at = db.Column(db.DateTime, default=datetime.now)
    read_at = db.Column(db.DateTime)
    
    # 关系
    user = db.relationship('User', backref='notifications', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'title': self.title,
            'content': self.content,
            'related_type': self.related_type,
            'related_id': self.related_id,
            'is_read': self.is_read,
            'is_popup': self.is_popup,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class AssignmentHistory(db.Model):
    """任务处理历史表"""
    __tablename__ = 'assignment_history'
    
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('script_assignments.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)  # create, start, complete, close, comment
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20))
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # 关系
    assignment = db.relationship('ScriptAssignment', backref='history', lazy=True)
    user = db.relationship('User', backref='assignment_actions', lazy=True)


class ScriptStatusHistory(db.Model):
    """脚本状态历史记录 - 每日存储一次统计数据"""
    __tablename__ = 'script_status_history'
    
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(20), nullable=False, index=True)  # 版本号
    record_date = db.Column(db.Date, nullable=False, index=True)  # 记录日期
    
    # 脚本状态统计
    ok_count = db.Column(db.Integer, default=0)  # OK脚本数
    ng_count = db.Column(db.Integer, default=0)  # NG脚本数
    error_count = db.Column(db.Integer, default=0)  # ERROR脚本数
    not_test_count = db.Column(db.Integer, default=0)  # NOT TEST脚本数
    not_support_count = db.Column(db.Integer, default=0)  # NOT SUPPORT脚本数
    never_executed_count = db.Column(db.Integer, default=0)  # 从未执行脚本数
    total_count = db.Column(db.Integer, default=0)  # 总脚本数
    
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    __table_args__ = (
        db.UniqueConstraint('version', 'record_date', name='unique_version_date'),
    )


class DashboardStatsCache(db.Model):
    """看板统计数据缓存表 - 定时预计算"""
    __tablename__ = 'dashboard_stats_cache'
    
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(20), nullable=False, index=True)  # 版本号
    
    # 脚本状态统计
    total_scripts = db.Column(db.Integer, default=0)
    passed_scripts = db.Column(db.Integer, default=0)
    failed_scripts = db.Column(db.Integer, default=0)
    pass_rate = db.Column(db.Float, default=0.0)
    
    # 测试点覆盖
    total_points = db.Column(db.Integer, default=0)
    automated_points = db.Column(db.Integer, default=0)
    automation_rate = db.Column(db.Float, default=0.0)
    
    # 稳定性统计
    stable_count = db.Column(db.Integer, default=0)
    frequent_fail_count = db.Column(db.Integer, default=0)
    ai_coverage_rate = db.Column(db.Float, default=0.0)
    unassigned_count = db.Column(db.Integer, default=0)
    
    # NG分析统计
    total_ng = db.Column(db.Integer, default=0)
    analyzed_ng = db.Column(db.Integer, default=0)
    pending_ng = db.Column(db.Integer, default=0)
    fixed_count = db.Column(db.Integer, default=0)
    fixing_count = db.Column(db.Integer, default=0)
    high_priority_count = db.Column(db.Integer, default=0)
    
    # 时间戳
    computed_at = db.Column(db.DateTime, default=datetime.now)  # 计算时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    __table_args__ = (
        db.UniqueConstraint('version', name='unique_version_stats'),
    )


class ScriptStabilitySummary(db.Model):
    """脚本稳定性汇总表 - 预计算每个脚本的稳定性标记"""
    __tablename__ = 'script_stability_summary'
    
    id = db.Column(db.Integer, primary_key=True)
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'), nullable=False, unique=True)
    version = db.Column(db.String(20), nullable=False, index=True)
    
    # 最近执行统计（预计算）
    recent_5_executions = db.Column(db.Text)  # JSON存储最近5次状态
    recent_5_ok_count = db.Column(db.Integer, default=0)  # 最近5次OK数
    recent_5_fail_count = db.Column(db.Integer, default=0)  # 最近5次失败数
    
    # 稳定性标记（预计算）
    is_stable = db.Column(db.Boolean, default=False)  # 最近5次全OK
    is_frequent_fail = db.Column(db.Boolean, default=False)  # 最近5次失败率>=80%
    is_high_priority = db.Column(db.Boolean, default=False)  # 连续9次OK后失败
    
    # NG状态标记
    is_ng_script = db.Column(db.Boolean, default=False)  # 最近3次全非OK
    
    # 统计数据
    total_executions = db.Column(db.Integer, default=0)  # 总执行次数
    fail_rate = db.Column(db.Float, default=0.0)  # 失败率
    
    # 时间戳
    computed_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    script = db.relationship('TestScript', backref='stability_summary', uselist=False, lazy=True)


class BugInfo(db.Model):
    """BUG信息表 - 存储发现的BUG详情"""
    __tablename__ = 'bug_info'
    
    id = db.Column(db.Integer, primary_key=True)
    bug_ticket = db.Column(db.String(100), nullable=False)  # BUG单号（允许同一单号对应多个脚本）
    script_id = db.Column(db.Integer, db.ForeignKey('test_scripts.id'))  # 关联脚本
    script_name = db.Column(db.String(255))  # 脚本名称（冗余存储）
    
    # 发现来源
    discovery_source = db.Column(db.String(50), default='ng_analysis')  # 来源: ng_analysis, ng_fixed, manual_import
    ng_analysis_id = db.Column(db.Integer, db.ForeignKey('ng_analyses.id'))  # 关联NG分析记录
    ng_fixed_id = db.Column(db.Integer, db.ForeignKey('ng_fixed.id'))  # 关联NG修复记录
    discovered_at = db.Column(db.DateTime, default=datetime.now)  # 发现时间
    discoverer = db.Column(db.String(100))  # 发现人
    
    # BUG信息
    title = db.Column(db.String(255))  # BUG标题
    description = db.Column(db.Text)  # BUG描述
    severity = db.Column(db.String(20))  # 严重程度: critical, major, minor
    status = db.Column(db.String(20), default='open')  # 状态: open, in_progress, resolved, closed
    team_name = db.Column(db.String(100))  # 责任小组
    fix_type = db.Column(db.String(50))  # 修复类型
    
    # 外部系统信息
    external_system = db.Column(db.String(50))  # 外部系统: jira, gerrit, internal
    external_url = db.Column(db.String(255))  # 外部系统链接
    
    # 解决信息
    resolved_at = db.Column(db.DateTime)  # 解决时间
    resolver = db.Column(db.String(100))  # 解决人
    resolution_note = db.Column(db.Text)  # 解决说明
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    script = db.relationship('TestScript', backref='bugs', lazy=True)
    ng_analysis = db.relationship('NGAnalysis', backref='bug_info', uselist=False, lazy=True)
    ng_fixed = db.relationship('NGFixed', backref='bug_info', uselist=False, lazy=True)
