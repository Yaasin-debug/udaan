from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "CampusTwin 3D API"
    app_version: str = "1.0.0"
    database_url: str = f"sqlite:///{(BASE_DIR / 'campustwin.db').as_posix()}"
    cors_origins: list[str] = ["*"]
    demo_data_label: str = "SIMULATED DEMO READINGS"

    class Config:
        env_file = ".env"


settings = Settings()
