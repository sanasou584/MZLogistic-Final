from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_file_encoding="utf-8", extra="ignore")
    DATABASE_URL: str = "postgresql+psycopg2://mz_user:MzLogistic2026Db@127.0.0.1:5432/mz_logistic"
    JWT_SECRET_KEY: str = "change-this-secret-key-before-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    SEED_ADMIN_ENABLED: bool = True
    SEED_ADMIN_NAME: str = "Administrateur MZ"
    SEED_ADMIN_EMAIL: str = "admin@mz.com"
    SEED_ADMIN_PASSWORD: str = "Admin1234"
    MAIL_ENABLED: bool = False
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_PORT: int = 587
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = ""
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    FRONTEND_URL: str = "http://localhost:5173"
    OSRM_BASE_URL: str = "https://router.project-osrm.org"
    OSRM_MAX_POINTS_PER_REQUEST: int = 25
    OSRM_TIMEOUT_SECONDS: int = 25

settings = Settings()
