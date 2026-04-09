# 懒人一键写文功能实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现懒人一键写文功能，用户只需输入主题，系统自动完成搜索、写作、配图全过程。

**Architecture:** 后端创建 LazyWriterAgent 协调整个流程，使用内存存储任务状态，前端轮询获取进度。

**Tech Stack:** FastAPI, Python, React, TypeScript, Tavily, ComfyUI

---

## Task 1: 后端 - 添加数据模型

**Files:**
- Modify: `/Users/wyf-mac/Documents/code/claudecode/article-ai/backend/models/schemas.py`

- [ ] **Step 1: 添加懒人写文相关数据模型**

在 `schemas.py` 文件末尾添加：

```python
# ============== Lazy Writer Schemas ==============

class LazyWriteStatus(str, Enum):
    """懒人写文状态枚举"""
    CREATING_PROJECT = "creating_project"
    SEARCHING = "searching"
    GENERATING_ARTICLE = "generating_article"
    GENERATING_IMAGES = "generating_images"
    INSERTING_IMAGES = "inserting_images"
    COMPLETED = "completed"
    FAILED = "failed"


class LazyWriteRequest(BaseModel):
    """懒人写文启动请求"""
    topic: str


class LazyWriteStatusResponse(BaseModel):
    """懒人写文状态响应"""
    task_id: Optional[str] = None
    status: LazyWriteStatus
    message: str
    progress: int  # 0-100
    project_id: Optional[str] = None
    error: Optional[str] = None


class LazyWriteTask(BaseModel):
    """懒人写文任务（内存存储）"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: LazyWriteStatus = LazyWriteStatus.CREATING_PROJECT
    message: str = "正在创建项目..."
    progress: int = 0
    project_id: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
```

- [ ] **Step 2: 验证文件语法**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && python -c "from models.schemas import LazyWriteStatus, LazyWriteRequest, LazyWriteStatusResponse, LazyWriteTask; print('Import successful')"`
Expected: `Import successful`

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/models/schemas.py
git commit -m "feat: add lazy writer data models"
```

---

## Task 2: 后端 - 创建 LazyWriterAgent

**Files:**
- Create: `/Users/wyf-mac/Documents/code/claudecode/article-ai/backend/core/lazy_writer_agent.py`

- [ ] **Step 1: 创建 LazyWriterAgent 类**

