# 懒人一键写文自定义提示词和图片调整功能设计

## 概述

为懒人一键写文功能增加提示词自定义能力，并在审稿阶段增加图片调整功能。

## 目标

1. 用户可以在懒人写文页面选择、编辑提示词模板
2. 支持保存自定义提示词为新模板
3. 在审稿阶段可以编辑、替换、删除图片

## 架构

### 数据流

```
用户输入主题 + 选择/编辑提示词
    ↓
前端发送 LazyWriteRequest (topic, template_id?, custom_prompt?)
    ↓
后端 API 接收，传递给 Agent
    ↓
Agent 使用指定提示词（或默认）生成文章
    ↓
生成图片并插入（保持现有流程）
    ↓
跳转到 ReviewPage，可以编辑图片
```

### 组件变更

| 组件 | 变更类型 | 说明 |
|------|----------|------|
| `frontend/src/pages/LazyWriter.tsx` | 修改 | 增加提示词选择/编辑 UI |
| `frontend/src/pages/ReviewPage.tsx` | 修改 | 增加图片编辑功能 |
| `frontend/src/services/api.ts` | 修改 | 更新 LazyWrite API 调用 |
| `frontend/src/types/index.ts` | 修改 | 更新 LazyWrite 相关类型 |
| `backend/api/lazy_writer.py` | 修改 | 支持新的请求参数 |
| `backend/core/lazy_writer_agent.py` | 修改 | 集成 prompt_manager，支持自定义提示词 |
| `backend/core/prompt_manager.py` | 修改 | 新增默认 lazy_writer 模板 |
| `backend/models/schemas.py` | 修改 | 更新 LazyWriteRequest |

## 详细设计

### 1. 前端 - LazyWriter 页面

#### 新增 UI 元素

**提示词选择区域**（在主题输入框下方）：
- 下拉菜单："选择提示词模板"
  - 默认选项："默认懒人写文提示词"
  - 显示所有 `article` 和 `lazy_writer` 分类的模板
- "编辑" 按钮：点击弹出提示词编辑模态框

**提示词编辑模态框**：
- 大文本框：可编辑当前提示词内容
- 变量提示区域：显示可用变量 `{topic}` 和 `{search_results}`
- 底部按钮：
  - "取消"
  - "保存为新模板"：弹出名称/描述输入框
  - "仅本次使用"：使用此提示词但不保存

#### 状态变更

新增状态：
- `selectedTemplateId: string | null`
- `customPrompt: string | null`
- `templates: PromptTemplate[]`
- `showPromptEditor: boolean`

### 2. 前端 - ReviewPage 页面

#### 新增功能

**图片侧边栏**：
- 显示当前文章使用的所有图片
- 每个图片项：
  - 缩略图预览
  - 图片提示词（可编辑）
  - "重新生成" 按钮
  - "删除" 按钮
- 顶部按钮："添加新图片"

**图片交互**：
- 点击文章中的图片 → 选中该图片（高亮显示）
- 在侧边栏编辑选中图片的提示词并重新生成
- 删除图片后，文章中的图片 Markdown 也会被移除

### 3. 后端 - 类型定义

更新 `LazyWriteRequest`：
```python
class LazyWriteRequest(BaseModel):
    topic: str
    template_id: Optional[str] = None
    custom_prompt: Optional[str] = None
```

### 4. 后端 - Prompt Manager

新增默认模板 `DEFAULT_LAZY_WRITER_TEMPLATE`：
- ID: `default_lazy_writer`
- 分类: `lazy_writer`
- 内容: 现有的 `LAZY_WRITER_PROMPT`

### 5. 后端 - Lazy Writer Agent

变更：
- 在 `__init__` 中初始化 `prompt_manager`
- 修改 `_generate_article` 方法：
  - 如果提供了 `custom_prompt` → 使用
  - 否则如果提供了 `template_id` → 使用该模板
  - 否则 → 使用默认的 `default_lazy_writer` 模板
- 修改 `run_full_flow` 方法接收并传递提示词参数

## 非目标

- 不重构现有图片生成流程
- 不实现提示词版本历史
- 不实现图片拖拽重排（可后续添加）

## 风险和注意事项

- 保持现有懒人写文的用户体验（自动生成）不变
- 提示词变量替换需要正确处理 `{topic}` 和 `{search_results}`
