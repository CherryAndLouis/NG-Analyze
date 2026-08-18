"""
统一日志配置模块
所有服务的日志都输出到固定的 log 文件夹
"""
import os
import logging
from logging.handlers import TimedRotatingFileHandler

# 获取项目根目录和log目录
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(os.path.dirname(BACKEND_DIR), 'log')

# 确保log目录存在
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)


def setup_logger(name: str, log_file: str = None, level: int = logging.INFO, 
                 console: bool = True, rotating: bool = True) -> logging.Logger:
    """
    配置日志处理器
    
    Args:
        name: 日志名称（通常是 __name__）
        log_file: 日志文件名（不含路径），默认使用 name.log
        level: 日志级别
        console: 是否输出到控制台
        rotating: 是否按天轮转
        
    Returns:
        配置好的 Logger 对象
    """
    # 确定日志文件名
    if log_file is None:
        log_file = f"{name.split('.')[-1]}.log"
    
    log_path = os.path.join(LOG_DIR, log_file)
    
    # 创建或获取logger
    logger = logging.getLogger(name)
    
    # 避免重复配置
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 文件处理器
    if rotating:
        file_handler = TimedRotatingFileHandler(
            log_path,
            when='midnight',
            interval=1,
            backupCount=30,
            encoding='utf-8'
        )
        file_handler.suffix = '%Y-%m-%d'
    else:
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
    
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 控制台处理器
    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


def get_log_dir() -> str:
    """获取日志目录路径"""
    return LOG_DIR


# 预定义的日志配置
def setup_app_logger():
    """配置 Flask app 日志"""
    return setup_logger('app', 'app.log')


def setup_scheduler_logger():
    """配置 scheduler 日志"""
    return setup_logger('scheduler', 'scheduler.log')


def setup_sync_logger():
    """配置同步服务日志"""
    return setup_logger('sync', 'sync.log')


def setup_ai_analysis_logger():
    """配置 AI 分析日志"""
    return setup_logger('ai_analysis', 'ai_analysis.log')


def setup_svn_sync_logger():
    """配置 SVN 同步日志"""
    return setup_logger('svn_sync', 'svn_sync.log')


# 用于其他模块导入使用的便捷函数
def get_logger(name: str) -> logging.Logger:
    """
    获取已配置的 logger，如果未配置则自动配置
    
    Args:
        name: 日志名称
        
    Returns:
        Logger 对象
    """
    return setup_logger(name)