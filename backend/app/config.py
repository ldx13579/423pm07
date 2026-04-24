from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    SECRET_KEY: str = "your-secret-key-change-in-production-please-12345"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    DATABASE_URL: str = "sqlite:///./vaccine_app.db"
    
    QR_CODE_PREFIX: str = "VA"
    
    class Config:
        env_file = ".env"

settings = Settings()
