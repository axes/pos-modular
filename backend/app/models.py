"""Modelo de datos del MVP.

Base: diagrama entidad-relación del Entregable II, ampliado con Sucursal, Terminal, Turno y stock por sucursal
(ver docs/DECISIONES.md D-011 a D-015). Montos en CLP enteros. Fechas en UTC.
"""

import enum
from datetime import datetime, timezone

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
    abierta = "abierta"  # carrito en construcción
    pagada = "pagada"
    cancelada = "cancelada"  # descartada antes de pagar
    anulada = "anulada"  # pagada y luego anulada por un administrador


class EstadoPago(str, enum.Enum):
    aprobado = "aprobado"
    rechazado = "rechazado"


class TipoMovimiento(str, enum.Enum):
    asignacion_inicial = "asignacion_inicial"
    incremento = "incremento"
    decremento = "decremento"
    venta = "venta"
    anulacion_venta = "anulacion_venta"


class MotivoAjuste(str, enum.Enum):
    """Motivos de decremento manual (y opcionalmente de incremento)."""

    merma = "merma"
    dano = "dano"
    perdida = "perdida"
    devolucion_bodega = "devolucion_bodega"
    correccion_conteo = "correccion_conteo"
    reposicion = "reposicion"
    otro = "otro"


class EstadoEmision(str, enum.Enum):
    pendiente = "pendiente"
    emitido = "emitido"
    rechazado = "rechazado"
    error = "error"


class EstadoSync(str, enum.Enum):
    pendiente = "pendiente"
    enviado = "enviado"
    rechazado = "rechazado"
    error = "error"


# --- Catálogo -----------------------------------------------------------------


class Categoria(Base):
    __tablename__ = "categorias"

    id_categoria: Mapped[str] = mapped_column(String(30), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    orden: Mapped[int] = mapped_column(Integer, default=0)


class Producto(Base):
    """Catálogo global. La disponibilidad depende del stock de cada sucursal."""

    __tablename__ = "productos"
    __table_args__ = (CheckConstraint("precio >= 0", name="ck_producto_precio"),)

    id_producto: Mapped[str] = mapped_column(String(20), primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120), index=True)
    id_categoria: Mapped[str] = mapped_column(ForeignKey("categorias.id_categoria"))
    precio: Mapped[int] = mapped_column(Integer)
    imagen_ref: Mapped[str | None] = mapped_column(String(200))
    activo: Mapped[bool] = mapped_column(default=True)


# --- Organización ---------------------------------------------------------------


class Sucursal(Base):
    """Evento, tienda o ubicación donde opera el POS. Agrupa terminales, stock, turnos y ventas."""

    __tablename__ = "sucursales"

    id_sucursal: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    tipo: Mapped[TipoSucursal] = mapped_column(_enum(TipoSucursal), default=TipoSucursal.tienda)
    direccion: Mapped[str | None] = mapped_column(String(200))
    fecha_inicio: Mapped[datetime | None] = mapped_column(Date)
    fecha_fin: Mapped[datetime | None] = mapped_column(Date)
    estado: Mapped[EstadoSucursal] = mapped_column(_enum(EstadoSucursal), default=EstadoSucursal.activa)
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
    pin_hash: Mapped[str | None] = mapped_column(String(200))  # cajeros
    activo: Mapped[bool] = mapped_column(default=True)


class Turno(Base):
    """Sesión de un cajero en un terminal: apertura, ventas y cierre con cuadratura de efectivo."""

    __tablename__ = "turnos"

    id_turno: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"))
    id_terminal: Mapped[int] = mapped_column(ForeignKey("terminales.id_terminal"))
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id_usuario"))
    apertura: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    cierre: Mapped[datetime | None] = mapped_column(UTC())
    monto_inicial: Mapped[int] = mapped_column(Integer, default=0)
    monto_contado: Mapped[int | None] = mapped_column(Integer)
    estado: Mapped[EstadoTurno] = mapped_column(_enum(EstadoTurno), default=EstadoTurno.abierto)

    terminal: Mapped[Terminal] = relationship()
    usuario: Mapped[Usuario] = relationship()


# --- Stock ------------------------------------------------------------------------


class StockSucursal(Base):
    __tablename__ = "stock_sucursal"
    __table_args__ = (CheckConstraint("cantidad >= 0", name="ck_stock_no_negativo"),)

    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), primary_key=True)
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"), primary_key=True)
    cantidad: Mapped[int] = mapped_column(Integer, default=0)


