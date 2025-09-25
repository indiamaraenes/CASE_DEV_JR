from __future__ import annotations

from datetime import datetime, date
import os
import hashlib
from typing import Iterable

import pandas as pd
import yfinance as yf
from requests import Session as ReqSession
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from ta.momentum import RSIIndicator
from ta.trend import SMAIndicator
from pandas_datareader import data as pdr

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Price, Symbol, Indicator


def _make_session() -> ReqSession:
    session = ReqSession()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
    })
    retry = Retry(total=5, backoff_factor=1.0, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["GET"]) 
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def fetch_ohlcv_yf(ticker: str, start: date | None = None, end: date | None = None, interval: str = "1d") -> pd.DataFrame:
    session = _make_session()
    candidates: list[str] = [ticker]
    # variações comuns para B3
    if ticker.endswith(".SA"):
        base = ticker.replace(".SA", "")
        candidates.extend([base + ".SA", base + ".SAO", base])
    else:
        candidates.append(ticker + ".SA")

    intervals_try = [interval]
    if interval != "1d":
        intervals_try.append("1d")
    intervals_try.extend(["1wk", "1mo"])  # se diário falhar, tentar semanal/mensal

    for tk in dict.fromkeys(candidates):
        for itv in dict.fromkeys(intervals_try):
            try:
                df = yf.download(tk, start=start, end=end, interval=itv, auto_adjust=False, progress=False, session=session)
                if df is not None and not df.empty:
                    df = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
                    df.index = pd.to_datetime(df.index).date
                    return df[["open", "high", "low", "close", "volume"]]
            except Exception:
                continue
    return pd.DataFrame()


def fetch_ohlcv_stooq(ticker: str, start: date | None = None, end: date | None = None) -> pd.DataFrame:
    # Stooq uses different tickers; try raw ticker and without suffix
    tickers = [ticker]
    if ticker.endswith(".SA"):
        tickers.append(ticker.replace(".SA", ".SAO"))  # example mapping
        tickers.append(ticker.replace(".SA", ""))
    for t in tickers:
        try:
            df = pdr.DataReader(t, "stooq", start=start, end=end)
            if df is not None and not df.empty:
                df = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
                df.index = pd.to_datetime(df.index).date
                df = df.sort_index()
                return df[["open", "high", "low", "close", "volume"]]
        except Exception:
            continue
    return pd.DataFrame()


def _cache_path(ticker: str, start: date | None, end: date | None, interval: str) -> str:
    os.makedirs(".cache", exist_ok=True)
    key = f"{ticker}_{start}_{end}_{interval}".replace(":", "-")
    return os.path.join(".cache", f"{key}.csv")


def fetch_ohlcv(ticker: str, start: date | None = None, end: date | None = None, interval: str = "1d") -> pd.DataFrame:
    # cache read
    cp = _cache_path(ticker, start, end, interval)
    if os.path.exists(cp):
        try:
            df = pd.read_csv(cp, parse_dates=[0], index_col=0)
            df.index = df.index.date
            return df
        except Exception:
            pass

    df = fetch_ohlcv_yf(ticker, start, end, interval)
    if df.empty and start is None and end is None:
        # tentar yfinance com period=max quando não há datas, alguns tickers da B3 funcionam melhor
        try:
            session = _make_session()
            alt = yf.download(ticker, period="max", interval=interval, auto_adjust=False, progress=False, session=session)
            if alt is not None and not alt.empty:
                alt = alt.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
                alt.index = pd.to_datetime(alt.index).date
                df = alt[["open", "high", "low", "close", "volume"]]
        except Exception:
            pass
    if df.empty:
        df = fetch_ohlcv_stooq(ticker, start, end)
    if not df.empty:
        try:
            df.to_csv(cp)
        except Exception:
            pass
    return df


def upsert_prices(session: Session, symbol: Symbol, df: pd.DataFrame) -> int:
    inserted = 0
    if df.empty:
        return inserted
    for idx, row in df.iterrows():
        existing = session.execute(
            select(Price).where(Price.symbol_id == symbol.id, Price.date == idx)
        ).scalar_one_or_none()
        if existing:
            existing.open = float(row["open"])  # update if changed
            existing.high = float(row["high"])
            existing.low = float(row["low"])
            existing.close = float(row["close"])
            existing.volume = float(row["volume"]) if pd.notna(row["volume"]) else 0.0
        else:
            session.add(
                Price(
                    symbol_id=symbol.id,
                    date=idx,
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]) if pd.notna(row["volume"]) else 0.0,
                )
            )
            inserted += 1
    return inserted


def _hash_params(params: dict) -> str:
    payload = "|".join(f"{k}={v}" for k, v in sorted(params.items()))
    return hashlib.sha256(payload.encode()).hexdigest()[:32]


def compute_and_store_indicators(session: Session, symbol: Symbol, prices: pd.DataFrame, indicators: Iterable[dict]) -> int:
    if prices.empty:
        return 0
    count = 0
    s_close = pd.Series(prices["close"].values, index=pd.to_datetime(list(prices.index)))

    for ind in indicators:
        name = ind["name"]
        params = ind.get("params", {})
        params_hash = _hash_params(params)

        series = None
        if name == "sma":
            window = int(params.get("window", 20))
            series = SMAIndicator(close=s_close, window=window).sma_indicator()
        elif name == "donchian_high":
            window = int(params.get("window", 20))
            series = s_close.rolling(window).max()
        elif name == "donchian_low":
            window = int(params.get("window", 20))
            series = s_close.rolling(window).min()
        elif name == "rsi":
            window = int(params.get("window", 14))
            series = RSIIndicator(close=s_close, window=window).rsi()
        elif name == "momentum":
            window = int(params.get("window", 60))
            series = s_close.pct_change(periods=window)
        else:
            continue

        if series is None:
            continue

        series = series.dropna()
        for ts, val in series.items():
            d = ts.date()
            existing = session.execute(
                select(Indicator).where(
                    Indicator.symbol_id == symbol.id,
                    Indicator.date == d,
                    Indicator.name == name,
                    Indicator.params_hash == params_hash,
                )
            ).scalar_one_or_none()
            if existing:
                existing.value = float(val)
            else:
                session.add(
                    Indicator(
                        symbol_id=symbol.id,
                        date=d,
                        name=name,
                        value=float(val),
                        params_hash=params_hash,
                    )
                )
                count += 1
    return count


