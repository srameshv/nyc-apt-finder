from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://app:localdevpassword@localhost:5432/nyc_apartments"
    admin_username: str = "admin"
    admin_password: str = "changeme"
    frontend_url: str = "http://localhost:3000"
    scraper_enabled: bool = True
    proxy_url: str | None = None
    scraper_delay_seconds: int = 3
    resend_api_key: str = ""
    email_from: str = "nyc-finder@yourdomain.com"
    nyc_app_token: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
