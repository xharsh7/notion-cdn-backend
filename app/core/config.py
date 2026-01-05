from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    notion_api_key: str = Field(alias="NOTION_API_KEY")
    notion_database_id: str = Field(alias="NOTION_DATABASE_ID")

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
