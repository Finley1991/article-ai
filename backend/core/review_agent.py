"""
Review Agent - AI-powered article review and polishing
Uses LLM to score articles and polish content
"""
import json
from typing import Optional, List, Dict, Any
from datetime import datetime

from models.schemas import (
    ReviewScore,
    ReviewDimension,
    DimensionScore,
    Project,
)
from core.llm_client import get_llm_client, Message
from core.prompt_manager import get_prompt_manager




class ReviewAgent:
    def __init__(self):
        self.llm_client = get_llm_client()
        self.prompt_manager = get_prompt_manager()

    async def score_article(self, project: Project) -> ReviewScore:
        """
        Score an article using AI

        Args:
            project: Project with article content

        Returns:
            ReviewScore with dimension scores and suggestions
        """
        title = project.title or project.topic.title or "文章"
        content = project.content or ""

        if not content:
            return ReviewScore(
                overall_score=1,
                dimension_scores=[
                    DimensionScore(
                        dimension=dim,
                        score=1,
                        comment="暂无内容"
                    )
                    for dim in list(ReviewDimension)
                ],
                suggestions=["请先撰写文章内容"],
                reviewed_at=datetime.now()
            )

        # Build prompt using prompt_manager
        variables = {
            "title": title,
            "content": content[:4000]
        }
        template_id = "default_review_score"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""你是一个专业的文章审稿人。请从 11 个维度对文章进行评分。

文章标题：{title}

文章内容：
{content[:4000]}

请以JSON格式返回评分结果。"""

        messages = [
            Message(role="system", content="你是一个专业的文章审稿人，评价客观公正。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Scoring article, content length: {len(content)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.7,
                max_tokens=8192
            )

            print(f"DEBUG: Got score response (length: {len(response)})")

            # Try to parse JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                print(f"DEBUG: Extracted JSON (length: {len(json_str)})")
                try:
                    data = json.loads(json_str)

                    # Parse dimension scores
                    dimension_scores = []
                    for ds_data in data.get("dimension_scores", []):
                        try:
                            dim = ReviewDimension(ds_data.get("dimension", "title"))
                            dimension_scores.append(DimensionScore(
                                dimension=dim,
                                score=max(1, min(5, ds_data.get("score", 3))),
                                comment=ds_data.get("comment", "")
                            ))
                        except ValueError:
                            # Skip invalid dimensions
                            continue

                    # Ensure all dimensions are present
                    existing_dims = {ds.dimension for ds in dimension_scores}
                    for dim in list(ReviewDimension):
                        if dim not in existing_dims:
                            dimension_scores.append(DimensionScore(
                                dimension=dim,
                                score=3,
                                comment="待评价"
                            ))

                    return ReviewScore(
                        overall_score=max(1, min(5, data.get("overall_score", 3))),
                        dimension_scores=dimension_scores,
                        suggestions=data.get("suggestions", []),
                        reviewed_at=datetime.now()
                    )

                except json.JSONDecodeError as e:
                    print(f"DEBUG: JSON decode error: {e}")

        except Exception as e:
            print(f"Error scoring article: {e}")
            import traceback
            traceback.print_exc()

        # Fallback score
        return ReviewScore(
            overall_score=3,
            dimension_scores=[
                DimensionScore(dimension=dim, score=3, comment="AI 评分失败")
                for dim in list(ReviewDimension)
            ],
            suggestions=["建议检查文章内容是否完整"],
            reviewed_at=datetime.now()
        )

    async def polish_article(self, project: Project) -> str:
        """
        Polish an article using AI

        Args:
            project: Project with article content

        Returns:
            Polished article content
        """
        title = project.title or project.topic.title or "文章"
        content = project.content or ""

        if not content:
            return content

        # Build prompt using prompt_manager
        variables = {
            "title": title,
            "content": content
        }
        template_id = "default_review_polish"
        template = self.prompt_manager.get_template(template_id)

        if template:
            prompt = self.prompt_manager.render_template(template_id, variables)
        else:
            # Fallback prompt
            prompt = f"""你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量。

文章标题：{title}

文章内容：
{content}

只返回润色后的文章内容。"""

        messages = [
            Message(role="system", content="你是一个专业的文章编辑，擅长润色提升文章质量。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Polishing article, content length: {len(content)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=8192
            )

            result = response.strip()
            print(f"DEBUG: Got polished content, length: {len(result)}")
            return result

        except Exception as e:
            print(f"Error polishing article: {e}")
            import traceback
            traceback.print_exc()
            return content


# Singleton instance
_review_agent: Optional[ReviewAgent] = None


def get_review_agent() -> ReviewAgent:
    """Get the review agent singleton"""
    global _review_agent
    if _review_agent is None:
        _review_agent = ReviewAgent()
    return _review_agent


def reset_review_agent() -> None:
    """Reset review agent singleton"""
    global _review_agent
    _review_agent = None
