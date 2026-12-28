"""Reglas de la venta. Precios y totales se calculan en el servidor (CLP con IVA incluido)."""

from datetime import date, datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictoRegla, DatoInvalido, NoEncontrado
from app.integraciones.softland import CODIGOS_REVISAR
from app.models import (
    AjustePrecio,
    DetalleVenta,
    DocumentoTributario,
    EnvioEmail,
    EstadoEmision,
    EstadoSync,
    EstadoVenta,
    MedioPago,
    MotivoAjuste,
    Pago,
    SincronizacionERP,
    Sucursal,
    TipoMovimiento,
    Usuario,
    Venta,
)
from app.services import auth, turnos
from app.services import productos as cat
from app.services import stock as stock_svc
from app.tiempo import fin_dia_local, inicio_dia_local

MAX_CANTIDAD = 99


def numero_venta(id_venta: int) -> str:
    return f"V-{id_venta:06d}"


def _consulta():
    # populate_existing: refresca la venta aunque ya esté en la sesión (expire_on_commit=False).
    return (
        select(Venta)
        .execution_options(populate_existing=True)
        .options(
            selectinload(Venta.detalles).selectinload(DetalleVenta.producto),
            selectinload(Venta.pagos),
            selectinload(Venta.terminal),
            selectinload(Venta.usuario),
            selectinload(Venta.anulada_por),
            selectinload(Venta.documento),
            selectinload(Venta.sincronizacion),
            selectinload(Venta.envio_email),
        )
    )


def obtener(db: Session, id_venta: int) -> Venta:
    v = db.scalar(_consulta().where(Venta.id_venta == id_venta))
    if not v:
        raise NoEncontrado("Venta no encontrada")
    return v


def obtener_de_cajero(db: Session, sesion, id_venta: int) -> Venta:
    v = obtener(db, id_venta)
    if v.id_terminal != sesion.terminal.id_terminal:
        raise NoEncontrado("Venta no encontrada")
    return v


def crear(db: Session, sesion) -> Venta:
    t = turnos.turno_vigente(db, sesion)
    v = Venta(id_sucursal=t.id_sucursal, id_terminal=t.id_terminal, id_turno=t.id_turno, id_usuario=t.id_usuario)
    db.add(v)
    db.commit()
    return obtener(db, v.id_venta)


def listar_turno(db: Session, sesion) -> list[Venta]:
    t = turnos.turno_vigente(db, sesion)
    return list(db.scalars(_consulta().where(Venta.id_turno == t.id_turno).order_by(Venta.id_venta.desc())))


def _editable(v: Venta) -> None:
    if v.estado != EstadoVenta.abierta:
        raise ConflictoRegla(f"La venta está {v.estado.value} y no se puede modificar")


def _recalcular(v: Venta) -> None:
    for d in v.detalles:
        d.subtotal = d.cantidad * d.precio_unitario
    v.total = sum(d.subtotal for d in v.detalles)
    v.total_lista = sum(d.cantidad * d.precio_lista for d in v.detalles)


def _advertencia_stock(db: Session, v: Venta, ps, cantidad: int) -> str | None:
    if cantidad <= ps.stock:
        return None
    sucursal = db.get(Sucursal, v.id_sucursal)
    if not sucursal.permitir_venta_sin_stock:
        if ps.stock <= 0:
            raise ConflictoRegla(f"{ps.producto.nombre}: sin stock en sistema")
        raise ConflictoRegla(f"{ps.producto.nombre}: solo quedan {ps.stock} en sistema")
    return (
        f"{ps.producto.nombre}: el sistema registra {ps.stock} y se venden {cantidad}. "
        "Verifique físicamente; la venta quedará con observación."
    )


def agregar_item(db: Session, v: Venta, id_producto=None, codigo=None, cantidad: int = 1) -> tuple[Venta, list[str]]:
    """Suma unidades (cada lectura del lector agrega una). Usa el precio vigente de la sucursal."""
    _editable(v)
    if bool(id_producto) == bool(codigo):
        raise DatoInvalido("Indique id_producto o código (solo uno)")
    producto = cat.db_get_producto(db, id_producto) if id_producto else cat.por_codigo(db, codigo)
    if not producto or not producto.activo:
        raise NoEncontrado("Producto no encontrado en el catálogo")
    ps = cat.item_surtido(db, v.id_sucursal, producto.id_producto)
    if not ps or not ps.visible:
        raise NoEncontrado(f"{producto.nombre} no está habilitado en esta sucursal")
    detalle = next((d for d in v.detalles if d.id_producto == producto.id_producto), None)
    nueva = (detalle.cantidad if detalle else 0) + cantidad
    if nueva > MAX_CANTIDAD:
        raise ConflictoRegla(f"Máximo {MAX_CANTIDAD} unidades por producto")
    aviso = _advertencia_stock(db, v, ps, nueva)
    if detalle:
        detalle.cantidad = nueva
    else:
        precio = ps.precio_vigente
        v.detalles.append(
            DetalleVenta(producto=producto, cantidad=nueva, precio_lista=precio, precio_unitario=precio, subtotal=0)
        )
    _recalcular(v)
    db.commit()
    return obtener(db, v.id_venta), [aviso] if aviso else []


