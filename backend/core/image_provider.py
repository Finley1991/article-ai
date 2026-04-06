"""
Image Provider - Unified interface for image sources
Supports: Tavily, Unsplash, Pexels, and local storage
"""
import aiohttp
import uuid
from pathlib import Path
from typing import List, Optional
import logging

from config import get_settings, get_runtime_config
from models.schemas import ImageSearchResult, ImageSource, ImageItem

logger = logging.getLogger(__name__)


class ImageProvider:
    def __init__(self):
        settings = get_settings()
        runtime_config = get_runtime_config()

        # Merge runtime config
        self.tavily_api_key = runtime_config.get("tavily", {}).get("api_key", settings.tavily_api_key)
        self.unsplash_access_key = runtime_config.get("image_apis", {}).get("unsplash_access_key", settings.unsplash_access_key)
        self.pexels_api_key = runtime_config.get("image_apis", {}).get("pexels_api_key", settings.pexels_api_key)

        self.images_dir = settings.data_dir / "images"
        self.images_dir.mkdir(parents=True, exist_ok=True)

    async def search_tavily(
        self, query: str, num_results: int = 20
    ) -> List[ImageSearchResult]:
        """Search images using Tavily API"""
        if not self.tavily_api_key:
            raise Exception("Tavily API key not configured")

        url = "https://api.tavily.com/search"
        payload = {
            "api_key": self.tavily_api_key,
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
        if not self.unsplash_access_key:
            raise Exception("Unsplash access key not configured")

        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": query,
            "per_page": min(num_results, 30),
            "client_id": self.unsplash_access_key,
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
        if not self.pexels_api_key:
            raise Exception("Pexels API key not configured")

        url = "https://api.pexels.com/v1/search"
        params = {
            "query": query,
            "per_page": min(num_results, 80),
        }
        headers = {
            "Authorization": self.pexels_api_key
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
