from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.tiempo import a_local, ahora_utc

router = APIRouter(tags=["salud"])


@router.get("/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "estado": "ok",
        "base_de_datos": "ok",
        "zona_horaria": settings.zona_horaria,
        "hora_local": a_local(ahora_utc()).isoformat(timespec="seconds"),
    }
