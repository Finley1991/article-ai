import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Circle, Loader2, Edit, Save } from 'lucide-react';
import { startLazyWrite, getLazyWriteStatus, getPrompts, createPrompt } from '../services/api';
import type { LazyWriteStatus, LazyWriteStatusResponse, PromptTemplate } from '../types';

const STEPS: { status: LazyWriteStatus; label: string }[] = [
  { status: 'creating_project', label: '创建项目' },
  { status: 'searching', label: '搜索资料（Tavily 图文搜索）' },
  { status: 'generating_article', label: '生成文章（LLM）' },
  { status: 'generating_images', label: '生成图片（ComfyUI）' },
  { status: 'inserting_images', label: '插入图片到文章' },
  { status: 'completed', label: '完成' },
];

export default function LazyWriter() {
  const navigate = useNavigate();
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

  useEffect(() => {
    loadTemplates();
  }, []);

  const loadTemplates = async () => {
    try {
      const allTemplates = await getPrompts();
      const filtered = allTemplates.filter(t =>
        t.category === 'article' || t.category === 'lazy_writer'
      );
      setTemplates(filtered);
    } catch (error) {
      console.error('Failed to load templates:', error);
    }
  };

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

  useEffect(() => {
    if (!taskId || !isGenerating) return;

    const pollStatus = async () => {
      try {
        const status = await getLazyWriteStatus(taskId);
        setCurrentStatus(status);

        if (status.status === 'completed' && status.project_id) {
          setIsGenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
          }
          setTimeout(() => {
            navigate(`/projects/${status.project_id}`);
          }, 1000);
        } else if (status.status === 'failed') {
          setIsGenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
          }
        }
      } catch (error) {
        console.error('Failed to poll status:', error);
      }
    };

    pollIntervalRef.current = setInterval(pollStatus, 1000);

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, [taskId, isGenerating, navigate]);

  const getStepStatus = (stepStatus: LazyWriteStatus) => {
    if (!currentStatus) return 'pending';

    const currentStepIndex = STEPS.findIndex(s => s.status === currentStatus.status);
    const stepIndex = STEPS.findIndex(s => s.status === stepStatus);

    if (stepIndex < currentStepIndex) return 'completed';
    if (stepIndex === currentStepIndex) return 'current';
    return 'pending';
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <h1 className="text-xl font-bold">懒人一键写文</h1>
        </div>
      </header>

      <div className="max-w-2xl mx-auto px-6 py-8">
        {!isGenerating && !currentStatus?.project_id ? (
          /* Input Form */
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-8">
            <div className="space-y-6">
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
                          ? (templates.find(t => t.id === 'default_lazy_writer') || templates[0])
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

              <div className="text-center">
                <button
                  onClick={startGeneration}
                  disabled={!topic.trim()}
                  className="px-8 py-3 bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium rounded-lg transition-colors"
                >
                  一键生成文章
                </button>
              </div>
            </div>
          </div>
        ) : (
          /* Progress Display */
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-8">
            {/* Progress Bar */}
            <div className="mb-8">
              <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-2">
                <span>进度</span>
                <span>{currentStatus?.progress || 0}%</span>
              </div>
              <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-3">
                <div
                  className="bg-primary-600 h-3 rounded-full transition-all duration-300"
                  style={{ width: `${currentStatus?.progress || 0}%` }}
                />
              </div>
            </div>

            {/* Steps */}
            <div className="space-y-4">
              {STEPS.slice(0, -1).map((step) => {
                const status = getStepStatus(step.status);
                return (
                  <div key={step.status} className="flex items-center gap-4">
                    {status === 'completed' ? (
                      <CheckCircle2 size={24} className="text-green-500 flex-shrink-0" />
                    ) : status === 'current' ? (
                      <Loader2 size={24} className="text-primary-500 animate-spin flex-shrink-0" />
                    ) : (
                      <Circle size={24} className="text-gray-300 dark:text-gray-600 flex-shrink-0" />
                    )}
                    <span className={`font-medium ${
                      status === 'current'
                        ? 'text-primary-600 dark:text-primary-400'
                        : status === 'completed'
                          ? 'text-gray-900 dark:text-gray-100'
                          : 'text-gray-400 dark:text-gray-500'
                    }`}>
                      {step.label}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Status Message */}
            <div className="mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
              <p className={`text-center ${
                currentStatus?.status === 'failed'
                  ? 'text-red-600 dark:text-red-400'
                  : 'text-gray-600 dark:text-gray-400'
              }`}>
                {currentStatus?.message || '正在准备...'}
              </p>
              {currentStatus?.status === 'completed' && (
                <p className="text-center text-green-600 dark:text-green-400 mt-2 font-medium">
                  即将跳转到编辑页面...
                </p>
              )}
            </div>
          </div>
        )}
      </div>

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
                  // 仅使用，不保存，保持模态框打开状态
                  setShowPromptEditor(true);
                }}
                className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
              >
                仅本次使用
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
