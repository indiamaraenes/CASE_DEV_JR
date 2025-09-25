from datetime import date, datetime, timedelta
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Symbol, JobRun
from app.services.data_service import fetch_ohlcv, upsert_prices, compute_and_store_indicators
from app.core.config import settings


def run_daily_indicators():
    started = datetime.utcnow()
    status = "success"
    message = ""
    try:
        with get_session() as session:
            symbols = session.execute(select(Symbol)).scalars().all()
            for s in symbols:
                df = fetch_ohlcv(s.ticker)
                upsert_prices(session, s, df)
                compute_and_store_indicators(
                    session,
                    s,
                    df,
                    [
                        {"name": "sma", "params": {"window": 50}},
                        {"name": "sma", "params": {"window": 200}},
                        {"name": "donchian_high", "params": {"window": 20}},
                        {"name": "donchian_low", "params": {"window": 10}},
                    ],
                )
    except Exception as e:
        status = "error"
        message = str(e)
    finally:
        finished = datetime.utcnow()
        with get_session() as session:
            session.add(
                JobRun(job_name="daily_indicators", started_at=started, finished_at=finished, status=status, message=message)
            )


def run_health_check():
    started = datetime.utcnow()
    status = "success"
    message = ""
    try:
        with get_session() as session:
            session.execute("SELECT 1")
    except Exception as e:
        status = "error"
        message = str(e)
    finally:
        finished = datetime.utcnow()
        with get_session() as session:
            session.add(
                JobRun(job_name="health_check", started_at=started, finished_at=finished, status=status, message=message)
            )


def start_scheduler():
    logger = logging.getLogger(__name__)
    scheduler = BackgroundScheduler(timezone=settings.cron_tz)
    # daily indicators via CRON expression
    try:
        scheduler.add_job(run_daily_indicators, CronTrigger.from_crontab(settings.daily_indicators_cron, timezone=settings.cron_tz))
    except Exception as e:
        logger.error("invalid_cron", extra={"cron": settings.daily_indicators_cron, "error": str(e)})
        # fallback padrão
        scheduler.add_job(run_daily_indicators, "cron", hour=0, minute=30)

    scheduler.add_job(run_health_check, "interval", minutes=settings.health_check_interval_min)
    scheduler.start()
    logger.info("scheduler_started", extra={
        "cron_tz": settings.cron_tz,
        "daily_indicators_cron": settings.daily_indicators_cron,
        "health_check_interval_min": settings.health_check_interval_min,
    })
    return scheduler


