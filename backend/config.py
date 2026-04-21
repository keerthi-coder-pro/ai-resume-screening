from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",              # ✅ simple + reliable
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_mode: str = "local"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "hireatlas"

    # AI Provider: gemini | openrouter | ollama | none
    ai_provider: str = "none"

    # Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # OpenRouter (supports multiple free-tier models)
    openrouter_api_key: str = ""
    openrouter_model: str = "mistralai/mistral-7b-instruct:free"
    openrouter_site_url: str = "http://localhost:5173"
    openrouter_site_name: str = "HireAtlas"

    # Ollama local LLM
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_provider_normalized(self) -> str:
        return (self.ai_provider or "none").strip().lower()

    @property
    def ai_configured(self) -> bool:
        if self.ai_provider_normalized == "gemini":
            return bool(self.gemini_api_key)
        if self.ai_provider_normalized == "openrouter":
            return bool(self.openrouter_api_key)
        if self.ai_provider_normalized == "ollama":
            return bool(self.ollama_base_url and self.ollama_model)
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()