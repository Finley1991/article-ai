# Phase 5: 图片模块设计文档

> **日期:** 2026-04-06  
> **版本:** 1.0  
> **状态:** 待实现

## 概述

图片模块为文章写作平台提供完整的图片管理功能，支持多种图片来源（搜索和 AI 生成），并与编辑器无缝集成。

### 目标
- 支持封面图和文章内图片双重使用场景
- 集成所有图片源：Tavily 图片搜索 + Unsplash + Pexels + ComfyUI 生成
- 提供混合工作流：独立的图片管理面板 + 编辑器内按需插入
- 完整复用 NovelComic 项目的 ComfyUI 代码
- 支持两种图片使用方式：Markdown 插入 + 独立的 selected 图片列表

---

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                     前端 (React)                         │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐    ┌──────────────────────────────┐  │
│  │  ArticleEditor│───▶│     ImagePanel (弹窗)        │  │
│  │  (编辑器)     │    │  ┌─────────────────────────┐ │  │
│  └──────────────┘    │  │ 搜索 / 生成 / 已选 标签 │ │  │
│                       │  └─────────────────────────┘ │  │
│                       └──────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   后端 (FastAPI)                         │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────┐  │
│  │              api/images.py                        │  │
│  │  - POST /search                                   │  │
│  │  - POST /generate                                 │  │
│  │  - GET /{project_id}                              │  │
│  │  - POST /select                                   │  │
│  └──────────────────────────────────────────────────┘  │
│                            │                             │
│            ┌───────────────┴───────────────┐           │
│            ▼                               ▼           │
│  ┌──────────────────┐        ┌──────────────────┐   │
│  │ image_provider   │        │    comfyui.py    │   │
│  │ (统一图片源接口) │        │  (AI 图片生成)   │   │
│  └──────────────────┘        └──────────────────┘   │
│         │                                              │
│    ┌────┼────┬────────────┬───────────┐             │
│    ▼    ▼    ▼            ▼           ▼             │
│ Tavily Unsplash Pexels  本地存储   Project.images   │
└─────────────────────────────────────────────────────────┘
```

### 组件职责

| 组件 | 职责 |
|------|------|
| `ImagePanel` | 前端集成式图片管理面板 |
| `api/images.py` | 图片 API 端点 |
| `ImageProvider` | 统一图片源封装 |
| `ComfyUIClient` | AI 图片生成客户端 |
| `Project.images` | 项目图片存储 |

---

## 数据模型

### 扩展现有模型

**文件:** `backend/models/schemas.py`

```python
class ImageSource(str, Enum):
    """图片来源枚举"""
    TAVILY = "tavily"
    UNSPLASH = "unsplash"
    PEXELS = "pexels"
    COMFYUI = "comfyui"


