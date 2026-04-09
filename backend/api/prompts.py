"""
Prompts API - Prompt management endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import Optional

from models.schemas import (
    PromptTemplate,
    PromptCreate,
    PromptUpdate,
    PromptsResponse,
    PromptResponse,
)
from core.prompt_manager import get_prompt_manager, PromptManager
import uuid


router = APIRouter()


def _extract_variables(content: str) -> list:
    """Extract variables from prompt content (matches {variable_name})"""
    import re
    pattern = r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}'
    return list(set(re.findall(pattern, content)))


@router.get("", response_model=PromptsResponse)
async def get_prompts(category: Optional[str] = None):
    """
    Get all prompt templates, optionally filtered by category

    Args:
        category: Optional category filter

    Returns:
        List of prompt templates
    """
    try:
        manager = get_prompt_manager()
        templates = manager.get_templates(category)
        return {
            "success": True,
            "templates": templates
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get prompts: {str(e)}")


@router.get("/{template_id}", response_model=PromptResponse)
async def get_prompt(template_id: str):
    """
    Get a specific prompt template

    Args:
        template_id: Template ID

    Returns:
        Prompt template
    """
    try:
        manager = get_prompt_manager()
        template = manager.get_template(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return {
            "success": True,
            "template": template
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get prompt: {str(e)}")


@router.post("", response_model=PromptResponse)
async def create_prompt(request: PromptCreate):
    """
    Create a new custom prompt template

    Args:
        request: Prompt create request

    Returns:
        Created prompt template
    """
    try:
        manager = get_prompt_manager()
        template = PromptTemplate(
            id=str(uuid.uuid4()),
            name=request.name,
            description=request.description,
            category=request.category,
            content=request.content,
            variables=_extract_variables(request.content),
            is_default=False
        )
        created = manager.create_template(template)
        return {
            "success": True,
            "template": created
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create prompt: {str(e)}")


@router.put("/{template_id}", response_model=PromptResponse)
async def update_prompt(template_id: str, request: PromptUpdate):
    """
    Update an existing prompt template

    Args:
        template_id: Template ID
        request: Prompt update request

    Returns:
        Updated prompt template
    """
    try:
        manager = get_prompt_manager()
        existing = manager.get_template(template_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Template not found")
        if existing.is_default and not request.content:
            # Can't update is_default, but allow updating name/description/category
            updated = PromptTemplate(
                id=existing.id,
                name=request.name or existing.name,
                description=request.description or existing.description,
                category=request.category or existing.category,
                content=existing.content,
                variables=existing.variables,
                is_default=True
            )
        elif existing.is_default and request.content:
            # For default templates with content change, create a custom override
            # Keep the same ID but mark as non-default
            updated = PromptTemplate(
                id=existing.id,
                name=request.name or existing.name,
                description=request.description or existing.description,
                category=request.category or existing.category,
                content=request.content,
                variables=_extract_variables(request.content),
                is_default=False
            )
        else:
            # Custom template
            updated = PromptTemplate(
                id=existing.id,
                name=request.name or existing.name,
                description=request.description or existing.description,
                category=request.category or existing.category,
                content=request.content or existing.content,
                variables=_extract_variables(request.content) if request.content else existing.variables,
                is_default=False
            )

        result = manager.update_template(template_id, updated)
        if not result:
            raise HTTPException(status_code=400, detail="Failed to update template")
        return {
            "success": True,
            "template": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update prompt: {str(e)}")


@router.delete("/{template_id}")
async def delete_prompt(template_id: str):
    """
    Delete a custom prompt template

    Args:
        template_id: Template ID

    Returns:
        Success status
    """
    try:
        manager = get_prompt_manager()
        success = manager.delete_template(template_id)
        if not success:
            raise HTTPException(status_code=400, detail="Cannot delete default template or template not found")
        return {
            "success": True
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete prompt: {str(e)}")


@router.post("/{template_id}/reset", response_model=PromptResponse)
async def reset_prompt(template_id: str):
    """
    Reset a default prompt template to its original content

    Args:
        template_id: Template ID

    Returns:
        Reset prompt template
    """
    try:
        manager = get_prompt_manager()
        reset = manager.reset_template(template_id)
        if not reset:
            raise HTTPException(status_code=400, detail="Cannot reset non-default template")
        return {
            "success": True,
            "template": reset
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset prompt: {str(e)}")
