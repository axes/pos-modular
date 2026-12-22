"""Lectura de planillas Excel (.xlsx) o CSV con encabezados flexibles."""

import csv
import io
import unicodedata
from dataclasses import dataclass, field

from openpyxl import Workbook, load_workbook

from app.errors import DatoInvalido

MAX_FILAS = 5000


def _norm(texto) -> str:
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower().strip()
    return " ".join(t.replace("_", " ").split())


def leer(contenido: bytes, nombre: str, columnas: dict[str, list[str]], requeridas: list[str]) -> list[dict]:
    nombre = (nombre or "").lower()
    if nombre.endswith(".xlsx"):
        try:
            wb = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        except Exception as exc:
            raise DatoInvalido("No se pudo leer el Excel (.xlsx)") from exc
        filas = [list(r) for r in wb.active.iter_rows(values_only=True)]
    elif nombre.endswith(".csv"):
        texto = contenido.decode("utf-8-sig", errors="replace")
        dialecto = csv.Sniffer().sniff(texto[:2000], delimiters=",;\t") if texto.strip() else csv.excel
        filas = list(csv.reader(io.StringIO(texto), dialecto))
    else:
        raise DatoInvalido("Formato no soportado: use .xlsx o .csv")
    filas = [f for f in filas if any(c not in (None, "") for c in f)]
    if not filas:
        raise DatoInvalido("El archivo está vacío")
    if len(filas) - 1 > MAX_FILAS:
        raise DatoInvalido(f"Máximo {MAX_FILAS} filas por archivo")
    encabezado = [_norm(c) for c in filas[0]]
    indices = {}
    for clave, alias in columnas.items():
        for a in alias:
            if _norm(a) in encabezado:
                indices[clave] = encabezado.index(_norm(a))
                break
    faltan = [c for c in requeridas if c not in indices]
    if faltan:
        raise DatoInvalido("Faltan columnas: " + ", ".join(faltan) + f". Encabezados leídos: {filas[0]}")
    salida = []
    for n, fila in enumerate(filas[1:], start=2):
        d = {"_fila": n}
        for clave, i in indices.items():
            v = fila[i] if i < len(fila) else None
            d[clave] = v.strip() if isinstance(v, str) else v
        salida.append(d)
    return salida


def entero(valor, errores: list[str], campo: str, requerido: bool = True, minimo: int = 0) -> int | None:
    if valor in (None, ""):
        if requerido:
            errores.append(f"{campo} vacío")
        return None
    try:
        if isinstance(valor, str):
            valor = valor.replace("$", "").replace(".", "").replace(" ", "").replace(",", ".")
        f = float(valor)
    except (TypeError, ValueError):
        errores.append(f"{campo} no es un número")
        return None
    if f != int(f):
        errores.append(f"{campo} debe ser entero")
        return None
    if f < minimo:
        errores.append(f"{campo} debe ser mayor o igual a {minimo}")
        return None
    return int(f)


# --- Escritura con formato -----------------------------------------------------------------

AZUL = "0F2A5C"
FORMATOS = {
    "clp": '"$"#,##0;-"$"#,##0',  # pesos chilenos sin decimales; el separador lo pone Excel según el idioma
    "entero": "#,##0",
    "folio": "0",  # folios y números de documento: sin separador de miles
    "fecha": "dd-mm-yyyy hh:mm",
    "dia": "dd-mm-yyyy",
    "texto": "@",  # SKU y códigos de barras: texto, para que Excel no los convierta a notación científica
}


@dataclass
class Columna:
    titulo: str
    tipo: str = "general"  # clp | entero | folio | fecha | dia | texto | general
    total: bool = False  # suma al pie (respeta los filtros)
    ancho: int | None = None


@dataclass
class Hoja:
    columnas: list[Columna]
    filas: list[list]
    titulo: str | None = None  # línea de título sobre la tabla
    subtitulo: str | None = None
    formato_por_fila: int | None = None  # índice de una columna cuyo formato viene en cada fila (hoja Resumen)
    notas: list[str] = field(default_factory=list)


