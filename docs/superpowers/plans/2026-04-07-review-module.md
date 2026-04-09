# Phase 6: 审稿模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为文章提供 AI 审稿功能，包括多维度星级评分和 AI 润色，支持版本管理。

**Architecture:** 轻量级独立审稿页面，与现有写稿流程无缝集成。后端新增 review API，前端新增 ReviewPage，扩展数据模型支持版本管理。

**Tech Stack:** FastAPI, React + TypeScript + Tailwind CSS, Pydantic, Ollama/OpenAI

---

### Task 1: 扩展后端数据模型

**Files:**
- Modify: `backend/models/schemas.py`

- [ ] **Step 1: 读取现有 schemas.py 确认结构**

Read the full file to understand current structure (already done, we have it).

- [ ] **Step 2: 添加 ReviewDimension 枚举**

在 ImageSource 枚举之后添加：

```python
class ReviewDimension(str, Enum):
    """评分维度枚举"""
    TITLE = "title"
    STRUCTURE = "structure"
    LOGIC = "logic"
    READABILITY = "readability"
    INNOVATION = "innovation"
    INFORMATIVENESS = "informativeness"
    TIMELINESS = "timeliness"
    PRACTICALITY = "practicality"
    APPEAL = "appeal"
    RESONANCE = "resonance"
    TITLE_CTR = "title_ctr"
```

- [ ] **Step 3: 添加 DimensionScore 模型**

在 ReviewScore 之前添加：

```python
class DimensionScore(BaseModel):
    """单个维度评分"""
    dimension: ReviewDimension
    score: int  # 1-5 星
    comment: str  # 简短评价
```

- [ ] **Step 4: 添加 ContentVersion 模型**

在 DimensionScore 之后添加：

```python
class ContentVersion(BaseModel):
    """文章内容版本"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    version_type: str  # "original", "reviewed", "user_edited"
    created_at: datetime = Field(default_factory=datetime.now)
    description: str = ""  # 版本说明，如"AI 润色版"
```

- [ ] **Step 5: 更新 ReviewScore 模型**

替换现有的 ReviewScore 模型：

```python
class ReviewScore(BaseModel):
    """审稿评分"""
    overall_score: int  # 1-5 星，总体评分
    dimension_scores: List[DimensionScore]  # 各维度详细评分
    suggestions: List[str] = Field(default_factory=list)  # 改进建议
    reviewed_at: Optional[datetime] = None
```

- [ ] **Step 6: 更新 Project 模型**

在 Project 模型中添加版本管理字段，在 review 字段之后添加：

```python
    content_versions: List[ContentVersion] = Field(default_factory=list)
    current_version_id: Optional[str] = None
```

- [ ] **Step 7: 添加审稿请求/响应模型**

在文件末尾（Image schemas 之后）添加：

```python
# ============== Review Schemas ==============

class ReviewScoreRequest(BaseModel):
    """AI 评分请求"""
    project_id: str


class ReviewPolishRequest(BaseModel):
    """AI 润色请求"""
    project_id: str


class VersionSwitchRequest(BaseModel):
    """切换版本请求"""
    version_id: str


class ReviewCompleteRequest(BaseModel):
    """完成审稿请求"""
    project_id: str


class ReviewScoreResponse(BaseModel):
    """AI 评分响应"""
    success: bool
    review: ReviewScore


class ReviewPolishResponse(BaseModel):
    """AI 润色响应"""
    success: bool
    project: Project


class VersionsResponse(BaseModel):
    """获取版本列表响应"""
    success: bool
    versions: List[ContentVersion]
```

- [ ] **Step 8: 验证文件语法**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && source venv/bin/activate && python -c "from models.schemas import *; print('Import successful')"`
Expected: "Import successful"

- [ ] **Step 9: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/models/schemas.py
git commit -m "feat: add review module data models"
```

---

### Task 2: 创建后端 Review Agent

**Files:**
- Create: `backend/core/review_agent.py`

- [ ] **Step 1: 创建 review_agent.py 文件**

