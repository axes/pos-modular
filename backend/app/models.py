"""Modelo de datos del MVP (ver docs/DECISIONES.md). Montos en CLP enteros con IVA incluido. Fechas en UTC."""

import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db import Base


class UTC(TypeDecorator):
    """Fecha y hora siempre en UTC con zona. SQLite no guarda la zona: se agrega al leer."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc) if value is not None else None

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value


def ahora() -> datetime:
    return datetime.now(timezone.utc)  # se almacena en UTC; la API lo presenta en hora local (app/tiempo.py)


def _enum(e: type[enum.Enum]) -> Enum:
    return Enum(e, native_enum=False, validate_strings=True, length=24)


class Perfil(str, enum.Enum):
    cajero = "cajero"
    administrador = "administrador"


class TipoSucursal(str, enum.Enum):
    evento = "evento"
    tienda = "tienda"
    otro = "otro"


class EstadoSucursal(str, enum.Enum):
    activa = "activa"
    cerrada = "cerrada"


class TipoTerminal(str, enum.Enum):
    caja = "caja"
    totem = "totem"


class EstadoTurno(str, enum.Enum):
    abierto = "abierto"
    cerrado = "cerrado"


class EstadoVenta(str, enum.Enum):
    abierta = "abierta"
    pagada = "pagada"
    cancelada = "cancelada"
    anulada = "anulada"


class MedioPago(str, enum.Enum):
    tarjeta = "tarjeta"
    efectivo = "efectivo"


class TipoMovimiento(str, enum.Enum):
    asignacion_inicial = "asignacion_inicial"
    incremento = "incremento"
    decremento = "decremento"
    venta = "venta"
    anulacion_venta = "anulacion_venta"


class MotivoAjuste(str, enum.Enum):
    merma = "merma"
    dano = "dano"
    perdida = "perdida"
    devolucion_bodega = "devolucion_bodega"
    correccion_conteo = "correccion_conteo"
    reposicion = "reposicion"
    carga_excel = "carga_excel"
    otro = "otro"


class EstadoEmision(str, enum.Enum):
    no_solicitado = "no_solicitado"  # venta pagada; aún no se presiona "Generar boleta"
    pendiente = "pendiente"  # solicitado; en cola (p. ej. sin internet)
    folio_asignado = "folio_asignado"  # folio obtenido; falta generar el TED (se reintenta con el mismo folio)
    emitido = "emitido"
    error = "error"
    anulado = "anulado"  # venta anulada antes de emitir: el folio asignado queda registrado y no se reintenta


class EstadoSync(str, enum.Enum):
    pendiente = "pendiente"
    enviado = "enviado"
    error = "error"


# --- Catálogo maestro ------------------------------------------------------------


class Categoria(Base):
    __tablename__ = "categorias"

    id_categoria: Mapped[str] = mapped_column(String(30), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    activa: Mapped[bool] = mapped_column(default=True)


class Producto(Base):
    """Datos precargados del producto. El precio y el stock vigentes se definen por sucursal (ProductoSucursal)."""

    __tablename__ = "productos"
    __table_args__ = (CheckConstraint("precio >= 0", name="ck_producto_precio"),)

    id_producto: Mapped[str] = mapped_column(String(20), primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)  # = código de producto en Softland
    codigo_barras: Mapped[str | None] = mapped_column(String(40), unique=True, index=True)  # EAN/UPC
    nombre: Mapped[str] = mapped_column(String(160), index=True)
    id_categoria: Mapped[str | None] = mapped_column(ForeignKey("categorias.id_categoria"))
    precio: Mapped[int] = mapped_column(Integer, default=0)  # precio de referencia (con IVA)
    imagen_ref: Mapped[str | None] = mapped_column(String(200))  # ícono de demostración
    imagen_archivo: Mapped[str | None] = mapped_column(String(200))  # archivo subido (servido en /media)
    activo: Mapped[bool] = mapped_column(default=True)


# --- Organización -------------------------------------------------------------------


class Sucursal(Base):
    __tablename__ = "sucursales"

    id_sucursal: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    tipo: Mapped[TipoSucursal] = mapped_column(_enum(TipoSucursal), default=TipoSucursal.evento)
    direccion: Mapped[str | None] = mapped_column(String(200))
    fecha_inicio: Mapped[date | None] = mapped_column(Date)
    fecha_fin: Mapped[date | None] = mapped_column(Date)
    estado: Mapped[EstadoSucursal] = mapped_column(_enum(EstadoSucursal), default=EstadoSucursal.activa)
    permitir_venta_sin_stock: Mapped[bool] = mapped_column(default=True)
    # Parámetros para Softland (si están vacíos se usan los valores por defecto del .env)
    erp_cod_bodega: Mapped[str | None] = mapped_column(String(20))
    erp_cod_vendedor: Mapped[str | None] = mapped_column(String(20))
    erp_cod_aux: Mapped[str | None] = mapped_column(String(30))
    id_sucursal_origen: Mapped[int | None] = mapped_column(ForeignKey("sucursales.id_sucursal"))
    creada: Mapped[datetime] = mapped_column(UTC(), default=ahora)


class Terminal(Base):
    __tablename__ = "terminales"
    __table_args__ = (UniqueConstraint("id_sucursal", "nombre", name="uq_terminal_nombre"),)

    id_terminal: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"))
    nombre: Mapped[str] = mapped_column(String(40))
    tipo: Mapped[TipoTerminal] = mapped_column(_enum(TipoTerminal), default=TipoTerminal.caja)
    activo: Mapped[bool] = mapped_column(default=True)

    sucursal: Mapped[Sucursal] = relationship()


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    perfil: Mapped[Perfil] = mapped_column(_enum(Perfil))
    password_hash: Mapped[str | None] = mapped_column(String(200))  # administradores
    pin_hash: Mapped[str | None] = mapped_column(String(200))  # cajeros (4 dígitos)
    # PIN de autorización de descuentos del administrador; vence para obligar a rotarlo.
    pin_autorizacion_hash: Mapped[str | None] = mapped_column(String(200))
    pin_autorizacion_vence: Mapped[datetime | None] = mapped_column(UTC())
    activo: Mapped[bool] = mapped_column(default=True)


class Turno(Base):
    """Sesión de un cajero en una caja. El monto inicial es opcional."""

    __tablename__ = "turnos"

    id_turno: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"))
    id_terminal: Mapped[int] = mapped_column(ForeignKey("terminales.id_terminal"))
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id_usuario"))
    apertura: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    cierre: Mapped[datetime | None] = mapped_column(UTC())
    monto_inicial: Mapped[int | None] = mapped_column(Integer)
    monto_contado: Mapped[int | None] = mapped_column(Integer)
    estado: Mapped[EstadoTurno] = mapped_column(_enum(EstadoTurno), default=EstadoTurno.abierto)

    terminal: Mapped[Terminal] = relationship()
    usuario: Mapped[Usuario] = relationship()


# --- Surtido, precio y stock por sucursal ----------------------------------------------


class ProductoSucursal(Base):
    """Producto disponible en una sucursal: stock, precio normal y precio de evento."""

    __tablename__ = "productos_sucursal"
    __table_args__ = (
        CheckConstraint("precio_normal IS NULL OR precio_normal >= 0", name="ck_ps_precio_normal"),
        CheckConstraint("precio_evento IS NULL OR precio_evento >= 0", name="ck_ps_precio_evento"),
    )

    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), primary_key=True)
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"), primary_key=True)
    stock: Mapped[int] = mapped_column(Integer, default=0)  # puede quedar negativo si se vendió sin stock en sistema
    precio_normal: Mapped[int | None] = mapped_column(Integer)  # si es nulo se usa Producto.precio
    precio_evento: Mapped[int | None] = mapped_column(Integer)  # si existe, es el precio que se cobra
    visible: Mapped[bool] = mapped_column(default=True)

    producto: Mapped[Producto] = relationship()

    @property
    def precio_lista(self) -> int:
        return self.precio_normal if self.precio_normal is not None else self.producto.precio

    @property
    def precio_vigente(self) -> int:
        return self.precio_evento if self.precio_evento is not None else self.precio_lista


class CargaStock(Base):
    """Carga masiva desde Excel (guía de despacho)."""

    __tablename__ = "cargas_stock"

    id_carga: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"))
    archivo: Mapped[str] = mapped_column(String(200))
    documento_referencia: Mapped[str | None] = mapped_column(String(100))
    filas: Mapped[int] = mapped_column(Integer)
    unidades: Mapped[int] = mapped_column(Integer)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id_usuario"))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)


class MovimientoStock(Base):
    __tablename__ = "movimientos_stock"

    id_movimiento: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), index=True)
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"))
    tipo: Mapped[TipoMovimiento] = mapped_column(_enum(TipoMovimiento))
    cantidad: Mapped[int] = mapped_column(Integer)  # con signo
    saldo: Mapped[int] = mapped_column(Integer)
    motivo: Mapped[MotivoAjuste | None] = mapped_column(_enum(MotivoAjuste))
    observacion: Mapped[str | None] = mapped_column(String(300))
    documento_referencia: Mapped[str | None] = mapped_column(String(100))
    id_carga: Mapped[int | None] = mapped_column(ForeignKey("cargas_stock.id_carga"))
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    id_venta: Mapped[int | None] = mapped_column(ForeignKey("ventas.id_venta"))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)

    producto: Mapped[Producto] = relationship()
    usuario: Mapped[Usuario | None] = relationship()


# --- Ventas ---------------------------------------------------------------------------


class Venta(Base):
    __tablename__ = "ventas"
    __table_args__ = (CheckConstraint("total >= 0", name="ck_venta_total"),)

    id_venta: Mapped[int] = mapped_column(primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), index=True)
    id_terminal: Mapped[int] = mapped_column(ForeignKey("terminales.id_terminal"))
    id_turno: Mapped[int | None] = mapped_column(ForeignKey("turnos.id_turno"), index=True)
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    origen: Mapped[str] = mapped_column(String(20), default="cajero")
    total: Mapped[int] = mapped_column(Integer, default=0)
    total_lista: Mapped[int] = mapped_column(Integer, default=0)  # suma a precio vigente, para medir descuentos
    estado: Mapped[EstadoVenta] = mapped_column(_enum(EstadoVenta), default=EstadoVenta.abierta)
    medio_pago: Mapped[MedioPago | None] = mapped_column(_enum(MedioPago))
    fecha_pago: Mapped[datetime | None] = mapped_column(UTC())
    email_cliente: Mapped[str | None] = mapped_column(String(120))
    # Observaciones para el informe del evento (p. ej. venta sin stock en sistema) y su revisión posterior.
    observacion: Mapped[str | None] = mapped_column(String(500))
    observacion_revisada: Mapped[bool] = mapped_column(default=False)
    nota_revision: Mapped[str | None] = mapped_column(String(500))
    motivo_anulacion: Mapped[str | None] = mapped_column(String(300))
    id_usuario_anulacion: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    fecha_anulacion: Mapped[datetime | None] = mapped_column(UTC())
    folio_nota_credito: Mapped[int | None] = mapped_column(
        Integer, unique=True, index=True
    )  # NC emitida en el sistema tributario
    stock_devuelto: Mapped[bool | None] = mapped_column()  # al anular: True repone stock, False lo da por perdido

    detalles: Mapped[list["DetalleVenta"]] = relationship(
        back_populates="venta", cascade="all, delete-orphan", order_by="DetalleVenta.id_detalle"
    )
    pagos: Mapped[list["Pago"]] = relationship(back_populates="venta", order_by="Pago.id_pago")
    documento: Mapped["DocumentoTributario | None"] = relationship(back_populates="venta", uselist=False)
    sincronizacion: Mapped["SincronizacionERP | None"] = relationship(back_populates="venta", uselist=False)
    envio_email: Mapped["EnvioEmail | None"] = relationship(back_populates="venta", uselist=False)
    terminal: Mapped[Terminal] = relationship()
    usuario: Mapped[Usuario | None] = relationship(foreign_keys=[id_usuario])
    anulada_por: Mapped[Usuario | None] = relationship(foreign_keys=[id_usuario_anulacion])


class DetalleVenta(Base):
    __tablename__ = "detalles_venta"
    __table_args__ = (
        UniqueConstraint("id_venta", "id_producto", name="uq_detalle_producto"),
        CheckConstraint("cantidad > 0", name="ck_detalle_cantidad"),
        CheckConstraint("precio_unitario >= 0", name="ck_detalle_precio"),
    )

    id_detalle: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"))
    cantidad: Mapped[int] = mapped_column(Integer)
    precio_lista: Mapped[int] = mapped_column(Integer)  # precio vigente de la sucursal al agregar
    precio_unitario: Mapped[int] = mapped_column(Integer)  # precio cobrado (puede tener descuento autorizado)
    subtotal: Mapped[int] = mapped_column(Integer)
    sin_stock_sistema: Mapped[bool] = mapped_column(default=False)
    id_autorizador: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))

    venta: Mapped[Venta] = relationship(back_populates="detalles")
    producto: Mapped[Producto] = relationship()


class AjustePrecio(Base):
    """Registro de cada cambio de precio en una venta y quién lo autorizó."""

    __tablename__ = "ajustes_precio"

    id_ajuste: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), index=True)
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"))
    precio_anterior: Mapped[int] = mapped_column(Integer)
    precio_nuevo: Mapped[int] = mapped_column(Integer)
    precio_lista: Mapped[int] = mapped_column(Integer)
    motivo: Mapped[str | None] = mapped_column(String(200))
    id_cajero: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    id_autorizador: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)

    producto: Mapped[Producto] = relationship()
    cajero: Mapped[Usuario | None] = relationship(foreign_keys=[id_cajero])
    autorizador: Mapped[Usuario | None] = relationship(foreign_keys=[id_autorizador])


class Pago(Base):
    __tablename__ = "pagos"

    id_pago: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    medio: Mapped[MedioPago] = mapped_column(_enum(MedioPago))
    monto: Mapped[int] = mapped_column(Integer)
    # Tarjeta: código de la transacción del voucher Transbank (único). Efectivo: monto recibido y vuelto.
    codigo_transaccion: Mapped[str | None] = mapped_column(String(60), unique=True)
    tipo_tarjeta: Mapped[str | None] = mapped_column(String(20))
    cuotas: Mapped[int | None] = mapped_column(Integer)
    monto_recibido: Mapped[int | None] = mapped_column(Integer)
    vuelto: Mapped[int | None] = mapped_column(Integer)
    clave_idempotencia: Mapped[str | None] = mapped_column(String(80), unique=True)
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)

    venta: Mapped[Venta] = relationship(back_populates="pagos")


class DocumentoTributario(Base):
    __tablename__ = "documentos_tributarios"

    id_documento: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), unique=True)
    tipo: Mapped[int] = mapped_column(Integer, default=39)
    folio: Mapped[int | None] = mapped_column(Integer)
    proveedor: Mapped[str] = mapped_column(String(30), default="blueline")
    simulado: Mapped[bool] = mapped_column(default=False)
    estado: Mapped[EstadoEmision] = mapped_column(_enum(EstadoEmision), default=EstadoEmision.no_solicitado)
    en_proceso: Mapped[bool] = mapped_column(default=False)  # evita emisiones duplicadas simultáneas
    fecha_emision: Mapped[date | None] = mapped_column(Date)  # FchEmis = fecha de la venta (hora de Chile)
    url_pdf: Mapped[str | None] = mapped_column(String(500))
    ted: Mapped[str | None] = mapped_column(Text)  # timbre electrónico (XML) para imprimir el PDF417
    neto: Mapped[int | None] = mapped_column(Integer)
    iva: Mapped[int | None] = mapped_column(Integer)
    intentos: Mapped[int] = mapped_column(Integer, default=0)
    ultimo_error: Mapped[str | None] = mapped_column(Text)
    solicitado: Mapped[datetime | None] = mapped_column(UTC())
    emitido: Mapped[datetime | None] = mapped_column(UTC())

    venta: Mapped[Venta] = relationship(back_populates="documento")


class SincronizacionERP(Base):
    __tablename__ = "sincronizaciones_erp"

    id_sincronizacion: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), unique=True)
    estado: Mapped[EstadoSync] = mapped_column(_enum(EstadoSync), default=EstadoSync.pendiente)
    simulado: Mapped[bool] = mapped_column(default=False)
    en_proceso: Mapped[bool] = mapped_column(default=False)
    intentos: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[str | None] = mapped_column(Text)  # JSON enviado (respaldo para auditoría)
    respuesta: Mapped[str | None] = mapped_column(Text)
    ultimo_error: Mapped[str | None] = mapped_column(Text)
    # API-Bridges-Write: código de error del servicio, si se puede reintentar y datos del registro creado
    codigo_error: Mapped[str | None] = mapped_column(String(40))
    reintentable: Mapped[bool] = mapped_column(default=True, server_default=true())
    nro_int: Mapped[int | None] = mapped_column(Integer)  # correlativo interno que asigna Softland
    base: Mapped[str | None] = mapped_column(String(10))  # prueba | devir
    request_id: Mapped[str | None] = mapped_column(String(80))
    creado: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    enviado: Mapped[datetime | None] = mapped_column(UTC())

    venta: Mapped[Venta] = relationship(back_populates="sincronizacion")


class EnvioEmail(Base):
    """Envío de la boleta en PDF al email del cliente (solo si la venta tiene email)."""

    __tablename__ = "envios_email"

    id_envio: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), unique=True)
    destinatario: Mapped[str] = mapped_column(String(120))
    estado: Mapped[EstadoSync] = mapped_column(_enum(EstadoSync), default=EstadoSync.pendiente)
    simulado: Mapped[bool] = mapped_column(default=False)
    en_proceso: Mapped[bool] = mapped_column(default=False)
    intentos: Mapped[int] = mapped_column(Integer, default=0)
    id_mensaje: Mapped[str | None] = mapped_column(String(200))  # Message-ID entregado al servidor SMTP
    ultimo_error: Mapped[str | None] = mapped_column(Text)
    creado: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    enviado: Mapped[datetime | None] = mapped_column(UTC())

    venta: Mapped[Venta] = relationship(back_populates="envio_email")
