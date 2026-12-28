from pathlib import Path
import os
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    APP_NAME: str = "MediDesk Cloud API"
    APP_VERSION: str = "1.0.0"

    # PostgreSQL
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "127.0.0.1")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5433"))
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "medidesk_clinic")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "clinic_admin")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "change_me_local_only")

    # LocalStack / AWS S3
    AWS_DEFAULT_REGION: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "test")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "test")
    LOCALSTACK_ENDPOINT: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "medidesk-clinic-files-local")

    # Auth / JWT (override JWT_SECRET in .env for any non-local environment)
    JWT_SECRET: str = os.getenv("JWT_SECRET", "medidesk-local-dev-secret-change-me")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

    @property
    def database_dsn(self) -> str:
        return (
            f"host={self.POSTGRES_HOST} "
            f"port={self.POSTGRES_PORT} "
            f"dbname={self.POSTGRES_DB} "
            f"user={self.POSTGRES_USER} "
            f"password={self.POSTGRES_PASSWORD}"
        )


settings = Settings()
