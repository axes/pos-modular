from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (prefijo POS_) o archivo backend/.env.

    Los datos reales de integraciones (URLs, token, RUT y datos del emisor) solo deben ir en .env.
    """

    model_config = SettingsConfigDict(env_prefix="POS_", env_file=".env", extra="ignore")

    app_name: str = "POS Modular API"
    database_url: str = "sqlite:///./pos.db"
    seed_on_startup: bool = False  # True solo en demostraciones: carga datos de ejemplo si la base está vacía
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:4173"]
    frontend_dist: str = "../dist"
    media_dir: str = "./media"  # imágenes de productos subidas por administración
    host: str = "0.0.0.0"
    port: int = 8000
    zona_horaria: str = "America/Santiago"

    # Seguridad
    jwt_secret: str = ""
    secret_file: str = ".jwt_secret"
    horas_token_admin: int = 8
    horas_token_cajero: int = 14
    admin_password: str = "admin1234"
    horas_pin_autorizacion: int = 24  # vigencia del PIN de autorización de descuentos del administrador

    # Operación
    umbral_pocas_unidades: int = 3
    tasa_iva: float = 0.19

    # Cola de integraciones (boletas pendientes y envíos a Softland)
    cola_activa: bool = True
    cola_intervalo_segundos: int = 60
    cola_max_intentos: int = 20
    timeout_integraciones: float = 20.0

    # Semáforo de conexiones (verificación por TCP, sin consumir las APIs)
    internet_host: str = "1.1.1.1:443"
    estado_cache_segundos: int = 20

    # --- Email de la boleta (SMTP). Sin servidor => modo SIMULADO. ---
    smtp_host: str = ""
    smtp_puerto: int = 587
    smtp_seguridad: str = "starttls"  # starttls | ssl | ninguna
    smtp_usuario: str = ""
    smtp_password: str = ""
    smtp_remitente: str = ""  # dirección From (por defecto, el usuario SMTP)
    smtp_nombre_remitente: str = "Boletas POS"

    # --- Blueline (DTE). Sin URLs => modo SIMULADO. ---
    blueline_url_folio: str = ""
    blueline_url_ted: str = ""
    dte_tipo: int = 39  # boleta electrónica
    dte_rut_emisor: str = "11111111-1"
    dte_razon_social: str = "EMPRESA DEMO"
    dte_giro: str = "Giro de demostración"
    dte_acteco: str = "000000"
    dte_direccion: str = "Dirección de demostración"
    dte_comuna: str = "Comuna"
    dte_ciudad: str = "Ciudad"
    dte_correo: str = "contacto@example.com"
    dte_cdg_vendedor: str = "1"
    dte_sucursal_sii: str = "1 Local"
    dte_formato_impresion: str = "1"
    dte_ind_servicio: str = "3"
    dte_receptor_rut: str = "66666666-6"
    dte_receptor_nombre: str = "Cliente Generico"
    dte_correo_receptor_defecto: str = "noreply@example.com"

    # --- Softland vía API-Bridges-Write (boletas simples). Sin URL => modo SIMULADO. ---
    # URL base del servicio, sin la ruta (p. ej. http://127.0.0.1:8010 si el POS corre en el mismo servidor).
    softland_write_url: str = ""
    # Base de destino: "prueba" o "devir". Debe coincidir con la base del token (cada token sirve para una sola).
    softland_base: Literal["prueba", "devir"] = "prueba"
    softland_token: str = ""  # token de escritura (abw_...). Solo en .env; nunca se registra en logs.
    erp_cod_bodega: str = "EVE"  # por defecto; cada sucursal puede definir el suyo. Debe estar entre las del token.
    erp_cod_vendedor: str = "VEV"
    erp_cod_aux: str = "AUXTIENDA"


settings = Settings()
