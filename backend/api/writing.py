"""
Writing API - Article writing endpoints (outline, article, title)
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from typing import List, Dict, Any, AsyncGenerator
import json

from models.schemas import (
    OutlineGenerateRequest,
    ArticleGenerateRequest,
    TitleOptimizeRequest,
    PromptTemplate,
    Project,
    ProjectStatus,
    ResearchItem,
)
from core.writer_agent import get_writer_agent, WriterAgent
from core.prompt_manager import get_prompt_manager, PromptManager
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get writer agent
def get_agent() -> WriterAgent:
    return get_writer_agent()


# Dependency to get prompt manager
def get_manager() -> PromptManager:
    return get_prompt_manager()


@router.post("/outline")
async def generate_outline(
    request: OutlineGenerateRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """
    Generate article outline using AI

    Args:
        request: Outline generation request with topic and style

    Returns:
        Article outline in Markdown and JSON format
    """
    try:
        # Load project for research context
        project = _load_project(request.project_id)
        research_items = project.research

        # Generate outline
        outline = await agent.generate_outline(request, research_items)

        # Update project
        outline_markdown = outline.to_markdown()
        project.outline = outline_markdown
        project.updated_at = __import__("datetime").datetime.now()
        _save_project(project)

        return {
            "success": True,
            "outline": outline_markdown,
            "outline_data": {
                "title": outline.title,
                "sections": [
                    {"heading": s.heading, "content": s.content}
                    for s in outline.sections
                ]
            },
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate outline: {str(e)}")


@router.post("/article")
async def generate_article(
    request: ArticleGenerateRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """
    Generate full article from outline using AI

    Args:
        request: Article generation request with outline

    Returns:
        Article content in Markdown
    """
    try:
        # Load project for research context
        project = _load_project(request.project_id)
        research_items = project.research

        # Generate article
        article = await agent.generate_article(request, research_items)

        # Update project
        project.content = article
        project.updated_at = __import__("datetime").datetime.now()
        _save_project(project)

        return {
            "success": True,
            "article": article,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate article: {str(e)}")


async def generate_stream(
    request: ArticleGenerateRequest,
    agent: WriterAgent
) -> AsyncGenerator[str, None]:
    """Generator for streaming article content"""
    # Load project for research context
    project = _load_project(request.project_id)
    research_items = project.research

    full_content = ""

    try:
        async for chunk in agent.generate_article_stream(request, research_items):
            full_content += chunk
            # Format as SSE
            data = json.dumps({"content": chunk, "full_content": full_content}, ensure_ascii=False)
            yield f"data: {data}\n\n"

        # Save the complete article to project
        project.content = full_content
        project.updated_at = __import__("datetime").datetime.now()
        _save_project(project)

        # Send done signal
        yield f"data: {json.dumps({'done': True, 'full_content': full_content}, ensure_ascii=False)}\n\n"

    except Exception as e:
        print(f"Error in stream: {e}")
        import traceback
        traceback.print_exc()
        yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"


@router.post("/article/stream")
async def generate_article_stream(
    request: ArticleGenerateRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """
    Generate full article from outline using AI with streaming output

    Args:
        request: Article generation request with outline

    Returns:
        Stream of article content chunks in SSE format
    """
    return StreamingResponse(
        generate_stream(request, agent), media_type="text/event-stream")


@router.post("/title")
async def optimize_title(
    request: TitleOptimizeRequest,
    agent: WriterAgent = Depends(get_agent)
):
    """
    Generate optimized title options for an article

    Args:
        request: Title optimization request with current title and content

    Returns:
        List of title options
    """
    try:
        titles = await agent.optimize_title(request)

        return {
            "success": True,
            "titles": titles
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to optimize title: {str(e)}")


# ============ Prompt Template Endpoints ============

@router.get("/templates", response_model=List[PromptTemplate])
async def get_templates(
    category: str = None,
    manager: PromptManager = Depends(get_manager)
):
    """
    Get all prompt templates, optionally filtered by category

    Args:
        category: Optional category filter ("outline", "article", "title", "custom")

    Returns:
        List of prompt templates
    """
    return manager.get_templates(category)


@router.get("/templates/{template_id}", response_model=PromptTemplate)
async def get_template(
    template_id: str,
    manager: PromptManager = Depends(get_manager)
):
    """
    Get a specific prompt template by ID

    Args:
        template_id: Template ID

    Returns:
        Prompt template
    """
    template = manager.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.post("/templates", response_model=PromptTemplate)
async def create_template(
    template: PromptTemplate,
    manager: PromptManager = Depends(get_manager)
):
    """
    Create a new custom prompt template

    Args:
        template: Template data

    Returns:
        Created template
    """
    try:
        return manager.create_template(template)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


@router.put("/templates/{template_id}", response_model=PromptTemplate)
async def update_template(
    template_id: str,
    template: PromptTemplate,
    manager: PromptManager = Depends(get_manager)
):
    """
    Update an existing custom prompt template

    Args:
        template_id: Template ID
        template: Updated template data

    Returns:
        Updated template
    """
    updated = manager.update_template(template_id, template)
    if not updated:
        raise HTTPException(status_code=404, detail="Template not found or cannot update default template")
    return updated


@router.delete("/templates/{template_id}")
async def delete_template(
    template_id: str,
    manager: PromptManager = Depends(get_manager)
):
    """
    Delete a custom prompt template

    Args:
        template_id: Template ID

    Returns:
        Success status
    """
    deleted = manager.delete_template(template_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Template not found or cannot delete default template")
    return {"success": True, "message": "Template deleted"}
