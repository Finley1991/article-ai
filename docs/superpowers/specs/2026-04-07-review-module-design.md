# Phase 6: 审稿模块设计

> **目标：** 为文章提供 AI 审稿功能，包括多维度星级评分和 AI 润色，支持版本管理。
> **架构：** 轻量级独立审稿页面，与现有写稿流程无缝集成。

## 1. 整体架构

### 功能概述
在现有写稿流程中，"优化标题"之后新增"审稿"步骤。用户完成标题优化后，可以进入审稿页面进行 AI 评分和润色。

### 主要组件
1. **后端 API** (`backend/api/review.py`) - 审稿相关接口
2. **前端页面** (`frontend/src/pages/ReviewPage.tsx`) - 独立审稿页面
3. **数据模型扩展** - 扩展 ReviewScore 和 Project 模型

### 工作流程
1. 用户在 ArticleWriter 完成标题优化后，点击"下一步"进入审稿
2. 或在项目列表页直接点击"审稿"进入
3. 审稿页面显示：评分面板 + 文章预览 + 润色按钮
4. 用户可查看星级评分和改进建议
5. 点击"AI 润色"生成新版本
6. 用户可在历史版本间切换
7. 满意后点击"完成审稿"进入下一阶段

## 2. 数据模型设计

### 2.1 评分维度枚举
```python
class ReviewDimension(str, Enum):
    """评分维度枚举"""
    TITLE = "title"
    STRUCTURE = "structure"
    LOGIC = "logic"
    READABILITY = "readability"
    INNOVATION = "innovation"
    INFORMATIVENESS = "informativeness"
    TIMELINESS = "timeliness"
    PRACTICALITY = "practicality"
    APPEAL = "appeal"
    RESONANCE = "resonance"
    TITLE_CTR = "title_ctr"
```

### 2.2 维度评分模型
```python
class DimensionScore(BaseModel):
    """单个维度评分"""
    dimension: ReviewDimension
    score: int  # 1-5 星
    comment: str  # 简短评价
```

### 2.3 审稿评分模型
```python
class ReviewScore(BaseModel):
    """审稿评分"""
    overall_score: int  # 1-5 星，总体评分
    dimension_scores: List[DimensionScore]  # 各维度详细评分
    suggestions: List[str] = Field(default_factory=list)  # 改进建议
    reviewed_at: Optional[datetime] = None
```

### 2.4 内容版本模型
```python
class ContentVersion(BaseModel):
    """文章内容版本"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    version_type: str  # "original", "reviewed", "user_edited"
    created_at: datetime = Field(default_factory=datetime.now)
    description: str = ""  # 版本说明，如"AI 润色版"
```

### 2.5 Project 模型扩展
在现有 Project 模型中增加：
```python
class Project(BaseModel):
    # ... 现有字段 ...
    content_versions: List[ContentVersion] = Field(default_factory=list)
    current_version_id: Optional[str] = None
```

## 3. 后端 API 设计

