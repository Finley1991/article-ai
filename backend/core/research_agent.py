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
        print(f"DEBUG: summarize() called with {len(search_results)} results")

        for i, result in enumerate(search_results):
            print(f"DEBUG: Result {i} type: {type(result)}")
            print(f"DEBUG: Result {i} dict: {result.model_dump() if hasattr(result, 'model_dump') else result}")
            print(f"DEBUG: Result {i} - title: '{result.title}', snippet: '{result.snippet}'")
            print(f"DEBUG: Result {i} - has snippet: {hasattr(result, 'snippet')}, has content: {hasattr(result, 'content')}")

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
        print(f"DEBUG: Generating summary for: {result.title}")
        print(f"DEBUG: Snippet length: {len(result.snippet)}")

        # Build prompt using prompt_manager
        variables = {
            "title": result.title,
            "snippet": result.snippet[:1000]
        }
        template_id = "default_research_summary"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""请为以下内容生成摘要：

标题：{result.title}
内容：{result.snippet[:1000]}

直接输出摘要，不要其他文字。"""

        messages = [
            Message(role="user", content=prompt)
        ]

        try:
            print(f"DEBUG: Calling LLM for summary...")
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.7
            )
            print(f"DEBUG: LLM response received: '{response}'")
            stripped = response.strip()
            print(f"DEBUG: Stripped response: '{stripped}'")

            # If response is empty, use fallback
            if not stripped:
                print(f"DEBUG: Response is empty, using fallback")
                fallback = result.snippet[:100] + "..."
                return fallback

            return stripped
        except Exception as e:
            print(f"Error generating summary: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to first 100 chars of snippet
            fallback = result.snippet[:100] + "..."
            print(f"DEBUG: Using fallback: '{fallback}'")
            return fallback


# Singleton instance
_research_agent: Optional[ResearchAgent] = None


def get_research_agent() -> ResearchAgent:
    """Get the research agent singleton"""
    global _research_agent
    if _research_agent is None:
        _research_agent = ResearchAgent()
    return _research_agent