```python
"""
Review Agent - AI-powered article review and polishing
Uses LLM to score articles and polish content
"""
import json
from typing import Optional, List, Dict, Any
from datetime import datetime

from models.schemas import (
    ReviewScore,
    ReviewDimension,
    DimensionScore,
    Project,
)
from core.llm_client import get_llm_client, Message


REVIEW_PROMPT = """你是一个专业的文章审稿人。请从以下 11 个维度对文章进行评分（1-5星）：

1. title - 标题吸引力
2. structure - 文章结构
3. logic - 逻辑连贯性
4. readability - 可读性
5. innovation - 创新性
6. informativeness - 信息量
7. timeliness - 时效性
8. practicality - 实用性
9. appeal - 吸引力
10. resonance - 共鸣度
11. title_ctr - 标题点击率预估

输出 JSON 格式：
{{
  "overall_score": 1-5,
  "dimension_scores": [
    {{"dimension": "title", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "structure", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "logic", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "readability", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "innovation", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "informativeness", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "timeliness", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "practicality", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "appeal", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "resonance", "score": 1-5, "comment": "简短评价"}},
    {{"dimension": "title_ctr", "score": 1-5, "comment": "简短评价"}}
  ],
  "suggestions": ["建议1", "建议2", "建议3"]
}}

文章标题：{title}

文章内容：
{content}
"""

POLISH_PROMPT = """你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量：

要求：
1. 保持原文核心观点不变
2. 优化语言表达，使其更流畅自然
3. 提升文章的可读性和吸引力
4. 修正可能存在的逻辑问题

只返回润色后的文章内容，不要其他解释。

文章标题：{title}

文章内容：
{content}
"""


class ReviewAgent:
    def __init__(self):
        self.llm_client = get_llm_client()

    async def score_article(self, project: Project) -> ReviewScore:
        """
        Score an article using AI

        Args:
            project: Project with article content

        Returns:
            ReviewScore with dimension scores and suggestions
        """
        title = project.title or project.topic.title or "文章"
        content = project.content or ""

        if not content:
            return ReviewScore(
                overall_score=1,
                dimension_scores=[
                    DimensionScore(
                        dimension=dim,
                        score=1,
                        comment="暂无内容"
                    )
                    for dim in ReviewDimension
                ],
                suggestions=["请先撰写文章内容"],
                reviewed_at=datetime.now()
            )

        prompt = REVIEW_PROMPT.format(title=title, content=content[:4000])

        messages = [
            Message(role="system", content="你是一个专业的文章审稿人，评价客观公正。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Scoring article, content length: {len(content)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            )

            print(f"DEBUG: Got score response (length: {len(response)})")

            # Try to parse JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                print(f"DEBUG: Extracted JSON (length: {len(json_str)})")
                try:
                    data = json.loads(json_str)

                    # Parse dimension scores
                    dimension_scores = []
                    for ds_data in data.get("dimension_scores", []):
                        try:
                            dim = ReviewDimension(ds_data.get("dimension", "title"))
                            dimension_scores.append(DimensionScore(
                                dimension=dim,
                                score=max(1, min(5, ds_data.get("score", 3))),
                                comment=ds_data.get("comment", "")
                            ))
                        except ValueError:
                            # Skip invalid dimensions
                            continue

                    # Ensure all dimensions are present
                    existing_dims = {ds.dimension for ds in dimension_scores}
                    for dim in ReviewDimension:
                        if dim not in existing_dims:
                            dimension_scores.append(DimensionScore(
                                dimension=dim,
                                score=3,
                                comment="待评价"
                            ))

                    return ReviewScore(
                        overall_score=max(1, min(5, data.get("overall_score", 3))),
                        dimension_scores=dimension_scores,
                        suggestions=data.get("suggestions", []),
                        reviewed_at=datetime.now()
                    )

                except json.JSONDecodeError as e:
                    print(f"DEBUG: JSON decode error: {e}")

        except Exception as e:
            print(f"Error scoring article: {e}")
            import traceback
            traceback.print_exc()

        # Fallback score
        return ReviewScore(
            overall_score=3,
            dimension_scores=[
                DimensionScore(dimension=dim, score=3, comment="AI 评分失败")
                for dim in ReviewDimension
            ],
            suggestions=["建议检查文章内容是否完整"],
            reviewed_at=datetime.now()
        )

    async def polish_article(self, project: Project) -> str:
        """
        Polish an article using AI

        Args:
            project: Project with article content

        Returns:
            Polished article content
        """
        title = project.title or project.topic.title or "文章"
        content = project.content or ""

        if not content:
            return content

        prompt = POLISH_PROMPT.format(title=title, content=content)

        messages = [
            Message(role="system", content="你是一个专业的文章编辑，擅长润色提升文章质量。"),
            Message(role="user", content=prompt)
        ]

        print(f"DEBUG: Polishing article, content length: {len(content)}")

        try:
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.8,
                max_tokens=4000
            )

            result = response.strip()
            print(f"DEBUG: Got polished content, length: {len(result)}")
            return result

        except Exception as e:
            print(f"Error polishing article: {e}")
            import traceback
            traceback.print_exc()
            return content


# Singleton instance
_review_agent: Optional[ReviewAgent] = None


def get_review_agent() -> ReviewAgent:
    """Get the review agent singleton"""
    global _review_agent
    if _review_agent is None:
        _review_agent = ReviewAgent()
    return _review_agent


def reset_review_agent() -> None:
    """Reset review agent singleton"""
    global _review_agent
    _review_agent = None
```

