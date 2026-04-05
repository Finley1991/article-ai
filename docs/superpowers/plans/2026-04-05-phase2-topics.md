# Phase 2: Topic Selection Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the topic selection module with RSS/hot list aggregation, user input, and AI-powered topic generation.

**Architecture:** Build a modular topic system with RSS feed parsing, hot trend aggregation, and LLM-based topic generation. The module will expose REST API endpoints for the frontend to call.

**Tech Stack:** FastAPI, Pydantic, feedparser, aiohttp, LLM client (existing)

---

## Prerequisites

- Phase 1 completed: Backend and frontend scaffolding is in place
- Reference: `article-ai/docs/superpowers/specs/2026-04-05-article-ai-design.md`
- Existing files to build upon:
  - `backend/core/llm_client.py` - LLM client
  - `backend/models/schemas.py` - Data models
  - `backend/main.py` - FastAPI entry point

---

## Task 1: Add Topic Schemas to models/schemas.py

**Files:**
- Modify: `article-ai/backend/models/schemas.py`

### Step 1.1: Add topic-related schemas

Add the following schemas to `article-ai/backend/models/schemas.py`, after the existing schemas but before the Project schemas:

```python
# ============== Topic Schemas ==============

class RSSSource(BaseModel):
    id: str
    name: str
    url: str
    enabled: bool = True
    source_type: str = "rss"  # "rss", "hot_list", "custom"


class HotTrend(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    source: str
    url: Optional[str] = None
    score: Optional[float] = None
    description: Optional[str] = None
    published_at: Optional[datetime] = None


class TopicCandidate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    angle: str  # The angle/perspective for this topic
    appeal_score: float = 0.0  # 0-100, how appealing this topic is
    reason: str = ""  # Why this topic is good
    tags: List[str] = Field(default_factory=list)


class TopicAggregationRequest(BaseModel):
    sources: Optional[List[str]] = None  # List of source IDs to use, None = all enabled
    limit: int = 20  # Max trends per source


class TopicGenerationRequest(BaseModel):
    project_id: str
    user_input: str = ""  # User's keywords/interest direction
    trends: Optional[List[HotTrend]] = None  # Trends to use (if None, will aggregate)
    num_topics: int = 10  # Number of topics to generate
    style: Optional[str] = None  # Optional: "deep_analysis", "light_entertainment", "tutorial", etc.


class TopicSelectionRequest(BaseModel):
    project_id: str
    topic: TopicCandidate
```

---

## Task 2: Implement RSS Aggregator Core

**Files:**
- Create: `article-ai/backend/core/rss_aggregator.py`

### Step 2.1: Create RSS aggregator core