def _detalle(v: Venta, id_producto: str) -> DetalleVenta:
    d = next((d for d in v.detalles if d.id_producto == id_producto), None)
    if not d:
        raise NoEncontrado("El producto no está en la venta")
    return d


def fijar_cantidad(db: Session, v: Venta, id_producto: str, cantidad: int) -> tuple[Venta, list[str]]:
    _editable(v)
    d = _detalle(v, id_producto)
    aviso = None
    if cantidad == 0:
        v.detalles.remove(d)
    else:
        if cantidad > d.cantidad:
            ps = cat.item_surtido(db, v.id_sucursal, id_producto)
            aviso = _advertencia_stock(db, v, ps, cantidad)
        d.cantidad = cantidad
    _recalcular(v)
    db.commit()
    return obtener(db, v.id_venta), [aviso] if aviso else []


def cambiar_precio(
    db: Session, sesion, v: Venta, id_producto: str, precio: int, autorizacion: dict | None, motivo: str | None
) -> Venta:
    """Cambia el precio unitario de una línea (aplica a todas sus unidades).

    Bajo el precio vigente de la sucursal requiere autorización de un administrador con su PIN vigente.
    """
    _editable(v)
    d = _detalle(v, id_producto)
    if precio > d.precio_lista:
        raise DatoInvalido("El precio no puede superar el precio vigente de la sucursal")
    autorizador: Usuario | None = None
    if precio < d.precio_lista:
        if not autorizacion:
            raise ConflictoRegla("Descuento adicional: requiere autorización de un administrador (usuario y PIN)")
        autorizador = auth.verificar_autorizacion(db, autorizacion["username"], autorizacion["pin"])
    db.add(
        AjustePrecio(
            id_venta=v.id_venta,
            id_producto=id_producto,
            precio_anterior=d.precio_unitario,
            precio_nuevo=precio,
            precio_lista=d.precio_lista,
            motivo=(motivo or "").strip() or None,
            id_cajero=sesion.usuario.id_usuario,
            id_autorizador=autorizador.id_usuario if autorizador else None,
        )
    )
    d.precio_unitario = precio
    d.id_autorizador = autorizador.id_usuario if autorizador else None
    _recalcular(v)
    db.commit()
    return obtener(db, v.id_venta)


def cancelar(db: Session, v: Venta) -> Venta:
    if v.estado != EstadoVenta.abierta:
        raise ConflictoRegla(f"La venta está {v.estado.value} y no se puede cancelar")
    v.estado = EstadoVenta.cancelada
    db.commit()
    return obtener(db, v.id_venta)


def pagar(db: Session, v: Venta, datos: dict) -> Venta:
    """Registra el pago (botón PAGAR). Tarjeta: código de transacción del voucher Transbank. Efectivo: vuelto."""
    clave = datos.get("clave_idempotencia")
    if clave:
        previo = db.scalar(select(Pago).where(Pago.clave_idempotencia == clave))
        if previo:
            if previo.id_venta != v.id_venta:
                raise ConflictoRegla("La clave de idempotencia ya se usó en otra venta")
            return obtener(db, v.id_venta)
    _editable(v)
    if not v.detalles:
        raise ConflictoRegla("La venta no tiene productos")
    turnos.turno_abierto_por_id(db, v.id_turno)
    medio = MedioPago(datos["medio"])
    pago = Pago(id_venta=v.id_venta, medio=medio, monto=v.total, clave_idempotencia=clave)
    if medio == MedioPago.tarjeta:
        codigo = (datos.get("codigo_transaccion") or "").strip()
        if not codigo:
            raise DatoInvalido("Ingrese el código de transacción del voucher de Transbank")
        if db.scalar(select(Pago.id_pago).where(Pago.codigo_transaccion == codigo)):
            raise ConflictoRegla("Ese código de transacción ya fue registrado en otra venta")
        pago.codigo_transaccion = codigo
        pago.tipo_tarjeta = datos.get("tipo_tarjeta")
        pago.cuotas = datos.get("cuotas")
    else:
        recibido = datos.get("monto_recibido")
        if recibido is None:
            recibido = v.total
        if recibido < v.total:
            raise DatoInvalido(f"El monto recibido es menor al total ({v.total})")
        pago.monto_recibido = recibido
        pago.vuelto = recibido - v.total
    sucursal = db.get(Sucursal, v.id_sucursal)
    try:
        sin_stock = stock_svc.descontar_por_venta(db, v, sucursal.permitir_venta_sin_stock)
        if sin_stock:
            nota = "Vendido sin stock suficiente en sistema: " + "; ".join(sin_stock)
            v.observacion = f"{v.observacion}\n{nota}" if v.observacion else nota
        db.add(pago)
        v.estado = EstadoVenta.pagada
        v.medio_pago = medio
        v.fecha_pago = datetime.now(timezone.utc)
        if datos.get("email_cliente"):
            v.email_cliente = datos["email_cliente"]
        if not v.documento:
            db.add(DocumentoTributario(id_venta=v.id_venta, estado=EstadoEmision.no_solicitado))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return obtener(db, v.id_venta)


