"""Configuration management for Gmail AI Assistant - Department Deployment"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with department isolation"""
    
    # === Department Identification ===
    DEPARTMENT_ID: str = Field(default="default", env="DEPARTMENT_ID")
    DEPARTMENT_NAME: str = Field(default="Default Department", env="DEPARTMENT_NAME")
    
    # App settings
    APP_NAME: str = "gmail-ai-assistant"
    DEBUG: bool = Field(default=False, env="DEBUG")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Server settings
    PORT: int = Field(default=8000, env="PORT")
    HOST: str = Field(default="0.0.0.0", env="HOST")
    ALLOWED_ORIGINS: List[str] = Field(default=["*"], env="ALLOWED_ORIGINS")
    
    # === DATABASE ===
    DATABASE_URL: str = Field(..., env="DATABASE_URL")
    DATABASE_POOL_SIZE: int = Field(default=10, env="DATABASE_POOL_SIZE")
    DATABASE_MAX_OVERFLOW: int = Field(default=20, env="DATABASE_MAX_OVERFLOW")
    
    # Gmail API settings
    GMAIL_CREDENTIALS_PATH: str = Field(
        default="./credentials/gmail-credentials.json",
        env="GMAIL_CREDENTIALS_PATH"
    )
    GMAIL_TOKEN_PATH: str = Field(
        default="./credentials/gmail-token.json",
        env="GMAIL_TOKEN_PATH"
    )
    
    # OpenAI/LLM settings
    OPENAI_API_KEY: str = Field(..., env="OPENAI_API_KEY")
    OPENAI_MODEL: str = Field(default="gpt-4", env="OPENAI_MODEL")
    OPENAI_VISION_MODEL: str = Field(default="gpt-4o", env="OPENAI_VISION_MODEL")
    
    # Voice analysis settings  
    SENT_EMAILS_DAYS: int = Field(default=30, env="SENT_EMAILS_DAYS")
    
    # Cron settings
    CRON_REVIEW_SCHEDULE: str = Field(default="0 */4 * * *", env="CRON_REVIEW_SCHEDULE")
    CRON_SORTING_SCHEDULE: str = Field(default="0 9 * * *", env="CRON_SORTING_SCHEDULE")
    CRON_FILTER_EVAL_SCHEDULE: str = Field(default="0 10 * * 1", env="CRON_FILTER_EVAL_SCHEDULE")
    CRON_TIMEZONE: str = Field(default="UTC", env="CRON_TIMEZONE")
    
    # MCP server settings
    MCP_SSE_ENDPOINT: str = Field(default="/mcp/sse", env="MCP_SSE_ENDPOINT")
    MCP_MESSAGE_ENDPOINT: str = Field(default="/mcp/message", env="MCP_MESSAGE_ENDPOINT")
    
    # === Rate Limiting ===
    RATE_LIMIT_REQUESTS: int = Field(default=100, env="RATE_LIMIT_REQUESTS")  # per minute
    RATE_LIMIT_WINDOW: int = Field(default=60, env="RATE_LIMIT_WINDOW")
    
    # === Scaling ===
    MAX_CONCURRENT_GMAIL_OPS: int = Field(default=10, env="MAX_CONCURRENT_GMAIL_OPS")
    REQUEST_TIMEOUT: int = Field(default=30, env="REQUEST_TIMEOUT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Global settings instance
settings = Settings()


# Get environment-specific settings
def get_settings():
    """Get settings based on environment"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    return Settings()


def get_db_url() -> str:
    """Get database URL with department schema isolation"""
    base_url = settings.DATABASE_URL
    # Railway PostgreSQL URLs are already formatted
    return base_url
