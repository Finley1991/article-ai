# 提示词管理模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 统一管理所有 LLM 提示词，支持增删改操作，修改后实时生效

**Architecture:** 扩展现有的 prompt_manager，添加缺失的默认提示词，修改各 agent 使用 prompt_manager，新增 API 端点和前端管理页面

**Tech Stack:** FastAPI, React + TypeScript, Tailwind CSS

---

## 任务清单

### Task 1: 扩展 prompt_manager.py - 添加新的默认提示词

**Files:**
- Modify: `backend/core/prompt_manager.py`

- [ ] **Step 1: 读取现有 prompt_manager.py**
  我们已经读取过了，文件位置：`backend/core/prompt_manager.py`

- [ ] **Step 2: 添加 DEFAULT_TOPIC_GENERATION_TEMPLATE**
  在 `DEFAULT_TITLE_TEMPLATE` 之后添加：
  ```python
  DEFAULT_TOPIC_GENERATION_TEMPLATE = PromptTemplate(
      id="default_topic_generation",
      name="选题生成",
      description="根据热点趋势和用户输入生成公众号文章选题",
      category="topic",
      content="""你是一个专业的微信公众号选题专家。你的任务是根据提供的热点趋势和用户输入，生成吸引人的公众号文章选题。

## 输入信息
{input_context}

## 要求
1. 生成 {num_topics} 个选题
2. 每个选题需要包含：
   - 标题：吸引人的文章标题，20-30字左右
   - 简述：100字左右的选题描述
   - 角度：这个选题的独特视角或切入点
   - 吸引力评分：0-100分，评估这个选题的吸引力
   - 理由：为什么这个选题会吸引读者
   - 标签：3-5个相关标签

3. 选题风格：{style}
4. 结合热点趋势和用户输入，创造有独特视角的选题
5. 避免过于同质化的内容，追求差异化

请以JSON格式返回，格式如下：
{{
    "topics": [
        {{
            "title": "选题标题",
            "description": "选题描述",
            "angle": "独特角度",
            "appeal_score": 85,
            "reason": "选题理由",
            "tags": ["标签1", "标签2", "标签3"]
        }}
    ]
}}""",
      variables=["input_context", "num_topics", "style"],
      is_default=True
  )
  ```

- [ ] **Step 3: 添加 DEFAULT_RESEARCH_SUMMARY_TEMPLATE**
  在 `DEFAULT_TOPIC_GENERATION_TEMPLATE` 之后添加：
  ```python
  DEFAULT_RESEARCH_SUMMARY_TEMPLATE = PromptTemplate(
      id="default_research_summary",
      name="研究摘要",
      description="为搜索结果生成摘要",
      category="research",
      content="""请为以下内容生成摘要：

标题：{title}
内容：{snippet}

直接输出摘要，不要其他文字。""",
      variables=["title", "snippet"],
      is_default=True
  )
  ```

- [ ] **Step 4: 添加 DEFAULT_REVIEW_SCORE_TEMPLATE**
  在 `DEFAULT_RESEARCH_SUMMARY_TEMPLATE` 之后添加：
  ```python
  DEFAULT_REVIEW_SCORE_TEMPLATE = PromptTemplate(
      id="default_review_score",
      name="文章评分",
      description="从11个维度对文章进行评分",
      category="review",
      content="""你是一个专业的文章审稿人。请从以下 11 个维度对文章进行评分（1-5星）：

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
{content}""",
      variables=["title", "content"],
      is_default=True
  )
  ```

- [ ] **Step 5: 添加 DEFAULT_REVIEW_POLISH_TEMPLATE**
  在 `DEFAULT_REVIEW_SCORE_TEMPLATE` 之后添加：
  ```python
  DEFAULT_REVIEW_POLISH_TEMPLATE = PromptTemplate(
      id="default_review_polish",
      name="文章润色",
      description="对文章进行润色提升质量",
      category="review",
      content="""你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量：

要求：
1. 保持原文核心观点不变
2. 优化语言表达，使其更流畅自然
3. 提升文章的可读性和吸引力
4. 修正可能存在的逻辑问题

只返回润色后的文章内容，不要其他解释。

文章标题：{title}

文章内容：
{content}""",
      variables=["title", "content"],
      is_default=True
  )
  ```

