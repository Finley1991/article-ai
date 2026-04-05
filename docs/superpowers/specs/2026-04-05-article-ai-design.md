# Article-AI 微信公众号自动化写稿平台 - 设计文档

**日期**: 2026-04-05
**状态**: 设计中
**版本**: v1.0

## 项目概述

Article-AI 是一个自动化微信公众号写稿和排版平台，提供从选题、AI 写稿、资料检索、图片生成、审核润色到一键排版的全流程解决方案。

## 项目信息

- **项目名称**: article-ai
- **架构模式**: 模块化单应用架构
- **后端端口**: 8001
- **前端端口**: 5174
- **参考项目**: novelcomic（复用 LLM、ComfyUI 等核心组件）

## 技术栈

### 后端
- FastAPI - Web 框架
- Pydantic - 数据验证
- aiohttp - 异步 HTTP 客户端

### 前端
- React 18 - UI 框架
- TypeScript - 类型安全
- Tailwind CSS - 样式框架
- Vite - 构建工具

### AI 服务
- Ollama / OpenAI API - 大语言模型
- ComfyUI - AI 图片生成
- Tavily API - 资料和图片搜索
- Unsplash / Pexels API - 免费图库

## 整体架构

```
article-ai/
├── backend/                    # FastAPI 后端
│   ├── api/                   # API 路由
│   │   ├── topics.py          # 选题 API
│   │   ├── writing.py         # AI 写稿 API
│   │   ├── research.py        # 资料检索 API
│   │   ├── images.py          # 图片搜索/生成 API
│   │   ├── review.py          # 审核润色 API
│   │   ├── formatting.py      # 一键排版 API
│   │   ├── projects.py        # 项目管理 API
│   │   └── settings.py        # 设置 API
│   ├── core/                  # 核心业务逻辑
│   │   ├── llm_client.py      # LLM 客户端 (Ollama/OpenAI)
│   │   ├── prompt_manager.py  # 提示词管理
│   │   ├── topic_agent.py     # 选题生成 Agent
│   │   ├── writer_agent.py    # 写稿 Agent
│   │   ├── researcher.py      # 资料检索器
│   │   ├── image_search.py    # 图片搜索 (Tavily + Unsplash/Pexels)
│   │   ├── comfyui_client.py  # ComfyUI 客户端 (复用 novelcomic)
│   │   ├── reviewer_agent.py  # 审核润色 Agent
│   │   ├── formatter.py       # 排版器 (集成 doocs/md)
│   │   └── rss_aggregator.py # RSS/热榜聚合
│   ├── models/                # 数据模型
│   │   ├── schemas.py         # Pydantic schemas
│   │   └── database.py        # 数据库模型
│   └── main.py                # FastAPI 入口 (端口 8001)
├── frontend/                  # React 前端
│   ├── src/
│   │   ├── pages/             # 页面
│   │   │   ├── Dashboard.tsx       # 首页/项目列表
│   │   │   ├── TopicSelector.tsx   # 选题页面
│   │   │   ├── ArticleWriter.tsx   # 写稿页面
│   │   │   ├── ResearchPanel.tsx   # 资料检索面板
│   │   │   ├── ImageManager.tsx    # 图片管理
│   │   │   ├── ReviewEditor.tsx    # 审核润色
│   │   │   ├── FormatEditor.tsx    # 一键排版
│   │   │   └── Settings.tsx        # 设置页面
│   │   ├── components/        # 组件
│   │   └── services/          # API 客户端
│   └── ...
└── data/                      # 数据存储
    ├── config.json            # 全局配置
    ├── projects/              # 项目数据
    └── prompts/               # 提示词模板
```

## 核心模块设计

### 1. 选题模块 (Topic Module)

**功能特性:**
- RSS/热榜聚合：预设多个 RSS 源（知乎热榜、微博热搜、微信指数、36氪等）
- 用户输入方向：用户输入 2-3 个感兴趣的关键词或方向
- AI 扩写选题：LLM 基于聚合数据 + 用户输入，生成 10 个左右的具体选题
- 选题预览：每个选题包含标题、简述、热度预估

**数据流:**
```
RSS源/热榜API → 聚合器 → 原始热词
用户输入方向 → ┘
                     ↓
               选题生成Agent
                     ↓
               10个精选选题 → 用户选择
```

**关键技术:**
- feedparser - RSS 解析
- requests - HTTP 客户端调用公开热榜 API
- LLM 提示词：结合热词 + 用户方向，生成吸引人的公众号选题

---

### 2. AI 写稿模块 (Writing Module)

**功能特性:**
- 提示词管理：预设多种公众号文章风格（深度分析、轻松娱乐、干货教程等）
- 参考资料注入：将用户确认的资料作为上下文注入
- 文章生成：分步骤生成（大纲 → 正文 → 标题优化）
- 实时编辑：生成过程中可中断、可修改

**复用 novelcomic:**
- `llm_client.py`：直接复用，支持 Ollama/OpenAI
- `prompt_manager.py`：参考实现，新建公众号提示词模板

---

### 3. 资料检索模块 (Research Module)

**功能特性:**
- Tavily 搜索：基于选题搜索相关网页
- 网页抓取：提取搜索结果的正文内容
- 内容摘要：LLM 总结每篇资料的核心观点
- 资料确认：用户勾选哪些资料作为参考

**数据流:**
```
选题 → Tavily Search API → 搜索结果列表
                     ↓
            网页抓取 (BeautifulSoup)
                     ↓
            LLM 摘要生成
                     ↓
            用户确认参考资料 → 注入写稿上下文
```

