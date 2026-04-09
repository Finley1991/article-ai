# Phase 5: 图片模块实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为文章写作平台添加完整的图片管理功能，支持 Tavily/Unsplash/Pexels 图片搜索和 ComfyUI AI 图片生成

**Architecture:** 采用集成式图片面板设计，后端提供统一的图片 API，前端通过 ImagePanel 组件与编辑器集成

**Tech Stack:** FastAPI, React + TypeScript, Tailwind CSS, aiohttp, ComfyUI

---

## 文件结构映射

| 文件 | 职责 | 操作 |
|------|------|------|
| `backend/models/schemas.py` | 数据模型 | 修改 - 添加图片相关类型 |
| `backend/core/comfyui.py` | ComfyUI 客户端 | 创建 - 从 novelcomic 复制 |
| `backend/core/image_provider.py` | 图片源统一封装 | 创建 |
| `backend/api/images.py` | 图片 API 端点 | 创建 |
| `backend/main.py` | 注册路由 | 修改 - 添加 images 路由 |
| `frontend/src/types/index.ts` | 前端类型 | 修改 - 添加图片相关类型 |
| `frontend/src/services/api.ts` | API 服务 | 修改 - 添加图片 API |
| `frontend/src/components/ImagePanel.tsx` | 图片面板组件 | 创建 |
| `frontend/src/pages/ArticleEditor.tsx` | 编辑器集成 | 修改 - 添加图片按钮 |

---

## 任务清单

### Task 1: 扩展后端数据模型

**Files:**
- Modify: `backend/models/schemas.py`

**Context:** 现有 ImageItem 模型已足够，需要添加 ImageSource 枚举和 ImageSearchResult 等 API 模型

- [ ] **Step 1: 添加 ImageSource 枚举**

在 `backend/models/schemas.py` 中 `ImageItem` 类之前添加:

```python
class ImageSource(str, Enum):
    """图片来源枚举"""
    TAVILY = "tavily"
    UNSPLASH = "unsplash"
    PEXELS = "pexels"
    COMFYUI = "comfyui"


class ImageSearchResult(BaseModel):
    """图片搜索结果（临时结果，未保存到项目）"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str
    thumbnail_url: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    source: ImageSource
    title: Optional[str] = None
    author: Optional[str] = None
    attribution: Optional[str] = None  # Unsplash/Pexels 署名
```

- [ ] **Step 2: 添加 API 请求/响应模型**

在文件末尾添加:

```python
# ============== Image Schemas ==============

class ImageSearchRequest(BaseModel):
    """图片搜索请求"""
    project_id: str
    query: str
    source: ImageSource = ImageSource.TAVILY
    num_results: int = 20


class ImageGenerateRequest(BaseModel):
    """图片生成请求"""
    project_id: str
    prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    steps: int = 30
    cfg: float = 7.0
    sampler_name: Optional[str] = None
    seed: int = 0


class SelectImagesRequest(BaseModel):
    """选择/保存图片请求"""
    project_id: str
    images: List[ImageItem]
    mark_as_selected: bool = True  # true=设为精选, false=仅保存


class ImageSearchResponse(BaseModel):
    """图片搜索响应"""
    success: bool
    results: List[ImageSearchResult]


class ImageGenerateResponse(BaseModel):
    """图片生成响应"""
    success: bool
    image: Optional[ImageItem] = None


class ImagesResponse(BaseModel):
    """获取项目图片响应"""
    success: bool
    images: List[ImageItem]
```

- [ ] **Step 3: 验证导入**

确保文件顶部有必要的导入:
```python
from enum import Enum  # 应该已存在
```

- [ ] **Step 4: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
git add models/schemas.py
git commit -m "feat: add image module data models"
```

---

### Task 2: 添加 ComfyUI 客户端

**Files:**
- Create: `backend/core/comfyui.py`
- Reference: `/Users/wyf-mac/Documents/code/claudecode/novelcomic/backend/core/comfyui.py`

**Context:** 从 novelcomic 复制并简化 ComfyUI 客户端，移除 workflow 管理逻辑

- [ ] **Step 1: 复制并简化 comfyui.py**

创建 `backend/core/comfyui.py`:

```python
"""
ComfyUI Client - AI Image Generation
Copied from novelcomic project and simplified for article-ai
"""
import aiohttp
from aiohttp import ClientTimeout
import asyncio
from typing import Optional, Dict, Any
from copy import deepcopy
import uuid
import logging
from pathlib import Path

from config import get_settings

logger = logging.getLogger(__name__)


