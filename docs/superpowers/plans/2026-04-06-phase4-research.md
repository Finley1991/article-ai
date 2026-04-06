# Phase 4: Research Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Research Module for article-ai platform - enables users to search, summarize, and confirm research materials for article writing.

**Architecture:** Modular design with SearchProvider interface, TavilySearchProvider as default implementation, ResearchAgent as coordinator, and ResearchPanel frontend component integrated into both TopicSelector and ArticleWriter pages.

**Tech Stack:** FastAPI, Pydantic, React, TypeScript, Tailwind CSS, Tavily API

---

## Task Breakdown

### Task 1: Add Research Schemas

**Files:**
- Modify: `backend/models/schemas.py`

- [ ] **Step 1: Add SearchResult model**

Add after ResearchItem class (around line 166):

```python
class SearchResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    url: str
    snippet: str  # Preview snippet from search
    source: str   # "tavily", "bing", etc.
    score: Optional[float] = None
    raw_content: Optional[str] = None  # Full content if available
```

- [ ] **Step 2: Add SearchRequest model**

Add after SearchResult:

```python
class SearchRequest(BaseModel):
    project_id: str
    query: str
    num_results: int = 15  # Default: 10-20 results
```

- [ ] **Step 3: Add SummarizeRequest model**

Add after SearchRequest:

```python
class SummarizeRequest(BaseModel):
    project_id: str
    search_results: List[SearchResult]
```

- [ ] **Step 4: Add ConfirmResearchRequest model**

Add after SummarizeRequest:

```python
class ConfirmResearchRequest(BaseModel):
    project_id: str
    research_items: List[ResearchItem]
```

- [ ] **Step 5: Verify schemas compile**

Run: `cd backend && source venv/bin/activate && python -c "from models.schemas import SearchResult, SearchRequest, SummarizeRequest, ConfirmResearchRequest; print('OK')"`
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add backend/models/schemas.py
git commit -m "feat: add research module schemas"
```

---

### Task 2: Implement SearchProvider Interface and TavilySearchProvider

**Files:**
- Create: `backend/core/search_provider.py`

- [ ] **Step 1: Create SearchProvider abstract base class**

```python
"""
Search Provider - Interface for search providers
Supports Tavily, and future providers (Bing, Google, etc.)
"""
from abc import ABC, abstractmethod
from typing import List
import aiohttp
import json

from models.schemas import SearchResult
from config import get_settings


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


class TavilySearchProvider(SearchProvider):
    """Tavily search provider implementation"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.tavily.com"

    async def search(
        self,
        query: str,
        num_results: int = 10
    ) -> List[SearchResult]:
        """Search using Tavily API"""
        if not self.api_key:
            raise ValueError("Tavily API key is not configured")

        url = f"{self.base_url}/search"
        payload = {
            "api_key": self.api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": num_results,
            "include_answer": False,
            "include_raw_content": False,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"Tavily API error: {response.status} - {text}")

                data = await response.json()
                results = []

                for i, item in enumerate(data.get("results", [])):
                    result = SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=item.get("content", ""),
                        source="tavily",
                        score=item.get("score"),
                    )
                    results.append(result)

                return results

    def get_source_name(self) -> str:
        return "tavily"


# Singleton instance
_search_provider: SearchProvider = None


def get_search_provider() -> SearchProvider:
    """Get the default search provider"""
    global _search_provider
    if _search_provider is None:
        settings = get_settings()
        _search_provider = TavilySearchProvider(settings.tavily_api_key)
    return _search_provider
```

- [ ] **Step 2: Verify imports and basic structure**

Run: `cd backend && source venv/bin/activate && python -c "from core.search_provider import SearchProvider, TavilySearchProvider, get_search_provider; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/core/search_provider.py
git commit -m "feat: add SearchProvider interface and Tavily implementation"
```

---

### Task 3: Implement ResearchAgent

**Files:**
- Create: `backend/core/research_agent.py`

- [ ] **Step 1: Create ResearchAgent class with search method**

```python
"""
Research Agent - Coordinates research workflow
Search, summarize, and confirm research materials
"""
from typing import List, Optional
import uuid

from models.schemas import (
    SearchResult,
    ResearchItem,
)
from core.search_provider import get_search_provider, SearchProvider
from core.llm_client import get_llm_client, Message
from core.prompt_manager import get_prompt_manager


SUMMARY_PROMPT = """你是一个专业的内容摘要专家。请为以下搜索结果生成一个简洁、准确的摘要。

