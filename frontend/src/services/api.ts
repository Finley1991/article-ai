import axios from 'axios';
import type {
  Settings,
  TestConnectionResponse,
  Project,
  ProjectCreate,
  ProjectUpdate,
  LLMConfig,
  RSSSource,
  HotTrend,
  TopicCandidate,
  TopicAggregationRequest,
  TopicGenerationRequest,
  TopicSelectionRequest,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health check
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

// Settings API
export const getSettings = async (): Promise<Settings> => {
  const response = await api.get('/settings');
  return response.data;
};

export const updateSettings = async (settings: Settings): Promise<Settings> => {
  const response = await api.put('/settings', settings);
  return response.data;
};

export const testLLMConnection = async (config: LLMConfig): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-llm', { config });
  return response.data;
};

export const testComfyUIConnection = async (): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-comfyui');
  return response.data;
};

export const testTavilyConnection = async (): Promise<TestConnectionResponse> => {
  const response = await api.post('/settings/test-tavily');
  return response.data;
};

// Projects API
export const listProjects = async (): Promise<Project[]> => {
  const response = await api.get('/projects');
  return response.data;
};

export const createProject = async (data: ProjectCreate): Promise<Project> => {
  const response = await api.post('/projects', data);
  return response.data;
};

export const getProject = async (id: string): Promise<Project> => {
  const response = await api.get(`/projects/${id}`);
  return response.data;
};

export const updateProject = async (id: string, data: ProjectUpdate): Promise<Project> => {
  const response = await api.put(`/projects/${id}`, data);
  return response.data;
};

export const deleteProject = async (id: string): Promise<void> => {
  await api.delete(`/projects/${id}`);
};

// Topics API
export const getRSSSources = async (): Promise<RSSSource[]> => {
  const response = await api.get('/topics/sources');
  return response.data;
};

export const aggregateTrends = async (data: TopicAggregationRequest): Promise<HotTrend[]> => {
  const response = await api.post('/topics/aggregate', data);
  return response.data;
};

export const generateTopics = async (data: TopicGenerationRequest): Promise<TopicCandidate[]> => {
  const response = await api.post('/topics/generate', data);
  return response.data;
};

export const selectTopic = async (data: TopicSelectionRequest): Promise<{ success: boolean; project: Project }> => {
  const response = await api.post('/topics/select', data);
  return response.data;
};

export default api;
