"""Configuration management for Second Brain."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="SECOND_BRAIN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Second Brain"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./second_brain.db",
        description="SQLite database URL",
    )

    # Vault
    vault_path: Path = Field(
        default=Path.home() / "second-brain-vault",
        description="Path to Obsidian vault",
    )

    # Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_model_summary: str = "llama3.2"
    ollama_model_categorize: str = "llama3.2"
    ollama_model_link: str = "llama3.2"
    ollama_model_agent: str = "llama3.2"
    ollama_model_router: str = "qwen2.5:7b-instruct"
    ollama_model_judge: str = "qwen2.5:7b-instruct"

    # File limits
    max_file_size_mb: int = 10
    max_content_length: int = 50000  # characters

    # Watcher
    watch_folder: Path | None = None
    watch_enabled: bool = True

    # Web research
    web_research_max_markdown_chars: int = 6000

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    def get_vault_path(self) -> Path:
        """Get vault path, creating if necessary."""
        vault = self.vault_path
        vault.mkdir(parents=True, exist_ok=True)
        return vault

    def get_database_path(self) -> Path:
        """Extract database file path from URL."""
        # Extract path from sqlite URL
        if self.database_url.startswith("sqlite"):
            # Handle sqlite+aiosqlite:///./path or sqlite:///./path
            path_part = self.database_url.split("///")[-1]
            return Path(path_part)
        raise ValueError("Database URL must be SQLite")


settings = Settings()