```python
"""
Lazy Writer Agent - 懒人一键写文协调器
"""
import re
import uuid
import logging
from typing import List, Tuple, Callable, Optional
from pathlib import Path

from models.schemas import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    ProjectStatus,
    SearchResult,
    ResearchItem,
    ImageItem,
    LazyWriteStatus,
)
from core.llm_client import get_llm_client, Message
from core.search_provider import get_search_provider
from core.comfyui import get_comfyui_client
from config import get_settings

logger = logging.getLogger(__name__)

# 用户提供的文章生成提示词
LAZY_WRITER_PROMPT = """你是一位专业的微信公众号文章写作专家。请根据以下搜索结果和用户主题，创作一篇高质量的微信公众号文章。

要求：
1. 文章结构清晰，包含引人入胜的开头、详细的正文和总结性的结尾
2. 语言生动有趣，符合微信公众号读者的阅读习惯
3. 合理使用搜索结果中的信息，但不要简单堆砌
4. 文章长度在1500-2500字左右
5. 在文章中合适的位置插入图片占位符，格式为：[[IMG_PROMPT: 英文图片描述]]
   - 图片描述要用英文
   - 每300-500字插入一张图片
   - 图片描述要具体、生动，符合上下文内容
   - 例如：[[IMG_PROMPT: A beautiful sunset over mountain landscape with warm orange colors]]

用户主题：{topic}

搜索结果：
{search_results}

请开始创作："""


class LazyWriterAgent:
    def __init__(self):
        self.settings = get_settings()
        self.llm_client = get_llm_client()
        self.search_provider = get_search_provider()
        self.comfyui_client = get_comfyui_client()

    def _load_project(self, project_id: str) -> Project:
        """加载项目"""
        from api.projects import _load_project
        return _load_project(project_id)

    def _save_project(self, project: Project) -> None:
        """保存项目"""
        from api.projects import _save_project
        _save_project(project)

    async def _create_project(self, topic: str) -> Project:
        """创建新项目"""
        project = Project(
            title=topic,
            status=ProjectStatus.TOPIC_SELECTION,
        )
        self._save_project(project)
        logger.info(f"Created project: {project.id}")
        return project

    async def _search_topic(self, topic: str) -> Tuple[List[SearchResult], List[str]]:
        """搜索主题相关内容"""
        # 文本搜索
        search_results = await self.search_provider.search(topic, num_results=10)
        logger.info(f"Found {len(search_results)} search results")
        
        # 图片搜索占位（Tavily 图片搜索需要单独实现，这里先返回空列表）
        image_urls = []
        
        return search_results, image_urls

    async def _save_search_results(
        self,
        project_id: str,
        search_results: List[SearchResult],
        image_urls: List[str]
    ) -> None:
        """保存搜索结果到项目"""
        project = self._load_project(project_id)
        
        # 将搜索结果转换为 ResearchItem
        for result in search_results:
            research_item = ResearchItem(
                id=str(uuid.uuid4()),
                title=result.title,
                url=result.url,
                summary=result.snippet,
                content=result.snippet,
                confirmed=True
            )
            project.research.append(research_item)
        
        project.updated_at = __import__("datetime").datetime.now()
        self._save_project(project)
        logger.info(f"Saved {len(search_results)} research items to project {project_id}")

    async def _generate_article(
        self,
        topic: str,
        search_results: List[SearchResult]
    ) -> str:
        """使用 LLM 生成文章"""
        # 格式化搜索结果
        search_text = "\n\n".join([
            f"【{i+1}】{result.title}\n{result.snippet}\nURL: {result.url}"
            for i, result in enumerate(search_results)
        ])
        
        # 构建提示词
        prompt = LAZY_WRITER_PROMPT.format(
            topic=topic,
            search_results=search_text
        )
        
        messages = [
            Message(role="system", content="你是一位专业的微信公众号文章写作专家。"),
            Message(role="user", content=prompt)
        ]
        
        logger.info("Generating article with LLM...")
        article = await self.llm_client.chat(messages, temperature=0.7)
        logger.info(f"Article generated, length: {len(article)} characters")
        
        return article

    def _extract_img_prompts(self, article_content: str) -> List[Tuple[int, str]]:
        """从文章中提取 IMG_PROMPT 标签"""
        pattern = r'\[\[IMG_PROMPT:\s*(.*?)\s*\]\]'
        matches = list(re.finditer(pattern, article_content))
        
        prompts = []
        for match in matches:
            prompts.append((match.start(), match.group(1)))
        
        logger.info(f"Extracted {len(prompts)} image prompts")
        return prompts

    async def _generate_images(
        self,
        img_prompts: List[Tuple[int, str]],
        status_callback: Callable[[LazyWriteStatus, str, int], None]
    ) -> List[Tuple[int, ImageItem]]:
        """生成图片"""
        images = []
        total = len(img_prompts)
        
        for i, (position, prompt) in enumerate(img_prompts):
            progress = 60 + int((i / total) * 25)
            status_callback(
                LazyWriteStatus.GENERATING_IMAGES,
                f"正在生成第 {i+1}/{total} 张图片...",
                progress
            )
            
            try:
                # 生成图片
                img_data = await self.comfyui_client.generate_image(
                    prompt=prompt,
                    width=1024,
                    height=768,
                    steps=9,
                    cfg=1.0,
                    sampler_name="euler",
                    seed=0
                )
                
                if img_data:
                    # 保存图片
                    images_path = self.settings.data_dir / "images"
                    images_path.mkdir(parents=True, exist_ok=True)
                    
                    img_id = str(uuid.uuid4())
                    img_filename = f"{img_id}.png"
                    img_path = images_path / img_filename
                    
                    with open(img_path, "wb") as f:
                        f.write(img_data)
                    
                    # 创建 ImageItem
                    image_item = ImageItem(
                        id=img_id,
                        url=f"/api/images/static/{img_filename}",
                        local_path=str(img_path),
                        source="comfyui",
                        prompt=prompt,
                        selected=True
                    )
                    images.append((position, image_item))
                    logger.info(f"Generated image {i+1}/{total}: {img_id}")
                else:
                    logger.warning(f"Failed to generate image for prompt: {prompt}")
            except Exception as e:
                logger.error(f"Error generating image {i+1}: {e}")
        
        return images

    def _insert_images(
        self,
        article_content: str,
        images: List[Tuple[int, ImageItem]]
    ) -> str:
        """将图片插入文章"""
        # 按位置倒序处理，避免插入影响后续位置
        sorted_images = sorted(images, key=lambda x: x[0], reverse=True)
        
        result = article_content
        pattern = r'\[\[IMG_PROMPT:\s*.*?\s*\]\]'
        
        for position, image_item in sorted_images:
            # 构建 Markdown 图片语法
            img_markdown = f"\n\n![{image_item.prompt}]({image_item.url})\n\n"
            
            # 替换标签
            # 先找到匹配的标签
            matches = list(re.finditer(pattern, result))
            # 找到最接近 position 的匹配
            best_match = None
            for match in matches:
                if best_match is None or abs(match.start() - position) < abs(best_match.start() - position):
                    best_match = match
            
            if best_match:
                result = result[:best_match.start()] + img_markdown + result[best_match.end():]
        
        logger.info("Images inserted into article")
        return result

    async def run_full_flow(
        self,
        topic: str,
        task_id: str,
        status_callback: Callable[[LazyWriteStatus, str, int], None]
    ) -> Project:
        """执行完整流程"""
        try:
            # 步骤1: 创建项目
            status_callback(LazyWriteStatus.CREATING_PROJECT, "正在创建项目...", 5)
            project = await self._create_project(topic)
            
            # 步骤2: Tavily 搜索
            status_callback(LazyWriteStatus.SEARCHING, "正在搜索资料...", 15)
            search_results, image_urls = await self._search_topic(topic)
            await self._save_search_results(project.id, search_results, image_urls)
            
            # 步骤3: 生成文章（带 [[IMG_PROMPT:]] 标签）
            status_callback(LazyWriteStatus.GENERATING_ARTICLE, "正在生成文章...", 40)
            article_content = await self._generate_article(topic, search_results)
            
            project = self._load_project(project.id)
            project.content = article_content
            project.status = ProjectStatus.WRITING
            project.updated_at = __import__("datetime").datetime.now()
            self._save_project(project)
            
            # 步骤4: 提取 IMG_PROMPT 并生成图片
            status_callback(LazyWriteStatus.GENERATING_IMAGES, "正在生成图片...", 60)
            img_prompts_with_pos = self._extract_img_prompts(article_content)
            images_with_pos = await self._generate_images(img_prompts_with_pos, status_callback)
            
            # 步骤5: 替换标签为实际图片 Markdown
            status_callback(LazyWriteStatus.INSERTING_IMAGES, "正在插入图片...", 90)
            final_content = self._insert_images(article_content, images_with_pos)
            
            # 保存图片和最终文章
            project = self._load_project(project.id)
            project.content = final_content
            project.images = [img for _, img in images_with_pos]
            project.status = ProjectStatus.COMPLETED
            project.updated_at = __import__("datetime").datetime.now()
            self._save_project(project)
            
            status_callback(LazyWriteStatus.COMPLETED, "完成！", 100)
            return project
            
        except Exception as e:
            logger.error(f"Error in lazy writer flow: {e}")
            import traceback
            traceback.print_exc()
            raise


# Singleton instance
_lazy_writer_agent: Optional[LazyWriterAgent] = None


def get_lazy_writer_agent() -> LazyWriterAgent:
    """获取 LazyWriterAgent 单例"""
    global _lazy_writer_agent
    if _lazy_writer_agent is None:
        _lazy_writer_agent = LazyWriterAgent()
    return _lazy_writer_agent
```

