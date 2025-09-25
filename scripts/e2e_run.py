from __future__ import annotations

import os
import time
import json
import requests


API = os.getenv("API_URL", "http://localhost:8000/api/v1")


def main() -> int:
    print("[1/4] Health...")
    r = requests.get(f"{API}/health", timeout=30)
    r.raise_for_status()
    print(r.json())

    print("[2/4] Seed symbols...")
    # prefer server-side endpoint in real-world; here we reuse existing script behavior via API /symbols
    for t in ["PETR4.SA", "VALE3.SA"]:
        payload = {"ticker": t}
        r = requests.post(f"{API}/symbols", json=payload, timeout=30)
        r.raise_for_status()
        print("seed:", t, r.json())

    print("[3/4] Update indicators...")
    def try_update(ticker: str, with_dates: bool = True):
        payload = {"ticker": ticker, "interval": "1d"}
        if with_dates:
            payload.update({"start_date": "2021-01-01", "end_date": "2024-12-31"})
        r = requests.post(f"{API}/data/indicators/update", json=payload, timeout=600)
        return r

    r = try_update("PETR4.SA", with_dates=True)
    if r.status_code == 400:
        print("Yahoo sem dados com datas; tentando sem datas...")
        r = try_update("PETR4.SA", with_dates=False)
    if r.status_code == 400:
        print("PETR4.SA sem dados; tentando AAPL...")
        r = try_update("AAPL", with_dates=False)
    r.raise_for_status()
    print(r.json())

    print("[4/4] Run backtest...")
    bt = {
        "ticker": "PETR4.SA",
        "start_date": "2021-01-01",
        "end_date": "2024-12-31",
        "strategy_type": "sma_cross",
        "strategy_params": {"fast": 50, "slow": 200},
        "initial_cash": 100000,
        "commission": 0.001,
        "timeframe": "1d",
    }
    r = requests.post(f"{API}/backtests/run", json=bt, timeout=1200)
    r.raise_for_status()
    data = r.json()
    print("run:", data)
    bt_id = data.get("id")
    if not bt_id:
        raise SystemExit("Backtest id não retornado")

    # fetch results
    time.sleep(1)
    r = requests.get(f"{API}/backtests/{bt_id}/results", timeout=600)
    r.raise_for_status()
    res = r.json()
    print("metrics:", json.dumps(res.get("metrics"), ensure_ascii=False))
    print("trades:", len(res.get("trades", [])))
    print("daily_positions:", len(res.get("daily_positions", [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


