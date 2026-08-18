import os

class Config:
    # MySQL数据库配置
    MYSQL_HOST = os.getenv('MYSQL_HOST', '55.96.80.202')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'comwaretest')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '123456')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'test_dashboard')
    
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 数据库连接池配置（针对MySQL max_connections=300优化）
    # Flask-SQLAlchemy 3.x 需要使用 SQLALCHEMY_ENGINE_OPTIONS 字典方式
    # Web服务使用此连接池，后台同步服务使用独立的sync_db_config.py
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 30,           # Web服务连接池大小
        'max_overflow': 10,        # 超出连接池时的额外连接数
        'pool_timeout': 30,        # 等待连接超时时间（秒）
        'pool_recycle': 1800,      # 连接回收时间（30分钟）
        'pool_pre_ping': True,     # 使用前检查连接是否有效
    }
    
    # ITC接口配置
    ITC_API_URL = os.getenv('ITC_API_URL', 'http://your-itc-api.com/execute')
    
    # API配置
    API_URL_SCRIPTS = os.getenv('API_URL_SCRIPTS', 'http://your-api.com/scripts')
    API_URL_POINTS = os.getenv('API_URL_POINTS', 'http://your-api.com/points')
    
    # 统计配置：新增脚本宽限期
    # 开启后，新增未满指定天数且无有效结果的脚本不计入统计
    # 有效结果：status 不为 NULL 且不为空字符串
    EXCLUDE_NEW_SCRIPTS_WITHOUT_RESULT = True  # 是否启用排除逻辑
    NEW_SCRIPT_GRACE_DAYS = 3                  # 新增脚本宽限期（天）
