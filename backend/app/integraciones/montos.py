"""Cálculo de neto e IVA para boletas (precios con IVA incluido), con redondeo al peso.

Caso real de referencia: total 19.000 → neto round(19.000 / 1,19) = 15.966; IVA = 19.000 − 15.966 = 3.034.
"""

from decimal import ROUND_HALF_UP, Decimal

from app.config import settings


def _factor() -> Decimal:
    return Decimal("1") + Decimal(str(settings.tasa_iva))


def redondear(x: Decimal) -> int:
    return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def neto_iva(total: int) -> tuple[int, int]:
    neto = redondear(Decimal(total) / _factor())
    return neto, total - neto


def netos_por_linea(totales_linea: list[int], neto_total: int) -> list[int]:
    """Reparte el neto total entre líneas (método del mayor resto) para que la suma cuadre exactamente."""
    if not totales_linea:
        return []
    exactos = [Decimal(t) / _factor() for t in totales_linea]
    base = [int(e) for e in exactos]  # truncado (valores no negativos)
    faltan = neto_total - sum(base)
    orden = sorted(range(len(exactos)), key=lambda i: exactos[i] - base[i], reverse=True)
    for i in orden[: max(faltan, 0)]:
        base[i] += 1
    return base


def precio_unitario_neto(neto_linea: int, cantidad: int) -> str:
    """Precio unitario neto como texto: entero si es exacto; si no, hasta 4 decimales (MontoItem sigue entero)."""
    valor = (Decimal(neto_linea) / Decimal(cantidad)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    texto = format(valor.normalize(), "f")
    return texto
