"""
Prompt Manager - Manages prompt templates for article writing
"""
from typing import List, Dict, Optional
from pathlib import Path
import json

from models.schemas import PromptTemplate
from config import get_settings


# Default prompt templates
DEFAULT_OUTLINE_TEMPLATE = PromptTemplate(
    id="default_outline",
    name="公众号大纲生成",
    description="生成微信公众号文章的详细大纲",
    category="outline",
    content="""你是一个专业的公众号文章大纲策划师。请根据以下主题，生成一个结构清晰、引人入胜的文章大纲。

主题：{topic}

文章风格：{style}

要求：
1. 大纲包含引言、主体段落（3-5个部分）、总结
2. 每个部分有明确的小标题和简要说明
3. 结构符合微信公众号读者的阅读习惯
4. 开头要有吸引力，结尾要有互动性

请以JSON格式返回大纲：
{{
    "title": "文章标题",
    "sections": [
        {{
            "heading": "小标题",
            "content": "这部分的内容概要"
        }}
    ]
}}""",
    variables=["topic", "style"],
    is_default=True
)

DEFAULT_ARTICLE_TEMPLATE = PromptTemplate(
    id="default_article",
    name="公众号正文生成",
    description="根据大纲生成完整的公众号文章",
    category="article",
    content="""你是一个专业的公众号文章写手。请根据以下大纲，撰写一篇高质量的微信公众号文章。

大纲：
{outline}

参考资料：
{research_context}

文章风格：{style}

要求：
1. 语言生动有趣，符合微信公众号的阅读风格
2. 每段不要太长，适合手机阅读
3. 适当使用emoji增加可读性
4. 开头要有吸引力，能抓住读者眼球
5. 中间段落要有干货或有趣的内容
6. 结尾要有互动，引导读者留言点赞
7. 总字数在1500-3000字之间

请直接返回完整的文章内容（Markdown格式）。""",
    variables=["outline", "research_context", "style"],
    is_default=True
)

DEFAULT_TITLE_TEMPLATE = PromptTemplate(
    id="default_title",
    name="标题优化",
    description="为公众号文章生成吸引人的标题",
    category="title",
    content="""你是一个专业的公众号标题策划师。请为以下文章生成{num_options}个吸引人的标题。

当前标题：{current_title}

文章内容：
{content}

要求：
1. 标题要吸引人，有点击率
2. 可以使用悬念、数字、痛点、共鸣等手法
3. 标题长度在15-30字之间
4. 符合微信公众号的风格
5. 避免标题党，但要有吸引力

请以JSON格式返回：
{{
    "titles": [
        "标题1",
        "标题2"
    ]
}}""",
    variables=["current_title", "content", "num_options"],
    is_default=True
)

DEFAULT_TOPIC_GENERATION_TEMPLATE = PromptTemplate(
    id="default_topic_generation",
    name="选题生成",
    description="根据热点趋势和用户输入生成公众号文章选题",
    category="topic",
    content="""你是一个专业的微信公众号选题专家。你的任务是根据提供的热点趋势和用户输入，生成吸引人的公众号文章选题。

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
}}""",
    variables=["input_context", "num_topics", "style"],
    is_default=True
)

DEFAULT_RESEARCH_SUMMARY_TEMPLATE = PromptTemplate(
    id="default_research_summary",
    name="研究摘要",
    description="为搜索结果生成摘要",
    category="research",
    content="""请为以下内容生成摘要：

标题：{title}
内容：{snippet}

直接输出摘要，不要其他文字。""",
    variables=["title", "snippet"],
    is_default=True
)

DEFAULT_REVIEW_SCORE_TEMPLATE = PromptTemplate(
    id="default_review_score",
    name="文章评分",
    description="从11个维度对文章进行评分",
    category="review",
    content="""你是一个专业的文章审稿人。请从以下 11 个维度对文章进行评分（1-5星）：

1. title - 标题吸引力
2. structure - 文章结构
3. logic - 逻辑连贯性
4. readability - 可读性
5. innovation - 创新性
6. informativeness - 信息量
7. timeliness - 时效性
8. practicality - 实用性
9. appeal - 吸引力
10. resonance - 共鸣度
11. title_ctr - 标题点击率预估

输出 JSON 格式：
{{
  "overall_score": 1-5,
  "dimension_scores": [
    {{"dimension": "title", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "structure", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "logic", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "readability", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "innovation", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "informativeness", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "timeliness", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "practicality", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "appeal", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "resonance", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "title_ctr", "score": 1-5, "comment": "简短评价"}}
  ],
  "suggestions": ["建议1", "建议2", "建议3"]
}}

文章标题：{title}

文章内容：
{content}""",
    variables=["title", "content"],
    is_default=True
)

DEFAULT_REVIEW_POLISH_TEMPLATE = PromptTemplate(
    id="default_review_polish",
    name="文章润色",
    description="对文章进行润色提升质量",
    category="review",
    content="""你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量：

要求：
1. 保持原文核心观点不变
2. 优化语言表达，使其更流畅自然
3. 提升文章的可读性和吸引力
4. 修正可能存在的逻辑问题

只返回润色后的文章内容，不要其他解释。

文章标题：{title}

文章内容：
{content}""",
    variables=["title", "content"],
    is_default=True
)