class ImageSearchResult(BaseModel):
    """图片搜索结果（临时结果，未保存到项目）"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str
    thumbnail_url: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    source: ImageSource
    title: Optional[str] = None
    author: Optional[str] = None
    attribution: Optional[str] = None  # Unsplash/Pexels 署名


# 现有 ImageItem 保持不变，已足够使用
# class ImageItem(BaseModel):
#     id: str
#     url: str
#     local_path: Optional[str] = None
#     source: str  # "tavily", "unsplash", "pexels", "comfyui"
#     prompt: Optional[str] = None
#     selected: bool = False
```

### API 请求/响应模型

```python
class ImageSearchRequest(BaseModel):
    """图片搜索请求"""
    project_id: str
    query: str
    source: ImageSource = ImageSource.TAVILY
    num_results: int = 20


class ImageGenerateRequest(BaseModel):
    """图片生成请求"""
    project_id: str
    prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    steps: int = 30
    cfg: float = 7.0
    sampler_name: Optional[str] = None
    seed: int = 0


class SelectImagesRequest(BaseModel):
    """选择/保存图片请求"""
    project_id: str
    images: List[ImageItem]
    mark_as_selected: bool = True  # true=设为精选, false=仅保存


class ImageSearchResponse(BaseModel):
    """图片搜索响应"""
    success: bool
    results: List[ImageSearchResult]


class ImageGenerateResponse(BaseModel):
    """图片生成响应"""
    success: bool
    image: Optional[ImageItem] = None


class ImagesResponse(BaseModel):
    """获取项目图片响应"""
    success: bool
    images: List[ImageItem]
```

---

## API 设计

**文件:** `backend/api/images.py`

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/images/search` | POST | 搜索图片 |
| `/api/images/generate` | POST | 生成图片 |
| `/api/images/{project_id}` | GET | 获取项目图片列表 |
| `/api/images/select` | POST | 选择/保存图片 |
| `/api/images/{project_id}/{image_id}` | DELETE | 删除图片 |

### POST /api/images/search

搜索图片，支持多个来源。

**请求:**
```json
{
  "project_id": "uuid",
  "query": "风景图片",
  "source": "tavily",
  "num_results": 20
}
```

**响应:**
```json
{
  "success": true,
  "results": [
    {
      "id": "uuid",
      "url": "https://...",
      "thumbnail_url": "https://...",
      "width": 1024,
      "height": 768,
      "source": "tavily",
      "title": "美丽的风景"
    }
  ]
}
```

### POST /api/images/generate

使用 ComfyUI 生成图片。

**请求:**
```json
{
  "project_id": "uuid",
  "prompt": "a beautiful landscape",
  "negative_prompt": "bad quality",
  "width": 1024,
  "height": 1024,
  "steps": 30,
  "cfg": 7.0,
  "seed": 0
}
```

**响应:**
```json
{
  "success": true,
  "image": {
    "id": "uuid",
    "url": "/api/images/static/uuid.png",
    "local_path": "data/images/project-id/uuid.png",
    "source": "comfyui",
    "prompt": "a beautiful landscape",
    "selected": false
  }
}
```

### POST /api/images/select

保存图片到项目，可选择是否设为精选。

**请求:**
```json
{
  "project_id": "uuid",
  "images": [...],
  "mark_as_selected": true
}
```

---

## 核心组件实现

### ImageProvider

**文件:** `backend/core/image_provider.py`

统一封装所有图片源：

```python
class ImageProvider:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def search_tavily(
        self, query: str, num_results: int
    ) -> List[ImageSearchResult]:
        """使用 Tavily 搜索图片"""
        pass

    async def search_unsplash(
        self, query: str, num_results: int
    ) -> List[ImageSearchResult]:
        """使用 Unsplash 搜索图片"""
        pass

    async def search_pexels(
        self, query: str, num_results: int
    ) -> List[ImageSearchResult]:
        """使用 Pexels 搜索图片"""
        pass

    async def search_all(
        self, query: str, num_results: int
    ) -> List[ImageSearchResult]:
        """搜索所有来源并合并结果"""
        pass

    async def save_image_locally(
        self, image_url: str, project_id: str
    ) -> str:
        """下载图片到本地，返回本地路径"""
        pass
```

### ComfyUIClient

**文件:** `backend/core/comfyui.py`

从 NovelComic 项目复制，做以下简化：
- 移除 workflow 存储和管理逻辑
- 使用固定的默认工作流配置
- 保留核心生成逻辑：`_queue_prompt`, `_get_history`, `_get_image`, `generate_image`

### 图片本地存储

- 目录结构: `data/images/{project_id}/{image_id}.png`
- 通过静态文件服务访问: `/api/images/static/{project_id}/{image_id}.png`

---

## 前端组件设计

### ImagePanel 组件

**文件:** `frontend/src/components/ImagePanel.tsx`

集成式图片管理面板，结构如下：

```
┌─────────────────────────────────────────────────────┐
│  图片管理                  [×]                      │
├─────────────────────────────────────────────────────┤
│  ┌────────┐  ┌────────┐  ┌────────┐              │
│  │ 搜索图片│  │ 生成图片│  │ 已选图片│              │
│  └────────┘  └────────┘  └────────┘              │
├─────────────────────────────────────────────────────┤
│                                                       │
│  [ 搜索图片 (Tavily/Unsplash/Pexels/全部) 🔍]      │
│                                                       │
│  ┌───────────────────────────────────────────────┐  │
│  │  图片网格结果                                  │  │
│  │  ┌─────┐ ┌─────┐ ┌─────┐                     │  │
│  │  │ img │ │ img │ │ img │  ...                 │  │
│  │  └─────┘ └─────┘ └─────┘                     │  │
│  └───────────────────────────────────────────────┘  │
│                                                       │
├─────────────────────────────────────────────────────┤
│  待确认: [img1] [img2] [img3]                       │
│                                                       │
│  [插入编辑器]  [添加到精选]                           │
└─────────────────────────────────────────────────────┘
```

### Props

```typescript
interface ImagePanelProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
  onInsert?: (imageUrl: string) => void;  // 插入编辑器
  onUpdate?: (images: ImageItem[]) => void;
}
```

### 编辑器集成

**文件:** `frontend/src/pages/ArticleEditor.tsx`

- 工具栏添加「图片」按钮
- 点击打开 ImagePanel 弹窗
- 选择「插入编辑器」时，在光标位置插入 `![](imageUrl)`

---

## 数据流

### 搜索图片流程

```
1. 用户在 ImagePanel 输入关键词
   ↓
2. 前端调用 POST /api/images/search
   ↓
3. ImageProvider 调用对应图片源 API
   ↓
4. 返回 ImageSearchResult[]
   ↓
5. 前端展示图片网格
   ↓
6. 用户点击选择图片 → 加入待确认区
```

### 生成图片流程

```
1. 用户在 ImagePanel 输入 prompt
   ↓
2. 前端调用 POST /api/images/generate
   ↓
3. ComfyUIClient 提交工作流
   ↓
4. 轮询等待生成完成
   ↓
5. 下载图片到本地
   ↓
6. 返回 ImageItem → 自动加入待确认区
```

### 保存图片流程

```
1. 用户在待确认区选择操作:
   - 「插入编辑器」→ 调用 onInsert() 插入 Markdown
   - 「添加到精选」→ 调用 POST /api/images/select
   ↓
2. 后端保存到 Project.images 列表
   ↓
3. 前端刷新已选图片列表
```

---

## 错误处理

### 降级策略

- 单个图片源 API 失败时，提示用户切换到其他来源
- 不阻塞整个功能

### 超时处理

- ComfyUI 生成提供取消按钮
- 大图片下载显示进度条

### 错误提示

```typescript
// 前端错误提示
"Unsplash API 不可用，请尝试使用 Tavily 搜索"
"图片生成超时，请检查 ComfyUI 连接"
"图片下载失败，请重试"
```

---

## 配置

### 后端配置 (config.py)

已存在，无需新增：
- `unsplash_access_key`
- `pexels_api_key`
- `comfyui_base_url`

### 前端设置页面

扩展设置页面，添加：
- Unsplash Access Key
- Pexels API Key
- ComfyUI Base URL

---

## 复用 NovelComic 代码

### 直接复制

- `backend/core/comfyui.py` - 核心生成逻辑
- `backend/core/retry.py` - 重试装饰器（如需要）

### 参考实现

- 前端 ComfyUI 参数配置 UI
- 错误处理模式

---

## 验收标准

- [ ] 可以从 Tavily/Unsplash/Pexels 搜索图片
- [ ] 可以使用 ComfyUI 生成图片
- [ ] 图片可以插入编辑器作为 Markdown
- [ ] 图片可以添加到精选列表
- [ ] 图片保存在项目中，刷新后不丢失
- [ ] 错误情况下有友好提示

---

## 文件清单

### 新建文件

| 文件 | 描述 |
|------|------|
| `backend/core/image_provider.py` | 图片源统一封装 |
| `backend/core/comfyui.py` | ComfyUI 客户端（从 novelcomic 复制） |
| `backend/api/images.py` | 图片 API |
| `frontend/src/components/ImagePanel.tsx` | 图片面板组件 |

### 修改文件

| 文件 | 修改内容 |
|------|----------|
| `backend/models/schemas.py` | 添加 ImageSource, ImageSearchResult 等 |
| `backend/main.py` | 注册 images 路由 |
| `frontend/src/types/index.ts` | 添加图片相关类型 |
| `frontend/src/services/api.ts` | 添加图片 API 调用 |
| `frontend/src/pages/ArticleEditor.tsx` | 集成图片面板 |

---

## 后续优化（可选）

- 图片裁剪/缩放功能
- 图片库（项目间复用图片）
- 图片批量上传
- AI 智能推荐配图
