"""Application settings, loaded from the .env file at the project root."""
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    APP_NAME: str = "Talkmint AI"
    ENVIRONMENT: Literal["development", "production"] = "development"
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GOOGLE_CLIENT_ID: str = ""

    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = ""
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-opus-5-6"

    DAILY_ATTEMPT_LIMIT: int = 10
    MAX_AUDIO_BYTES: int = 10 * 1024 * 1024
    MAX_AUDIO_SECONDS: int = 60
    PROCESSING_TIMEOUT_SECONDS: int = 300

    @property
    def speech_enabled(self) -> bool:
        return bool(self.AZURE_SPEECH_KEY and self.AZURE_SPEECH_REGION)

    @property
    def language_enabled(self) -> bool:
        return bool(self.ANTHROPIC_API_KEY)

    @property
    def demo_mode(self) -> bool:
        """Sample feedback is used unless both real services are configured."""
        return not (self.speech_enabled and self.language_enabled)

    @model_validator(mode="after")
    def no_demo_in_production(self) -> "Settings":
        if self.ENVIRONMENT == "production" and self.demo_mode:
            raise ValueError("Azure and Anthropic keys are required in production")
        return self

    def database_url(self, driver: str) -> str:
        return self.DATABASE_URL.replace("postgresql://", f"postgresql+{driver}://", 1)


settings = Settings()
