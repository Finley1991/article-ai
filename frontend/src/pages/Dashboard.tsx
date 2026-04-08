import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Plus, FileText, Calendar, Trash2, Search, Filter, ArrowUpDown, X } from 'lucide-react';
import { listProjects, createProject, deleteProject, batchDeleteProjects } from '../services/api';
import type { Project, ProjectStatus, ProjectListQuery, BatchDeleteRequest } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

const statusColors: Record<string, string> = {
  topic_selection: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
  writing: 'bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300',
  reviewing: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300',
  formatting: 'bg-pink-100 text-pink-700 dark:bg-pink-900 dark:text-pink-300',
  completed: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
};

const orderByOptions = [
  { value: 'updated_at', label: '更新时间' },
  { value: 'created_at', label: '创建时间' },
  { value: 'title', label: '标题' },
];

const datePresets = [
  { value: 'today', label: '今天' },
  { value: 'week', label: '本周' },
  { value: 'month', label: '本月' },
  { value: 'all', label: '全部' },
];

export default function Dashboard() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [showNewProject, setShowNewProject] = useState(false);
  const [newProjectTitle, setNewProjectTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [showFilters, setShowFilters] = useState(false);

  // Query state
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<ProjectStatus | ''>('');
  const [orderBy, setOrderBy] = useState<'updated_at' | 'created_at' | 'title'>('updated_at');
  const [orderDir, setOrderDir] = useState<'asc' | 'desc'>('desc');
  const [datePreset, setDatePreset] = useState('all');

  useEffect(() => {
    loadProjects();
  }, [search, statusFilter, orderBy, orderDir, datePreset]);

  const getDateRange = () => {
    const now = new Date();
    switch (datePreset) {
      case 'today':
        const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        return { from: today.toISOString().split('T')[0], to: now.toISOString().split('T')[0] };
      case 'week':
        const weekStart = new Date(now);
        weekStart.setDate(now.getDate() - now.getDay());
        return { from: weekStart.toISOString().split('T')[0], to: now.toISOString().split('T')[0] };
      case 'month':
        const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);
        return { from: monthStart.toISOString().split('T')[0], to: now.toISOString().split('T')[0] };
      default:
        return { from: undefined, to: undefined };
    }
  };

  const loadProjects = async () => {
    try {
      const { from, to } = getDateRange();
      const query: ProjectListQuery = {
        order_by: orderBy,
        order_dir: orderDir,
      };
      if (search) query.search = search;
      if (statusFilter) query.status = statusFilter;
      if (from) query.date_from = from;
      if (to) query.date_to = to;

      const data = await listProjects(query);
      setProjects(data);
    } catch (error) {
      console.error('Failed to load projects:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectTitle.trim()) return;

    try {
      const project = await createProject({ title: newProjectTitle });
      setProjects([project, ...projects]);
      setNewProjectTitle('');
      setShowNewProject(false);
    } catch (error) {
      console.error('Failed to create project:', error);
    }
  };

  const handleDeleteProject = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm('确定要删除这个项目吗？')) return;

    try {
      await deleteProject(id);
      setProjects(projects.filter(p => p.id !== id));
      setSelectedIds(prev => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    } catch (error) {
      console.error('Failed to delete project:', error);
    }
  };

  const handleToggleSelect = (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    setSelectedIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const handleSelectAll = () => {
    if (selectedIds.size === projects.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(projects.map(p => p.id)));
    }
  };

  const handleClearSelection = () => {
    setSelectedIds(new Set());
  };

  const handleBatchDelete = async () => {
    if (selectedIds.size === 0) return;
    if (!confirm(`确定要删除选中的 ${selectedIds.size} 个项目吗？`)) return;

    try {
      const request: BatchDeleteRequest = {
        project_ids: Array.from(selectedIds),
      };
      await batchDeleteProjects(request);
      setProjects(projects.filter(p => !selectedIds.has(p.id)));
      setSelectedIds(new Set());
    } catch (error) {
      console.error('Failed to batch delete projects:', error);
    }
  };

  const handleResetFilters = () => {
    setSearch('');
    setStatusFilter('');
    setOrderBy('updated_at');
    setOrderDir('desc');
    setDatePreset('all');
  };

  const toggleOrderDir = () => {
    setOrderDir(prev => prev === 'asc' ? 'desc' : 'asc');
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('zh-CN');
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold">项目列表</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            管理你的公众号文章项目
          </p>
        </div>
        <button
          onClick={() => setShowNewProject(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus size={20} />
          新建项目
        </button>
      </div>

      {/* Search and Filter Bar */}
      <div className="card p-4 mb-6">
        <div className="flex flex-wrap items-center gap-4">
          {/* Search */}
          <div className="flex-1 min-w-64">
            <div className="relative">
              <Search size={20} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="搜索项目标题..."
                className="input pl-10 w-full"
              />
              {search && (
                <button
                  onClick={() => setSearch('')}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                >
                  <X size={16} />
                </button>
              )}
            </div>
          </div>

          {/* Order By */}
          <div className="flex items-center gap-2">
            <select
              value={orderBy}
              onChange={(e) => setOrderBy(e.target.value as any)}
              className="input"
            >
              {orderByOptions.map(opt => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <button
              onClick={toggleOrderDir}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
              title={orderDir === 'asc' ? '升序' : '降序'}
            >
              <ArrowUpDown size={20} />
            </button>
          </div>

          {/* Filter Toggle */}
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`p-2 rounded-lg transition-colors flex items-center gap-2 ${
              showFilters || statusFilter || datePreset !== 'all'
                ? 'bg-primary-100 text-primary-700 dark:bg-primary-900 dark:text-primary-300'
                : 'hover:bg-gray-100 dark:hover:bg-gray-700'
            }`}
          >
            <Filter size={20} />
            <span className="hidden sm:inline">筛选</span>
          </button>
        </div>

        {/* Expanded Filters */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
            <div className="flex flex-wrap items-center gap-4">
              {/* Status Filter */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 dark:text-gray-400">状态:</span>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as any)}
                  className="input"
                >
                  <option value="">全部</option>
                  <option value="topic_selection">选题中</option>
                  <option value="writing">写稿中</option>
                  <option value="reviewing">审核中</option>
                  <option value="formatting">排版中</option>
                  <option value="completed">已完成</option>
                </select>
              </div>

              {/* Date Filter */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 dark:text-gray-400">日期:</span>
                <select
                  value={datePreset}
                  onChange={(e) => setDatePreset(e.target.value)}
                  className="input"
                >
                  {datePresets.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              {/* Reset Button */}
              <button
                onClick={handleResetFilters}
                className="btn btn-secondary text-sm"
              >
                重置筛选
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Batch Action Bar */}
      {selectedIds.size > 0 && (
        <div className="card p-4 mb-6 bg-primary-50 dark:bg-primary-900/20">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium">
              已选择 {selectedIds.size} 个项目
            </span>
            <div className="flex items-center gap-2">
              <button
                onClick={handleClearSelection}
                className="btn btn-secondary text-sm"
              >
                取消选择
              </button>
              <button
                onClick={handleBatchDelete}
                className="btn bg-red-500 hover:bg-red-600 text-white text-sm"
              >
                <Trash2 size={16} className="mr-1" />
                删除选中
              </button>
            </div>
          </div>
        </div>
      )}

      {showNewProject && (
        <div className="card p-6 mb-8">
          <h3 className="text-lg font-semibold mb-4">新建项目</h3>
          <form onSubmit={handleCreateProject} className="flex gap-4">
            <input
              type="text"
              value={newProjectTitle}
              onChange={(e) => setNewProjectTitle(e.target.value)}
              placeholder="输入项目名称..."
              className="input flex-1"
              autoFocus
            />
            <button type="submit" className="btn btn-primary">
              创建
            </button>
            <button
              type="button"
              onClick={() => setShowNewProject(false)}
              className="btn btn-secondary"
            >
              取消
            </button>
          </form>
        </div>
      )}

      {projects.length === 0 ? (
        <div className="card p-12 text-center">
          <FileText size={64} className="mx-auto text-gray-300 dark:text-gray-600 mb-4" />
          <h3 className="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
            还没有项目
          </h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            点击"新建项目"开始你的第一篇公众号文章
          </p>
          <button
            onClick={() => setShowNewProject(true)}
            className="btn btn-primary"
          >
            新建项目
          </button>
        </div>
      ) : (
        <>
          {/* Select All Toggle */}
          <div className="mb-4">
            <button
              onClick={handleSelectAll}
              className="text-sm text-gray-600 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-200"
            >
              {selectedIds.size === projects.length ? '取消全选' : '全选'}
            </button>
          </div>

          <div className="grid gap-4">
            {projects.map((project) => (
              <Link key={project.id} to={`/projects/${project.id}`}>
                <div className="card p-6 hover:shadow-md transition-shadow">
                  <div className="flex items-start justify-between">
                    <div className="flex items-start gap-3">
                      {/* Checkbox */}
                      <button
                        onClick={(e) => handleToggleSelect(e, project.id)}
                        className="mt-1 p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-colors"
                      >
                        <div className={`w-5 h-5 border-2 rounded flex items-center justify-center ${
                          selectedIds.has(project.id)
                            ? 'bg-primary-500 border-primary-500'
                            : 'border-gray-300 dark:border-gray-600'
                        }`}>
                          {selectedIds.has(project.id) && (
                            <X size={14} className="text-white" />
                          )}
                        </div>
                      </button>

                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className="text-lg font-semibold">{project.title}</h3>
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[project.status]}`}>
                            {statusLabels[project.status]}
                          </span>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400">
                          <span className="flex items-center gap-1">
                            <Calendar size={16} />
                            更新于 {formatDate(project.updated_at)}
                          </span>
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={(e) => handleDeleteProject(e, project.id)}
                      className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
                    >
                      <Trash2 size={20} />
                    </button>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
