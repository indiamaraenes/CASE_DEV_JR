from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.db.session import get_session
from app.db.models import Symbol


class SymbolBody(BaseModel):
    ticker: str
    name: str | None = None
    exchange: str | None = None
    currency: str | None = None


router = APIRouter()


@router.post("/symbols")
def create_symbol(body: SymbolBody):
    with get_session() as session:
        exists = session.execute(select(Symbol).where(Symbol.ticker == body.ticker)).scalar_one_or_none()
        if exists:
            return {"status": "exists", "id": exists.id}
        sym = Symbol(ticker=body.ticker, name=body.name, exchange=body.exchange, currency=body.currency)
        session.add(sym)
        session.flush()
        return {"status": "created", "id": sym.id}


