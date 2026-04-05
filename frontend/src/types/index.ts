export type LLMProvider = 'ollama' | 'openai';

export interface LLMConfig {
  provider: LLMProvider;
  base_url: string;
  api_key: string;
  model: string;
  proxy?: string;
}

export interface ComfyUIConfig {
  base_url: string;
}

export interface TavilyConfig {
  api_key: string;
}

export interface ImageAPIConfig {
  unsplash_access_key: string;
  pexels_api_key: string;
}

export interface Settings {
  llm: LLMConfig;
  comfyui: ComfyUIConfig;
  tavily: TavilyConfig;
  image_apis: ImageAPIConfig;
}

export interface TestConnectionResponse {
  success: boolean;
  message: string;
}

export type ProjectStatus = 'topic_selection' | 'writing' | 'reviewing' | 'formatting' | 'completed';

export interface TopicInfo {
  title: string;
  description: string;
  source?: string;
  score?: number;
}

export interface ResearchItem {
  id: string;
  title: string;
  url?: string;
  summary: string;
  content: string;
  confirmed: boolean;
}

export interface ImageItem {
  id: string;
  url: string;
  local_path?: string;
  source: string;
  prompt?: string;
  selected: boolean;
}

export interface ReviewScore {
  title_score: number;
  structure_score: number;
  logic_score: number;
  readability_score: number;
  overall_score: number;
  suggestions: string[];
}

export interface Project {
  id: string;
  title: string;
  status: ProjectStatus;
  topic: TopicInfo;
  content: string;
  outline: string;
  research: ResearchItem[];
  images: ImageItem[];
  review?: ReviewScore;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  title: string;
}

export interface ProjectUpdate {
  title?: string;
  status?: ProjectStatus;
  topic?: TopicInfo;
  content?: string;
  outline?: string;
  research?: ResearchItem[];
  images?: ImageItem[];
  review?: ReviewScore;
}

export interface RSSSource {
  id: string;
  name: string;
  url: string;
  enabled: boolean;
  source_type: string;
}

export interface HotTrend {
  id: string;
  title: string;
  source: string;
  url?: string;
  score?: number;
  description?: string;
  published_at?: string;
}

export interface TopicCandidate {
  id: string;
  title: string;
  description: string;
  angle: string;
  appeal_score: number;
  reason: string;
  tags: string[];
}

export interface TopicAggregationRequest {
  sources?: string[];
  limit: number;
}

export interface TopicGenerationRequest {
  project_id: string;
  user_input: string;
  trends?: HotTrend[];
  num_topics: number;
  style?: string;
}

export interface TopicSelectionRequest {
  project_id: string;
  topic: TopicCandidate;
}
