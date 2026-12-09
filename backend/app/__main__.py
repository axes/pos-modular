"""Inicia el servidor POS en la red local: `python -m app`."""

import socket

import uvicorn

from app.config import settings


def _ip_local() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


if __name__ == "__main__":
    print(f"POS Modular — este PC:        http://localhost:{settings.port}")
    print(f"POS Modular — otros terminales: http://{_ip_local()}:{settings.port}")
    uvicorn.run("app.main:app", host=settings.host, port=settings.port)
