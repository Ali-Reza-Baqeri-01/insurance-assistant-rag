from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Read from the environment. Docker Compose fills it from the .env file."""

    database_url: str = "postgresql+psycopg://insurance:insurance@db:5432/insurance"
    openrouter_api_key: str = ""
    ai_model: str = "openai/gpt-6-luna"
    embedding_model: str = "openai/text-embedding-3-small"
    # After this many AI calls in 24 hours, the assistant stops until later.
    ai_daily_limit: int = 200
    # Reading all the documents costs about 5 times more than a first look, so it has its own limit.
    ai_daily_full_reads: int = 40


settings = Settings()
