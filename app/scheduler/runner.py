from apscheduler.schedulers.blocking import BlockingScheduler

from app.core.config import get_settings
from app.db.session import init_db
from app.scheduler.jobs import run_reminder_job, run_sync_job


def main() -> None:
    settings = get_settings()
    init_db()
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(run_sync_job, "interval", hours=settings.sync_cron_hours, id="concert-sync")
    scheduler.add_job(run_reminder_job, "interval", hours=1, id="reminder-check")
    scheduler.start()


if __name__ == "__main__":
    main()
