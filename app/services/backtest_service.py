from __future__ import annotations

from datetime import date
import backtrader as bt
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Price, Backtest, Trade, DailyPosition, Metric
from app.strategies.sma_cross import SmaCrossStrategy
from app.strategies.donchian import DonchianBreakoutStrategy
from app.strategies.momentum import MomentumStrategy


def _pandas_to_btfeed(df: pd.DataFrame) -> bt.feeds.PandasData:
    df_bt = df.copy()
    df_bt.index = pd.to_datetime(df_bt.index)
    df_bt.rename(columns={
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "volume": "volume",
    }, inplace=True)
    return bt.feeds.PandasData(dataname=df_bt)


def _load_prices(session: Session, ticker: str, start_date: date, end_date: date) -> pd.DataFrame:
    # Join via ticker -> symbol_id
    from app.db.models import Symbol

    symbol = session.execute(select(Symbol).where(Symbol.ticker == ticker)).scalar_one_or_none()
    if symbol is None:
        return pd.DataFrame()

    rows = session.execute(
        select(Price).where(Price.symbol_id == symbol.id, Price.date >= start_date, Price.date <= end_date).order_by(Price.date)
    ).scalars().all()
    if not rows:
        return pd.DataFrame()
    data = {
        "open": [r.open for r in rows],
        "high": [r.high for r in rows],
        "low": [r.low for r in rows],
        "close": [r.close for r in rows],
        "volume": [r.volume for r in rows],
    }
    idx = [r.date for r in rows]
    return pd.DataFrame(data, index=idx)


def _select_strategy(strategy_type: str):
    stype = strategy_type.lower()
    if stype == "sma_cross":
        return SmaCrossStrategy
    if stype == "donchian":
        return DonchianBreakoutStrategy
    if stype == "momentum":
        return MomentumStrategy
    raise ValueError("Unknown strategy_type")


def run_backtest(session: Session, bt_row: Backtest):
    prices = _load_prices(session, bt_row.ticker, bt_row.start_date, bt_row.end_date)
    if prices.empty:
        bt_row.status = "no_data"
        return

    cerebro = bt.Cerebro()
    data = _pandas_to_btfeed(prices)
    cerebro.adddata(data)

    strategy_cls = _select_strategy(bt_row.strategy_type)
    cerebro.addstrategy(strategy_cls, **(bt_row.strategy_params_json or {}))

    cerebro.broker.setcash(bt_row.initial_cash)
    cerebro.broker.setcommission(bt_row.commission)

    result = cerebro.run()
    strat = result[0]

    # collect metrics
    equity = [d["equity"] for d in strat._daily]
    if equity:
        total_return = (equity[-1] / equity[0]) - 1.0
        # simple sharpe approximation: daily returns mean/std * sqrt(252)
        er = pd.Series(equity).pct_change().dropna()
        sharpe = (er.mean() / (er.std() + 1e-12)) * (252 ** 0.5) if not er.empty else 0.0
        drawdowns = (pd.Series(equity) / pd.Series(equity).cummax()) - 1.0
        max_dd = float(drawdowns.min()) if not drawdowns.empty else 0.0
    else:
        total_return = 0.0
        sharpe = 0.0
        max_dd = 0.0

    m = Metric(
        backtest_id=bt_row.id,
        total_return=float(total_return),
        sharpe=float(sharpe),
        max_drawdown=float(max_dd),
        win_rate=0.0,
        avg_trade_return=0.0,
    )
    session.add(m)

    for t in strat._trades:
        session.add(
            Trade(
                backtest_id=bt_row.id,
                date=t["datetime"],
                side=t["side"],
                price=t["price"],
                size=t["size"],
                commission=t.get("commission", 0.0),
                pnl=t.get("pnl", 0.0),
            )
        )

    for d in strat._daily:
        session.add(
            DailyPosition(
                backtest_id=bt_row.id,
                date=d["datetime"].date(),
                position_size=d["position_size"],
                cash=d["cash"],
                equity=d["equity"],
                drawdown=0.0,
            )
        )

    bt_row.status = "completed"