# Default workflow (simple SDXL workflow)
DEFAULT_WORKFLOW = {
    "3": {
        "inputs": {
            "seed": 0,
            "steps": 30,
            "cfg": 7.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "denoise": 1.0,
            "model": ["4", 0],
            "positive": ["6", 0],
            "negative": ["7", 0],
            "latent_image": ["5", 0]
        },
        "class_type": "KSampler"
    },
    "4": {
        "inputs": {
            "ckpt_name": "sd_xl_base_1.0.safetensors"
        },
        "class_type": "CheckpointLoaderSimple"
    },
    "5": {
        "inputs": {
            "width": 1024,
            "height": 1024,
            "batch_size": 1
        },
        "class_type": "EmptyLatentImage"
    },
    "6": {
        "inputs": {
            "text": "",
            "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
    },
    "7": {
        "inputs": {
            "text": "bad anatomy, bad hands",
            "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
    },
    "8": {
        "inputs": {
            "samples": ["3", 0],
            "vae": ["4", 2]
        },
        "class_type": "VAEDecode"
    },
    "9": {
        "inputs": {
            "filename_prefix": "ComfyUI",
            "images": ["8", 0]
        },
        "class_type": "SaveImage"
    }
}

# Node mappings for default workflow
DEFAULT_MAPPINGS = {
    "positivePromptNodeId": "6",
    "positivePromptField": "text",
    "negativePromptNodeId": "7",
    "negativePromptField": "text",
    "widthNodeId": "5",
    "widthField": "width",
    "heightNodeId": "5",
    "heightField": "height",
    "batchNodeId": "5",
    "batchSizeField": "batch_size",
    "samplerNodeId": "3",
    "seedField": "seed",
    "stepsField": "steps",
    "cfgField": "cfg",
    "samplerField": "sampler_name"
}


class ComfyUIClient:
    def __init__(self, api_url: Optional[str] = None):
        settings = get_settings()
        self.api_url = api_url or settings.comfyui_base_url
        self.client_id = str(uuid.uuid4())

    async def check_connection(self) -> bool:
        """Test if ComfyUI is accessible"""
        try:
            url = f"{self.api_url}/system_stats"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"ComfyUI connection check failed: {e}")
            return False

    async def _queue_prompt(self, workflow: Dict[str, Any]) -> str:
        """Queue a prompt and return prompt_id"""
        url = f"{self.api_url}/prompt"
        payload = {
            "prompt": workflow,
            "client_id": self.client_id
        }
        timeout = ClientTimeout(total=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise Exception(f"ComfyUI API error: {resp.status} - {text}")
                data = await resp.json()
                return data.get("prompt_id")

    async def _get_history(self, prompt_id: str) -> Optional[Dict[str, Any]]:
        """Get history for a prompt_id"""
        url = f"{self.api_url}/history/{prompt_id}"
        timeout = ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get(prompt_id)
                return None

    async def _get_image(self, filename: str, subfolder: str = "", type: str = "output") -> Optional[bytes]:
        """Download generated image"""
        url = f"{self.api_url}/view"
        params = {"filename": filename, "subfolder": subfolder, "type": type}
        timeout = ClientTimeout(total=300, connect=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    return await resp.read()
                logger.error(f"Failed to get image {filename}: status {resp.status}")
                return None

    def _apply_workflow_params(
        self,
        workflow: Dict[str, Any],
        mappings: Dict[str, str],
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        steps: int = 30,
        cfg: float = 7.0,
        sampler_name: Optional[str] = None,
        seed: int = 0,
    ) -> Dict[str, Any]:
        """Apply parameters to workflow"""
        workflow_copy = deepcopy(workflow)

        if mappings.get("positivePromptNodeId"):
            node = workflow_copy.get(mappings["positivePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["positivePromptField"]] = prompt

        if mappings.get("negativePromptNodeId"):
            node = workflow_copy.get(mappings["negativePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["negativePromptField"]] = negative_prompt or "bad anatomy, bad hands"

        if mappings.get("widthNodeId"):
            node = workflow_copy.get(mappings["widthNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["widthField"]] = width

        if mappings.get("heightNodeId"):
            node = workflow_copy.get(mappings["heightNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["heightField"]] = height

        if mappings.get("samplerNodeId"):
            node = workflow_copy.get(mappings["samplerNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["seedField"]] = seed
                node["inputs"][mappings["stepsField"]] = steps
                node["inputs"][mappings["cfgField"]] = cfg
                if sampler_name:
                    node["inputs"][mappings["samplerField"]] = sampler_name

        return workflow_copy

    async def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        steps: int = 30,
        cfg: float = 7.0,
        sampler_name: Optional[str] = None,
        seed: int = 0,
    ) -> Optional[bytes]:
        """Generate an image and return the bytes"""
        workflow_json = self._apply_workflow_params(
            workflow=DEFAULT_WORKFLOW,
            mappings=DEFAULT_MAPPINGS,
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            cfg=cfg,
            sampler_name=sampler_name,
            seed=seed,
        )

        logger.info(f"Generating image with seed: {seed}")
        prompt_id = await self._queue_prompt(workflow_json)
        logger.info(f"Queued ComfyUI prompt: {prompt_id}")

        max_wait = 300  # 5 minutes
        poll_interval = 2.0
        waited = 0.0

        while waited < max_wait:
            history = await self._get_history(prompt_id)
            if history and "outputs" in history:
                outputs = history["outputs"]
                for node_id, node_output in outputs.items():
                    if "images" in node_output and node_output["images"]:
                        img_info = node_output["images"][0]
                        logger.info(f"Downloading image: {img_info['filename']}")
                        img_data = await self._get_image(
                            img_info["filename"],
                            img_info.get("subfolder", ""),
                            img_info.get("type", "output")
                        )
                        if img_data:
                            logger.info(f"Successfully got image data: {len(img_data)} bytes")
                            return img_data
                        else:
                            logger.error(f"Failed to get image data for {img_info}")

            await asyncio.sleep(poll_interval)
            waited += poll_interval

        raise Exception("Timeout waiting for ComfyUI generation")


# Singleton instance
_comfyui_client: Optional[ComfyUIClient] = None


def get_comfyui_client() -> ComfyUIClient:
    """Get ComfyUI client singleton"""
    global _comfyui_client
    if _comfyui_client is None:
        _comfyui_client = ComfyUIClient()
    return _comfyui_client


def reset_comfyui_client() -> None:
    """Reset ComfyUI client singleton"""
    global _comfyui_client
    _comfyui_client = None
```

- [ ] **Step 2: 确保图片存储目录存在**

确认 config.py 中的 data_dir 设置，创建图片目录无需在这步（image_provider 会处理）

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
git add core/comfyui.py
git commit -m "feat: add ComfyUI client for image generation"
```

---

### Task 3: 创建 ImageProvider 图片源统一封装

**Files:**
- Create: `backend/core/image_provider.py`

**Context:** 统一封装 Tavily/Unsplash/Pexels 图片搜索和本地图片存储

- [ ] **Step 1: 创建 image_provider.py**

```python
"""
Image Provider - Unified interface for image sources
Supports: Tavily, Unsplash, Pexels, and local storage
"""
import aiohttp
import uuid
from pathlib import Path
from typing import List, Optional
import logging

from config import get_settings
from models.schemas import ImageSearchResult, ImageSource, ImageItem

logger = logging.getLogger(__name__)


class ImageProvider:
    def __init__(self):
        self.settings = get_settings()
        self.images_dir = self.settings.data_dir / "images"
        self.images_dir.mkdir(parents=True, exist_ok=True)

    async def search_tavily(
        self, query: str, num_results: int = 20
    ) -> List[ImageSearchResult]:
        """Search images using Tavily API"""
        if not self.settings.tavily_api_key:
            raise Exception("Tavily API key not configured")

        url = "https://api.tavily.com/search"
        payload = {
            "api_key": self.settings.tavily_api_key,
            "query": query,
            "search_depth": "basic",
            "include_images": True,
            "max_results": num_results,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=30) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        raise Exception(f"Tavily API error: {resp.status} - {text}")
                    data = await resp.json()

                    results = []
                    images = data.get("images", [])
                    for i, img_url in enumerate(images[:num_results]):
                        results.append(ImageSearchResult(
                            id=str(uuid.uuid4()),
                            url=img_url,
                            thumbnail_url=img_url,
                            source=ImageSource.TAVILY,
                            title=f"Tavily Image {i+1}"
                        ))
                    return results
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            raise

    async def search_unsplash(
        self, query: str, num_results: int = 20
    ) -> List[ImageSearchResult]:
        """Search images using Unsplash API"""
        if not self.settings.unsplash_access_key:
            raise Exception("Unsplash access key not configured")

        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": query,
            "per_page": min(num_results, 30),
            "client_id": self.settings.unsplash_access_key,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=30) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        raise Exception(f"Unsplash API error: {resp.status} - {text}")
                    data = await resp.json()

                    results = []
                    for item in data.get("results", []):
                        results.append(ImageSearchResult(
                            id=str(uuid.uuid4()),
                            url=item["urls"]["regular"],
                            thumbnail_url=item["urls"]["small"],
                            width=item["width"],
                            height=item["height"],
                            source=ImageSource.UNSPLASH,
                            title=item.get("alt_description") or "Unsplash Image",
                            author=item["user"]["name"],
                            attribution=f"Photo by {item['user']['name']} on Unsplash"
                        ))
                    return results
        except Exception as e:
            logger.error(f"Unsplash search failed: {e}")
            raise

    async def search_pexels(
        self, query: str, num_results: int = 20
    ) -> List[ImageSearchResult]:
        """Search images using Pexels API"""
        if not self.settings.pexels_api_key:
            raise Exception("Pexels API key not configured")

        url = "https://api.pexels.com/v1/search"
        params = {
            "query": query,
            "per_page": min(num_results, 80),
        }
        headers = {
            "Authorization": self.settings.pexels_api_key
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers, timeout=30) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        raise Exception(f"Pexels API error: {resp.status} - {text}")
                    data = await resp.json()

                    results = []
                    for item in data.get("photos", []):
                        src = item["src"]
                        results.append(ImageSearchResult(
                            id=str(uuid.uuid4()),
                            url=src["large2x"],
                            thumbnail_url=src["medium"],
                            width=item["width"],
                            height=item["height"],
                            source=ImageSource.PEXELS,
                            title=item.get("alt") or "Pexels Image",
                            author=item["photographer"],
                            attribution=f"Photo by {item['photographer']} from Pexels"
                        ))
                    return results
        except Exception as e:
            logger.error(f"Pexels search failed: {e}")
            raise

    async def search_all(
        self, query: str, num_results: int = 20
    ) -> List[ImageSearchResult]:
        """Search all available sources and combine results"""
        results = []
        sources_used = []

        # Try Tavily first
        try:
            tavily_results = await self.search_tavily(query, num_results // 2 + 1)
            results.extend(tavily_results)
            sources_used.append("Tavily")
        except Exception as e:
            logger.warning(f"Tavily search failed: {e}")

        # Try Unsplash
        try:
            unsplash_results = await self.search_unsplash(query, num_results // 3 + 1)
            results.extend(unsplash_results)
            sources_used.append("Unsplash")
        except Exception as e:
            logger.warning(f"Unsplash search failed: {e}")

        # Try Pexels if we need more
        if len(results) < num_results:
            try:
                pexels_results = await self.search_pexels(query, num_results - len(results))
                results.extend(pexels_results)
                sources_used.append("Pexels")
            except Exception as e:
                logger.warning(f"Pexels search failed: {e}")

        logger.info(f"Searched {sources_used}, got {len(results)} results")
        return results[:num_results]

    async def save_image_locally(
        self, image_url: str, project_id: str, image_id: Optional[str] = None
    ) -> tuple[str, str]:
        """
        Download image from URL and save locally
        
        Returns: (local_path, public_url)
        """
        if not image_id:
            image_id = str(uuid.uuid4())

        project_dir = self.images_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)

        # Determine file extension
        ext = "jpg"
        if image_url.lower().endswith(".png"):
            ext = "png"
        elif image_url.lower().endswith(".gif"):
            ext = "gif"
        elif image_url.lower().endswith(".webp"):
            ext = "webp"

        filename = f"{image_id}.{ext}"
        local_path = project_dir / filename

        # Download image
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url, timeout=60) as resp:
                    if resp.status != 200:
                        raise Exception(f"Failed to download image: {resp.status}")
                    image_data = await resp.read()

            # Save to file
            with open(local_path, "wb") as f:
                f.write(image_data)

            logger.info(f"Saved image to {local_path}")

            # Return paths
            public_url = f"/api/images/static/{project_id}/{filename}"
            return str(local_path), public_url

        except Exception as e:
            logger.error(f"Failed to save image locally: {e}")
            raise

    async def save_generated_image(
        self, image_data: bytes, project_id: str, prompt: str
    ) -> ImageItem:
        """Save generated ComfyUI image and create ImageItem"""
        image_id = str(uuid.uuid4())
        project_dir = self.images_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{image_id}.png"
        local_path = project_dir / filename

        with open(local_path, "wb") as f:
            f.write(image_data)

        public_url = f"/api/images/static/{project_id}/{filename}"

        return ImageItem(
            id=image_id,
            url=public_url,
            local_path=str(local_path),
            source=ImageSource.COMFYUI.value,
            prompt=prompt,
            selected=False
        )


# Singleton instance
_image_provider: Optional[ImageProvider] = None


def get_image_provider() -> ImageProvider:
    """Get image provider singleton"""
    global _image_provider
    if _image_provider is None:
        _image_provider = ImageProvider()
    return _image_provider


def reset_image_provider() -> None:
    """Reset image provider singleton"""
    global _image_provider
    _image_provider = None
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
git add core/image_provider.py
git commit -m "feat: add image provider for unified image source access"
```

---

### Task 4: 创建图片 API 端点

**Files:**
- Create: `backend/api/images.py`

**Context:** 创建完整的图片 API，包括搜索、生成、获取、选择、删除功能

- [ ] **Step 1: 创建 images.py**

```python
"""
Images API - Image management endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from models.schemas import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageGenerateRequest,
    ImageGenerateResponse,
    SelectImagesRequest,
    ImagesResponse,
    ImageItem,
    ImageSource,
)
from core.image_provider import get_image_provider, ImageProvider
from core.comfyui import get_comfyui_client, ComfyUIClient
from api.projects import _load_project, _save_project
from config import get_settings

router = APIRouter()

# Mount static files for images
settings = get_settings()
images_static = StaticFiles(directory=str(settings.data_dir / "images"))


# Dependencies
def get_image_provider_dep() -> ImageProvider:
    return get_image_provider()


def get_comfyui_client_dep() -> ComfyUIClient:
    return get_comfyui_client()


@router.post("/search", response_model=ImageSearchResponse)
async def search_images(
    request: ImageSearchRequest,
    provider: ImageProvider = Depends(get_image_provider_dep)
):
    """
    Search images from configured sources
    
    Args:
        request: Search request with query and source
        
    Returns:
        List of image search results
    """
    try:
        print(f"DEBUG: Searching images: query='{request.query}', source={request.source}")
        
        if request.source == ImageSource.TAVILY:
            results = await provider.search_tavily(request.query, request.num_results)
        elif request.source == ImageSource.UNSPLASH:
            results = await provider.search_unsplash(request.query, request.num_results)
        elif request.source == ImageSource.PEXELS:
            results = await provider.search_pexels(request.query, request.num_results)
        else:
            # "all" or any other value - search all
            results = await provider.search_all(request.query, request.num_results)
        
        print(f"DEBUG: Found {len(results)} images")
        return {
            "success": True,
            "results": results
        }
    except Exception as e:
        print(f"Error searching images: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/generate", response_model=ImageGenerateResponse)
async def generate_image(
    request: ImageGenerateRequest,
    comfyui: ComfyUIClient = Depends(get_comfyui_client_dep),
    provider: ImageProvider = Depends(get_image_provider_dep)
):
    """
    Generate image using ComfyUI
    
    Args:
        request: Generation request with prompt and parameters
        
    Returns:
        Generated image item
    """
    try:
        print(f"DEBUG: Generating image with prompt: {request.prompt[:50]}...")
        
        # Check ComfyUI connection first
        connected = await comfyui.check_connection()
        if not connected:
            raise Exception("ComfyUI not connected. Please check if ComfyUI is running.")
        
        # Generate image
        image_data = await comfyui.generate_image(
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            steps=request.steps,
            cfg=request.cfg,
            sampler_name=request.sampler_name,
            seed=request.seed,
        )
        
        if not image_data:
            raise Exception("Failed to generate image")
        
        # Save image locally
        image_item = await provider.save_generated_image(
            image_data=image_data,
            project_id=request.project_id,
            prompt=request.prompt
        )
        
        print(f"DEBUG: Generated image saved: {image_item.url}")
        return {
            "success": True,
            "image": image_item
        }
    except Exception as e:
        print(f"Error generating image: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@router.get("/{project_id}", response_model=ImagesResponse)
async def get_project_images(project_id: str):
    """
    Get all images for a project
    
    Args:
        project_id: Project ID
        
    Returns:
        List of images in the project
    """
    try:
        project = _load_project(project_id)
        return {
            "success": True,
            "images": project.images
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting images: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get images: {str(e)}")


@router.post("/select")
async def select_images(request: SelectImagesRequest):
    """
    Save images to project and optionally mark as selected
    
    Args:
        request: Select request with images
        
    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)
        
        # Add images to project, avoid duplicates
        existing_urls = {img.url for img in project.images if img.url}
        
        for img in request.images:
            if img.url and img.url in existing_urls:
                continue  # Skip duplicates
            img.selected = request.mark_as_selected
            project.images.append(img)
            if img.url:
                existing_urls.add(img.url)
        
        # Update project
        import datetime
        project.updated_at = datetime.datetime.now()
        _save_project(project)
        
        return {
            "success": True,
            "project": project
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error selecting images: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Select failed: {str(e)}")


@router.delete("/{project_id}/{image_id}")
async def delete_image(project_id: str, image_id: str):
    """
    Delete an image from a project
    
    Args:
        project_id: Project ID
        image_id: Image ID to delete
        
    Returns:
        Success status
    """
    try:
        project = _load_project(project_id)
        
        # Remove image
        new_images = [img for img in project.images if img.id != image_id]
        
        if len(new_images) == len(project.images):
            raise HTTPException(status_code=404, detail="Image not found")
        
        project.images = new_images
        
        # Update project
        import datetime
        project.updated_at = datetime.datetime.now()
        _save_project(project)
        
        return {
            "success": True
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting image: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
git add api/images.py
git commit -m "feat: add images API endpoints"
```

---

### Task 5: 注册图片路由并添加静态文件服务

**Files:**
- Modify: `backend/main.py`

**Context:** 注册 images 路由并挂载静态文件服务

- [ ] **Step 1: 修改 main.py**

修改 `backend/main.py`:

1. 在顶部导入列表中添加 `images`:

```python
from api import settings, projects, topics, writing, research, images
```

2. 在注册路由部分，取消注释并添加 images 路由:

```python
# Register routers
app.include_router(settings, prefix="/api/settings", tags=["settings"])
app.include_router(projects, prefix="/api/projects", tags=["projects"])
app.include_router(topics, prefix="/api/topics", tags=["topics"])
app.include_router(writing, prefix="/api/writing", tags=["writing"])
app.include_router(research, prefix="/api/research", tags=["research"])
app.include_router(images, prefix="/api/images", tags=["images"])
```

3. 在 CORSMiddleware 之后、注册路由之前，添加静态文件挂载:

```python
# Mount static files for images
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from config import get_settings

settings_obj = get_settings()
images_path = settings_obj.data_dir / "images"
images_path.mkdir(parents=True, exist_ok=True)
app.mount("/api/images/static", StaticFiles(directory=str(images_path)), name="images")
```

**完整修改后的 main.py:**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
import uvicorn

from config import get_settings, load_runtime_config
from api import settings, projects, topics, writing, research, images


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

# Mount static files for images
images_path = settings_obj.data_dir / "images"
images_path.mkdir(parents=True, exist_ok=True)
app.mount("/api/images/static", StaticFiles(directory=str(images_path)), name="images")

# Register routers
app.include_router(settings, prefix="/api/settings", tags=["settings"])
app.include_router(projects, prefix="/api/projects", tags=["projects"])
app.include_router(topics, prefix="/api/topics", tags=["topics"])
app.include_router(writing, prefix="/api/writing", tags=["writing"])
app.include_router(research, prefix="/api/research", tags=["research"])
app.include_router(images, prefix="/api/images", tags=["images"])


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

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
git add main.py
git commit -m "feat: register images router and static file service"
```

---

### Task 6: 扩展前端类型定义

**Files:**
- Modify: `frontend/src/types/index.ts`

**Context:** 添加图片模块相关的前端类型

- [ ] **Step 1: 修改 types/index.ts**

在 `Research Types` 之后添加:

```typescript
// ============== Image Types ==============

export type ImageSource = 'tavily' | 'unsplash' | 'pexels' | 'comfyui';

export interface ImageSearchResult {
  id: string;
  url: string;
  thumbnail_url?: string;
  width?: number;
  height?: number;
  source: ImageSource;
  title?: string;
  author?: string;
  attribution?: string;
}

export interface ImageSearchRequest {
  project_id: string;
  query: string;
  source?: ImageSource;
  num_results?: number;
}

export interface ImageGenerateRequest {
  project_id: string;
  prompt: string;
  negative_prompt?: string;
  width?: number;
  height?: number;
  steps?: number;
  cfg?: number;
  sampler_name?: string;
  seed?: number;
}

export interface SelectImagesRequest {
  project_id: string;
  images: ImageItem[];
  mark_as_selected?: boolean;
}

export interface ImageSearchResponse {
  success: boolean;
  results: ImageSearchResult[];
}

export interface ImageGenerateResponse {
  success: boolean;
  image?: ImageItem;
}

export interface ImagesResponse {
  success: boolean;
  images: ImageItem[];
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
git add src/types/index.ts
git commit -m "feat: add image module types"
```

---

### Task 7: 扩展前端 API 服务

**Files:**
- Modify: `frontend/src/services/api.ts`

**Context:** 添加图片模块的 API 调用方法

- [ ] **Step 1: 读取现有的 api.ts**

首先查看现有文件结构。

- [ ] **Step 2: 修改 api.ts 添加图片 API**

在文件末尾添加:

```typescript
// ============ Image API ============

export async function searchImages(request: ImageSearchRequest): Promise<ImageSearchResponse> {
  const response = await fetch(`${API_BASE}/images/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error('Search failed');
  return response.json();
}

export async function generateImage(request: ImageGenerateRequest): Promise<ImageGenerateResponse> {
  const response = await fetch(`${API_BASE}/images/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error('Generation failed');
  return response.json();
}

export async function getImages(projectId: string): Promise<ImagesResponse> {
  const response = await fetch(`${API_BASE}/images/${projectId}`);
  if (!response.ok) throw new Error('Failed to get images');
  return response.json();
}

export async function selectImages(request: SelectImagesRequest): Promise<{ success: boolean; project: Project }> {
  const response = await fetch(`${API_BASE}/images/select`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error('Failed to select images');
  return response.json();
}

export async function deleteImage(projectId: string, imageId: string): Promise<{ success: boolean }> {
  const response = await fetch(`${API_BASE}/images/${projectId}/${imageId}`, {
    method: 'DELETE',
  });
  if (!response.ok) throw new Error('Failed to delete image');
  return response.json();
}
```

同时确保在文件顶部导入新类型:

```typescript
import type {
  // ... 现有类型 ...
  ImageSource,
  ImageSearchResult,
  ImageSearchRequest,
  ImageGenerateRequest,
  SelectImagesRequest,
  ImageSearchResponse,
  ImageGenerateResponse,
  ImagesResponse,
} from '../types';
```

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
git add src/services/api.ts
git commit -m "feat: add image API services"
```

---

### Task 8: 创建 ImagePanel 组件

**Files:**
- Create: `frontend/src/components/ImagePanel.tsx`

**Context:** 创建集成式图片面板组件，包含搜索、生成、已选三个标签页

- [ ] **Step 1: 创建 ImagePanel.tsx**

```tsx
import { useState, useEffect } from 'react';
import { X, Image as ImageIcon, RefreshCw, Check, Plus, Trash2, Settings } from 'lucide-react';
import { searchImages, generateImage, getImages, selectImages, deleteImage } from '../services/api';
import type { ImageSearchResult, ImageItem, ImageSource } from '../types';

interface ImagePanelProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
  onInsert?: (imageUrl: string) => void;
  onUpdate?: (images: ImageItem[]) => void;
}

type TabType = 'search' | 'generate' | 'selected';

export default function ImagePanel({ projectId, isOpen, onClose, onInsert, onUpdate }: ImagePanelProps) {
  const [activeTab, setActiveTab] = useState<TabType>('search');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchSource, setSearchSource] = useState<ImageSource | 'all'>('all');
  const [searchResults, setSearchResults] = useState<ImageSearchResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [selectedForConfirm, setSelectedForConfirm] = useState<ImageItem[]>([]);
  const [projectImages, setProjectImages] = useState<ImageItem[]>([]);
  
  // Generation state
  const [prompt, setPrompt] = useState('');
  const [negativePrompt, setNegativePrompt] = useState('');
  const [width, setWidth] = useState(1024);
  const [height, setHeight] = useState(1024);
  const [steps, setSteps] = useState(30);
  const [cfg, setCfg] = useState(7.0);
  const [seed, setSeed] = useState(0);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    if (isOpen && projectId) {
      loadProjectImages();
    }
  }, [isOpen, projectId]);

  const loadProjectImages = async () => {
    try {
      const response = await getImages(projectId);
      setProjectImages(response.images);
    } catch (error) {
      console.error('Failed to load images:', error);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    
    setSearching(true);
    setSearchResults([]);
    
    try {
      const response = await searchImages({
        project_id: projectId,
        query: searchQuery.trim(),
        source: searchSource === 'all' ? 'tavily' : searchSource,
        num_results: 20,
      });
      
      let results = response.results;
      
      // If "all" selected, try other sources too (simplified)
      if (searchSource === 'all') {
        try {
          const unsplashResp = await searchImages({
            project_id: projectId,
            query: searchQuery.trim(),
            source: 'unsplash',
            num_results: 10,
          });
          results = [...results, ...unsplashResp.results];
        } catch (e) {
          // Ignore if Unsplash fails
        }
      }
      
      setSearchResults(results);
    } catch (error) {
      console.error('Search failed:', error);
      alert('搜索失败，请检查 API 配置');
    } finally {
      setSearching(false);
    }
  };

  const toggleSearchResult = (result: ImageSearchResult) => {
    const exists = selectedForConfirm.find(img => img.url === result.url);
    if (exists) {
      setSelectedForConfirm(prev => prev.filter(img => img.url !== result.url));
    } else {
      setSelectedForConfirm(prev => [...prev, {
        id: result.id,
        url: result.url,
        local_path: undefined,
        source: result.source,
        prompt: undefined,
        selected: false,
      }]);
    }
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    
    setGenerating(true);
    try {
      const response = await generateImage({
        project_id: projectId,
        prompt: prompt.trim(),
        negative_prompt: negativePrompt.trim(),
        width,
        height,
        steps,
        cfg,
        seed,
      });
      
      if (response.image) {
        setSelectedForConfirm(prev => [...prev, response.image!]);
        alert('图片生成成功！');
      }
    } catch (error) {
      console.error('Generation failed:', error);
      alert('生成失败，请检查 ComfyUI 连接');
    } finally {
      setGenerating(false);
    }
  };

  const handleInsertToEditor = (image: ImageItem) => {
    onInsert?.(image.url);
    onClose();
  };

  const handleAddToSelected = async () => {
    if (selectedForConfirm.length === 0) return;
    
    try {
      const response = await selectImages({
        project_id: projectId,
        images: selectedForConfirm,
        mark_as_selected: true,
      });
      
      setProjectImages(response.project.images);
      setSelectedForConfirm([]);
      setSearchResults([]);
      setSearchQuery('');
      setPrompt('');
      onUpdate?.(response.project.images);
      alert('图片已添加！');
    } catch (error) {
      console.error('Failed to save images:', error);
      alert('保存失败');
    }
  };

  const handleDeleteImage = async (imageId: string) => {
    if (!confirm('确定删除这张图片？')) return;
    
    try {
      await deleteImage(projectId, imageId);
      await loadProjectImages();
    } catch (error) {
      console.error('Delete failed:', error);
    }
  };

  const removeFromConfirm = (index: number) => {
    setSelectedForConfirm(prev => prev.filter((_, i) => i !== index));
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white dark:bg-gray-800 rounded-xl w-full max-w-4xl max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b dark:border-gray-700">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <ImageIcon size={20} />
            图片管理
          </h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded">
            <X size={20} />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b dark:border-gray-700 px-4">
          {[
            { id: 'search', label: '搜索图片' },
            { id: 'generate', label: '生成图片' },
            { id: 'selected', label: '已选图片' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as TabType)}
              className={`px-4 py-3 border-b-2 transition-colors ${
                activeTab === tab.id
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {tab.label}
              {tab.id === 'selected' && projectImages.length > 0 && (
                <span className="ml-2 text-xs bg-gray-200 dark:bg-gray-600 px-2 py-0.5 rounded-full">
                  {projectImages.length}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {activeTab === 'search' && (
            <div className="space-y-4">
              {/* Search Controls */}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="搜索图片..."
                  className="input flex-1"
                  onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                />
                <select
                  value={searchSource}
                  onChange={(e) => setSearchSource(e.target.value as ImageSource | 'all')}
                  className="input w-32"
                >
                  <option value="all">全部</option>
                  <option value="tavily">Tavily</option>
                  <option value="unsplash">Unsplash</option>
                  <option value="pexels">Pexels</option>
                </select>
                <button
                  onClick={handleSearch}
                  disabled={searching}
                  className="btn btn-primary flex items-center gap-2"
                >
                  {searching ? <RefreshCw size={18} className="animate-spin" /> : <ImageIcon size={18} />}
                  {searching ? '搜索中...' : '搜索'}
                </button>
              </div>

              {/* Results Grid */}
              {searchResults.length > 0 && (
                <div className="grid grid-cols-3 gap-3">
                  {searchResults.map((result) => {
                    const isSelected = selectedForConfirm.some(img => img.url === result.url);
                    return (
                      <div
                        key={result.id}
                        onClick={() => toggleSearchResult(result)}
                        className={`relative cursor-pointer rounded-lg overflow-hidden border-2 transition-all ${
                          isSelected ? 'border-primary-500' : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <img
                          src={result.thumbnail_url || result.url}
                          alt={result.title}
                          className="w-full aspect-square object-cover"
                        />
                        {isSelected && (
                          <div className="absolute inset-0 bg-primary-500/30 flex items-center justify-center">
                            <Check size={32} className="text-white" />
                          </div>
                        )}
                        <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white text-xs p-1 truncate">
                          {result.source}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {activeTab === 'generate' && (
            <div className="max-w-lg mx-auto space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Prompt</label>
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  className="input h-24 resize-none"
                  placeholder="描述你想生成的图片..."
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Negative Prompt</label>
                <textarea
                  value={negativePrompt}
                  onChange={(e) => setNegativePrompt(e.target.value)}
                  className="input h-20 resize-none"
                  placeholder="不想出现的内容..."
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Width</label>
                  <input
                    type="number"
                    value={width}
                    onChange={(e) => setWidth(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Height</label>
                  <input
                    type="number"
                    value={height}
                    onChange={(e) => setHeight(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Steps</label>
                  <input
                    type="number"
                    value={steps}
                    onChange={(e) => setSteps(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">CFG</label>
                  <input
                    type="number"
                    value={cfg}
                    onChange={(e) => setCfg(Number(e.target.value))}
                    step="0.5"
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Seed (0 = random)</label>
                  <input
                    type="number"
                    value={seed}
                    onChange={(e) => setSeed(Number(e.target.value))}
                    className="input"
                  />
                </div>
              </div>
              <button
                onClick={handleGenerate}
                disabled={generating || !prompt.trim()}
                className="btn btn-primary w-full flex items-center justify-center gap-2"
              >
                {generating ? (
                  <>
                    <RefreshCw size={18} className="animate-spin" />
                    生成中...
                  </>
                ) : (
                  <>
                    <Plus size={18} />
                    生成图片
                  </>
                )}
              </button>
            </div>
          )}

          {activeTab === 'selected' && (
            <div className="space-y-4">
              {projectImages.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <ImageIcon size={48} className="mx-auto mb-4 text-gray-300" />
                  <p>还没有选择图片</p>
                </div>
              ) : (
                <div className="grid grid-cols-3 gap-3">
                  {projectImages.map((image) => (
                    <div key={image.id} className="relative group">
                      <img
                        src={image.url}
                        alt={image.prompt || 'Project image'}
                        className="w-full aspect-square object-cover rounded-lg"
                      />
                      <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
                        {onInsert && (
                          <button
                            onClick={() => handleInsertToEditor(image)}
                            className="p-2 bg-white rounded-full text-black hover:bg-gray-100"
                            title="插入编辑器"
                          >
                            <Plus size={16} />
                          </button>
                        )}
                        <button
                          onClick={() => handleDeleteImage(image.id)}
                          className="p-2 bg-red-500 rounded-full text-white hover:bg-red-600"
                          title="删除"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                      <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white text-xs p-1 truncate">
                        {image.source}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer - Pending Selection */}
        {selectedForConfirm.length > 0 && (
          <div className="border-t dark:border-gray-700 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-medium">待确认 ({selectedForConfirm.length})</h3>
              <button
                onClick={() => setSelectedForConfirm([])}
                className="text-sm text-gray-500 hover:text-gray-700"
              >
                清空
              </button>
            </div>
            <div className="flex gap-2 overflow-x-auto pb-2">
              {selectedForConfirm.map((image, index) => (
                <div key={index} className="relative flex-shrink-0">
                  <img
                    src={image.url}
                    alt={`Pending ${index}`}
                    className="w-16 h-16 object-cover rounded"
                  />
                  <button
                    onClick={() => removeFromConfirm(index)}
                    className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white rounded-full text-xs"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
            <div className="flex gap-2 mt-3">
              {onInsert && (
                <button
                  onClick={() => {
                    selectedForConfirm.forEach(img => onInsert(img.url));
                    setSelectedForConfirm([]);
                    onClose();
                  }}
                  className="btn btn-secondary flex-1"
                >
                  插入编辑器
                </button>
              )}
              <button
                onClick={handleAddToSelected}
                className="btn btn-primary flex-1"
              >
                添加到精选
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
git add src/components/ImagePanel.tsx
git commit -m "feat: add ImagePanel component"
```

---

### Task 9: 在文章编辑器中集成图片面板

**Files:**
- Modify: `frontend/src/pages/ArticleEditor.tsx`

**Context:** 在编辑器工具栏添加图片按钮，集成 ImagePanel

- [ ] **Step 1: 读取现有 ArticleEditor.tsx**

先查看现有文件结构。

- [ ] **Step 2: 修改 ArticleEditor.tsx**

添加以下内容：

1. 导入 ImagePanel 和相关 API:
```tsx
import ImagePanel from '../components/ImagePanel';
import { getImages } from '../services/api';
import type { ImageItem } from '../types';
```

2. 添加状态:
```tsx
const [showImagePanel, setShowImagePanel] = useState(false);
const [projectImages, setProjectImages] = useState<ImageItem[]>([]);
```

3. 在 useEffect 中加载图片:
```tsx
useEffect(() => {
  if (projectId) {
    loadProjectImages();
  }
}, [projectId]);

const loadProjectImages = async () => {
  try {
    const response = await getImages(projectId);
    setProjectImages(response.images);
  } catch (error) {
    console.error('Failed to load images:', error);
  }
};
```

4. 添加插入图片函数:
```tsx
const handleInsertImage = (imageUrl: string) => {
  const markdown = `![图片](${imageUrl})\n\n`;
  // 插入到编辑器光标位置或追加到末尾
  const textarea = document.querySelector('textarea');
  if (textarea) {
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const newValue = content.substring(0, start) + markdown + content.substring(end);
    setContent(newValue);
    // 聚焦并设置光标位置
    setTimeout(() => {
      textarea.focus();
      textarea.setSelectionRange(start + markdown.length, start + markdown.length);
    }, 0);
  } else {
    setContent(content + markdown);
  }
};
```

5. 在工具栏添加图片按钮:
```tsx
<button
  onClick={() => setShowImagePanel(true)}
  className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
  title="插入图片"
>
  <ImageIcon size={18} />
</button>
```

6. 在组件末尾添加 ImagePanel:
```tsx
<ImagePanel
  projectId={projectId}
  isOpen={showImagePanel}
  onClose={() => setShowImagePanel(false)}
  onInsert={handleInsertImage}
  onUpdate={setProjectImages}
/>
```

确保从 lucide-react 导入 ImageIcon:
```tsx
import { Save, Image as ImageIcon, ... } from 'lucide-react';
```

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
git add src/pages/ArticleEditor.tsx
git commit -m "feat: integrate ImagePanel in ArticleEditor"
```

---

### Task 10: 端到端测试

**Files:** 无 - 手动测试

**Context:** 测试整个图片模块功能

- [ ] **Step 1: 启动后端**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
source venv/bin/activate
python main.py
```

确认后端启动在 http://0.0.0.0:8001

- [ ] **Step 2: 启动前端**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npm run dev
```

确认前端启动在 http://localhost:5174

- [ ] **Step 3: 测试图片搜索**

1. 在设置页面配置 Tavily API Key
2. 创建或打开一个项目
3. 进入文章编辑页面
4. 点击工具栏图片按钮
5. 输入关键词搜索
6. 验证搜索结果显示正常

- [ ] **Step 4: 测试图片生成**

1. 确保 ComfyUI 正在运行
2. 在图片面板切换到"生成图片"标签
3. 输入 prompt 并生成
4. 验证图片生成并显示

- [ ] **Step 5: 测试图片插入和保存**

1. 选择搜索或生成的图片
2. 点击"插入编辑器" - 验证 Markdown 插入
3. 点击"添加到精选" - 验证图片保存到项目

- [ ] **Step 6: Commit (如果有测试修复)**

仅在需要修复时提交:
```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add .
git commit -m "fix: image module bug fixes from testing"
```

---

## 自审查检查

### 1. Spec 覆盖检查

| Spec 需求 | 对应任务 | 状态 |
|-----------|---------|------|
| 数据模型扩展 | Task 1 | ✅ |
| ComfyUI 集成 | Task 2 | ✅ |
| 图片源统一封装 | Task 3 | ✅ |
| 图片 API 端点 | Task 4 | ✅ |
| 路由注册和静态文件 | Task 5 | ✅ |
| 前端类型 | Task 6 | ✅ |
| 前端 API 服务 | Task 7 | ✅ |
| ImagePanel 组件 | Task 8 | ✅ |
| 编辑器集成 | Task 9 | ✅ |
| 端到端测试 | Task 10 | ✅ |

### 2. Placeholder 扫描

无 TBD/TODO，所有步骤都有完整代码和命令。

### 3. 类型一致性检查

- 后端 `ImageSource` 枚举与前端 `ImageSource` 类型一致
- API 请求/响应模型前后端匹配
- 所有类型名称和字段名一致

---

## 执行选择

计划已完成并保存到 `docs/superpowers/plans/2026-04-06-image-module.md`。两个执行选项：

**1. Subagent-Driven (推荐)** - 我为每个任务分配一个新的子代理，在任务之间进行审查，快速迭代

**2. Inline Execution** - 在本会话中使用 executing-plans 执行任务，带检查点的批量执行

选择哪种方式？
