"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings for the Citizen Service Navigator."""

    gemini_api_key: str = ""
    asr_provider: str = "mock"
    sarvam_api_key: str = ""
    info_pack_dir: Path = Path("data/info_pack")
    sqlite_db_path: Path = Path("data/navigator.db")
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
