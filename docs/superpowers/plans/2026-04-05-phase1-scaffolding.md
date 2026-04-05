# Phase 1: Project Scaffolding & Infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up the complete project structure with backend and frontend scaffolding, core infrastructure (LLM client, config management, project storage), and basic settings UI.

**Architecture:** Single monolithic application with FastAPI backend and React frontend. Reuse novelcomic's core patterns and components where applicable.

**Tech Stack:** FastAPI, Pydantic, React 18, TypeScript, Tailwind CSS, Vite

---

## Prerequisites

**Reference novelcomic project:** `/Users/wyf-mac/Documents/code/claudecode/novelcomic`

Copy patterns and code from:
- `novelcomic/backend/core/llm_client.py` - LLM client
- `novelcomic/backend/config.py` - Config management
- `novelcomic/backend/main.py` - FastAPI setup
- `novelcomic/frontend/src/services/api.ts` - API client pattern
- `novelcomic/frontend/src/pages/Settings.tsx` - Settings UI pattern

---

## Task 1: Initialize Backend Project Structure

**Files:**
- Create: `article-ai/backend/requirements.txt`
- Create: `article-ai/backend/.env.example`
- Create: `article-ai/backend/config.py`
- Create: `article-ai/backend/main.py`
- Create: `article-ai/backend/__init__.py`
- Create: `article-ai/backend/models/__init__.py`
- Create: `article-ai/backend/models/schemas.py`
- Create: `article-ai/backend/core/__init__.py`
- Create: `article-ai/backend/api/__init__.py`
- Create: `article-ai/data/` (directory)

### Step 1.1: Create project directories

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
mkdir -p backend/models backend/core backend/api data/projects data/prompts
```

### Step 1.2: Create requirements.txt

```txt
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.5.2
pydantic-settings==2.1.0
aiohttp==3.9.1
python-multipart==0.0.6
feedparser==6.0.10
beautifulsoup4==4.12.2
requests==2.31.0
python-dotenv==1.0.0
```

### Step 1.3: Create .env.example

```env
# Backend
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8001

# LLM Settings
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434
LLM_API_KEY=
LLM_MODEL=qwen3.5:35b
LLM_PROXY=

# ComfyUI
COMFYUI_BASE_URL=http://localhost:8188

# Tavily
TAVILY_API_KEY=

# Free Image APIs
UNSPLASH_ACCESS_KEY=
PEXELS_API_KEY=

# Paths
DATA_DIR=./data
PROJECTS_DIR=./data/projects
PROMPTS_DIR=./data/prompts
```

### Step 1.4: Create config.py

```python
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
```

### Step 1.5: Create main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from config import get_settings, load_runtime_config
from api import settings, projects

# Import other routers later as we build them
# from api import topics, writing, research, images, review, formatting


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    load_runtime_config()
    yield
    # Shutdown


settings_obj = get_settings()

app = FastAPI(
    title="Article-AI API",
    description="微信公众号自动化写稿平台 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings_obj.frontend_url, "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])
app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
# Register other routers later
# app.include_router(topics.router, prefix="/api/topics", tags=["topics"])
# app.include_router(writing.router, prefix="/api/writing", tags=["writing"])
# app.include_router(research.router, prefix="/api/research", tags=["research"])
# app.include_router(images.router, prefix="/api/images", tags=["images"])
# app.include_router(review.router, prefix="/api/review", tags=["review"])
# app.include_router(formatting.router, prefix="/api/formatting", tags=["formatting"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "article-ai"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings_obj.backend_host,
        port=settings_obj.backend_port,
        reload=True,
    )
```

### Step 1.6: Create models/schemas.py

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
import uuid


class ProjectStatus(str, Enum):
    TOPIC_SELECTION = "topic_selection"
    WRITING = "writing"
    REVIEWING = "reviewing"
    FORMATTING = "formatting"
    COMPLETED = "completed"


class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"


# ============== Settings Schemas ==============

class LLMConfig(BaseModel):
    provider: LLMProvider = LLMProvider.OLLAMA
    base_url: str = "http://localhost:11434"
    api_key: str = ""
    model: str = "qwen3.5:35b"
    proxy: Optional[str] = None


class ComfyUIConfig(BaseModel):
    base_url: str = "http://localhost:8188"


class TavilyConfig(BaseModel):
    api_key: str = ""


class ImageAPIConfig(BaseModel):
    unsplash_access_key: str = ""
    pexels_api_key: str = ""


