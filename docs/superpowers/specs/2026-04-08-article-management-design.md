# Phase 8: 多文章管理设计

> **目标：** 增强现有项目列表页面，添加搜索、筛选、排序、批量删除等功能。
> **架构：** 扩展 Dashboard 组件和 projects API，添加多文章管理功能。

## 1. 整体架构

### 功能概述
在现有的 Dashboard（项目列表）页面基础上，增加：
- 搜索框：按标题搜索项目
- 筛选栏：状态筛选、日期筛选
- 排序选项：按日期、标题排序
- 批量操作：多选项目、批量删除

### 主要组件
1. **Dashboard 扩展** - 增强现有的 Dashboard 组件
2. **搜索和筛选 UI** - 顶部搜索和筛选区域
3. **批量操作栏** - 选中项目后显示的批量操作按钮
4. **项目列表增强** - 支持多选、更好的信息展示

### 工作流程
1. 用户进入 Dashboard 页面
2. 使用搜索框搜索项目
3. 使用筛选栏按状态或日期筛选
4. 使用排序选项调整显示顺序
5. 可以多选项目进行批量删除

## 2. 前端页面设计

### 2.1 页面布局
```
┌─────────────────────────────────────────────────────────────────┐
│  Article-AI  |  项目列表                                     │
├─────────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ [搜索框...]  [状态筛选▼]  [日期筛选▼]  [排序▼]     │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                               │
│  [x] 项目1    标题: xxx    状态: writing    更新: 2026-04-07 │
│  [x] 项目2    标题: xxx    状态: completed  更新: 2026-04-06 │
│  [ ] 项目3    标题: xxx    状态: reviewing  更新: 2026-04-05 │
│  ...                                                         │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  已选择 2 个项目  [删除选中]  [取消选择]             │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                               │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 功能点
1. **搜索框** - 实时按标题搜索项目
2. **状态筛选** - 下拉选择：全部、选题中、写稿中、审稿中、排版中、已完成
3. **日期筛选** - 按创建或更新日期筛选（今天、本周、本月、自定义）
4. **排序选项** - 按更新时间、创建时间、标题排序
5. **多选功能** - 每个项目左侧有复选框
6. **批量操作栏** - 选中项目后显示，包含"删除选中"和"取消选择"
7. **项目卡片增强** - 显示更多信息：状态、更新时间、简短描述

## 3. 数据模型和 API 设计

### 3.1 后端 API 扩展

在现有的 projects API 基础上，添加筛选和搜索参数：

```
GET /api/projects?search=xxx&status=xxx&date_from=xxx&date_to=xxx&order_by=xxx
```

**查询参数：**
- `search` - 搜索关键词（可选）
- `status` - 状态筛选（可选）：topic_selection, writing, reviewing, formatting, completed
- `date_from` - 起始日期（可选）
- `date_to` - 结束日期（可选）
- `order_by` - 排序字段（可选）：updated_at, created_at, title
- `order_dir` - 排序方向（可选）：asc, desc（默认 desc）

### 3.2 批量删除 API

新增批量删除端点：

```
POST /api/projects/batch-delete
```

**请求体：**
```json
{
  "project_ids": ["uuid1", "uuid2", "uuid3"]
}
```

**响应：**
```json
{
  "success": true,
  "deleted_count": 3
}
```

### 3.3 前端类型扩展

在 `frontend/src/types/index.ts` 中添加：

```typescript
export interface ProjectListQuery {
  search?: string;
  status?: ProjectStatus;
  date_from?: string;
  date_to?: string;
  order_by?: 'updated_at' | 'created_at' | 'title';
  order_dir?: 'asc' | 'desc';
}

export interface BatchDeleteRequest {
  project_ids: string[];
}

export interface BatchDeleteResponse {
  success: boolean;
  deleted_count: number;
}
```

## 4. 文件修改清单

### 后端文件
- **修改：** `backend/api/projects.py` - 扩展 list_projects 支持搜索、筛选、排序，新增 batch_delete 端点
- **修改：** `backend/main.py` - 注册批量删除路由

### 前端文件
- **修改：** `frontend/src/types/index.ts` - 添加 ProjectListQuery、BatchDeleteRequest、BatchDeleteResponse 类型
- **修改：** `frontend/src/services/api.ts` - 添加 listProjects（带查询参数）、batchDeleteProjects API 方法
- **修改：** `frontend/src/pages/Dashboard.tsx` - 完全重写 Dashboard 组件，添加搜索、筛选、排序、多选、批量删除功能

### 文档文件
- **新建：** `docs/superpowers/specs/2026-04-08-article-management-design.md` - 本文档
