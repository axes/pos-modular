from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models import EstadoSucursal, Perfil, TipoSucursal, TipoTerminal
from app.tiempo import FechaHora


class SucursalIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=100, examples=["Feria del Libro 2027"])
    tipo: TipoSucursal = TipoSucursal.evento
    direccion: str | None = Field(default=None, max_length=200)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None


class SucursalCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=100)
    tipo: TipoSucursal | None = None
    direccion: str | None = Field(default=None, max_length=200)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    estado: EstadoSucursal | None = None


class SucursalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_sucursal: int
    nombre: str
    tipo: TipoSucursal
    direccion: str | None
    fecha_inicio: date | None
    fecha_fin: date | None
    estado: EstadoSucursal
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


class TerminalPublico(BaseModel):
    """Para la pantalla de configuración del terminal (sin datos sensibles)."""

    id_terminal: int
    nombre: str
    tipo: TipoTerminal
    id_sucursal: int
    sucursal: str


class UsuarioIn(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9._-]+$")
    nombre: str = Field(min_length=2, max_length=80)
    perfil: Perfil
    password: str | None = Field(default=None, max_length=128, description="Requerida para administradores")
    pin: str | None = Field(default=None, description="4 a 6 dígitos, requerido para cajeros")


class UsuarioCambios(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    activo: bool | None = None
    password: str | None = Field(default=None, max_length=128)
    pin: str | None = None


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    username: str
    nombre: str
    perfil: Perfil
    activo: bool


class LoginAdminIn(BaseModel):
    username: str = Field(max_length=40)
    password: str = Field(max_length=128)


class LoginCajeroIn(BaseModel):
    username: str = Field(max_length=40)
    pin: str = Field(max_length=6)
    id_terminal: int


class TokenAdminOut(BaseModel):
    token: str
    usuario: UsuarioOut


class TokenCajeroOut(BaseModel):
    token: str
    usuario: UsuarioOut
    terminal: TerminalOut
    sucursal: SucursalOut
