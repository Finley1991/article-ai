# 懒人一键写文自定义提示词和图片调整实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为懒人一键写文增加提示词自定义能力，并在审稿阶段增加图片编辑功能

**Architecture:** 保持现有架构不变，增量修改相关组件

**Tech Stack:** React + TypeScript (前端), FastAPI + Python (后端)

---

## 文件结构

| 文件 | 操作 | 说明 |
|------|------|------|
| `backend/models/schemas.py:425-427` | 修改 | 更新 `LazyWriteRequest`，添加可选字段 |
| `backend/core/prompt_manager.py` | 修改 | 添加默认 lazy_writer 模板 |
| `backend/core/lazy_writer_agent.py` | 修改 | 集成 prompt_manager，支持自定义提示词 |
| `backend/api/lazy_writer.py` | 修改 | 更新 API 端点接收新参数 |
| `frontend/src/types/index.ts:384-397` | 修改 | 更新 TypeScript 类型 |
| `frontend/src/services/api.ts:316-325` | 修改 | 更新 API 调用 |
| `frontend/src/pages/LazyWriter.tsx` | 修改 | 添加提示词选择/编辑 UI |
| `frontend/src/pages/ReviewPage.tsx` | 修改 | 添加图片编辑功能 |

---

### Task 1: 更新后端类型定义

**Files:**
- Modify: `backend/models/schemas.py:425-427`

- [ ] **Step 1: 更新 LazyWriteRequest**

修改 `LazyWriteRequest` 类：

```python
class LazyWriteRequest(BaseModel):
    """懒人写文启动请求"""
    topic: str
    template_id: Optional[str] = None
    custom_prompt: Optional[str] = None
```

- [ ] **Step 2: 验证修改**

确保文件可以正常导入（语法检查）：

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
python -c "from models.schemas import LazyWriteRequest; print('OK')"
```

Expected: 输出 "OK"

- [ ] **Step 3: Commit**

```bash
git add backend/models/schemas.py
git commit -m "feat: add template_id and custom_prompt to LazyWriteRequest"
```

---

### Task 2: 添加默认 lazy_writer 提示词模板

**Files:**
- Modify: `backend/core/prompt_manager.py`

- [ ] **Step 1: 添加 DEFAULT_LAZY_WRITER_TEMPLATE**

在文件顶部的默认模板区域（`DEFAULT_REVIEW_POLISH_TEMPLATE` 之后）添加：

```python
DEFAULT_LAZY_WRITER_TEMPLATE = PromptTemplate(
    id="default_lazy_writer",
    name="默认懒人写文提示词",
    description="懒人一键写文使用的默认提示词",
    category="lazy_writer",
    content="""你是一位专业的微信公众号文章写作专家。请根据以下搜索结果和用户主题，创作一篇高质量的微信公众号文章。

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

请开始创作：""",
    variables=["topic", "search_results"],
    is_default=True
)
```

- [ ] **Step 2: 在 PromptManager.__init__ 中注册新模板**

在 `_load_templates` 方法中，添加新模板到 `self._templates`：

```python
# Load defaults
self._templates[DEFAULT_OUTLINE_TEMPLATE.id] = DEFAULT_OUTLINE_TEMPLATE
self._templates[DEFAULT_ARTICLE_TEMPLATE.id] = DEFAULT_ARTICLE_TEMPLATE
self._templates[DEFAULT_TITLE_TEMPLATE.id] = DEFAULT_TITLE_TEMPLATE
self._templates[DEFAULT_TOPIC_GENERATION_TEMPLATE.id] = DEFAULT_TOPIC_GENERATION_TEMPLATE
self._templates[DEFAULT_RESEARCH_SUMMARY_TEMPLATE.id] = DEFAULT_RESEARCH_SUMMARY_TEMPLATE
self._templates[DEFAULT_REVIEW_SCORE_TEMPLATE.id] = DEFAULT_REVIEW_SCORE_TEMPLATE
self._templates[DEFAULT_REVIEW_POLISH_TEMPLATE.id] = DEFAULT_REVIEW_POLISH_TEMPLATE
self._templates[DEFAULT_LAZY_WRITER_TEMPLATE.id] = DEFAULT_LAZY_WRITER_TEMPLATE
```

- [ ] **Step 3: 在 reset_template 中添加支持**

在 `reset_template` 方法的 `default_templates` 列表中添加：

```python
default_templates = [
    DEFAULT_OUTLINE_TEMPLATE,
    DEFAULT_ARTICLE_TEMPLATE,
    DEFAULT_TITLE_TEMPLATE,
    DEFAULT_TOPIC_GENERATION_TEMPLATE,
    DEFAULT_RESEARCH_SUMMARY_TEMPLATE,
    DEFAULT_REVIEW_SCORE_TEMPLATE,
    DEFAULT_REVIEW_POLISH_TEMPLATE,
    DEFAULT_LAZY_WRITER_TEMPLATE,
]
```

- [ ] **Step 4: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
python -c "
from core.prompt_manager import get_prompt_manager
pm = get_prompt_manager()
template = pm.get_template('default_lazy_writer')
print(f'Loaded template: {template.name}, category: {template.category}')
assert template.id == 'default_lazy_writer'
print('OK')
"
```