class Settings(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    comfyui: ComfyUIConfig = Field(default_factory=ComfyUIConfig)
    tavily: TavilyConfig = Field(default_factory=TavilyConfig)
    image_apis: ImageAPIConfig = Field(default_factory=ImageAPIConfig)


class TestConnectionRequest(BaseModel):
    config: LLMConfig


class TestConnectionResponse(BaseModel):
    success: bool
    message: str


# ============== Project Schemas ==============

class TopicInfo(BaseModel):
    title: str = ""
    description: str = ""
    source: Optional[str] = None
    score: Optional[float] = None


class ResearchItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    url: Optional[str] = None
    summary: str = ""
    content: str = ""
    confirmed: bool = False


class ImageItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str = ""
    local_path: Optional[str] = None
    source: str = ""  # "tavily", "unsplash", "pexels", "comfyui"
    prompt: Optional[str] = None
    selected: bool = False


class ReviewScore(BaseModel):
    title_score: int = 0
    structure_score: int = 0
    logic_score: int = 0
    readability_score: int = 0
    overall_score: int = 0
    suggestions: List[str] = Field(default_factory=list)


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    status: ProjectStatus = ProjectStatus.TOPIC_SELECTION
    topic: TopicInfo = Field(default_factory=TopicInfo)
    content: str = ""  # Markdown content
    outline: str = ""  # Article outline
    research: List[ResearchItem] = Field(default_factory=list)
    images: List[ImageItem] = Field(default_factory=list)
    review: Optional[ReviewScore] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ProjectCreate(BaseModel):
    title: str


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[ProjectStatus] = None
    topic: Optional[TopicInfo] = None
    content: Optional[str] = None
    outline: Optional[str] = None
    research: Optional[List[ResearchItem]] = None
    images: Optional[List[ImageItem]] = None
    review: Optional[ReviewScore] = None
```

### Step 1.7: Create empty __init__.py files

```bash
touch article-ai/backend/__init__.py
touch article-ai/backend/models/__init__.py
touch article-ai/backend/core/__init__.py
touch article-ai/backend/api/__init__.py
```

### Step 1.8: Initialize git repo (optional but recommended)

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git init
cat > .gitignore << 'EOF'
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
.env
.venv
env/
venv/
ENV/
node_modules/
.vite/
dist/
.DS_Store
data/*.json
!data/.gitkeep
data/projects/
data/prompts/
EOF
touch data/.gitkeep
git add .
git commit -m "Initial project scaffolding"
```

---

## Task 2: Implement LLM Client (reuse from novelcomic)

**Files:**
- Create: `article-ai/backend/core/llm_client.py`
- Reference: `novelcomic/backend/core/llm_client.py`

### Step 2.1: Copy novelcomic's llm_client.py

Read from `novelcomic/backend/core/llm_client.py` and copy to `article-ai/backend/core/llm_client.py`. The file should support:
- Ollama and OpenAI providers
- Chat completions
- Proxy support
- Connection testing

```python
"""
LLM Client - Supports Ollama and OpenAI compatible APIs
Copied from novelcomic project
"""
import aiohttp
import asyncio
from typing import Optional, List, Dict, Any, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
import json

from config import get_settings, get_runtime_config


class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"


@dataclass
class Message:
    role: str
    content: str


@dataclass
class LLMConfig:
    provider: LLMProvider
    base_url: str
    api_key: str
    model: str
    proxy: Optional[str] = None


def get_llm_config() -> LLMConfig:
    settings = get_settings()
    runtime_config = get_runtime_config()

    # Get from runtime config if available, otherwise use env/defaults
    llm_config = runtime_config.get("llm", {})
    return LLMConfig(
        provider=LLMProvider(llm_config.get("provider", settings.llm_provider)),
        base_url=llm_config.get("base_url", settings.llm_base_url),
        api_key=llm_config.get("api_key", settings.llm_api_key),
        model=llm_config.get("model", settings.llm_model),
        proxy=llm_config.get("proxy", settings.llm_proxy),
    )


class LLMClient:
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_llm_config()

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        return headers

    def _get_base_url(self) -> str:
        if self.config.provider == LLMProvider.OLLAMA:
            return f"{self.config.base_url}/api"
        else:
            return f"{self.config.base_url}/v1"

    async def test_connection(self) -> tuple[bool, str]:
        """Test if LLM connection is working"""
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            connector = None
            if self.config.proxy:
                connector = aiohttp.TCPConnector(ssl=False)

            async with aiohttp.ClientSession(
                timeout=timeout, connector=connector
            ) as session:
                if self.config.provider == LLMProvider.OLLAMA:
                    # Test Ollama by listing tags
                    url = f"{self.config.base_url}/api/tags"
                    proxy = self.config.proxy if self.config.proxy else None
                    async with session.get(url, proxy=proxy) as response:
                        if response.status == 200:
                            return True, "Ollama connection successful"
                        else:
                            return False, f"Ollama returned status {response.status}"
                else:
                    # Test OpenAI by listing models
                    url = f"{self.config.base_url}/v1/models"
                    headers = self._get_headers()
                    proxy = self.config.proxy if self.config.proxy else None
                    async with session.get(url, headers=headers, proxy=proxy) as response:
                        if response.status == 200:
                            return True, "OpenAI API connection successful"
                        else:
                            text = await response.text()
                            return False, f"OpenAI API returned status {response.status}: {text}"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    async def chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> str:
        """Send a chat request and get the full response"""
        if stream:
            full_response = ""
            async for chunk in self.chat_stream(messages, temperature, max_tokens):
                full_response += chunk
            return full_response

        timeout = aiohttp.ClientTimeout(total=300)
        connector = None
        if self.config.proxy:
            connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(
            timeout=timeout, connector=connector
        ) as session:
            if self.config.provider == LLMProvider.OLLAMA:
                url = f"{self.config.base_url}/api/chat"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                    },
                }
                if max_tokens:
                    payload["options"]["num_predict"] = max_tokens
            else:
                url = f"{self.config.base_url}/v1/chat/completions"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "temperature": temperature,
                    "stream": False,
                }
                if max_tokens:
                    payload["max_tokens"] = max_tokens

            headers = self._get_headers()
            proxy = self.config.proxy if self.config.proxy else None

            async with session.post(
                url, json=payload, headers=headers, proxy=proxy
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"LLM request failed: {response.status} - {text}")

                result = await response.json()

                if self.config.provider == LLMProvider.OLLAMA:
                    return result.get("message", {}).get("content", "")
                else:
                    return result.get("choices", [{}])[0].get("message", {}).get("content", "")

    async def chat_stream(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Send a chat request with streaming response"""
        timeout = aiohttp.ClientTimeout(total=300)
        connector = None
        if self.config.proxy:
            connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(
            timeout=timeout, connector=connector
        ) as session:
            if self.config.provider == LLMProvider.OLLAMA:
                url = f"{self.config.base_url}/api/chat"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "stream": True,
                    "options": {
                        "temperature": temperature,
                    },
                }
                if max_tokens:
                    payload["options"]["num_predict"] = max_tokens
            else:
                url = f"{self.config.base_url}/v1/chat/completions"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "temperature": temperature,
                    "stream": True,
                }
                if max_tokens:
                    payload["max_tokens"] = max_tokens

            headers = self._get_headers()
            proxy = self.config.proxy if self.config.proxy else None

            async with session.post(
                url, json=payload, headers=headers, proxy=proxy
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"LLM request failed: {response.status} - {text}")

                async for line in response.content:
                    if not line:
                        continue
                    line = line.decode("utf-8").strip()
                    if not line:
                        continue

                    if self.config.provider == LLMProvider.OLLAMA:
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            pass
                    else:
                        if line.startswith("data: "):
                            line = line[6:]
                            if line == "[DONE]":
                                break
                            try:
                                data = json.loads(line)
                                delta = data.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                pass


# Singleton client instance
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _client
    _client = LLMClient()
    return _client


def reset_llm_client() -> None:
    global _client
    _client = None
```

---

## Task 3: Implement Settings API

**Files:**
- Create: `article-ai/backend/api/settings.py`

### Step 3.1: Create settings.py API router

```python
from fastapi import APIRouter, HTTPException
from models.schemas import (
    Settings,
    LLMConfig,
    ComfyUIConfig,
    TavilyConfig,
    ImageAPIConfig,
    TestConnectionRequest,
    TestConnectionResponse,
)
from config import (
    get_settings,
    get_runtime_config,
    update_runtime_config,
)
from core.llm_client import LLMClient, LLMConfig as LLMConfigInternal, LLMProvider

router = APIRouter()


def _merge_settings() -> Settings:
    """Merge default settings with runtime config"""
    settings = get_settings()
    runtime_config = get_runtime_config()

    result = Settings()

    # Merge LLM settings
    llm_runtime = runtime_config.get("llm", {})
    result.llm = LLMConfig(
        provider=LLMProvider(llm_runtime.get("provider", settings.llm_provider)),
        base_url=llm_runtime.get("base_url", settings.llm_base_url),
        api_key=llm_runtime.get("api_key", settings.llm_api_key),
        model=llm_runtime.get("model", settings.llm_model),
        proxy=llm_runtime.get("proxy", settings.llm_proxy),
    )

    # Merge ComfyUI settings
    comfyui_runtime = runtime_config.get("comfyui", {})
    result.comfyui = ComfyUIConfig(
        base_url=comfyui_runtime.get("base_url", settings.comfyui_base_url),
    )

    # Merge Tavily settings
    tavily_runtime = runtime_config.get("tavily", {})
    result.tavily = TavilyConfig(
        api_key=tavily_runtime.get("api_key", settings.tavily_api_key),
    )

    # Merge Image API settings
    image_apis_runtime = runtime_config.get("image_apis", {})
    result.image_apis = ImageAPIConfig(
        unsplash_access_key=image_apis_runtime.get(
            "unsplash_access_key", settings.unsplash_access_key
        ),
        pexels_api_key=image_apis_runtime.get(
            "pexels_api_key", settings.pexels_api_key
        ),
    )

    return result


@router.get("", response_model=Settings)
async def get_settings_endpoint():
    """Get current settings"""
    return _merge_settings()


@router.put("", response_model=Settings)
async def update_settings_endpoint(settings: Settings):
    """Update settings"""
    update_runtime_config({
        "llm": {
            "provider": settings.llm.provider.value,
            "base_url": settings.llm.base_url,
            "api_key": settings.llm.api_key,
            "model": settings.llm.model,
            "proxy": settings.llm.proxy,
        },
        "comfyui": {
            "base_url": settings.comfyui.base_url,
        },
        "tavily": {
            "api_key": settings.tavily.api_key,
        },
        "image_apis": {
            "unsplash_access_key": settings.image_apis.unsplash_access_key,
            "pexels_api_key": settings.image_apis.pexels_api_key,
        },
    })
    return _merge_settings()


@router.post("/test-llm", response_model=TestConnectionResponse)
async def test_llm_connection(request: TestConnectionRequest):
    """Test LLM connection"""
    try:
        config = LLMConfigInternal(
            provider=LLMProvider(request.config.provider.value),
            base_url=request.config.base_url,
            api_key=request.config.api_key,
            model=request.config.model,
            proxy=request.config.proxy,
        )
        client = LLMClient(config)
        success, message = await client.test_connection()
        return TestConnectionResponse(success=success, message=message)
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))


@router.post("/test-comfyui", response_model=TestConnectionResponse)
async def test_comfyui_connection():
    """Test ComfyUI connection"""
    import aiohttp

    settings = _merge_settings()
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            url = f"{settings.comfyui.base_url}/system_stats"
            async with session.get(url) as response:
                if response.status == 200:
                    return TestConnectionResponse(
                        success=True, message="ComfyUI connection successful"
                    )
                else:
                    return TestConnectionResponse(
                        success=False, message=f"ComfyUI returned status {response.status}"
                    )
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))


@router.post("/test-tavily", response_model=TestConnectionResponse)
async def test_tavily_connection():
    """Test Tavily API connection"""
    import aiohttp

    settings = _merge_settings()
    if not settings.tavily.api_key:
        return TestConnectionResponse(success=False, message="Tavily API key not configured")

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            url = "https://api.tavily.com/search"
            payload = {
                "api_key": settings.tavily.api_key,
                "query": "test",
                "search_depth": "basic",
                "max_results": 1,
            }
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    return TestConnectionResponse(
                        success=True, message="Tavily API connection successful"
                    )
                else:
                    text = await response.text()
                    return TestConnectionResponse(
                        success=False, message=f"Tavily API returned status {response.status}: {text}"
                    )
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))
```

---

## Task 4: Implement Projects API (Project Management)

**Files:**
- Create: `article-ai/backend/api/projects.py`

### Step 4.1: Create projects.py API router

```python
from fastapi import APIRouter, HTTPException
from typing import List
from pathlib import Path
import json
from datetime import datetime

from models.schemas import Project, ProjectCreate, ProjectUpdate, ProjectStatus
from config import get_settings

router = APIRouter()


def _get_project_path(project_id: str) -> Path:
    settings = get_settings()
    return settings.projects_dir / f"{project_id}.json"


def _load_project(project_id: str) -> Project:
    path = _get_project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Parse dates
    if "created_at" in data and isinstance(data["created_at"], str):
        data["created_at"] = datetime.fromisoformat(data["created_at"])
    if "updated_at" in data and isinstance(data["updated_at"], str):
        data["updated_at"] = datetime.fromisoformat(data["updated_at"])
    return Project(**data)


def _save_project(project: Project) -> None:
    path = _get_project_path(project.id)
    # Convert to dict with ISO dates
    data = project.model_dump()
    data["created_at"] = data["created_at"].isoformat()
    data["updated_at"] = data["updated_at"].isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@router.get("", response_model=List[Project])
async def list_projects():
    """List all projects"""
    settings = get_settings()
    projects = []

    for path in settings.projects_dir.glob("*.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "created_at" in data and isinstance(data["created_at"], str):
                data["created_at"] = datetime.fromisoformat(data["created_at"])
            if "updated_at" in data and isinstance(data["updated_at"], str):
                data["updated_at"] = datetime.fromisoformat(data["updated_at"])
            projects.append(Project(**data))
        except Exception as e:
            print(f"Error loading project {path}: {e}")
            continue

    # Sort by updated_at descending
    projects.sort(key=lambda p: p.updated_at, reverse=True)
    return projects


@router.post("", response_model=Project)
async def create_project(project_create: ProjectCreate):
    """Create a new project"""
    project = Project(
        title=project_create.title,
        status=ProjectStatus.TOPIC_SELECTION,
    )
    _save_project(project)
    return project


@router.get("/{project_id}", response_model=Project)
async def get_project(project_id: str):
    """Get a project by ID"""
    return _load_project(project_id)


@router.put("/{project_id}", response_model=Project)
async def update_project(project_id: str, project_update: ProjectUpdate):
    """Update a project"""
    project = _load_project(project_id)

    update_data = project_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field != "id":  # Don't allow changing ID
            setattr(project, field, value)

    project.updated_at = datetime.now()
    _save_project(project)
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete a project"""
    path = _get_project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    path.unlink()
    return {"success": True, "message": "Project deleted"}
```

---

## Task 5: Initialize Frontend Project

**Files:**
- Create: `article-ai/frontend/package.json`
- Create: `article-ai/frontend/vite.config.ts`
- Create: `article-ai/frontend/tsconfig.json`
- Create: `article-ai/frontend/tailwind.config.js`
- Create: `article-ai/frontend/postcss.config.js`
- Create: `article-ai/frontend/index.html`
- Create: `article-ai/frontend/src/main.tsx`
- Create: `article-ai/frontend/src/App.tsx`
- Create: `article-ai/frontend/src/vite-env.d.ts`
- Create: `article-ai/frontend/src/index.css`
- Create: `article-ai/frontend/src/services/api.ts`
- Create: `article-ai/frontend/src/types/index.ts`
- Reference: `novelcomic/frontend/` for patterns

### Step 5.1: Create frontend package.json

```json
{
  "name": "article-ai-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite --port 5174",
    "build": "tsc && vite build",
    "preview": "vite preview --port 5174"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.2",
    "lucide-react": "^0.294.0",
    "clsx": "^2.0.0",
    "tailwind-merge": "^2.1.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.43",
    "@types/react-dom": "^18.2.17",
    "@vitejs/plugin-react": "^4.2.1",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32",
    "tailwindcss": "^3.3.6",
    "typescript": "^5.3.3",
    "vite": "^5.0.8"
  }
}
```

### Step 5.2: Create vite.config.ts

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      '/api': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
})
```

### Step 5.3: Create tsconfig.json

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

### Step 5.4: Create tsconfig.node.json

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true,
    "strict": true
  },
  "include": ["vite.config.ts"]
}
```