```python
"""
RSS and Hot Trend Aggregator
Aggregates trends from various RSS feeds and hot lists
"""
import feedparser
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from models.schemas import RSSSource, HotTrend


# Default RSS sources - popular Chinese tech/social hot lists
DEFAULT_SOURCES: List[RSSSource] = [
    RSSSource(
        id="zhihu_hot",
        name="知乎热榜",
        url="https://www.zhihu.com/rss",
        enabled=True,
        source_type="hot_list"
    ),
    RSSSource(
        id="weibo_hot",
        name="微博热搜",
        url="https://weibo.com/hot/search",
        enabled=True,
        source_type="hot_list"
    ),
    RSSSource(
        id="36kr",
        name="36氪",
        url="https://36kr.com/feed",
        enabled=True,
        source_type="rss"
    ),
    RSSSource(
        id="techcrunch_cn",
        name="TechCrunch 中文",
        url="https://techcrunch.cn/feed/",
        enabled=True,
        source_type="rss"
    ),
]


class RSSAggregator:
    def __init__(self):
        self._sources: Dict[str, RSSSource] = {s.id: s for s in DEFAULT_SOURCES}

    def get_sources(self) -> List[RSSSource]:
        """Get all available sources"""
        return list(self._sources.values())

    def get_source(self, source_id: str) -> Optional[RSSSource]:
        """Get a specific source by ID"""
        return self._sources.get(source_id)

    async def _parse_rss_feed(self, source: RSSSource) -> List[HotTrend]:
        """Parse a single RSS feed"""
        trends: List[HotTrend] = []

        try:
            # Use feedparser to parse the feed
            feed = feedparser.parse(source.url)

            for entry in feed.entries[:20]:  # Limit to 20 entries
                # Parse published date if available
                published_at = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    try:
                        published_at = datetime(*entry.published_parsed[:6])
                    except (ValueError, TypeError):
                        pass

                # Get description/summary
                description = ""
                if hasattr(entry, 'summary'):
                    description = entry.summary
                elif hasattr(entry, 'description'):
                    description = entry.description

                # Get URL
                url = getattr(entry, 'link', None)

                trend = HotTrend(
                    id=str(uuid.uuid4()),
                    title=getattr(entry, 'title', 'Untitled'),
                    source=source.name,
                    url=url,
                    score=None,
                    description=description[:200] if description else None,
                    published_at=published_at
                )
                trends.append(trend)

        except Exception as e:
            print(f"Error parsing RSS feed {source.name}: {e}")

        return trends

    async def _fetch_hot_list(self, source: RSSSource) -> List[HotTrend]:
        """Fetch from a hot list (non-RSS) - placeholder implementation"""
        # For now, return empty - these would need custom scrapers
        # In a real implementation, you'd add scrapers for each hot list
        return []

    async def aggregate_trends(
        self,
        source_ids: Optional[List[str]] = None,
        limit_per_source: int = 20
    ) -> List[HotTrend]:
        """
        Aggregate trends from multiple sources

        Args:
            source_ids: List of source IDs to use, None = all enabled sources
            limit_per_source: Maximum trends per source

        Returns:
            List of hot trends, sorted by relevance (newest first)
        """
        all_trends: List[HotTrend] = []

        # Determine which sources to use
        sources_to_use: List[RSSSource] = []
        if source_ids:
            for sid in source_ids:
                source = self._sources.get(sid)
                if source and source.enabled:
                    sources_to_use.append(source)
        else:
            sources_to_use = [s for s in self._sources.values() if s.enabled]

        # Fetch from all sources in parallel
        tasks = []
        for source in sources_to_use:
            if source.source_type == "rss":
                tasks.append(self._parse_rss_feed(source))
            else:
                tasks.append(self._fetch_hot_list(source))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        for result in results:
            if isinstance(result, list):
                all_trends.extend(result[:limit_per_source])

        # Sort by published date (newest first)
        all_trends.sort(
            key=lambda t: t.published_at or datetime.min,
            reverse=True
        )

        return all_trends


# Singleton instance
_aggregator: Optional[RSSAggregator] = None


def get_rss_aggregator() -> RSSAggregator:
    """Get the RSS aggregator singleton"""
    global _aggregator
    if _aggregator is None:
        _aggregator = RSSAggregator()
    return _aggregator
```

---

## Task 3: Implement Topic Agent (AI Topic Generation)

**Files:**
- Create: `article-ai/backend/core/topic_agent.py`

### Step 3.1: Create topic agent core

