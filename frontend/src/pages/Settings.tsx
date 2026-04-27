import { useState, useEffect } from 'react';
import { getSettings, updateSettings, testLLMConnection, testComfyUIConnection, testTavilyConnection } from '../services/api';
import type { Settings, LLMProvider, ComfyUIProvider } from '../types';
import ComfyUIWorkflowManager from '../components/ComfyUIWorkflowManager';

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [activeTab, setActiveTab] = useState<'general' | 'workflows'>('general');

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const data = await getSettings();
      setSettings(data);
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    try {
      await updateSettings(settings);
      alert('设置已保存');
    } catch (error) {
      console.error('Failed to save settings:', error);
      alert('保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleTestLLM = async () => {
    if (!settings) return;
    setTesting('llm');
    setTestResult(null);
    try {
      const result = await testLLMConnection(settings.llm);
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  const handleTestComfyUI = async () => {
    setTesting('comfyui');
    setTestResult(null);
    try {
      const result = await testComfyUIConnection();
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  const handleTestTavily = async () => {
    setTesting('tavily');
    setTestResult(null);
    try {
      const result = await testTavilyConnection();
      setTestResult(result);
    } catch (error) {
      setTestResult({ success: false, message: '测试失败' });
    } finally {
      setTesting(null);
    }
  };

  if (!settings) {
    return (
      <div className="p-8 flex items-center justify-center">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold">设置</h1>
            <p className="text-gray-500 dark:text-gray-400 mt-1">
              配置 AI 服务和 API
            </p>
          </div>
          <button onClick={handleSave} disabled={saving} className="btn btn-primary">
            {saving ? '保存中...' : '保存设置'}
          </button>
        </div>

        {testResult && (
          <div className={`card p-4 mb-6 ${testResult.success ? 'border-green-500' : 'border-red-500'}`}>
            <p className={testResult.success ? 'text-green-600' : 'text-red-600'}>
              {testResult.message}
            </p>
          </div>
        )}

        {/* Tabs */}
        <div className="flex border-b border-gray-200 dark:border-gray-700 mb-6">
          <button
            onClick={() => setActiveTab('general')}
            className={`px-4 py-2 font-medium text-sm border-b-2 -mb-px transition-colors ${
              activeTab === 'general'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            常规设置
          </button>
          <button
            onClick={() => setActiveTab('workflows')}
            className={`px-4 py-2 font-medium text-sm border-b-2 -mb-px transition-colors ${
              activeTab === 'workflows'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            ComfyUI 工作流
          </button>
        </div>

        {/* Tab Content */}
        {activeTab === 'general' ? (
          <div className="space-y-8">
            {/* LLM Settings */}
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">LLM 设置</h2>
              <div className="grid gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Provider</label>
                  <select
                    value={settings.llm.provider}
                    onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, provider: e.target.value as LLMProvider } })}
                    className="input"
                  >
                    <option value="ollama">Ollama</option>
                    <option value="openai">OpenAI / 兼容 API</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Base URL</label>
                  <input
                    type="text"
                    value={settings.llm.base_url}
                    onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, base_url: e.target.value } })}
                    className="input"
                    placeholder="http://localhost:11434"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">API Key</label>
                  <input
                    type="password"
                    value={settings.llm.api_key}
                    onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, api_key: e.target.value } })}
                    className="input"
                    placeholder={settings.llm.provider === 'ollama' ? '可选' : 'sk-...'}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Model</label>
                  <input
                    type="text"
                    value={settings.llm.model}
                    onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, model: e.target.value } })}
                    className="input"
                    placeholder="qwen3.5:35b"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Proxy (可选)</label>
                  <input
                    type="text"
                    value={settings.llm.proxy || ''}
                    onChange={(e) => setSettings({ ...settings, llm: { ...settings.llm, proxy: e.target.value } })}
                    className="input"
                    placeholder="http://127.0.0.1:7897"
                  />
                </div>
                <button
                  onClick={handleTestLLM}
                  disabled={testing === 'llm'}
                  className="btn btn-secondary"
                >
                  {testing === 'llm' ? '测试中...' : '测试连接'}
                </button>
              </div>
            </div>

            {/* ComfyUI Settings */}
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">ComfyUI 设置</h2>
              <div className="grid gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Provider</label>
                  <select
                    value={settings.comfyui.provider}
                    onChange={(e) => setSettings({ ...settings, comfyui: { ...settings.comfyui, provider: e.target.value as ComfyUIProvider } })}
                    className="input"
                  >
                    <option value="local">本地 ComfyUI</option>
                    <option value="runninghub">RunningHub (云端)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">
                    {settings.comfyui.provider === 'local' ? 'Base URL' : 'RunningHub Base URL'}
                  </label>
                  <input
                    type="text"
                    value={settings.comfyui.base_url}
                    onChange={(e) => setSettings({ ...settings, comfyui: { ...settings.comfyui, base_url: e.target.value } })}
                    className="input"
                    placeholder={settings.comfyui.provider === 'local' ? 'http://localhost:8188' : 'https://www.runninghub.cn/proxy'}
                  />
                  {settings.comfyui.provider === 'runninghub' && (
                    <p className="text-xs text-gray-500 mt-1">
                      RunningHub 原生兼容接口，与本地 ComfyUI 使用方式完全一致
                    </p>
                  )}
                </div>
                {settings.comfyui.provider === 'runninghub' && (
                  <div>
                    <label className="block text-sm font-medium mb-2">API Key</label>
                    <input
                      type="password"
                      value={settings.comfyui.api_key || ''}
                      onChange={(e) => setSettings({ ...settings, comfyui: { ...settings.comfyui, api_key: e.target.value } })}
                      className="input"
                      placeholder="输入 RunningHub API Key"
                    />
                  </div>
                )}
                <button
                  onClick={handleTestComfyUI}
                  disabled={testing === 'comfyui'}
                  className="btn btn-secondary"
                >
                  {testing === 'comfyui' ? '测试中...' : '测试连接'}
                </button>
              </div>
            </div>

            {/* Tavily Settings */}
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">Tavily 设置</h2>
              <div className="grid gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">API Key</label>
                  <input
                    type="password"
                    value={settings.tavily.api_key}
                    onChange={(e) => setSettings({ ...settings, tavily: { ...settings.tavily, api_key: e.target.value } })}
                    className="input"
                    placeholder="tvly-..."
                  />
                </div>
                <button
                  onClick={handleTestTavily}
                  disabled={testing === 'tavily'}
                  className="btn btn-secondary"
                >
                  {testing === 'tavily' ? '测试中...' : '测试连接'}
                </button>
              </div>
            </div>

            {/* Image API Settings */}
            <div className="card p-6">
              <h2 className="text-lg font-semibold mb-4">免费图库 API 设置</h2>
              <div className="grid gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Unsplash Access Key</label>
                  <input
                    type="password"
                    value={settings.image_apis.unsplash_access_key}
                    onChange={(e) => setSettings({ ...settings, image_apis: { ...settings.image_apis, unsplash_access_key: e.target.value } })}
                    className="input"
                    placeholder=""
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Pexels API Key</label>
                  <input
                    type="password"
                    value={settings.image_apis.pexels_api_key}
                    onChange={(e) => setSettings({ ...settings, image_apis: { ...settings.image_apis, pexels_api_key: e.target.value } })}
                    className="input"
                    placeholder=""
                  />
                </div>
              </div>
            </div>
          </div>
        ) : (
          <ComfyUIWorkflowManager
            settings={settings}
            onSettingsUpdate={setSettings}
          />
        )}
      </div>
    </div>
  );
}