Expected: 输出模板信息和 "OK"

- [ ] **Step 5: Commit**

```bash
git add backend/core/prompt_manager.py
git commit -m "feat: add default lazy_writer prompt template"
```

---

### Task 3: 更新 LazyWriterAgent 支持自定义提示词

**Files:**
- Modify: `backend/core/lazy_writer_agent.py`

- [ ] **Step 1: 导入 prompt_manager**

在文件顶部的导入区域添加：

```python
from core.prompt_manager import get_prompt_manager
```

- [ ] **Step 2: 在 __init__ 中初始化 prompt_manager**

修改 `LazyWriterAgent.__init__`：

```python
def __init__(self):
    self.settings = get_settings()
    self.llm_client = get_llm_client()
    self.search_provider = get_search_provider()
    self.comfyui_client = get_comfyui_client()
    self.prompt_manager = get_prompt_manager()
```

- [ ] **Step 3: 移除模块级的 LAZY_WRITER_PROMPT**

删除或注释掉文件顶部的 `LAZY_WRITER_PROMPT` 常量（大约第 28-47 行）

- [ ] **Step 4: 修改 _generate_article 方法**

更新 `_generate_article` 方法签名和实现：

```python
async def _generate_article(
    self,
    topic: str,
    search_results: List[SearchResult],
    template_id: Optional[str] = None,
    custom_prompt: Optional[str] = None
) -> str:
    """使用 LLM 生成文章"""
    # 格式化搜索结果
    search_text = "\n\n".join([
        f"【{i+1}】{result.title}\n{result.snippet}\nURL: {result.url}"
        for i, result in enumerate(search_results)
    ])

    # 构建提示词
    if custom_prompt:
        prompt_template = custom_prompt
    elif template_id:
        template = self.prompt_manager.get_template(template_id)
        if template:
            prompt_template = template.content
        else:
            template = self.prompt_manager.get_template("default_lazy_writer")
            prompt_template = template.content if template else ""
    else:
        template = self.prompt_manager.get_template("default_lazy_writer")
        prompt_template = template.content if template else ""

    # 替换变量
    prompt = prompt_template.format(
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
```

- [ ] **Step 5: 修改 run_full_flow 方法**

更新 `run_full_flow` 方法签名，添加新参数并传递给 `_generate_article`：