### 3.1 API 端点列表

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/review/score` | AI 评分 |
| POST | `/api/review/polish` | AI 润色 |
| GET | `/api/review/versions/{project_id}` | 获取版本列表 |
| POST | `/api/review/versions/{project_id}/switch` | 切换版本 |
| POST | `/api/review/complete` | 完成审稿 |

### 3.2 API 详细设计

#### POST /api/review/score
AI 对文章进行多维度评分。

**请求：**
```json
{
  "project_id": "uuid-string"
}
```

**响应：**
```json
{
  "success": true,
  "review": {
    "overall_score": 4,
    "dimension_scores": [
      {
        "dimension": "title",
        "score": 5,
        "comment": "标题吸引力强"
      }
    ],
    "suggestions": ["建议1", "建议2", "建议3"],
    "reviewed_at": "2026-04-07T10:00:00Z"
  }
}
```

#### POST /api/review/polish
AI 润色文章，生成新版本。

**请求：**
```json
{
  "project_id": "uuid-string"
}
```

**响应：**
```json
{
  "success": true,
  "project": { /* Project 对象 */ }
}
```

#### GET /api/review/versions/{project_id}
获取项目的所有内容版本。

**响应：**
```json
{
  "success": true,
  "versions": [
    {
      "id": "uuid-string",
      "content": "文章内容",
      "version_type": "original",
      "created_at": "2026-04-07T10:00:00Z",
      "description": "原始版本"
    }
  ]
}
```

#### POST /api/review/versions/{project_id}/switch
切换到指定版本。

**请求：**
```json
{
  "version_id": "uuid-string"
}
```

**响应：**
```json
{
  "success": true,
  "project": { /* Project 对象 */ }
}
```

#### POST /api/review/complete
完成审稿，进入下一阶段。

**请求：**
```json
{
  "project_id": "uuid-string"
}
```

**响应：**
```json
{
  "success": true,
  "project": { /* Project 对象 */ }
}
```

### 3.3 实现要点
- 复用现有的 `LLMClient`
- 评分要求 JSON 格式输出，使用与 research 模块相同的解析方式
- 润色直接返回文本
- 版本保存时自动创建备份

## 4. 前端页面设计

### 4.1 页面布局
```
┌─────────────────────────────────────────────────────────┐
│  ← 返回  |  审稿阶段                          [完成审稿] │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────┐  ┌─────────────────────────────────┐ │
│  │   评分面板   │  │     文章预览                     │ │
│  │              │  │                                 │ │
│  │ ⭐⭐⭐⭐⭐ 标题  │  │  [版本切换下拉]            │ │
│  │ ⭐⭐⭐⭐   结构  │  │                                 │ │
│  │ ⭐⭐⭐⭐⭐ 逻辑  │  │  文章内容预览...           │ │
│  │ ...          │  │                                 │ │
│  │              │  │                                 │ │
│  │ 总体: ⭐⭐⭐⭐  │  │                                 │ │
│  │              │  │                                 │ │
│  │ [AI 评分]    │  │                                 │ │
│  │ [AI 润色]    │  │                                 │ │
│  └──────────────┘  └─────────────────────────────────┘ │
│                                                         │
│  ┌─────────────────────────────────────────────────┐  │
│  │  改进建议：                                     │  │
│  │  • 建议1                                       │  │
│  │  • 建议2                                       │  │
│  │  • ...                                         │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 4.2 功能点
1. **评分面板** - 左侧显示各维度星级，点击"AI 评分"生成
2. **文章预览** - 右侧显示文章内容，顶部版本切换下拉
3. **改进建议** - 底部显示 AI 建议列表
4. **操作按钮** - AI 评分、AI 润色、完成审稿

### 4.3 流程调整
- 修改 ArticleWriter 的进度条，添加"审稿"步骤
- 标题优化完成后，"下一步"跳转到 ReviewPage
- 完成审稿后，跳转到排版阶段（或项目列表）

### 4.4 新增文件
- `frontend/src/pages/ReviewPage.tsx` - 审稿页面
- `frontend/src/types/index.ts` - 新增审稿相关类型
- `frontend/src/services/api.ts` - 新增审稿 API 方法

## 5. LLM Prompt 设计

### 5.1 评分 Prompt
```
你是一个专业的文章审稿人。请从以下 11 个维度对文章进行评分（1-5星）：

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
{
  "overall_score": 1-5,
  "dimension_scores": [
    {"dimension": "title", "score": 1-5, "comment": "简短评价"},
    ...
  ],
  "suggestions": ["建议1", "建议2", "建议3"]
}

文章：
{content}
```

### 5.2 润色 Prompt
```
你是一个专业的文章编辑。请对以下文章进行润色，提升文章质量：

要求：
1. 保持原文核心观点不变
2. 优化语言表达，使其更流畅自然
3. 提升文章的可读性和吸引力
4. 修正可能存在的逻辑问题

只返回润色后的文章内容，不要其他解释。

文章：
{content}
```

### 5.3 实现要点
- 复用现有的 `LLMClient`
- 评分要求 JSON 格式输出，使用与 research 模块相同的解析方式
- 润色直接返回文本

## 6. 文件修改清单

### 后端文件
- 修改：`backend/models/schemas.py` - 扩展 ReviewScore，新增 ReviewDimension、DimensionScore、ContentVersion
- 新建：`backend/api/review.py` - 审稿 API 端点
- 修改：`backend/api/__init__.py` - 导出 review 路由
- 修改：`backend/main.py` - 注册 review 路由

### 前端文件
- 修改：`frontend/src/types/index.ts` - 添加审稿模块 TypeScript 类型
- 修改：`frontend/src/services/api.ts` - 添加审稿 API 调用方法
- 新建：`frontend/src/pages/ReviewPage.tsx` - 审稿页面
- 修改：`frontend/src/pages/ArticleWriter.tsx` - 进度条添加审稿步骤，跳转逻辑

### 文档文件
- 本文档：`docs/superpowers/specs/2026-04-07-review-module-design.md`
