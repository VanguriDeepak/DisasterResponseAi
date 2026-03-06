"""
Application configuration using pydantic-settings.
Reads values from .env file automatically.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = "root"
    db_name: str = "disaster_response"

    # Server
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = True

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:5500,http://127.0.0.1:8080"

    # Twilio
    twilio_account_sid: str = "YOUR_TWILIO_ACCOUNT_SID"
    twilio_auth_token: str = "YOUR_TWILIO_AUTH_TOKEN"
    twilio_phone_from: str = "+1XXXXXXXXXX"

    # GDACS
    gdacs_feed_url: str = "https://www.gdacs.org/xml/rss.xml"

    # Nominatim
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    nominatim_user_agent: str = "DisasterResponseAI/1.0"

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