```python
async def run_full_flow(
    self,
    topic: str,
    task_id: str,
    status_callback: Callable[[LazyWriteStatus, str, int], None],
    template_id: Optional[str] = None,
    custom_prompt: Optional[str] = None
) -> Project:
    # ... 保持前面的代码不变 ...
    
    # 步骤3: 生成文章（带 [[IMG_PROMPT]] 标签）
    status_callback(LazyWriteStatus.GENERATING_ARTICLE, "正在生成文章...", 40)
    article_content = await self._generate_article(
        topic, 
        search_results,
        template_id,
        custom_prompt
    )
    
    # ... 保持后面的代码不变 ...
```

- [ ] **Step 6: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
python -c "
from core.lazy_writer_agent import get_lazy_writer_agent
agent = get_lazy_writer_agent()
print('Agent loaded OK')
assert hasattr(agent, 'prompt_manager')
print('OK')
"
```

Expected: 输出 "Agent loaded OK" 和 "OK"

- [ ] **Step 7: Commit**

```bash
git add backend/core/lazy_writer_agent.py
git commit -m "feat: integrate prompt_manager into LazyWriterAgent"
```

---

### Task 4: 更新 LazyWriter API 端点

**Files:**
- Modify: `backend/api/lazy_writer.py`

- [ ] **Step 1: 更新 /start 端点**

修改 `start_lazy_write` 函数，接收新参数并传递给 agent：

```python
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
                update_status,
                request.template_id,
                request.custom_prompt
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
```

- [ ] **Step 2: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
python -c "
from api.lazy_writer import router
print('Router imports OK')
print('OK')
"
```

Expected: 输出 "Router imports OK" 和 "OK"

- [ ] **Step 3: Commit**

```bash
git add backend/api/lazy_writer.py
git commit -m "feat: update lazy_writer API to accept template_id and custom_prompt"
```

---

### Task 5: 更新前端 TypeScript 类型

**Files:**
- Modify: `frontend/src/types/index.ts:384-397`

- [ ] **Step 1: 更新 LazyWriteRequest 接口**

修改 `LazyWriteRequest`：

```typescript
export interface LazyWriteRequest {
  topic: string;
  template_id?: string;
  custom_prompt?: string;
}
```

- [ ] **Step 2: 验证修改**

运行 TypeScript 类型检查（如果有）：

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npx tsc --noEmit 2>&1 | head -20
```

Expected: 没有类型错误

- [ ] **Step 3: Commit**

```bash
git add frontend/src/types/index.ts
git commit -m "feat: update LazyWriteRequest TypeScript types"
```

---

### Task 6: 更新前端 API 服务

**Files:**
- Modify: `frontend/src/services/api.ts:316-325`

- [ ] **Step 1: 更新 startLazyWrite 函数**

修改 `startLazyWrite` 函数签名和实现：

```typescript
export const startLazyWrite = async (
  topic: string,
  template_id?: string,
  custom_prompt?: string
): Promise<LazyWriteStatusResponse> => {
  const response = await api.post('/lazy-writer/start', {
    topic,
    template_id,
    custom_prompt
  });
  return response.data;
};
```

- [ ] **Step 2: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npx tsc --noEmit 2>&1 | head -20
```

Expected: 没有类型错误

- [ ] **Step 3: Commit**

```bash
git add frontend/src/services/api.ts
git commit -m "feat: update startLazyWrite API to accept template_id and custom_prompt"
```

---

### Task 7: 更新 LazyWriter 前端页面 - 第一部分（提示词选择）

**Files:**
- Modify: `frontend/src/pages/LazyWriter.tsx`

- [ ] **Step 1: 更新导入**

在文件顶部添加 `getTemplates`、`createPrompt` 和相关类型的导入：

```typescript
import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Circle, Loader2, Edit, Save } from 'lucide-react';
import { startLazyWrite, getLazyWriteStatus, getTemplates, createPrompt } from '../services/api';
import type { LazyWriteStatus, LazyWriteStatusResponse, PromptTemplate } from '../types';
```

- [ ] **Step 2: 添加新的状态变量**

在组件内部的状态区域添加：

