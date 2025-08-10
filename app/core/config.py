from pydantic_settings import BaseSettings
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    """Application settings"""
    
    # AI Model Configuration
    ai_model_name: str = "hunyuan-1.8b"
    ai_model_path: str = "./models/hunyuan-1.8b"
    device: str = "cuda"  # or cpu
    
    # Browser Configuration
    browser_headless: bool = True  # Changed to True for better Windows compatibility
    browser_timeout: int = 30000
    
    # Application Configuration
    debug: bool = True
    log_level: str = "INFO"
    
    # Security
    secret_key: str = "your-secret-key-here"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()