- [ ] **Step 2: 验证文件语法**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && python -c "from core.lazy_writer_agent import LazyWriterAgent, get_lazy_writer_agent; print('Import successful')"`
Expected: `Import successful`

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/core/lazy_writer_agent.py
git commit -m "feat: add LazyWriterAgent"
```

---

## Task 3: 后端 - 创建 API 端点

**Files:**
- Create: `/Users/wyf-mac/Documents/code/claudecode/article-ai/backend/api/lazy_writer.py`

- [ ] **Step 1: 创建 API 端点文件**

```python
"""
Lazy Writer API - 懒人一键写文 API 端点
"""
import asyncio
from fastapi import APIRouter, HTTPException
from typing import Dict

from models.schemas import (
    LazyWriteRequest,
    LazyWriteStatusResponse,
    LazyWriteTask,
    LazyWriteStatus,
)
from core.lazy_writer_agent import get_lazy_writer_agent

router = APIRouter()

# 内存存储任务状态
_lazy_write_tasks: Dict[str, LazyWriteTask] = {}


@router.post("/start", response_model=LazyWriteStatusResponse)
async def start_lazy_write(request: LazyWriteRequest):
    """启动懒人写文流程"""
    task = LazyWriteTask()
    _lazy_write_tasks[task.id] = task
    
    agent = get_lazy_writer_agent()
    
    # 后台运行任务
    async def run_task():
        try:
            def update_status(status: LazyWriteStatus, msg: str, prog: int):
                if task.id in _lazy_write_tasks:
                    _lazy_write_tasks[task.id].status = status
                    _lazy_write_tasks[task.id].message = msg
                    _lazy_write_tasks[task.id].progress = prog
            
            project = await agent.run_full_flow(
                request.topic,
                task.id,
                update_status
            )
            if task.id in _lazy_write_tasks:
                _lazy_write_tasks[task.id].project_id = project.id
        except Exception as e:
            if task.id in _lazy_write_tasks:
                _lazy_write_tasks[task.id].status = LazyWriteStatus.FAILED
                _lazy_write_tasks[task.id].error = str(e)
                _lazy_write_tasks[task.id].message = f"失败: {str(e)}"
    
    asyncio.create_task(run_task())
    return LazyWriteStatusResponse(
        task_id=task.id,
        status=task.status,
        message=task.message,
        progress=task.progress
    )


@router.get("/status/{task_id}", response_model=LazyWriteStatusResponse)
async def get_lazy_write_status(task_id: str):
    """获取任务状态"""
    task = _lazy_write_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return LazyWriteStatusResponse(
        task_id=task.id,
        status=task.status,
        message=task.message,
        progress=task.progress,
        project_id=task.project_id,
        error=task.error
    )
```