```typescript
const [topic, setTopic] = useState('');
const [isGenerating, setIsGenerating] = useState(false);
const [currentStatus, setCurrentStatus] = useState<LazyWriteStatusResponse | null>(null);
const [taskId, setTaskId] = useState<string | null>(null);
const [templates, setTemplates] = useState<PromptTemplate[]>([]);
const [selectedTemplateId, setSelectedTemplateId] = useState<string>('default_lazy_writer');
const [showPromptEditor, setShowPromptEditor] = useState(false);
const [editingPrompt, setEditingPrompt] = useState('');
const [savingTemplate, setSavingTemplate] = useState(false);
const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
```

- [ ] **Step 3: 添加加载模板的 useEffect**

在现有 `useEffect` 之后添加：

```typescript
useEffect(() => {
  loadTemplates();
}, []);

const loadTemplates = async () => {
  try {
    const allTemplates = await getPrompts();
    // 只显示 article 和 lazy_writer 分类的模板
    const filtered = allTemplates.filter(t => 
      t.category === 'article' || t.category === 'lazy_writer'
    );
    setTemplates(filtered);
  } catch (error) {
    console.error('Failed to load templates:', error);
  }
};
```

- [ ] **Step 4: 更新 startGeneration 函数**

修改 `startGeneration` 函数：

```typescript
const startGeneration = async () => {
  if (!topic.trim()) return;

  setIsGenerating(true);
  try {
    const customPrompt = showPromptEditor ? editingPrompt : undefined;
    const templateId = !showPromptEditor && selectedTemplateId !== 'default_lazy_writer' 
      ? selectedTemplateId 
      : (showPromptEditor ? undefined : selectedTemplateId);
    
    const response = await startLazyWrite(
      topic.trim(),
      templateId,
      customPrompt
    );
    setCurrentStatus(response);
    setTaskId(response.task_id || null);
  } catch (error) {
    console.error('Failed to start lazy write:', error);
    setIsGenerating(false);
  }
};
```

- [ ] **Step 5: 在输入表单区域添加提示词选择 UI**

在主题输入框的 `div` 之后添加：

```jsx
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

{/* 提示词选择 */}
<div>
  <label className="block text-lg font-medium mb-3">
    提示词模板
  </label>
  <div className="flex gap-2">
    <select
      value={selectedTemplateId}
      onChange={(e) => {
        setSelectedTemplateId(e.target.value);
        setShowPromptEditor(false);
      }}
      disabled={showPromptEditor}
      className="flex-1 px-4 py-3 bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none"
    >
      <option value="default_lazy_writer">默认懒人写文提示词</option>
      {templates.map(t => (
        <option key={t.id} value={t.id}>{t.name}</option>
      ))}
    </select>
    <button
      onClick={() => {
        if (!showPromptEditor) {
          const currentTemplate = selectedTemplateId === 'default_lazy_writer'
            ? templates.find(t => t.id === 'default_lazy_writer') || templates[0]
            : templates.find(t => t.id === selectedTemplateId);
          if (currentTemplate) {
            setEditingPrompt(currentTemplate.content);
          }
        }
        setShowPromptEditor(!showPromptEditor);
      }}
      className="px-4 py-3 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg transition-colors"
    >
      <Edit size={20} />
    </button>
  </div>
</div>
```

- [ ] **Step 6: 暂时完成这一步，提交部分修改**

```bash
git add frontend/src/pages/LazyWriter.tsx
git commit -m "feat: add template selector UI to LazyWriter"
```

---

### Task 8: 更新 LazyWriter 前端页面 - 第二部分（提示词编辑模态框）

**Files:**
- Modify: `frontend/src/pages/LazyWriter.tsx`

- [ ] **Step 1: 添加提示词编辑模态框的 JSX**

在输入表单 `div` 的结束标签之后，在 `</div>` 之前添加模态框：

