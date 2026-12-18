# Backend Configuration
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI Freight Manager"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_IN: int = 60 * 60 * 24 * 7  # 7 days

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "https://ai-freight-manager.vercel.app"]

    # AI / LLM
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    GROQ_API_KEY: Optional[str] = None
    DEFAULT_AI_MODEL: str = "qwen3.5:4b"
    DEFAULT_AI_PROVIDER: str = "ollama"

    # Email (Resend)
    RESEND_API_KEY: Optional[str] = None
    EMAIL_FROM: str = "noreply@ai-freight-manager.com"

    # Frontend URL
    FRONTEND_URL: str = "https://ai-freight-manager.vercel.app"

    # OSRM
    OSRM_BASE_URL: str = "http://router.project-osrm.org"

    # Paddle
    PADDLE_API_KEY: Optional[str] = None
    PADDLE_WEBHOOK_SECRET: Optional[str] = None
    PADDLE_ENV: str = "sandbox"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()