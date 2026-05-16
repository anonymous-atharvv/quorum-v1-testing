from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "quorum",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.tasks.survey_tasks",
        "app.workers.tasks.intelligence_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=240,
    worker_max_tasks_per_child=200,
    task_always_eager=settings.APP_ENV == "development",
    beat_schedule={
        "pattern-detector-weekly": {
            "task": "app.workers.tasks.intelligence_tasks.run_pattern_detection_task",
            "schedule": crontab(hour=3, minute=0, day_of_week=0),
        },
        "outcome-checkins-daily": {
            "task": "app.workers.tasks.intelligence_tasks.run_outcome_check_in_task",
            "schedule": crontab(hour=9, minute=0),
        },
        "cleanup-expired-daily": {
            "task": "app.workers.tasks.intelligence_tasks.cleanup_expired_data_task",
            "schedule": crontab(hour=2, minute=0),
        },
    },
)
