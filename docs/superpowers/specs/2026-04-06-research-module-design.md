# Phase 4: Research Module Design Document

**Date**: 2026-04-06
**Status**: Ready for implementation
**Module**: Research Module - 资料调研模块

---

## Overview

调研模块，支持在选题阶段和写稿前进行资料搜索、AI 摘要生成和资料确认。

## Goals

1. 集成 Tavily 搜索 API 作为主要搜索源
2. 支持搜索结果选择和 AI 摘要生成
3. 提供用户确认工作流
4. 预留接口便于未来扩展其他搜索源

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend                              │
│  ┌──────────────────┐     ┌──────────────────┐            │
│  │ TopicSelector    │     │  ArticleWriter   │            │
│  │  + ResearchPanel │     │  + ResearchPanel │            │
│  └────────┬─────────┘     └────────┬─────────┘            │
└───────────┼──────────────────────────┼───────────────────────┘
            │                          │
            └────────────┬─────────────┘
                         │
┌────────────────────────┼─────────────────────────────────────┐
│         Backend        │                                     │
│  ┌─────────────────────▼──────────────────────┐             │
│  │         Research API Router                 │             │
│  └─────────────────────┬──────────────────────┘             │
│  ┌─────────────────────▼──────────────────────┐             │
│  │         ResearchAgent                       │             │
│  │  - search()                                 │             │
│  │  - summarize()                              │             │
│  │  - confirm()                                │             │
│  └─────────────────────┬──────────────────────┘             │
│  ┌─────────────────────▼──────────────────────┐             │
│  │      SearchProvider Interface               │             │
│  │  ┌──────────────────────────────────────┐  │             │
│  │  │ TavilySearchProvider (default)       │  │             │
│  │  └──────────────────────────────────────┘  │             │
│  │  ┌──────────────────────────────────────┐  │             │
│  │  │ Future: BingSearchProvider           │  │             │
│  │  └──────────────────────────────────────┘  │             │
│  └─────────────────────────────────────────────┘             │
│  ┌─────────────────────────────────────────────┐             │
│  │      LLM Client (for summarization)        │             │
│  └─────────────────────────────────────────────┘             │
└───────────────────────────────────────────────────────────────┘
```

### Core Components

1. **ResearchAgent** - 核心协调器
   - 协调搜索、摘要、确认流程
   - 管理调研资料状态

2. **SearchProvider** (Interface) - 搜索源接口
   - `search(query: str, num_results: int) -> List[SearchResult]`
   - 默认实现: `TavilySearchProvider`

3. **WebScraper** (Optional) - 网页抓取模块
   - 预留设计，第一阶段暂不实现
   - 未来可扩展抓取完整网页内容

4. **Research API** - REST API 端点
   - `/api/research/search` - 搜索
   - `/api/research/summarize` - 生成摘要
   - `/api/research/confirm` - 确认资料
   - `/api/research/{project_id}` - 获取调研资料

5. **ResearchPanel** (Frontend) - 调研面板组件
   - 可复用于 TopicSelector 和 ArticleWriter
   - 搜索 → 选择 → 摘要 → 确认 完整工作流

---

## Data Models

### Existing Models (Reused)

```python
# From schemas.py - already exists
class ResearchItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    url: Optional[str] = None
    summary: str = ""
    content: str = ""
    confirmed: bool = False
```

### New Models

```python
# Search result from search provider
class SearchResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    url: str
    snippet: str  # Preview snippet from search
    source: str   # "tavily", "bing", etc.
    score: Optional[float] = None
    raw_content: Optional[str] = None  # Full content if available


# Search request
class SearchRequest(BaseModel):
    project_id: str
    query: str
    num_results: int = 15  # Default: 10-20 results


# Summarize request - user selects search results to summarize
class SummarizeRequest(BaseModel):
    project_id: str
    search_results: List[SearchResult]


# Confirm request - user confirms research items to save
class ConfirmResearchRequest(BaseModel):
    project_id: str
    research_items: List[ResearchItem]