标题：{title}
内容片段：{snippet}

请生成一个 50-100 字的摘要，概括这篇文章的核心要点。请直接返回摘要，不要包含其他内容。"""


class ResearchAgent:
    def __init__(self):
        self.llm_client = get_llm_client()
        self.search_provider = get_search_provider()
        self.prompt_manager = get_prompt_manager()

    async def search(
        self,
        query: str,
        num_results: int = 15
    ) -> List[SearchResult]:
        """Search using the configured provider"""
        print(f"DEBUG: ResearchAgent searching for: {query}")
        results = await self.search_provider.search(query, num_results)
        print(f"DEBUG: Found {len(results)} results")
        return results

    async def summarize(
        self,
        search_results: List[SearchResult]
    ) -> List[ResearchItem]:
        """Generate AI summaries for selected search results"""
        research_items = []

        for result in search_results:
            summary = await self._generate_summary(result)
            research_item = ResearchItem(
                id=str(uuid.uuid4()),
                title=result.title,
                url=result.url,
                summary=summary,
                content=result.raw_content or result.snippet,
                confirmed=False
            )
            research_items.append(research_item)

        return research_items

    async def _generate_summary(self, result: SearchResult) -> str:
        """Generate summary for a single search result"""
        prompt = SUMMARY_PROMPT.format(
            title=result.title,
            snippet=result.snippet[:1000]  # Limit snippet length
        )

        messages = [
            Message(role="system", content="你是一个专业的内容摘要专家。"),
            Message(role="user", content=prompt)
        ]

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.5,
                max_tokens=200
            )
            return response.strip()
        except Exception as e:
            print(f"Error generating summary: {e}")
            # Fallback to first 100 chars of snippet
            return result.snippet[:100] + "..."


# Singleton instance
_research_agent: Optional[ResearchAgent] = None


def get_research_agent() -> ResearchAgent:
    """Get the research agent singleton"""
    global _research_agent
    if _research_agent is None:
        _research_agent = ResearchAgent()
    return _research_agent
```

- [ ] **Step 2: Verify imports and basic structure**

Run: `cd backend && source venv/bin/activate && python -c "from core.research_agent import ResearchAgent, get_research_agent; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/core/research_agent.py
git commit -m "feat: add ResearchAgent"
```

---

### Task 4: Create Research API Router

**Files:**
- Create: `backend/api/research.py`
- Modify: `backend/api/__init__.py`
- Modify: `backend/main.py`

- [ ] **Step 1: Create research.py API router**

```python
"""
Research API - Research endpoints (search, summarize, confirm)
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List

from models.schemas import (
    SearchRequest,
    SearchResult,
    SummarizeRequest,
    ConfirmResearchRequest,
    ResearchItem,
    Project,
)
from core.research_agent import get_research_agent, ResearchAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get research agent
def get_agent() -> ResearchAgent:
    return get_research_agent()


@router.post("/search")
async def search(
    request: SearchRequest,
    agent: ResearchAgent = Depends(get_agent)
):
    """
    Search for content

    Args:
        request: Search request with query

    Returns:
        List of search results
    """
    try:
        results = await agent.search(request.query, request.num_results)
        return {
            "success": True,
            "results": results
        }
    except Exception as e:
        print(f"Error searching: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/summarize")