- [ ] **Step 2: 验证文件语法**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && source venv/bin/activate && python -c "from core.review_agent import *; print('Import successful')"`
Expected: "Import successful"

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/core/review_agent.py
git commit -m "feat: add review agent for AI scoring and polishing"
```

---

### Task 3: 创建后端 Review API

**Files:**
- Create: `backend/api/review.py`
- Modify: `backend/api/__init__.py`
- Modify: `backend/main.py`

- [ ] **Step 1: 创建 review.py API 文件**

```python
"""
Review API - Article review endpoints (score, polish, versions)
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime

from models.schemas import (
    ReviewScoreRequest,
    ReviewPolishRequest,
    VersionSwitchRequest,
    ReviewCompleteRequest,
    ReviewScoreResponse,
    ReviewPolishResponse,
    VersionsResponse,
    ContentVersion,
    ProjectStatus,
)
from core.review_agent import get_review_agent, ReviewAgent
from api.projects import _load_project, _save_project


router = APIRouter()


# Dependency to get review agent
def get_agent() -> ReviewAgent:
    return get_review_agent()


def _save_initial_version(project):
    """Save initial version if not exists"""
    if not project.content_versions and project.content:
        project.content_versions = [
            ContentVersion(
                content=project.content,
                version_type="original",
                description="原始版本"
            )
        ]
        project.current_version_id = project.content_versions[0].id
    return project


@router.post("/score", response_model=ReviewScoreResponse)
async def score_article(
    request: ReviewScoreRequest,
    agent: ReviewAgent = Depends(get_agent)
):
    """
    Score article using AI

    Args:
        request: Review score request with project ID

    Returns:
        Review score with dimension scores and suggestions
    """
    try:
        project = _load_project(request.project_id)

        # Score article
        review_score = await agent.score_article(project)

        # Update project
        project.review = review_score
        project.updated_at = datetime.now()
        _save_project(project)

        return {
            "success": True,
            "review": review_score
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to score article: {str(e)}")


@router.post("/polish", response_model=ReviewPolishResponse)
async def polish_article(
    request: ReviewPolishRequest,
    agent: ReviewAgent = Depends(get_agent)
):
    """
    Polish article using AI

    Args:
        request: Review polish request with project ID

    Returns:
        Updated project with polished content
    """
    try:
        project = _load_project(request.project_id)

        # Save initial version if needed
        project = _save_initial_version(project)

        # Polish article
        polished_content = await agent.polish_article(project)

        # Create new version
        new_version = ContentVersion(
            content=polished_content,
            version_type="reviewed",
            description="AI 润色版"
        )
        project.content_versions.append(new_version)
        project.current_version_id = new_version.id
        project.content = polished_content
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to polish article: {str(e)}")


@router.get("/versions/{project_id}", response_model=VersionsResponse)
async def get_versions(project_id: str):
    """
    Get all content versions for a project

    Args:
        project_id: Project ID

    Returns:
        List of content versions
    """
    try:
        project = _load_project(project_id)

        # Save initial version if needed
        project = _save_initial_version(project)
        if project.content_versions:
            _save_project(project)

        return {
            "success": True,
            "versions": project.content_versions
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get versions: {str(e)}")


@router.post("/versions/{project_id}/switch", response_model=ReviewPolishResponse)
async def switch_version(project_id: str, request: VersionSwitchRequest):
    """
    Switch to a specific content version

    Args:
        project_id: Project ID
        request: Version switch request with version ID

    Returns:
        Updated project
    """
    try:
        project = _load_project(project_id)

        # Find the version
        version = None
        for v in project.content_versions:
            if v.id == request.version_id:
                version = v
                break

        if not version:
            raise HTTPException(status_code=404, detail="Version not found")

        # Switch to this version
        project.content = version.content
        project.current_version_id = version.id
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch version: {str(e)}")


@router.post("/complete", response_model=ReviewPolishResponse)
async def complete_review(request: ReviewCompleteRequest):
    """
    Complete review phase and move to next stage

    Args:
        request: Review complete request with project ID

    Returns:
        Updated project
    """
    try:
        project = _load_project(request.project_id)

        # Save initial version if needed
        project = _save_initial_version(project)

        # Update status
        project.status = ProjectStatus.FORMATTING
        project.updated_at = datetime.now()

        _save_project(project)

        return {
            "success": True,
            "project": project
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to complete review: {str(e)}")
```

