"""
自动重跑服务 - 带定时调度版本

这个版本会自动定期检查并重跑失败的脚本
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from auto_rerun_service import AutoRerunService, create_app, logger
from apscheduler.triggers.cron import CronTrigger
import time


class AutoRerunServiceWithScheduler(AutoRerunService):
    """带自动调度的重跑服务"""
    
    def __init__(self, app=None, auto_schedule=True):
        super().__init__(app)
        self.auto_schedule = auto_schedule
    
    def auto_rerun_job(self):
        """自动重跑任务 - 定时执行"""
        logger.info("=" * 80)
        logger.info("开始自动重跑任务")
        logger.info("=" * 80)
        
        try:
            # 检查是否有正在运行的任务
            with self.app.app_context():
                from models import RerunTask
                running_count = RerunTask.query.filter_by(status='running').count()
                
                if running_count >= self.max_concurrent_tasks:
                    logger.warning(f"当前运行任务数({running_count})已达上限，跳过本次自动重跑")
                    return
            
            # 启动重跑任务（只重跑失败的脚本）
            self.start_rerun_job(version='V9', task_type='failed')
            
            logger.info("自动重跑任务已触发")
            
        except Exception as e:
            logger.error(f"自动重跑任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def start_scheduler(self):
        """启动调度器 - 包含自动重跑任务"""
        # 调用父类的调度器启动（监控任务）
        super().start_scheduler()
        
        if self.auto_schedule:
            # 添加自动重跑任务 - 每天凌晨7点执行
            self.scheduler.add_job(
                self.auto_rerun_job,
                CronTrigger(hour=7, minute=0),
                id='auto_rerun_daily',
                name='每日自动重跑失败脚本',
                replace_existing=True
            )
            
            # 也可以配置为每6小时执行一次（取消注释即可）
            # self.scheduler.add_job(
            #     self.auto_rerun_job,
            #     CronTrigger(hour='*/6'),
            #     id='auto_rerun_6hours',
            #     name='每6小时自动重跑失败脚本',
            #     replace_existing=True
            # )
            
            logger.info("自动重跑调度已启用:")
            logger.info("  - 每天凌晨3点自动重跑失败脚本")


if __name__ == '__main__':
    # 创建应用
    app = create_app()
    
    # 创建服务实例（启用自动调度）
    service = AutoRerunServiceWithScheduler(app, auto_schedule=True)
    
    # 启动调度器
    service.start_scheduler()
    
    logger.info("\n" + "=" * 80)
    logger.info("自动重跑服务已启动（带自动调度）")
    logger.info("配置信息:")
    logger.info(f"  - 查询间隔: {service.check_interval}秒")
    logger.info(f"  - 任务超时: {service.task_timeout}秒（{service.task_timeout/3600:.1f}小时）")
    logger.info(f"  - 最大重试次数: {service.max_retry_count}")
    logger.info(f"  - 最大并发任务: {service.max_concurrent_tasks}")
    logger.info(f"  - 失败率阈值: {service.min_fail_rate*100}%")
    logger.info("\n调度任务:")
    logger.info("  - 监控运行中的任务: 每5分钟")
    logger.info("  - 处理重试任务: 每10分钟")
    logger.info("  - 自动重跑失败脚本: 每天凌晨3点")
    logger.info("\n按 Ctrl+C 停止服务")
    logger.info("=" * 80 + "\n")
    
    # 是否立即执行一次重跑？
    import sys
    if '--now' in sys.argv:
        logger.info("检测到 --now 参数，立即执行一次重跑...")
        service.auto_rerun_job()
    
    try:
        # 保持服务运行
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        logger.info("\n正在停止服务...")
        service.stop_scheduler()
        logger.info("服务已停止")
