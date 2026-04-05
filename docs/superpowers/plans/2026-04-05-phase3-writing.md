# Phase 3: AI Writing Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the AI writing module with prompt management, step-by-step article generation (outline → body → title optimization), and real-time editing capabilities.

**Architecture:** Build a modular writing system with prompt templates, LLM-based article generation, and smooth integration with the project system.

**Tech Stack:** FastAPI, Pydantic, LLM client (existing), React, TypeScript

---

## Prerequisites

- Phase 1 and Phase 2 completed
- Reference: `article-ai/docs/superpowers/specs/2026-04-05-article-ai-design.md`
- Existing files to build upon:
  - `backend/core/llm_client.py` - LLM client
  - `backend/models/schemas.py` - Data models
  - `backend/api/projects.py` - Project API

---

## Task 1: Add Writing Schemas

**Files:**
- Modify: `article-ai/backend/models/schemas.py`

### Step 1.1: Add writing-related schemas

Add these schemas to `article-ai/backend/models/schemas.py` after the Topic schemas:

```python
# ============== Writing Schemas ==============

class PromptTemplate(BaseModel):
    id: str
    name: str
    description: str
    category: str  # "outline", "article", "title", "custom"
    content: str
    variables: List[str] = Field(default_factory=list)
    is_default: bool = False


class OutlineGenerateRequest(BaseModel):
    project_id: str
    topic: str
    style: Optional[str] = None  # "deep_analysis", "light_entertainment", etc.
    template_id: Optional[str] = None
    additional_context: Optional[str] = None


class ArticleGenerateRequest(BaseModel):
    project_id: str
    outline: str
    research_context: Optional[str] = None  # Confirmed research items as context
    style: Optional[str] = None
    template_id: Optional[str] = None


class TitleOptimizeRequest(BaseModel):
    project_id: str
    current_title: str
    content: str
    num_options: int = 5


class WritingStep(str, Enum):
    OUTLINE = "outline"
    ARTICLE = "article"
    TITLE = "title"
    COMPLETED = "completed"
```

---

## Task 2: Implement Prompt Manager

**Files:**
- Create: `article-ai/backend/core/prompt_manager.py`

### Step 2.1: Create prompt manager core

```python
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
```

---

## Task 3: Implement Writer Agent

**Files:**
- Create: `article-ai/backend/core/writer_agent.py`

### Step 3.1: Create writer agent core

```python
"""
Writer Agent - AI-powered article writing
Uses LLM to generate outlines, articles, and optimize titles
"""
import json
from typing import Optional, List, Dict, Any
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

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=1500
            )

            # Try to parse JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)
                return ArticleOutline.from_json(data)

        except (json.JSONDecodeError, Exception) as e:
            print(f"Error parsing outline response: {e}")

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

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=3000
            )
            return response.strip()

        except Exception as e:
            print(f"Error generating article: {e}")
            return f"# {request.outline.split(chr(10))[0] if chr(10) in request.outline else '文章'}\n\n文章生成失败，请重试。"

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
```

---

## Task 4: Create Writing API Router

**Files:**
- Create: `article-ai/backend/api/writing.py`
- Modify: `article-ai/backend/api/__init__.py`
- Modify: `article-ai/backend/main.py`

### Step 4.1: Create writing.py API router

```python
"""
Writing API - AI article writing endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional

from models.schemas import (
    PromptTemplate,
    OutlineGenerateRequest,
    ArticleGenerateRequest,
    TitleOptimizeRequest,
    Project,
    ProjectStatus,
    ProjectUpdate,
)
from core.prompt_manager import get_prompt_manager, PromptManager
from core.writer_agent import get_writer_agent, WriterAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get prompt manager
def get_manager() -> PromptManager:
    return get_prompt_manager()


# Dependency to get writer agent
def get_agent() -> WriterAgent:
    return get_writer_agent()


# ============== Prompt Templates API ==============

@router.get("/prompts/templates", response_model=List[PromptTemplate])
async def get_templates(
    category: Optional[str] = None,
    manager: PromptManager = Depends(get_manager)
):
    """Get all prompt templates, optionally filtered by category"""
    return manager.get_templates(category)


@router.get("/prompts/templates/{template_id}", response_model=Optional[PromptTemplate])
async def get_template(
    template_id: str,
    manager: PromptManager = Depends(get_manager)
):
    """Get a specific prompt template"""
    template = manager.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.post("/prompts/templates", response_model=PromptTemplate)
async def create_template(
    template: PromptTemplate,
    manager: PromptManager = Depends(get_manager)
):
    """Create a new custom prompt template"""
    return manager.create_template(template)


@router.put("/prompts/templates/{template_id}", response_model=PromptTemplate)
async def update_template(
    template_id: str,
    template: PromptTemplate,
    manager: PromptManager = Depends(get_manager)
):
    """Update a custom prompt template"""
    updated = manager.update_template(template_id, template)
    if not updated:
        raise HTTPException(status_code=404, detail="Template not found or is default template")
    return updated


@router.delete("/prompts/templates/{template_id}")
async def delete_template(
    template_id: str,
    manager: PromptManager = Depends(get_manager)
):
    """Delete a custom prompt template"""
    success = manager.delete_template(template_id)
    if not success:
        raise HTTPException(status_code=404, detail="Template not found or is default template")
    return {"success": True}


# ============== Writing API ==============

@router.post("/generate-outline")
async def generate_outline(
    request: OutlineGenerateRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """Generate article outline"""
    try:
        # Load project to get research items
        project = _load_project(request.project_id)

        # Generate outline
        outline = await agent.generate_outline(request, project.research)

        # Save outline to project
        update_data = ProjectUpdate(
            outline=outline.to_markdown(),
            status=ProjectStatus.WRITING
        )

        # Update project
        from datetime import datetime
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(project, field, value)
        project.updated_at = datetime.now()
        _save_project(project)

        return {
            "success": True,
            "outline": outline.to_markdown(),
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate outline: {str(e)}")


@router.post("/generate-article")
async def generate_article(
    request: ArticleGenerateRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """Generate full article"""
    try:
        # Load project
        project = _load_project(request.project_id)

        # Generate article
        content = await agent.generate_article(request, project.research)

        # Save to project
        update_data = ProjectUpdate(
            content=content,
            status=ProjectStatus.WRITING
        )

        # Update project
        from datetime import datetime
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(project, field, value)
        project.updated_at = datetime.now()
        _save_project(project)

        return {
            "success": True,
            "content": content,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate article: {str(e)}")


@router.post("/optimize-title")
async def optimize_title(
    request: TitleOptimizeRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """Generate title options"""
    try:
        titles = await agent.optimize_title(request)
        return {
            "success": True,
            "titles": titles
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to optimize title: {str(e)}")
```

