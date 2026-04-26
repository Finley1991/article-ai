import axios from 'axios';
import type {
  Settings,
  TestConnectionResponse,
  Project,
  ProjectCreate,
  ProjectUpdate,
  ProjectListQuery,
  BatchDeleteRequest,
  BatchDeleteResponse,
  LLMConfig,
  RSSSource,
  HotTrend,
  TopicCandidate,
  TopicAggregationRequest,
  TopicGenerationRequest,
  TopicSelectionRequest,
  PromptTemplate,
  OutlineGenerateRequest,
  ArticleGenerateRequest,
  TitleOptimizeRequest,
  OutlineResponse,
  ArticleResponse,
  TitleResponse,
  SearchRequest,
  SummarizeRequest,
  ConfirmResearchRequest,
  SearchResponse,
  SummarizeResponse,
  ResearchResponse,
  ImageSource,
  ImageSearchResult,
  ImageSearchRequest,
  ImageGenerateRequest,
  SelectImagesRequest,
  ImageSearchResponse,
  ImageGenerateResponse,
  ImagesResponse,
  ImageItem,
  ReviewScore,
  ReviewDimension,
  DimensionScore,
  ContentVersion,
  ReviewScoreRequest,
  ReviewPolishRequest,
  VersionSwitchRequest,
  ReviewCompleteRequest,
  ReviewScoreResponse,
  ReviewPolishResponse,
  VersionsResponse,
  LazyWriteRequest,
  LazyWriteStatusResponse,
  ComfyUIWorkflow,
  ComfyUINodeInfo,
  CreateComfyUIWorkflowRequest,
  UpdateComfyUIWorkflowRequest,
  SetActiveWorkflowRequest,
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
export const listProjects = async (query?: ProjectListQuery): Promise<Project[]> => {
  const params = new URLSearchParams();
  if (query) {
    if (query.search) params.append('search', query.search);
    if (query.status) params.append('status', query.status);
    if (query.date_from) params.append('date_from', query.date_from);
    if (query.date_to) params.append('date_to', query.date_to);
    if (query.order_by) params.append('order_by', query.order_by);
    if (query.order_dir) params.append('order_dir', query.order_dir);
  }
  const queryString = params.toString();
  const url = queryString ? `/projects?${queryString}` : '/projects';
  const response = await api.get(url);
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

export const batchDeleteProjects = async (data: BatchDeleteRequest): Promise<BatchDeleteResponse> => {
  const response = await api.post('/projects/batch-delete', data);
  return response.data;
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

// Writing API
export const generateOutline = async (data: OutlineGenerateRequest): Promise<OutlineResponse> => {
  const response = await api.post('/writing/outline', data);
  return response.data;
};

export const generateArticle = async (data: ArticleGenerateRequest): Promise<ArticleResponse> => {
  const response = await api.post('/writing/article', data);
  return response.data;
};

export const optimizeTitle = async (data: TitleOptimizeRequest): Promise<TitleResponse> => {
  const response = await api.post('/writing/title', data);
  return response.data;
};

// Prompt Templates API
export const getTemplates = async (category?: string): Promise<PromptTemplate[]> => {
  const params = category ? { category } : {};
  const response = await api.get('/writing/templates', { params });
  return response.data;
};

export const getTemplate = async (templateId: string): Promise<PromptTemplate> => {
  const response = await api.get(`/writing/templates/${templateId}`);
  return response.data;
};

export const createTemplate = async (template: PromptTemplate): Promise<PromptTemplate> => {
  const response = await api.post('/writing/templates', template);
  return response.data;
};

export const updateTemplate = async (templateId: string, template: PromptTemplate): Promise<PromptTemplate> => {
  const response = await api.put(`/writing/templates/${templateId}`, template);
  return response.data;
};

export const deleteTemplate = async (templateId: string): Promise<{ success: boolean; message: string }> => {
  const response = await api.delete(`/writing/templates/${templateId}`);
  return response.data;
};

// Prompts Management API
export async function getPrompts(category?: string): Promise<PromptTemplate[]> {
  const params = category ? `?category=${encodeURIComponent(category)}` : '';
  const response = await api.get(`/prompts${params}`);
  return response.data.templates;
}

export async function getPrompt(id: string): Promise<PromptTemplate> {
  const response = await api.get(`/prompts/${id}`);
  return response.data.template;
}

export async function createPrompt(prompt: {
  name: string;
  description: string;
  category: string;
  content: string;
}): Promise<PromptTemplate> {
  const response = await api.post('/prompts', prompt);
  return response.data.template;
}

export async function updatePrompt(id: string, prompt: {
  name?: string;
  description?: string;
  category?: string;
  content?: string;
}): Promise<PromptTemplate> {
  const response = await api.put(`/prompts/${id}`, prompt);
  return response.data.template;
}

export async function deletePrompt(id: string): Promise<void> {
  await api.delete(`/prompts/${id}`);
}

export async function resetPrompt(id: string): Promise<PromptTemplate> {
  const response = await api.post(`/prompts/${id}/reset`);
  return response.data.template;
}

// Research API
export const searchResearch = async (data: SearchRequest): Promise<SearchResponse> => {
  const response = await api.post('/research/search', data);
  return response.data;
};

export const summarizeResearch = async (data: SummarizeRequest): Promise<SummarizeResponse> => {
  const response = await api.post('/research/summarize', data);
  return response.data;
};

export const confirmResearch = async (data: ConfirmResearchRequest): Promise<{ success: boolean; project: Project }> => {
  const response = await api.post('/research/confirm', data);
  return response.data;
};

export const getResearch = async (projectId: string): Promise<ResearchResponse> => {
  const response = await api.get(`/research/${projectId}`);
  return response.data;
};

// ============ Image API ============

export const searchImages = async (data: ImageSearchRequest): Promise<ImageSearchResponse> => {
  const response = await api.post('/images/search', data);
  return response.data;
};

export const generateImage = async (data: ImageGenerateRequest): Promise<ImageGenerateResponse> => {
  const response = await api.post('/images/generate', data);
  return response.data;
};

export const getImages = async (projectId: string): Promise<ImagesResponse> => {
  const response = await api.get(`/images/${projectId}`);
  return response.data;
};

export const selectImages = async (data: SelectImagesRequest): Promise<{ success: boolean; project: Project }> => {
  const response = await api.post('/images/select', data);
  return response.data;
};

export const deleteImage = async (projectId: string, imageId: string): Promise<{ success: boolean }> => {
  const response = await api.delete(`/images/${projectId}/${imageId}`);
  return response.data;
};

// ============ Review API ============

export const scoreArticle = async (data: ReviewScoreRequest): Promise<ReviewScoreResponse> => {
  const response = await api.post('/review/score', data);
  return response.data;
};

export const polishArticle = async (data: ReviewPolishRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post('/review/polish', data);
  return response.data;
};

export const getVersions = async (projectId: string): Promise<VersionsResponse> => {
  const response = await api.get(`/review/versions/${projectId}`);
  return response.data;
};

export const switchVersion = async (projectId: string, data: VersionSwitchRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post(`/review/versions/${projectId}/switch`, data);
  return response.data;
};

export const completeReview = async (data: ReviewCompleteRequest): Promise<ReviewPolishResponse> => {
  const response = await api.post('/review/complete', data);
  return response.data;
};

// ============ Lazy Writer API ============

export const startLazyWrite = async (
  topic: string,
  template_id?: string,
  custom_prompt?: string
): Promise<LazyWriteStatusResponse> => {
  const response = await api.post('/lazy-writer/start', {
    topic,
    template_id,
    custom_prompt
  });
  return response.data;
};

export const getLazyWriteStatus = async (taskId: string): Promise<LazyWriteStatusResponse> => {
  const response = await api.get(`/lazy-writer/status/${taskId}`);
  return response.data;
};

// ============ ComfyUI Workflows API ============

export const getComfyUIWorkflows = async (): Promise<ComfyUIWorkflow[]> => {
  const response = await api.get('/comfyui-workflows');
  return response.data;
};

export const getComfyUIWorkflow = async (workflowId: string): Promise<ComfyUIWorkflow> => {
  const response = await api.get(`/comfyui-workflows/${workflowId}`);
  return response.data;
};

export const createComfyUIWorkflow = async (data: CreateComfyUIWorkflowRequest): Promise<ComfyUIWorkflow> => {
  const response = await api.post('/comfyui-workflows', data);
  return response.data;
};

export const updateComfyUIWorkflow = async (workflowId: string, data: UpdateComfyUIWorkflowRequest): Promise<ComfyUIWorkflow> => {
  const response = await api.put(`/comfyui-workflows/${workflowId}`, data);
  return response.data;
};

export const deleteComfyUIWorkflow = async (workflowId: string): Promise<void> => {
  await api.delete(`/comfyui-workflows/${workflowId}`);
};

export const setActiveComfyUIWorkflow = async (workflowId: string): Promise<void> => {
  await api.post('/comfyui-workflows/set-active', { workflowId });
};

export const getWorkflowNodeInfo = async (workflowId: string): Promise<ComfyUINodeInfo[]> => {
  const response = await api.get(`/comfyui-workflows/${workflowId}/node-info`);
  return response.data;
};

export const parseUIWorkflow = async (uiWorkflow: Record<string, any>): Promise<{
  apiWorkflow: Record<string, any>;
  suggestedMappings: Record<string, any>;
}> => {
  const response = await api.post('/comfyui-workflows/parse-ui-workflow', uiWorkflow);
  return response.data;
};

export default api;
