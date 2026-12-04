from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./dev.db"
    upload_dir: str = "uploads"
    max_upload_mb: int = 20
    secret_key: str = "change-me-before-deploying"
    access_token_minutes: int = 60 * 24 * 7  # 7 days


settings = Settings()
