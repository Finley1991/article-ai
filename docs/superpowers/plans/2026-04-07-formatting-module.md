# Phase 7: 排版模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 ReviewPage 添加排版标签页，使用 iframe 嵌入 doocs/md 微信排版编辑器。

**Architecture:** 修改 ReviewPage 组件，添加三标签页切换（评分/预览/排版），排版标签页包含复制按钮和 doocs/md iframe。

**Tech Stack:** React + TypeScript + Tailwind CSS + Lucide React

---

## Task 1: Add tab state management to ReviewPage

**Files:**
- Modify: `frontend/src/pages/ReviewPage.tsx`

- [ ] **Step 1: Add imports for new icons**

在文件顶部的 import 语句中添加 `Copy` 图标：

```typescript
import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Sparkles, Check, Star, Loader2, RotateCcw, FileText, Copy } from 'lucide-react';
```

- [ ] **Step 2: Add tab type definition and state**

在 `export default function ReviewPage()` 之前添加：

```typescript
type ReviewTab = 'scoring' | 'preview' | 'formatting';
```

在组件内部的 state 声明区域（约第 42 行后）添加：

```typescript
  const [activeTab, setActiveTab] = useState<ReviewTab>('scoring');
  const [copied, setCopied] = useState(false);
```

- [ ] **Step 3: Add copy content handler**

在 `handleComplete` 函数之后（约第 140 行后）添加：

```typescript
  const handleCopyToClipboard = async () => {
    if (!project?.content) return;
    try {
      await navigator.clipboard.writeText(project.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Failed to copy:', error);
      alert('复制失败');
    }
  };
```

- [ ] **Step 4: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/pages/ReviewPage.tsx
git commit -m "feat: add tab state and copy handler for formatting module"
```

---

## Task 2: Add tab switching UI to ReviewPage

**Files:**
- Modify: `frontend/src/pages/ReviewPage.tsx`

- [ ] **Step 1: Replace header with tabbed interface**

找到页面标题区域（约第 161-195 行），在 Header div 之后、grid div 之前添加标签页切换 UI：

原内容：
```tsx
      </div>

      <div className="grid gap-8 lg:grid-cols-3">
```

替换为：
```tsx
      </div>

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

      <div className="grid gap-8 lg:grid-cols-3">
```

- [ ] **Step 2: Wrap scoring panel with tab condition**

找到左侧评分面板区域（约第 198-292 行），用条件渲染包裹：

在 `<div className="space-y-6">` 之前添加：
```tsx
        {activeTab === 'scoring' && (
```

在 `</div>`（左侧面板结束）之后添加：
```tsx
        )}
```

- [ ] **Step 3: Wrap preview panel with tab condition**

找到右侧文章预览区域（约第 294-334 行），修改为：

将右侧列的 `lg:col-span-2` div 内的内容用条件包裹：

```tsx
        <div className="lg:col-span-2 space-y-6">
          {activeTab === 'preview' && (
            <>
              {/* Version Selector */}
              {versions.length > 0 && (
                <div className="card p-6">
                  <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold">版本</h2>
                    <select
                      value={selectedVersionId}
                      onChange={(e) => handleSwitchVersion(e.target.value)}
                      disabled={switchingVersion}
                      className="input w-64"
                    >
                      {versions.map((version) => (
                        <option key={version.id} value={version.id}>
                          {version.description} ({new Date(version.created_at).toLocaleString('zh-CN')})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}

              {/* Article Preview */}
              <div className="card p-6">
                <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <FileText size={20} />
                  文章预览
                </h2>
                {project.content ? (
                  <div className="prose dark:prose-invert max-w-none">
                    <ReactMarkdown>{project.content}</ReactMarkdown>
                  </div>
                ) : (
                  <div className="text-gray-500 text-center py-12">
                    暂无文章内容
                  </div>
                )}
              </div>
            </>
          )}
```

- [ ] **Step 4: Add formatting tab content**

在预览标签页的 `</>` 结束后，添加排版标签页内容：

```tsx

          {activeTab === 'formatting' && (
            <div className="space-y-4">
              {/* Copy Button */}
              <div className="card p-6">
                <button
                  onClick={handleCopyToClipboard}
                  disabled={!project?.content}
                  className="btn btn-primary w-full flex items-center justify-center gap-2"
                >
                  {copied ? (
                    <>
                      <Check size={20} />
                      已复制
                    </>
                  ) : (
                    <>
                      <Copy size={20} />
                      复制文章内容到剪贴板
                    </>
                  )}
                </button>
                {!project?.content && (
                  <p className="text-sm text-gray-500 mt-2 text-center">
                    暂无文章内容可复制
                  </p>
                )}
              </div>

              {/* doocs/md iframe */}
              <div className="card p-0 overflow-hidden">
                <iframe
                  src="https://md.doocs.org"
                  className="w-full border-0"
                  style={{ height: '80vh' }}
                  title="doocs/md 微信排版编辑器"
                  sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
                />
              </div>
            </div>
          )}
```

确保闭合右侧列的 div：
```tsx
        </div>
```

- [ ] **Step 5: Commit**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git add frontend/src/pages/ReviewPage.tsx
git commit -m "feat: add tabbed interface with formatting panel"
```

---

## Task 3: Test and verify the formatting module

**Files:**
- Test: Manual testing in browser

- [ ] **Step 1: Start frontend development server**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai/frontend
npm run dev
```

Expected: Frontend starts on http://localhost:5174/

- [ ] **Step 2: Navigate to a project with content**

1. Open http://localhost:5174/
2. Click on a project that has content
3. Navigate to the review page (or click "下一步：AI 审稿" from writing page)

- [ ] **Step 3: Verify tab switching**

1. Verify three tabs are visible: "评分", "文章预览", "排版"
2. Click "评分" tab - verify scoring panel is shown
3. Click "文章预览" tab - verify article preview is shown
4. Click "排版" tab - verify formatting panel is shown

- [ ] **Step 4: Verify formatting tab functionality**

1. In "排版" tab, verify "复制文章内容到剪贴板" button is present
2. Click the copy button - verify "已复制" state appears
3. Verify doocs/md iframe loads and displays correctly
4. Verify iframe has sufficient height (80vh)

- [ ] **Step 5: Commit test verification**

```bash
cd /Users/wyf-mac/Documents/code/claudecode/article-ai
git status
# Verify all changes are committed
```

---

## Summary

All tasks completed:
1. Added tab state management and copy handler
2. Added tabbed UI with three tabs (scoring/preview/formatting)
3. Verified functionality works correctly

The formatting module is now complete - users can:
- Switch between scoring, preview, and formatting views
- Copy article content to clipboard
- Use doocs/md editor for WeChat formatting
