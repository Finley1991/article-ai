# Article-AI

微信公众号自动化写稿平台，一站式 AI 辅助内容创作工具。

## 功能特性

### Phase 1: 项目搭建
- 前端：React + TypeScript + Vite + Tailwind CSS
- 后端：FastAPI + Python + aiohttp
- 项目结构初始化

### Phase 2: 选题模块
- RSS 源管理
- 热点趋势聚合
- AI 选题生成
- 多维度选题评分

### Phase 3: 写稿模块
- 大纲生成
- AI 文章写作
- 标题优化
- 多步骤写稿流程

### Phase 4: 研究模块
- Tavily 搜索集成
- 内容摘要生成
- 研究资料管理
- 已确认研究项

### Phase 5: 图片模块
- 多图片源支持（Tavily、Unsplash、Pexels）
- ComfyUI AI 图片生成
- 图片精选管理
- Markdown 一键插入

### Phase 6: 审稿模块
- AI 多维度评分（11 个维度）
- AI 一键润色
- 版本管理
- 星级评分展示

### Phase 7: 排版模块
- 文章预览
- 内容复制到剪贴板
- doocs/md 微信排版编辑器集成
- 三标签页界面（评分/预览/排版）

### Phase 8: 多文章管理模块
- 项目搜索
- 状态筛选
- 日期筛选
- 排序功能
- 多选批量删除

## 技术栈

### 前端
- React 18
- TypeScript
- Vite
- Tailwind CSS
- React Router
- React Markdown

### 后端
- FastAPI
- Python 3.12+
- Pydantic
- aiohttp
- Ollama / OpenAI 集成

### AI 服务
- Ollama（本地 LLM）
- OpenAI API
- Tavily Search API
- Unsplash / Pexels API
- ComfyUI（图片生成）

## 快速开始

### 前置要求
- Python 3.12+
- Node.js 18+
- Ollama（可选，用于本地 LLM）
- ComfyUI（可选，用于图片生成）

### 后端设置

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

创建 `.env` 文件：
```env
# 可选配置
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:9b
TAVILY_API_KEY=your_tavily_key
UNSPLASH_ACCESS_KEY=your_unsplash_key
PEXELS_API_KEY=your_pexels_key
COMFYUI_BASE_URL=http://localhost:8188
```

启动后端：
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

### 前端设置

```bash
cd frontend
npm install
npm run dev
```

访问应用：
- 前端：http://localhost:5174
- 后端 API：http://localhost:8001
- API 文档：http://localhost:8001/docs

## 项目结构

```
article-ai/
├── backend/
│   ├── api/              # API 端点
│   ├── core/             # 核心业务逻辑
│   ├── models/           # 数据模型
│   ├── data/             # 数据存储
│   ├── config.py         # 配置管理
│   ├── main.py           # FastAPI 应用入口
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React 组件
│   │   ├── pages/        # 页面组件
│   │   ├── services/     # API 服务
│   │   ├── types/        # TypeScript 类型
│   │   └── main.tsx
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── docs/                 # 文档
└── README.md
```

## 使用流程

1. **创建项目** - 在项目列表页创建新项目
2. **选题阶段** - 聚合热点，AI 生成选题，选择心仪的选题
3. **写稿阶段** - 生成大纲，AI 撰写文章，优化标题
4. **研究阶段** - 搜索相关资料，摘要生成，管理研究内容
5. **图片阶段** - 搜索/生成图片，精选管理，插入文章
6. **审稿阶段** - AI 评分，AI 润色，版本管理
7. **排版阶段** - 文章预览，内容复制，微信排版
8. **完成发布** - 复制内容到公众号等平台发布

## 配置说明

### LLM 配置
在设置页面可以配置：
- LLM 提供商（Ollama / OpenAI）
- 模型名称
- API 密钥
- 代理设置

### 图片 API 配置
- Unsplash Access Key
- Pexels API Key
- ComfyUI 基础 URL

## 开发说明

### 后端 API
- RESTful API 设计
- 自动生成 API 文档（Swagger UI）
- Pydantic 数据验证

### 前端开发
- 组件化开发
- TypeScript 类型安全
- Tailwind CSS 样式
- Vite 快速热更新

## 许可证

MIT License
