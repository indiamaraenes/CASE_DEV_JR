from fastapi import FastAPI
from app.core.config import settings
from app.api.router import api_router
from app.services.cron_jobs import start_scheduler


def create_app() -> FastAPI:
    application = FastAPI(title=settings.app_name)
    application.include_router(api_router, prefix=settings.api_prefix)
    # start scheduler
    start_scheduler()
    return application


app = create_app()


