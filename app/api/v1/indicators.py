from datetime import date
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Symbol
from app.services.data_service import fetch_ohlcv, upsert_prices, compute_and_store_indicators


class UpdateIndicatorsBody(BaseModel):
    ticker: str = Field(..., description="Ticker do Yahoo Finance (ex: PETR4.SA)")
    start_date: date | None = None
    end_date: date | None = None
    interval: str = "1d"
    indicators: list[dict] = Field(
        default_factory=lambda: [
            {"name": "sma", "params": {"window": 50}},
            {"name": "sma", "params": {"window": 200}},
            {"name": "donchian_high", "params": {"window": 20}},
            {"name": "donchian_low", "params": {"window": 10}},
            {"name": "momentum", "params": {"window": 60}},
        ]
    )


router = APIRouter()


@router.post("/data/indicators/update")
def update_indicators(body: UpdateIndicatorsBody):
    with get_session() as session:
        symbol = session.execute(select(Symbol).where(Symbol.ticker == body.ticker)).scalar_one_or_none()
        if symbol is None:
            raise HTTPException(status_code=404, detail="Ticker não cadastrado. Rode o seed ou crie o símbolo.")

        df = fetch_ohlcv(body.ticker, body.start_date, body.end_date, body.interval)
        if df.empty:
            raise HTTPException(status_code=400, detail="Sem dados retornados do Yahoo.")

        inserted = upsert_prices(session, symbol, df)
        ind_count = compute_and_store_indicators(session, symbol, df, body.indicators)

    return {"ticker": body.ticker, "prices_inserted": inserted, "indicators_upserted": ind_count}


