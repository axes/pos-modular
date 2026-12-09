"""Zona horaria de operación. Se guarda en UTC y se presenta en la zona configurada (America/Santiago)."""

from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import PlainSerializer

from app.config import settings

ZONA = ZoneInfo(settings.zona_horaria)


def ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


def a_local(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZONA)


def inicio_dia_local(d: date) -> datetime:
    """Inicio del día d en la zona de operación, expresado en UTC (para filtrar en la base)."""
    return datetime.combine(d, time.min, tzinfo=ZONA).astimezone(timezone.utc)


def fin_dia_local(d: date) -> datetime:
    return inicio_dia_local(d + timedelta(days=1))


# Tipo para los esquemas de respuesta: toda fecha y hora sale en hora local con su desfase (p. ej. -03:00).
FechaHora = Annotated[datetime, PlainSerializer(lambda dt: a_local(dt).isoformat(), return_type=str)]