- [ ] **Step 6: 在 _load_templates() 中注册新模板**
  修改 `_load_templates()` 方法，添加新的默认模板：
  ```python
  # Load defaults
  self._templates[DEFAULT_OUTLINE_TEMPLATE.id] = DEFAULT_OUTLINE_TEMPLATE
  self._templates[DEFAULT_ARTICLE_TEMPLATE.id] = DEFAULT_ARTICLE_TEMPLATE
  self._templates[DEFAULT_TITLE_TEMPLATE.id] = DEFAULT_TITLE_TEMPLATE
  self._templates[DEFAULT_TOPIC_GENERATION_TEMPLATE.id] = DEFAULT_TOPIC_GENERATION_TEMPLATE
  self._templates[DEFAULT_RESEARCH_SUMMARY_TEMPLATE.id] = DEFAULT_RESEARCH_SUMMARY_TEMPLATE
  self._templates[DEFAULT_REVIEW_SCORE_TEMPLATE.id] = DEFAULT_REVIEW_SCORE_TEMPLATE
  self._templates[DEFAULT_REVIEW_POLISH_TEMPLATE.id] = DEFAULT_REVIEW_POLISH_TEMPLATE
  ```

- [ ] **Step 7: 添加 reset_template() 方法**
  在 `delete_template()` 之后添加重置默认提示词的方法：
  ```python
  def reset_template(self, template_id: str) -> Optional[PromptTemplate]:
      """Reset a default template to its original content"""
      # Find the default template
      default_templates = [
          DEFAULT_OUTLINE_TEMPLATE,
          DEFAULT_ARTICLE_TEMPLATE,
          DEFAULT_TITLE_TEMPLATE,
          DEFAULT_TOPIC_GENERATION_TEMPLATE,
          DEFAULT_RESEARCH_SUMMARY_TEMPLATE,
          DEFAULT_REVIEW_SCORE_TEMPLATE,
          DEFAULT_REVIEW_POLISH_TEMPLATE,
      ]
      
      default = None
      for dt in default_templates:
          if dt.id == template_id:
              default = dt
              break
      
      if not default:
          return None
      
      # Restore the default template
      self._templates[template_id] = default.model_copy()
      self._save_templates()
      return self._templates[template_id]
  ```

- [ ] **Step 8: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 9: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add backend/core/prompt_manager.py
  git commit -m "feat: add new default prompt templates to prompt_manager"
  ```

---

### Task 2: 修改 topic_agent.py 使用 prompt_manager

**Files:**
- Modify: `backend/core/topic_agent.py`

- [ ] **Step 1: 读取现有 topic_agent.py**
  我们已经读取过了，文件位置：`backend/core/topic_agent.py`

- [ ] **Step 2: 导入 get_prompt_manager**
  在文件顶部导入部分添加：
  ```python
  from core.prompt_manager import get_prompt_manager
  ```

- [ ] **Step 3: 修改 __init__ 方法**
  在 `TopicAgent.__init__` 中添加 prompt_manager：
  ```python
  def __init__(self):
      self.llm_client = get_llm_client()
      self.prompt_manager = get_prompt_manager()
  ```

- [ ] **Step 4: 修改 generate_topics 方法使用 prompt_manager**
  修改 `generate_topics()` 方法，替换硬编码的 `TOPIC_GENERATION_PROMPT`：
  
  找到：
  ```python
  # Build prompt
  prompt = TOPIC_GENERATION_PROMPT.format(
      input_context=context,
      num_topics=request.num_topics,
      style=style
  )
  ```
  
  替换为：
  ```python
  # Build prompt using prompt_manager
  variables = {
      "input_context": context,
      "num_topics": str(request.num_topics),
      "style": style
  }
  template_id = getattr(request, "template_id", "default_topic_generation")
  template = self.prompt_manager.get_template(template_id)
  
  if template:
      prompt = self.prompt_manager.render_template(template_id, variables)
  else:
      # Fallback prompt
      prompt = f"""你是一个专业的微信公众号选题专家。你的任务是根据提供的热点趋势和用户输入，生成吸引人的公众号文章选题。

## 输入信息
{context}

## 要求
1. 生成 {request.num_topics} 个选题
2. 选题风格：{style}

请以JSON格式返回。"""
  ```

- [ ] **Step 5: 删除 TOPIC_GENERATION_PROMPT 常量**
  删除文件顶部的 `TOPIC_GENERATION_PROMPT` 常量定义（第 17-49 行）

- [ ] **Step 6: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 7: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add backend/core/topic_agent.py
  git commit -m "feat: make topic_agent use prompt_manager"
  ```

---

### Task 3: 修改 research_agent.py 使用 prompt_manager

**Files:**
- Modify: `backend/core/research_agent.py`

