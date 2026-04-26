"""API routes for ComfyUI workflow management"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
import json

from models.schemas import (
    ComfyUIWorkflow,
    ComfyUIWorkflowParams,
    ComfyUINodeMappings,
    ComfyUINodeInfo,
    CreateComfyUIWorkflowRequest,
    UpdateComfyUIWorkflowRequest,
    SetActiveWorkflowRequest,
)
from core.storage import (
    get_comfyui_workflow,
    list_comfyui_workflows,
    save_comfyui_workflow,
    delete_comfyui_workflow,
    get_runtime_config,
    update_runtime_config,
)

router = APIRouter()


@router.get("", response_model=List[ComfyUIWorkflow])
async def get_workflows():
    """Get all ComfyUI workflows"""
    return list_comfyui_workflows()


@router.get("/{workflow_id}", response_model=Optional[ComfyUIWorkflow])
async def get_workflow(workflow_id: str):
    """Get a specific workflow by ID"""
    workflow = get_comfyui_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


@router.post("", response_model=ComfyUIWorkflow)
async def create_workflow(request: CreateComfyUIWorkflowRequest):
    """Create a new ComfyUI workflow"""
    workflow = ComfyUIWorkflow(
        id=str(uuid.uuid4()),
        name=request.name,
        workflowJson=request.workflowJson,
        nodeMappings=ComfyUINodeMappings(),
        defaultParams=ComfyUIWorkflowParams(),
    )
    save_comfyui_workflow(workflow)
    return workflow


@router.put("/{workflow_id}", response_model=ComfyUIWorkflow)
async def update_workflow(workflow_id: str, request: UpdateComfyUIWorkflowRequest):
    """Update a workflow"""
    workflow = get_comfyui_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    if request.name is not None:
        workflow.name = request.name
    if request.nodeMappings is not None:
        workflow.nodeMappings = request.nodeMappings
    if request.defaultParams is not None:
        workflow.defaultParams = request.defaultParams

    workflow.createdAt = datetime.now()
    save_comfyui_workflow(workflow)
    return workflow


@router.delete("/{workflow_id}")
async def delete_workflow_endpoint(workflow_id: str):
    """Delete a workflow"""
    success = delete_comfyui_workflow(workflow_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # If this was the active workflow, clear it
    config = get_runtime_config()
    comfyui_config = config.get("comfyui", {})
    if comfyui_config.get("activeWorkflowId") == workflow_id:
        comfyui_config["activeWorkflowId"] = None
        update_runtime_config({"comfyui": comfyui_config})

    return {"success": True}


@router.post("/set-active")
async def set_active_workflow(request: SetActiveWorkflowRequest):
    """Set the active ComfyUI workflow"""
    workflow = get_comfyui_workflow(request.workflowId)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    config = get_runtime_config()
    comfyui_config = config.get("comfyui", {})
    comfyui_config["activeWorkflowId"] = request.workflowId
    update_runtime_config({"comfyui": comfyui_config})

    # Reset client to pick up new workflow
    from core.comfyui import reset_comfyui_client
    reset_comfyui_client()

    return {"success": True}


@router.get("/{workflow_id}/node-info", response_model=List[ComfyUINodeInfo])
async def get_workflow_node_info(workflow_id: str):
    """Get node information from a workflow for mapping configuration"""
    workflow = get_comfyui_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    node_infos = []
    for node_id, node_data in workflow.workflowJson.items():
        class_type = node_data.get("class_type", "")
        title = node_data.get("_meta", {}).get("title", class_type)

        # Collect input fields
        fields = []
        inputs = node_data.get("inputs", {})
        for field_name, value in inputs.items():
            # Skip connected inputs (those with [node_id, slot] format)
            if not isinstance(value, list):
                fields.append(field_name)

        node_infos.append(ComfyUINodeInfo(
            id=node_id,
            classType=class_type,
            title=title,
            fields=fields,
        ))

    return node_infos


@router.post("/parse-ui-workflow")
async def parse_ui_workflow(ui_workflow: Dict[str, Any]):
    """Parse a UI format workflow (from ComfyUI web UI) to API format"""
    try:
        api_workflow = {}
        node_types = {}

        if "nodes" in ui_workflow:
            for node in ui_workflow["nodes"]:
                node_id = str(node["id"])
                class_type = node.get("type", "")
                widgets_values = node.get("widgets_values", [])
                node_types[node_id] = class_type

                node_data = {"class_type": class_type, "inputs": {}}

                # Handle widgets based on node type
                if class_type == "KSampler":
                    # KSampler has widgets: seed, randomize, steps, cfg, sampler_name, scheduler, denoise
                    if len(widgets_values) >= 7:
                        node_data["inputs"] = {
                            "seed": widgets_values[0],
                            "steps": widgets_values[2],
                            "cfg": widgets_values[3],
                            "sampler_name": widgets_values[4],
                            "scheduler": widgets_values[5],
                            "denoise": widgets_values[6],
                        }
                elif class_type == "CLIPTextEncode":
                    if widgets_values:
                        node_data["inputs"] = {"text": widgets_values[0]}
                elif class_type == "EmptySD3LatentImage":
                    if len(widgets_values) >= 3:
                        node_data["inputs"] = {
                            "width": widgets_values[0],
                            "height": widgets_values[1],
                            "batch_size": widgets_values[2],
                        }
                elif class_type == "VAELoader":
                    if widgets_values:
                        node_data["inputs"] = {"vae_name": widgets_values[0]}
                elif class_type == "CLIPLoader":
                    if len(widgets_values) >= 3:
                        node_data["inputs"] = {
                            "clip_name": widgets_values[0],
                            "type": widgets_values[1],
                            "device": widgets_values[2],
                        }
                elif class_type == "UNetLoader":
                    if len(widgets_values) >= 2:
                        node_data["inputs"] = {
                            "unet_name": widgets_values[0],
                            "weight_dtype": widgets_values[1],
                        }
                elif class_type == "ModelSamplingAuraFlow":
                    if widgets_values:
                        node_data["inputs"] = {"shift": widgets_values[0]}
                elif class_type == "SaveImage":
                    if widgets_values:
                        node_data["inputs"] = {"filename_prefix": widgets_values[0]}
                elif class_type == "VAEDecode":
                    node_data["inputs"] = {}

                api_workflow[node_id] = node_data

            # Now handle connections from "links"
            if "links" in ui_workflow:
                for link in ui_workflow["links"]:
                    link_id, source_node, source_slot, target_node, target_slot, link_type = link

                    target_node_str = str(target_node)
                    if target_node_str in api_workflow:
                        source_node_str = str(source_node)

                        # Map target_slot to input name based on node type
                        class_type = node_types.get(target_node_str, "")
                        input_name = None
                        if class_type == "KSampler":
                            if target_slot == 0:
                                input_name = "model"
                            elif target_slot == 1:
                                input_name = "positive"
                            elif target_slot == 2:
                                input_name = "negative"
                            elif target_slot == 3:
                                input_name = "latent_image"
                        elif class_type == "CLIPTextEncode":
                            if target_slot == 0:
                                input_name = "clip"
                        elif class_type == "VAEDecode":
                            if target_slot == 0:
                                input_name = "samples"
                            elif target_slot == 1:
                                input_name = "vae"
                        elif class_type == "SaveImage":
                            if target_slot == 0:
                                input_name = "images"
                        elif class_type == "ModelSamplingAuraFlow":
                            if target_slot == 0:
                                input_name = "model"

                        if input_name:
                            api_workflow[target_node_str]["inputs"][input_name] = [source_node_str, 0]

        # Find suggested node mappings
        positive_node = None
        negative_node = None
        latent_node = None
        sampler_node = None

        if "nodes" in ui_workflow:
            for node in ui_workflow["nodes"]:
                node_type = node.get("type", "")
                if node_type == "CLIPTextEncode":
                    widgets = node.get("widgets_values", [])
                    if widgets and len(widgets) > 0:
                        text = str(widgets[0])
                        if "低" in text or "模糊" in text or "bad" in text.lower():
                            negative_node = str(node["id"])
                        else:
                            positive_node = str(node["id"])
                elif node_type == "EmptySD3LatentImage":
                    latent_node = str(node["id"])
                elif node_type == "KSampler":
                    sampler_node = str(node["id"])

        suggested_mappings = {
            "positivePromptNodeId": positive_node,
            "negativePromptNodeId": negative_node,
            "widthNodeId": latent_node,
            "heightNodeId": latent_node,
            "samplerNodeId": sampler_node,
            "batchNodeId": latent_node,
        }

        return {
            "apiWorkflow": api_workflow,
            "suggestedMappings": suggested_mappings,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse workflow: {e}")
