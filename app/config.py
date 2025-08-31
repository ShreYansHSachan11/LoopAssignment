import os
from typing import Optional

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./store_monitoring.db")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    DEFAULT_TIMEZONE: str = "America/Chicago"
    REPORT_TIMEOUT: int = int(os.getenv("REPORT_TIMEOUT", "300"))

settings = Settings()