- [ ] **Step 1: 读取现有 research_agent.py**
  我们已经读取过了，文件位置：`backend/core/research_agent.py`

- [ ] **Step 2: 修改 _generate_summary 方法使用 prompt_manager**
  修改 `_generate_summary()` 方法，替换硬编码的 `SUMMARY_PROMPT`：
  
  找到：
  ```python
  prompt = SUMMARY_PROMPT.format(
      title=result.title,
      snippet=result.snippet[:1000]  # Limit snippet length
  )
  ```
  
  替换为：
  ```python
  # Build prompt using prompt_manager
  variables = {
      "title": result.title,
      "snippet": result.snippet[:1000]
  }
  template_id = "default_research_summary"
  template = self.prompt_manager.get_template(template_id)
  
  if template:
      prompt = self.prompt_manager.render_template(template_id, variables)
  else:
      # Fallback prompt
      prompt = f"""请为以下内容生成摘要：

标题：{result.title}
内容：{result.snippet[:1000]}

直接输出摘要，不要其他文字。"""
  ```

- [ ] **Step 3: 删除 SUMMARY_PROMPT 常量**
  删除文件顶部的 `SUMMARY_PROMPT` 常量定义（第 17-22 行）

- [ ] **Step 4: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 5: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add backend/core/research_agent.py
  git commit -m "feat: make research_agent use prompt_manager"
  ```

---

### Task 4: 修改 review_agent.py 使用 prompt_manager

**Files:**
- Modify: `backend/core/review_agent.py`

- [ ] **Step 1: 读取现有 review_agent.py**
  我们已经读取过了，文件位置：`backend/core/review_agent.py`

- [ ] **Step 2: 导入 get_prompt_manager**
  在文件顶部导入部分添加：
  ```python
  from core.prompt_manager import get_prompt_manager
  ```

- [ ] **Step 3: 修改 __init__ 方法**
  在 `ReviewAgent.__init__` 中添加 prompt_manager：
  ```python
  def __init__(self):
      self.llm_client = get_llm_client()
      self.prompt_manager = get_prompt_manager()
  ```

- [ ] **Step 4: 修改 score_article 方法使用 prompt_manager**
  修改 `score_article()` 方法，替换硬编码的 `REVIEW_PROMPT`：
  
  找到：
  ```python
  prompt = REVIEW_PROMPT.format(title=title, content=content[:4000])
  ```
  
  替换为：
  ```python
  # Build prompt using prompt_manager
  variables = {
      "title": title,
      "content": content[:4000]
  }
  template_id = "default_review_score"
  template = self.prompt_manager.get_template(template_id)
  
  if template:
      prompt = self.prompt_manager.render_template(template_id, variables)
  else:
      # Fallback prompt
      prompt = f"""你是一个专业的文章审稿人。请从 11 个维度对文章进行评分。

文章标题：{title}

文章内容：
{content[:4000]}

请以JSON格式返回评分结果。"""
  ```

- [ ] **Step 5: 修改 polish_article 方法使用 prompt_manager**
  修改 `polish_article()` 方法，替换硬编码的 `POLISH_PROMPT`：
  
  找到：
  ```python
  prompt = POLISH_PROMPT.format(title=title, content=content)
  ```
  
  替换为：
  ```python
  # Build prompt using prompt_manager
  variables = {
      "title": title,
      "content": content
  }
  template_id = "default_review_polish"
  template = self.prompt_manager.get_template(template_id)
  
  if template:
      prompt = self.prompt_manager.render_template(template_id, variables)
  else:
      # Fallback prompt
      prompt = f"""你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量。

文章标题：{title}

文章内容：
{content}

只返回润色后的文章内容。"""
  ```

- [ ] **Step 6: 删除 REVIEW_PROMPT 和 POLISH_PROMPT 常量**
  删除文件顶部的 `REVIEW_PROMPT`（第 18-55 行）和 `POLISH_PROMPT`（第 57-71 行）常量定义

- [ ] **Step 7: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 8: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add backend/core/review_agent.py
  git commit -m "feat: make review_agent use prompt_manager"
  ```

---

### Task 5: 创建提示词管理 API 端点

**Files:**
- Create: `backend/api/prompts.py`
- Modify: `backend/main.py`
- Modify: `backend/models/schemas.py`