def anular(
    db: Session,
    id_venta: int,
    motivo: str,
    admin: Usuario,
    *,
    devolver_stock: bool,
    pin_autorizacion: str,
    folio_nota_credito: int | None = None,
) -> tuple[Venta, list[str]]:
    """Anula una venta pagada por el total, con el PIN de autorización vigente del administrador.

    Con boleta emitida exige el folio de la nota de crédito emitida en el sistema tributario. El stock se repone
    o se da por perdido según `devolver_stock`; ambos casos quedan en el historial de movimientos.
    """
    v = obtener(db, id_venta)
    if v.estado != EstadoVenta.pagada:
        raise ConflictoRegla("Solo se pueden anular ventas pagadas")
    auth.verificar_autorizacion(db, admin.username, pin_autorizacion)
    doc = v.documento
    emitida = doc is not None and doc.estado == EstadoEmision.emitido
    if emitida and not folio_nota_credito:
        raise ConflictoRegla(f"La venta tiene la boleta N° {doc.folio}: indique el folio de la nota de crédito")
    if not emitida and folio_nota_credito:
        raise ConflictoRegla("La venta no tiene boleta emitida: no corresponde nota de crédito")
    if folio_nota_credito and db.scalar(select(Venta.id_venta).where(Venta.folio_nota_credito == folio_nota_credito)):
        raise ConflictoRegla(f"La nota de crédito N° {folio_nota_credito} ya está registrada en otra venta")
    if doc and doc.en_proceso:
        raise ConflictoRegla("La boleta se está emitiendo en este momento; intente nuevamente en unos segundos")

    motivo = motivo.strip()
    detalle = motivo + (f" · NC N° {folio_nota_credito}" if folio_nota_credito else "")
    avisos: list[str] = []
    try:
        # Siempre se revierte la venta; si los productos no vuelven, se registra además su pérdida.
        # Así el informe no los cuenta como vendidos y el stock final queda correcto.
        stock_svc.reponer_por_anulacion(db, v, admin.id_usuario, detalle)
        if not devolver_stock:
            for d in v.detalles:
                stock_svc.aplicar(
                    db,
                    v.id_sucursal,
                    d.id_producto,
                    TipoMovimiento.decremento,
                    -d.cantidad,
                    admin.id_usuario,
                    motivo=MotivoAjuste.perdida,
                    observacion=f"No devuelto al stock al anular la venta · {detalle}"[:300],
                    documento=f"NC {folio_nota_credito}" if folio_nota_credito else None,
                    id_venta=v.id_venta,
                    permitir_negativo=True,
                )
        v.estado = EstadoVenta.anulada
        v.motivo_anulacion = motivo
        v.id_usuario_anulacion = admin.id_usuario
        v.fecha_anulacion = datetime.now(timezone.utc)
        v.folio_nota_credito = folio_nota_credito
        v.stock_devuelto = devolver_stock
        if doc and not emitida:
            if doc.folio:  # el folio ya se consumió en Blueline: queda registrado, sin reintentos
                doc.estado, doc.ultimo_error = EstadoEmision.anulado, "Venta anulada antes de emitir la boleta"
            else:
                db.delete(doc)
        # Los envíos que no alcanzaron a salir ya no corresponden.
        for modelo in (SincronizacionERP, EnvioEmail):
            fila = db.scalar(select(modelo).where(modelo.id_venta == v.id_venta))
            puede_estar = (  # 409: el folio ya existía en Softland
                modelo is SincronizacionERP
                and fila is not None
                and fila.estado == EstadoSync.error
                and fila.codigo_error in CODIGOS_REVISAR
            )
            if fila and fila.estado != EstadoSync.enviado and not puede_estar:
                db.delete(fila)
            elif puede_estar:
                avisos.append("Softland ya tenía el folio de la boleta: verifíquelo y registre ahí la nota de crédito.")
            elif fila and modelo is SincronizacionERP:
                avisos.append("La venta ya estaba registrada en Softland: registre allí la nota de crédito.")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return obtener(db, id_venta), avisos