### Step 5.5: Create tailwind.config.js

```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#fdf4ff',
          100: '#fae8ff',
          200: '#f5d0fe',
          300: '#f0abfc',
          400: '#e879f9',
          500: '#d946ef',
          600: '#c026d3',
          700: '#a21caf',
          800: '#86198f',
          900: '#701a75',
        },
      },
    },
  },
  plugins: [],
}
```

### Step 5.6: Create postcss.config.js

```javascript
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
```

### Step 5.7: Create index.html

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Article-AI - 微信公众号自动化写稿平台</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

### Step 5.8: Create src/index.css

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  body {
    @apply bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-gray-100;
  }
}

@layer components {
  .btn {
    @apply px-4 py-2 rounded-lg font-medium transition-all duration-200;
  }

  .btn-primary {
    @apply bg-primary-500 hover:bg-primary-600 text-white;
  }

  .btn-secondary {
    @apply bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600;
  }

  .input {
    @apply w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 focus:outline-none focus:ring-2 focus:ring-primary-500;
  }

  .card {
    @apply bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700;
  }
}
```

### Step 5.9: Create src/vite-env.d.ts

```typescript
/// <reference types="vite/client" />
```

### Step 5.10: Create src/types/index.ts

```typescript
export type LLMProvider = 'ollama' | 'openai';

