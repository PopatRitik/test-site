"""Configuration settings for the Playwright Healing Agent."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_DEPLOYMENT: str = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    
    # LangSmith Tracing
    LANGCHAIN_TRACING_V2: bool = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "playwright-healing-agent")
    
    # Agent settings
    MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "10"))
    SLOW_MO_MS: int = int(os.getenv("SLOW_MO_MS", "500"))
    HEADLESS: bool = os.getenv("HEADLESS", "false").lower() == "true"
    
    # Timeouts (ms)
    DEFAULT_TIMEOUT: int = 30000
    NAVIGATION_TIMEOUT: int = 60000
    
    # DOM truncation
    MAX_DOM_SIZE_KB: int = 50
    MAX_ELEMENTS_TO_ANALYZE: int = 100
    
    # Report output
    REPORTS_DIR: Path = Path("reports")
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration."""
        if not cls.AZURE_OPENAI_ENDPOINT:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        if not cls.AZURE_OPENAI_API_KEY:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        return True
    
    @classmethod
    def is_langsmith_enabled(cls) -> bool:
        """Check if LangSmith tracing is properly configured."""
        return cls.LANGCHAIN_TRACING_V2 and bool(cls.LANGCHAIN_API_KEY)


# Singleton config instance
config = Config()
