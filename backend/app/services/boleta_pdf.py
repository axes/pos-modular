"""Boleta en PDF de 80 mm: sirve como impresión (impresora simulada) y como adjunto del email.

Reproduce el ticket térmico: emisor, folio, detalle, neto/IVA/total, pago y timbre (TED) en PDF417.
"""

from fpdf import FPDF
from pdf417gen import encode, render_image

from app.config import settings
from app.tiempo import a_local

ANCHO = 80  # mm, papel térmico
MARGEN = 4
UTIL = ANCHO - 2 * MARGEN
LINEA = 4.2  # mm por línea de texto


def pesos(n: int | None) -> str:
    return "$" + f"{n or 0:,}".replace(",", ".")


def _texto(s: str) -> str:
    # Las fuentes base del PDF usan Latin-1: se reemplaza lo que no cabe (p. ej. emojis o "—").
    return s.replace("—", "-").replace("–", "-").encode("latin-1", "replace").decode("latin-1")


def _timbre(ted: str):
    # Parámetros del timbre SII: nivel de corrección 5; columnas ajustadas al ancho del papel.
    codigos = encode(ted, columns=12, security_level=5)
    return render_image(codigos, scale=2, ratio=2, padding=0)


class _Boleta(FPDF):
    def __init__(self, alto: float):
        super().__init__(unit="mm", format=(ANCHO, alto))
        self.set_margins(MARGEN, MARGEN, MARGEN)
        self.set_auto_page_break(False)
        self.add_page()
        self.set_font("Courier", size=8.5)

    def centro(self, t: str, negrita: bool = False, tam: float = 8.5):
        self.set_font("Courier", "B" if negrita else "", tam)
        self.multi_cell(UTIL, LINEA, _texto(t), align="C", new_x="LMARGIN", new_y="NEXT")

    def izq(self, t: str, negrita: bool = False):
        self.set_font("Courier", "B" if negrita else "", 8.5)
        self.multi_cell(UTIL, LINEA, _texto(t), new_x="LMARGIN", new_y="NEXT")

    def par(self, a: str, b: str, negrita: bool = False, tam: float = 8.5):
        self.set_font("Courier", "B" if negrita else "", tam)
        y = self.get_y()
        self.cell(UTIL, LINEA + (tam - 8.5) * 0.3, _texto(a))
        self.set_xy(MARGEN, y)
        self.cell(UTIL, LINEA + (tam - 8.5) * 0.3, _texto(b), align="R", new_x="LMARGIN", new_y="NEXT")

    def separador(self):
        y = self.get_y() + 1
        self.set_dash_pattern(dash=0.8, gap=0.6)
        self.line(MARGEN, y, ANCHO - MARGEN, y)
        self.set_dash_pattern()
        self.set_y(y + 1.5)


def _dibujar(pdf: _Boleta, venta, doc, timbre) -> float:
    s = settings
    pdf.centro(s.dte_razon_social, negrita=True)
    pdf.centro(f"RUT {s.dte_rut_emisor}")
    pdf.centro(s.dte_giro)
    pdf.centro(f"{s.dte_direccion}, {s.dte_comuna}" if s.dte_comuna else s.dte_direccion)
    y = pdf.get_y() + 1.5
    pdf.set_y(y + 1.5)
    pdf.centro("BOLETA ELECTRÓNICA", negrita=True)
    pdf.centro(f"N° {doc.folio}")
    pdf.rect(MARGEN, y, UTIL, pdf.get_y() - y + 1.5)
    pdf.set_y(pdf.get_y() + 3)
    if doc.simulado:
        pdf.centro("*** SIMULACIÓN ***", negrita=True)
        pdf.centro("SIN VALOR TRIBUTARIO", negrita=True)
    fecha = a_local(venta.fecha_pago or venta.fecha_hora)
    pdf.izq(f"Fecha: {fecha:%d-%m-%Y %H:%M}")
    pdf.izq(f"Venta: V-{venta.id_venta:06d} · {venta.terminal.nombre}")
    pdf.separador()
    for d in venta.detalles:
        pdf.izq(d.producto.nombre)
        pdf.par(f"{d.cantidad} x {pesos(d.precio_unitario)}", pesos(d.subtotal))
        pdf.set_y(pdf.get_y() + 0.8)
    pdf.separador()
    if doc.neto is not None:
        pdf.par("Neto", pesos(doc.neto))
        pdf.par(f"IVA ({round(s.tasa_iva * 100)}%)", pesos(doc.iva))
    pdf.par("TOTAL", pesos(venta.total), negrita=True, tam=11)
    pago = venta.pagos[-1] if venta.pagos else None
    medio = venta.medio_pago.value if venta.medio_pago else "-"
    pdf.izq(f"Pago: {medio}" + (f" · {pago.codigo_transaccion}" if pago and pago.codigo_transaccion else ""))
    if pago and pago.vuelto:
        pdf.izq(f"Recibido {pesos(pago.monto_recibido)} · Vuelto {pesos(pago.vuelto)}")
    if timbre is not None:
        ancho_mm = UTIL
        alto_mm = ancho_mm * timbre.height / timbre.width
        pdf.image(timbre, x=MARGEN, y=pdf.get_y() + 2, w=ancho_mm, h=alto_mm)
        pdf.set_y(pdf.get_y() + alto_mm + 3)
    pdf.centro("Timbre Electrónico SII", tam=7.5)
    pdf.centro("Verifique documento en sii.cl", tam=7.5)
    return pdf.get_y() + MARGEN


def generar(venta, doc) -> bytes:
    """PDF de la boleta emitida (o simulada). El alto se ajusta al contenido."""
    timbre = _timbre(doc.ted) if doc.ted else None
    alto = _dibujar(_Boleta(1000), venta, doc, timbre)  # primera pasada: mide el alto
    pdf = _Boleta(alto)
    _dibujar(pdf, venta, doc, timbre)
    return bytes(pdf.output())
