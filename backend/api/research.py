"""
Research API - Research endpoints (search, summarize, confirm)
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List

from models.schemas import (
    SearchRequest,
    SearchResult,
    SummarizeRequest,
    ConfirmResearchRequest,
    ResearchItem,
    Project,
)
from core.research_agent import get_research_agent, ResearchAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get research agent
def get_agent() -> ResearchAgent:
    return get_research_agent()


@router.post("/search")
async def search(
    request: SearchRequest,
    agent: ResearchAgent = Depends(get_agent)
):
    """
    Search for content

    Args:
        request: Search request with query

    Returns:
        List of search results
    """
    try:
        results = await agent.search(request.query, request.num_results)
        return {
            "success": True,
            "results": results
        }
    except Exception as e:
        print(f"Error searching: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/summarize")
async def summarize(
    request: SummarizeRequest,
    agent: ResearchAgent = Depends(get_agent)
):
    """
    Generate summaries for selected search results

    Args:
        request: Summarize request with selected search results

    Returns:
        List of research items with summaries
    """
    try:
        print(f"DEBUG: Summarize endpoint called with {len(request.search_results)} results")
        for i, result in enumerate(request.search_results):
            print(f"DEBUG: Result {i}: title='{result.title}', snippet='{result.snippet[:50]}...'")

        research_items = await agent.summarize(request.search_results)

        print(f"DEBUG: Summarize produced {len(research_items)} items")
        for i, item in enumerate(research_items):
            print(f"DEBUG: Item {i}: title='{item.title}', summary='{item.summary}'")

        return {
            "success": True,
            "research_items": research_items
        }
    except Exception as e:
        print(f"Error summarizing: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Summarize failed: {str(e)}")


@router.post("/confirm")
async def confirm_research(
    request: ConfirmResearchRequest
):
    """
    Confirm and save research items to project

    Args:
        request: Confirm request with research items

    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)

        # Add confirmed research items, avoiding duplicates
        existing_urls = {r.url for r in project.research if r.url}

        for item in request.research_items:
            if item.url and item.url in existing_urls:
                continue  # Skip duplicates
            item.confirmed = True
            project.research.append(item)
            if item.url:
                existing_urls.add(item.url)

        # Update project
        project.updated_at = __import__("datetime").datetime.now()
        _save_project(project)

        return {
            "success": True,
            "project": project
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error confirming research: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Confirm failed: {str(e)}")


@router.get("/{project_id}")
async def get_research(project_id: str):
    """
    Get research items for a project

    Args:
        project_id: Project ID

    Returns:
        List of research items
    """
    try:
        project = _load_project(project_id)
        return {
            "success": True,
            "research": project.research
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting research: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get research: {str(e)}")
