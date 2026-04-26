from fastapi import APIRouter, HTTPException
from models.schemas import (
    Settings,
    LLMConfig,
    ComfyUIConfig,
    TavilyConfig,
    ImageAPIConfig,
    TestConnectionRequest,
    TestConnectionResponse,
    ComfyUIProvider,
)
from config import (
    get_settings,
    get_runtime_config,
    update_runtime_config,
)
from core.llm_client import LLMClient, LLMConfig as LLMConfigInternal, LLMProvider

router = APIRouter()


def _merge_settings() -> Settings:
    """Merge default settings with runtime config"""
    settings = get_settings()
    runtime_config = get_runtime_config()

    result = Settings()

    # Merge LLM settings
    llm_runtime = runtime_config.get("llm", {})
    result.llm = LLMConfig(
        provider=LLMProvider(llm_runtime.get("provider", settings.llm_provider)),
        base_url=llm_runtime.get("base_url", settings.llm_base_url),
        api_key=llm_runtime.get("api_key", settings.llm_api_key),
        model=llm_runtime.get("model", settings.llm_model),
        proxy=llm_runtime.get("proxy", settings.llm_proxy),
    )

    # Merge ComfyUI settings
    comfyui_runtime = runtime_config.get("comfyui", {})
    result.comfyui = ComfyUIConfig(
        provider=ComfyUIProvider(comfyui_runtime.get("provider", settings.comfyui_provider)),
        base_url=comfyui_runtime.get("base_url", settings.comfyui_base_url),
        api_key=comfyui_runtime.get("api_key", settings.runninghub_api_key),
        workflow_id=comfyui_runtime.get("workflow_id", settings.runninghub_workflow_id),
        activeWorkflowId=comfyui_runtime.get("activeWorkflowId", None),
    )

    # Merge Tavily settings
    tavily_runtime = runtime_config.get("tavily", {})
    result.tavily = TavilyConfig(
        api_key=tavily_runtime.get("api_key", settings.tavily_api_key),
    )

    # Merge Image API settings
    image_apis_runtime = runtime_config.get("image_apis", {})
    result.image_apis = ImageAPIConfig(
        unsplash_access_key=image_apis_runtime.get(
            "unsplash_access_key", settings.unsplash_access_key
        ),
        pexels_api_key=image_apis_runtime.get(
            "pexels_api_key", settings.pexels_api_key
        ),
    )

    return result


@router.get("", response_model=Settings)
async def get_settings_endpoint():
    """Get current settings"""
    return _merge_settings()


@router.put("", response_model=Settings)
async def update_settings_endpoint(settings: Settings):
    """Update settings"""
    from core.comfyui import reset_comfyui_client
    from core.llm_client import reset_llm_client

    update_runtime_config({
        "llm": {
            "provider": settings.llm.provider.value,
            "base_url": settings.llm.base_url,
            "api_key": settings.llm.api_key,
            "model": settings.llm.model,
            "proxy": settings.llm.proxy,
        },
        "comfyui": {
            "provider": settings.comfyui.provider.value,
            "base_url": settings.comfyui.base_url,
            "api_key": settings.comfyui.api_key,
            "workflow_id": settings.comfyui.workflow_id,
            "activeWorkflowId": settings.comfyui.activeWorkflowId,
        },
        "tavily": {
            "api_key": settings.tavily.api_key,
        },
        "image_apis": {
            "unsplash_access_key": settings.image_apis.unsplash_access_key,
            "pexels_api_key": settings.image_apis.pexels_api_key,
        },
    })

    # Reset clients to use new settings
    reset_comfyui_client()
    reset_llm_client()

    return _merge_settings()


@router.post("/test-llm", response_model=TestConnectionResponse)
async def test_llm_connection(request: TestConnectionRequest):
    """Test LLM connection"""
    try:
        config = LLMConfigInternal(
            provider=LLMProvider(request.config.provider.value),
            base_url=request.config.base_url,
            api_key=request.config.api_key,
            model=request.config.model,
            proxy=request.config.proxy,
        )
        client = LLMClient(config)
        success, message = await client.test_connection()
        return TestConnectionResponse(success=success, message=message)
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))


@router.post("/test-comfyui", response_model=TestConnectionResponse)
async def test_comfyui_connection():
    """Test ComfyUI connection (local or RunningHub)"""
    from core.comfyui import get_comfyui_client, reset_comfyui_client

    settings = _merge_settings()
    try:
        # Reset client to use current settings
        reset_comfyui_client()
        # Test connection using the client
        client = get_comfyui_client()
        success = await client.check_connection()
        if success:
            return TestConnectionResponse(
                success=True, message=f"ComfyUI ({settings.comfyui.provider.value}) connection successful"
            )
        else:
            return TestConnectionResponse(
                success=False, message=f"ComfyUI ({settings.comfyui.provider.value}) connection failed"
            )
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))


@router.post("/test-tavily", response_model=TestConnectionResponse)
async def test_tavily_connection():
    """Test Tavily API connection"""
    import aiohttp

    settings = _merge_settings()
    if not settings.tavily.api_key:
        return TestConnectionResponse(success=False, message="Tavily API key not configured")

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            url = "https://api.tavily.com/search"
            payload = {
                "api_key": settings.tavily.api_key,
                "query": "test",
                "search_depth": "basic",
                "max_results": 1,
            }
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    return TestConnectionResponse(
                        success=True, message="Tavily API connection successful"
                    )
                else:
                    text = await response.text()
                    return TestConnectionResponse(
                        success=False, message=f"Tavily API returned status {response.status}: {text}"
                    )
    except Exception as e:
        return TestConnectionResponse(success=False, message=str(e))
