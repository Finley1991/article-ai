# 懒人一键写文功能设计文档

## 概述

提供极简的一键式微信文章生成体验。用户只需输入主题，系统自动完成搜索、写作、配图全过程。

## 目标

1. 极简操作：只需输入主题，一键完成
2. 全自动化：搜索 → 写作 → 配图 → 排版
3. 进度可视化：清晰展示每个步骤的进度
4. 独立入口：单独的"懒人一键写文"导航入口

## 用户流程

```
1. 进入"懒人一键写文"页面
   ↓
2. 输入主题（文本框）
   ↓
3. 点击"一键生成"按钮
   ↓
4. 显示进度条 + 步骤说明：
   - [ ] 创建项目
   - [ ] 搜索资料（Tavily 图文搜索）
   - [ ] 生成文章（LLM）
   - [ ] 生成图片（ComfyUI）
   - [ ] 插入图片到文章
   ↓
5. 完成后跳转到文章编辑器页面
```

## 数据模型

### 后端新增模型（`models/schemas.py`）

```python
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


# 内存中的任务状态存储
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

## 后端设计

### 1. LazyWriterAgent（`core/lazy_writer_agent.py`）

核心协调类，负责串联整个流程：

```python
class LazyWriterAgent:
    def __init__(self):
        self.project_manager = get_project_manager()
        self.search_provider = get_search_provider()
        self.llm_client = get_llm_client()
        self.comfyui_client = get_comfyui_client()
    
    async def run_full_flow(
        self,
        topic: str,
        task_id: str,
        status_callback: Callable[[LazyWriteStatus, str, int], None]
    ) -> Project:
        """执行完整流程"""
        # 步骤1: 创建项目
        status_callback(LazyWriteStatus.CREATING_PROJECT, "正在创建项目...", 5)
        project = await self._create_project(topic)
        
        # 步骤2: Tavily 搜索
        status_callback(LazyWriteStatus.SEARCHING, "正在搜索资料...", 15)
        search_results, image_results = await self._search_topic(topic)
        await self._save_search_results(project.id, search_results, image_results)
        
        # 步骤3: 生成文章（带 [[IMG_PROMPT:]] 标签）
        status_callback(LazyWriteStatus.GENERATING_ARTICLE, "正在生成文章...", 40)
        article_content = await self._generate_article(topic, search_results)
        project = await self.project_manager.update_project(
            project.id,
            ProjectUpdate(content=article_content, status=ProjectStatus.WRITING)
        )
        
        # 步骤4: 提取 IMG_PROMPT 并生成图片
        status_callback(LazyWriteStatus.GENERATING_IMAGES, "正在生成图片...", 60)
        img_prompts = self._extract_img_prompts(article_content)
        images = await self._generate_images(img_prompts, status_callback)
        
        # 步骤5: 替换标签为实际图片 Markdown
        status_callback(LazyWriteStatus.INSERTING_IMAGES, "正在插入图片...", 90)
        final_content = self._insert_images(article_content, images)
        project = await self.project_manager.update_project(
            project.id,
            ProjectUpdate(
                content=final_content,
                images=images,
                status=ProjectStatus.COMPLETED
            )
        )
        
        status_callback(LazyWriteStatus.COMPLETED, "完成！", 100)
        return project
```

### 2. API 端点（`api/lazy_writer.py`）

```python
# 内存存储任务状态
_lazy_write_tasks: Dict[str, LazyWriteTask] = {}

router = APIRouter(prefix="/api/lazy-writer", tags=["lazy-writer"])

@router.post("/start", response_model=LazyWriteStatusResponse)
async def start_lazy_write(request: LazyWriteRequest):
    """启动懒人写文流程"""
    task = LazyWriteTask()
    _lazy_write_tasks[task.id] = task
    
    # 后台运行任务
    async def run_task():
        agent = LazyWriterAgent()
        try:
            def update_status(status: LazyWriteStatus, msg: str, prog: int):
                _lazy_write_tasks[task.id].status = status
                _lazy_write_tasks[task.id].message = msg
                _lazy_write_tasks[task.id].progress = prog
            
            project = await agent.run_full_flow(
                request.topic,
                task.id,
                update_status
            )
            _lazy_write_tasks[task.id].project_id = project.id
        except Exception as e:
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
        status=task.status,
        message=task.message,
        progress=task.progress,
        project_id=task.project_id,
        error=task.error
    )
```

### 3. 提示词

使用用户提供的提示词生成文章，要求包含 `[[IMG_PROMPT: English description]]` 标签。

## 前端设计

### 1. 新增页面：`LazyWriter.tsx`

```
┌─────────────────────────────────────────────────────────┐
│  ← 返回                懒人一键写文                      │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  请输入文章主题：                                 │   │
│  │  ┌─────────────────────────────────────────┐   │   │
│  │  │  例如：AI 如何改变我们的生活             │   │   │
│  │  └─────────────────────────────────────────┘   │   │
│  │                                                   │   │
│  │         [ 一键生成文章 ]                         │   │
│  └─────────────────────────────────────────────────┘   │
│                                                           │
│  进度显示区域（生成中显示）：                            │
│                                                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  ████████████░░░░░░░░░░░░  45%                  │   │
│  │                                                   │   │
│  │  ✓ 创建项目                                        │   │
│  │  ✓ 搜索资料（Tavily 图文搜索）                    │   │
│  │  ○ 生成文章（LLM）← 当前步骤                     │   │
│  │  ○ 生成图片（ComfyUI）                            │   │
│  │  ○ 插入图片到文章                                 │   │
│  │                                                   │   │
│  │  正在生成文章...                                   │   │
│  └─────────────────────────────────────────────────┘   │
│                                                           │
└─────────────────────────────────────────────────────────┘
```

### 2. API 服务（`services/api.ts` 新增）

```typescript
export interface LazyWriteStatusResponse {
  status: 'creating_project' | 'searching' | 'generating_article' | 
          'generating_images' | 'inserting_images' | 'completed' | 'failed';
  message: string;
  progress: number;
  project_id?: string;
  error?: string;
}

export const lazyWriterApi = {
  start: async (topic: string): Promise<LazyWriteStatusResponse> => {
    const res = await fetch(`${API_BASE}/lazy-writer/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic })
    });
    return res.json();
  },

  getStatus: async (taskId: string): Promise<LazyWriteStatusResponse> => {
    const res = await fetch(`${API_BASE}/lazy-writer/status/${taskId}`);
    return res.json();
  }
};
```

### 3. 路由和导航

- `App.tsx` 中添加路由：`/lazy-writer` → `LazyWriter`
- 侧边栏添加"懒人一键写文"导航项

## 实现顺序

1. 后端：添加数据模型到 `schemas.py`
2. 后端：创建 `LazyWriterAgent` (`core/lazy_writer_agent.py`)
3. 后端：创建 API 端点 (`api/lazy_writer.py`)
4. 后端：在 `main.py` 中注册路由
5. 前端：添加 API 类型和方法 (`services/api.ts`)
6. 前端：创建 `LazyWriter.tsx` 页面
7. 前端：添加路由和导航 (`App.tsx`)
8. 测试端到端流程

## 注意事项

- 任务状态存储在内存中，服务重启后丢失
- 图片生成可能较慢，需要合理的超时处理
- 生成完成后自动跳转到项目编辑页面
