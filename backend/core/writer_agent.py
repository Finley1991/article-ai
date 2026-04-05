"""
Writer Agent - AI-powered article writing
Uses LLM to generate outlines, articles, and optimize titles
"""
import json
from typing import Optional, List, Dict, Any, AsyncGenerator
import uuid

from models.schemas import (
    OutlineGenerateRequest,
    ArticleGenerateRequest,
    TitleOptimizeRequest,
    ResearchItem,
)
from core.llm_client import get_llm_client, Message
from core.prompt_manager import get_prompt_manager


class OutlineSection:
    def __init__(self, heading: str, content: str):
        self.heading = heading
        self.content = content


class ArticleOutline:
    def __init__(self, title: str, sections: List[OutlineSection]):
        self.title = title
        self.sections = sections

    def to_markdown(self) -> str:
        """Convert outline to Markdown format"""
        lines = [f"# {self.title}", ""]
        for i, section in enumerate(self.sections, 1):
            lines.append(f"## {i}. {section.heading}")
            lines.append(f"{section.content}")
            lines.append("")
        return "\n".join(lines)

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "ArticleOutline":
        """Parse outline from JSON"""
        sections = [
            OutlineSection(
                heading=s.get("heading", ""),
                content=s.get("content", "")
            )
            for s in data.get("sections", [])
        ]
        return cls(
            title=data.get("title", ""),
            sections=sections
        )


class WriterAgent:
    def __init__(self):
        self.llm_client = get_llm_client()
        self.prompt_manager = get_prompt_manager()

    def _format_research_context(self, research_items: List[ResearchItem]) -> str:
        """Format confirmed research items into context string"""
        confirmed = [r for r in research_items if r.confirmed]
        if not confirmed:
            return "无参考资料"

        parts = ["参考资料："]
        for i, item in enumerate(confirmed, 1):
            parts.append(f"\n{i}. {item.title}")
            if item.summary:
                parts.append(f"   摘要：{item.summary}")
            if item.url:
                parts.append(f"   链接：{item.url}")

        return "\n".join(parts)

    def _get_style_description(self, style: Optional[str]) -> str:
        """Get style description"""
        style_map = {
            "deep_analysis": "深度分析、有洞察力、逻辑严密",
            "light_entertainment": "轻松娱乐、幽默风趣、接地气",
            "tutorial": "干货教程、条理清晰、实用易懂",
            "news": "新闻资讯、客观准确、及时快速",
            "story": "故事化叙述、情节生动、引人入胜",
        }
        return style_map.get(style, "平衡深度和可读性，适合微信公众号读者")

    async def generate_outline(
        self,
        request: OutlineGenerateRequest,
        research_items: Optional[List[ResearchItem]] = None
    ) -> ArticleOutline:
        """
        Generate article outline using LLM

        Args:
            request: Outline generation request
            research_items: Optional research items for context

        Returns:
            Article outline
        """
        # Build variables
        style_desc = self._get_style_description(request.style)
        research_context = self._format_research_context(research_items or [])

        variables = {
            "topic": request.topic,
            "style": style_desc,
            "research_context": research_context,
        }

        # Get template
        template_id = request.template_id or "default_outline"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""请为以下主题生成一个微信公众号文章大纲：

主题：{request.topic}

风格：{style_desc}