class MovimientoStock(Base):
    """Registro auditable de cada cambio de stock (quién, cuándo, cuánto y por qué)."""

    __tablename__ = "movimientos_stock"

    id_movimiento: Mapped[int] = mapped_column(primary_key=True)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), index=True)
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"))
    tipo: Mapped[TipoMovimiento] = mapped_column(_enum(TipoMovimiento))
    cantidad: Mapped[int] = mapped_column(Integer)  # con signo: + ingreso, - salida
    saldo: Mapped[int] = mapped_column(Integer)  # stock resultante
    motivo: Mapped[MotivoAjuste | None] = mapped_column(_enum(MotivoAjuste))
    observacion: Mapped[str | None] = mapped_column(String(300))
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    id_venta: Mapped[int | None] = mapped_column(ForeignKey("ventas.id_venta"))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)

    producto: Mapped[Producto] = relationship()
    usuario: Mapped[Usuario | None] = relationship()


# --- Ventas -------------------------------------------------------------------------


class Venta(Base):
    __tablename__ = "ventas"
    __table_args__ = (CheckConstraint("total >= 0", name="ck_venta_total"),)

    id_venta: Mapped[int] = mapped_column(primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    id_sucursal: Mapped[int] = mapped_column(ForeignKey("sucursales.id_sucursal"), index=True)
    id_terminal: Mapped[int] = mapped_column(ForeignKey("terminales.id_terminal"))
    id_turno: Mapped[int | None] = mapped_column(ForeignKey("turnos.id_turno"), index=True)
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    origen: Mapped[str] = mapped_column(String(20), default="cajero")  # cajero | totem
    total: Mapped[int] = mapped_column(Integer, default=0)
    estado: Mapped[EstadoVenta] = mapped_column(_enum(EstadoVenta), default=EstadoVenta.abierta)
    medio_pago: Mapped[str | None] = mapped_column(String(20))
    fecha_pago: Mapped[datetime | None] = mapped_column(UTC())
    motivo_anulacion: Mapped[str | None] = mapped_column(String(300))
    id_usuario_anulacion: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))

    detalles: Mapped[list["DetalleVenta"]] = relationship(back_populates="venta", cascade="all, delete-orphan")
    pagos: Mapped[list["Pago"]] = relationship(back_populates="venta", order_by="Pago.id_pago")
    terminal: Mapped[Terminal] = relationship()
    usuario: Mapped[Usuario | None] = relationship(foreign_keys=[id_usuario])


class DetalleVenta(Base):
    __tablename__ = "detalles_venta"
    __table_args__ = (
        UniqueConstraint("id_venta", "id_producto", name="uq_detalle_producto"),
        CheckConstraint("cantidad > 0", name="ck_detalle_cantidad"),
    )

    id_detalle: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    id_producto: Mapped[str] = mapped_column(ForeignKey("productos.id_producto"))
    cantidad: Mapped[int] = mapped_column(Integer)
    precio_unitario: Mapped[int] = mapped_column(Integer)
    subtotal: Mapped[int] = mapped_column(Integer)

    venta: Mapped[Venta] = relationship(back_populates="detalles")
    producto: Mapped[Producto] = relationship()


class Pago(Base):
    __tablename__ = "pagos"

    id_pago: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    medio: Mapped[str] = mapped_column(String(20))  # tarjeta | efectivo
    monto: Mapped[int] = mapped_column(Integer)
    proveedor: Mapped[str] = mapped_column(String(30), default="simulado")
    identificador_externo: Mapped[str | None] = mapped_column(String(80), unique=True)
    clave_idempotencia: Mapped[str | None] = mapped_column(String(80), unique=True)
    estado: Mapped[EstadoPago] = mapped_column(_enum(EstadoPago))
    detalle: Mapped[str | None] = mapped_column(String(300))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)

    venta: Mapped[Venta] = relationship(back_populates="pagos")


class DocumentoTributario(Base):
    __tablename__ = "documentos_tributarios"

    id_documento: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), unique=True)  # un documento por venta
    tipo: Mapped[str] = mapped_column(String(20), default="boleta")
    folio: Mapped[str | None] = mapped_column(String(40))
    proveedor: Mapped[str] = mapped_column(String(30), default="simulado")
    estado_emision: Mapped[EstadoEmision] = mapped_column(_enum(EstadoEmision), default=EstadoEmision.pendiente)
    detalle_respuesta: Mapped[str | None] = mapped_column(Text)
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)


class SincronizacionERP(Base):
    __tablename__ = "sincronizaciones_erp"

    id_sincronizacion: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    fecha: Mapped[datetime] = mapped_column(UTC(), default=ahora)
    intento: Mapped[int] = mapped_column(Integer, default=1)
    estado: Mapped[EstadoSync] = mapped_column(_enum(EstadoSync), default=EstadoSync.pendiente)
    detalle_respuesta: Mapped[str | None] = mapped_column(Text)