- [ ] **Step 2: 修改 api/__init__.py 导出 review 路由**

读取现有文件：`backend/api/__init__.py`

在现有内容之后添加：

```python
from .review import router as review
```

- [ ] **Step 3: 修改 main.py 注册 review 路由**

读取现有文件：`backend/main.py`

在 images 路由注册之后添加：

```python
from api import review
app.include_router(review.router, prefix="/api/review", tags=["review"])
```

- [ ] **Step 4: 验证导入**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && source venv/bin/activate && python -c "import main; print('Import successful')"`
Expected: "Import successful"

- [ ] **Step 5: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/api/review.py backend/api/__init__.py backend/main.py
git commit -m "feat: add review API endpoints"
```

---

### Task 4: 扩展前端 TypeScript 类型

**Files:**
- Modify: `frontend/src/types/index.ts`

- [ ] **Step 1: 读取现有 types/index.ts 确认结构**

Read the full file (already done).

- [ ] **Step 2: 更新 ReviewScore 接口**

替换现有的 ReviewScore 接口：

```typescript
export type ReviewDimension = 'title' | 'structure' | 'logic' | 'readability' | 'innovation' | 'informativeness' | 'timeliness' | 'practicality' | 'appeal' | 'resonance' | 'title_ctr';

export interface DimensionScore {
  dimension: ReviewDimension;
  score: number; // 1-5 stars
  comment: string;
}

export interface ReviewScore {
  overall_score: number; // 1-5 stars
  dimension_scores: DimensionScore[];
  suggestions: string[];
  reviewed_at?: string;
}
```

- [ ] **Step 3: 添加 ContentVersion 接口**

在 ReviewScore 之后添加：

```typescript
export interface ContentVersion {
  id: string;
  content: string;
  version_type: 'original' | 'reviewed' | 'user_edited';
  created_at: string;
  description: string;
}
```

- [ ] **Step 4: 更新 Project 接口**

在 Project 接口中添加版本管理字段：

```typescript
export interface Project {
  id: string;
  title: string;
  status: ProjectStatus;
  topic: TopicInfo;
  content: string;
  outline: string;
  research: ResearchItem[];
  images: ImageItem[];
  review?: ReviewScore;
  content_versions: ContentVersion[];
  current_version_id?: string;
  created_at: string;
  updated_at: string;
}
```

- [ ] **Step 5: 添加审稿相关类型**

在文件末尾添加：

```typescript
// ============== Review Types ==============

export interface ReviewScoreRequest {
  project_id: string;
}

export interface ReviewPolishRequest {
  project_id: string;
}

export interface VersionSwitchRequest {
  version_id: string;
}

export interface ReviewCompleteRequest {
  project_id: string;
}

export interface ReviewScoreResponse {
  success: boolean;
  review: ReviewScore;
}

export interface ReviewPolishResponse {
  success: boolean;
  project: Project;
}

export interface VersionsResponse {
  success: boolean;
  versions: ContentVersion[];
}
```