```python
"""
Topic Agent - AI-powered topic generation
Uses LLM to generate compelling article topics based on trends and user input
"""
import json
from typing import List, Optional
import uuid

from models.schemas import (
    HotTrend,
    TopicCandidate,
    TopicGenerationRequest,
)
from core.llm_client import get_llm_client, Message


TOPIC_GENERATION_PROMPT = """你是一个专业的微信公众号选题专家。你的任务是根据提供的热点趋势和用户输入，生成吸引人的公众号文章选题。

## 输入信息
{input_context}

## 要求
1. 生成 {num_topics} 个选题
2. 每个选题需要包含：
   - 标题：吸引人的文章标题，20-30字左右
   - 简述：100字左右的选题描述
   - 角度：这个选题的独特视角或切入点
   - 吸引力评分：0-100分，评估这个选题的吸引力
   - 理由：为什么这个选题会吸引读者
   - 标签：3-5个相关标签

3. 选题风格：{style}
4. 结合热点趋势和用户输入，创造有独特视角的选题
5. 避免过于同质化的内容，追求差异化

请以JSON格式返回，格式如下：
{{
    "topics": [
        {{
            "title": "选题标题",
            "description": "选题描述",
            "angle": "独特角度",
            "appeal_score": 85,
            "reason": "选题理由",
            "tags": ["标签1", "标签2", "标签3"]
        }}
    ]
}}
"""


class TopicAgent:
    def __init__(self):
        self.llm_client = get_llm_client()

    def _build_context(
        self,
        user_input: str,
        trends: Optional[List[HotTrend]] = None
    ) -> str:
        """Build the context string for the LLM"""
        parts = []

        if user_input:
            parts.append(f"## 用户输入方向\n{user_input}\n")

        if trends:
            parts.append("## 热点趋势\n")
            for i, trend in enumerate(trends[:10], 1):
                parts.append(f"{i}. {trend.title}")
                if trend.description:
                    parts.append(f"   {trend.description}")
                if trend.source:
                    parts.append(f"   来源: {trend.source}")
                parts.append("")

        return "\n".join(parts)

    def _parse_llm_response(self, response: str) -> List[TopicCandidate]:
        """Parse the LLM response into TopicCandidate objects"""
        try:
            # Try to find JSON in the response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)

                topics = []
                for topic_data in data.get("topics", []):
                    topic = TopicCandidate(
                        id=str(uuid.uuid4()),
                        title=topic_data.get("title", ""),
                        description=topic_data.get("description", ""),
                        angle=topic_data.get("angle", ""),
                        appeal_score=float(topic_data.get("appeal_score", 0)),
                        reason=topic_data.get("reason", ""),
                        tags=topic_data.get("tags", [])
                    )
                    topics.append(topic)

                return topics
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"Error parsing LLM response: {e}")
            print(f"Response was: {response}")

        # Fallback: return empty list
        return []

    async def generate_topics(
        self,
        request: TopicGenerationRequest,
        trends: Optional[List[HotTrend]] = None
    ) -> List[TopicCandidate]:
        """
        Generate article topics using LLM

        Args:
            request: Topic generation request
            trends: Optional pre-fetched hot trends

        Returns:
            List of topic candidates
        """
        # Build context
        context = self._build_context(request.user_input, trends)

        # Determine style
        style_map = {
            "deep_analysis": "深度分析、有洞察力",
            "light_entertainment": "轻松娱乐、有趣好玩",
            "tutorial": "干货教程、实用指南",
            "news": "新闻资讯、及时准确",
            "story": "故事化叙述、引人入胜",
        }
        style = style_map.get(request.style, "平衡深度和可读性，适合微信公众号读者")

        # Build prompt
        prompt = TOPIC_GENERATION_PROMPT.format(
            input_context=context,
            num_topics=request.num_topics,
            style=style
        )

        # Call LLM
        messages = [
            Message(role="system", content="你是一个专业的微信公众号选题专家。"),
            Message(role="user", content=prompt)
        ]

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=2000
            )

            # Parse response
            topics = self._parse_llm_response(response)

            # If parsing failed or no topics, return fallback topics
            if not topics:
                topics = [
                    TopicCandidate(
                        id=str(uuid.uuid4()),
                        title="AI解析：当前热点话题深度分析",
                        description="结合最新热点，从多个角度进行深度分析，为读者提供有价值的洞察。",
                        angle="多维度深度解析",
                        appeal_score=75.0,
                        reason="热点话题天然具有吸引力，深度分析能满足读者的求知欲",
                        tags=["热点", "深度分析", "AI"]
                    )
                ] * request.num_topics

            return topics

        except Exception as e:
            print(f"Error generating topics: {e}")
            # Return fallback topics
            return [
                TopicCandidate(
                    id=str(uuid.uuid4()),
                    title=f"选题生成失败 - 备用选题 {i+1}",
                    description="由于系统问题，选题生成失败。请稍后重试或手动输入选题。",
                    angle="备用",
                    appeal_score=50.0,
                    reason="备用选题",
                    tags=["备用"]
                )
                for i in range(request.num_topics)
            ]


# Singleton instance
_topic_agent: Optional[TopicAgent] = None


def get_topic_agent() -> TopicAgent:
    """Get the topic agent singleton"""
    global _topic_agent
    if _topic_agent is None:
        _topic_agent = TopicAgent()
    return _topic_agent
```

---

## Task 4: Create Topics API Router

**Files:**
- Create: `article-ai/backend/api/topics.py`
- Modify: `article-ai/backend/api/__init__.py`
- Modify: `article-ai/backend/main.py`

### Step 4.1: Create topics.py API router

```python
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
```

### Step 4.2: Update api/__init__.py