- [ ] **Step 1: 在 schemas.py 中添加提示词相关的请求/响应模型**
  读取 `backend/models/schemas.py`，在文件末尾添加：
  ```python
  # ============== Prompt Management Schemas ==============
  
  class PromptCreate(BaseModel):
      """创建提示词请求"""
      name: str
      description: str
      category: str
      content: str
  
  
  class PromptUpdate(BaseModel):
      """更新提示词请求"""
      name: Optional[str] = None
      description: Optional[str] = None
      category: Optional[str] = None
      content: Optional[str] = None
  
  
  class PromptsResponse(BaseModel):
      """获取提示词列表响应"""
      success: bool
      templates: List[PromptTemplate]
  
  
  class PromptResponse(BaseModel):
      """获取单个提示词响应"""
      success: bool
      template: Optional[PromptTemplate] = None
  ```

- [ ] **Step 2: 创建 api/prompts.py**
  新建文件 `backend/api/prompts.py`：
  ```python
  """
  Prompts API - Prompt management endpoints
  """
  from fastapi import APIRouter, HTTPException
  from typing import Optional
  
  from models.schemas import (
      PromptTemplate,
      PromptCreate,
      PromptUpdate,
      PromptsResponse,
      PromptResponse,
  )
  from core.prompt_manager import get_prompt_manager, PromptManager
  import uuid
  
  
  router = APIRouter()
  
  
  def _extract_variables(content: str) -> list:
      """Extract variables from prompt content (matches {variable_name})"""
      import re
      pattern = r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}'
      return list(set(re.findall(pattern, content)))
  
  
  @router.get("", response_model=PromptsResponse)
  async def get_prompts(category: Optional[str] = None):
      """
      Get all prompt templates, optionally filtered by category
      
      Args:
          category: Optional category filter
          
      Returns:
          List of prompt templates
      """
      try:
          manager = get_prompt_manager()
          templates = manager.get_templates(category)
          return {
              "success": True,
              "templates": templates
          }
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to get prompts: {str(e)}")
  
  
  @router.get("/{template_id}", response_model=PromptResponse)
  async def get_prompt(template_id: str):
      """
      Get a specific prompt template
      
      Args:
          template_id: Template ID
          
      Returns:
          Prompt template
      """
      try:
          manager = get_prompt_manager()
          template = manager.get_template(template_id)
          if not template:
              raise HTTPException(status_code=404, detail="Template not found")
          return {
              "success": True,
              "template": template
          }
      except HTTPException:
          raise
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to get prompt: {str(e)}")
  
  
  @router.post("", response_model=PromptResponse)
  async def create_prompt(request: PromptCreate):
      """
      Create a new custom prompt template
      
      Args:
          request: Prompt create request
          
      Returns:
          Created prompt template
      """
      try:
          manager = get_prompt_manager()
          template = PromptTemplate(
              id=str(uuid.uuid4()),
              name=request.name,
              description=request.description,
              category=request.category,
              content=request.content,
              variables=_extract_variables(request.content),
              is_default=False
          )
          created = manager.create_template(template)
          return {
              "success": True,
              "template": created
          }
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to create prompt: {str(e)}")
  
  
  @router.put("/{template_id}", response_model=PromptResponse)
  async def update_prompt(template_id: str, request: PromptUpdate):
      """
      Update an existing prompt template
      
      Args:
          template_id: Template ID
          request: Prompt update request
          
      Returns:
          Updated prompt template
      """
      try:
          manager = get_prompt_manager()
          existing = manager.get_template(template_id)
          if not existing:
              raise HTTPException(status_code=404, detail="Template not found")
          if existing.is_default and not request.content:
              # Can't update is_default, but allow updating name/description/category
              updated = PromptTemplate(
                  id=existing.id,
                  name=request.name or existing.name,
                  description=request.description or existing.description,
                  category=request.category or existing.category,
                  content=existing.content,
                  variables=existing.variables,
                  is_default=True
              )
          elif existing.is_default and request.content:
              # For default templates with content change, create a custom override
              # Keep the same ID but mark as non-default
              updated = PromptTemplate(
                  id=existing.id,
                  name=request.name or existing.name,
                  description=request.description or existing.description,
                  category=request.category or existing.category,
                  content=request.content,
                  variables=_extract_variables(request.content),
                  is_default=False
              )
          else:
              # Custom template
              updated = PromptTemplate(
                  id=existing.id,
                  name=request.name or existing.name,
                  description=request.description or existing.description,
                  category=request.category or existing.category,
                  content=request.content or existing.content,
                  variables=_extract_variables(request.content) if request.content else existing.variables,
                  is_default=False
              )
          
          result = manager.update_template(template_id, updated)
          if not result:
              raise HTTPException(status_code=400, detail="Failed to update template")
          return {
              "success": True,
              "template": result
          }
      except HTTPException:
          raise
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to update prompt: {str(e)}")
  
  
  @router.delete("/{template_id}")
  async def delete_prompt(template_id: str):
      """
      Delete a custom prompt template
      
      Args:
          template_id: Template ID
          
      Returns:
          Success status
      """
      try:
          manager = get_prompt_manager()
          success = manager.delete_template(template_id)
          if not success:
              raise HTTPException(status_code=400, detail="Cannot delete default template or template not found")
          return {
              "success": True
          }
      except HTTPException:
          raise
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to delete prompt: {str(e)}")
  
  
  @router.post("/{template_id}/reset", response_model=PromptResponse)
  async def reset_prompt(template_id: str):
      """
      Reset a default prompt template to its original content
      
      Args:
          template_id: Template ID
          
      Returns:
          Reset prompt template
      """
      try:
          manager = get_prompt_manager()
          reset = manager.reset_template(template_id)
          if not reset:
              raise HTTPException(status_code=400, detail="Cannot reset non-default template")
          return {
              "success": True,
              "template": reset
          }
      except HTTPException:
          raise
      except Exception as e:
          raise HTTPException(status_code=500, detail=f"Failed to reset prompt: {str(e)}")
  ```