```jsx
{/* 提示词编辑模态框 */}
{showPromptEditor && (
  <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-xl w-full max-w-3xl max-h-[90vh] overflow-hidden flex flex-col">
      <div className="p-6 border-b border-gray-200 dark:border-gray-700">
        <h2 className="text-xl font-bold">编辑提示词</h2>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          可用变量：{'{topic}'}、{'{search_results}'}
        </p>
      </div>
      <div className="p-6 flex-1 overflow-auto">
        <textarea
          value={editingPrompt}
          onChange={(e) => setEditingPrompt(e.target.value)}
          className="w-full h-80 px-4 py-3 bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none font-mono text-sm"
        />
      </div>
      <div className="p-6 border-t border-gray-200 dark:border-gray-700 flex gap-3 justify-end">
        <button
          onClick={() => setShowPromptEditor(false)}
          className="px-4 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg transition-colors"
        >
          取消
        </button>
        <button
          onClick={async () => {
            const name = prompt('请输入模板名称：');
            if (!name) return;
            
            const description = prompt('请输入模板描述：') || '';
            
            setSavingTemplate(true);
            try {
              const newTemplate = await createPrompt({
                name,
                description,
                category: 'lazy_writer',
                content: editingPrompt
              });
              setTemplates(prev => [...prev, newTemplate]);
              setSelectedTemplateId(newTemplate.id);
              setShowPromptEditor(false);
              alert('模板保存成功！');
            } catch (error) {
              console.error('Failed to save template:', error);
              alert('保存模板失败');
            } finally {
              setSavingTemplate(false);
            }
          }}
          disabled={savingTemplate}
          className="px-4 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg transition-colors flex items-center gap-2"
        >
          {savingTemplate ? (
            <Loader2 size={16} className="animate-spin" />
          ) : (
            <Save size={16} />
          )}
          保存为新模板
        </button>
        <button
          onClick={() => {
            // 仅使用，不保存
            setShowPromptEditor(true); // 保持打开状态
          }}
          className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
        >
          仅本次使用
        </button>
      </div>
    </div>
  </div>
)}
```

- [ ] **Step 2: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npx tsc --noEmit 2>&1 | head -20
```

Expected: 没有类型错误

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/LazyWriter.tsx
git commit -m "feat: add prompt editor modal to LazyWriter"
```

---

### Task 9: 更新 ReviewPage - 添加图片编辑功能 - 第一部分

**Files:**
- Modify: `frontend/src/pages/ReviewPage.tsx`

- [ ] **Step 1: 更新导入**

添加新的图标和 API 导入：

```typescript
import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, Sparkles, Check, Star, Loader2, FileText, Copy,
  Image, Trash2, RefreshCw, Plus
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { 
  getProject, scoreArticle, polishArticle, getVersions, switchVersion, 
  completeReview, generateImage, deleteImage, getImages, selectImages
} from '../services/api';
import type { Project, ContentVersion, ImageItem } from '../types';
```

- [ ] **Step 2: 更新 ReviewTab 类型**

```typescript
type ReviewTab = 'scoring' | 'preview' | 'images' | 'formatting';
```

- [ ] **Step 3: 添加新的状态变量**

```typescript
const [activeTab, setActiveTab] = useState<ReviewTab>('scoring');
const [copied, setCopied] = useState(false);
const [images, setImages] = useState<ImageItem[]>([]);
const [selectedImageId, setSelectedImageId] = useState<string | null>(null);
const [generatingImage, setGeneratingImage] = useState<string | null>(null);
const [imagePromptEdits, setImagePromptEdits] = useState<Record<string, string>>({});
```

- [ ] **Step 4: 更新 loadData 函数加载图片**

在 `loadData` 函数中添加图片加载：

```typescript
const loadData = async (projectId: string) => {
  try {
    const data = await getProject(projectId);
    setProject(data);
    setSelectedVersionId(data.current_version_id || '');
    setImages(data.images || []);
    
    // 初始化图片提示词编辑状态
    const promptEdits: Record<string, string> = {};
    (data.images || []).forEach(img => {
      if (img.prompt) promptEdits[img.id] = img.prompt;
    });
    setImagePromptEdits(promptEdits);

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
```