def revisar_observacion(db: Session, id_venta: int, nota: str) -> Venta:
    v = obtener(db, id_venta)
    if not v.observacion:
        raise ConflictoRegla("La venta no tiene observaciones")
    v.observacion_revisada = True
    v.nota_revision = nota.strip()
    db.commit()
    return obtener(db, id_venta)


def listar(
    db: Session,
    id_sucursal=None,
    id_turno=None,
    estado=None,
    desde: date | None = None,
    hasta: date | None = None,
    con_observacion: bool | None = None,
    limite: int = 500,
) -> list[Venta]:
    stmt = _consulta().order_by(Venta.id_venta.desc()).limit(limite)
    if id_sucursal is not None:
        stmt = stmt.where(Venta.id_sucursal == id_sucursal)
    if id_turno is not None:
        stmt = stmt.where(Venta.id_turno == id_turno)
    if estado:
        stmt = stmt.where(Venta.estado == estado)
    if desde:
        stmt = stmt.where(Venta.fecha_hora >= inicio_dia_local(desde))
    if hasta:
        stmt = stmt.where(Venta.fecha_hora < fin_dia_local(hasta))
    if con_observacion is True:
        stmt = stmt.where(Venta.observacion.is_not(None))
    return list(db.scalars(stmt))


def contar(db: Session, **filtros) -> int:
    stmt = select(func.count()).select_from(Venta)
    for k, v in filtros.items():
        stmt = stmt.where(getattr(Venta, k) == v)
    return db.scalar(stmt)


def documento_a_dict(doc: DocumentoTributario | None) -> dict | None:
    if not doc:
        return None
    return {
        "estado": doc.estado,
        "tipo": doc.tipo,
        "folio": doc.folio,
        "simulado": doc.simulado,
        "url_pdf": doc.url_pdf,
        "ted": doc.ted,
        "neto": doc.neto,
        "iva": doc.iva,
        "intentos": doc.intentos,
        "ultimo_error": doc.ultimo_error,
        "fecha_emision": doc.fecha_emision,
        "emitido": doc.emitido,
    }


def _integraciones(v: Venta) -> dict:
    from app.services.documentos import estado_integraciones  # evita importación circular

    return estado_integraciones(v)


def venta_a_dict(v: Venta, advertencias: list[str] | None = None) -> dict:
    ultimo = v.pagos[-1] if v.pagos else None
    return {
        "id_venta": v.id_venta,
        "numero": numero_venta(v.id_venta),
        "fecha_hora": v.fecha_hora,
        "id_sucursal": v.id_sucursal,
        "id_terminal": v.id_terminal,
        "terminal": v.terminal.nombre,
        "id_turno": v.id_turno,
        "id_usuario": v.id_usuario,
        "cajero": v.usuario.nombre if v.usuario else None,
        "estado": v.estado,
        "total": v.total,
        "total_lista": v.total_lista,
        "descuento": v.total_lista - v.total,
        "cantidad_items": sum(d.cantidad for d in v.detalles),
        "medio_pago": v.medio_pago,
        "fecha_pago": v.fecha_pago,
        "email_cliente": v.email_cliente,
        "observacion": v.observacion,
        "observacion_revisada": v.observacion_revisada,
        "nota_revision": v.nota_revision,
        "motivo_anulacion": v.motivo_anulacion,
        "anulacion": None
        if v.estado != EstadoVenta.anulada
        else {
            "motivo": v.motivo_anulacion,
            "fecha": v.fecha_anulacion,
            "por": v.anulada_por.nombre if v.anulada_por else None,
            "folio_nota_credito": v.folio_nota_credito,
            "folio_boleta": v.documento.folio if v.documento and v.documento.estado == EstadoEmision.emitido else None,
            "stock_devuelto": v.stock_devuelto,
        },
        "pago": None
        if not ultimo
        else {
            "medio": ultimo.medio,
            "monto": ultimo.monto,
            "codigo_transaccion": ultimo.codigo_transaccion,
            "tipo_tarjeta": ultimo.tipo_tarjeta,
            "cuotas": ultimo.cuotas,
            "monto_recibido": ultimo.monto_recibido,
            "vuelto": ultimo.vuelto,
        },
        "documento": documento_a_dict(v.documento),
        "integraciones": _integraciones(v),
        "advertencias": advertencias or [],
        "detalles": [
            {
                "id_producto": d.id_producto,
                "sku": d.producto.sku,
                "nombre": d.producto.nombre,
                "cantidad": d.cantidad,
                "precio_lista": d.precio_lista,
                "precio_unitario": d.precio_unitario,
                "descuento_unitario": d.precio_lista - d.precio_unitario,
                "subtotal": d.subtotal,
                "sin_stock_sistema": d.sin_stock_sistema,
                "autorizado": d.id_autorizador is not None,
            }
            for d in v.detalles
        ],
    }