Add this line to `article-ai/backend/api/__init__.py`:

```python
from .topics import router as topics
```

So the full file becomes:

```python
from .settings import router as settings
from .projects import router as projects
from .topics import router as topics
```

### Step 4.3: Update main.py to register topics router

In `article-ai/backend/main.py`, uncomment the topics router line and update the import:

First, update the imports:

```python
from api import settings, projects, topics
```

Then update the router registration:

```python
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
```

---

## Task 5: Add Topic Types to Frontend

**Files:**
- Modify: `article-ai/frontend/src/types/index.ts`
- Modify: `article-ai/frontend/src/services/api.ts`

### Step 5.1: Add topic types to types/index.ts

Add these types to `article-ai/frontend/src/types/index.ts`:

```typescript
export interface RSSSource {
  id: string;
  name: string;
  url: string;
  enabled: boolean;
  source_type: string;
}

export interface HotTrend {
  id: string;
  title: string;
  source: string;
  url?: string;
  score?: number;
  description?: string;
  published_at?: string;
}

export interface TopicCandidate {
  id: string;
  title: string;
  description: string;
  angle: string;
  appeal_score: number;
  reason: string;
  tags: string[];
}

export interface TopicAggregationRequest {
  sources?: string[];
  limit: number;
}

export interface TopicGenerationRequest {
  project_id: string;
  user_input: string;
  trends?: HotTrend[];
  num_topics: number;
  style?: string;
}

export interface TopicSelectionRequest {
  project_id: string;
  topic: TopicCandidate;
}
```

### Step 5.2: Add topic API methods to services/api.ts

Add these methods to `article-ai/frontend/src/services/api.ts`:

First, update the import to include the new types:

```typescript
import type {
  Settings,
  TestConnectionResponse,
  Project,
  ProjectCreate,
  ProjectUpdate,
  LLMConfig,
  RSSSource,
  HotTrend,
  TopicCandidate,
  TopicAggregationRequest,
  TopicGenerationRequest,
  TopicSelectionRequest,
} from '../types';
```

Then add these API methods at the end of the file:

```typescript
// Topics API
export const getRSSSources = async (): Promise<RSSSource[]> => {
  const response = await api.get('/topics/sources');
  return response.data;
};

export const aggregateTrends = async (data: TopicAggregationRequest): Promise<HotTrend[]> => {
  const response = await api.post('/topics/aggregate', data);
  return response.data;
};

export const generateTopics = async (data: TopicGenerationRequest): Promise<TopicCandidate[]> => {
  const response = await api.post('/topics/generate', data);
  return response.data;
};

export const selectTopic = async (data: TopicSelectionRequest): Promise<{ success: boolean; project: Project }> => {
  const response = await api.post('/topics/select', data);
  return response.data;
};
```

---

## Task 6: Create Topic Selection Page

**Files:**
- Create: `article-ai/frontend/src/pages/TopicSelector.tsx`
- Modify: `article-ai/frontend/src/App.tsx`
- Modify: `article-ai/frontend/src/pages/ProjectEditor.tsx`

### Step 6.1: Create TopicSelector.tsx

