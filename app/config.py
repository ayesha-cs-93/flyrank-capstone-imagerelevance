from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str
    database_url: str
    similarity_threshold: float = 0.75
    confidence_threshold: float = 0.6

    class Config:
        env_file = ".env"


settings = Settings()