export interface LLMConfig {
  provider: LLMProvider;
  base_url: string;
  api_key: string;
  model: string;
  proxy?: string;
}

export interface ComfyUIConfig {
  base_url: string;
}

export interface TavilyConfig {
  api_key: string;
}

export interface ImageAPIConfig {
  unsplash_access_key: string;
  pexels_api_key: string;
}

export interface Settings {
  llm: LLMConfig;
  comfyui: ComfyUIConfig;
  tavily: TavilyConfig;
  image_apis: ImageAPIConfig;
}

export interface TestConnectionResponse {
  success: boolean;
  message: string;
}

export type ProjectStatus = 'topic_selection' | 'writing' | 'reviewing' | 'formatting' | 'completed';

export interface TopicInfo {
  title: string;
  description: string;
  source?: string;
  score?: number;
}

export interface ResearchItem {
  id: string;
  title: string;
  url?: string;
  summary: string;
  content: string;
  confirmed: boolean;
}

export interface ImageItem {
  id: string;
  url: string;
  local_path?: string;
  source: string;
  prompt?: string;
  selected: boolean;
}

export interface ReviewScore {
  title_score: number;
  structure_score: number;
  logic_score: number;
  readability_score: number;
  overall_score: number;
  suggestions: string[];
}

export interface Project {
  id: string;
  title: string;
  status: ProjectStatus;
  topic: TopicInfo;
  content: string;
  outline: string;
  research: ResearchItem[];
  images: ImageItem[];
  review?: ReviewScore;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  title: string;
}