```typescript
import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, TrendingUp, Sparkles, Check, Loader2 } from 'lucide-react';
import { getProject, updateProject } from '../services/api';
import { getRSSSources, aggregateTrends, generateTopics, selectTopic } from '../services/api';
import type { Project, RSSSource, HotTrend, TopicCandidate, ProjectStatus } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

const styleOptions = [
  { value: 'deep_analysis', label: '深度分析' },
  { value: 'light_entertainment', label: '轻松娱乐' },
  { value: 'tutorial', label: '干货教程' },
  { value: 'news', label: '新闻资讯' },
  { value: 'story', label: '故事化' },
];

export default function TopicSelector() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [sources, setSources] = useState<RSSSource[]>([]);
  const [trends, setTrends] = useState<HotTrend[]>([]);
  const [topics, setTopics] = useState<TopicCandidate[]>([]);
  const [userInput, setUserInput] = useState('');
  const [selectedStyle, setSelectedStyle] = useState<string>('');
  const [loadingTrends, setLoadingTrends] = useState(false);
  const [generatingTopics, setGeneratingTopics] = useState(false);
  const [selectingTopic, setSelectingTopic] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadData(id);
    }
  }, [id]);

  const loadData = async (projectId: string) => {
    try {
      const [projectData, sourcesData] = await Promise.all([
        getProject(projectId),
        getRSSSources(),
      ]);
      setProject(projectData);
      setSources(sourcesData);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadTrends = async () => {
    setLoadingTrends(true);
    try {
      const data = await aggregateTrends({ limit: 20 });
      setTrends(data);
    } catch (error) {
      console.error('Failed to load trends:', error);
      alert('加载热点失败');
    } finally {
      setLoadingTrends(false);
    }
  };

  const handleGenerateTopics = async () => {
    if (!project) return;

    setGeneratingTopics(true);
    try {
      const data = await generateTopics({
        project_id: project.id,
        user_input: userInput,
        trends: trends.length > 0 ? trends : undefined,
        num_topics: 10,
        style: selectedStyle || undefined,
      });
      setTopics(data);
    } catch (error) {
      console.error('Failed to generate topics:', error);
      alert('生成选题失败');
    } finally {
      setGeneratingTopics(false);
    }
  };

  const handleSelectTopic = async (topic: TopicCandidate) => {
    if (!project) return;

    setSelectingTopic(topic.id);
    try {
      const result = await selectTopic({
        project_id: project.id,
        topic,
      });
      setProject(result.project);
      alert('选题已确认！');
      navigate(`/projects/${project.id}`);
    } catch (error) {
      console.error('Failed to select topic:', error);
      alert('确认选题失败');
    } finally {
      setSelectingTopic(null);
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">项目不存在</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate(`/projects/${project.id}`)}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="text-2xl font-bold">{project.title}</h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              选题阶段
            </span>
          </div>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left Column: Input and Trends */}
        <div className="space-y-6">
          {/* User Input */}
          <div className="card p-6">
            <h2 className="text-lg font-semibold mb-4">输入你的方向</h2>
            <textarea
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              placeholder="输入2-3个你感兴趣的关键词或方向..."
              className="input h-32 resize-none"
            />
            <div className="mt-4">
              <label className="block text-sm font-medium mb-2">文章风格（可选）</label>
              <select
                value={selectedStyle}
                onChange={(e) => setSelectedStyle(e.target.value)}
                className="input"
              >
                <option value="">不指定</option>
                {styleOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Hot Trends */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold flex items-center gap-2">
                <TrendingUp size={20} />
                热点趋势
              </h2>
              <button
                onClick={handleLoadTrends}
                disabled={loadingTrends}
                className="btn btn-secondary text-sm"
              >
                {loadingTrends ? '加载中...' : '刷新热点'}
              </button>
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {trends.length === 0 ? (
                <p className="text-gray-500 text-sm">点击"刷新热点"加载最新趋势</p>
              ) : (
                trends.map((trend) => (
                  <div
                    key={trend.id}
                    className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                  >
                    <div className="font-medium text-sm">{trend.title}</div>
                    {trend.description && (
                      <div className="text-xs text-gray-500 mt-1 line-clamp-2">
                        {trend.description}
                      </div>
                    )}
                    <div className="text-xs text-gray-400 mt-1">
                      {trend.source}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Generated Topics */}
        <div className="space-y-6">
          {/* Generate Button */}
          <div className="card p-6">
            <button
              onClick={handleGenerateTopics}
              disabled={generatingTopics}
              className="btn btn-primary w-full flex items-center justify-center gap-2"
            >
              {generatingTopics ? (
                <>
                  <Loader2 size={20} className="animate-spin" />
                  AI 生成中...
                </>
              ) : (
                <>
                  <Sparkles size={20} />
                  生成选题
                </>
              )}
            </button>
          </div>

          {/* Topic List */}
          <div className="space-y-4">
            {topics.length === 0 ? (
              <div className="card p-12 text-center">
                <Sparkles size={48} className="mx-auto text-gray-300 dark:text-gray-600 mb-4" />
                <p className="text-gray-500">
                  输入方向并点击"生成选题"，AI 将为你推荐 10 个选题
                </p>
              </div>
            ) : (
              topics.map((topic) => (
                <div key={topic.id} className="card p-6">
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <h3 className="font-semibold text-lg">{topic.title}</h3>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-sm px-2 py-0.5 bg-primary-100 text-primary-700 dark:bg-primary-900 dark:text-primary-300 rounded-full">
                          {topic.appeal_score} 分
                        </span>
                        {topic.tags.map((tag) => (
                          <span
                            key={tag}
                            className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300 rounded-full"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                  <p className="text-gray-600 dark:text-gray-300 text-sm mb-2">
                    {topic.description}
                  </p>
                  <p className="text-gray-500 dark:text-gray-400 text-sm mb-3">
                    <span className="font-medium">角度：</span>{topic.angle}
                  </p>
                  <p className="text-gray-500 dark:text-gray-400 text-sm mb-4">
                    <span className="font-medium">理由：</span>{topic.reason}
                  </p>
                  <button
                    onClick={() => handleSelectTopic(topic)}
                    disabled={selectingTopic === topic.id}
                    className="btn btn-primary w-full flex items-center justify-center gap-2"
                  >
                    {selectingTopic === topic.id ? (
                      <>
                        <Loader2 size={18} className="animate-spin" />
                        确认中...
                      </>
                    ) : (
                      <>
                        <Check size={18} />
                        选择这个选题
                      </>
                    )}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
```

