from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (prefijo POS_) o archivo .env."""

    model_config = SettingsConfigDict(env_prefix="POS_", env_file=".env", extra="ignore")

    app_name: str = "POS Modular API"
    database_url: str = "sqlite:///./pos.db"
    seed_on_startup: bool = True
    # Orígenes permitidos cuando el frontend corre aparte (desarrollo con Vite).
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:4173"]
    # Carpeta del frontend compilado (npm run build). Si existe, el servidor lo publica en "/".
    frontend_dist: str = "../dist"
    # Red local: 0.0.0.0 permite que otros PCs (Caja 2, Caja 3…) se conecten por IP.
    host: str = "0.0.0.0"
    port: int = 8000


settings = Settings()
