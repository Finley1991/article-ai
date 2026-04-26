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

    # ComfyUI (Local)
    comfyui_base_url: str = "http://localhost:8188"

    # RunningHub API (Cloud ComfyUI)
    runninghub_api_key: str = ""
    runninghub_base_url: str = "https://www.runninghub.cn/openapi/v2"
    runninghub_workflow_id: str = "2016195556967714818"
    comfyui_provider: str = "local"  # "local" or "runninghub"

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


# Runtime config storage - now using core/storage.py
# Keep compatibility wrappers
def get_runtime_config() -> Dict[str, Any]:
    from core.storage import get_runtime_config as _get_runtime_config
    return _get_runtime_config()


def update_runtime_config(config: Dict[str, Any]) -> None:
    from core.storage import update_runtime_config as _update_runtime_config
    _update_runtime_config(config)


# Initialize default workflows on startup
def initialize_workflows() -> None:
    from core.storage import initialize_default_workflows
    initialize_default_workflows()