```

---

## API Design

### Endpoints

#### 1. Search
```
POST /api/research/search
```

**Request:**
```json
{
  "project_id": "uuid",
  "query": "AI 大模型应用",
  "num_results": 15
}
```

**Response:**
```json
{
  "success": true,
  "results": [
    {
      "id": "uuid",
      "title": "文章标题",
      "url": "https://example.com",
      "snippet": "搜索结果预览...",
      "source": "tavily",
      "score": 0.95
    }
  ]
}
```

#### 2. Summarize
```
POST /api/research/summarize
```

**Request:**
```json
{
  "project_id": "uuid",
  "search_results": [
    {
      "id": "uuid",
      "title": "文章标题",
      "url": "https://example.com",
      "snippet": "搜索结果预览...",
      "source": "tavily"
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "research_items": [
    {
      "id": "uuid",
      "title": "文章标题",
      "url": "https://example.com",
      "summary": "AI 生成的摘要...",
      "content": "原始内容...",
      "confirmed": false
    }
  ]
}
```

#### 3. Confirm
```
POST /api/research/confirm
```

**Request:**
```json
{
  "project_id": "uuid",
  "research_items": [
    {
      "id": "uuid",
      "title": "文章标题",
      "url": "https://example.com",
      "summary": "AI 生成的摘要...",
      "content": "原始内容...",
      "confirmed": true
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "project": { /* updated project */ }
}
```

#### 4. Get Research
```
GET /api/research/{project_id}
```

**Response:**
```json
{
  "success": true,
  "research": [
    {
      "id": "uuid",
      "title": "文章标题",
      "url": "https://example.com",
      "summary": "摘要...",
      "content": "内容...",
      "confirmed": true
    }
  ]
}
```

---

## Frontend Design

### ResearchPanel Component

**Props:**
```typescript
interface ResearchPanelProps {
  projectId: string;
  onResearchUpdate?: (research: ResearchItem[]) => void;
}
```

**UI Layout:**
```
┌─────────────────────────────────────────────────────────┐
│  🔍 资料调研                                        │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────┐     │
│  │  搜索关键词...                    [搜索]    │     │
│  └─────────────────────────────────────────────┘     │
├─────────────────────────────────────────────────────────┤
│  ☑ 搜索结果 (15)                                │
│  ┌─────────────────────────────────────────────┐     │
│  │ ☑ 标题 1                                   │     │
│  │   来源: tavily | 分数: 95%                │     │
│  │   预览: 搜索结果片段...                    │     │
│  ├─────────────────────────────────────────────┤     │
│  │ ☑ 标题 2                                   │     │
│  │   ...                                      │     │
│  └─────────────────────────────────────────────┘     │
│                                                       │
│  [ 生成摘要 ]                                        │
├─────────────────────────────────────────────────────────┤
│  📝 待确认的资料                                    │
│  ┌─────────────────────────────────────────────┐     │
│  │ [编辑] 标题 1                          [×]  │     │
│  │   摘要: AI 生成的摘要内容...              │     │
│  ├─────────────────────────────────────────────┤     │
│  │ [编辑] 标题 2                          [×]  │     │
│  └─────────────────────────────────────────────┘     │
│                                                       │
│  [ 确认添加到项目 ]                                  │
├─────────────────────────────────────────────────────────┤
│  ✅ 已确认的资料                                    │
│  1. 标题 1 - 摘要...                       [取消]  │
│  2. 标题 2 - 摘要...                       [取消]  │
└─────────────────────────────────────────────────────────┘
```

### Integration Points

1. **TopicSelector Page**
   - 在左侧面板添加"调研资料"区域
   - 选题前/选题后都可以使用

2. **ArticleWriter Page**
   - 在左侧面板添加"调研资料"区域
   - 写稿前可以补充调研资料

---

## SearchProvider Interface

```python
from abc import ABC, abstractmethod
from typing import List
from models.schemas import SearchResult


class SearchProvider(ABC):
    """Interface for search providers"""

    @abstractmethod
    async def search(
        self,
        query: str,
        num_results: int = 10
    ) -> List[SearchResult]:
        """
        Search for content

        Args:
            query: Search query string
            num_results: Number of results to return

        Returns:
            List of search results
        """
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        """Get the name of this search source"""
        pass
```

### TavilySearchProvider Implementation

Uses Tavily Search API (already configured in `config.py`):

```python
class TavilySearchProvider(SearchProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def search(
        self,
        query: str,
        num_results: int = 10
    ) -> List[SearchResult]:
        # Call Tavily API
        # Parse response into SearchResult objects
        pass

    def get_source_name(self) -> str:
        return "tavily"
```

---

## ResearchAgent Implementation

```python
class ResearchAgent:
    def __init__(self):
        self.llm_client = get_llm_client()
        self.search_provider = self._get_default_provider()

    def _get_default_provider(self) -> SearchProvider:
        settings = get_settings()
        return TavilySearchProvider(settings.tavily_api_key)

    async def search(
        self,
        query: str,
        num_results: int = 15
    ) -> List[SearchResult]:
        """Search using the configured provider"""
        return await self.search_provider.search(query, num_results)

    async def summarize(
        self,
        search_results: List[SearchResult]
    ) -> List[ResearchItem]:
        """Generate AI summaries for selected search results"""
        research_items = []
        for result in search_results:
            # Use LLM to generate summary
            summary = await self._generate_summary(result)
            research_items.append(ResearchItem(
                title=result.title,
                url=result.url,
                summary=summary,
                content=result.raw_content or result.snippet,
                confirmed=False
            ))
        return research_items

    async def _generate_summary(self, result: SearchResult) -> str:
        """Generate summary for a single search result"""
        # Build prompt and call LLM
        pass
```

---

## Workflow

### Complete User Journey

1. **User opens ResearchPanel**
   - Can see existing confirmed research (if any)

2. **User enters search query**
   - e.g., "AI 大模型在金融领域的应用"
   - Clicks "搜索" button

3. **System displays search results**
   - Shows 10-20 results with title, URL, snippet, source
   - Each result has a checkbox

4. **User selects results**
   - Checks the checkboxes for interesting results
   - Clicks "生成摘要" button

5. **System generates summaries**
   - Calls LLM to summarize each selected result
   - Shows "待确认的资料" section with editable summaries

6. **User reviews and edits**
   - Can edit AI-generated summaries
   - Can remove items from the list

7. **User confirms**
   - Clicks "确认添加到项目"
   - Items are saved to `Project.research` with `confirmed=True`

8. **Research is used**
   - WriterAgent automatically uses confirmed research in prompts
   - Shows up in ArticleWriter as reference material

---

## Error Handling

### Error Scenarios

1. **Tavily API Key Not Configured**
   - Frontend detects empty API key
   - Shows friendly message: "请先在设置页面配置 Tavily API Key"
   - Links to Settings page

2. **Search API Failure**
   - Shows error: "搜索失败，请检查网络连接或 API Key"
   - Provides "重试" button

3. **No Search Results**
   - Shows: "未找到相关资料，试试其他关键词"
   - Suggestions: broader terms, different keywords

4. **Summary Generation Failure**
   - Falls back to raw snippet as summary
   - Allows user to edit manually
   - Shows: "摘要生成失败，您可以手动编辑"

5. **Duplicate URLs**
   - Checks for existing research with same URL
   - Skips adding duplicates or asks user to confirm

### Timeouts & Retries

- **Search timeout**: 30 seconds
- **Summary timeout**: 60 seconds (per result)
- **Retry logic**: 1 retry for transient failures

---

## Files to Create/Modify

### Backend

**Create:**
- `backend/core/search_provider.py` - SearchProvider interface + Tavily implementation
- `backend/core/research_agent.py` - ResearchAgent core logic
- `backend/api/research.py` - Research API router

**Modify:**
- `backend/models/schemas.py` - Add SearchResult, SearchRequest, etc.
- `backend/api/__init__.py` - Export research router
- `backend/main.py` - Register research router

### Frontend

**Create:**
- `frontend/src/components/ResearchPanel.tsx` - Reusable research panel component

**Modify:**
- `frontend/src/types/index.ts` - Add research types
- `frontend/src/services/api.ts` - Add research API methods
- `frontend/src/pages/TopicSelector.tsx` - Integrate ResearchPanel
- `frontend/src/pages/ArticleWriter.tsx` - Integrate ResearchPanel

---

## Future Extensions (Reserved Design)

### Additional Search Providers

The SearchProvider interface allows easy addition of:
- `BingSearchProvider`
- `GoogleSearchProvider`
- `CustomRSSSearchProvider`

### Web Scraping

WebScraper module can be added to:
- Fetch full article content from URLs
- Parse article content (remove ads, navigation, etc.)
- Extract key information

### Research Organization

Future features could include:
- Research tagging/categorization
- Note-taking on research items
- Citation management
- Research version history

---

## Success Criteria

1. ✅ User can search for content using Tavily API
2. ✅ User can select search results
3. ✅ AI generates summaries for selected results
4. ✅ User can edit summaries before confirming
5. ✅ Confirmed research is saved to project
6. ✅ WriterAgent uses confirmed research in article generation
7. ✅ Error handling for common failure modes
