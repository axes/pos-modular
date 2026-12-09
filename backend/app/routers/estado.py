from fastapi import APIRouter

from app.integraciones import red

router = APIRouter(prefix="/api/v1", tags=["estado"])


@router.get("/estado/conexiones", summary="Semáforo: internet, Blueline y Softland (verificación TCP, en caché)")
def conexiones(forzar: bool = False):
    return red.estado_conexiones(forzar)
