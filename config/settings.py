from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: str = "openai"

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-10-21"

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"

    llm_temperature: float = 0.2
    llm_max_tokens: int = 800
    llm_timeout_seconds: float = 30.0
    llm_max_retries: int = 3

    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = ""

    redis_url: str = ""
    redis_session_ttl_seconds: int = 86400

    rate_limit_max_questions: int = 10
    rate_limit_window_seconds: int = 86400


settings = Settings()
