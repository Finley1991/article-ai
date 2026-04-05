"""
Topics API - Topic selection and generation endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional

from models.schemas import (
    RSSSource,
    HotTrend,
    TopicCandidate,
    TopicAggregationRequest,
    TopicGenerationRequest,
    TopicSelectionRequest,
    Project,
    ProjectStatus,
)
from core.rss_aggregator import get_rss_aggregator, RSSAggregator
from core.topic_agent import get_topic_agent, TopicAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get RSS aggregator
def get_aggregator() -> RSSAggregator:
    return get_rss_aggregator()


# Dependency to get topic agent
def get_agent() -> TopicAgent:
    return get_topic_agent()


@router.get("/sources", response_model=List[RSSSource])
async def get_sources(
    aggregator: RSSAggregator = Depends(get_aggregator)
):
    """Get all available RSS/hot list sources"""
    return aggregator.get_sources()


@router.post("/aggregate", response_model=List[HotTrend])
async def aggregate_trends(
    request: TopicAggregationRequest,
    aggregator: RSSAggregator = Depends(get_aggregator)
):
    """
    Aggregate hot trends from multiple sources

    Args:
        request: Aggregation request with source IDs and limits

    Returns:
        List of hot trends
    """
    try:
        trends = await aggregator.aggregate_trends(
            source_ids=request.sources,
            limit_per_source=request.limit
        )
        return trends
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to aggregate trends: {str(e)}")


@router.post("/generate", response_model=List[TopicCandidate])
async def generate_topics(
    request: TopicGenerationRequest,
    aggregator: RSSAggregator = Depends(get_aggregator),
    agent: TopicAgent = Depends(get_agent)
):
    """
    Generate article topics using AI

    Args:
        request: Topic generation request with user input and options

    Returns:
        List of topic candidates
    """
    try:
        # Get trends if not provided in request
        trends = request.trends
        if not trends:
            trends = await aggregator.aggregate_trends(limit_per_source=10)

        # Generate topics
        topics = await agent.generate_topics(request, trends)
        return topics

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate topics: {str(e)}")


@router.post("/select")
async def select_topic(
    request: TopicSelectionRequest
):
    """
    Select a topic for a project

    Args:
        request: Topic selection request with project ID and topic

    Returns:
        Updated project
    """
    try:
        # Load project
        project = _load_project(request.project_id)

        # Update project with selected topic
        from models.schemas import TopicInfo
        project.topic = TopicInfo(
            title=request.topic.title,
            description=request.topic.description,
            source="ai_generated",
            score=request.topic.appeal_score
        )
        project.status = ProjectStatus.WRITING

        # Save project
        _save_project(project)

        return {"success": True, "project": project}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to select topic: {str(e)}")