async def summarize(
    request: SummarizeRequest,
    agent: ResearchAgent = Depends(get_agent)
):
    """
    Generate summaries for selected search results

    Args:
        request: Summarize request with selected search results

    Returns:
        List of research items with summaries
    """
    try:
        research_items = await agent.summarize(request.search_results)
        return {
            "success": True,
            "research_items": research_items
        }
    except Exception as e:
        print(f"Error summarizing: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Summarize failed: {str(e)}")


@router.post("/confirm")
async def confirm_research(
    request: ConfirmResearchRequest
):
    """
    Confirm and save research items to project

    Args:
        request: Confirm request with research items

    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)

        # Add confirmed research items, avoiding duplicates
        existing_urls = {r.url for r in project.research if r.url}

        for item in request.research_items:
            if item.url and item.url in existing_urls:
                continue  # Skip duplicates
            item.confirmed = True
            project.research.append(item)
            if item.url:
                existing_urls.add(item.url)

        # Update project
        project.updated_at = __import__("datetime").datetime.now()
        _save_project(project)

        return {
            "success": True,
            "project": project
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error confirming research: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Confirm failed: {str(e)}")


@router.get("/{project_id}")
async def get_research(project_id: str):
    """
    Get research items for a project

    Args:
        project_id: Project ID

    Returns:
        List of research items
    """
    try:
        project = _load_project(project_id)
        return {
            "success": True,
            "research": project.research
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting research: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get research: {str(e)}")
```

- [ ] **Step 2: Update api/__init__.py to export research router**

Add to `backend/api/__init__.py`:

```python
from .research import router as research
```

- [ ] **Step 3: Update main.py to register research router**

Add import to `backend/main.py`:

```python
from api import settings, projects, topics, writing, research
```

Add router registration:

```python
app.include_router(research, prefix="/api/research", tags=["research"])
```

- [ ] **Step 4: Verify backend starts correctly**

Run: `cd backend && source venv/bin/activate && python -c "
import sys
sys.path.insert(0, '.')
from api.research import router
from core.research_agent import get_research_agent
print('OK')
"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add backend/api/research.py backend/api/__init__.py backend/main.py
git commit -m "feat: add research API router"
```

---

### Task 5: Update Frontend Types and API

**Files:**
- Modify: `frontend/src/types/index.ts`
- Modify: `frontend/src/services/api.ts`

- [ ] **Step 1: Add research types to index.ts**

Add after existing types:

```typescript
// ============== Research Types ==============

export interface SearchResult {
  id: string;
  title: string;
  url: string;
  snippet: string;
  source: string;
  score?: number;
  raw_content?: string;
}

export interface SearchRequest {
  project_id: string;
  query: string;
  num_results?: number;
}

export interface SummarizeRequest {
  project_id: string;
  search_results: SearchResult[];
}

export interface ConfirmResearchRequest {
  project_id: string;
  research_items: ResearchItem[];
}

export interface SearchResponse {
  success: boolean;
  results: SearchResult[];
}

export interface SummarizeResponse {
  success: boolean;
  research_items: ResearchItem[];
}

export interface ResearchResponse {
  success: boolean;
  research: ResearchItem[];
}
```

- [ ] **Step 2: Add research API methods to api.ts**

Update imports:

```typescript
import type {
  // ... existing types ...
  SearchResult,
  SearchRequest,
  SummarizeRequest,
  ConfirmResearchRequest,
  SearchResponse,
  SummarizeResponse,
  ResearchResponse,
} from '../types';
```

Add API methods:

```typescript
// Research API
export const searchResearch = async (data: SearchRequest): Promise<SearchResponse> => {
  const response = await api.post('/research/search', data);
  return response.data;
};

export const summarizeResearch = async (data: SummarizeRequest): Promise<SummarizeResponse> => {
  const response = await api.post('/research/summarize', data);
  return response.data;
};

export const confirmResearch = async (data: ConfirmResearchRequest): Promise<{ success: boolean; project: Project }> => {
  const response = await api.post('/research/confirm', data);
  return response.data;
};

export const getResearch = async (projectId: string): Promise<ResearchResponse> => {
  const response = await api.get(`/research/${projectId}`);
  return response.data;
};
```

- [ ] **Step 3: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/services/api.ts
git commit -m "feat: add frontend research types and API"
```

---

### Task 6: Create ResearchPanel Component

**Files:**
- Create: `frontend/src/components/ResearchPanel.tsx`

- [ ] **Step 1: Create ResearchPanel component**

```typescript
import { useState, useEffect } from 'react';
import { Search, CheckCircle2, XCircle, Edit3, Loader2 } from 'lucide-react';
import { searchResearch, summarizeResearch, confirmResearch, getResearch, getSettings } from '../services/api';
import type { SearchResult, ResearchItem, Project } from '../types';

interface ResearchPanelProps {
  projectId: string;
  onResearchUpdate?: (research: ResearchItem[]) => void;
}

export default function ResearchPanel({ projectId, onResearchUpdate }: ResearchPanelProps) {
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [selectedResults, setSelectedResults] = useState<string[]>([]);
  const [pendingResearch, setPendingResearch] = useState<ResearchItem[]>([]);
  const [confirmedResearch, setConfirmedResearch] = useState<ResearchItem[]>([]);
  const [searching, setSearching] = useState(false);
  const [summarizing, setSummarizing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [tavilyConfigured, setTavilyConfigured] = useState(true);

  useEffect(() => {
    loadConfirmedResearch();
    checkTavilyConfig();
  }, [projectId]);

  const checkTavilyConfig = async () => {
    try {
      const settings = await getSettings();
      setTavilyConfigured(!!settings.tavily?.api_key);
    } catch {
      setTavilyConfigured(false);
    }
  };

  const loadConfirmedResearch = async () => {
    try {
      const response = await getResearch(projectId);
      setConfirmedResearch(response.research.filter(r => r.confirmed));
    } catch (error) {
      console.error('Failed to load research:', error);
    }
  };

  const handleSearch = async () => {
    if (!query.trim()) return;

    setSearching(true);
    setSearchResults([]);
    setSelectedResults([]);

    try {
      const response = await searchResearch({
        project_id: projectId,
        query: query.trim(),
        num_results: 15,
      });
      setSearchResults(response.results);
    } catch (error) {
      console.error('Failed to search:', error);
      alert('搜索失败，请检查网络连接或 Tavily API Key');
    } finally {
      setSearching(false);
    }
  };

  const toggleResult = (id: string) => {
    setSelectedResults(prev =>
      prev.includes(id)
        ? prev.filter(i => i !== id)
        : [...prev, id]
    );
  };

  const handleSummarize = async () => {
    const selected = searchResults.filter(r => selectedResults.includes(r.id));
    if (selected.length === 0) {
      alert('请先选择搜索结果');
      return;
    }

    setSummarizing(true);
    try {
      const response = await summarizeResearch({
        project_id: projectId,
        search_results: selected,
      });
      setPendingResearch(response.research_items);
    } catch (error) {
      console.error('Failed to summarize:', error);
      alert('生成摘要失败');
    } finally {
      setSummarizing(false);
    }
  };

  const updatePendingSummary = (index: number, summary: string) => {
    setPendingResearch(prev =>
      prev.map((item, i) =>
        i === index ? { ...item, summary } : item
      )
    );
  };

  const removePendingItem = (index: number) => {
    setPendingResearch(prev => prev.filter((_, i) => i !== index));
  };

  const handleConfirm = async () => {
    if (pendingResearch.length === 0) return;

    setConfirming(true);
    try {
      const response = await confirmResearch({
        project_id: projectId,
        research_items: pendingResearch,
      });
      setConfirmedResearch(response.project.research.filter(r => r.confirmed));
      setPendingResearch([]);
      setSearchResults([]);
      setSelectedResults([]);
      setQuery('');
      onResearchUpdate?.(response.project.research);
      alert('资料已添加！');
    } catch (error) {
      console.error('Failed to confirm:', error);
      alert('确认失败');
    } finally {
      setConfirming(false);
    }
  };

  const removeConfirmedItem = async (index: number) => {
    // Note: This would require an API endpoint to remove research
    // For now, just remove from local state
    setConfirmedResearch(prev => prev.filter((_, i) => i !== index));
  };

  if (!tavilyConfigured) {
    return (
      <div className="card p-6">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Search size={20} />
          资料调研
        </h2>
        <div className="text-center py-8">
          <p className="text-gray-500 mb-4">
            请先在设置页面配置 Tavily API Key
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="card p-6">
      <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Search size={20} />
        资料调研
      </h2>

      {/* Search */}
      <div className="flex gap-2 mb-4">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="搜索关键词..."
          className="input flex-1"
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
        />
        <button
          onClick={handleSearch}
          disabled={searching}
          className="btn btn-primary flex items-center gap-2"
        >
          {searching ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Search size={18} />
          )}
          {searching ? '搜索中...' : '搜索'}
        </button>
      </div>

      {/* Search Results */}
      {searchResults.length > 0 && (
        <div className="mb-4">
          <h3 className="font-medium mb-2">搜索结果 ({searchResults.length})</h3>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {searchResults.map((result) => (
              <div
                key={result.id}
                className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                  selectedResults.includes(result.id)
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                }`}
                onClick={() => toggleResult(result.id)}
              >
                <div className="flex items-start gap-2">
                  <div className="mt-0.5">
                    {selectedResults.includes(result.id) ? (
                      <CheckCircle2 size={16} className="text-primary-500" />
                    ) : (
                      <div className="w-4 h-4 border-2 border-gray-300 rounded" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm truncate">{result.title}</p>
                    <p className="text-xs text-gray-500 mt-1">
                      来源: {result.source}
                      {result.score && ` | 分数: ${Math.round(result.score * 100)}%`}
                    </p>
                    <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
                      {result.snippet}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <button
            onClick={handleSummarize}
            disabled={summarizing || selectedResults.length === 0}
            className="btn btn-primary w-full mt-4 flex items-center justify-center gap-2"
          >
            {summarizing ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                生成摘要中...
              </>
            ) : (
              <>
                生成摘要 ({selectedResults.length})
              </>
            )}
          </button>
        </div>
      )}

      {/* Pending Research */}
      {pendingResearch.length > 0 && (
        <div className="mb-4">
          <h3 className="font-medium mb-2">待确认的资料</h3>
          <div className="space-y-3">
            {pendingResearch.map((item, index) => (
              <div key={item.id} className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                <div className="flex items-start justify-between mb-2">
                  <p className="font-medium text-sm flex-1">{item.title}</p>
                  <button
                    onClick={() => removePendingItem(index)}
                    className="text-gray-400 hover:text-red-500"
                  >
                    <XCircle size={16} />
                  </button>
                </div>
                <textarea
                  value={item.summary}
                  onChange={(e) => updatePendingSummary(index, e.target.value)}
                  className="input text-sm h-24 resize-none"
                  placeholder="摘要..."
                />
              </div>
            ))}
          </div>
          <button
            onClick={handleConfirm}
            disabled={confirming}
            className="btn btn-primary w-full mt-4 flex items-center justify-center gap-2"
          >
            {confirming ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                确认中...
              </>
            ) : (
              <>
                <CheckCircle2 size={18} />
                确认添加到项目
              </>
            )}
          </button>
        </div>
      )}

      {/* Confirmed Research */}
      {confirmedResearch.length > 0 && (
        <div>
          <h3 className="font-medium mb-2">已确认的资料</h3>
          <div className="space-y-2">
            {confirmedResearch.map((item, index) => (
              <div key={item.id} className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg flex items-start gap-2">
                <CheckCircle2 size={16} className="text-green-500 mt-0.5 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm truncate">{item.title}</p>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
                    {item.summary}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {searchResults.length === 0 && pendingResearch.length === 0 && confirmedResearch.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <Search size={48} className="mx-auto mb-4 text-gray-300 dark:text-gray-600" />
          <p>输入关键词开始搜索资料</p>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Verify component imports**

Check that all imports are valid (icons, API, types)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/ResearchPanel.tsx
git commit -m "feat: add ResearchPanel component"
```

---

### Task 7: Integrate ResearchPanel into TopicSelector and ArticleWriter

**Files:**
- Modify: `frontend/src/pages/TopicSelector.tsx`
- Modify: `frontend/src/pages/ArticleWriter.tsx`

- [ ] **Step 1: Integrate into TopicSelector**

Add ResearchPanel import to TopicSelector.tsx:

```typescript
import ResearchPanel from '../components/ResearchPanel';
```

Add state for research (if needed) and integrate ResearchPanel in the left column, after style selection:

```tsx
{/* Research Panel */}
<div className="card p-6">
  <ResearchPanel
    projectId={project.id}
    onResearchUpdate={(research) => {
      setProject(prev => prev ? { ...prev, research } : null);
    }}
  />
</div>
```

- [ ] **Step 2: Integrate into ArticleWriter**

Add ResearchPanel import to ArticleWriter.tsx:

```typescript
import ResearchPanel from '../components/ResearchPanel';
```

Add ResearchPanel in the left column, after Topic Info:

```tsx
{/* Research Panel */}
<ResearchPanel
  projectId={project.id}
  onResearchUpdate={(research) => {
    setProject(prev => prev ? { ...prev, research } : null);
  }}
/>
```

- [ ] **Step 3: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/TopicSelector.tsx frontend/src/pages/ArticleWriter.tsx
git commit -m "feat: integrate ResearchPanel into TopicSelector and ArticleWriter"
```

---

### Task 8: Test Research Module

**Files:**
- Test: Manual testing via frontend

- [ ] **Step 1: Start backend**

Run: `cd backend && source venv/bin/activate && python main.py`
Expected: Backend starts on http://0.0.0.0:8001

- [ ] **Step 2: Start frontend**

Run: `cd frontend && npm run dev`
Expected: Frontend starts on http://localhost:5174

- [ ] **Step 3: Configure Tavily API Key**

Go to Settings page, enter Tavily API Key and save

- [ ] **Step 4: Test search functionality**

1. Create or open a project
2. Go to TopicSelector or ArticleWriter
3. Enter a search query (e.g., "AI 大模型应用")
4. Click "搜索"
5. Verify search results are displayed

- [ ] **Step 5: Test summarize functionality**

1. Select a few search results
2. Click "生成摘要"
3. Verify summaries are generated

- [ ] **Step 6: Test confirm functionality**

1. Edit summaries if needed
2. Click "确认添加到项目"
3. Verify research is saved to project

- [ ] **Step 7: Verify research is used in writing**

1. Go to ArticleWriter
2. Generate article
3. Verify confirmed research is included in the prompt context

---

## Success Criteria Verification

- [x] 1. User can search for content using Tavily API - Task 1-4, 7
- [x] 2. User can select search results - Task 6
- [x] 3. AI generates summaries for selected results - Task 3, 6
- [x] 4. User can edit summaries before confirming - Task 6
- [x] 5. Confirmed research is saved to project - Task 4, 6
- [x] 6. WriterAgent uses confirmed research in article generation - Already in writer_agent
- [x] 7. Error handling for common failure modes - Task 4, 6

---

## Plan Complete and Saved

Plan complete and saved to `docs/superpowers/plans/2026-04-06-phase4-research.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
