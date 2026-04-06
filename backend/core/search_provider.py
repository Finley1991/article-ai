"""
Search Provider - Interface for search providers
Supports Tavily, and future providers (Bing, Google, etc.)
"""
from abc import ABC, abstractmethod
from typing import List
import aiohttp
import json

from models.schemas import SearchResult
from config import get_settings


class SearchProvider(ABC):
    """Interface for search providers"""

    @abstractmethod
    async def search(
        self,
        query: str,
        num_results: int = 10
    ) -> List[SearchResult]:
        """
        Search for content

        Args:
            query: Search query string
            num_results: Number of results to return

        Returns:
            List of search results
        """
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        """Get the name of this search source"""
        pass


class TavilySearchProvider(SearchProvider):
    """Tavily search provider implementation"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.tavily.com"

    async def search(
        self,
        query: str,
        num_results: int = 10
    ) -> List[SearchResult]:
        """Search using Tavily API"""
        if not self.api_key:
            raise ValueError("Tavily API key is not configured")

        url = f"{self.base_url}/search"
        payload = {
            "api_key": self.api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": num_results,
            "include_answer": False,
            "include_raw_content": False,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"Tavily API error: {response.status} - {text}")

                data = await response.json()
                results = []

                for i, item in enumerate(data.get("results", [])):
                    result = SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=item.get("content", ""),
                        source="tavily",
                        score=item.get("score"),
                    )
                    results.append(result)

                return results

    def get_source_name(self) -> str:
        return "tavily"


# Singleton instance
_search_provider: SearchProvider = None


def get_search_provider() -> SearchProvider:
    """Get the default search provider"""
    global _search_provider
    if _search_provider is None:
        settings = get_settings()
        _search_provider = TavilySearchProvider(settings.tavily_api_key)
    return _search_provider