- [ ] **Step 2: 验证文件语法**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && python -c "from api.lazy_writer import router; print('Import successful')"`
Expected: `Import successful`

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/api/lazy_writer.py
git commit -m "feat: add lazy writer API endpoints"
```

---

## Task 4: 后端 - 注册路由

**Files:**
- Modify: `/Users/wyf-mac/Documents/code/claudecode/article-ai/backend/main.py`

- [ ] **Step 1: 导入并注册 lazy_writer 路由**

在 `main.py` 第 9 行的 imports 中添加：

```python
from api import settings, projects, topics, writing, research, images, review, prompts, lazy_writer
```

在第 51 行后添加：

```python
app.include_router(lazy_writer.router, prefix="/api/lazy-writer", tags=["lazy-writer"])
```

- [ ] **Step 2: 验证修改**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && python -c "import main; print('Import successful')"`
Expected: `Import successful`

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add backend/main.py
git commit -m "feat: register lazy writer routes"
```

---

## Task 5: 前端 - 添加类型定义

**Files:**
- Modify: `/Users/wyf-mac/Documents/code/claudecode/article-ai/frontend/src/types/index.ts`

- [ ] **Step 1: 添加懒人写文相关类型**

在 `types/index.ts` 文件末尾添加：

```typescript
// ============== Lazy Writer Types ==============

export type LazyWriteStatus = 'creating_project' | 'searching' | 'generating_article' | 
                              'generating_images' | 'inserting_images' | 'completed' | 'failed';

export interface LazyWriteRequest {
  topic: string;
}

export interface LazyWriteStatusResponse {
  task_id?: string;
  status: LazyWriteStatus;
  message: string;
  progress: number;
  project_id?: string;
  error?: string;
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/types/index.ts
git commit -m "feat: add lazy writer types"
```

