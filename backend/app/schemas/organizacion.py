from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models import EstadoSucursal, Perfil, TipoSucursal, TipoTerminal
from app.tiempo import FechaHora

# Códigos de Softland para API-Bridges-Write: sin espacios (bodega y auxiliar hasta 10, vendedor hasta 4).
SIN_ESPACIOS = r"^\S+$"


class SucursalIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=100, examples=["Feria del Libro 2027"])
    tipo: TipoSucursal | None = None
    direccion: str | None = Field(default=None, max_length=200)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    permitir_venta_sin_stock: bool | None = None
    erp_cod_bodega: str | None = Field(default=None, max_length=10, pattern=SIN_ESPACIOS)
    erp_cod_vendedor: str | None = Field(default=None, max_length=4, pattern=SIN_ESPACIOS)
    erp_cod_aux: str | None = Field(default=None, max_length=10, pattern=SIN_ESPACIOS)
    copiar_de: int | None = Field(default=None, description="Copia surtido, precios, cajas y parámetros (stock en 0)")


class SucursalCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=100)
    tipo: TipoSucursal | None = None
    direccion: str | None = Field(default=None, max_length=200)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    estado: EstadoSucursal | None = None
    permitir_venta_sin_stock: bool | None = None
    erp_cod_bodega: str | None = Field(default=None, max_length=10, pattern=SIN_ESPACIOS)
    erp_cod_vendedor: str | None = Field(default=None, max_length=4, pattern=SIN_ESPACIOS)
    erp_cod_aux: str | None = Field(default=None, max_length=10, pattern=SIN_ESPACIOS)


class SucursalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_sucursal: int
    nombre: str
    tipo: TipoSucursal
    direccion: str | None
    fecha_inicio: date | None
    fecha_fin: date | None
    estado: EstadoSucursal
    permitir_venta_sin_stock: bool
    erp_cod_bodega: str | None
    erp_cod_vendedor: str | None
    erp_cod_aux: str | None
    id_sucursal_origen: int | None
    creada: FechaHora


class TerminalIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=40, examples=["Caja 3"])
    tipo: TipoTerminal = TipoTerminal.caja


class TerminalCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=40)
    activo: bool | None = None


class TerminalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_terminal: int
    id_sucursal: int
    nombre: str
    tipo: TipoTerminal
    activo: bool


class UsuarioIn(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9._-]+$")
    nombre: str = Field(min_length=2, max_length=80)
    perfil: Perfil
    password: str | None = Field(default=None, max_length=128, description="Requerida para administradores")
    pin: str | None = Field(default=None, description="4 dígitos, requerido para cajeros")


class UsuarioCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    activo: bool | None = None
    password: str | None = Field(default=None, max_length=128)
    pin: str | None = Field(default=None, description="Nuevo PIN del cajero (4 dígitos)")


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    username: str
    nombre: str
    perfil: Perfil
    activo: bool


class AdminOut(UsuarioOut):
    pin_autorizacion_vence: FechaHora | None


class PinAutorizacionIn(BaseModel):
    pin: str = Field(pattern=r"^\d{4,6}$", description="PIN para autorizar descuentos (4 a 6 dígitos)")
    horas: int | None = Field(
        default=None, ge=1, le=24 * 31, description="Vigencia; por defecto POS_HORAS_PIN_AUTORIZACION"
    )


class LoginAdminIn(BaseModel):
    username: str = Field(max_length=40)
    password: str = Field(max_length=128)


class LoginCajeroIn(BaseModel):
    username: str = Field(max_length=40)
    pin: str = Field(max_length=4)


class SeleccionarCajaIn(BaseModel):
    id_terminal: int


class TokenAdminOut(BaseModel):
    token: str
    usuario: UsuarioOut


class TokenCajeroOut(BaseModel):
    token: str
    usuario: UsuarioOut


class CajaOpcion(BaseModel):
    id_terminal: int
    nombre: str
    en_uso_por: str | None
    mi_turno_abierto: bool


class SucursalOpcion(BaseModel):
    id_sucursal: int
    nombre: str
    tipo: TipoSucursal
    cajas: list[CajaOpcion]


class OpcionesCajaOut(BaseModel):
    sucursales: list[SucursalOpcion]
    turno_abierto: dict | None


class CajaSeleccionadaOut(BaseModel):
    token: str
    usuario: UsuarioOut
    terminal: TerminalOut
    sucursal: SucursalOut
    turno_abierto: bool
