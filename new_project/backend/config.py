import os

class Config:
    # MySQL数据库配置
    MYSQL_HOST = os.getenv('MYSQL_HOST', '55.96.80.202')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'comwaretest')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '123456')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'test_dashboard_all')
    
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_POOL_SIZE = 10
    SQLALCHEMY_POOL_RECYCLE = 3600
    
    # ITC接口配置
    ITC_API_URL = os.getenv('ITC_API_URL', 'http://your-itc-api.com/execute')
    
    # API配置
    API_URL_SCRIPTS = os.getenv('API_URL_SCRIPTS', 'http://your-api.com/scripts')
    API_URL_POINTS = os.getenv('API_URL_POINTS', 'http://your-api.com/points')
