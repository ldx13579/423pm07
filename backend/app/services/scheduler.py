import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import pytz

from app.config import settings
from app.database import SessionLocal
from app.services.notification_service import NotificationService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler: BackgroundScheduler = None

def daily_reminder_task():
    """每日定时任务 - 发送预约提醒和第二针提醒"""
    logger.info(f"[{datetime.now()}] 开始执行每日提醒任务...")
    
    db = SessionLocal()
    try:
        results = NotificationService.run_all_reminder_tasks(db)
        logger.info(f"每日提醒任务执行结果: {results}")
    except Exception as e:
        logger.error(f"每日提醒任务执行失败: {str(e)}")
    finally:
        db.close()
    
    logger.info(f"[{datetime.now()}] 每日提醒任务执行完成")

def observation_reminder_task():
    """定时任务 - 检查留观结束提醒"""
    logger.info(f"[{datetime.now()}] 开始执行留观提醒检查任务...")
    
    db = SessionLocal()
    try:
        result = NotificationService.check_and_send_observation_reminders(db)
        logger.info(f"留观提醒检查任务执行结果: {result}")
    except Exception as e:
        logger.error(f"留观提醒检查任务执行失败: {str(e)}")
    finally:
        db.close()

def start_scheduler():
    """启动调度器"""
    global scheduler
    
    if not settings.SCHEDULER_ENABLED:
        logger.info("调度器已在配置中禁用")
        return
    
    scheduler = BackgroundScheduler(timezone=pytz.timezone(settings.SCHEDULER_TIMEZONE))
    
    scheduler.add_job(
        daily_reminder_task,
        CronTrigger(hour=8, minute=0, timezone=settings.SCHEDULER_TIMEZONE),
        id="daily_reminder_task",
        name="每日提醒任务",
        replace_existing=True
    )
    
    scheduler.add_job(
        observation_reminder_task,
        IntervalTrigger(minutes=5),
        id="observation_reminder_task",
        name="留观提醒检查任务",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("调度器已启动")
    logger.info("已注册的任务:")
    for job in scheduler.get_jobs():
        logger.info(f"  - {job.name} (ID: {job.id}, 下次执行: {job.next_run_time})")

def stop_scheduler():
    """停止调度器"""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        logger.info("调度器已停止")

def run_task_now(task_name: str):
    """立即执行指定任务"""
    db = SessionLocal()
    try:
        if task_name == "daily":
            return NotificationService.run_all_reminder_tasks(db)
        elif task_name == "observation":
            return NotificationService.check_and_send_observation_reminders(db)
        else:
            raise ValueError(f"未知的任务名称: {task_name}")
    finally:
        db.close()
