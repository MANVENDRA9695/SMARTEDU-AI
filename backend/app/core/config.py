from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SMARTEDU-AI"
    database_url: str = "sqlite:///./smartedu.db"
    jwt_secret: str = "development-only-secret-change-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    attendance_warning_threshold: float = 75
    attendance_required_percent: float = 75
    risk_medium_attendance: float = 75
    risk_high_attendance: float = 60
    risk_medium_academic: float = 70
    risk_high_academic: float = 50
    github_token: str = ""
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=( ".env", "../.env"), extra="ignore")


settings = Settings()
