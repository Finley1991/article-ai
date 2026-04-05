from fastapi import APIRouter

# Create placeholder routers
router = APIRouter()

# We'll create the actual router modules (settings.py, projects.py) in later tasks
# For now, just create empty routers to avoid import errors in main.py
settings = APIRouter()
projects = APIRouter()