- [ ] **Step 6: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/types/index.ts
git commit -m "feat: add review module TypeScript types"
```

---

### Task 5: 扩展前端 API 服务

**Files:**
- Modify: `frontend/src/services/api.ts`

- [ ] **Step 1: 读取现有 api.ts 确认结构**

Read the full file (already done).

- [ ] **Step 2: 更新 import 语句**

在 import 列表中添加新类型：

```typescript
import type {
  // ... existing types ...
  ReviewScore,
  ReviewDimension,
  DimensionScore,
  ContentVersion,
  ReviewScoreRequest,
  ReviewPolishRequest,
  VersionSwitchRequest,
  ReviewCompleteRequest,
  ReviewScoreResponse,
  ReviewPolishResponse,
  VersionsResponse,
} from '../types';
```

- [ ] **Step 3: 添加审稿 API 方法**

在文件末尾（deleteImage 之后）添加：

```typescript
// ============ Review API ============

export const scoreArticle = async (data: ReviewScoreRequest): Promise<ReviewScoreResponse> => {
  const response = await api.post('/review/score', data);
  return response.data;
};

export const polishArticle = async (data: ReviewPolishRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post('/review/polish', data);
  return response.data;
};

export const getVersions = async (projectId: string): Promise<VersionsResponse> => {
  const response = await api.get(`/review/versions/${projectId}`);
  return response.data;
};

export const switchVersion = async (projectId: string, data: VersionSwitchRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post(`/review/versions/${projectId}/switch`, data);
  return response.data;
};

export const completeReview = async (data: ReviewCompleteRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post('/review/complete', data);
  return response.data;
};
```

- [ ] **Step 4: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/services/api.ts
git commit -m "feat: add review API service methods"
```

---

### Task 6: 创建前端 ReviewPage 组件

**Files:**
- Create: `frontend/src/pages/ReviewPage.tsx`

- [ ] **Step 1: 创建 ReviewPage.tsx 文件**

