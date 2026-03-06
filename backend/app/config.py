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

    # Email (Gmail SMTP or any SMTP – free)
    smtp_host:     str = "smtp.gmail.com"
    smtp_port:     int = 587
    smtp_user:     str = ""
    smtp_password: str = "YOUR_GMAIL_APP_PASSWORD"   # Google App Password, NOT your Gmail password

    # ntfy.sh push notifications (free, no account needed)
    # Create a unique topic name, e.g.  disaster-response-alerts-deepak123
    # Subscribers visit https://ntfy.sh/<topic> in browser or ntfy mobile app
    ntfy_topic: str = "your-disaster-topic"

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
    def email_configured(self) -> bool:
        return bool(self.smtp_user and self.smtp_password != "YOUR_GMAIL_APP_PASSWORD")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
