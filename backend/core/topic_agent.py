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
        print(f"DEBUG: Parsing LLM response (length: {len(response)})")
        print(f"DEBUG: First 200 chars: {response[:200]}")

        try:
            # Try 1: Find first { and last }
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                print(f"DEBUG: Extracted JSON string (length: {len(json_str)})")

                try:
                    data = json.loads(json_str)

                    topics = []
                    topics_list = data.get("topics", [])
                    print(f"DEBUG: Found {len(topics_list)} topics in JSON")

                    for topic_data in topics_list:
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

                    if topics:
                        print(f"DEBUG: Successfully parsed {len(topics)} topics")
                        return topics
                except json.JSONDecodeError as e:
                    print(f"DEBUG: JSON decode error: {e}")
                    # Try to fix common JSON issues
                    json_str_fixed = self._fix_common_json_issues(json_str)
                    if json_str_fixed != json_str:
                        try:
                            data = json.loads(json_str_fixed)
                            topics_list = data.get("topics", [])
                            if topics_list:
                                topics = []
                                for topic_data in topics_list:
                                    topics.append(TopicCandidate(
                                        id=str(uuid.uuid4()),
                                        title=topic_data.get("title", ""),
                                        description=topic_data.get("description", ""),
                                        angle=topic_data.get("angle", ""),
                                        appeal_score=float(topic_data.get("appeal_score", 0)),
                                        reason=topic_data.get("reason", ""),
                                        tags=topic_data.get("tags", [])
                                    ))
                                if topics:
                                    print(f"DEBUG: Successfully parsed {len(topics)} topics after fixing JSON")
                                    return topics
                        except:
                            pass

        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            import traceback
            traceback.print_exc()

        print(f"DEBUG: Failed to parse LLM response, returning empty list")
        # Fallback: return empty list
        return []

    def _fix_common_json_issues(self, json_str: str) -> str:
        """Try to fix common JSON formatting issues"""
        # Remove trailing commas
        json_str = json_str.replace(',\n]', '\n]')
        json_str = json_str.replace(',\n}', '\n}')
        # Fix single quotes
        json_str = json_str.replace("'", '"')
        return json_str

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
                print(f"Warning: No topics parsed from LLM response. Using fallback topics.")
                print(f"LLM response was: {response[:500]}...")
                topics = self._get_fallback_topics(request.num_topics, request.user_input)

            return topics

        except Exception as e:
            print(f"Error generating topics: {e}")
            import traceback
            traceback.print_exc()
            # Return fallback topics
            return self._get_fallback_topics(request.num_topics, request.user_input)

    def _get_fallback_topics(self, num_topics: int, user_input: str) -> List[TopicCandidate]:
        """Generate fallback topics based on user input when LLM fails"""
        fallback_base = [
            {
                "title": "深度解析：{input}的核心要点",
                "description": "从多个角度深入分析{input}，为读者提供全面且有深度的见解。",
                "angle": "多维度深度解析",
                "appeal_score": 75.0,
                "reason": "深度分析类文章能满足读者的求知欲",
                "tags": ["深度分析", "干货"]
            },
            {
                "title": "实战指南：如何高效应用{input}",
                "description": "通过具体案例和步骤，教你如何在实际工作中应用{input}。",
                "angle": "实战应用导向",
                "appeal_score": 80.0,
                "reason": "实用指南类文章深受读者欢迎",
                "tags": ["实战", "教程"]
            },
            {
                "title": "趋势观察：{input}的未来发展方向",
                "description": "分析当前现状，预测{input}未来的发展趋势和机会。",
                "angle": "前瞻性分析",
                "appeal_score": 70.0,
                "reason": "趋势类文章能满足读者的好奇心",
                "tags": ["趋势", "未来"]
            },
            {
                "title": "常见误区：{input}的避坑指南",
                "description": "总结在{input}过程中常见的错误和误区，帮助读者少走弯路。",
                "angle": "问题导向",
                "appeal_score": 85.0,
                "reason": "避坑类文章实用性强，容易引起共鸣",
                "tags": ["误区", "避坑"]
            },
            {
                "title": "专家视角：业内人士谈{input}",
                "description": "汇集业内专家对{input}的观点和建议，为读者提供专业参考。",
                "angle": "专家观点",
                "appeal_score": 72.0,
                "reason": "专家观点具有权威性和说服力",
                "tags": ["专家", "观点"]
            },
        ]

        # Use user input in fallback topics if available
        input_keyword = user_input[:10] if user_input else "AI与效率"

        topics = []
        for i in range(num_topics):
            template = fallback_base[i % len(fallback_base)]
            topics.append(TopicCandidate(
                id=str(uuid.uuid4()),
                title=template["title"].format(input=input_keyword),
                description=template["description"].format(input=input_keyword),
                angle=template["angle"],
                appeal_score=template["appeal_score"],
                reason=template["reason"],
                tags=template["tags"] + [input_keyword]
            ))
        return topics


# Singleton instance
_topic_agent: Optional[TopicAgent] = None


def get_topic_agent() -> TopicAgent:
    """Get the topic agent singleton"""
    global _topic_agent
    if _topic_agent is None:
        _topic_agent = TopicAgent()
    return _topic_agent
