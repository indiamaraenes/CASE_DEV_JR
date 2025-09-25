from datetime import date
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sklearn.linear_model import LogisticRegression
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Symbol, Price


class TrainBody(BaseModel):
    ticker: str
    start_date: date | None = None
    end_date: date | None = None
    lookback: int = 10


router = APIRouter()


@router.post("/ml/train")
def train_model(body: TrainBody):
    with get_session() as session:
        symbol = session.execute(select(Symbol).where(Symbol.ticker == body.ticker)).scalar_one_or_none()
        if symbol is None:
            raise HTTPException(status_code=404, detail="Ticker não cadastrado")
        q = select(Price).where(Price.symbol_id == symbol.id)
        if body.start_date:
            q = q.where(Price.date >= body.start_date)
        if body.end_date:
            q = q.where(Price.date <= body.end_date)
        q = q.order_by(Price.date)
        rows = session.execute(q).scalars().all()
        if not rows:
            raise HTTPException(status_code=400, detail="Sem dados de preço")

        close = pd.Series([r.close for r in rows])
        ret1 = close.pct_change().fillna(0.0)
        feat = pd.concat([
            ret1.shift(i) for i in range(1, body.lookback + 1)
        ], axis=1).fillna(0.0).values
        y = (ret1.shift(-1) > 0).astype(int).values
        X = feat[:-1]
        y = y[:-1]
        if len(X) < 50:
            raise HTTPException(status_code=400, detail="Dados insuficientes para treino")

        split = int(len(X) * 0.7)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        model = LogisticRegression(max_iter=1000)
        model.fit(X_train, y_train)
        acc = float(model.score(X_test, y_test)) if len(X_test) > 0 else 0.0

    return {"accuracy": acc, "n_train": int(len(X_train)), "n_test": int(len(X_test))}


