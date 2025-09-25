from datetime import date
from typing import Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Backtest, Metric, Trade, DailyPosition
from app.services.backtest_service import run_backtest


class RunBacktestBody(BaseModel):
    ticker: str
    start_date: date
    end_date: date
    strategy_type: str
    strategy_params: dict[str, Any] | None = None
    initial_cash: float = 100000.0
    commission: float = 0.0
    timeframe: str = "1d"


router = APIRouter()


@router.post("/backtests/run")
def run_backtest_endpoint(body: RunBacktestBody):
    with get_session() as session:
        bt = Backtest(
            ticker=body.ticker,
            start_date=body.start_date,
            end_date=body.end_date,
            strategy_type=body.strategy_type,
            strategy_params_json=body.strategy_params or {},
            initial_cash=body.initial_cash,
            commission=body.commission,
            status="running",
        )
        session.add(bt)
        session.flush()

        try:
            run_backtest(session, bt)
        except Exception as e:
            bt.status = "error"
            raise HTTPException(status_code=500, detail=str(e))

        return {"id": bt.id, "status": bt.status}


@router.get("/backtests/{backtest_id}/results")
def get_backtest_results(backtest_id: int):
    with get_session() as session:
        bt = session.get(Backtest, backtest_id)
        if bt is None:
            raise HTTPException(status_code=404, detail="Backtest não encontrado")

        metrics = session.execute(select(Metric).where(Metric.backtest_id == backtest_id)).scalars().all()
        trades = session.execute(select(Trade).where(Trade.backtest_id == backtest_id).order_by(Trade.date)).scalars().all()
        daily = session.execute(select(DailyPosition).where(DailyPosition.backtest_id == backtest_id).order_by(DailyPosition.date)).scalars().all()

    return {
        "backtest_id": backtest_id,
        "metrics": [
            {
                "total_return": m.total_return,
                "sharpe": m.sharpe,
                "max_drawdown": m.max_drawdown,
                "win_rate": m.win_rate,
                "avg_trade_return": m.avg_trade_return,
            }
            for m in metrics
        ],
        "trades": [
            {
                "date": t.date.isoformat(),
                "side": t.side,
                "price": t.price,
                "size": t.size,
                "commission": t.commission,
                "pnl": t.pnl,
            }
            for t in trades
        ],
        "daily_positions": [
            {
                "date": d.date.isoformat(),
                "position_size": d.position_size,
                "cash": d.cash,
                "equity": d.equity,
                "drawdown": d.drawdown,
            }
            for d in daily
        ],
    }


@router.get("/backtests")
def list_backtests(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    ticker: str | None = None,
    strategy_type: str | None = None,
):
    with get_session() as session:
        q = select(Backtest)
        if ticker:
            q = q.where(Backtest.ticker == ticker)
        if strategy_type:
            q = q.where(Backtest.strategy_type == strategy_type)
        q = q.order_by(Backtest.created_at.desc())
        rows = session.execute(q.limit(page_size).offset((page - 1) * page_size)).scalars().all()
        return [
            {
                "id": r.id,
                "created_at": r.created_at.isoformat(),
                "ticker": r.ticker,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "strategy_type": r.strategy_type,
                "status": r.status,
            }
            for r in rows
        ]


