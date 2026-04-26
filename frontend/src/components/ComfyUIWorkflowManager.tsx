import { useState, useEffect } from 'react';
import {
  getComfyUIWorkflows,
  getComfyUIWorkflow,
  createComfyUIWorkflow,
  updateComfyUIWorkflow,
  deleteComfyUIWorkflow,
  setActiveComfyUIWorkflow,
  getWorkflowNodeInfo,
  parseUIWorkflow,
} from '../services/api';
import type {
  ComfyUIWorkflow,
  ComfyUINodeInfo,
  ComfyUINodeMappings,
  ComfyUIWorkflowParams,
  Settings,
} from '../types';

interface Props {
  settings: Settings;
  onSettingsUpdate: (settings: Settings) => void;
}

export default function ComfyUIWorkflowManager({ settings, onSettingsUpdate }: Props) {
  const [workflows, setWorkflows] = useState<ComfyUIWorkflow[]>([]);
  const [selectedWorkflow, setSelectedWorkflow] = useState<ComfyUIWorkflow | null>(null);
  const [nodeInfo, setNodeInfo] = useState<ComfyUINodeInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [editingMappings, setEditingMappings] = useState(false);
  const [editingParams, setEditingParams] = useState(false);

  useEffect(() => {
    loadWorkflows();
  }, []);

  const loadWorkflows = async () => {
    try {
      const data = await getComfyUIWorkflows();
      setWorkflows(data);
      if (data.length > 0 && settings.comfyui.activeWorkflowId) {
        const active = data.find(w => w.id === settings.comfyui.activeWorkflowId);
        if (active) {
          selectWorkflow(active);
        }
      }
    } catch (error) {
      console.error('Failed to load workflows:', error);
    }
  };

  const selectWorkflow = async (workflow: ComfyUIWorkflow) => {
    setSelectedWorkflow(workflow);
    try {
      const nodes = await getWorkflowNodeInfo(workflow.id);
      setNodeInfo(nodes);
    } catch (error) {
      console.error('Failed to load node info:', error);
      setNodeInfo([]);
    }
  };

  const handleSetActive = async (workflowId: string) => {
    try {
      await setActiveComfyUIWorkflow(workflowId);
      onSettingsUpdate({
        ...settings,
        comfyui: { ...settings.comfyui, activeWorkflowId: workflowId },
      });
      await loadWorkflows();
    } catch (error) {
      console.error('Failed to set active workflow:', error);
      alert('设置失败');
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      const content = await file.text();
      const uiWorkflow = JSON.parse(content);

      const { apiWorkflow, suggestedMappings } = await parseUIWorkflow(uiWorkflow);

      const newWorkflow = await createComfyUIWorkflow({
        name: file.name.replace('.json', ''),
        workflowJson: apiWorkflow,
      });

      // Apply suggested mappings
      await updateComfyUIWorkflow(newWorkflow.id, {
        nodeMappings: suggestedMappings as ComfyUINodeMappings,
      });

      await loadWorkflows();
      selectWorkflow(newWorkflow);
      alert('工作流已上传');
    } catch (error) {
      console.error('Failed to upload workflow:', error);
      alert('上传失败');
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteWorkflow = async (workflowId: string) => {
    if (!confirm('确定要删除这个工作流吗？')) return;

    try {
      await deleteComfyUIWorkflow(workflowId);
      if (selectedWorkflow?.id === workflowId) {
        setSelectedWorkflow(null);
      }
      await loadWorkflows();
    } catch (error) {
      console.error('Failed to delete workflow:', error);
      alert('删除失败');
    }
  };

  const handleUpdateMappings = async (mappings: ComfyUINodeMappings) => {
    if (!selectedWorkflow) return;

    try {
      const updated = await updateComfyUIWorkflow(selectedWorkflow.id, {
        nodeMappings: mappings,
      });
      setSelectedWorkflow(updated);
      await loadWorkflows();
      setEditingMappings(false);
    } catch (error) {
      console.error('Failed to update mappings:', error);
      alert('保存失败');
    }
  };

  const handleUpdateParams = async (params: ComfyUIWorkflowParams) => {
    if (!selectedWorkflow) return;

    try {
      const updated = await updateComfyUIWorkflow(selectedWorkflow.id, {
        defaultParams: params,
      });
      setSelectedWorkflow(updated);
      await loadWorkflows();
      setEditingParams(false);
    } catch (error) {
      console.error('Failed to update params:', error);
      alert('保存失败');
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Workflow List */}
      <div className="lg:col-span-1">
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold">工作流列表</h3>
            <label className="btn btn-primary cursor-pointer">
              上传工作流
              <input
                type="file"
                accept=".json"
                onChange={handleFileUpload}
                disabled={uploading}
                className="hidden"
              />
            </label>
          </div>

          <div className="space-y-2 max-h-96 overflow-y-auto">
            {workflows.map((workflow) => (
              <div
                key={workflow.id}
                className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                  selectedWorkflow?.id === workflow.id
                    ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                }`}
                onClick={() => selectWorkflow(workflow)}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium">{workflow.name}</span>
                  {settings.comfyui.activeWorkflowId === workflow.id && (
                    <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                      当前使用
                    </span>
                  )}
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {new Date(workflow.createdAt).toLocaleDateString()}
                </div>
              </div>
            ))}

            {workflows.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                暂无工作流，请上传
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Workflow Details */}
      <div className="lg:col-span-2">
        {selectedWorkflow ? (
          <div className="card p-6 space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold">{selectedWorkflow.name}</h3>
                <p className="text-sm text-gray-500">
                  创建于 {new Date(selectedWorkflow.createdAt).toLocaleDateString()}
                </p>
              </div>
              <div className="flex gap-2">
                {settings.comfyui.activeWorkflowId !== selectedWorkflow.id && (
                  <button
                    onClick={() => handleSetActive(selectedWorkflow.id)}
                    className="btn btn-primary"
                  >
                    设为当前使用
                  </button>
                )}
                <button
                  onClick={() => handleDeleteWorkflow(selectedWorkflow.id)}
                  className="btn btn-outline border-red-500 text-red-500 hover:bg-red-50"
                >
                  删除
                </button>
              </div>
            </div>

            {/* Node Mappings */}
            <div>
              <div className="flex items-center justify-between mb-4">
                <h4 className="font-medium">节点映射配置</h4>
                <button
                  onClick={() => setEditingMappings(!editingMappings)}
                  className="btn btn-outline btn-sm"
                >
                  {editingMappings ? '取消' : '编辑'}
                </button>
              </div>

              {editingMappings ? (
                <NodeMappingEditor
                  mappings={selectedWorkflow.nodeMappings}
                  nodeInfo={nodeInfo}
                  onSave={handleUpdateMappings}
                />
              ) : (
                <NodeMappingsDisplay mappings={selectedWorkflow.nodeMappings} />
              )}
            </div>

            {/* Default Params */}
            <div>
              <div className="flex items-center justify-between mb-4">
                <h4 className="font-medium">默认参数配置</h4>
                <button
                  onClick={() => setEditingParams(!editingParams)}
                  className="btn btn-outline btn-sm"
                >
                  {editingParams ? '取消' : '编辑'}
                </button>
              </div>

              {editingParams ? (
                <WorkflowParamsEditor
                  params={selectedWorkflow.defaultParams}
                  onSave={handleUpdateParams}
                />
              ) : (
                <WorkflowParamsDisplay params={selectedWorkflow.defaultParams} />
              )}
            </div>
          </div>
        ) : (
          <div className="card p-6 flex items-center justify-center text-gray-500">
            请选择一个工作流查看详情
          </div>
        )}
      </div>
    </div>
  );
}

interface NodeMappingEditorProps {
  mappings: ComfyUINodeMappings;
  nodeInfo: ComfyUINodeInfo[];
  onSave: (mappings: ComfyUINodeMappings) => void;
}

function NodeMappingEditor({ mappings, nodeInfo, onSave }: NodeMappingEditorProps) {
  const [localMappings, setLocalMappings] = useState<ComfyUINodeMappings>(mappings);

  const handleSave = () => {
    onSave(localMappings);
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Positive Prompt */}
        <div>
          <label className="block text-sm font-medium mb-2">正向提示词节点</label>
          <select
            value={localMappings.positivePromptNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, positivePromptNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={localMappings.positivePromptField || 'text'}
            onChange={(e) => setLocalMappings({ ...localMappings, positivePromptField: e.target.value })}
            placeholder="字段名"
            className="input mt-2 text-sm"
          />
        </div>

        {/* Negative Prompt */}
        <div>
          <label className="block text-sm font-medium mb-2">负向提示词节点</label>
          <select
            value={localMappings.negativePromptNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, negativePromptNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={localMappings.negativePromptField || 'text'}
            onChange={(e) => setLocalMappings({ ...localMappings, negativePromptField: e.target.value })}
            placeholder="字段名"
            className="input mt-2 text-sm"
          />
        </div>

        {/* Width */}
        <div>
          <label className="block text-sm font-medium mb-2">宽度节点</label>
          <select
            value={localMappings.widthNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, widthNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={localMappings.widthField || 'width'}
            onChange={(e) => setLocalMappings({ ...localMappings, widthField: e.target.value })}
            placeholder="字段名"
            className="input mt-2 text-sm"
          />
        </div>

        {/* Height */}
        <div>
          <label className="block text-sm font-medium mb-2">高度节点</label>
          <select
            value={localMappings.heightNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, heightNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
          <input
            type="text"
            value={localMappings.heightField || 'height'}
            onChange={(e) => setLocalMappings({ ...localMappings, heightField: e.target.value })}
            placeholder="字段名"
            className="input mt-2 text-sm"
          />
        </div>

        {/* Sampler */}
        <div>
          <label className="block text-sm font-medium mb-2">采样器节点</label>
          <select
            value={localMappings.samplerNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, samplerNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
        </div>

        {/* Batch */}
        <div>
          <label className="block text-sm font-medium mb-2">批次大小节点</label>
          <select
            value={localMappings.batchNodeId || ''}
            onChange={(e) => setLocalMappings({ ...localMappings, batchNodeId: e.target.value || undefined })}
            className="input"
          >
            <option value="">未设置</option>
            {nodeInfo.map((node) => (
              <option key={node.id} value={node.id}>
                {node.title || node.classType} ({node.id})
              </option>
            ))}
          </select>
        </div>
      </div>

      <button onClick={handleSave} className="btn btn-primary">
        保存映射配置
      </button>
    </div>
  );
}

interface NodeMappingsDisplayProps {
  mappings: ComfyUINodeMappings;
}

function NodeMappingsDisplay({ mappings }: NodeMappingsDisplayProps) {
  const items = [
    { label: '正向提示词', value: mappings.positivePromptNodeId ? `${mappings.positivePromptNodeId}.${mappings.positivePromptField}` : '未设置' },
    { label: '负向提示词', value: mappings.negativePromptNodeId ? `${mappings.negativePromptNodeId}.${mappings.negativePromptField}` : '未设置' },
    { label: '宽度', value: mappings.widthNodeId ? `${mappings.widthNodeId}.${mappings.widthField}` : '未设置' },
    { label: '高度', value: mappings.heightNodeId ? `${mappings.heightNodeId}.${mappings.heightField}` : '未设置' },
    { label: '采样器', value: mappings.samplerNodeId || '未设置' },
    { label: '批次大小', value: mappings.batchNodeId || '未设置' },
  ];

  return (
    <div className="grid grid-cols-2 gap-4">
      {items.map((item) => (
        <div key={item.label} className="flex justify-between">
          <span className="text-gray-600">{item.label}</span>
          <span className="font-mono">{item.value}</span>
        </div>
      ))}
    </div>
  );
}

interface WorkflowParamsEditorProps {
  params: ComfyUIWorkflowParams;
  onSave: (params: ComfyUIWorkflowParams) => void;
}

function WorkflowParamsEditor({ params, onSave }: WorkflowParamsEditorProps) {
  const [localParams, setLocalParams] = useState<ComfyUIWorkflowParams>(params);

  const handleSave = () => {
    onSave(localParams);
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-2">宽度</label>
          <input
            type="number"
            value={localParams.width || 1024}
            onChange={(e) => setLocalParams({ ...localParams, width: Number(e.target.value) })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">高度</label>
          <input
            type="number"
            value={localParams.height || 1024}
            onChange={(e) => setLocalParams({ ...localParams, height: Number(e.target.value) })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">步数</label>
          <input
            type="number"
            value={localParams.steps || 30}
            onChange={(e) => setLocalParams({ ...localParams, steps: Number(e.target.value) })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">CFG</label>
          <input
            type="number"
            step="0.1"
            value={localParams.cfg || 7}
            onChange={(e) => setLocalParams({ ...localParams, cfg: Number(e.target.value) })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">采样器</label>
          <input
            type="text"
            value={localParams.samplerName || ''}
            onChange={(e) => setLocalParams({ ...localParams, samplerName: e.target.value || undefined })}
            placeholder="euler"
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">种子 (0=随机)</label>
          <input
            type="number"
            value={localParams.seed || 0}
            onChange={(e) => setLocalParams({ ...localParams, seed: Number(e.target.value) })}
            className="input"
          />
        </div>
      </div>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">提示词前缀</label>
          <input
            type="text"
            value={localParams.positivePromptPrefix || ''}
            onChange={(e) => setLocalParams({ ...localParams, positivePromptPrefix: e.target.value })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">提示词后缀</label>
          <input
            type="text"
            value={localParams.positivePromptSuffix || ''}
            onChange={(e) => setLocalParams({ ...localParams, positivePromptSuffix: e.target.value })}
            className="input"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">负向提示词覆盖</label>
          <input
            type="text"
            value={localParams.negativePromptOverride || ''}
            onChange={(e) => setLocalParams({ ...localParams, negativePromptOverride: e.target.value || undefined })}
            className="input"
          />
        </div>
      </div>

      <button onClick={handleSave} className="btn btn-primary">
        保存参数配置
      </button>
    </div>
  );
}

interface WorkflowParamsDisplayProps {
  params: ComfyUIWorkflowParams;
}

function WorkflowParamsDisplay({ params }: WorkflowParamsDisplayProps) {
  const items = [
    { label: '尺寸', value: `${params.width || 1024}x${params.height || 1024}` },
    { label: '步数', value: params.steps || '未设置' },
    { label: 'CFG', value: params.cfg || '未设置' },
    { label: '采样器', value: params.samplerName || '未设置' },
    { label: '种子', value: params.seed === 0 ? '随机' : params.seed },
  ];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        {items.map((item) => (
          <div key={item.label} className="flex justify-between">
            <span className="text-gray-600">{item.label}</span>
            <span className="font-mono">{item.value}</span>
          </div>
        ))}
      </div>

      {(params.positivePromptPrefix || params.positivePromptSuffix || params.negativePromptOverride) && (
        <div className="border-t pt-4 space-y-2">
          {params.positivePromptPrefix && (
            <div>
              <span className="text-gray-600 text-sm">前缀: </span>
              <span className="font-mono text-sm">{params.positivePromptPrefix}</span>
            </div>
          )}
          {params.positivePromptSuffix && (
            <div>
              <span className="text-gray-600 text-sm">后缀: </span>
              <span className="font-mono text-sm">{params.positivePromptSuffix}</span>
            </div>
          )}
          {params.negativePromptOverride && (
            <div>
              <span className="text-gray-600 text-sm">覆盖负向词: </span>
              <span className="font-mono text-sm">{params.negativePromptOverride}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
