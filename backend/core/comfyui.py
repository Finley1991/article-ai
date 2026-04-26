"""
ComfyUI Client - AI Image Generation
Supports both local ComfyUI and RunningHub cloud API
"""
import aiohttp
from aiohttp import ClientTimeout
import asyncio
from typing import Optional, Dict, Any
from copy import deepcopy
import uuid
import logging
from pathlib import Path

from config import get_settings, get_runtime_config
from core.storage import get_comfyui_workflow

logger = logging.getLogger(__name__)


class BaseComfyUIClient:
    """Base class for ComfyUI clients"""

    async def check_connection(self) -> bool:
        """Check if connection is available"""
        raise NotImplementedError

    async def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 768,
        steps: int = 9,
        cfg: float = 1.0,
        sampler_name: Optional[str] = "euler",
        seed: int = 0,
        workflow_id: Optional[str] = None,
    ) -> Optional[bytes]:
        """Generate an image and return the bytes"""
        raise NotImplementedError


class LocalComfyUIClient(BaseComfyUIClient):
    """Local ComfyUI client"""

    def __init__(self, api_url: Optional[str] = None):
        settings = get_settings()
        runtime_config = get_runtime_config()

        comfyui_config = runtime_config.get("comfyui", {})
        base_url = comfyui_config.get("base_url", settings.comfyui_base_url)

        self.api_url = api_url or base_url
        self.client_id = str(uuid.uuid4())

    async def check_connection(self) -> bool:
        """Test if ComfyUI is accessible"""
        try:
            url = f"{self.api_url}/system_stats"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Local ComfyUI connection check failed: {e}")
            return False

    async def _queue_prompt(self, workflow: Dict[str, Any]) -> str:
        """Queue a prompt and return prompt_id"""
        url = f"{self.api_url}/prompt"
        payload = {
            "prompt": workflow,
            "client_id": self.client_id
        }
        timeout = ClientTimeout(total=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise Exception(f"ComfyUI API error: {resp.status} - {text}")
                data = await resp.json()
                return data.get("prompt_id")

    async def _get_history(self, prompt_id: str) -> Optional[Dict[str, Any]]:
        """Get history for a prompt_id"""
        url = f"{self.api_url}/history/{prompt_id}"
        timeout = ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get(prompt_id)
                return None

    async def _get_image(self, filename: str, subfolder: str = "", type: str = "output") -> Optional[bytes]:
        """Download generated image"""
        url = f"{self.api_url}/view"
        params = {"filename": filename, "subfolder": subfolder, "type": type}
        timeout = ClientTimeout(total=300, connect=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    return await resp.read()
                logger.error(f"Failed to get image {filename}: status {resp.status}")
                return None

    def _apply_workflow_mappings(
        self,
        workflow: Dict[str, Any],
        mappings: Dict[str, str],
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 768,
        steps: int = 30,
        cfg: float = 7.0,
        sampler_name: Optional[str] = None,
        seed: int = 0,
        params: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Apply parameters to workflow using node mappings"""
        workflow_copy = deepcopy(workflow)

        # Track which parameters are explicitly provided
        apply_steps = False
        apply_cfg = False
        apply_sampler = False

        # Apply workflow default parameters if available
        if params:
            width = params.width
            height = params.height
            steps = params.steps
            apply_steps = True
            cfg = params.cfg
            apply_cfg = True
            if params.samplerName is not None:
                sampler_name = params.samplerName
                apply_sampler = True
            # Only use params.seed if it's not 0 (0 means random)
            if params.seed != 0:
                seed = params.seed

            # Apply prompt prefix/suffix
            prompt = f"{params.positivePromptPrefix}{prompt}{params.positivePromptSuffix}"

            # Apply negative prompt override if set
            if params.negativePromptOverride is not None:
                negative_prompt = params.negativePromptOverride

        if mappings.get("positivePromptNodeId"):
            node = workflow_copy.get(mappings["positivePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["positivePromptField"]] = prompt

        if mappings.get("negativePromptNodeId"):
            node = workflow_copy.get(mappings["negativePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["negativePromptField"]] = negative_prompt

        if mappings.get("widthNodeId"):
            node = workflow_copy.get(mappings["widthNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["widthField"]] = width

        if mappings.get("heightNodeId"):
            node = workflow_copy.get(mappings["heightNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["heightField"]] = height

        if mappings.get("batchNodeId"):
            node = workflow_copy.get(mappings["batchNodeId"], {})
            if "inputs" in node:
                batch_size_field = mappings.get("batchSizeField", "batch_size")
                node["inputs"][batch_size_field] = 1

        # Apply sampler-related parameters - only seed is always applied for reproducibility
        # steps, cfg, sampler_name are only applied if explicitly configured in params
        if mappings.get("samplerNodeId"):
            node = workflow_copy.get(mappings["samplerNodeId"], {})
            if "inputs" in node:
                # Always apply seed for reproducibility/randomization
                seed_field = mappings.get("seedField", "seed")
                node["inputs"][seed_field] = seed
                # Only apply other parameters if explicitly provided
                if apply_steps:
                    steps_field = mappings.get("stepsField", "steps")
                    node["inputs"][steps_field] = steps
                if apply_cfg:
                    cfg_field = mappings.get("cfgField", "cfg")
                    node["inputs"][cfg_field] = cfg
                if apply_sampler and sampler_name is not None:
                    sampler_field = mappings.get("samplerField", "sampler_name")
                    node["inputs"][sampler_field] = sampler_name

        return workflow_copy

    async def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 768,
        steps: int = 9,
        cfg: float = 1.0,
        sampler_name: Optional[str] = "euler",
        seed: int = 0,
        workflow_id: Optional[str] = None,
    ) -> Optional[bytes]:
        """Generate an image and return the bytes"""
        # Get workflow - either specified or active one from settings
        workflow = None
        runtime_config = get_runtime_config()
        comfyui_config = runtime_config.get("comfyui", {})
        active_workflow_id = workflow_id or comfyui_config.get("activeWorkflowId")

        if active_workflow_id:
            workflow = get_comfyui_workflow(active_workflow_id)

        if not workflow:
            raise Exception("No ComfyUI workflow configured. Please upload and activate a workflow in Settings.")

        # Convert to dict formats
        workflow_json = workflow.workflowJson
        mappings = workflow.nodeMappings.model_dump()
        params = workflow.defaultParams

        # Apply parameters
        workflow_json = self._apply_workflow_mappings(
            workflow=workflow_json,
            mappings=mappings,
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            cfg=cfg,
            sampler_name=sampler_name,
            seed=seed,
            params=params,
        )

        logger.info(f"Generating image with seed: {seed}")
        prompt_id = await self._queue_prompt(workflow_json)
        logger.info(f"Queued ComfyUI prompt: {prompt_id}")

        max_wait = 300
        poll_interval = 2.0
        waited = 0.0

        while waited < max_wait:
            history = await self._get_history(prompt_id)
            if history and "outputs" in history:
                outputs = history["outputs"]
                for node_id, node_output in outputs.items():
                    if "images" in node_output and node_output["images"]:
                        img_info = node_output["images"][0]
                        logger.info(f"Downloading image: {img_info['filename']}")
                        img_data = await self._get_image(
                            img_info["filename"],
                            img_info.get("subfolder", ""),
                            img_info.get("type", "output")
                        )
                        if img_data:
                            logger.info(f"Successfully got image data: {len(img_data)} bytes")
                            return img_data
                        else:
                            logger.error(f"Failed to get image data for {img_info}")

            await asyncio.sleep(poll_interval)
            waited += poll_interval

        raise Exception("Timeout waiting for ComfyUI generation")


class RunningHubComfyUIClient(LocalComfyUIClient):
    """RunningHub cloud ComfyUI client using native proxy API"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, workflow_id: Optional[str] = None):
        settings = get_settings()
        runtime_config = get_runtime_config()

        comfyui_config = runtime_config.get("comfyui", {})

        self.api_key = api_key or comfyui_config.get("api_key", settings.runninghub_api_key)
        self.base_url = base_url or comfyui_config.get("base_url", settings.runninghub_base_url)
        self.workflow_id = workflow_id or comfyui_config.get("workflow_id", settings.runninghub_workflow_id)

        if not self.api_key:
            raise ValueError("RunningHub API key is required")

        # Use RunningHub proxy URL - works exactly like local ComfyUI
        # Format: https://www.runninghub.cn/proxy/{api_key}
        proxy_url = f"https://www.runninghub.cn/proxy/{self.api_key}"
        self.api_url = proxy_url
        self.client_id = str(uuid.uuid4())

        logger.info(f"RunningHub client initialized with proxy: {proxy_url}")


class ComfyUIClient(BaseComfyUIClient):
    """Unified ComfyUI client that supports both local and RunningHub"""

    def __init__(self, provider: Optional[str] = None):
        settings = get_settings()
        runtime_config = get_runtime_config()

        comfyui_config = runtime_config.get("comfyui", {})
        self.provider = provider or comfyui_config.get("provider", settings.comfyui_provider)

        if self.provider == "runninghub":
            self._client = RunningHubComfyUIClient()
        else:
            self._client = LocalComfyUIClient()

    async def check_connection(self) -> bool:
        """Check if connection is available"""
        return await self._client.check_connection()

    async def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 768,
        steps: int = 9,
        cfg: float = 1.0,
        sampler_name: Optional[str] = "euler",
        seed: int = 0,
        workflow_id: Optional[str] = None,
    ) -> Optional[bytes]:
        """Generate an image and return the bytes"""
        return await self._client.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            cfg=cfg,
            sampler_name=sampler_name,
            seed=seed,
            workflow_id=workflow_id,
        )


# Singleton instance
_comfyui_client: Optional[ComfyUIClient] = None


def get_comfyui_client() -> ComfyUIClient:
    """Get ComfyUI client singleton"""
    global _comfyui_client
    if _comfyui_client is None:
        _comfyui_client = ComfyUIClient()
    return _comfyui_client


def reset_comfyui_client() -> None:
    """Reset ComfyUI client singleton"""
    global _comfyui_client
    _comfyui_client = None