- [ ] **Step 5: 添加图片处理函数**

在现有函数之后添加：

```typescript
const handleRegenerateImage = async (imageItem: ImageItem) => {
  if (!project) return;
  
  const prompt = imagePromptEdits[imageItem.id] || imageItem.prompt || '';
  if (!prompt.trim()) {
    alert('请先输入图片提示词');
    return;
  }
  
  setGeneratingImage(imageItem.id);
  try {
    const result = await generateImage({
      project_id: project.id,
      prompt: prompt.trim()
    });
    
    if (result.image) {
      const newImages = images.map(img => 
        img.id === imageItem.id ? result.image! : img
      );
      setImages(newImages);
      
      // 更新项目
      setProject(prev => prev ? { ...prev, images: newImages } : null);
      
      alert('图片重新生成成功！');
    }
  } catch (error) {
    console.error('Failed to regenerate image:', error);
    alert('图片生成失败');
  } finally {
    setGeneratingImage(null);
  }
};

const handleDeleteImage = async (imageItem: ImageItem) => {
  if (!project) return;
  
  if (!confirm('确定要删除这张图片吗？')) return;
  
  try {
    await deleteImage(project.id, imageItem.id);
    
    const newImages = images.filter(img => img.id !== imageItem.id);
    setImages(newImages);
    
    // 更新项目并从内容中移除图片
    if (project.content) {
      const imgMarkdownPattern = new RegExp(
        `!\\[.*?\\]\\(${imageItem.url.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\)`,
        'g'
      );
      const newContent = project.content.replace(imgMarkdownPattern, '');
      setProject(prev => prev ? { ...prev, content: newContent, images: newImages } : null);
    }
    
    if (selectedImageId === imageItem.id) {
      setSelectedImageId(null);
    }
    
    alert('图片已删除');
  } catch (error) {
    console.error('Failed to delete image:', error);
    alert('删除图片失败');
  }
};
```

- [ ] **Step 6: Commit 这部分修改**

```bash
git add frontend/src/pages/ReviewPage.tsx
git commit -m "feat: add image editing state and functions to ReviewPage"
```

---

### Task 10: 更新 ReviewPage - 添加图片编辑功能 - 第二部分（UI）

**Files:**
- Modify: `frontend/src/pages/ReviewPage.tsx`

- [ ] **Step 1: 添加图片 Tab**

在 Tab Navigation 区域添加 "图片" tab：

```jsx
{/* Tab Navigation */}
<div className="card p-2 mb-6 flex gap-2">
  <button
    onClick={() => setActiveTab('scoring')}
    className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
      activeTab === 'scoring'
        ? 'bg-primary-500 text-white'
        : 'text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
    }`}
  >
    评分
  </button>
  <button
    onClick={() => setActiveTab('preview')}
    className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
      activeTab === 'preview'
        ? 'bg-primary-500 text-white'
        : 'text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
    }`}
  >
    文章预览
  </button>
  <button
    onClick={() => setActiveTab('images')}
    className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
      activeTab === 'images'
        ? 'bg-primary-500 text-white'
        : 'text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
    }`}
  >
    图片
  </button>
  <button
    onClick={() => setActiveTab('formatting')}
    className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
      activeTab === 'formatting'
        ? 'bg-primary-500 text-white'
        : 'text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
    }`}
  >
    排版
  </button>
</div>
```

- [ ] **Step 2: 添加图片 Tab 内容**

在 Right Column 区域添加图片 tab 的内容（在 `activeTab === 'formatting'` 之前添加）：

