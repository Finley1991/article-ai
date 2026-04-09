<div align="center">

[![Python Version](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python)](https://www.python.org/)
[![React Version](https://img.shields.io/badge/React-18.0-61DAFB?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6?logo=typescript)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/Finley1991/article-ai?style=social)](https://github.com/Finley1991/article-ai/stargazers)

<br />

<img src="https://github.githubassets.com/images/modules/site/home-campaign/astrocat.png" alt="Article-AI Logo" width="120" />

# Article-AI

## 微信公众号自动化写稿平台

**一站式 AI 辅助内容创作工具，从选题到发布，全程 AI 助力**

<p>
  <a href="#-功能特性">功能特性</a> •
  <a href="#-快速开始">快速开始</a> •
  <a href="#-技术架构">技术架构</a> •
  <a href="#-使用指南">使用指南</a> •
  <a href="#-配置说明">配置说明</a>
</p>

</div>

---

## 🚀 功能特性

### 懒人一键写文 ⚡
- **极简操作**：只需输入主题，一键完成全流程
- **智能搜索**：自动调用 Tavily 搜索相关资料
- **AI 写作**：结合搜索结果生成高质量文章
- **自动配图**：智能识别图片位置，调用 ComfyUI 生成
- **实时进度**：清晰展示每个步骤的执行状态

### 选题模块 🎯
- RSS 源管理，支持自定义 RSS 订阅
- 热点趋势聚合，多源实时采集
- AI 智能选题生成，多维度评分推荐
- 话题角度分析，自动生成写作方向

### 写稿模块 ✍️
- AI 大纲生成，结构化文章框架
- 智能正文写作，支持自定义风格
- 标题优化建议，多方案备选
- 分步骤写稿流程，灵活可控

### 研究模块 🔍
- Tavily 搜索引擎集成
- 智能内容摘要生成
- 研究资料可视化管理
- 已确认研究项一键引用

### 图片模块 🖼️
- 多图片源支持（Tavily、Unsplash、Pexels）
- ComfyUI 本地 AI 图片生成
- 图片精选管理，标签分类
- Markdown 一键插入文章

### 审稿模块 🎨
- AI 多维度评分（11 个专业维度）
- AI 一键润色，智能优化表达
- 内容版本管理，随时回溯
- 星级评分展示，直观清晰

### 排版模块 📝
- 实时文章预览
- 一键复制到剪贴板
- doocs/md 微信排版编辑器集成
- 三标签页界面（评分/预览/排版）

### 项目管理 📊
- 智能项目搜索
- 多状态筛选
- 日期范围过滤
- 自定义排序功能
- 多选批量删除

---

## 🏗️ 技术架构

### 前端技术栈
<div align="left">

| 技术 | 版本 | 说明 |
|------|------|------|
| React | 18.x | 前端框架 |
| TypeScript | 5.x | 类型安全 |
| Vite | 5.x | 构建工具 |
| Tailwind CSS | 3.x | CSS 框架 |
| React Router | 6.x | 路由管理 |
| React Markdown | 9.x | Markdown 渲染 |
| Lucide React | 最新 | 图标库 |

</div>

### 后端技术栈
<div align="left">

| 技术 | 版本 | 说明 |
|------|------|------|
| FastAPI | 最新 | Web 框架 |
| Python | 3.12+ | 编程语言 |
| Pydantic | 2.x | 数据验证 |
| aiohttp | 最新 | 异步 HTTP |
| Uvicorn | 最新 | ASGI 服务器 |

</div>

### AI 服务集成
<div align="left">

| 服务 | 说明 | 用途 |
|------|------|------|
| Ollama | 本地 LLM | 文章生成、大纲、标题 |
| OpenAI API | 云端 LLM | 灵活切换提供商 |
| Tavily | 搜索 API | 内容研究、资料搜集 |
| Unsplash | 图片 API | 高质量图片搜索 |
| Pexels | 图片 API | 更多图片选择 |
| ComfyUI | 图片生成 | 本地 AI 绘图 |

</div>

---

## ⚡ 快速开始

### 前置要求

确保你的环境已安装：
- 🐍 Python 3.12 或更高版本
- 📦 Node.js 18 或更高版本
- 🦙 Ollama（可选，用于本地 LLM）
- 🎨 ComfyUI（可选，用于图片生成）

### 1. 克隆项目

```bash
git clone https://github.com/Finley1991/article-ai.git
cd article-ai
```

### 2. 后端设置

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并按需配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# LLM 配置
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:9b

# OpenAI 配置（可选）
# OPENAI_API_KEY=your_openai_key_here
# OPENAI_BASE_URL=https://api.openai.com/v1

# 搜索配置
TAVILY_API_KEY=your_tavily_key_here

# 图片 API 配置
UNSPLASH_ACCESS_KEY=your_unsplash_key_here
PEXELS_API_KEY=your_pexels_key_here

# ComfyUI 配置
COMFYUI_BASE_URL=http://localhost:8188

# 应用配置
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8001
FRONTEND_URL=http://localhost:5174
```

### 4. 启动后端服务

```bash
# 在 backend 目录下
python main.py
```

后端将在 `http://localhost:8001` 启动

API 文档：`http://localhost:8001/docs`

### 5. 前端设置

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 `http://localhost:5174` 启动

### 6. 开始使用

打开浏览器访问 `http://localhost:5174`，开始你的 AI 创作之旅！

---

## 📁 项目结构

```
article-ai/
├── backend/
│   ├── api/              # API 端点
│   │   ├── settings.py   # 设置相关 API
│   │   ├── projects.py   # 项目管理 API
│   │   ├── topics.py     # 选题 API
│   │   ├── writing.py    # 写稿 API
│   │   ├── research.py   # 研究 API
│   │   ├── images.py     # 图片 API
│   │   ├── review.py     # 审稿 API
│   │   ├── prompts.py    # 提示词管理 API
│   │   └── lazy_writer.py # 懒人一键写文 API
│   ├── core/             # 核心业务逻辑
│   │   ├── llm_client.py     # LLM 客户端
│   │   ├── search_provider.py # 搜索提供商
│   │   ├── comfyui.py        # ComfyUI 客户端
│   │   ├── topic_agent.py    # 选题 Agent
│   │   ├── writer_agent.py   # 写稿 Agent
│   │   ├── research_agent.py # 研究 Agent
│   │   ├── review_agent.py   # 审稿 Agent
│   │   ├── prompt_manager.py # 提示词管理
│   │   └── lazy_writer_agent.py # 懒人写文 Agent
│   ├── managers/         # 数据管理层
│   ├── models/           # 数据模型
│   │   └── schemas.py    # Pydantic 模型定义
│   ├── data/             # 数据存储目录
│   │   ├── projects/     # 项目数据
│   │   ├── images/       # 生成的图片
│   │   └── prompts/      # 自定义提示词
│   ├── config.py         # 配置管理
│   ├── main.py           # FastAPI 应用入口
│   └── requirements.txt  # Python 依赖
├── frontend/
│   ├── src/
│   │   ├── components/   # React 组件
│   │   ├── pages/        # 页面组件
│   │   │   ├── Dashboard.tsx       # 项目列表页
│   │   │   ├── ProjectEditor.tsx   # 项目编辑器
│   │   │   ├── TopicSelector.tsx   # 选题页面
│   │   │   ├── ArticleWriter.tsx   # 写稿页面
│   │   │   ├── ReviewPage.tsx      # 审稿页面
│   │   │   ├── Settings.tsx        # 设置页面
│   │   │   ├── PromptManagement.tsx # 提示词管理
│   │   │   └── LazyWriter.tsx      # 懒人一键写文
│   │   ├── services/     # API 服务
│   │   ├── types/        # TypeScript 类型定义
│   │   ├── App.tsx       # 主应用组件
│   │   ├── index.css     # 全局样式
│   │   └── main.tsx      # 应用入口
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── docs/                 # 项目文档
│   └── superpowers/      # 功能设计文档
│       ├── specs/        # 设计规格
│       └── plans/        # 实施计划
├── .gitignore
├── README.md
└── LICENSE
```

---

## 📖 使用指南

### 标准工作流程

1. **创建项目** 🆕
   - 在项目列表页点击"新建项目"
   - 输入项目名称，创建成功

2. **选题阶段** 🎯
   - 聚合热点趋势（可选）
   - AI 生成多个选题建议
   - 查看选题评分和理由
   - 选择心仪的选题

3. **写稿阶段** ✍️
   - AI 生成文章大纲
   - 根据大纲撰写正文
   - 优化标题，多方案对比

4. **研究阶段** 🔍
   - 搜索相关资料
   - 生成内容摘要
   - 管理和引用研究内容

5. **图片阶段** 🖼️
   - 搜索或生成配图
   - 精选合适的图片
   - 一键插入文章

6. **审稿阶段** 🎨
   - AI 多维度评分
   - 查看改进建议
   - AI 一键润色
   - 版本管理

7. **排版阶段** 📝
   - 预览最终效果
   - 使用微信排版编辑器
   - 复制内容发布

### 懒人模式 ⚡

追求极致效率？试试懒人一键写文：

1. 进入"懒人一键写文"页面
2. 输入文章主题
3. 点击"一键生成文章"
4. 观看进度条，等待完成
5. 自动跳转到编辑页面

---

## ⚙️ 配置说明

### LLM 配置

在应用内"设置"页面可以配置：

- **LLM 提供商**：Ollama（本地）或 OpenAI（云端）
- **模型名称**：如 `qwen3.5:9b`、`gpt-4` 等
- **API 密钥**：OpenAI 密钥（如使用）
- **代理设置**：可选的 HTTP 代理

### 图片服务配置

- **Unsplash Access Key**：高质量图片搜索
- **Pexels API Key**：更多图片来源
- **ComfyUI 基础 URL**：本地 AI 图片生成

### 提示词管理

应用内置了完整的提示词管理系统：

- 所有提示词可自定义编辑
- 默认提示词支持一键重置
- 支持创建自定义提示词模板
- 修改实时生效，无需重启

---

## 🤝 贡献指南

我们欢迎任何形式的贡献！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

---

## 💖 致谢

感谢以下开源项目和服务：

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化 Python Web 框架
- [React](https://react.dev/) - 用户界面库
- [Tailwind CSS](https://tailwindcss.com/) - 实用优先的 CSS 框架
- [Ollama](https://ollama.ai/) - 本地 LLM 运行时
- [Tavily](https://tavily.com/) - AI 原生搜索引擎
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) - 强大的 AI 图片生成 UI

---

<div align="center">

如果这个项目对你有帮助，请给个 ⭐ Star 支持一下！

Made with ❤️ by [Finley1991](https://github.com/Finley1991)

</div>