def _ancho(valores, titulo: str, tipo: str) -> int:
    def largo(v):
        if v is None:
            return 0
        if isinstance(v, (int, float)) and tipo in ("clp", "entero"):
            return len(f"{v:,.0f}") + (1 if tipo == "clp" else 0)
        if hasattr(v, "strftime"):
            return 17
        return max(len(x) for x in str(v).split("\n"))

    return min(max([len(titulo)] + [largo(v) for v in valores[:500]]) + 3, 60)


def libro(hojas: dict[str, "Hoja | tuple[list[str], list[list]]"]) -> bytes:
    """Excel con encabezados, formatos por columna, filtros, paneles fijos y totales al pie."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    encab_font = Font(bold=True, color="FFFFFF")
    encab_fill = PatternFill("solid", fgColor=AZUL)
    borde_sup = Border(top=Side(style="medium", color=AZUL))
    wb = Workbook()
    wb.remove(wb.active)
    for nombre, hoja in hojas.items():
        if isinstance(hoja, tuple):  # forma simple: (encabezados, filas)
            hoja = Hoja([Columna(t) for t in hoja[0]], hoja[1])
        ws = wb.create_sheet(nombre[:31])
        fila = 1
        if hoja.titulo:
            ws.cell(fila, 1, hoja.titulo).font = Font(bold=True, size=14, color=AZUL)
            fila += 1
        if hoja.subtitulo:
            ws.cell(fila, 1, hoja.subtitulo).font = Font(italic=True, color="5B6B85")
            fila += 1
        if fila > 1:
            fila += 1
        f_enc = fila
        for c, col in enumerate(hoja.columnas, start=1):
            celda = ws.cell(f_enc, c, col.titulo)
            celda.font, celda.fill = encab_font, encab_fill
            celda.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[f_enc].height = 22
        for datos in hoja.filas:
            fila += 1
            formato_fila = datos[hoja.formato_por_fila] if hoja.formato_por_fila is not None else None
            visibles = [v for k, v in enumerate(datos) if k != hoja.formato_por_fila]
            for c, (col, valor) in enumerate(zip(hoja.columnas, visibles, strict=False), start=1):
                if col.tipo == "texto" and valor is not None:
                    valor = str(valor)
                if hasattr(valor, "tzinfo") and getattr(valor, "tzinfo", None) is not None:
                    valor = valor.replace(tzinfo=None)  # Excel no guarda zona: ya viene en hora local
                celda = ws.cell(fila, c, valor)
                tipo = formato_fila if (formato_fila and c == len(hoja.columnas)) else col.tipo
                if tipo in FORMATOS:
                    celda.number_format = FORMATOS[tipo]
                if isinstance(valor, str) and "\n" in valor:
                    celda.alignment = Alignment(wrap_text=True, vertical="top")
        ultima = fila
        if hoja.filas and any(c.total for c in hoja.columnas):
            fila += 1
            ws.cell(fila, 1, "Total").font = Font(bold=True)
            for c, col in enumerate(hoja.columnas, start=1):
                celda = ws.cell(fila, c)
                celda.border = borde_sup
                if col.total:
                    letra = get_column_letter(c)
                    celda.value = f"=SUBTOTAL(9,{letra}{f_enc + 1}:{letra}{ultima})"
                    celda.number_format = FORMATOS.get(col.tipo, "#,##0")
                    celda.font = Font(bold=True)
        for nota in hoja.notas:
            fila += 2 if nota is hoja.notas[0] else 1
            ws.cell(fila, 1, nota).font = Font(italic=True, color="5B6B85")
        for c, col in enumerate(hoja.columnas, start=1):
            valores = [
                d[c - 1]
                if hoja.formato_por_fila is None
                else [v for k, v in enumerate(d) if k != hoja.formato_por_fila][c - 1]
                for d in hoja.filas
                if len(d) >= c
            ]
            ws.column_dimensions[get_column_letter(c)].width = col.ancho or _ancho(valores, col.titulo, col.tipo)
        ws.freeze_panes = ws.cell(f_enc + 1, 1)
        if hoja.filas:
            ws.auto_filter.ref = f"A{f_enc}:{get_column_letter(len(hoja.columnas))}{ultima}"
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_title_rows = f"{f_enc}:{f_enc}"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
