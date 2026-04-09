"""
Review API - Article review endpoints (score, polish, versions)
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime

from models.schemas import (
    ReviewScoreRequest,
    ReviewPolishRequest,
    VersionSwitchRequest,
    ReviewCompleteRequest,
    ReviewScoreResponse,
    ReviewPolishResponse,
    VersionsResponse,
    ContentVersion,
    ProjectStatus,
)
from core.review_agent import get_review_agent, ReviewAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get review agent
def get_agent() -> ReviewAgent:
    return get_review_agent()


def _save_initial_version(project):
    """Save initial version if not exists"""
    if not project.content_versions and project.content:
        version = ContentVersion(
            content=project.content,
            version_type="original",
            description="原始版本"
        )
        project.content_versions = [version]
        project.current_version_id = version.id
    return project


@router.post("/score", response_model=ReviewScoreResponse)
async def score_article(
    request: ReviewScoreRequest,
    agent: ReviewAgent = Depends(get_agent)
):
    """
    Score article using AI

    Args:
        request: Review score request with project ID

    Returns:
        Review score with dimension scores and suggestions
    """
    try:
        project = _load_project(request.project_id)

        # Score article
        review_score = await agent.score_article(project)

        # Update project
        project.review = review_score
        project.updated_at = datetime.now()
        _save_project(project)

        return {
            "success": True,
            "review": review_score
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to score article: {str(e)}")


@router.post("/polish", response_model=ReviewPolishResponse)
async def polish_article(
    request: ReviewPolishRequest,
    agent: ReviewAgent = Depends(get_agent)
):
    """
    Polish article using AI

    Args:
        request: Review polish request with project ID

    Returns:
        Updated project with polished content
    """
    try:
        project = _load_project(request.project_id)

        # Save initial version if needed
        project = _save_initial_version(project)

        # Polish article
        polished_content = await agent.polish_article(project)

        # Create new version
        new_version = ContentVersion(
            content=polished_content,
            version_type="reviewed",
            description="AI 润色版"
        )
        project.content_versions.append(new_version)
        project.current_version_id = new_version.id
        project.content = polished_content
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to polish article: {str(e)}")


@router.get("/versions/{project_id}", response_model=VersionsResponse)
async def get_versions(project_id: str):
    """
    Get all content versions for a project

    Args:
        project_id: Project ID

    Returns:
        List of content versions
    """
    try:
        project = _load_project(project_id)

        # Save initial version if needed
        project = _save_initial_version(project)
        if project.content_versions:
            _save_project(project)

        return {
            "success": True,
            "versions": project.content_versions
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get versions: {str(e)}")


@router.post("/versions/{project_id}/switch", response_model=ReviewPolishResponse)
async def switch_version(project_id: str, request: VersionSwitchRequest):
    """
    Switch to a specific content version

    Args:
        project_id: Project ID
        request: Version switch request with version ID

    Returns:
        Updated project
    """
    try:
        project = _load_project(project_id)

        # Find the version
        version = None
        for v in project.content_versions:
            if v.id == request.version_id:
                version = v
                break

        if not version:
            raise HTTPException(status_code=404, detail="Version not found")

        # Switch to this version
        project.content = version.content
        project.current_version_id = version.id
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch version: {str(e)}")


@router.post("/complete", response_model=ReviewPolishResponse)
async def complete_review(request: ReviewCompleteRequest):
    """
    Complete review phase and move to next stage

    Args:
        request: Review complete request with project ID

    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)

        # Save initial version if needed
        project = _save_initial_version(project)

        # Update status
        project.status = ProjectStatus.COMPLETED
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to complete review: {str(e)}")