- [ ] **Step 3: 在 main.py 中注册 prompts 路由**
  读取 `backend/main.py`，找到 `app.include_router` 部分，添加：
  ```python
  from api import prompts
  
  # ... 其他 include_router ...
  
  app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
  ```

- [ ] **Step 4: 保存并验证修改**
  保存所有文件，确保语法正确

- [ ] **Step 5: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add backend/models/schemas.py backend/api/prompts.py backend/main.py
  git commit -m "feat: add prompt management API endpoints"
  ```

---

### Task 6: 添加前端提示词 API 服务

**Files:**
- Modify: `frontend/src/services/api.ts`

- [ ] **Step 1: 读取现有 api.ts**
  读取 `frontend/src/services/api.ts`

- [ ] **Step 2: 添加 PromptTemplate 类型**
  在类型定义部分添加：
  ```typescript
  export interface PromptTemplate {
    id: string;
    name: string;
    description: string;
    category: string;
    content: string;
    variables: string[];
    is_default: boolean;
  }
  
  export interface PromptCreate {
    name: string;
    description: string;
    category: string;
    content: string;
  }
  
  export interface PromptUpdate {
    name?: string;
    description?: string;
    category?: string;
    content?: string;
  }
  
  export interface PromptsResponse {
    success: boolean;
    templates: PromptTemplate[];
  }
  
  export interface PromptResponse {
    success: boolean;
    template?: PromptTemplate;
  }
  ```

- [ ] **Step 3: 添加提示词 API 方法**
  在 API 方法部分添加：
  ```typescript
  export async function getPrompts(category?: string): Promise<PromptTemplate[]> {
    const params = category ? `?category=${encodeURIComponent(category)}` : '';
    const response = await fetch(`${API_BASE}/prompts${params}`);
    if (!response.ok) throw new Error('Failed to fetch prompts');
    const data: PromptsResponse = await response.json();
    return data.templates;
  }
  
  export async function getPrompt(id: string): Promise<PromptTemplate> {
    const response = await fetch(`${API_BASE}/prompts/${id}`);
    if (!response.ok) throw new Error('Failed to fetch prompt');
    const data: PromptResponse = await response.json();
    if (!data.template) throw new Error('Prompt not found');
    return data.template;
  }
  
  export async function createPrompt(prompt: PromptCreate): Promise<PromptTemplate> {
    const response = await fetch(`${API_BASE}/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(prompt),
    });
    if (!response.ok) throw new Error('Failed to create prompt');
    const data: PromptResponse = await response.json();
    if (!data.template) throw new Error('Failed to create prompt');
    return data.template;
  }
  
  export async function updatePrompt(id: string, prompt: PromptUpdate): Promise<PromptTemplate> {
    const response = await fetch(`${API_BASE}/prompts/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(prompt),
    });
    if (!response.ok) throw new Error('Failed to update prompt');
    const data: PromptResponse = await response.json();
    if (!data.template) throw new Error('Failed to update prompt');
    return data.template;
  }
  
  export async function deletePrompt(id: string): Promise<void> {
    const response = await fetch(`${API_BASE}/prompts/${id}`, {
      method: 'DELETE',
    });
    if (!response.ok) throw new Error('Failed to delete prompt');
  }
  
  export async function resetPrompt(id: string): Promise<PromptTemplate> {
    const response = await fetch(`${API_BASE}/prompts/${id}/reset`, {
      method: 'POST',
    });
    if (!response.ok) throw new Error('Failed to reset prompt');
    const data: PromptResponse = await response.json();
    if (!data.template) throw new Error('Failed to reset prompt');
    return data.template;
  }
  ```

- [ ] **Step 4: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 5: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add frontend/src/services/api.ts
  git commit -m "feat: add prompt management API services to frontend"
  ```

