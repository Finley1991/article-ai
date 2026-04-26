from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
import uvicorn

from config import get_settings, initialize_workflows
from api import settings, projects, topics, writing, research, images, review, prompts, lazy_writer, comfyui_workflows


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    initialize_workflows()
    yield
    # Shutdown


settings_obj = get_settings()

app = FastAPI(
    title="Article-AI API",
    description="微信公众号自动化写稿平台 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings_obj.frontend_url, "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for images
images_path = settings_obj.data_dir / "images"
images_path.mkdir(parents=True, exist_ok=True)
app.mount("/api/images/static", StaticFiles(directory=str(images_path)), name="images")

# Register routers
app.include_router(settings, prefix="/api/settings", tags=["settings"])
app.include_router(projects, prefix="/api/projects", tags=["projects"])
app.include_router(topics, prefix="/api/topics", tags=["topics"])
app.include_router(writing, prefix="/api/writing", tags=["writing"])
app.include_router(research, prefix="/api/research", tags=["research"])
app.include_router(images, prefix="/api/images", tags=["images"])
app.include_router(review, prefix="/api/review", tags=["review"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
app.include_router(lazy_writer.router, prefix="/api/lazy-writer", tags=["lazy-writer"])
app.include_router(comfyui_workflows.router, prefix="/api/comfyui-workflows", tags=["comfyui-workflows"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "article-ai"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings_obj.backend_host,
        port=settings_obj.backend_port,
        reload=True,
    )
