from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from pathlib import Path
import json
from datetime import datetime
from pydantic import BaseModel

from models.schemas import Project, ProjectCreate, ProjectUpdate, ProjectStatus
from config import get_settings

router = APIRouter()


class BatchDeleteRequest(BaseModel):
    project_ids: List[str]


class BatchDeleteResponse(BaseModel):
    success: bool
    deleted_count: int


def _get_project_path(project_id: str) -> Path:
    settings = get_settings()
    return settings.projects_dir / f"{project_id}.json"


def _load_project(project_id: str) -> Project:
    path = _get_project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Parse dates
    if "created_at" in data and isinstance(data["created_at"], str):
        data["created_at"] = datetime.fromisoformat(data["created_at"])
    if "updated_at" in data and isinstance(data["updated_at"], str):
        data["updated_at"] = datetime.fromisoformat(data["updated_at"])
    return Project(**data)


def _save_project(project: Project) -> None:
    path = _get_project_path(project.id)
    # Convert to dict with ISO dates
    data = project.model_dump()
    data["created_at"] = data["created_at"].isoformat()
    data["updated_at"] = data["updated_at"].isoformat()
    # Handle review date
    if data.get("review") and data["review"].get("reviewed_at"):
        data["review"]["reviewed_at"] = data["review"]["reviewed_at"].isoformat()
    # Handle content versions dates
    if data.get("content_versions"):
        for version in data["content_versions"]:
            if version.get("created_at"):
                version["created_at"] = version["created_at"].isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@router.get("", response_model=List[Project])
async def list_projects(
    search: Optional[str] = Query(None, description="Search by title"),
    status: Optional[ProjectStatus] = Query(None, description="Filter by status"),
    date_from: Optional[str] = Query(None, description="Filter by date from (ISO format)"),
    date_to: Optional[str] = Query(None, description="Filter by date to (ISO format)"),
    order_by: Optional[str] = Query("updated_at", description="Order by field: updated_at, created_at, title"),
    order_dir: Optional[str] = Query("desc", description="Order direction: asc, desc"),
):
    """List all projects with filtering and sorting"""
    settings = get_settings()
    projects = []

    for path in settings.projects_dir.glob("*.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "created_at" in data and isinstance(data["created_at"], str):
                data["created_at"] = datetime.fromisoformat(data["created_at"])
            if "updated_at" in data and isinstance(data["updated_at"], str):
                data["updated_at"] = datetime.fromisoformat(data["updated_at"])
            projects.append(Project(**data))
        except Exception as e:
            print(f"Error loading project {path}: {e}")
            continue

    # Apply filters
    filtered_projects = projects

    # Search filter
    if search:
        search_lower = search.lower()
        filtered_projects = [
            p for p in filtered_projects
            if search_lower in p.title.lower()
        ]

    # Status filter
    if status:
        filtered_projects = [
            p for p in filtered_projects
            if p.status == status
        ]

    # Date filter
    if date_from:
        from_date = datetime.fromisoformat(date_from)
        filtered_projects = [
            p for p in filtered_projects
            if p.updated_at >= from_date
        ]

    if date_to:
        to_date = datetime.fromisoformat(date_to)
        filtered_projects = [
            p for p in filtered_projects
            if p.updated_at <= to_date
        ]

    # Sort
    reverse = order_dir == "desc"
    if order_by == "title":
        filtered_projects.sort(key=lambda p: p.title.lower(), reverse=reverse)
    elif order_by == "created_at":
        filtered_projects.sort(key=lambda p: p.created_at, reverse=reverse)
    else:  # updated_at (default)
        filtered_projects.sort(key=lambda p: p.updated_at, reverse=reverse)

    return filtered_projects


@router.post("", response_model=Project)
async def create_project(project_create: ProjectCreate):
    """Create a new project"""
    project = Project(
        title=project_create.title,
        status=ProjectStatus.TOPIC_SELECTION,
    )
    _save_project(project)
    return project


@router.get("/{project_id}", response_model=Project)
async def get_project(project_id: str):
    """Get a project by ID"""
    return _load_project(project_id)


@router.put("/{project_id}", response_model=Project)
async def update_project(project_id: str, project_update: ProjectUpdate):
    """Update a project"""
    project = _load_project(project_id)

    update_data = project_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field != "id":  # Don't allow changing ID
            setattr(project, field, value)

    project.updated_at = datetime.now()
    _save_project(project)
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete a project"""
    path = _get_project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    path.unlink()
    return {"success": True, "message": "Project deleted"}


@router.post("/batch-delete", response_model=BatchDeleteResponse)
async def batch_delete_projects(request: BatchDeleteRequest):
    """Batch delete multiple projects"""
    deleted_count = 0
    for project_id in request.project_ids:
        path = _get_project_path(project_id)
        if path.exists():
            path.unlink()
            deleted_count += 1
    return BatchDeleteResponse(success=True, deleted_count=deleted_count)
