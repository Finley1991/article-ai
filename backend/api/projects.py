from fastapi import APIRouter, HTTPException
from typing import List
from pathlib import Path
import json
from datetime import datetime

from models.schemas import Project, ProjectCreate, ProjectUpdate, ProjectStatus
from config import get_settings

router = APIRouter()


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
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@router.get("", response_model=List[Project])
async def list_projects():
    """List all projects"""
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

    # Sort by updated_at descending
    projects.sort(key=lambda p: p.updated_at, reverse=True)
    return projects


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
