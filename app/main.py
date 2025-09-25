from fastapi import FastAPI, Request
import logging
import uuid
from app.core.config import settings
from app.api.router import api_router
from app.services.cron_jobs import start_scheduler
from app.core.logging import setup_logging


def create_app() -> FastAPI:
    setup_logging(settings.log_level)
    application = FastAPI(title=settings.app_name)
    logger = logging.getLogger(__name__)

    @application.middleware("http")
    async def add_request_id(request: Request, call_next):
        req_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["x-request-id"] = req_id
        return response

    application.include_router(api_router, prefix=settings.api_prefix)
    # start scheduler
    start_scheduler()
    logger.info("app_started", extra={"env": settings.app_env, "api_prefix": settings.api_prefix})
    return application


app = create_app()


