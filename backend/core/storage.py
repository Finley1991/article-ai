"""Storage module for ComfyUI workflows and runtime settings"""
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from models.schemas import (
    ComfyUIWorkflow,
    ComfyUIWorkflowParams,
    ComfyUINodeMappings,
)
from config import get_settings

logger = logging.getLogger(__name__)


# ============== Runtime Config Storage ==============

def get_runtime_config_path() -> Path:
    settings = get_settings()
    return settings.data_dir / "runtime_config.json"


def get_runtime_config() -> Dict[str, Any]:
    path = get_runtime_config_path()
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading runtime config: {e}")
        return {}


def update_runtime_config(updates: Dict[str, Any]) -> None:
    """Update runtime config with nested dictionary merging"""
    config = get_runtime_config()

    # Deep merge
    def deep_merge(target: Dict[str, Any], source: Dict[str, Any]) -> Dict[str, Any]:
        for key, value in source.items():
            if isinstance(value, dict) and key in target and isinstance(target[key], dict):
                deep_merge(target[key], value)
            else:
                target[key] = value
        return target

    deep_merge(config, updates)

    path = get_runtime_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# ============== Workflow Storage ==============

def get_workflows_dir() -> Path:
    settings = get_settings()
    return settings.data_dir / "comfyui_workflows"


def _get_workflow_path(workflow_id: str) -> Path:
    return get_workflows_dir() / f"{workflow_id}.json"


def get_comfyui_workflow(workflow_id: str) -> Optional[ComfyUIWorkflow]:
    path = _get_workflow_path(workflow_id)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Parse dates
        if "createdAt" in data and isinstance(data["createdAt"], str):
            data["createdAt"] = datetime.fromisoformat(data["createdAt"])
        return ComfyUIWorkflow(**data)
    except Exception as e:
        logger.error(f"Error loading workflow {workflow_id}: {e}")
        return None


def list_comfyui_workflows() -> List[ComfyUIWorkflow]:
    workflows_dir = get_workflows_dir()
    if not workflows_dir.exists():
        return []

    workflows = []
    for path in workflows_dir.glob("*.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:                data = json.load(f)
            if "createdAt" in data and isinstance(data["createdAt"], str):
                data["createdAt"] = datetime.fromisoformat(data["createdAt"])
            workflows.append(ComfyUIWorkflow(**data))
        except Exception as e:
            logger.error(f"Error loading workflow {path}: {e}")
            continue

    # Sort by created date (newest first)
    workflows.sort(key=lambda w: w.createdAt, reverse=True)
    return workflows


def save_comfyui_workflow(workflow: ComfyUIWorkflow) -> None:
    workflows_dir = get_workflows_dir()
    workflows_dir.mkdir(parents=True, exist_ok=True)
    path = _get_workflow_path(workflow.id)

    data = workflow.model_dump()
    data["createdAt"] = data["createdAt"].isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def delete_comfyui_workflow(workflow_id: str) -> bool:
    path = _get_workflow_path(workflow_id)
    if path.exists():
        path.unlink()
        return True
    return False


def _serialize_workflow_for_json(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj


# ============== Default Workflows ==============

def initialize_default_workflows() -> None:
    """Initialize default workflows if none exist"""
    workflows = list_comfyui_workflows()
    if workflows:
        return  # Already have workflows

    # Local workflow - look in multiple locations
    import json

    # Try paths relative to backend directory first
    base_dir = Path(__file__).parent.parent.parent
    local_workflow_path = base_dir / "zimage-api-local.json"
    online_workflow_path = base_dir / "Z-image-base_api.json"

    # If not found, try current working directory
    if not local_workflow_path.exists():
        local_workflow_path = Path("zimage-api-local.json")
    if not online_workflow_path.exists():
        online_workflow_path = Path("Z-image-base-online.json")

    active_workflow_id = None

    # Create local workflow - already in API format
    if local_workflow_path.exists():
        try:
            with open(local_workflow_path, "r", encoding="utf-8") as f:
                local_workflow_json = json.load(f)

            local_workflow = ComfyUIWorkflow(
                id=str(uuid.uuid4()),
                name="Z-Image Local",
                workflowJson=local_workflow_json,
                nodeMappings=ComfyUINodeMappings(
                    positivePromptNodeId="6",
                    positivePromptField="text",
                    negativePromptNodeId="7",
                    negativePromptField="text",
                    widthNodeId="13",
                    widthField="width",
                    heightNodeId="13",
                    heightField="height",
                    samplerNodeId="3",
                    samplerField="sampler_name",
                    stepsField="steps",
                    cfgField="cfg",
                    seedField="seed",
                    batchNodeId="13",
                    batchSizeField="batch_size",
                ),
                defaultParams=ComfyUIWorkflowParams(
                    width=1280,
                    height=960,
                    steps=9,
                    cfg=1.0,
                    samplerName="euler",
                    seed=0,
                    batchSize=1,
                    positivePromptPrefix="",
                    positivePromptSuffix="",
                    negativePromptOverride=None,
                ),
            )
            save_comfyui_workflow(local_workflow)
            logger.info("Created default local workflow")
            active_workflow_id = local_workflow.id
        except Exception as e:
            logger.error(f"Error creating local workflow: {e}")

    # Create online workflow - already in API format
    if online_workflow_path.exists():
        try:
            with open(online_workflow_path, "r", encoding="utf-8") as f:
                online_workflow_json = json.load(f)

            online_workflow = ComfyUIWorkflow(
                id=str(uuid.uuid4()),
                name="Z-Image Online",
                workflowJson=online_workflow_json,
                nodeMappings=ComfyUINodeMappings(
                    positivePromptNodeId="5",
                    positivePromptField="text",
                    negativePromptNodeId="6",
                    negativePromptField="text",
                    widthNodeId="11",
                    widthField="width",
                    heightNodeId="11",
                    heightField="height",
                    samplerNodeId="2",
                    samplerField="sampler_name",
                    stepsField="steps",
                    cfgField="cfg",
                    seedField="seed",
                    batchNodeId="11",
                    batchSizeField="batch_size",
                ),
                defaultParams=ComfyUIWorkflowParams(
                    width=1024,
                    height=1024,
                    steps=50,
                    cfg=2.5,
                    samplerName="res_multistep",
                    seed=0,
                    batchSize=1,
                    positivePromptPrefix="",
                    positivePromptSuffix="",
                    negativePromptOverride=None,
                ),
            )
            save_comfyui_workflow(online_workflow)
            logger.info("Created default online workflow")
            if not active_workflow_id:
                active_workflow_id = online_workflow.id
        except Exception as e:
            logger.error(f"Error creating online workflow: {e}")

    # Set active workflow
    if active_workflow_id:
        config = get_runtime_config()
        comfyui_config = config.get("comfyui", {})
        comfyui_config["activeWorkflowId"] = active_workflow_id
        update_runtime_config({"comfyui": comfyui_config})
