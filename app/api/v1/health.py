from fastapi import APIRouter
from sqlalchemy import text
from app.db.session import get_session


router = APIRouter()


@router.get("/health")
def health():
    with get_session() as session:
        try:
            session.execute(text("SELECT 1"))
            db_status = "ok"
        except Exception:
            db_status = "error"
    return {"status": "ok", "db": db_status}


