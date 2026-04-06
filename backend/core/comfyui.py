"""
ComfyUI Client - AI Image Generation
Copied from novelcomic project and simplified for article-ai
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

logger = logging.getLogger(__name__)


# Default workflow (simple SDXL workflow)
DEFAULT_WORKFLOW = {
    "3": {
        "inputs": {
            "seed": 0,
            "steps": 30,
            "cfg": 7.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "denoise": 1.0,
            "model": ["4", 0],
            "positive": ["6", 0],
            "negative": ["7", 0],
            "latent_image": ["5", 0]
        },
        "class_type": "KSampler"
    },
    "4": {
        "inputs": {
            "ckpt_name": "sd_xl_base_1.0.safetensors"
        },
        "class_type": "CheckpointLoaderSimple"
    },
    "5": {
        "inputs": {
            "width": 1024,
            "height": 1024,
            "batch_size": 1
        },
        "class_type": "EmptyLatentImage"
    },
    "6": {
        "inputs": {
            "text": "",
            "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
    },
    "7": {
        "inputs": {
            "text": "bad anatomy, bad hands",
            "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
    },
    "8": {
        "inputs": {
            "samples": ["3", 0],
            "vae": ["4", 2]
        },
        "class_type": "VAEDecode"
    },
    "9": {
        "inputs": {
            "filename_prefix": "ComfyUI",
            "images": ["8", 0]
        },
        "class_type": "SaveImage"
    }
}

# Node mappings for default workflow
DEFAULT_MAPPINGS = {
    "positivePromptNodeId": "6",
    "positivePromptField": "text",
    "negativePromptNodeId": "7",
    "negativePromptField": "text",
    "widthNodeId": "5",
    "widthField": "width",
    "heightNodeId": "5",
    "heightField": "height",
    "batchNodeId": "5",
    "batchSizeField": "batch_size",
    "samplerNodeId": "3",
    "seedField": "seed",
    "stepsField": "steps",
    "cfgField": "cfg",
    "samplerField": "sampler_name"
}


class ComfyUIClient:
    def __init__(self, api_url: Optional[str] = None):
        settings = get_settings()
        runtime_config = get_runtime_config()

        # Get from runtime config if available, otherwise use env/defaults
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
            logger.error(f"ComfyUI connection check failed: {e}")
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

    def _apply_workflow_params(
        self,
        workflow: Dict[str, Any],
        mappings: Dict[str, str],
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        steps: int = 30,
        cfg: float = 7.0,
        sampler_name: Optional[str] = None,
        seed: int = 0,
    ) -> Dict[str, Any]:
        """Apply parameters to workflow"""
        workflow_copy = deepcopy(workflow)

        if mappings.get("positivePromptNodeId"):
            node = workflow_copy.get(mappings["positivePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["positivePromptField"]] = prompt

        if mappings.get("negativePromptNodeId"):
            node = workflow_copy.get(mappings["negativePromptNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["negativePromptField"]] = negative_prompt or "bad anatomy, bad hands"

        if mappings.get("widthNodeId"):
            node = workflow_copy.get(mappings["widthNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["widthField"]] = width

        if mappings.get("heightNodeId"):
            node = workflow_copy.get(mappings["heightNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["heightField"]] = height

        if mappings.get("samplerNodeId"):
            node = workflow_copy.get(mappings["samplerNodeId"], {})
            if "inputs" in node:
                node["inputs"][mappings["seedField"]] = seed
                node["inputs"][mappings["stepsField"]] = steps
                node["inputs"][mappings["cfgField"]] = cfg
                if sampler_name:
                    node["inputs"][mappings["samplerField"]] = sampler_name

        return workflow_copy

    async def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        steps: int = 30,
        cfg: float = 7.0,
        sampler_name: Optional[str] = None,
        seed: int = 0,
    ) -> Optional[bytes]:
        """Generate an image and return the bytes"""
        workflow_json = self._apply_workflow_params(
            workflow=DEFAULT_WORKFLOW,
            mappings=DEFAULT_MAPPINGS,
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            cfg=cfg,
            sampler_name=sampler_name,
            seed=seed,
        )

        logger.info(f"Generating image with seed: {seed}")
        prompt_id = await self._queue_prompt(workflow_json)
        logger.info(f"Queued ComfyUI prompt: {prompt_id}")

        max_wait = 300  # 5 minutes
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
