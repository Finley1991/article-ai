import { useState, useEffect } from 'react';
import { X, Image as ImageIcon, RefreshCw, Check, Plus, Trash2 } from 'lucide-react';
import { searchImages, generateImage, getImages, selectImages, deleteImage } from '../services/api';
import type { ImageSearchResult, ImageItem, ImageSource } from '../types';

interface ImagePanelProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
  onInsert?: (imageUrl: string) => void;
  onUpdate?: (images: ImageItem[]) => void;
}

type TabType = 'search' | 'generate' | 'selected';

export default function ImagePanel({ projectId, isOpen, onClose, onInsert, onUpdate }: ImagePanelProps) {
  const [activeTab, setActiveTab] = useState<TabType>('search');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchSource, setSearchSource] = useState<ImageSource | 'all'>('all');
  const [searchResults, setSearchResults] = useState<ImageSearchResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [selectedForConfirm, setSelectedForConfirm] = useState<ImageItem[]>([]);
  const [projectImages, setProjectImages] = useState<ImageItem[]>([]);

  // Generation state
  const [prompt, setPrompt] = useState('');
  const [negativePrompt, setNegativePrompt] = useState('');
  const [width, setWidth] = useState(1024);
  const [height, setHeight] = useState(1024);
  const [steps, setSteps] = useState(30);
  const [cfg, setCfg] = useState(7.0);
  const [seed, setSeed] = useState(0);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    if (isOpen && projectId) {
      loadProjectImages();
    }
  }, [isOpen, projectId]);

  const loadProjectImages = async () => {
    try {
      const response = await getImages(projectId);
      setProjectImages(response.images);
    } catch (error) {
      console.error('Failed to load images:', error);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;

    setSearching(true);
    setSearchResults([]);

    try {
      const response = await searchImages({
        project_id: projectId,
        query: searchQuery.trim(),
        source: searchSource === 'all' ? 'tavily' : searchSource,
        num_results: 20,
      });

      let results = response.results;

      // If "all" selected, try other sources too (simplified)
      if (searchSource === 'all') {
        try {
          const unsplashResp = await searchImages({
            project_id: projectId,
            query: searchQuery.trim(),
            source: 'unsplash',
            num_results: 10,
          });
          results = [...results, ...unsplashResp.results];
        } catch (e) {
          // Ignore if Unsplash fails
        }
      }

      setSearchResults(results);
    } catch (error) {
      console.error('Search failed:', error);
      alert('搜索失败，请检查 API 配置');
    } finally {
      setSearching(false);
    }
  };

  const toggleSearchResult = (result: ImageSearchResult) => {
    const exists = selectedForConfirm.find(img => img.url === result.url);
    if (exists) {
      setSelectedForConfirm(prev => prev.filter(img => img.url !== result.url));
    } else {
      setSelectedForConfirm(prev => [...prev, {
        id: result.id,
        url: result.url,
        local_path: undefined,
        source: result.source,
        prompt: undefined,
        selected: false,
      }]);
    }
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) return;

    setGenerating(true);
    try {
      const response = await generateImage({
        project_id: projectId,
        prompt: prompt.trim(),
        negative_prompt: negativePrompt.trim(),
        width,
        height,
        steps,
        cfg,
        seed,
      });

      if (response.image) {
        setSelectedForConfirm(prev => [...prev, response.image!]);
        alert('图片生成成功！');
      }
    } catch (error) {
      console.error('Generation failed:', error);
      alert('生成失败，请检查 ComfyUI 连接');
    } finally {
      setGenerating(false);
    }
  };

  const handleInsertToEditor = (image: ImageItem) => {
    onInsert?.(image.url);
    onClose();
  };

  const handleAddToSelected = async () => {
    if (selectedForConfirm.length === 0) return;

    try {
      const response = await selectImages({
        project_id: projectId,
        images: selectedForConfirm,
        mark_as_selected: true,
      });

      setProjectImages(response.project.images);
      setSelectedForConfirm([]);
      setSearchResults([]);
      setSearchQuery('');
      setPrompt('');
      onUpdate?.(response.project.images);
      alert('图片已添加！');
    } catch (error) {
      console.error('Failed to save images:', error);
      alert('保存失败');
    }
  };

  const handleDeleteImage = async (imageId: string) => {
    if (!confirm('确定删除这张图片？')) return;

    try {
      await deleteImage(projectId, imageId);
      await loadProjectImages();
    } catch (error) {
      console.error('Delete failed:', error);
    }
  };

  const removeFromConfirm = (index: number) => {
    setSelectedForConfirm(prev => prev.filter((_, i) => i !== index));
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white dark:bg-gray-800 rounded-xl w-full max-w-4xl max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b dark:border-gray-700">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <ImageIcon size={20} />
            图片管理
          </h2>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded">
            <X size={20} />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b dark:border-gray-700 px-4">
          {[
            { id: 'search', label: '搜索图片' },
            { id: 'generate', label: '生成图片' },
            { id: 'selected', label: '已选图片' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as TabType)}
              className={`px-4 py-3 border-b-2 transition-colors ${
                activeTab === tab.id
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {tab.label}
              {tab.id === 'selected' && projectImages.length > 0 && (
                <span className="ml-2 text-xs bg-gray-200 dark:bg-gray-600 px-2 py-0.5 rounded-full">
                  {projectImages.length}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {activeTab === 'search' && (
            <div className="space-y-4">
              {/* Search Controls */}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="搜索图片..."
                  className="input flex-1"
                  onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                />
                <select
                  value={searchSource}
                  onChange={(e) => setSearchSource(e.target.value as ImageSource | 'all')}
                  className="input w-32"
                >
                  <option value="all">全部</option>
                  <option value="tavily">Tavily</option>
                  <option value="unsplash">Unsplash</option>
                  <option value="pexels">Pexels</option>
                </select>
                <button
                  onClick={handleSearch}
                  disabled={searching}
                  className="btn btn-primary flex items-center gap-2"
                >
                  {searching ? <RefreshCw size={18} className="animate-spin" /> : <ImageIcon size={18} />}
                  {searching ? '搜索中...' : '搜索'}
                </button>
              </div>

              {/* Results Grid */}
              {searchResults.length > 0 && (
                <div className="grid grid-cols-3 gap-3">
                  {searchResults.map((result) => {
                    const isSelected = selectedForConfirm.some(img => img.url === result.url);
                    return (
                      <div
                        key={result.id}
                        onClick={() => toggleSearchResult(result)}
                        className={`relative cursor-pointer rounded-lg overflow-hidden border-2 transition-all ${
                          isSelected ? 'border-primary-500' : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <img
                          src={result.thumbnail_url || result.url}
                          alt={result.title}
                          className="w-full aspect-square object-cover"
                        />
                        {isSelected && (
                          <div className="absolute inset-0 bg-primary-500/30 flex items-center justify-center">
                            <Check size={32} className="text-white" />
                          </div>
                        )}
                        <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white text-xs p-1 truncate">
                          {result.source}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {activeTab === 'generate' && (
            <div className="max-w-lg mx-auto space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Prompt</label>
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  className="input h-24 resize-none"
                  placeholder="描述你想生成的图片..."
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Negative Prompt</label>
                <textarea
                  value={negativePrompt}
                  onChange={(e) => setNegativePrompt(e.target.value)}
                  className="input h-20 resize-none"
                  placeholder="不想出现的内容..."
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Width</label>
                  <input
                    type="number"
                    value={width}
                    onChange={(e) => setWidth(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Height</label>
                  <input
                    type="number"
                    value={height}
                    onChange={(e) => setHeight(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Steps</label>
                  <input
                    type="number"
                    value={steps}
                    onChange={(e) => setSteps(Number(e.target.value))}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">CFG</label>
                  <input
                    type="number"
                    value={cfg}
                    onChange={(e) => setCfg(Number(e.target.value))}
                    step="0.5"
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Seed (0 = random)</label>
                  <input
                    type="number"
                    value={seed}
                    onChange={(e) => setSeed(Number(e.target.value))}
                    className="input"
                  />
                </div>
              </div>
              <button
                onClick={handleGenerate}
                disabled={generating || !prompt.trim()}
                className="btn btn-primary w-full flex items-center justify-center gap-2"
              >
                {generating ? (
                  <>
                    <RefreshCw size={18} className="animate-spin" />
                    生成中...
                  </>
                ) : (
                  <>
                    <Plus size={18} />
                    生成图片
                  </>
                )}
              </button>
            </div>
          )}

          {activeTab === 'selected' && (
            <div className="space-y-4">
              {projectImages.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <ImageIcon size={48} className="mx-auto mb-4 text-gray-300" />
                  <p>还没有选择图片</p>
                </div>
              ) : (
                <div className="grid grid-cols-3 gap-3">
                  {projectImages.map((image) => (
                    <div key={image.id} className="relative group">
                      <img
                        src={image.url}
                        alt={image.prompt || 'Project image'}
                        className="w-full aspect-square object-cover rounded-lg"
                      />
                      <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
                        {onInsert && (
                          <button
                            onClick={() => handleInsertToEditor(image)}
                            className="p-2 bg-white rounded-full text-black hover:bg-gray-100"
                            title="插入编辑器"
                          >
                            <Plus size={16} />
                          </button>
                        )}
                        <button
                          onClick={() => handleDeleteImage(image.id)}
                          className="p-2 bg-red-500 rounded-full text-white hover:bg-red-600"
                          title="删除"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                      <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white text-xs p-1 truncate">
                        {image.source}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer - Pending Selection */}
        {selectedForConfirm.length > 0 && (
          <div className="border-t dark:border-gray-700 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-medium">待确认 ({selectedForConfirm.length})</h3>
              <button
                onClick={() => setSelectedForConfirm([])}
                className="text-sm text-gray-500 hover:text-gray-700"
              >
                清空
              </button>
            </div>
            <div className="flex gap-2 overflow-x-auto pb-2">
              {selectedForConfirm.map((image, index) => (
                <div key={index} className="relative flex-shrink-0">
                  <img
                    src={image.url}
                    alt={`Pending ${index}`}
                    className="w-16 h-16 object-cover rounded"
                  />
                  <button
                    onClick={() => removeFromConfirm(index)}
                    className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white rounded-full text-xs"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
            <div className="flex gap-2 mt-3">
              {onInsert && (
                <button
                  onClick={() => {
                    selectedForConfirm.forEach(img => onInsert(img.url));
                    setSelectedForConfirm([]);
                    onClose();
                  }}
                  className="btn btn-secondary flex-1"
                >
                  插入编辑器
                </button>
              )}
              <button
                onClick={handleAddToSelected}
                className="btn btn-primary flex-1"
              >
                添加到精选
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
