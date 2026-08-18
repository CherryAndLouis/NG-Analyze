"""
同步服务专用数据库配置

为后台同步服务(scheduler.py, sync_itc_results.py)提供独立的数据库连接池
与Web服务连接池隔离，避免资源竞争导致Web请求阻塞

连接分配（MySQL max_connections=300）:
- Web服务池: 30个
- 同步服务池: 10个（本文件）
- auto_rerun池: 5个
- 预留: 255个
"""
import os
import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.ext.declarative import declarative_base

logger = logging.getLogger(__name__)

# 数据库连接配置（与config.py保持一致）
SYNC_DATABASE_URI = (
    f"mysql+pymysql://{os.getenv('MYSQL_USER', 'comwaretest')}:"
    f"{os.getenv('MYSQL_PASSWORD', '123456')}@"
    f"{os.getenv('MYSQL_HOST', '55.96.80.202')}:"
    f"{int(os.getenv('MYSQL_PORT', 3306))}/"
    f"{os.getenv('MYSQL_DATABASE', 'test_dashboard')}?charset=utf8mb4"
)

# 同步服务独立连接池
# 特点：小而稳定，长时间任务不会阻塞Web服务
sync_engine = create_engine(
    SYNC_DATABASE_URI,
    pool_size=10,           # 同步服务基础连接数
    max_overflow=5,         # 超出时的额外连接数
    pool_pre_ping=True,     # 使用前检查连接有效性
    pool_recycle=1800,      # 30分钟回收连接
    pool_timeout=60,        # 等待连接超时60秒
    echo=False,             # 不打印SQL
    pool_use_lifo=True,     # LIFO模式，优先使用最近释放的连接
)

# 添加连接池状态监控事件
@event.listens_for(sync_engine, "checkout")
def receive_checkout(dbapi_connection, connection_record, connection_proxy):
    logger.debug(f"同步服务连接池: 检出连接")

@event.listens_for(sync_engine, "checkin")
def receive_checkin(dbapi_connection, connection_record):
    logger.debug(f"同步服务连接池: 归还连接")

# 线程安全的Session工厂
SyncSession = scoped_session(sessionmaker(bind=sync_engine))

# Base类用于模型定义（如果需要）
SyncBase = declarative_base()


def get_sync_session():
    """获取同步服务专用session
    
    使用示例:
        session = get_sync_session()
        try:
            scripts = session.query(TestScript).all()
            session.commit()
        finally:
            session.close()
    """
    return SyncSession()


def close_sync_session():
    """关闭并释放连接回池
    
    重要：在长时间任务完成后调用，确保连接被正确释放
    """
    SyncSession.remove()


def get_sync_engine():
    """获取同步服务的engine对象"""
    return sync_engine


def dispose_sync_engine():
    """销毁连接池（服务停止时调用）"""
    sync_engine.dispose()
    logger.info("同步服务连接池已销毁")