export interface ProjectUpdate {
  title?: string;
  status?: ProjectStatus;
  topic?: TopicInfo;
  content?: string;
  outline?: string;
  research?: ResearchItem[];
  images?: ImageItem[];
  review?: ReviewScore;
}
```

### Step 5.11: Create src/services/api.ts

```typescript
import axios from 'axios';
import type {
  Settings,
  TestConnectionResponse,
  Project,
  ProjectCreate,
  ProjectUpdate,
  LLMConfig,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health check
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

// Settings API
export const getSettings = async (): Promise<Settings> => {
  const response = await api.get('/settings');
  return response.data;
};

export const updateSettings = async (settings: Settings): Promise<Settings> => {
  const response = await api.put('/settings', settings);
  return response.data;
};

export const testLLMConnection = async (config: LLMConfig): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-llm', { config });
  return response.data;
};

export const testComfyUIConnection = async (): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-comfyui');
  return response.data;
};

export const testTavilyConnection = async (): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-tavily');
  return response.data;
};

// Projects API
export const listProjects = async (): Promise<Project[]> => {
  const response = await api.get('/projects');
  return response.data;
};

export const createProject = async (data: ProjectCreate): Promise<Project> => {
  const response = await api.post('/projects', data);
  return response.data;
};

export const getProject = async (id: string): Promise<Project> => {
  const response = await api.get(`/projects/${id}`);
  return response.data;
};

