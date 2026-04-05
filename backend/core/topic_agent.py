"""
Topic Agent - AI-powered topic generation
Uses LLM to generate compelling article topics based on trends and user input
"""
import json
from typing import List, Optional
import uuid

from models.schemas import (
    HotTrend,
    TopicCandidate,
    TopicGenerationRequest,
)
from core.llm_client import get_llm_client, Message


TOPIC_GENERATION_PROMPT = """你是一个专业的微信公众号选题专家。你的任务是根据提供的热点趋势和用户输入，生成吸引人的公众号文章选题。

## 输入信息
{input_context}

## 要求
1. 生成 {num_topics} 个选题
2. 每个选题需要包含：
   - 标题：吸引人的文章标题，20-30字左右
   - 简述：100字左右的选题描述
   - 角度：这个选题的独特视角或切入点
   - 吸引力评分：0-100分，评估这个选题的吸引力
   - 理由：为什么这个选题会吸引读者
   - 标签：3-5个相关标签

3. 选题风格：{style}
4. 结合热点趋势和用户输入，创造有独特视角的选题
5. 避免过于同质化的内容，追求差异化

请以JSON格式返回，格式如下：
{{
    "topics": [
        {{
            "title": "选题标题",
            "description": "选题描述",
            "angle": "独特角度",
            "appeal_score": 85,
            "reason": "选题理由",
            "tags": ["标签1", "标签2", "标签3"]
        }}
    ]
}}
"""


class TopicAgent:
    def __init__(self):
        self.llm_client = get_llm_client()

    def _build_context(
        self,
        user_input: str,
        trends: Optional[List[HotTrend]] = None
    ) -> str:
        """Build the context string for the LLM"""
        parts = []

        if user_input:
            parts.append(f"## 用户输入方向\n{user_input}\n")

        if trends:
            parts.append("## 热点趋势\n")
            for i, trend in enumerate(trends[:10], 1):
                parts.append(f"{i}. {trend.title}")
                if trend.description:
                    parts.append(f"   {trend.description}")
                if trend.source:
                    parts.append(f"   来源: {trend.source}")
                parts.append("")

        return "\n".join(parts)

    def _parse_llm_response(self, response: str) -> List[TopicCandidate]:
        """Parse the LLM response into TopicCandidate objects"""
        try:
            # Try to find JSON in the response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)

                topics = []
                for topic_data in data.get("topics", []):
                    topic = TopicCandidate(
                        id=str(uuid.uuid4()),
                        title=topic_data.get("title", ""),
                        description=topic_data.get("description", ""),
                        angle=topic_data.get("angle", ""),
                        appeal_score=float(topic_data.get("appeal_score", 0)),
                        reason=topic_data.get("reason", ""),
                        tags=topic_data.get("tags", [])
                    )
                    topics.append(topic)

                return topics
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"Error parsing LLM response: {e}")
            print(f"Response was: {response}")

        # Fallback: return empty list
        return []

    async def generate_topics(
        self,
        request: TopicGenerationRequest,
        trends: Optional[List[HotTrend]] = None
    ) -> List[TopicCandidate]:
        """
        Generate article topics using LLM

        Args:
            request: Topic generation request
            trends: Optional pre-fetched hot trends

        Returns:
            List of topic candidates
        """
        # Build context
        context = self._build_context(request.user_input, trends)

        # Determine style
        style_map = {
            "deep_analysis": "深度分析、有洞察力",
            "light_entertainment": "轻松娱乐、有趣好玩",
            "tutorial": "干货教程、实用指南",
            "news": "新闻资讯、及时准确",
            "story": "故事化叙述、引人入胜",
        }
        style = style_map.get(request.style, "平衡深度和可读性，适合微信公众号读者")

        # Build prompt
        prompt = TOPIC_GENERATION_PROMPT.format(
            input_context=context,
            num_topics=request.num_topics,
            style=style
        )

        # Call LLM
        messages = [
            Message(role="system", content="你是一个专业的微信公众号选题专家。"),
            Message(role="user", content=prompt)
        ]

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=2000
            )

            # Parse response
            topics = self._parse_llm_response(response)

            # If parsing failed or no topics, return fallback topics
            if not topics:
                topics = [
                    TopicCandidate(
                        id=str(uuid.uuid4()),
                        title="AI解析：当前热点话题深度分析",
                        description="结合最新热点，从多个角度进行深度分析，为读者提供有价值的洞察。",
                        angle="多维度深度解析",
                        appeal_score=75.0,
                        reason="热点话题天然具有吸引力，深度分析能满足读者的求知欲",
                        tags=["热点", "深度分析", "AI"]
                    )
                ] * request.num_topics

            return topics

        except Exception as e:
            print(f"Error generating topics: {e}")
            # Return fallback topics
            return [
                TopicCandidate(
                    id=str(uuid.uuid4()),
                    title=f"选题生成失败 - 备用选题 {i+1}",
                    description="由于系统问题，选题生成失败。请稍后重试或手动输入选题。",
                    angle="备用",
                    appeal_score=50.0,
                    reason="备用选题",
                    tags=["备用"]
                )
                for i in range(request.num_topics)
            ]


# Singleton instance
_topic_agent: Optional[TopicAgent] = None


def get_topic_agent() -> TopicAgent:
    """Get the topic agent singleton"""
    global _topic_agent
    if _topic_agent is None:
        _topic_agent = TopicAgent()
    return _topic_agent
