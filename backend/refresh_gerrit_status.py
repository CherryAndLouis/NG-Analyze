"""
定时刷新Gerrit评审状态
可通过scheduler.py调度，每天固定时间运行
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from models import db, TestScript, NGFixed
from config import Config
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('gerrit_refresh.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)


def refresh_all_gerrit_status(version='V9'):
    """刷新所有有Gerrit变更ID的评审状态"""
    with app.app_context():
        logger.info(f"开始刷新Gerrit状态，版本: {version}")
        
        # 获取所有有Gerrit变更ID的记录（包括gerrit_status为NULL的记录）
        fixed_records = NGFixed.query.join(TestScript).filter(
            TestScript.version == version,
            NGFixed.gerrit_change_id != None,
            NGFixed.gerrit_change_id != ''
        ).all()
        
        if not fixed_records:
            logger.info("没有需要刷新的记录")
            return {'updated': 0, 'failed': 0, 'total': 0}
        
        logger.info(f"找到 {len(fixed_records)} 条待刷新记录")
        
        updated = 0
        failed = 0
        
        from gerrit_api import check_gerrit_review_status
        
        for fixed in fixed_records:
            if not fixed.gerrit_change_id:
                continue
            try:
                result = check_gerrit_review_status(fixed.gerrit_change_id)
                
                # 检查是否成功获取状态
                if not result.get('success', False):
                    # Gerrit API调用失败，不更新数据库状态
                    failed += 1
                    logger.warning(f"Gerrit API调用失败 {fixed.id}，跳过更新，保留原状态")
                    continue
                
                # 每条记录单独更新和commit，避免数据库锁问题
                try:
                    old_status = fixed.gerrit_status
                    fixed.gerrit_status = result['status']
                    fixed.gerrit_checked_at = datetime.now()
                    db.session.commit()
                    
                    logger.info(f"  {fixed.script.script_name if fixed.script else fixed.id}: {old_status} -> {result['status']}")
                    updated += 1
                except Exception as db_error:
                    db.session.rollback()
                    failed += 1
                    logger.error(f"数据库更新失败 {fixed.id}: {db_error}")
                    
            except Exception as e:
                failed += 1
                logger.error(f"Gerrit API调用失败 {fixed.id}: {e}")
        
        logger.info(f"刷新完成: 更新 {updated} 条，失败 {failed} 条")
        
        return {
            'updated': updated,
            'failed': failed,
            'total': len(fixed_records)
        }


def get_gerrit_status_summary(version='V9'):
    """获取Gerrit状态统计"""
    with app.app_context():
        from sqlalchemy import func
        
        # 按状态分组统计
        result = db.session.query(
            NGFixed.gerrit_status,
            func.count(NGFixed.id)
        ).join(TestScript).filter(
            TestScript.version == version
        ).group_by(NGFixed.gerrit_status).all()
        
        logger.info("Gerrit状态统计:")
        for status, count in result:
            logger.info(f"  {status or '无状态'}: {count}")
        
        return dict(result)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='刷新Gerrit评审状态')
    parser.add_argument('--version', default='V9', help='版本号')
    parser.add_argument('--summary', action='store_true', help='只显示统计信息')
    args = parser.parse_args()
    
    if args.summary:
        get_gerrit_status_summary(args.version)
    else:
        refresh_all_gerrit_status(args.version)
