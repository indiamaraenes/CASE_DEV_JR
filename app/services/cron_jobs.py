from datetime import date, datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Symbol, JobRun
from app.services.data_service import fetch_ohlcv, upsert_prices, compute_and_store_indicators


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
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(run_daily_indicators, "cron", hour=0, minute=30)  # 21:30 BRT ~ 00:30 UTC (aprox)
    scheduler.add_job(run_health_check, "interval", minutes=30)
    scheduler.start()
    return scheduler