---

## Task 6: 前端 - 添加 API 服务

**Files:**
- Modify: `/Users/wyf-mac/Documents/code/claudecode/article-ai/frontend/src/services/api.ts`

- [ ] **Step 1: 导入新增类型**

在第 51 行的 import 语句中添加：

```typescript
  LazyWriteRequest,
  LazyWriteStatusResponse,
```

- [ ] **Step 2: 添加懒人写文 API 方法**

在 `api.ts` 文件末尾（`export default api;` 之前）添加：

```typescript
// ============ Lazy Writer API ============

export const startLazyWrite = async (topic: string): Promise<LazyWriteStatusResponse> => {
  const response = await api.post('/lazy-writer/start', { topic });
  return response.data;
};

export const getLazyWriteStatus = async (taskId: string): Promise<LazyWriteStatusResponse> => {
  const response = await api.get(`/lazy-writer/status/${taskId}`);
  return response.data;
};
```

- [ ] **Step 3: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/services/api.ts
git commit -m "feat: add lazy writer API services"
```

---

## Task 7: 前端 - 创建 LazyWriter 页面

**Files:**
- Create: `/Users/wyf-mac/Documents/code/claudecode/article-ai/frontend/src/pages/LazyWriter.tsx`

- [ ] **Step 1: 创建 LazyWriter 页面组件**

```typescript
import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Circle, Loader2 } from 'lucide-react';
import { startLazyWrite, getLazyWriteStatus } from '../services/api';
import type { LazyWriteStatus, LazyWriteStatusResponse } from '../types';

const STEPS: { status: LazyWriteStatus; label: string }[] = [
  { status: 'creating_project', label: '创建项目' },
  { status: 'searching', label: '搜索资料（Tavily 图文搜索）' },
  { status: 'generating_article', label: '生成文章（LLM）' },
  { status: 'generating_images', label: '生成图片（ComfyUI）' },
  { status: 'inserting_images', label: '插入图片到文章' },
  { status: 'completed', label: '完成' },
];

