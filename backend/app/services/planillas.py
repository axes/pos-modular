"""Lectura de planillas Excel (.xlsx) o CSV con encabezados flexibles."""

import csv
import io
import unicodedata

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


def libro(hojas: dict[str, tuple[list[str], list[list]]]) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for titulo, (encabezado, filas) in hojas.items():
        ws = wb.create_sheet(titulo[:31])
        ws.append(encabezado)
        for f in filas:
            ws.append(f)
        for i, col in enumerate(encabezado, start=1):
            ancho = max([len(str(col))] + [len(str(f[i - 1])) for f in filas[:200] if i - 1 < len(f)]) + 2
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(ancho, 60)
        ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