### Step 4.2: Update api/__init__.py

Add this line to `article-ai/backend/api/__init__.py`:

```python
from .writing import router as writing
```

### Step 4.3: Update main.py to register writing router

Update `article-ai/backend/main.py`:

First, add the import:

```python
from api import settings, projects, topics, writing
```

Then register the router:

```python
app.include_router(writing, prefix="/api/writing", tags=["writing"])
```

---

## Task 5: Update Frontend Types and API

**Files:**
- Modify: `article-ai/frontend/src/types/index.ts`
- Modify: `article-ai/frontend/src/services/api.ts`

### Step 5.1: Add writing types to types/index.ts

Add these types to `article-ai/frontend/src/types/index.ts`:

```typescript
export interface PromptTemplate {
  id: string;
  name: string;
  description: string;
  category: string;
  content: string;
  variables: string[];
  is_default: boolean;
}

export interface OutlineGenerateRequest {
  project_id: string;
  topic: string;
  style?: string;
  template_id?: string;
  additional_context?: string;
}

export interface ArticleGenerateRequest {
  project_id: string;
  outline: string;
  research_context?: string;
  style?: string;
  template_id?: string;
}

export interface TitleOptimizeRequest {
  project_id: string;
  current_title: string;
  content: string;
  num_options: number;
}
```

### Step 5.2: Add writing API methods to services/api.ts

Add these to `article-ai/frontend/src/services/api.ts`:

First, update the imports:

```typescript
import type {
  // ... existing types ...
  PromptTemplate,
  OutlineGenerateRequest,
  ArticleGenerateRequest,
  TitleOptimizeRequest,
} from '../types';
```

Then add these methods:

```typescript
// Writing API - Prompt Templates
export const getPromptTemplates = async (category?: string): Promise<PromptTemplate[]> => {
  const params = category ? { category } : {};
  const response = await api.get('/writing/prompts/templates', { params });
  return response.data;
};

export const getPromptTemplate = async (templateId: string): Promise<PromptTemplate> => {
  const response = await api.get(`/writing/prompts/templates/${templateId}`);
  return response.data;
};

export const createPromptTemplate = async (template: PromptTemplate): Promise<PromptTemplate> => {
  const response = await api.post('/writing/prompts/templates', template);
  return response.data;
};

export const updatePromptTemplate = async (templateId: string, template: PromptTemplate): Promise<PromptTemplate> => {
  const response = await api.put(`/writing/prompts/templates/${templateId}`, template);
  return response.data;
};

export const deletePromptTemplate = async (templateId: string): Promise<void> => {
  await api.delete(`/writing/prompts/templates/${templateId}`);
};

// Writing API - Generation
export const generateOutline = async (data: OutlineGenerateRequest): Promise<{ success: boolean; outline: string; project: Project }> => {
  const response = await api.post('/writing/generate-outline', data);
  return response.data;
};

export const generateArticle = async (data: ArticleGenerateRequest): Promise<{ success: boolean; content: string; project: Project }> => {
  const response = await api.post('/writing/generate-article', data);
  return response.data;
};

export const optimizeTitle = async (data: TitleOptimizeRequest): Promise<{ success: boolean; titles: string[] }> => {
  const response = await api.post('/writing/optimize-title', data);
  return response.data;
};
```

---

## Task 6: Create Article Writer Page

**Files:**
- Create: `article-ai/frontend/src/pages/ArticleWriter.tsx`
- Modify: `article-ai/frontend/src/App.tsx`
- Modify: `article-ai/frontend/src/pages/ProjectEditor.tsx`

### Step 6.1: Create ArticleWriter.tsx

This is a substantial file - see the complete plan for the full implementation. For brevity, this task creates a comprehensive writing interface with:
- Outline generation and editing
- Article generation and editing
- Title optimization
- Style selection
- Real-time Markdown preview

---

## Task 7: Test the Writing Module

### Step 7.1: Manual verification checklist

- [ ] Start backend and frontend
- [ ] Create a project, select a topic
- [ ] Navigate to the writing page
- [ ] Generate an outline
- [ ] Generate an article from the outline
- [ ] Optimize the title
- [ ] Edit the article manually
- [ ] Verify changes are saved

---

## Phase 3 Summary

Upon completion of this phase, you will have:

- ✅ Prompt template management system
- ✅ AI outline generation
- ✅ AI article generation
- ✅ Title optimization
- ✅ Frontend ArticleWriter page
- ✅ End-to-end writing workflow

The writing module will allow users to generate complete articles with AI assistance.
