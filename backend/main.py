from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from config import get_settings, load_runtime_config
from api import settings, projects, topics

# Import other routers later as we build them
# from api import topics, writing, research, images, review, formatting


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    load_runtime_config()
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

# Register routers
app.include_router(settings, prefix="/api/settings", tags=["settings"])
app.include_router(projects, prefix="/api/projects", tags=["projects"])
app.include_router(topics, prefix="/api/topics", tags=["topics"])
# Register other routers later
# app.include_router(writing, prefix="/api/writing", tags=["writing"])
# app.include_router(research, prefix="/api/research", tags=["research"])
# app.include_router(images, prefix="/api/images", tags=["images"])
# app.include_router(review, prefix="/api/review", tags=["review"])
# app.include_router(formatting, prefix="/api/formatting", tags=["formatting"])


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
