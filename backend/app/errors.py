"""Errores de dominio. Los servicios los lanzan; main.py los traduce a respuestas HTTP."""


class ErrorDominio(Exception):
    status_code = 400

    def __init__(self, detalle: str):
        super().__init__(detalle)
        self.detalle = detalle


class NoEncontrado(ErrorDominio):
    status_code = 404


class ConflictoRegla(ErrorDominio):
    """La operación no es válida en el estado actual (p. ej. caja cerrada, venta ya cancelada)."""

    status_code = 409


class DatoInvalido(ErrorDominio):
    status_code = 422


class NoAutorizado(ErrorDominio):
    status_code = 401


class AutorizacionRechazada(ErrorDominio):
    """Un tercero (p. ej. el administrador que autoriza un descuento) no validó sus credenciales.

    Es 403 y no 401: la sesión de quien hace la petición sigue siendo válida. Con 401 el frontend
    entendería "sesión expirada" y cerraría la sesión del cajero.
    """

    status_code = 403