export const updateProject = async (id: string, data: ProjectUpdate): Promise<Project> => {
  const response = await api.put(`/projects/${id}`, data);
  return response.data;
};

export const deleteProject = async (id: string): Promise<void> => {
  await api.delete(`/projects/${id}`);
};

export default api;
```

### Step 5.12: Create src/App.tsx

```typescript
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Settings, LayoutDashboard, FileText } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import SettingsPage from './pages/Settings';
import ProjectEditor from './pages/ProjectEditor';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex">
        {/* Sidebar */}
        <aside className="w-64 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700">
          <div className="p-6">
            <h1 className="text-xl font-bold text-primary-600 dark:text-primary-400">
              Article-AI
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              微信公众号自动化写稿平台
            </p>
          </div>

          <nav className="px-4 space-y-2">
            <SidebarLink to="/" icon={<LayoutDashboard size={20} />} label="项目列表" />
            <SidebarLink to="/settings" icon={<Settings size={20} />} label="设置" />
          </nav>
        </aside>

        {/* Main content */}
        <main className="flex-1 overflow-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/projects/:id" element={<ProjectEditor />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

function SidebarLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <a
      href={to}
      className="flex items-center gap-3 px-4 py-3 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
    >
      {icon}
      <span className="font-medium">{label}</span>
    </a>
  );
}

export default App;
```

### Step 5.13: Create src/main.tsx

```typescript
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

### Step 5.14: Create src/pages/Dashboard.tsx

