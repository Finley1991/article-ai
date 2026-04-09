import { useState, useEffect } from 'react';
import { Search, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { searchResearch, summarizeResearch, confirmResearch, getResearch, getSettings } from '../services/api';
import type { SearchResult, ResearchItem } from '../types';

interface ResearchPanelProps {
  projectId: string;
  onResearchUpdate?: (research: ResearchItem[]) => void;
}

export default function ResearchPanel({ projectId, onResearchUpdate }: ResearchPanelProps) {
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [selectedResults, setSelectedResults] = useState<string[]>([]);
  const [pendingResearch, setPendingResearch] = useState<ResearchItem[]>([]);
  const [confirmedResearch, setConfirmedResearch] = useState<ResearchItem[]>([]);
  const [searching, setSearching] = useState(false);
  const [summarizing, setSummarizing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [tavilyConfigured, setTavilyConfigured] = useState(true);

  useEffect(() => {
    loadConfirmedResearch();
    checkTavilyConfig();
  }, [projectId]);

  const checkTavilyConfig = async () => {
    try {
      const settings = await getSettings();
      setTavilyConfigured(!!settings.tavily?.api_key);
    } catch {
      setTavilyConfigured(false);
    }
  };

  const loadConfirmedResearch = async () => {
    try {
      const response = await getResearch(projectId);
      setConfirmedResearch(response.research.filter(r => r.confirmed));
    } catch (error) {
      console.error('Failed to load research:', error);
    }
  };

  const handleSearch = async () => {
    if (!query.trim()) return;

    setSearching(true);
    setSearchResults([]);
    setSelectedResults([]);

    try {
      const response = await searchResearch({
        project_id: projectId,
        query: query.trim(),
        num_results: 15,
      });
      setSearchResults(response.results);
    } catch (error) {
      console.error('Failed to search:', error);
      alert('搜索失败，请检查网络连接或 Tavily API Key');
    } finally {
      setSearching(false);
    }
  };

  const toggleResult = (id: string) => {
    setSelectedResults(prev =>
      prev.includes(id)
        ? prev.filter(i => i !== id)
        : [...prev, id]
    );
  };

  const handleSummarize = async () => {
    const selected = searchResults.filter(r => selectedResults.includes(r.id));
    console.log('DEBUG: Selected results for summarize:', selected);
    console.log('DEBUG: First result snippet:', selected[0]?.snippet);
    console.log('DEBUG: First result full:', JSON.stringify(selected[0], null, 2));
    if (selected.length === 0) {
      alert('请先选择搜索结果');
      return;
    }

    setSummarizing(true);
    try {
      const response = await summarizeResearch({
        project_id: projectId,
        search_results: selected,
      });
      console.log('DEBUG: Summarize response:', response);
      console.log('DEBUG: Research items:', response.research_items);
      setPendingResearch(response.research_items);
    } catch (error) {
      console.error('Failed to summarize:', error);
      alert('生成摘要失败');
    } finally {
      setSummarizing(false);
    }
  };

  const updatePendingSummary = (index: number, summary: string) => {
    setPendingResearch(prev =>
      prev.map((item, i) =>
        i === index ? { ...item, summary } : item
      )
    );
  };

  const removePendingItem = (index: number) => {
    setPendingResearch(prev => prev.filter((_, i) => i !== index));
  };

  const handleConfirm = async () => {
    if (pendingResearch.length === 0) return;

    setConfirming(true);
    try {
      const response = await confirmResearch({
        project_id: projectId,
        research_items: pendingResearch,
      });
      setConfirmedResearch(response.project.research.filter(r => r.confirmed));
      setPendingResearch([]);
      setSearchResults([]);
      setSelectedResults([]);
      setQuery('');
      onResearchUpdate?.(response.project.research);
      alert('资料已添加！');
    } catch (error) {
      console.error('Failed to confirm:', error);
      alert('确认失败');
    } finally {
      setConfirming(false);
    }
  };

  if (!tavilyConfigured) {
    return (
      <div className="card p-6">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Search size={20} />
          资料调研
        </h2>
        <div className="text-center py-8">
          <p className="text-gray-500 mb-4">
            请先在设置页面配置 Tavily API Key
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="card p-6">
      <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Search size={20} />
        资料调研
      </h2>

      {/* Search */}
      <div className="flex gap-2 mb-4">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="搜索关键词..."
          className="input flex-1"
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
        />
        <button
          onClick={handleSearch}
          disabled={searching}
          className="btn btn-primary flex items-center gap-2"
        >
          {searching ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Search size={18} />
          )}
          {searching ? '搜索中...' : '搜索'}
        </button>
      </div>

      {/* Search Results */}
      {searchResults.length > 0 && (
        <div className="mb-4">
          <h3 className="font-medium mb-2">搜索结果 ({searchResults.length})</h3>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {searchResults.map((result) => (
              <div
                key={result.id}
                className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                  selectedResults.includes(result.id)
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                }`}
                onClick={() => toggleResult(result.id)}
              >
                <div className="flex items-start gap-2">
                  <div className="mt-0.5">
                    {selectedResults.includes(result.id) ? (
                      <CheckCircle2 size={16} className="text-primary-500" />
                    ) : (
                      <div className="w-4 h-4 border-2 border-gray-300 rounded" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm truncate">{result.title}</p>
                    <p className="text-xs text-gray-500 mt-1">
                      来源: {result.source}
                      {result.score && ` | 分数: ${Math.round(result.score * 100)}%`}
                    </p>
                    <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
                      {result.snippet}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <button
            onClick={handleSummarize}
            disabled={summarizing || selectedResults.length === 0}
            className="btn btn-primary w-full mt-4 flex items-center justify-center gap-2"
          >
            {summarizing ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                生成摘要中...
              </>
            ) : (
              <>
                生成摘要 ({selectedResults.length})
              </>
            )}
          </button>
        </div>
      )}

      {/* Pending Research */}
      {pendingResearch.length > 0 && (
        <div className="mb-4">
          <h3 className="font-medium mb-2">待确认的资料</h3>
          <div className="space-y-3">
            {pendingResearch.map((item, index) => (
              <div key={item.id} className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                <div className="flex items-start justify-between mb-2">
                  <p className="font-medium text-sm flex-1">{item.title}</p>
                  <button
                    onClick={() => removePendingItem(index)}
                    className="text-gray-400 hover:text-red-500"
                  >
                    <XCircle size={16} />
                  </button>
                </div>
                <textarea
                  value={item.summary}
                  onChange={(e) => updatePendingSummary(index, e.target.value)}
                  className="input text-sm h-24 resize-none"
                  placeholder="摘要..."
                />
              </div>
            ))}
          </div>
          <button
            onClick={handleConfirm}
            disabled={confirming}
            className="btn btn-primary w-full mt-4 flex items-center justify-center gap-2"
          >
            {confirming ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                确认中...
              </>
            ) : (
              <>
                <CheckCircle2 size={18} />
                确认添加到项目
              </>
            )}
          </button>
        </div>
      )}

      {/* Confirmed Research */}
      {confirmedResearch.length > 0 && (
        <div>
          <h3 className="font-medium mb-2">已确认的资料</h3>
          <div className="space-y-2">
            {confirmedResearch.map((item) => (
              <div key={item.id} className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg flex items-start gap-2">
                <CheckCircle2 size={16} className="text-green-500 mt-0.5 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm truncate">{item.title}</p>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
                    {item.summary}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {searchResults.length === 0 && pendingResearch.length === 0 && confirmedResearch.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <Search size={48} className="mx-auto mb-4 text-gray-300 dark:text-gray-600" />
          <p>输入关键词开始搜索资料</p>
        </div>
      )}
    </div>
  );
}
