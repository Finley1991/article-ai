import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, TrendingUp, Sparkles, Check, Loader2 } from 'lucide-react';
import { getProject, updateProject } from '../services/api';
import { getRSSSources, aggregateTrends, generateTopics, selectTopic } from '../services/api';
import type { Project, RSSSource, HotTrend, TopicCandidate, ProjectStatus } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

const styleOptions = [
  { value: 'deep_analysis', label: '深度分析' },
  { value: 'light_entertainment', label: '轻松娱乐' },
  { value: 'tutorial', label: '干货教程' },
  { value: 'news', label: '新闻资讯' },
  { value: 'story', label: '故事化' },
];

export default function TopicSelector() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [sources, setSources] = useState<RSSSource[]>([]);
  const [trends, setTrends] = useState<HotTrend[]>([]);
  const [topics, setTopics] = useState<TopicCandidate[]>([]);
  const [userInput, setUserInput] = useState('');
  const [selectedStyle, setSelectedStyle] = useState<string>('');
  const [loadingTrends, setLoadingTrends] = useState(false);
  const [generatingTopics, setGeneratingTopics] = useState(false);
  const [selectingTopic, setSelectingTopic] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadData(id);
    }
  }, [id]);

  const loadData = async (projectId: string) => {
    try {
      const [projectData, sourcesData] = await Promise.all([
        getProject(projectId),
        getRSSSources(),
      ]);
      setProject(projectData);
      setSources(sourcesData);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadTrends = async () => {
    setLoadingTrends(true);
    try {
      const data = await aggregateTrends({ limit: 20 });
      setTrends(data);
    } catch (error) {
      console.error('Failed to load trends:', error);
      alert('加载热点失败');
    } finally {
      setLoadingTrends(false);
    }
  };

  const handleGenerateTopics = async () => {
    if (!project) return;

    setGeneratingTopics(true);
    try {
      const data = await generateTopics({
        project_id: project.id,
        user_input: userInput,
        trends: trends.length > 0 ? trends : undefined,
        num_topics: 10,
        style: selectedStyle || undefined,
      });
      setTopics(data);
    } catch (error) {
      console.error('Failed to generate topics:', error);
      alert('生成选题失败');
    } finally {
      setGeneratingTopics(false);
    }
  };

  const handleSelectTopic = async (topic: TopicCandidate) => {
    if (!project) return;

    setSelectingTopic(topic.id);
    try {
      const result = await selectTopic({
        project_id: project.id,
        topic,
      });
      setProject(result.project);
      alert('选题已确认！');
      navigate(`/projects/${project.id}`);
    } catch (error) {
      console.error('Failed to select topic:', error);
      alert('确认选题失败');
    } finally {
      setSelectingTopic(null);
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
            <h1 className="text-2xl font-bold">{project.title}</h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              选题阶段
            </span>
          </div>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left Column: Input and Trends */}
        <div className="space-y-6">
          {/* User Input */}
          <div className="card p-6">
            <h2 className="text-lg font-semibold mb-4">输入你的方向</h2>
            <textarea
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              placeholder="输入2-3个你感兴趣的关键词或方向..."
              className="input h-32 resize-none"
            />
            <div className="mt-4">
              <label className="block text-sm font-medium mb-2">文章风格（可选）</label>
              <select
                value={selectedStyle}
                onChange={(e) => setSelectedStyle(e.target.value)}
                className="input"
              >
                <option value="">不指定</option>
                {styleOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Hot Trends */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold flex items-center gap-2">
                <TrendingUp size={20} />
                热点趋势
              </h2>
              <button
                onClick={handleLoadTrends}
                disabled={loadingTrends}
                className="btn btn-secondary text-sm"
              >
                {loadingTrends ? '加载中...' : '刷新热点'}
              </button>
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {trends.length === 0 ? (
                <p className="text-gray-500 text-sm">点击"刷新热点"加载最新趋势</p>
              ) : (
                trends.map((trend) => (
                  <div
                    key={trend.id}
                    className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                  >
                    <div className="font-medium text-sm">{trend.title}</div>
                    {trend.description && (
                      <div className="text-xs text-gray-500 mt-1 line-clamp-2">
                        {trend.description}
                      </div>
                    )}
                    <div className="text-xs text-gray-400 mt-1">
                      {trend.source}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Generated Topics */}
        <div className="space-y-6">
          {/* Generate Button */}
          <div className="card p-6">
            <button
              onClick={handleGenerateTopics}
              disabled={generatingTopics}
              className="btn btn-primary w-full flex items-center justify-center gap-2"
            >
              {generatingTopics ? (
                <>
                  <Loader2 size={20} className="animate-spin" />
                  AI 生成中...
                </>
              ) : (
                <>
                  <Sparkles size={20} />
                  生成选题
                </>
              )}
            </button>
          </div>

          {/* Topic List */}
          <div className="space-y-4">
            {topics.length === 0 ? (
              <div className="card p-12 text-center">
                <Sparkles size={48} className="mx-auto text-gray-300 dark:text-gray-600 mb-4" />
                <p className="text-gray-500">
                  输入方向并点击"生成选题"，AI 将为你推荐 10 个选题
                </p>
              </div>
            ) : (
              topics.map((topic) => (
                <div key={topic.id} className="card p-6">
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <h3 className="font-semibold text-lg">{topic.title}</h3>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-sm px-2 py-0.5 bg-primary-100 text-primary-700 dark:bg-primary-900 dark:text-primary-300 rounded-full">
                          {topic.appeal_score} 分
                        </span>
                        {topic.tags.map((tag) => (
                          <span
                            key={tag}
                            className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300 rounded-full"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                  <p className="text-gray-600 dark:text-gray-300 text-sm mb-2">
                    {topic.description}
                  </p>
                  <p className="text-gray-500 dark:text-gray-400 text-sm mb-3">
                    <span className="font-medium">角度：</span>{topic.angle}
                  </p>
                  <p className="text-gray-500 dark:text-gray-400 text-sm mb-4">
                    <span className="font-medium">理由：</span>{topic.reason}
                  </p>
                  <button
                    onClick={() => handleSelectTopic(topic)}
                    disabled={selectingTopic === topic.id}
                    className="btn btn-primary w-full flex items-center justify-center gap-2"
                  >
                    {selectingTopic === topic.id ? (
                      <>
                        <Loader2 size={18} className="animate-spin" />
                        确认中...
                      </>
                    ) : (
                      <>
                        <Check size={18} />
                        选择这个选题
                      </>
                    )}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
