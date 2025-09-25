from sqlalchemy import select
from app.db.session import get_session
from app.db.models import Symbol


DEFAULTS = [
    {"ticker": "PETR4.SA", "name": "Petrobras PN", "exchange": "B3", "currency": "BRL"},
    {"ticker": "VALE3.SA", "name": "Vale ON", "exchange": "B3", "currency": "BRL"},
    {"ticker": "ITUB4.SA", "name": "Itau Unibanco PN", "exchange": "B3", "currency": "BRL"},
    {"ticker": "BBDC4.SA", "name": "Bradesco PN", "exchange": "B3", "currency": "BRL"},
]


def main():
    with get_session() as session:
        for s in DEFAULTS:
            exists = session.execute(select(Symbol).where(Symbol.ticker == s["ticker"]))\
                .scalar_one_or_none()
            if exists is None:
                session.add(Symbol(**s))


if __name__ == "__main__":
    main()


