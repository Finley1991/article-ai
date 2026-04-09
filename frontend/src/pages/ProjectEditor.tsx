import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save, Sparkles, PenTool, CheckSquare, Layout, CheckCircle2 } from 'lucide-react';
import { getProject, updateProject } from '../services/api';
import type { Project, ProjectUpdate } from '../types';

const statusLabels: Record<string, string> = {
  topic_selection: '选题中',
  writing: '写稿中',
  reviewing: '审核中',
  formatting: '排版中',
  completed: '已完成',
};

export default function ProjectEditor() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [editTitle, setEditTitle] = useState('');

  useEffect(() => {
    if (id) {
      loadProject(id);
    }
  }, [id]);

  const loadProject = async (projectId: string) => {
    try {
      const data = await getProject(projectId);
      setProject(data);
      setEditTitle(data.title);
    } catch (error) {
      console.error('Failed to load project:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    if (!project) return;
    setSaving(true);
    try {
      const update: ProjectUpdate = { title: editTitle };
      const updated = await updateProject(project.id, update);
      setProject(updated);
      alert('已保存');
    } catch (error) {
      console.error('Failed to save project:', error);
      alert('保存失败');
    } finally {
      setSaving(false);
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
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <input
              type="text"
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              className="text-2xl font-bold bg-transparent border-none focus:outline-none focus:ring-0 p-0"
            />
            <span className="text-sm text-gray-500 dark:text-gray-400">
              {statusLabels[project.status]}
            </span>
          </div>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn btn-primary flex items-center gap-2"
        >
          <Save size={20} />
          {saving ? '保存中...' : '保存'}
        </button>
      </div>

      <div className="card p-12 text-center">
        <h3 className="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
          项目编辑页面
        </h3>
        <p className="text-gray-500 dark:text-gray-400 mb-6">
          选择下一步操作开始创作
        </p>
        {project.status === 'topic_selection' && (
          <button
            onClick={() => navigate(`/projects/${project.id}/topics`)}
            className="btn btn-primary flex items-center gap-2 mx-auto"
          >
            <Sparkles size={18} />
            开始选题
          </button>
        )}
        {project.status === 'writing' && (
          <button
            onClick={() => navigate(`/projects/${project.id}/writing`)}
            className="btn btn-primary flex items-center gap-2 mx-auto"
          >
            <PenTool size={18} />
            开始写稿
          </button>
        )}
        {project.status === 'reviewing' && (
          <button
            onClick={() => navigate(`/projects/${project.id}/review`)}
            className="btn btn-primary flex items-center gap-2 mx-auto"
          >
            <CheckSquare size={18} />
            进入审稿
          </button>
        )}
        {project.status === 'formatting' && (
          <button
            onClick={() => navigate(`/projects/${project.id}/review`)}
            className="btn btn-primary flex items-center gap-2 mx-auto"
          >
            <Layout size={18} />
            进入排版
          </button>
        )}
        {project.status === 'completed' && (
          <div className="flex flex-col items-center gap-4">
            <div className="flex items-center gap-2 text-green-600 dark:text-green-400">
              <CheckCircle2 size={24} />
              <span className="text-lg font-medium">项目已完成！</span>
            </div>
            <button
              onClick={() => navigate(`/projects/${project.id}/review`)}
              className="btn btn-secondary flex items-center gap-2 mx-auto"
            >
              <Layout size={18} />
              查看项目
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
