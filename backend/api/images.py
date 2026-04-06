"""
Images API - Image management endpoints
"""
from fastapi import APIRouter, HTTPException, Depends

from models.schemas import (
    ImageSearchRequest,
    ImageSearchResponse,
    ImageGenerateRequest,
    ImageGenerateResponse,
    SelectImagesRequest,
    ImagesResponse,
    ImageItem,
    ImageSource,
)
from core.image_provider import get_image_provider, ImageProvider
from core.comfyui import get_comfyui_client, ComfyUIClient
from api.projects import _load_project, _save_project

router = APIRouter()


# Dependencies
def get_image_provider_dep() -> ImageProvider:
    return get_image_provider()


def get_comfyui_client_dep() -> ComfyUIClient:
    return get_comfyui_client()


@router.post("/search", response_model=ImageSearchResponse)
async def search_images(
    request: ImageSearchRequest,
    provider: ImageProvider = Depends(get_image_provider_dep)
):
    """
    Search images from configured sources

    Args:
        request: Search request with query and source

    Returns:
        List of image search results
    """
    try:
        print(f"DEBUG: Searching images: query='{request.query}', source={request.source}")

        if request.source == ImageSource.TAVILY:
            results = await provider.search_tavily(request.query, request.num_results)
        elif request.source == ImageSource.UNSPLASH:
            results = await provider.search_unsplash(request.query, request.num_results)
        elif request.source == ImageSource.PEXELS:
            results = await provider.search_pexels(request.query, request.num_results)
        else:
            # "all" or any other value - search all
            results = await provider.search_all(request.query, request.num_results)

        print(f"DEBUG: Found {len(results)} images")
        return {
            "success": True,
            "results": results
        }
    except Exception as e:
        print(f"Error searching images: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/generate", response_model=ImageGenerateResponse)
async def generate_image(
    request: ImageGenerateRequest,
    comfyui: ComfyUIClient = Depends(get_comfyui_client_dep),
    provider: ImageProvider = Depends(get_image_provider_dep)
):
    """
    Generate image using ComfyUI

    Args:
        request: Generation request with prompt and parameters

    Returns:
        Generated image item
    """
    try:
        print(f"DEBUG: Generating image with prompt: {request.prompt[:50]}...")

        # Check ComfyUI connection first
        connected = await comfyui.check_connection()
        if not connected:
            raise Exception("ComfyUI not connected. Please check if ComfyUI is running.")

        # Generate image
        image_data = await comfyui.generate_image(
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            steps=request.steps,
            cfg=request.cfg,
            sampler_name=request.sampler_name,
            seed=request.seed,
        )

        if not image_data:
            raise Exception("Failed to generate image")

        # Save image locally
        image_item = await provider.save_generated_image(
            image_data=image_data,
            project_id=request.project_id,
            prompt=request.prompt
        )

        print(f"DEBUG: Generated image saved: {image_item.url}")
        return {
            "success": True,
            "image": image_item
        }
    except Exception as e:
        print(f"Error generating image: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@router.get("/{project_id}", response_model=ImagesResponse)
async def get_project_images(project_id: str):
    """
    Get all images for a project

    Args:
        project_id: Project ID

    Returns:
        List of images in the project
    """
    try:
        project = _load_project(project_id)
        return {
            "success": True,
            "images": project.images
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting images: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get images: {str(e)}")


@router.post("/select")
async def select_images(request: SelectImagesRequest):
    """
    Save images to project and optionally mark as selected

    Args:
        request: Select request with images

    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)

        # Add images to project, avoid duplicates
        existing_urls = {img.url for img in project.images if img.url}

        for img in request.images:
            if img.url and img.url in existing_urls:
                continue  # Skip duplicates
            img.selected = request.mark_as_selected
            project.images.append(img)
            if img.url:
                existing_urls.add(img.url)

        # Update project
        import datetime
        project.updated_at = datetime.datetime.now()
        _save_project(project)

        return {
            "success": True,
            "project": project
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error selecting images: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Select failed: {str(e)}")


@router.delete("/{project_id}/{image_id}")
async def delete_image(project_id: str, image_id: str):
    """
    Delete an image from a project

    Args:
        project_id: Project ID
        image_id: Image ID to delete

    Returns:
        Success status
    """
    try:
        project = _load_project(project_id)

        # Remove image
        new_images = [img for img in project.images if img.id != image_id]

        if len(new_images) == len(project.images):
            raise HTTPException(status_code=404, detail="Image not found")

        project.images = new_images

        # Update project
        import datetime
        project.updated_at = datetime.datetime.now()
        _save_project(project)

        return {
            "success": True
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting image: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")
