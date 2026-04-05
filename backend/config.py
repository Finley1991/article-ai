import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional, List, Dict, Any


class Settings(BaseSettings):
    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8001

    # LLM
    llm_provider: str = "ollama"
    llm_base_url: str = "http://localhost:11434"
    llm_api_key: str = ""
    llm_model: str = "qwen3.5:35b"
    llm_proxy: Optional[str] = None

    # ComfyUI
    comfyui_base_url: str = "http://localhost:8188"

    # Tavily
    tavily_api_key: str = ""

    # Free Image APIs
    unsplash_access_key: str = ""
    pexels_api_key: str = ""

    # Paths
    data_dir: Path = Path("./data")
    projects_dir: Path = Path("./data/projects")
    prompts_dir: Path = Path("./data/prompts")

    # CORS
    frontend_url: str = "http://localhost:5174"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


_settings: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        # Ensure directories exist
        _settings.data_dir.mkdir(parents=True, exist_ok=True)
        _settings.projects_dir.mkdir(parents=True, exist_ok=True)
        _settings.prompts_dir.mkdir(parents=True, exist_ok=True)
    return _settings


# Runtime config storage (for settings modified via API)
_runtime_config: Dict[str, Any] = {}


def get_runtime_config() -> Dict[str, Any]:
    return _runtime_config


def update_runtime_config(config: Dict[str, Any]) -> None:
    global _runtime_config
    _runtime_config.update(config)
    # Save to config.json
    config_path = get_settings().data_dir / "config.json"
    import json
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(_runtime_config, f, ensure_ascii=False, indent=2)


def load_runtime_config() -> None:
    global _runtime_config
    config_path = get_settings().data_dir / "config.json"
    if config_path.exists():
        import json
        with open(config_path, "r", encoding="utf-8") as f:
            _runtime_config = json.load(f)


# Load on module import
load_runtime_config()
