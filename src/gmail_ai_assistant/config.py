"""Configuration management for Gmail AI Assistant"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # App settings
    APP_NAME: str = "gmail-ai-assistant"
    DEBUG: bool = Field(default=False, env="DEBUG")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Server settings
    PORT: int = Field(default=8000, env="PORT")
    HOST: str = Field(default="0.0.0.0", env="HOST")
    ALLOWED_ORIGINS: List[str] = Field(default=["*"], env="ALLOWED_ORIGINS")
    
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
    VOICE_PROFILE_PATH: str = Field(
        default="./data/voice_profile.json",
        env="VOICE_PROFILE_PATH"
    )
    SENT_EMAILS_DAYS: int = Field(default=30, env="SENT_EMAILS_DAYS")
    
    # Context management
    CONTEXT_FILE_PATH: str = Field(
        default="./data/workspace_context.json",
        env="CONTEXT_FILE_PATH"
    )
    
    # Priority contacts
    PRIORITY_CONFIG_PATH: str = Field(
        default="./data/priority_contacts.json",
        env="PRIORITY_CONFIG_PATH"
    )
    
    # Cron settings
    CRON_REVIEW_SCHEDULE: str = Field(default="0 */4 * * *", env="CRON_REVIEW_SCHEDULE")  # Every 4 hours
    CRON_SORTING_SCHEDULE: str = Field(default="0 9 * * *", env="CRON_SORTING_SCHEDULE")    # Daily at 9am
    CRON_FILTER_EVAL_SCHEDULE: str = Field(default="0 10 * * 1", env="CRON_FILTER_EVAL_SCHEDULE")  # Weekly on Monday
    CRON_TIMEZONE: str = Field(default="UTC", env="CRON_TIMEZONE")
    
    # Data storage
    DATA_DIR: str = Field(default="./data", env="DATA_DIR")
    
    # MCP server settings
    MCP_SSE_ENDPOINT: str = Field(default="/mcp/sse", env="MCP_SSE_ENDPOINT")
    MCP_MESSAGE_ENDPOINT: str = Field(default="/mcp/message", env="MCP_MESSAGE_ENDPOINT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Global settings instance
settings = Settings()


def ensure_directories():
    """Ensure all required directories exist"""
    from pathlib import Path
    
    directories = [
        settings.DATA_DIR,
        os.path.dirname(settings.GMAIL_CREDENTIALS_PATH),
        os.path.dirname(settings.GMAIL_TOKEN_PATH),
        os.path.dirname(settings.VOICE_PROFILE_PATH),
        os.path.dirname(settings.CONTEXT_FILE_PATH),
        os.path.dirname(settings.PRIORITY_CONFIG_PATH),
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


# AWS Lambda specific configurations
class LambdaSettings(Settings):
    """Settings optimized for AWS Lambda"""
    ENVIRONMENT: str = "lambda"
    DATA_DIR: str = "/tmp/data"
    VOICE_PROFILE_PATH: str = "/tmp/data/voice_profile.json"
    CONTEXT_FILE_PATH: str = "/tmp/data/workspace_context.json"
    PRIORITY_CONFIG_PATH: str = "/tmp/data/priority_contacts.json"


# Railway specific configurations
class RailwaySettings(Settings):
    """Settings optimized for Railway"""
    ENVIRONMENT: str = "railway"
    DATA_DIR: str = "/app/data"
    PORT: int = 8000


# Get environment-specific settings
def get_settings():
    """Get settings based on environment"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    if env == "lambda":
        return LambdaSettings()
    elif env == "railway":
        return RailwaySettings()
    return Settings()
