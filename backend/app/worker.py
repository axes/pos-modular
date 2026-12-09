"""Procesa en segundo plano la cola de boletas pendientes y envíos a Softland."""

import logging
import threading

from app.config import settings
from app.db import SessionLocal

log = logging.getLogger("pos.cola")


class Cola:
    def __init__(self) -> None:
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None

    def iniciar(self) -> None:
        if not settings.cola_activa or self._hilo:
            return
        self._hilo = threading.Thread(target=self._ciclo, name="cola-integraciones", daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._parar.set()
        if self._hilo:
            self._hilo.join(timeout=5)

    def _ciclo(self) -> None:
        from app.services.documentos import procesar_cola

        while not self._parar.wait(settings.cola_intervalo_segundos):
            try:
                with SessionLocal() as db:
                    r = procesar_cola(db)
                if any(r.values()):
                    log.info("Cola procesada: %s", r)
            except Exception:  # la cola nunca debe detener el servidor
                log.exception("Error procesando la cola de integraciones")


cola = Cola()
