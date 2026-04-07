import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Sparkles, Check, Star, Loader2, FileText, Copy } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { getProject, scoreArticle, polishArticle, getVersions, switchVersion, completeReview } from '../services/api';
import type { Project, ContentVersion } from '../types';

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

type ReviewTab = 'scoring' | 'preview' | 'formatting';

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