```typescript
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Plus, FileText, Calendar, Trash2 } from 'lucide-react';
import { listProjects, createProject, deleteProject } from '../services/api';
import type { Project } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

const statusColors: Record<string, string> = {
  topic_selection: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
  writing: 'bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300',
  reviewing: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300',
  formatting: 'bg-pink-100 text-pink-700 dark:bg-pink-900 dark:text-pink-300',
  completed: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
};

export default function Dashboard() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [showNewProject, setShowNewProject] = useState(false);
  const [newProjectTitle, setNewProjectTitle] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await listProjects();
      setProjects(data);
    } catch (error) {
      console.error('Failed to load projects:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectTitle.trim()) return;

    try {
      const project = await createProject({ title: newProjectTitle });
      setProjects([project, ...projects]);
      setNewProjectTitle('');
      setShowNewProject(false);
    } catch (error) {
      console.error('Failed to create project:', error);
    }
  };

  const handleDeleteProject = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm('确定要删除这个项目吗？')) return;

    try {
      await deleteProject(id);
      setProjects(projects.filter(p => p.id !== id));
    } catch (error) {
      console.error('Failed to delete project:', error);
    }
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('zh-CN');
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold">项目列表</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            管理你的公众号文章项目
          </p>
        </div>
        <button
          onClick={() => setShowNewProject(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus size={20} />
          新建项目
        </button>
      </div>

      {showNewProject && (
        <div className="card p-6 mb-8">
          <h3 className="text-lg font-semibold mb-4">新建项目</h3>
          <form onSubmit={handleCreateProject} className="flex gap-4">
            <input
              type="text"
              value={newProjectTitle}
              onChange={(e) => setNewProjectTitle(e.target.value)}
              placeholder="输入项目名称..."
              className="input flex-1"
              autoFocus
            />
            <button type="submit" className="btn btn-primary">
              创建
            </button>
            <button
              type="button"
              onClick={() => setShowNewProject(false)}
              className="btn btn-secondary"
            >
              取消
            </button>
          </form>
        </div>
      )}

      {projects.length === 0 ? (
        <div className="card p-12 text-center">
          <FileText size={64} className="mx-auto text-gray-300 dark:text-gray-600 mb-4" />
          <h3 className="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
            还没有项目
          </h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            点击"新建项目"开始你的第一篇公众号文章
          </p>
          <button
            onClick={() => setShowNewProject(true)}
            className="btn btn-primary"
          >
            新建项目
          </button>
        </div>
      ) : (
        <div className="grid gap-4">
          {projects.map((project) => (
            <Link key={project.id} to={`/projects/${project.id}`}>
              <div className="card p-6 hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="text-lg font-semibold">{project.title}</h3>
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[project.status]}`}>
                        {statusLabels[project.status]}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400">
                      <span className="flex items-center gap-1">
                        <Calendar size={16} />
                        更新于 {formatDate(project.updated_at)}
                      </span>
                    </div>
                  </div>
                  <button
                    onClick={(e) => handleDeleteProject(e, project.id)}
                    className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
                  >
                    <Trash2 size={20} />
                  </button>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