```typescript
import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Sparkles, Check, Star, Loader2, RotateCcw } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { getProject, scoreArticle, polishArticle, getVersions, switchVersion, completeReview } from '../services/api';
import type { Project, ReviewScore, ContentVersion } from '../types';

// Dimension display names
const DIMENSION_NAMES: Record<string, string> = {
  title: '标题吸引力',
  structure: '文章结构',
  logic: '逻辑连贯性',
  readability: '可读性',
  innovation: '创新性',
  informativeness: '信息量',
  timeliness: '时效性',
  practicality: '实用性',
  appeal: '吸引力',
  resonance: '共鸣度',
  title_ctr: '标题点击率预估',
};

// Star display component
function StarRating({ score }: { score: number }) {
  return (
    <div className="flex gap-0.5">
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          size={16}
          className={star <= score ? 'text-yellow-400 fill-yellow-400' : 'text-gray-300'}
        />
      ))}
    </div>
  );
}

export default function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [scoring, setScoring] = useState(false);
  const [polishing, setPolishing] = useState(false);
  const [versions, setVersions] = useState<ContentVersion[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<string>('');
  const [switchingVersion, setSwitchingVersion] = useState(false);
  const [completing, setCompleting] = useState(false);

  useEffect(() => {
    if (id) {
      loadData(id);
    }
  }, [id]);

  const loadData = async (projectId: string) => {
    try {
      const data = await getProject(projectId);
      setProject(data);
      setSelectedVersionId(data.current_version_id || '');

      // Load versions
      try {
        const versionsResp = await getVersions(projectId);
        setVersions(versionsResp.versions);
      } catch (e) {
        // Ignore if versions can't be loaded
      }
    } catch (error) {
      console.error('Failed to load data:', error);
      alert('加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  const handleScore = async () => {
    if (!project) return;

    setScoring(true);
    try {
      const result = await scoreArticle({ project_id: project.id });
      setProject(prev => prev ? { ...prev, review: result.review } : null);
    } catch (error) {
      console.error('Failed to score article:', error);
      alert('评分失败');
    } finally {
      setScoring(false);
    }
  };

  const handlePolish = async () => {
    if (!project) return;

    setPolishing(true);
    try {
      const result = await polishArticle({ project_id: project.id });
      setProject(result.project);
      setVersions(result.project.content_versions);
      setSelectedVersionId(result.project.current_version_id || '');
      alert('润色完成！');
    } catch (error) {
      console.error('Failed to polish article:', error);
      alert('润色失败');
    } finally {
      setPolishing(false);
    }
  };

  const handleSwitchVersion = async (versionId: string) => {
    if (!project || switchingVersion) return;

    setSwitchingVersion(true);
    try {
      const result = await switchVersion(project.id, { version_id: versionId });
      setProject(result.project);
      setSelectedVersionId(versionId);
    } catch (error) {
      console.error('Failed to switch version:', error);
      alert('切换版本失败');
    } finally {
      setSwitchingVersion(false);
    }
  };

  const handleComplete = async () => {
    if (!project) return;

    setCompleting(true);
    try {
      const result = await completeReview({ project_id: project.id });
      navigate(`/projects/${result.project.id}`);
    } catch (error) {
      console.error('Failed to complete review:', error);
      alert('完成审稿失败');
    } finally {
      setCompleting(false);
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

  const review = project.review;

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
            <h1 className="text-2xl font-bold">{project.title || project.topic.title}</h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              审稿阶段
            </span>
          </div>
        </div>
        <button
          onClick={handleComplete}
          disabled={completing}
          className="btn btn-primary flex items-center gap-2"
        >
          {completing ? (
            <>
              <Loader2 size={20} className="animate-spin" />
              处理中...
            </>
          ) : (
            <>
              <Check size={20} />
              完成审稿
            </>
          )}
        </button>
      </div>

      <div className="grid gap-8 lg:grid-cols-3">
        {/* Left Column: Scoring Panel */}
        <div className="space-y-6">
          {/* Overall Score */}
          {review && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">总体评分</h2>
              <div className="text-center">
                <div className="text-5xl font-bold text-primary-600 mb-2">
                  {review.overall_score}
                </div>
                <StarRating score={review.overall_score} />
                {review.reviewed_at && (
                  <p className="text-sm text-gray-500 mt-2">
                    {new Date(review.reviewed_at).toLocaleString('zh-CN')}
                  </p>
                )}
              </div>
            </div>
          )}

          {/* Dimension Scores */}
          {review && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">各维度评分</h2>
              <div className="space-y-3">
                {review.dimension_scores.map((ds) => (
                  <div key={ds.dimension} className="space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium">
                        {DIMENSION_NAMES[ds.dimension] || ds.dimension}
                      </span>
                      <StarRating score={ds.score} />
                    </div>
                    {ds.comment && (
                      <p className="text-xs text-gray-500">{ds.comment}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Suggestions */}
          {review && review.suggestions.length > 0 && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">改进建议</h2>
              <ul className="space-y-2">
                {review.suggestions.map((suggestion, index) => (
                  <li key={index} className="text-sm text-gray-600 dark:text-gray-300 flex gap-2">
                    <span className="text-primary-500">•</span>
                    {suggestion}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Action Buttons */}
          <div className="card p-6 space-y-4">
            <button
              onClick={handleScore}
              disabled={scoring}
              className="btn btn-primary w-full flex items-center justify-center gap-2"
            >
              {scoring ? (
                <>
                  <Loader2 size={20} className="animate-spin" />
                  评分中...
                </>
              ) : (
                <>
                  <Star size={20} />
                  AI 评分
                </>
              )}
            </button>

            <button
              onClick={handlePolish}
              disabled={polishing || !project.content}
              className="btn btn-secondary w-full flex items-center justify-center gap-2"
            >
              {polishing ? (
                <>
                  <Loader2 size={20} className="animate-spin" />
                  润色中...
                </>
              ) : (
                <>
                  <Sparkles size={20} />
                  AI 润色
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right Column: Content Preview */}
        <div className="lg:col-span-2 space-y-6">
          {/* Version Selector */}
          {versions.length > 0 && (
            <div className="card p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">版本</h2>
                <select
                  value={selectedVersionId}
                  onChange={(e) => handleSwitchVersion(e.target.value)}
                  disabled={switchingVersion}
                  className="input w-64"
                >
                  {versions.map((version) => (
                    <option key={version.id} value={version.id}>
                      {version.description} ({new Date(version.created_at).toLocaleString('zh-CN')})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {/* Article Preview */}
          <div className="card p-6">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <FileText size={20} />
              文章预览
            </h2>
            {project.content ? (
              <div className="prose dark:prose-invert max-w-none">
                <ReactMarkdown>{project.content}</ReactMarkdown>
              </div>
            ) : (
              <div className="text-gray-500 text-center py-12">
                暂无文章内容
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: 修复缺失的 import**

在 import 语句中添加 FileText：

```typescript
import { ArrowLeft, Sparkles, Check, Star, Loader2, RotateCcw, FileText } from 'lucide-react';
```

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/pages/ReviewPage.tsx
git commit -m "feat: add ReviewPage component"
```

