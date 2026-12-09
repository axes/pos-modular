"""Modelo de datos del MVP, alineado con el diagrama entidad-relación del Entregable II.

Montos en pesos chilenos (CLP) como enteros. Fechas en UTC.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Disponibilidad(str, enum.Enum):
    disponible = "disponible"
    pocas = "pocas"
    agotado = "agotado"


class Perfil(str, enum.Enum):
    cajero = "cajero"
    administrador = "administrador"
    totem = "totem"


class EstadoCaja(str, enum.Enum):
    abierta = "abierta"
    cerrada = "cerrada"


class EstadoVenta(str, enum.Enum):
    abierta = "abierta"  # carro en construcción
    pendiente_pago = "pendiente_pago"
    pagada = "pagada"
    cancelada = "cancelada"


class EstadoPago(str, enum.Enum):
    pendiente = "pendiente"
    aprobado = "aprobado"
    rechazado = "rechazado"
    error = "error"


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


def _enum(e: type[enum.Enum]) -> Enum:
    return Enum(e, native_enum=False, validate_strings=True, length=20)


class Categoria(Base):
    __tablename__ = "categorias"

    id_categoria: Mapped[str] = mapped_column(String(30), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    orden: Mapped[int] = mapped_column(Integer, default=0)

    productos: Mapped[list["Producto"]] = relationship(back_populates="categoria")


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (CheckConstraint("precio >= 0", name="ck_producto_precio"),)

    id_producto: Mapped[str] = mapped_column(String(20), primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120), index=True)
    id_categoria: Mapped[str] = mapped_column(ForeignKey("categorias.id_categoria"))
    precio: Mapped[int] = mapped_column(Integer)
    disponibilidad: Mapped[Disponibilidad] = mapped_column(_enum(Disponibilidad), default=Disponibilidad.disponible)
    imagen_ref: Mapped[str | None] = mapped_column(String(200))
    activo: Mapped[bool] = mapped_column(default=True)

    categoria: Mapped[Categoria] = relationship(back_populates="productos")


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    perfil: Mapped[Perfil] = mapped_column(_enum(Perfil))
    password_hash: Mapped[str | None] = mapped_column(String(200))  # se usa desde el incremento de autenticación
    activo: Mapped[bool] = mapped_column(default=True)


class Caja(Base):
    __tablename__ = "cajas"

    id_caja: Mapped[int] = mapped_column(primary_key=True)
    terminal: Mapped[str] = mapped_column(String(40))
    id_usuario_apertura: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    fecha_apertura: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estado: Mapped[EstadoCaja] = mapped_column(_enum(EstadoCaja), default=EstadoCaja.abierta)


class Venta(Base):
    __tablename__ = "ventas"
    __table_args__ = (CheckConstraint("total >= 0", name="ck_venta_total"),)

    id_venta: Mapped[int] = mapped_column(primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario"))
    id_caja: Mapped[int | None] = mapped_column(ForeignKey("cajas.id_caja"))
    origen: Mapped[str] = mapped_column(String(20), default="cajero")  # cajero | totem
    total: Mapped[int] = mapped_column(Integer, default=0)
    estado: Mapped[EstadoVenta] = mapped_column(_enum(EstadoVenta), default=EstadoVenta.abierta)

    detalles: Mapped[list["DetalleVenta"]] = relationship(back_populates="venta", cascade="all, delete-orphan")
    pagos: Mapped[list["Pago"]] = relationship(back_populates="venta")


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
    estado: Mapped[EstadoPago] = mapped_column(_enum(EstadoPago), default=EstadoPago.pendiente)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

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
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class SincronizacionERP(Base):
    __tablename__ = "sincronizaciones_erp"

    id_sincronizacion: Mapped[int] = mapped_column(primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    intento: Mapped[int] = mapped_column(Integer, default=1)
    estado: Mapped[EstadoSync] = mapped_column(_enum(EstadoSync), default=EstadoSync.pendiente)
    detalle_respuesta: Mapped[str | None] = mapped_column(Text)
