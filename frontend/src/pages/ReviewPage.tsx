import { useState, useEffect } from 'react';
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

// Dimension display names
const DIMENSION_NAMES: Record<string, string> = {
  title: '标题吸引力',
  structure: '文章结构',
  logic: '逻辑连贯性',
  readability: '可读性',
  innovation: '创新性',
  informativeness: '信息量',
  timeliness: '时效性',
  practicality: '实用性',
  appeal: '吸引力',
  resonance: '共鸣度',
  title_ctr: '标题点击率预估',
};

// Star display component
function StarRating({ score }: { score: number }) {
  return (
    <div className="flex gap-0.5">
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          size={16}
          className={star <= score ? 'text-yellow-400 fill-yellow-400' : 'text-gray-300'}
        />
      ))}
    </div>
  );
}

type ReviewTab = 'scoring' | 'preview' | 'images' | 'formatting';

export default function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [scoring, setScoring] = useState(false);
  const [polishing, setPolishing] = useState(false);
  const [versions, setVersions] = useState<ContentVersion[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<string>('');
  const [switchingVersion, setSwitchingVersion] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [activeTab, setActiveTab] = useState<ReviewTab>('scoring');
  const [copied, setCopied] = useState(false);
  const [images, setImages] = useState<ImageItem[]>([]);
  const [selectedImageId, setSelectedImageId] = useState<string | null>(null);
  const [generatingImage, setGeneratingImage] = useState<string | null>(null);
  const [imagePromptEdits, setImagePromptEdits] = useState<Record<string, string>>({});

  useEffect(() => {
    if (id) {
      loadData(id);
    }
  }, [id]);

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

  const handleScore = async () => {
    if (!project) return;

    setScoring(true);
    try {
      const result = await scoreArticle({ project_id: project.id });
      setProject(prev => prev ? { ...prev, review: result.review } : null);
    } catch (error) {
      console.error('Failed to score article:', error);
      alert('评分失败');
    } finally {
      setScoring(false);
    }
  };

  const handlePolish = async () => {
    if (!project) return;

    setPolishing(true);
    try {
      const result = await polishArticle({ project_id: project.id });
      setProject(result.project);
      setVersions(result.project.content_versions);
      setSelectedVersionId(result.project.current_version_id || '');
      alert('润色完成！');
    } catch (error) {
      console.error('Failed to polish article:', error);
      alert('润色失败');
    } finally {
      setPolishing(false);
    }
  };

  const handleSwitchVersion = async (versionId: string) => {
    if (!project || switchingVersion) return;

    setSwitchingVersion(true);
    try {
      const result = await switchVersion(project.id, { version_id: versionId });
      setProject(result.project);
      setSelectedVersionId(versionId);
    } catch (error) {
      console.error('Failed to switch version:', error);
      alert('切换版本失败');
    } finally {
      setSwitchingVersion(false);
    }
  };

  const handleComplete = async () => {
    if (!project) return;

    setCompleting(true);
    try {
      const result = await completeReview({ project_id: project.id });
      navigate(`/projects/${result.project.id}`);
    } catch (error) {
      console.error('Failed to complete review:', error);
      alert('完成审稿失败');
    } finally {
      setCompleting(false);
    }
  };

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

  const review = project.review;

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
            <h1 className="text-2xl font-bold">{project.title || project.topic.title}</h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              审稿阶段
            </span>
          </div>
        </div>
        <button
          onClick={handleComplete}
          disabled={completing}
          className="btn btn-primary flex items-center gap-2"
        >
          {completing ? (
            <>
              <Loader2 size={20} className="animate-spin" />
              处理中...
            </>
          ) : (
            <>
              <Check size={20} />
              完成审稿
            </>
          )}
        </button>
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

      <div className="grid gap-8 lg:grid-cols-3">
        {activeTab === 'scoring' && (
          <div className="space-y-6">
            {/* Overall Score */}
            {review && (
              <div className="card p-6">
                <h2 className="text-lg font-semibold mb-4">总体评分</h2>
                <div className="text-center">
                  <div className="text-5xl font-bold text-primary-600 mb-2">
                    {review.overall_score}
                  </div>
                  <StarRating score={review.overall_score} />
                  {review.reviewed_at && (
                    <p className="text-sm text-gray-500 mt-2">
                      {new Date(review.reviewed_at).toLocaleString('zh-CN')}
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Dimension Scores */}
            {review && (
              <div className="card p-6">
                <h2 className="text-lg font-semibold mb-4">各维度评分</h2>
                <div className="space-y-3">
                  {review.dimension_scores.map((ds) => (
                    <div key={ds.dimension} className="space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium">
                          {DIMENSION_NAMES[ds.dimension] || ds.dimension}
                        </span>
                        <StarRating score={ds.score} />
                      </div>
                      {ds.comment && (
                        <p className="text-xs text-gray-500">{ds.comment}</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Suggestions */}
            {review && review.suggestions.length > 0 && (
              <div className="card p-6">
                <h2 className="text-lg font-semibold mb-4">改进建议</h2>
                <ul className="space-y-2">
                  {review.suggestions.map((suggestion, index) => (
                    <li key={index} className="text-sm text-gray-600 dark:text-gray-300 flex gap-2">
                      <span className="text-primary-500">•</span>
                      {suggestion}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Action Buttons */}
            <div className="card p-6 space-y-4">
              <button
                onClick={handleScore}
                disabled={scoring}
                className="btn btn-primary w-full flex items-center justify-center gap-2"
              >
                {scoring ? (
                  <>
                    <Loader2 size={20} className="animate-spin" />
                    评分中...
                  </>
                ) : (
                  <>
                    <Star size={20} />
                    AI 评分
                  </>
                )}
              </button>

              <button
                onClick={handlePolish}
                disabled={polishing || !project.content}
                className="btn btn-secondary w-full flex items-center justify-center gap-2"
              >
                {polishing ? (
                  <>
                    <Loader2 size={20} className="animate-spin" />
                    润色中...
                  </>
                ) : (
                  <>
                    <Sparkles size={20} />
                    AI 润色
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {/* Right Column: Content Preview */}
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
                            onClick={() => setSelectedImageId(img.id)}
                            className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                              selectedImageId === img.id
                                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                                : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700'
                            }`}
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
        </div>
      </div>
    </div>
  );
}
