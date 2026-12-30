import logging
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from src.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health-check")
def health_check(db: Session = Depends(get_db)):
    try:
        # A sessão só abre a conexão na primeira query
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as e:
        logger.error("Health check falhou: %s", e)
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": "disconnected"},
        )
    return {"status": "ok", "database": "connected"}