### Step 6.2: Update App.tsx

Add the route for TopicSelector in `article-ai/frontend/src/App.tsx`:

First, add the import:

```typescript
import TopicSelector from './pages/TopicSelector';
```

Then add the route:

```typescript
<Routes>
  <Route path="/" element={<Dashboard />} />
  <Route path="/settings" element={<SettingsPage />} />
  <Route path="/projects/:id" element={<ProjectEditor />} />
  <Route path="/projects/:id/topics" element={<TopicSelector />} />
  <Route path="*" element={<Navigate to="/" replace />} />
</Routes>
```

### Step 6.3: Update ProjectEditor.tsx

Add a button to navigate to the topic selector in `article-ai/frontend/src/pages/ProjectEditor.tsx`:

First, add the import:

```typescript
import { ArrowLeft, Save, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
```

Then add a button in the JSX:

```typescript
<div className="card p-12 text-center">
  <h3 className="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
    项目编辑页面
  </h3>
  <p className="text-gray-500 dark:text-gray-400 mb-6">
    更多功能正在开发中...
  </p>
  {project.status === 'topic_selection' && (
    <button
      onClick={() => navigate(`/projects/${project.id}/topics`)}
      className="btn btn-primary flex items-center gap-2 mx-auto"
    >
      <Sparkles size={18} />
      开始选题
    </button>
  )}
</div>
```

---

## Task 7: Add feedparser to requirements.txt

**Files:**
- Modify: `article-ai/backend/requirements.txt`

### Step 7.1: Update requirements.txt

Add `feedparser==6.0.10` to `article-ai/backend/requirements.txt` (it should already be there from Phase 1, but double-check):

```txt
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.5.2
pydantic-settings==2.1.0
aiohttp==3.9.1
python-multipart==0.0.6
feedparser==6.0.10
beautifulsoup4==4.12.2
requests==2.31.0
python-dotenv==1.0.0
```

---

## Task 8: Test the Topic Module

### Step 8.1: Install dependencies (if needed)

```bash
cd article-ai/backend
source venv/bin/activate
pip install feedparser
```

### Step 8.2: Start backend server

```bash
cd article-ai/backend
source venv/bin/activate
python main.py
```

### Step 8.3: Start frontend

```bash
cd article-ai/frontend
npm run dev
```

### Step 8.4: Manual verification checklist

- [ ] Visit http://localhost:5174
- [ ] Create a new project
- [ ] Click on the project, then click "开始选题"
- [ ] Verify TopicSelector page loads
- [ ] Click "刷新热点" - verify trends load
- [ ] Enter some user input, click "生成选题"
- [ ] Verify topics are generated
- [ ] Click "选择这个选题" - verify it saves and navigates back

---

## Phase 2 Summary

Upon completion of this phase, you will have:

- ✅ RSS/hot list aggregator with default sources
- ✅ AI topic generation agent using LLM
- ✅ Topics API with aggregation, generation, and selection endpoints
- ✅ Frontend TopicSelector page with beautiful UI
- ✅ Integration with ProjectEditor
- ✅ End-to-end topic selection workflow working

The topic module will be fully functional and ready for users to generate and select article topics.