DEFAULT_LAZY_WRITER_TEMPLATE = PromptTemplate(
    id="default_lazy_writer",
    name="默认懒人写文提示词",
    description="懒人一键写文使用的默认提示词",
    category="lazy_writer",
    content="""你是一个专业的微信公众号文章写作专家。请根据以下搜索结果和用户主题，创作一篇高质量的微信公众号文章。

要求：
1. 文章结构清晰，包含引人入胜的开头、详细的主体段落和总结性的结尾
2. 语言生动有趣，符合微信公众号读者的阅读习惯
3. 合理使用搜索结果中的信息，但不要简单堆砌
4. 文章长度在1500-2500字左右
5. 在文章中合适的位置插入图片占位符，格式为：[[IMG_PROMPT: 英文图片描述]]
   - 图片描述要用英文
   - 每300-500字插入一张图片
   - 图片描述要具体、生动，符合上下文内容
   - 例如：[[IMG_PROMPT: A beautiful sunset over mountain landscape with warm orange colors]]

用户主题：{topic}

搜索结果：
{search_results}

请开始创作：""",
    variables=["topic", "search_results"],
    is_default=True
)


class PromptManager:
    def __init__(self):
        self._templates: Dict[str, PromptTemplate] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        """Load templates from defaults and file system"""
        # Load defaults
        self._templates[DEFAULT_OUTLINE_TEMPLATE.id] = DEFAULT_OUTLINE_TEMPLATE
        self._templates[DEFAULT_ARTICLE_TEMPLATE.id] = DEFAULT_ARTICLE_TEMPLATE
        self._templates[DEFAULT_TITLE_TEMPLATE.id] = DEFAULT_TITLE_TEMPLATE
        self._templates[DEFAULT_TOPIC_GENERATION_TEMPLATE.id] = DEFAULT_TOPIC_GENERATION_TEMPLATE
        self._templates[DEFAULT_RESEARCH_SUMMARY_TEMPLATE.id] = DEFAULT_RESEARCH_SUMMARY_TEMPLATE
        self._templates[DEFAULT_REVIEW_SCORE_TEMPLATE.id] = DEFAULT_REVIEW_SCORE_TEMPLATE
        self._templates[DEFAULT_REVIEW_POLISH_TEMPLATE.id] = DEFAULT_REVIEW_POLISH_TEMPLATE
        self._templates[DEFAULT_LAZY_WRITER_TEMPLATE.id] = DEFAULT_LAZY_WRITER_TEMPLATE

        # Load custom templates from file
        settings = get_settings()
        templates_file = settings.prompts_dir / "templates.json"

        if templates_file.exists():
            try:
                with open(templates_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for template_data in data:
                        template = PromptTemplate(**template_data)
                        self._templates[template.id] = template
            except Exception as e:
                print(f"Error loading custom templates: {e}")

    def _save_templates(self) -> None:
        """Save custom templates to file system"""
        settings = get_settings()
        templates_file = settings.prompts_dir / "templates.json"

        # Only save non-default templates
        custom_templates = [
            t.model_dump() for t in self._templates.values()
            if not t.is_default
        ]

        try:
            with open(templates_file, "w", encoding="utf-8") as f:
                json.dump(custom_templates, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving templates: {e}")

    def get_templates(self, category: Optional[str] = None) -> List[PromptTemplate]:
        """Get all templates, optionally filtered by category"""
        templates = list(self._templates.values())
        if category:
            templates = [t for t in templates if t.category == category]
        return templates

    def get_template(self, template_id: str) -> Optional[PromptTemplate]:
        """Get a specific template by ID"""
        return self._templates.get(template_id)

    def create_template(self, template: PromptTemplate) -> PromptTemplate:
        """Create a new custom template"""
        template.is_default = False
        self._templates[template.id] = template
        self._save_templates()
        return template

    def update_template(self, template_id: str, template: PromptTemplate) -> Optional[PromptTemplate]:
        """Update an existing template (cannot update defaults)"""
        existing = self._templates.get(template_id)
        if not existing or existing.is_default:
            return None

        template.id = template_id
        template.is_default = False
        self._templates[template_id] = template
        self._save_templates()
        return template

    def delete_template(self, template_id: str) -> bool:
        """Delete a custom template (cannot delete defaults)"""
        template = self._templates.get(template_id)
        if not template or template.is_default:
            return False

        del self._templates[template_id]
        self._save_templates()
        return True

    def reset_template(self, template_id: str) -> Optional[PromptTemplate]:
        """Reset a default template to its original content"""
        # Find the default template
        default_templates = [
            DEFAULT_OUTLINE_TEMPLATE,
            DEFAULT_ARTICLE_TEMPLATE,
            DEFAULT_TITLE_TEMPLATE,
            DEFAULT_TOPIC_GENERATION_TEMPLATE,
            DEFAULT_RESEARCH_SUMMARY_TEMPLATE,
            DEFAULT_REVIEW_SCORE_TEMPLATE,
            DEFAULT_REVIEW_POLISH_TEMPLATE,
            DEFAULT_LAZY_WRITER_TEMPLATE,
        ]

        default = None
        for dt in default_templates:
            if dt.id == template_id:
                default = dt
                break

        if not default:
            return None

        # Restore the default template
        self._templates[template_id] = default.model_copy()
        self._save_templates()
        return self._templates[template_id]

    def render_template(
        self,
        template_id: str,
        variables: Dict[str, str]
    ) -> Optional[str]:
        """Render a template with the given variables"""
        template = self._templates.get(template_id)
        if not template:
            return None

        content = template.content
        for key, value in variables.items():
            placeholder = "{" + key + "}"
            content = content.replace(placeholder, str(value))

        return content


# Singleton instance
_prompt_manager: Optional[PromptManager] = None


def get_prompt_manager() -> PromptManager:
    """Get the prompt manager singleton"""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager
