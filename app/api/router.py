from fastapi import APIRouter
from app.api.v1.health import router as health_router
from app.api.v1.indicators import router as indicators_router
from app.api.v1.backtests import router as backtests_router
from app.api.v1.symbols import router as symbols_router
from app.api.v1.ml import router as ml_router


api_router = APIRouter()
api_router.include_router(health_router, tags=["health"]) 
api_router.include_router(indicators_router, tags=["indicators"]) 
api_router.include_router(backtests_router, tags=["backtests"]) 
api_router.include_router(symbols_router, tags=["symbols"]) 
api_router.include_router(ml_router, tags=["ml"]) 


