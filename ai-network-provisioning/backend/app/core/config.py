from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # App Info
    APP_NAME: str = "AI Network Provisioning System"
    APP_VERSION: str = "2.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/network_provisioning"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # Neo4j (Topology Graph)
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Network Discovery
    DISCOVERY_SUBNETS: List[str] = ["192.168.0.0/24", "192.168.1.0/24"]
    DISCOVERY_TIMEOUT: int = 5
    MAX_RETRIES: int = 3
    
    # Device Credentials
    DEFAULT_USERNAME: str = "admin"
    DEFAULT_PASSWORD: str = "admin"
    
    # AI Engine
    AI_MODEL_PATH: str = "./models"
    ENABLE_LEARNING: bool = True
    CONFIDENCE_THRESHOLD: float = 0.85
    
    # Reporting
    REPORT_DIR: str = "./reports"
    EMAIL_SMTP_SERVER: str = "smtp.example.com"
    EMAIL_SMTP_PORT: int = 587
    EMAIL_SENDER: str = "noreply@example.com"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/app.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
