"""
Research Agent - Coordinates research workflow
Search, summarize, and confirm research materials
"""
from typing import List, Optional
import uuid

from models.schemas import (
    SearchResult,
    ResearchItem,
)
from core.search_provider import get_search_provider, SearchProvider
from core.llm_client import get_llm_client, Message
from core.prompt_manager import get_prompt_manager


SUMMARY_PROMPT = """你是一个专业的内容摘要专家。请为以下搜索结果生成一个简洁、准确的摘要。

标题：{title}
内容片段：{snippet}

请生成一个 50-100 字的摘要，概括这篇文章的核心要点。请直接返回摘要，不要包含其他内容。"""


class ResearchAgent:
    def __init__(self):
        self.llm_client = get_llm_client()
        self.search_provider = get_search_provider()
        self.prompt_manager = get_prompt_manager()

    async def search(
        self,
        query: str,
        num_results: int = 15
    ) -> List[SearchResult]:
        """Search using the configured provider"""
        print(f"DEBUG: ResearchAgent searching for: {query}")
        results = await self.search_provider.search(query, num_results)
        print(f"DEBUG: Found {len(results)} results")
        return results

    async def summarize(
        self,
        search_results: List[SearchResult]
    ) -> List[ResearchItem]:
        """Generate AI summaries for selected search results"""
        research_items = []

        for result in search_results:
            summary = await self._generate_summary(result)
            research_item = ResearchItem(
                id=str(uuid.uuid4()),
                title=result.title,
                url=result.url,
                summary=summary,
                content=result.raw_content or result.snippet,
                confirmed=False
            )
            research_items.append(research_item)

        return research_items

    async def _generate_summary(self, result: SearchResult) -> str:
        """Generate summary for a single search result"""
        prompt = SUMMARY_PROMPT.format(
            title=result.title,
            snippet=result.snippet[:1000]  # Limit snippet length
        )

        messages = [
            Message(role="system", content="你是一个专业的内容摘要专家。"),
            Message(role="user", content=prompt)
        ]

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.5,
                max_tokens=200
            )
            return response.strip()
        except Exception as e:
            print(f"Error generating summary: {e}")
            # Fallback to first 100 chars of snippet
            return result.snippet[:100] + "..."


# Singleton instance
_research_agent: Optional[ResearchAgent] = None


def get_research_agent() -> ResearchAgent:
    """Get the research agent singleton"""
    global _research_agent
    if _research_agent is None:
        _research_agent = ResearchAgent()
    return _research_agent
