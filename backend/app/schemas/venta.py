from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models import EstadoEmision, EstadoTurno, EstadoVenta, MedioPago
from app.tiempo import FechaHora

MAX_CANTIDAD = 99


class AbrirTurnoIn(BaseModel):
    monto_inicial: int | None = Field(default=None, ge=0, le=100_000_000, description="Opcional: efectivo inicial")


class CerrarTurnoIn(BaseModel):
    monto_contado: int | None = Field(default=None, ge=0, le=100_000_000, description="Opcional: efectivo contado")


class TurnoOut(BaseModel):
    id_turno: int
    id_sucursal: int
    id_terminal: int
    terminal: str
    id_usuario: int
    cajero: str
    apertura: FechaHora
    cierre: FechaHora | None
    estado: EstadoTurno
    monto_inicial: int | None
    ventas_por_estado: dict[str, int]
    total_vendido: int
    total_por_medio: dict[str, int]
    efectivo_esperado: int | None
    monto_contado: int | None
    diferencia: int | None


class AgregarItemIn(BaseModel):
    id_producto: str | None = Field(default=None, max_length=20)
    codigo: str | None = Field(default=None, max_length=40, description="Código de barras o SKU (lector)")
    cantidad: int = Field(default=1, ge=1, le=MAX_CANTIDAD)


class CantidadIn(BaseModel):
    cantidad: int = Field(ge=0, le=MAX_CANTIDAD, description="0 elimina el ítem")


class AutorizacionIn(BaseModel):
    username: str = Field(max_length=40, description="Usuario administrador que autoriza")
    pin: str = Field(pattern=r"^\d{4,6}$", description="PIN de autorización vigente del administrador")


class PrecioIn(BaseModel):
    precio_unitario: int = Field(ge=0, le=100_000_000, description="Precio por unidad (aplica a todas las unidades)")
    motivo: str | None = Field(default=None, max_length=200)
    autorizacion: AutorizacionIn | None = None


class PagoIn(BaseModel):
    medio: MedioPago
    codigo_transaccion: str | None = Field(default=None, min_length=3, max_length=60, description="Voucher Transbank")
    tipo_tarjeta: str | None = Field(default=None, pattern="^(credito|debito|prepago)$")
    cuotas: int | None = Field(default=None, ge=1, le=48)
    monto_recibido: int | None = Field(default=None, ge=0, le=100_000_000, description="Efectivo entregado")
    email_cliente: str | None = Field(default=None, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    clave_idempotencia: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def _tarjeta_requiere_codigo(self):
        if self.medio == MedioPago.tarjeta and not self.codigo_transaccion:
            raise ValueError("Con tarjeta se requiere el código de transacción del voucher")
        return self


class BoletaIn(BaseModel):
    email_cliente: str | None = Field(default=None, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailIn(BaseModel):
    """Email del cliente para enviar (o reenviar) la boleta. Vacío = quitar el email."""

    email_cliente: str | None = Field(default=None, max_length=120, pattern=r"^([^@\s]+@[^@\s]+\.[^@\s]+)?$")


class AnularIn(BaseModel):
    motivo: str = Field(min_length=5, max_length=300)
    devolver_stock: bool = Field(description="True: los productos vuelven al stock. False: se dan por perdidos")
    pin_autorizacion: str = Field(pattern=r"^\d{4,6}$", description="PIN de autorización vigente del administrador")
    folio_nota_credito: int | None = Field(
        default=None, gt=0, description="Obligatorio si la venta tiene boleta emitida: folio de la nota de crédito"
    )


class AnulacionOut(BaseModel):
    motivo: str | None
    fecha: FechaHora | None
    por: str | None
    folio_nota_credito: int | None
    folio_boleta: int | None
    stock_devuelto: bool | None


class RevisionIn(BaseModel):
    nota: str = Field(min_length=3, max_length=500)


class DetalleOut(BaseModel):
    id_producto: str
    sku: str
    nombre: str
    cantidad: int
    precio_lista: int
    precio_unitario: int
    descuento_unitario: int
    subtotal: int
    sin_stock_sistema: bool
    autorizado: bool


class PagoOut(BaseModel):
    medio: MedioPago
    monto: int
    codigo_transaccion: str | None
    tipo_tarjeta: str | None
    cuotas: int | None
    monto_recibido: int | None
    vuelto: int | None


class DocumentoOut(BaseModel):
    estado: EstadoEmision
    tipo: int
    folio: int | None
    simulado: bool
    url_pdf: str | None
    ted: str | None
    neto: int | None
    iva: int | None
    intentos: int
    ultimo_error: str | None
    fecha_emision: date | None
    emitido: FechaHora | None


class PasoIntegracionOut(BaseModel):
    estado: str  # ok | pendiente | en_proceso | error | revisar (solo Softland) | no_aplica | no_solicitado
    intentos: int
    ultimo_error: str | None
    fecha: FechaHora | None
    simulado: bool
    folio: int | None = None
    destinatario: str | None = None
    # Softland (API-Bridges-Write)
    nro_int: int | None = None
    base: str | None = None
    codigo_error: str | None = None
    reintentable: bool | None = None


class IntegracionesOut(BaseModel):
    boleta: PasoIntegracionOut
    softland: PasoIntegracionOut
    email: PasoIntegracionOut


class ReintentoOut(BaseModel):
    integraciones: IntegracionesOut
    documento: DocumentoOut | None


class VentaOut(BaseModel):
    id_venta: int
    numero: str
    fecha_hora: FechaHora
    id_sucursal: int
    id_terminal: int
    terminal: str
    id_turno: int | None
    id_usuario: int | None
    cajero: str | None
    estado: EstadoVenta
    total: int
    total_lista: int
    descuento: int
    cantidad_items: int
    medio_pago: MedioPago | None
    fecha_pago: FechaHora | None
    email_cliente: str | None
    observacion: str | None
    observacion_revisada: bool
    nota_revision: str | None
    motivo_anulacion: str | None
    anulacion: AnulacionOut | None
    pago: PagoOut | None
    documento: DocumentoOut | None
    integraciones: IntegracionesOut
    advertencias: list[str]
    detalles: list[DetalleOut]


class ObservacionOut(BaseModel):
    id_venta: int
    numero: str
    fecha_hora: FechaHora
    observacion: str
    revisada: bool
    nota_revision: str | None


class ReporteOut(BaseModel):
    sucursal: dict
    resumen: dict
    productos: list[dict]
    observaciones: list[ObservacionOut]
