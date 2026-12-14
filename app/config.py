"""Configuración por variables de entorno (12-factor)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "si", "on"}


@dataclass(frozen=True)
class Settings:
    # Proveedor LLM: "ollama" (local), "openai" (cualquier API compatible en la nube) o "fake" (pruebas)
    llm_provider: str = field(default_factory=lambda: os.getenv("RECETIA_LLM_PROVIDER", "ollama"))
    llm_model: str = field(default_factory=lambda: os.getenv("RECETIA_LLM_MODEL", "qwen2.5:3b"))
    ollama_url: str = field(default_factory=lambda: os.getenv("OLLAMA_URL", "http://localhost:11434"))
    openai_base_url: str = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    )
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    llm_timeout: float = field(default_factory=lambda: float(os.getenv("RECETIA_LLM_TIMEOUT", "180")))
    llm_temperature: float = field(
        default_factory=lambda: float(os.getenv("RECETIA_LLM_TEMPERATURE", "0.4"))
    )
    # MCP: si es True la base de conocimiento se consulta vía servidor MCP (stdio)
    use_mcp: bool = field(default_factory=lambda: _env_bool("RECETIA_USE_MCP", True))
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("RECETIA_DB_PATH", "data/recetia.db"))
    )
    max_recipes: int = field(default_factory=lambda: int(os.getenv("RECETIA_MAX_RECIPES", "3")))


def get_settings() -> Settings:
    return Settings()
