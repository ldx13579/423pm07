from pydantic_settings import BaseSettings
from typing import Optional
from enum import Enum

class NotificationProvider(str, Enum):
    CONSOLE = "console"
    SMS = "sms"
    WECHAT = "wechat"
    BOTH = "both"

class Settings(BaseSettings):
    SECRET_KEY: str = "your-secret-key-change-in-production-please-12345"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    DATABASE_URL: str = "sqlite:///./vaccine_app.db"
    
    QR_CODE_PREFIX: str = "VA"
    
    NOTIFICATION_PROVIDER: NotificationProvider = NotificationProvider.CONSOLE
    
    SMS_PROVIDER: str = "aliyun"
    SMS_ACCESS_KEY_ID: Optional[str] = None
    SMS_ACCESS_KEY_SECRET: Optional[str] = None
    SMS_SIGN_NAME: Optional[str] = None
    SMS_TEMPLATE_CODE_APPOINTMENT: Optional[str] = None
    SMS_TEMPLATE_CODE_SECOND_DOSE: Optional[str] = None
    SMS_TEMPLATE_CODE_OBSERVATION: Optional[str] = None
    
    WECHAT_APP_ID: Optional[str] = None
    WECHAT_APP_SECRET: Optional[str] = None
    WECHAT_TEMPLATE_APPOINTMENT: Optional[str] = None
    WECHAT_TEMPLATE_SECOND_DOSE: Optional[str] = None
    WECHAT_TEMPLATE_OBSERVATION: Optional[str] = None
    
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_TIMEZONE: str = "Asia/Shanghai"
    
    class Config:
        env_file = ".env"

settings = Settings()
