# 提示词管理模块设计文档

## 概述

统一管理 Article-AI 项目中所有 LLM 提示词，支持增删改操作，修改后实时生效。

## 目标

1. 将所有硬编码提示词迁移到 prompt_manager
2. 提供提示词管理 UI
3. 支持提示词的 CRUD 操作
4. 默认提示词可重置但不可删除
5. 修改后实时生效，无需重启

## 现状分析

### 现有代码结构

**已使用 prompt_manager：**
- `writer_agent.py` - 大纲生成、正文写作、标题优化

**未使用 prompt_manager（硬编码）：**
- `topic_agent.py` - `TOPIC_GENERATION_PROMPT`
- `research_agent.py` - `SUMMARY_PROMPT`
- `review_agent.py` - `REVIEW_PROMPT`, `POLISH_PROMPT`

### 现有默认提示词

`prompt_manager.py` 已有：
- `default_outline` - 公众号大纲生成
- `default_article` - 公众号正文生成
- `default_title` - 标题优化

## 设计详情

### 1. 后端 - prompt_manager 扩展

#### 新增默认提示词

在 `prompt_manager.py` 中添加：

| ID | 名称 | 分类 | 用途 |
|----|------|------|------|
| `default_topic_generation` | 选题生成 | `topic` | topic_agent.generate_topics() |
| `default_research_summary` | 研究摘要 | `research` | research_agent._generate_summary() |
| `default_review_score` | 文章评分 | `review` | review_agent.score_article() |
| `default_review_polish` | 文章润色 | `review` | review_agent.polish_article() |

#### PromptTemplate 模型（已存在）

```python
class PromptTemplate(BaseModel):
    id: str
    name: str
    description: str
    category: str  # "topic", "outline", "article", "title", "research", "review", "custom"
    content: str
    variables: List[str] = Field(default_factory=list)
    is_default: bool = False
```

#### PromptManager 方法（已存在）

```python
get_templates(category: Optional[str]) -> List[PromptTemplate]
get_template(template_id: str) -> Optional[PromptTemplate]
create_template(template: PromptTemplate) -> PromptTemplate
update_template(template_id: str, template: PromptTemplate) -> Optional[PromptTemplate]
delete_template(template_id: str) -> bool
render_template(template_id: str, variables: Dict[str, str]) -> Optional[str]
```

### 2. 后端 - Agents 修改

#### topic_agent.py

- 导入 `get_prompt_manager`
- 使用 `default_topic_generation` 模板
- 支持 `template_id` 参数（可选）

#### research_agent.py

- 已导入 `get_prompt_manager`，但未使用
- 使用 `default_research_summary` 模板

#### review_agent.py

- 导入 `get_prompt_manager`
- 使用 `default_review_score` 和 `default_review_polish` 模板

### 3. 后端 - API 端点

新建 `api/prompts.py`：

```
GET    /api/prompts              # 获取所有提示词（可按分类筛选）
GET    /api/prompts/{id}         # 获取单个提示词
POST   /api/prompts              # 新建提示词
PUT    /api/prompts/{id}         # 更新提示词
DELETE /api/prompts/{id}         # 删除提示词
POST   /api/prompts/{id}/reset   # 重置默认提示词
```

### 4. 前端 - 页面设计

#### 新增 PromptManagement.tsx

布局：侧边栏 + 主内容区

**左侧边栏：**
- 提示词分类列表
  - 选题生成
  - 大纲生成
  - 正文写作
  - 标题优化
  - 文章评分
  - 文章润色
  - 研究摘要
  - 自定义
- "新建提示词"按钮

**右侧主内容区：**
- 顶部：分类标题 + "重置为默认"按钮
- 提示词卡片列表（同分类）
- 编辑区域（选中某个提示词时显示）

#### 编辑区域字段

- 名称（输入框）
- 描述（输入框）
- 提示词内容（多行文本框/代码编辑器）
- 可用变量（自动提取显示）
- 保存按钮

#### API 服务

在 `services/api.ts` 中添加：

```typescript
// 类型定义
interface PromptTemplate {
  id: string;
  name: string;
  description: string;
  category: string;
  content: string;
  variables: string[];
  is_default: boolean;
}

// API 方法
getPrompts(category?: string): Promise<PromptTemplate[]>
getPrompt(id: string): Promise<PromptTemplate>
createPrompt(prompt: Omit<PromptTemplate, 'id' | 'is_default'>): Promise<PromptTemplate>
updatePrompt(id: string, prompt: Omit<PromptTemplate, 'id' | 'is_default'>): Promise<PromptTemplate>
deletePrompt(id: string): Promise<void>
resetPrompt(id: string): Promise<PromptTemplate>
```

#### 路由配置

在 `App.tsx` 中添加：

```
/prompts -> PromptManagement
```

在导航中添加"提示词管理"入口。

### 5. 数据持久化

- 自定义提示词保存到 `data/prompts/templates.json`
- 默认提示词硬编码在代码中，不保存到文件
- `PromptManager` 加载时合并默认提示词和自定义提示词

### 6. 实时生效机制

- `PromptManager` 使用单例模式
- 更新/删除提示词后立即保存到文件并更新内存中的 `_templates` dict
- 各 agent 通过 `get_prompt_manager()` 获取单例，始终使用最新提示词

## 实现顺序

1. 扩展 `prompt_manager.py`，添加新的默认提示词
2. 修改各 agent 使用 prompt_manager
3. 创建 `api/prompts.py` 端点
4. 创建前端 `PromptManagement.tsx` 页面
5. 集成路由和导航

## 注意事项

- 默认提示词 `is_default=true` 不能删除，但可以重置
- 变量自动从提示词内容中提取（匹配 `{variable_name}` 格式）
- 提示词修改后立即生效，无需重启服务
