from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Automatically find .env regardless of whether tests/scripts run from root or backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BACKEND_DIR / ".env"

# Populate os.environ so third-party libraries (e.g. Langfuse, OpenAI) detect credentials automatically
load_dotenv(ENV_PATH)


class Settings(BaseSettings):

    APP_NAME: str = "OpenSource Navigator"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str
    GITHUB_TOKEN: str | None = None
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4o-mini"
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH),
        extra="ignore"
    )


settings = Settings()