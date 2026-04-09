import { useState, useEffect } from 'react';
import { Plus, Save, Trash2, RotateCcw, AlertCircle, Sparkles } from 'lucide-react';
import {
  getPrompts,
  createPrompt,
  updatePrompt,
  deletePrompt,
  resetPrompt,
  type PromptTemplate,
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
      const update: {
        name?: string;
        description?: string;
        category?: string;
        content?: string;
      } = {};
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
    const newTemplate = {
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