请以JSON格式返回。"""

        # Call LLM
        messages = [
            Message(role="system", content="你是一个专业的公众号文章策划师。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Generating outline for topic: {request.topic}")
        print(f"DEBUG: Prompt length: {len(prompt)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=1500
            )

            print(f"DEBUG: Got outline response (length: {len(response)})")
            print(f"DEBUG: First 300 chars: {response[:300]}")

            # Try to parse JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                print(f"DEBUG: Extracted JSON (length: {len(json_str)})")
                try:
                    data = json.loads(json_str)
                    outline = ArticleOutline.from_json(data)
                    print(f"DEBUG: Successfully parsed outline with {len(outline.sections)} sections")
                    return outline
                except json.JSONDecodeError as e:
                    print(f"DEBUG: JSON decode error: {e}")

        except Exception as e:
            print(f"Error generating outline: {e}")
            import traceback
            traceback.print_exc()

        print(f"DEBUG: Using fallback outline")
        # Fallback outline
        return ArticleOutline(
            title=request.topic,
            sections=[
                OutlineSection(heading="引言", content="引出主题，吸引读者注意"),
                OutlineSection(heading="主体段落1", content="展开论述第一个要点"),
                OutlineSection(heading="主体段落2", content="展开论述第二个要点"),
                OutlineSection(heading="主体段落3", content="展开论述第三个要点"),
                OutlineSection(heading="总结", content="总结全文，引导互动"),
            ]
        )

    async def generate_article(
        self,
        request: ArticleGenerateRequest,
        research_items: Optional[List[ResearchItem]] = None
    ) -> str:
        """
        Generate full article using LLM

        Args:
            request: Article generation request
            research_items: Optional research items for context

        Returns:
            Article content in Markdown
        """
        # Build variables
        style_desc = self._get_style_description(request.style)
        research_context = self._format_research_context(research_items or [])

        variables = {
            "outline": request.outline,
            "style": style_desc,
            "research_context": research_context,
        }

        # Get template
        template_id = request.template_id or "default_article"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""请根据以下大纲撰写一篇微信公众号文章：

大纲：
{request.outline}

风格：{style_desc}

请直接返回Markdown格式的文章内容。"""

        # Call LLM
        messages = [
            Message(role="system", content="你是一个专业的公众号文章写手。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Generating article with outline (first 200 chars): {request.outline[:200]}...")
        print(f"DEBUG: Prompt length: {len(prompt)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=3000
            )
            result = response.strip()
            print(f"DEBUG: Got response, length: {len(result)}")
            if len(result) < 50:
                print(f"DEBUG: Response seems too short: {result}")
            return result

        except Exception as e:
            print(f"Error generating article: {e}")
            import traceback
            traceback.print_exc()
            # Try to extract a better title from outline
            first_line = ""
            if request.outline:
                lines = request.outline.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        first_line = line
                        break
                if not first_line and lines:
                    first_line = lines[0].strip().lstrip('#').strip()
            if not first_line:
                first_line = "文章"
            return f"# {first_line}\n\n文章生成失败，请重试。"

    async def generate_article_stream(
        self,
        request: ArticleGenerateRequest,
        research_items: Optional[List[ResearchItem]] = None
    ) -> AsyncGenerator[str, None]:
        """
        Generate full article using LLM with streaming output

        Args:
            request: Article generation request with outline
            research_items: Optional research items for context

        Yields:
            Chunks of article content in Markdown
        """
        # Build variables
        style_desc = self._get_style_description(request.style)
        research_context = self._format_research_context(research_items or [])

        variables = {
            "outline": request.outline,
            "style": style_desc,
            "research_context": research_context,
        }

        # Get template
        template_id = request.template_id or "default_article"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""请根据以下大纲撰写一篇微信公众号文章：

大纲：
{request.outline}

风格：{style_desc}

请直接返回Markdown格式的文章内容。"""

        # Call LLM with streaming
        messages = [
            Message(role="system", content="你是一个专业的公众号文章写手。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Generating article stream with outline (first 200 chars): {request.outline[:200]}...")

        try:
            async for chunk in self.llm_client.chat_stream(
                messages=messages,
                temperature=0.8,
                max_tokens=3000
            ):
                yield chunk

        except Exception as e:
            print(f"Error generating article stream: {e}")
            import traceback
            traceback.print_exc()
            yield "\n\n文章生成失败，请重试。"

    async def optimize_title(
        self,
        request: TitleOptimizeRequest
    ) -> List[str]:
        """
        Generate optimized title options

        Args:
            request: Title optimization request

        Returns:
            List of title options
        """
        variables = {
            "current_title": request.current_title,
            "content": request.content[:2000],  # Limit content length
            "num_options": str(request.num_options),
        }

        # Get template
        template_id = "default_title"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""请为以下文章生成{request.num_options}个吸引人的标题：

当前标题：{request.current_title}

文章内容：
{request.content[:2000]}

请以JSON格式返回标题列表。"""

        # Call LLM
        messages = [
            Message(role="system", content="你是一个专业的公众号标题策划师。"),
            Message(role="user", content=prompt)
        ]

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.9,
                max_tokens=1000
            )

            # Parse JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)
                titles = data.get("titles", [])
                if titles:
                    return titles

        except (json.JSONDecodeError, Exception) as e:
            print(f"Error parsing titles response: {e}")

        # Fallback titles
        return [
            f"{request.current_title}（精选版）",
            f"为什么{request.current_title}这么重要？",
            f"{request.current_title}：你需要知道的一切",
        ]


# Singleton instance
_writer_agent: Optional[WriterAgent] = None


def get_writer_agent() -> WriterAgent:
    """Get the writer agent singleton"""
    global _writer_agent
    if _writer_agent is None:
        _writer_agent = WriterAgent()
    return _writer_agent