```jsx
{activeTab === 'images' && (
  <div className="lg:col-span-2 space-y-6">
    <div className="grid gap-6 lg:grid-cols-3">
      {/* 图片列表面板 */}
      <div className="space-y-4">
        <div className="card p-6">
          <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Image size={20} />
            文章图片
          </h2>
          
          {images.length === 0 ? (
            <p className="text-sm text-gray-500 text-center py-8">
              暂无图片
            </p>
          ) : (
            <div className="space-y-3 max-h-96 overflow-auto">
              {images.map((img) => (
                <div 
                  key={img.id}
                  className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                    selectedImageId === img.id 
                      ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20' 
                      : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700'
                  }`}
                  onClick={() => setSelectedImageId(img.id)}
                >
                  <img 
                    src={img.url} 
                    alt={img.prompt || '图片'}
                    className="w-full h-32 object-cover rounded mb-2"
                  />
                  <div className="text-xs text-gray-500 dark:text-gray-400 truncate">
                    {img.prompt || '无提示词'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      
      {/* 图片编辑面板 */}
      <div className="lg:col-span-2">
        <div className="card p-6">
          {selectedImageId ? (
            <>
              {(() => {
                const selectedImage = images.find(img => img.id === selectedImageId);
                if (!selectedImage) return null;
                
                return (
                  <div className="space-y-6">
                    <div>
                      <img 
                        src={selectedImage.url} 
                        alt={selectedImage.prompt || '图片'}
                        className="w-full max-h-80 object-contain rounded-lg"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium mb-2">
                        图片提示词
                      </label>
                      <textarea
                        value={imagePromptEdits[selectedImage.id] || selectedImage.prompt || ''}
                        onChange={(e) => setImagePromptEdits(prev => ({
                          ...prev,
                          [selectedImage.id]: e.target.value
                        }))}
                        className="w-full px-4 py-3 bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none"
                        rows={4}
                      />
                    </div>
                    
                    <div className="flex gap-3">
                      <button
                        onClick={() => handleRegenerateImage(selectedImage)}
                        disabled={generatingImage === selectedImage.id}
                        className="btn btn-primary flex items-center gap-2"
                      >
                        {generatingImage === selectedImage.id ? (
                          <>
                            <Loader2 size={16} className="animate-spin" />
                            生成中...
                          </>
                        ) : (
                          <>
                            <RefreshCw size={16} />
                            重新生成
                          </>
                        )}
                      </button>
                      <button
                        onClick={() => handleDeleteImage(selectedImage)}
                        className="btn btn-secondary text-red-600 hover:text-red-700 flex items-center gap-2"
                      >
                        <Trash2 size={16} />
                        删除
                      </button>
                    </div>
                  </div>
                );
              })()}
            </>
          ) : (
            <div className="text-center py-12 text-gray-500">
              请选择一张图片进行编辑
            </div>
          )}
        </div>
      </div>
    </div>
  </div>
)}
```

- [ ] **Step 3: 验证修改**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npx tsc --noEmit 2>&1 | head -20
```

Expected: 没有类型错误

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/ReviewPage.tsx
git commit -m "feat: add image editing UI to ReviewPage"
```

---

### Task 11: 最终验证和集成测试

**Files:**
- All modified files

- [ ] **Step 1: 运行后端语法检查**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/backend
python -c "
import sys
sys.path.insert(0, '.')
from models.schemas import LazyWriteRequest
from core.prompt_manager import get_prompt_manager
from core.lazy_writer_agent import get_lazy_writer_agent
from api.lazy_writer import router
print('All imports OK')
"
```

Expected: 输出 "All imports OK"

- [ ] **Step 2: 运行前端类型检查**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npx tsc --noEmit 2>&1
```

Expected: 没有类型错误

- [ ] **Step 3: 查看 git 状态**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git status
git log --oneline -10
```

Expected: 所有修改已提交，在 feature 分支上

- [ ] **Step 4: 提交最终验证**

```bash
git commit --allow-empty -m "chore: complete implementation plan"
```

---

## 计划完成！

Plan complete and saved to `docs/superpowers/plans/2026-04-22-lazy-writer-custom-prompts-plan.md`. Two execution options:

1. **Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. **Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