---

### Task 7: 集成审稿流程到现有页面

**Files:**
- Modify: `frontend/src/pages/ArticleWriter.tsx`
- Modify: `frontend/src/App.tsx` (or main router file)

- [ ] **Step 1: 更新 ArticleWriter 的 WritingStep 类型**

修改：`type WritingStep = 'outline' | 'article' | 'title' | 'review' | 'completed';`

- [ ] **Step 2: 更新 ArticleWriter 进度条**

在进度条数组中添加审稿步骤：

```typescript
{[
  { id: 'outline', label: '生成大纲', icon: FileText },
  { id: 'article', label: '撰写文章', icon: Sparkles },
  { id: 'title', label: '优化标题', icon: Wand2 },
  { id: 'review', label: 'AI 审稿', icon: Star },
].map((step, index, arr) => {
  // ... existing mapping code
})}
```

需要 import Star: `import { ArrowLeft, FileText, Sparkles, Loader2, Check, Copy, Wand2, Image as ImageIcon, Star } from 'lucide-react';`

- [ ] **Step 3: 更新步骤跳转逻辑**

在标题优化后，点击"下一步"跳转到审稿页面。在合适位置添加：

```typescript
// After title is selected, add a button to go to review
if (currentStep === 'title' && project.content) {
  // Add this in the action buttons area
  <button
    onClick={() => navigate(`/projects/${project.id}/review`)}
    className="btn btn-primary w-full flex items-center justify-center gap-2"
  >
    <Star size={20} />
    下一步：AI 审稿
  </button>
}
```

- [ ] **Step 4: 添加路由**

读取 router 文件（通常是 App.tsx 或 main.tsx），添加审稿页面路由：

```typescript
{
  path: '/projects/:id/review',
  element: <ReviewPage />,
}
```

同时 import ReviewPage：`import ReviewPage from './pages/ReviewPage';`

- [ ] **Step 5: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/pages/ArticleWriter.tsx frontend/src/App.tsx
git commit -m "feat: integrate review phase into workflow"
```

---

### Task 8: 测试并验证功能

**Files:**
- Test: 手动测试

- [ ] **Step 1: 启动后端**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
source venv/bin/activate
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

Expected: Backend starts without errors on http://0.0.0.0:8001

- [ ] **Step 2: 启动前端**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npm run dev
```

Expected: Frontend starts without errors on http://localhost:5174

- [ ] **Step 3: 手动测试**

1. 创建一个新项目
2. 完成选题、大纲、文章、标题各步骤
3. 点击"下一步：AI 审稿"进入审稿页面
4. 点击"AI 评分"验证评分功能
5. 点击"AI 润色"验证润色功能
6. 测试版本切换功能
7. 点击"完成审稿"验证流程跳转

- [ ] **Step 4: 修复发现的问题**

根据测试结果修复任何 bug。

- [ ] **Step 5: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add .
git commit -m "fix: resolve issues found during testing"
```

---

## 计划自审

### 1. Spec 覆盖检查
- ✅ 数据模型扩展（ReviewDimension, DimensionScore, ContentVersion, 更新 ReviewScore/Project）- Task 1
- ✅ Review Agent（score_article, polish_article）- Task 2
- ✅ Review API（score, polish, versions, switch, complete）- Task 3
- ✅ 前端类型扩展 - Task 4
- ✅ 前端 API 服务 - Task 5
- ✅ ReviewPage 组件 - Task 6
- ✅ 流程集成 - Task 7
- ✅ 测试验证 - Task 8

### 2. 占位符扫描
- 没有 TBD/TODO
- 所有步骤都有完整代码
- 所有命令都有明确预期输出

### 3. 类型一致性检查
- 后端 Pydantic 模型与前端 TypeScript 类型一致
- API 请求/响应类型匹配
- 字段名称一致（snake_case vs camelCase 是正常的前后端差异）

---

## 执行选择

Plan complete and saved to `docs/superpowers/plans/2026-04-07-review-module.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
