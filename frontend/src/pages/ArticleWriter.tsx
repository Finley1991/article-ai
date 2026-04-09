import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, FileText, Sparkles, Loader2, Check, Copy, Wand2, Image as ImageIcon, Star } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { getProject, updateProject, generateOutline, optimizeTitle, getImages } from '../services/api';
import type { Project, ProjectUpdate, ResearchItem, ImageItem } from '../types';
import ResearchPanel from '../components/ResearchPanel';
import ImagePanel from '../components/ImagePanel';

const styleOptions = [
  { value: 'deep_analysis', label: '深度分析' },
  { value: 'light_entertainment', label: '轻松娱乐' },
  { value: 'tutorial', label: '干货教程' },
  { value: 'news', label: '新闻资讯' },
  { value: 'story', label: '故事化' },
];

type WritingStep = 'outline' | 'article' | 'title' | 'review';

export default function ArticleWriter() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState<WritingStep>('outline');
  const [selectedStyle, setSelectedStyle] = useState<string>('');
  const [generatingOutline, setGeneratingOutline] = useState(false);
  const [generatingArticle, setGeneratingArticle] = useState(false);
  const [optimizingTitle, setOptimizingTitle] = useState(false);
  const [titleOptions, setTitleOptions] = useState<string[]>([]);
  const [selectedTitle, setSelectedTitle] = useState<string>('');
  const [savingTitle, setSavingTitle] = useState(false);
  const [copied, setCopied] = useState(false);
  const [streamingContent, setStreamingContent] = useState<string>('');

  // Image panel state
  const [showImagePanel, setShowImagePanel] = useState(false);
  const [projectImages, setProjectImages] = useState<ImageItem[]>([]);

  useEffect(() => {
    if (id) {
      loadData(id);
    }
  }, [id]);

  const loadData = async (projectId: string) => {
    try {
      const data = await getProject(projectId);
      setProject(data);
      if (data.outline) {
        setCurrentStep(data.content ? 'title' : 'article');
      }
      if (data.title) {
        setSelectedTitle(data.title);
      }
      // Load project images
      try {
        const imagesResp = await getImages(projectId);
        setProjectImages(imagesResp.images);
      } catch (e) {
        // Ignore if images can't be loaded
      }
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleInsertImage = (imageUrl: string) => {
    if (!project) return;
    const markdown = `![图片](${imageUrl})\n\n`;
    // Update the project content with inserted image
    const newContent = (project.content || '') + markdown;
    const updatedProject = { ...project, content: newContent };
    setProject(updatedProject);
    // Also save to backend
    updateProject(project.id, { content: newContent });
  };

  const handleGenerateOutline = async () => {
    if (!project) return;

    setGeneratingOutline(true);
    try {
      const result = await generateOutline({
        project_id: project.id,
        topic: project.topic.title,
        style: selectedStyle || undefined,
      });
      setProject(result.project);
      setCurrentStep('article');
    } catch (error) {
      console.error('Failed to generate outline:', error);
      alert('生成大纲失败');
    } finally {
      setGeneratingOutline(false);
    }
  };

  const handleGenerateArticle = async () => {
    if (!project) return;

    setGeneratingArticle(true);
    setStreamingContent('');

    try {
      const response = await fetch('/api/writing/article/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          project_id: project.id,
          outline: project.outline,
          style: selectedStyle || undefined,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('No reader available');
      }

      const decoder = new TextDecoder();
      let done = false;
      let finalContent = '';

      while (!done) {
        const { value, done: doneReading } = await reader.read();
        done = doneReading;

        if (value) {
          const chunk = decoder.decode(value);
          const lines = chunk.split('\n\n');

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));

                if (data.error) {
                  throw new Error(data.error);
                }

                if (data.content) {
                  finalContent += data.content;
                  setStreamingContent(finalContent);
                }

                if (data.done && data.full_content) {
                  finalContent = data.full_content;
                  setStreamingContent(finalContent);
                }

                if (data.done) {
                  // Reload project to get the saved content
                  const updatedProject = await getProject(project.id);
                  setProject(updatedProject);
                  setCurrentStep('title');
                }
              } catch (e) {
                // Ignore parse errors for incomplete JSON
              }
            }
          }
        }
      }
    } catch (error) {
      console.error('Failed to generate article:', error);
      alert('生成文章失败');
    } finally {
      setGeneratingArticle(false);
      setStreamingContent('');
    }
  };

  const handleOptimizeTitle = async () => {
    if (!project) return;

    setOptimizingTitle(true);
    try {
      const result = await optimizeTitle({
        project_id: project.id,
        current_title: project.topic.title,
        content: project.content,
        num_options: 5,
      });
      setTitleOptions(result.titles);
    } catch (error) {
      console.error('Failed to optimize title:', error);
      alert('优化标题失败');
    } finally {
      setOptimizingTitle(false);
    }
  };

  const handleSelectTitle = async (title: string) => {
    if (!project) return;

    setSavingTitle(true);
    try {
      const update: ProjectUpdate = { title };
      const updated = await updateProject(project.id, update);
      setProject(updated);
      setSelectedTitle(title);
      alert('标题已更新！');
    } catch (error) {
      console.error('Failed to update title:', error);
      alert('更新标题失败');
    } finally {
      setSavingTitle(false);
    }
  };

  const handleCopyContent = async () => {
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

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">项目不存在</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate(`/projects/${project.id}`)}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="text-2xl font-bold">{selectedTitle || project.title}</h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              写稿阶段
            </span>
          </div>
        </div>
      </div>

      {/* Progress Steps */}
      <div className="card p-6 mb-8">
        <div className="flex items-center justify-between">
          {[
            { id: 'outline', label: '生成大纲', icon: FileText },
            { id: 'article', label: '撰写文章', icon: Sparkles },
            { id: 'title', label: '优化标题', icon: Wand2 },
            { id: 'review', label: 'AI 审稿', icon: Star },
          ].map((step, index, arr) => {
            const Icon = step.icon;
            const isComplete = index < arr.findIndex(s => s.id === currentStep);
            const isActive = step.id === currentStep;
            return (
              <div key={step.id} className="flex items-center">
                <div className="flex flex-col items-center">
                  <div
                    className={`w-12 h-12 rounded-full flex items-center justify-center ${
                      isComplete
                        ? 'bg-green-500 text-white'
                        : isActive
                        ? 'bg-primary-500 text-white'
                        : 'bg-gray-200 dark:bg-gray-700 text-gray-400'
                    }`}
                  >
                    {isComplete ? <Check size={20} /> : <Icon size={20} />}
                  </div>
                  <span className={`mt-2 text-sm ${isActive ? 'font-medium text-primary-600' : 'text-gray-500'}`}>
                    {step.label}
                  </span>
                </div>
                {index < arr.length - 1 && (
                  <div className={`flex-1 h-1 mx-4 ${isComplete ? 'bg-green-500' : 'bg-gray-200 dark:bg-gray-700'}`} />
                )}
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-3">
        {/* Left Column: Controls */}
        <div className="space-y-6">
          {/* Style Selection */}
          {(currentStep === 'outline' || currentStep === 'article') && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">文章风格</h2>
              <select
                value={selectedStyle}
                onChange={(e) => setSelectedStyle(e.target.value)}
                className="input"
              >
                <option value="">不指定（默认风格）</option>
                {styleOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Action Buttons */}
          <div className="card p-6 space-y-4">
            {currentStep === 'outline' && (
              <button
                onClick={handleGenerateOutline}
                disabled={generatingOutline}
                className="btn btn-primary w-full flex items-center justify-center gap-2"
              >
                {generatingOutline ? (
                  <>
                    <Loader2 size={20} className="animate-spin" />
                    生成大纲中...
                  </>
                ) : (
                  <>
                    <FileText size={20} />
                    生成大纲
                  </>
                )}
              </button>
            )}

            {currentStep === 'article' && (
              <button
                onClick={handleGenerateArticle}
                disabled={generatingArticle}
                className="btn btn-primary w-full flex items-center justify-center gap-2"
              >
                {generatingArticle ? (
                  <>
                    <Loader2 size={20} className="animate-spin" />
                    撰写文章中...
                  </>
                ) : (
                  <>
                    <Sparkles size={20} />
                    撰写文章
                  </>
                )}
              </button>
            )}

            {currentStep === 'title' && (
              <>
                <button
                  onClick={handleOptimizeTitle}
                  disabled={optimizingTitle}
                  className="btn btn-primary w-full flex items-center justify-center gap-2"
                >
                  {optimizingTitle ? (
                    <>
                      <Loader2 size={20} className="animate-spin" />
                      优化标题中...
                    </>
                  ) : (
                    <>
                      <Wand2 size={20} />
                      优化标题
                    </>
                  )}
                </button>
                {project.content && (
                  <button
                    onClick={handleCopyContent}
                    className="btn btn-secondary w-full flex items-center justify-center gap-2"
                  >
                    {copied ? (
                      <>
                        <Check size={18} />
                        已复制
                      </>
                    ) : (
                      <>
                        <Copy size={18} />
                        复制文章
                      </>
                    )}
                  </button>
                )}
                {project.content && (
                  <button
                    onClick={() => navigate(`/projects/${project.id}/review`)}
                    className="btn btn-primary w-full flex items-center justify-center gap-2"
                  >
                    <Star size={20} />
                    下一步：AI 审稿
                  </button>
                )}
              </>
            )}
          </div>

          {/* Topic Info */}
          <div className="card p-6">
            <h2 className="text-lg font-semibold mb-4">选题信息</h2>
            <div className="space-y-3">
              <div>
                <span className="text-sm text-gray-500">标题</span>
                <p className="font-medium">{project.topic.title}</p>
              </div>
              {project.topic.description && (
                <div>
                  <span className="text-sm text-gray-500">描述</span>
                  <p className="text-sm text-gray-600 dark:text-gray-300">{project.topic.description}</p>
                </div>
              )}
            </div>
          </div>

          {/* Research Panel */}
          <ResearchPanel
            projectId={project.id}
            onResearchUpdate={(research: ResearchItem[]) => {
              setProject(prev => prev ? { ...prev, research } : null);
            }}
          />

          {/* Title Options */}
          {currentStep === 'title' && titleOptions.length > 0 && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">推荐标题</h2>
              <div className="space-y-2">
                {titleOptions.map((title, index) => (
                  <button
                    key={index}
                    onClick={() => handleSelectTitle(title)}
                    disabled={savingTitle}
                    className={`w-full text-left p-3 rounded-lg border transition-colors ${
                      selectedTitle === title
                        ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                    }`}
                  >
                    <p className="font-medium text-sm">{title}</p>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Content Preview */}
        <div className="lg:col-span-2 space-y-6">
          {/* Outline Preview */}
          {(currentStep === 'article' || currentStep === 'title') && project.outline && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <FileText size={20} />
                文章大纲
              </h2>
              <div className="prose dark:prose-invert max-w-none text-sm">
                <ReactMarkdown>{project.outline}</ReactMarkdown>
              </div>
            </div>
          )}

          {/* Article Editor */}
          {(currentStep === 'article' || currentStep === 'title') && (
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold flex items-center gap-2">
                  <Sparkles size={20} />
                  {generatingArticle ? '正在生成...' : '文章编辑'}
                </h2>
                <button
                  onClick={() => setShowImagePanel(true)}
                  className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                  title="插入图片"
                >
                  <ImageIcon size={20} />
                </button>
              </div>
              {streamingContent ? (
                <div className="prose dark:prose-invert max-w-none">
                  <ReactMarkdown>{streamingContent}</ReactMarkdown>
                </div>
              ) : (
                <textarea
                  value={project.content || ''}
                  onChange={(e) => {
                    if (project) {
                      const updated = { ...project, content: e.target.value };
                      setProject(updated);
                    }
                  }}
                  onBlur={() => {
                    if (project) {
                      updateProject(project.id, { content: project.content });
                    }
                  }}
                  className="w-full h-96 input resize-none font-mono text-sm"
                  placeholder="文章内容..."
                />
              )}
              {!streamingContent && project.content && (
                <div className="mt-4 prose dark:prose-invert max-w-none border-t pt-4">
                  <h3 className="text-sm font-medium mb-2">预览</h3>
                  <ReactMarkdown>{project.content}</ReactMarkdown>
                </div>
              )}
              {generatingArticle && (
                <div className="mt-4 flex items-center gap-2 text-sm text-gray-500">
                  <Loader2 size={16} className="animate-spin" />
                  <span>AI 正在创作中...</span>
                </div>
              )}
            </div>
          )}

          {/* Empty State */}
          {currentStep === 'outline' && !project.outline && (
            <div className="card p-12 text-center">
              <FileText size={48} className="mx-auto text-gray-300 dark:text-gray-600 mb-4" />
              <p className="text-gray-500">
                选择文章风格并点击"生成大纲"开始创作
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Image Panel */}
      {project && (
        <ImagePanel
          projectId={project.id}
          isOpen={showImagePanel}
          onClose={() => setShowImagePanel(false)}
          onInsert={handleInsertImage}
          onUpdate={setProjectImages}
        />
      )}
    </div>
  );
}
