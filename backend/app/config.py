from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (prefijo POS_) o archivo .env."""

    model_config = SettingsConfigDict(env_prefix="POS_", env_file=".env", extra="ignore")

    app_name: str = "POS Modular API"
    database_url: str = "sqlite:///./pos.db"
    seed_on_startup: bool = True
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:4173"]


settings = Settings()