---

### Task 7: 创建前端提示词管理页面

**Files:**
- Create: `frontend/src/pages/PromptManagement.tsx`

- [ ] **Step 1: 创建 PromptManagement.tsx**
  新建文件 `frontend/src/pages/PromptManagement.tsx`：
  ```tsx
  import { useState, useEffect } from 'react';
  import { Plus, Save, Trash2, RotateCcw, AlertCircle } from 'lucide-react';
  import {
    getPrompts,
    createPrompt,
    updatePrompt,
    deletePrompt,
    resetPrompt,
    type PromptTemplate,
    type PromptCreate,
    type PromptUpdate,
  } from '../services/api';
  
  const CATEGORIES = [
    { id: 'topic', name: '选题生成' },
    { id: 'outline', name: '大纲生成' },
    { id: 'article', name: '正文写作' },
    { id: 'title', name: '标题优化' },
    { id: 'review', name: '审稿相关' },
    { id: 'research', name: '研究摘要' },
    { id: 'custom', name: '自定义' },
  ];
  
  export default function PromptManagement() {
    const [templates, setTemplates] = useState<PromptTemplate[]>([]);
    const [selectedCategory, setSelectedCategory] = useState<string>('topic');
    const [selectedTemplate, setSelectedTemplate] = useState<PromptTemplate | null>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [editing, setEditing] = useState(false);
    const [editForm, setEditForm] = useState<{
      name: string;
      description: string;
      category: string;
      content: string;
    }>({
      name: '',
      description: '',
      category: 'custom',
      content: '',
    });
  
    useEffect(() => {
      loadTemplates();
    }, [selectedCategory]);
  
    useEffect(() => {
      if (selectedTemplate) {
        setEditForm({
          name: selectedTemplate.name,
          description: selectedTemplate.description,
          category: selectedTemplate.category,
          content: selectedTemplate.content,
        });
        setEditing(false);
      }
    }, [selectedTemplate]);
  
    const loadTemplates = async () => {
      try {
        setLoading(true);
        const data = await getPrompts(selectedCategory);
        setTemplates(data);
        if (data.length > 0 && !selectedTemplate) {
          setSelectedTemplate(data[0]);
        }
      } catch (error) {
        console.error('Failed to load templates:', error);
      } finally {
        setLoading(false);
      }
    };
  
    const handleSave = async () => {
      if (!selectedTemplate) return;
      setSaving(true);
      try {
        const update: PromptUpdate = {};
        if (editForm.name !== selectedTemplate.name) update.name = editForm.name;
        if (editForm.description !== selectedTemplate.description) update.description = editForm.description;
        if (editForm.category !== selectedTemplate.category) update.category = editForm.category;
        if (editForm.content !== selectedTemplate.content) update.content = editForm.content;
  
        if (Object.keys(update).length > 0) {
          const updated = await updatePrompt(selectedTemplate.id, update);
          setSelectedTemplate(updated);
          await loadTemplates();
        }
        setEditing(false);
        alert('已保存');
      } catch (error) {
        console.error('Failed to save template:', error);
        alert('保存失败');
      } finally {
        setSaving(false);
      }
    };
  
    const handleReset = async () => {
      if (!selectedTemplate || !selectedTemplate.is_default) return;
      if (!confirm('确定要重置为默认提示词吗？')) return;
      
      try {
        const reset = await resetPrompt(selectedTemplate.id);
        setSelectedTemplate(reset);
        await loadTemplates();
        alert('已重置');
      } catch (error) {
        console.error('Failed to reset template:', error);
        alert('重置失败');
      }
    };
  
    const handleDelete = async () => {
      if (!selectedTemplate || selectedTemplate.is_default) return;
      if (!confirm('确定要删除这个提示词吗？')) return;
      
      try {
        await deletePrompt(selectedTemplate.id);
        setSelectedTemplate(null);
        await loadTemplates();
        alert('已删除');
      } catch (error) {
        console.error('Failed to delete template:', error);
        alert('删除失败');
      }
    };
  
    const handleCreate = async () => {
      const newTemplate: PromptCreate = {
        name: '新提示词',
        description: '请输入描述',
        category: selectedCategory,
        content: '请输入提示词内容',
      };
      
      try {
        const created = await createPrompt(newTemplate);
        await loadTemplates();
        setSelectedTemplate(created);
      } catch (error) {
        console.error('Failed to create template:', error);
        alert('创建失败');
      }
    };
  
    const extractVariables = (content: string): string[] => {
      const regex = /\{([a-zA-Z_][a-zA-Z0-9_]*)\}/g;
      const matches = content.match(regex) || [];
      return [...new Set(matches)];
    };
  
    if (loading) {
      return (
        <div className="p-8 flex items-center justify-center">
          <div className="text-gray-500">加载中...</div>
        </div>
      );
    }
  
    return (
      <div className="flex h-screen">
        {/* 左侧边栏 */}
        <div className="w-64 bg-gray-50 dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 flex flex-col">
          <div className="p-4 border-b border-gray-200 dark:border-gray-700">
            <h2 className="font-bold text-lg">提示词分类</h2>
          </div>
          <div className="flex-1 overflow-y-auto p-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat.id}
                onClick={() => {
                  setSelectedCategory(cat.id);
                  setSelectedTemplate(null);
                }}
                className={`w-full text-left px-3 py-2 rounded-lg mb-1 transition-colors ${
                  selectedCategory === cat.id
                    ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-200'
                    : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                }`}
              >
                {cat.name}
              </button>
            ))}
          </div>
          <div className="p-4 border-t border-gray-200 dark:border-gray-700">
            <button
              onClick={handleCreate}
              className="w-full btn btn-primary flex items-center justify-center gap-2"
            >
              <Plus size={18} />
              新建提示词
            </button>
          </div>
        </div>
  
        {/* 右侧主内容区 */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* 顶部 */}
          <div className="p-4 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
            <div>
              <h2 className="font-bold text-lg">
                {CATEGORIES.find((c) => c.id === selectedCategory)?.name}
              </h2>
              <p className="text-sm text-gray-500">共 {templates.length} 个提示词</p>
            </div>
            {selectedTemplate?.is_default && (
              <button
                onClick={handleReset}
                className="btn btn-secondary flex items-center gap-2"
              >
                <RotateCcw size={18} />
                重置为默认
              </button>
            )}
          </div>
  
          <div className="flex-1 flex overflow-hidden">
            {/* 提示词列表 */}
            <div className="w-80 border-r border-gray-200 dark:border-gray-700 overflow-y-auto">
              {templates.map((template) => (
                <div
                  key={template.id}
                  onClick={() => setSelectedTemplate(template)}
                  className={`p-4 border-b border-gray-200 dark:border-gray-700 cursor-pointer transition-colors ${
                    selectedTemplate?.id === template.id
                      ? 'bg-blue-50 dark:bg-blue-900/30'
                      : 'hover:bg-gray-50 dark:hover:bg-gray-800'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-medium">{template.name}</span>
                    {template.is_default && (
                      <span className="text-xs px-2 py-0.5 bg-gray-200 dark:bg-gray-600 rounded">
                        默认
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-500 line-clamp-2">
                    {template.description}
                  </p>
                </div>
              ))}
            </div>
  
            {/* 编辑区域 */}
            <div className="flex-1 overflow-y-auto p-6">
              {selectedTemplate ? (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-lg">编辑提示词</h3>
                    <div className="flex gap-2">
                      {!selectedTemplate.is_default && (
                        <button
                          onClick={handleDelete}
                          className="btn btn-danger flex items-center gap-2"
                        >
                          <Trash2 size={18} />
                          删除
                        </button>
                      )}
                      {editing ? (
                        <>
                          <button
                            onClick={() => {
                              setEditing(false);
                              setEditForm({
                                name: selectedTemplate.name,
                                description: selectedTemplate.description,
                                category: selectedTemplate.category,
                                content: selectedTemplate.content,
                              });
                            }}
                            className="btn btn-secondary"
                          >
                            取消
                          </button>
                          <button
                            onClick={handleSave}
                            disabled={saving}
                            className="btn btn-primary flex items-center gap-2"
                          >
                            <Save size={18} />
                            {saving ? '保存中...' : '保存'}
                          </button>
                        </>
                      ) : (
                        <button
                          onClick={() => setEditing(true)}
                          className="btn btn-primary"
                        >
                          编辑
                        </button>
                      )}
                    </div>
                  </div>
  
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium mb-1">名称</label>
                      <input
                        type="text"
                        value={editForm.name}
                        onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                        disabled={!editing}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-transparent disabled:opacity-50"
                      />
                    </div>
  
                    <div>
                      <label className="block text-sm font-medium mb-1">描述</label>
                      <input
                        type="text"
                        value={editForm.description}
                        onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                        disabled={!editing}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-transparent disabled:opacity-50"
                      />
                    </div>
  
                    <div>
                      <label className="block text-sm font-medium mb-1">分类</label>
                      <select
                        value={editForm.category}
                        onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
                        disabled={!editing}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-transparent disabled:opacity-50"
                      >
                        {CATEGORIES.map((cat) => (
                          <option key={cat.id} value={cat.id}>
                            {cat.name}
                          </option>
                        ))}
                      </select>
                    </div>
  
                    <div>
                      <label className="block text-sm font-medium mb-1">提示词内容</label>
                      <textarea
                        value={editForm.content}
                        onChange={(e) => setEditForm({ ...editForm, content: e.target.value })}
                        disabled={!editing}
                        rows={15}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-transparent font-mono text-sm disabled:opacity-50"
                      />
                    </div>
  
                    <div>
                      <label className="block text-sm font-medium mb-1">可用变量</label>
                      <div className="flex flex-wrap gap-2">
                        {extractVariables(editForm.content).map((v) => (
                          <span
                            key={v}
                            className="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-sm font-mono"
                          >
                            {v}
                          </span>
                        ))}
                        {extractVariables(editForm.content).length === 0 && (
                          <span className="text-gray-500 text-sm">暂无变量</span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-gray-500">
                  <AlertCircle size={48} className="mb-4 opacity-50" />
                  <p>请选择一个提示词进行编辑</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }
  ```

- [ ] **Step 2: 保存文件**
  保存 `frontend/src/pages/PromptManagement.tsx`

- [ ] **Step 3: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add frontend/src/pages/PromptManagement.tsx
  git commit -m "feat: add prompt management UI page"
  ```

---

### Task 8: 集成路由和导航

**Files:**
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: 读取现有 App.tsx**
  读取 `frontend/src/App.tsx`

- [ ] **Step 2: 导入 PromptManagement 组件**
  在导入部分添加：
  ```typescript
  import PromptManagement from './pages/PromptManagement';
  ```

- [ ] **Step 3: 添加路由**
  在路由配置中添加：
  ```tsx
  <Route path="/prompts" element={<PromptManagement />} />
  ```

- [ ] **Step 4: 添加导航入口**
  在导航菜单中添加"提示词管理"链接

- [ ] **Step 5: 保存并验证修改**
  保存文件，确保语法正确

- [ ] **Step 6: Commit**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai
  git add frontend/src/App.tsx
  git commit -m "feat: add prompt management route and navigation"
  ```

---

### Task 9: 测试和验证

**Files:**
- 无新增/修改文件

- [ ] **Step 1: 启动后端服务**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
  source venv/bin/activate
  python -m uvicorn main:app --host 0.0.0.0 --port 8001
  ```

- [ ] **Step 2: 启动前端服务**
  ```bash
  cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
  npm run dev
  ```

- [ ] **Step 3: 测试提示词管理页面**
  访问 http://localhost:5174/prompts，验证：
  - 可以看到各分类的提示词
  - 可以编辑提示词
  - 可以新建提示词
  - 可以删除自定义提示词
  - 可以重置默认提示词

- [ ] **Step 4: 测试各 agent 功能**
  测试选题、写稿、审稿、研究功能，验证提示词修改后实时生效

---

## 计划完成检查

**Spec 覆盖检查：**
- ✅ 扩展现有的 prompt_manager，添加缺失的默认提示词
- ✅ 修改各 agent 使用 prompt_manager
- ✅ 新增提示词管理 API 端点
- ✅ 新增提示词管理前端页面
- ✅ 默认提示词可重置但不可删除
- ✅ 修改后实时生效

**Placeholder 扫描：**
- ✅ 无 TBD/TODO
- ✅ 所有代码块完整
- ✅ 所有步骤明确

**类型一致性检查：**
- ✅ 所有类型定义一致
- ✅ 方法签名匹配
- ✅ 属性名称一致

---

## 总结

本计划包含 9 个任务，覆盖：
1. 扩展 prompt_manager.py
2. 修改 topic_agent.py
3. 修改 research_agent.py
4. 修改 review_agent.py
5. 创建 API 端点
6. 添加前端 API 服务
7. 创建前端管理页面
8. 集成路由和导航
9. 测试和验证
