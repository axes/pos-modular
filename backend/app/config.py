from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (prefijo POS_) o archivo .env."""

    model_config = SettingsConfigDict(env_prefix="POS_", env_file=".env", extra="ignore")

    app_name: str = "POS Modular API"
    database_url: str = "sqlite:///./pos.db"
    # Carga datos de demostración (catálogo, sucursal y usuarios demo) si la base está vacía.
    seed_on_startup: bool = True
    # Orígenes permitidos cuando el frontend corre aparte (desarrollo con Vite).
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:4173"]
    # Carpeta del frontend compilado (npm run build). Si existe, el servidor lo publica en "/".
    frontend_dist: str = "../dist"
    # Red local: 0.0.0.0 permite que otros PCs (Caja 2, Caja 3…) se conecten por IP.
    host: str = "0.0.0.0"
    port: int = 8000

    # Seguridad. Si jwt_secret está vacío se genera uno y se guarda en secret_file.
    jwt_secret: str = ""
    secret_file: str = ".jwt_secret"
    horas_token_admin: int = 8
    horas_token_cajero: int = 12
    # Contraseña del administrador demo creado por la semilla. Cambiarla en producción.
    admin_password: str = "admin1234"

    # Zona horaria de operación (IANA). Se guarda en UTC y se muestra/filtra en esta zona.
    zona_horaria: str = "America/Santiago"

    # Stock igual o menor a este umbral se muestra como "pocas unidades".
    umbral_pocas_unidades: int = 3


settings = Settings()
