import { BrowserRouter, Routes, Route, Navigate, Link } from 'react-router-dom';
import { Settings, LayoutDashboard, Sparkles, Zap } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import SettingsPage from './pages/Settings';
import ProjectEditor from './pages/ProjectEditor';
import TopicSelector from './pages/TopicSelector';
import ArticleWriter from './pages/ArticleWriter';
import ReviewPage from './pages/ReviewPage';
import PromptManagement from './pages/PromptManagement';
import LazyWriter from './pages/LazyWriter';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex">
        {/* Sidebar */}
        <aside className="w-64 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700">
          <div className="p-6">
            <h1 className="text-xl font-bold text-primary-600 dark:text-primary-400">
              Article-AI
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              微信公众号自动化写稿平台
            </p>
          </div>

          <nav className="px-4 space-y-2">
            <SidebarLink to="/" icon={<LayoutDashboard size={20} />} label="项目列表" />
            <SidebarLink to="/prompts" icon={<Sparkles size={20} />} label="提示词管理" />
            <SidebarLink to="/lazy-writer" icon={<Zap size={20} />} label="懒人一键写文" />
            <SidebarLink to="/settings" icon={<Settings size={20} />} label="设置" />
          </nav>
        </aside>

        {/* Main content */}
        <main className="flex-1 overflow-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/prompts" element={<PromptManagement />} />
            <Route path="/lazy-writer" element={<LazyWriter />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/projects/:id" element={<ProjectEditor />} />
            <Route path="/projects/:id/topics" element={<TopicSelector />} />
            <Route path="/projects/:id/writing" element={<ArticleWriter />} />
            <Route path="/projects/:id/review" element={<ReviewPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

function SidebarLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-3 px-4 py-3 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
    >
      {icon}
      <span className="font-medium">{label}</span>
    </Link>
  );
}

export default App;
