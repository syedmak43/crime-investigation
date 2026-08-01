import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/crime_investigation.db")
    llm_provider: str = "groq"
    openai_api_key: str = ""
    groq_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    openai_model: str = "gpt-4o"
    groq_model: str = "mixtral-8x7b-32768"
    upload_dir: str = "./data/uploads"
    log_level: str = "INFO"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 1440
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

settings = Settings()