---

### 4. 图片模块 (Image Module)

**功能特性:**
- Tavily 图片搜索：基于文章内容搜索相关图片
- 免费图库搜索：Unsplash、Pexels API 搜索高质量免费图片
- ComfyUI 生图：复用 novelcomic 的实现，生成 AI 图片
- 图片管理：图片列表、预览、选择、删除

**复用 novelcomic:**
- `comfyui_client.py`：直接复用
- 工作流管理、节点映射等功能完全复用

---

### 5. 审核润色模块 (Review Module)

**功能特性:**
- 文章评分：LLM 从多个维度打分（标题吸引力、内容结构、逻辑流畅度、可读性、配图建议）
- 修改建议：列出具体的修改点和建议
- 一键润色：用户确认后，LLM 自动润色全文
- 版本对比：显示修改前后的差异

**评分维度:**
```json
{
  "title_score": 85,
  "structure_score": 78,
  "logic_score": 82,
  "readability_score": 90,
  "overall_score": 84,
  "suggestions": []
}
```

---

### 6. 一键排版模块 (Formatting Module)

**功能特性:**
- 集成 doocs/md：使用专门为微信公众号设计的 Markdown 编辑器 (https://github.com/doocs/md)
- 微信公众号样式：预设多种公众号排版样式
- 富文本编辑：可视化调整排版
- 多图床支持：利用 doocs/md 的图床功能
- 导出格式：支持复制到公众号、Markdown 导出

**集成方案:**
- 方案 A（推荐）：前端 iframe 嵌入 doocs/md（使用在线版 https://md.doocs.org 或 Docker 私有部署）
- 方案 B：将 doocs/md 作为子模块，前端直接集成其组件
- 数据交互：通过 postMessage 或 API 在 article-ai 和 doocs/md 之间传递文章内容

---

### 7. 项目管理模块 (Project Module)

**功能特性:**
- 项目列表：显示所有文章项目，状态标签（选题中/写稿中/审核中/已完成）
- 项目详情：完整的文章编辑界面
- 数据保存：自动保存，版本历史
- 导出：导出 Markdown、HTML、微信公众号格式

**项目数据结构:**
```json
{
  "id": "uuid",
  "title": "文章标题",
  "status": "writing",
  "topic": {},
  "content": "文章正文 (Markdown)",
  "research": [],
  "images": [],
  "review": {},
  "created_at": "2026-04-05T...",
  "updated_at": "2026-04-05T..."
}
```

**项目状态枚举:**
- `topic_selection` - 选题中
- `writing` - 写稿中
- `reviewing` - 审核中
- `formatting` - 排版中
- `completed` - 已完成

## API 端点设计

### 选题 API
```
POST   /api/topics/aggregate       # 聚合热榜数据
POST   /api/topics/generate        # 生成选题
GET    /api/topics/sources         # 获取可用的 RSS 源
```

### 写稿 API
```
POST   /api/writing/generate-outline  # 生成大纲
POST   /api/writing/generate-article  # 生成正文
POST   /api/writing/optimize-title    # 优化标题
GET    /api/prompts/templates          # 获取提示词模板
```

### 资料检索 API
```
POST   /api/research/search         # 搜索资料
POST   /api/research/summarize      # 摘要资料
```

### 图片 API
```
POST   /api/images/search           # 搜索图片 (Tavily + 免费图库)
POST   /api/images/generate         # 生成图片 (ComfyUI)
GET    /api/images/workflows        # 获取 ComfyUI 工作流
```

### 审核润色 API
```
POST   /api/review/score            # 评分文章
POST   /api/review/polish           # 润色文章
```

### 排版 API
```
POST   /api/formatting/apply        # 应用排版样式
GET    /api/formatting/templates    # 获取排版模板
```

### 项目管理 API
```
GET    /api/projects                # 项目列表
POST   /api/projects                # 创建项目
GET    /api/projects/{id}           # 获取项目
PUT    /api/projects/{id}           # 更新项目
DELETE /api/projects/{id}           # 删除项目
```

### 设置 API
```
GET    /api/settings                # 获取设置
PUT    /api/settings                # 保存设置
POST   /api/settings/test-llm       # 测试 LLM 连接
POST   /api/settings/test-comfyui   # 测试 ComfyUI 连接
POST   /api/settings/test-tavily    # 测试 Tavily 连接
```

## 数据存储

- 项目数据：JSON 文件存储（`data/projects/`）
- 配置：`data/config.json`
- 提示词模板：`data/prompts/`

## 配置项

### LLM 配置
- provider: ollama | openai
- base_url: string
- api_key: string
- model: string
- proxy: string (可选)

### ComfyUI 配置
- base_url: string (默认: http://localhost:8188)
- workflows: array (工作流列表)
- active_workflow: string (当前激活的工作流 ID)

### Tavily 配置
- api_key: string

### 免费图库配置
- unsplash_access_key: string
- pexels_api_key: string

### 路径配置
- data_dir: string (数据存储目录)
- projects_dir: string (项目存储目录)

## 与 novelcomic 的复用关系

### 直接复用
- `llm_client.py` - LLM 客户端
- `comfyui_client.py` - ComfyUI 客户端
- 工作流管理相关代码
- 前端 UI 组件库和样式系统
- API 服务层架构模式

### 参考实现
- `prompt_manager.py` - 提示词管理（修改为公众号场景）
- 项目管理数据结构
- 设置页面布局

### 全新开发
- 选题模块
- 资料检索模块
- 图片搜索模块
- 审核润色模块
- 排版模块（集成 doocs/md）