```

### Step 5.15: Create src/pages/Settings.tsx

```typescript
import { useState, useEffect } from 'react';
import { getSettings, updateSettings, testLLMConnection, testComfyUIConnection, testTavilyConnection } from '../services/api';
import type { Settings, LLMProvider } from '../types';

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const data = await getSettings();
      setSettings(data);
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    try {
      await updateSettings(settings);
      alert('设置已保存');
    } catch (error) {
      console.error('Failed to save settings:', error);
      alert('保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleTestLLM = async () => {
    if (!settings) return;
    setTesting('llm');
    setTestResult(null);
    try {
      const result = await testLLMConnection(settings.llm);
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  const handleTestComfyUI = async () => {
    setTesting('comfyui');
    setTestResult(null);
    try {
      const result = await testComfyUIConnection();
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  const handleTestTavily = async () => {
    setTesting('tavily');
    setTestResult(null);
    try {
      const result = await testTavilyConnection();
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  if (!settings) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold">设置</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            配置 AI 服务和 API
          </p>
        </div>
        <button onClick={handleSave} disabled={saving} className="btn btn-primary">
          {saving ? '保存中...' : '保存设置'}
        </button>
      </div>

      {testResult && (
        <div className={`card p-4 mb-6 ${testResult.success ? 'border-green-500' : 'border-red-500'}`}>
          <p className={testResult.success ? 'text-green-600' : 'text-red-600'}>
            {testResult.message}
          </p>
        </div>
      )}

      <div className="space-y-8">
        {/* LLM Settings */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold mb-4">LLM 设置</h2>
          <div className="grid gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">Provider</label>
              <select
                value={settings.llm.provider}
                onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, provider: e.target.value as LLMProvider } })}
                className="input"
              >
                <option value="ollama">Ollama</option>
                <option value="openai">OpenAI / 兼容 API</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Base URL</label>
              <input
                type="text"
                value={settings.llm.base_url}
                onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, base_url: e.target.value } })}
                className="input"
                placeholder="http://localhost:11434"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">API Key</label>
              <input
                type="password"
                value={settings.llm.api_key}
                onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, api_key: e.target.value } })}
                className="input"
                placeholder={settings.llm.provider === 'ollama' ? '可选' : 'sk-...'}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Model</label>
              <input
                type="text"
                value={settings.llm.model}
                onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, model: e.target.value } })}
                className="input"
                placeholder="qwen3.5:35b"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Proxy (可选)</label>
              <input
                type="text"
                value={settings.llm.proxy || ''}
                onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, proxy: e.target.value } })}
                className="input"
                placeholder="http://127.0.0.1:7897"
              />
            </div>
            <button
              onClick={handleTestLLM}
              disabled={testing === 'llm'}
              className="btn btn-secondary"
            >
              {testing === 'llm' ? '测试中...' : '测试连接'}
            </button>
          </div>
        </div>

        {/* ComfyUI Settings */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold mb-4">ComfyUI 设置</h2>
          <div className="grid gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">Base URL</label>
              <input
                type="text"
                value={settings.comfyui.base_url}
                onChange={(e) => setSettings({ ...settings, comfyui: { ...settings.comfyui, base_url: e.target.value } })}
                className="input"
                placeholder="http://localhost:8188"
              />
            </div>
            <button
              onClick={handleTestComfyUI}
              disabled={testing === 'comfyui'}
              className="btn btn-secondary"
            >
              {testing === 'comfyui' ? '测试中...' : '测试连接'}
            </button>
          </div>
        </div>

        {/* Tavily Settings */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold mb-4">Tavily 设置</h2>
          <div className="grid gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">API Key</label>
              <input
                type="password"
                value={settings.tavily.api_key}
                onChange={(e) => setSettings({ ...settings, tavily: { ...settings.tavily, api_key: e.target.value } })}
                className="input"
                placeholder="tvly-..."
              />
            </div>
            <button
              onClick={handleTestTavily}
              disabled={testing === 'tavily'}
              className="btn btn-secondary"
            >
              {testing === 'tavily' ? '测试中...' : '测试连接'}
            </button>
          </div>
        </div>

        {/* Image API Settings */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold mb-4">免费图库 API 设置</h2>
          <div className="grid gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">Unsplash Access Key</label>
              <input
                type="password"
                value={settings.image_apis.unsplash_access_key}
                onChange={(e) => setSettings({ ...settings, image_apis: { ...settings.image_apis, unsplash_access_key: e.target.value } })}
                className="input"
                placeholder=""
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Pexels API Key</label>
              <input
                type="password"
                value={settings.image_apis.pexels_api_key}
                onChange={(e) => setSettings({ ...settings, image_apis: { ...settings.image_apis, pexels_api_key: e.target.value } })}
                className="input"
                placeholder=""
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
```

### Step 5.16: Create src/pages/ProjectEditor.tsx (placeholder)

```typescript
import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { getProject, updateProject } from '../services/api';
import type { Project, ProjectUpdate } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

export default function ProjectEditor() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [editTitle, setEditTitle] = useState('');

  useEffect(() => {
    if (id) {
      loadProject(id);
    }
  }, [id]);

  const loadProject = async (projectId: string) => {
    try {
      const data = await getProject(projectId);
      setProject(data);
      setEditTitle(data.title);
    } catch (error) {
      console.error('Failed to load project:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    if (!project) return;
    setSaving(true);
    try {
      const update: ProjectUpdate = { title: editTitle };
      const updated = await updateProject(project.id, update);
      setProject(updated);
      alert('已保存');
    } catch (error) {
      console.error('Failed to save project:', error);
      alert('保存失败');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">项目不存在</div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <input
              type="text"
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              className="text-2xl font-bold bg-transparent border-none focus:outline-none focus:ring-0 p-0"
            />
            <span className="text-sm text-gray-500 dark:text-gray-400">
              {statusLabels[project.status]}
            </span>
          </div>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn btn-primary flex items-center gap-2"
        >
          <Save size={20} />
          {saving ? '保存中...' : '保存'}
        </button>
      </div>

      <div className="card p-12 text-center">
        <h3 className="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
          项目编辑页面
        </h3>
        <p className="text-gray-500 dark:text-gray-400">
          更多功能正在开发中...
        </p>
      </div>
    </div>
  );
}
```

### Step 5.17: Install dependencies and test

```bash
cd article-ai/frontend
npm install
npm run dev
# Should start on http://localhost:5174
```

---

## Task 6: Test Backend and Frontend

### Step 6.1: Setup backend virtual environment

```bash
cd article-ai/backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### Step 6.2: Start backend server

```bash
cd article-ai/backend
source venv/bin/activate
python main.py
# Should start on http://0.0.0.0:8001
```

### Step 6.3: Verify health endpoint

```bash
curl http://localhost:8001/api/health
# Expected: {"status":"ok","service":"article-ai"}
```

### Step 6.4: Start frontend in a new terminal

```bash
cd article-ai/frontend
npm install
npm run dev
# Should start on http://localhost:5174
```

### Step 6.5: Manual verification checklist

- [ ] Visit http://localhost:5174 - Dashboard loads
- [ ] Click "设置" - Settings page loads
- [ ] Click "新建项目" - Can create a project
- [ ] Click on a project - Project editor loads
- [ ] Go to Settings - Can save settings
- [ ] Test LLM connection (if Ollama is running)

---

## Phase 1 Summary

Upon completion of this phase, you will have:

- ✅ Complete backend project structure with FastAPI
- ✅ LLM client (reused from novelcomic) supporting Ollama/OpenAI
- ✅ Settings API with connection testing
- ✅ Projects API with full CRUD
- ✅ React frontend with TypeScript and Tailwind CSS
- ✅ Dashboard page with project list
- ✅ Settings page with service configuration
- ✅ Project editor placeholder page
- ✅ Both services running on correct ports (8001/5174)

The foundation will be ready for implementing the feature modules in subsequent phases.