export default function LazyWriter() {
  const navigate = useNavigate();
  const [topic, setTopic] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentStatus, setCurrentStatus] = useState<LazyWriteStatusResponse | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const startGeneration = async () => {
    if (!topic.trim()) return;
    
    setIsGenerating(true);
    try {
      const response = await startLazyWrite(topic.trim());
      setCurrentStatus(response);
      setTaskId(response.task_id || null);
    } catch (error) {
      console.error('Failed to start lazy write:', error);
      setIsGenerating(false);
    }
  };

  useEffect(() => {
    if (!taskId || !isGenerating) return;

    const pollStatus = async () => {
      try {
        const status = await getLazyWriteStatus(taskId);
        setCurrentStatus(status);
        
        if (status.status === 'completed' && status.project_id) {
          setIsGenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
          }
          // 跳转到项目编辑页面
          setTimeout(() => {
            navigate(`/projects/${status.project_id}`);
          }, 1000);
        } else if (status.status === 'failed') {
          setIsGenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
          }
        }
      } catch (error) {
        console.error('Failed to poll status:', error);
      }
    };

    pollIntervalRef.current = setInterval(pollStatus, 1000);

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, [taskId, isGenerating, navigate]);

  const getStepStatus = (stepStatus: LazyWriteStatus) => {
    if (!currentStatus) return 'pending';
    
    const currentStepIndex = STEPS.findIndex(s => s.status === currentStatus.status);
    const stepIndex = STEPS.findIndex(s => s.status === stepStatus);
    
    if (stepIndex < currentStepIndex) return 'completed';
    if (stepIndex === currentStepIndex) return 'current';
    return 'pending';
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <h1 className="text-xl font-bold">懒人一键写文</h1>
        </div>
      </header>

      <div className="max-w-2xl mx-auto px-6 py-8">
        {!isGenerating && !currentStatus?.project_id ? (
          /* Input Form */
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-8">
            <div className="space-y-6">
              <div>
                <label className="block text-lg font-medium mb-3">
                  请输入文章主题：
                </label>
                <input
                  type="text"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  placeholder="例如：AI 如何改变我们的生活"
                  className="w-full px-4 py-3 bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none"
                  onKeyDown={(e) => e.key === 'Enter' && startGeneration()}
                />
              </div>
              
              <div className="text-center">
                <button
                  onClick={startGeneration}
                  disabled={!topic.trim()}
                  className="px-8 py-3 bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium rounded-lg transition-colors"
                >
                  一键生成文章
                </button>
              </div>
            </div>
          </div>
        ) : (
          /* Progress Display */
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-8">
            {/* Progress Bar */}
            <div className="mb-8">
              <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-2">
                <span>进度</span>
                <span>{currentStatus?.progress || 0}%</span>
              </div>
              <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-3">
                <div
                  className="bg-primary-600 h-3 rounded-full transition-all duration-300"
                  style={{ width: `${currentStatus?.progress || 0}%` }}
                />
              </div>
            </div>

            {/* Steps */}
            <div className="space-y-4">
              {STEPS.slice(0, -1).map((step) => {
                const status = getStepStatus(step.status);
                return (
                  <div key={step.status} className="flex items-center gap-4">
                    {status === 'completed' ? (
                      <CheckCircle2 size={24} className="text-green-500 flex-shrink-0" />
                    ) : status === 'current' ? (
                      <Loader2 size={24} className="text-primary-500 animate-spin flex-shrink-0" />
                    ) : (
                      <Circle size={24} className="text-gray-300 dark:text-gray-600 flex-shrink-0" />
                    )}
                    <span className={`font-medium ${
                      status === 'current' 
                        ? 'text-primary-600 dark:text-primary-400' 
                        : status === 'completed'
                          ? 'text-gray-900 dark:text-gray-100'
                          : 'text-gray-400 dark:text-gray-500'
                    }`}>
                      {step.label}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Status Message */}
            <div className="mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
              <p className={`text-center ${
                currentStatus?.status === 'failed' 
                  ? 'text-red-600 dark:text-red-400' 
                  : 'text-gray-600 dark:text-gray-400'
              }`}>
                {currentStatus?.message || '正在准备...'}
              </p>
              {currentStatus?.status === 'completed' && (
                <p className="text-center text-green-600 dark:text-green-400 mt-2 font-medium">
                  即将跳转到编辑页面...
                </p>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/pages/LazyWriter.tsx
git commit -m "feat: add LazyWriter page"
```

---

## Task 8: 前端 - 添加路由和导航

**Files:**
- Modify: `/Users/wyf-mac/Documents/code/claudecode/article-ai/frontend/src/App.tsx`

- [ ] **Step 1: 导入 LazyWriter 组件和图标**

在第 8 行后添加：

```typescript
import LazyWriter from './pages/LazyWriter';
import { Zap } from 'lucide-react';
```

- [ ] **Step 2: 添加侧边栏导航链接**

在第 28 行后添加：

```typescript
            <SidebarLink to="/lazy-writer" icon={<Zap size={20} />} label="懒人一键写文" />
```

- [ ] **Step 3: 添加路由**

在第 37 行后添加：

```typescript
            <Route path="/lazy-writer" element={<LazyWriter />} />
```

- [ ] **Step 4: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/App.tsx
git commit -m "feat: add lazy writer route and navigation"
```

---

## Task 9: 测试和验证

- [ ] **Step 1: 启动后端服务**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend && source venv/bin/activate && python main.py`
Expected: 后端服务在 http://0.0.0.0:8001 启动

- [ ] **Step 2: 启动前端服务（新终端）**

Run: `cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend && npm run dev`
Expected: 前端服务在 http://localhost:5174 启动

- [ ] **Step 3: 访问懒人一键写文页面**

打开浏览器访问：http://localhost:5174/lazy-writer
Expected: 看到懒人一键写文页面

- [ ] **Step 4: 测试完整流程**

输入主题，点击"一键生成文章"，观察进度显示，最终跳转到文章编辑页面

---

## 总结

所有任务完成后，懒人一键写文功能将完整可用：
- 用户只需输入主题
- 系统自动搜索资料
- LLM 生成带图片占位符的文章
- ComfyUI 生成图片并插入文章
- 完成后自动跳转到编辑页面
