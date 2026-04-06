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

// ============== Writing Types ==============

export type WritingStep = 'outline' | 'article' | 'title' | 'completed';

export interface PromptTemplate {
  id: string;
  name: string;
  description: string;
  category: string; // "outline", "article", "title", "custom"
  content: string;
  variables: string[];
  is_default: boolean;
}

export interface OutlineGenerateRequest {
  project_id: string;
  topic: string;
  style?: string; // "deep_analysis", "light_entertainment", "tutorial", "news", "story"
  template_id?: string;
  additional_context?: string;
}

export interface ArticleGenerateRequest {
  project_id: string;
  outline: string;
  research_context?: string;
  style?: string;
  template_id?: string;
}

export interface TitleOptimizeRequest {
  project_id: string;
  current_title: string;
  content: string;
  num_options: number;
}

export interface OutlineSection {
  heading: string;
  content: string;
}

export interface OutlineData {
  title: string;
  sections: OutlineSection[];
}

export interface OutlineResponse {
  success: boolean;
  outline: string;
  outline_data: OutlineData;
  project: Project;
}

export interface ArticleResponse {
  success: boolean;
  article: string;
  project: Project;
}

export interface TitleResponse {
  success: boolean;
  titles: string[];
}

// ============== Research Types ==============

export interface SearchResult {
  id: string;
  title: string;
  url: string;
  snippet: string;
  source: string;
  score?: number;
  raw_content?: string;
}

export interface SearchRequest {
  project_id: string;
  query: string;
  num_results?: number;
}

export interface SummarizeRequest {
  project_id: string;
  search_results: SearchResult[];
}

export interface ConfirmResearchRequest {
  project_id: string;
  research_items: ResearchItem[];
}

export interface SearchResponse {
  success: boolean;
  results: SearchResult[];
}

export interface SummarizeResponse {
  success: boolean;
  research_items: ResearchItem[];
}

export interface ResearchResponse {
  success: boolean;
  research: ResearchItem[];
}

// ============== Image Types ==============

export type ImageSource = 'tavily' | 'unsplash' | 'pexels' | 'comfyui';

export interface ImageSearchResult {
  id: string;
  url: string;
  thumbnail_url?: string;
  width?: number;
  height?: number;
  source: ImageSource;
  title?: string;
  author?: string;
  attribution?: string;
}

export interface ImageSearchRequest {
  project_id: string;
  query: string;
  source?: ImageSource;
  num_results?: number;
}

export interface ImageGenerateRequest {
  project_id: string;
  prompt: string;
  negative_prompt?: string;
  width?: number;
  height?: number;
  steps?: number;
  cfg?: number;
  sampler_name?: string;
  seed?: number;
}

export interface SelectImagesRequest {
  project_id: string;
  images: ImageItem[];
  mark_as_selected?: boolean;
}

export interface ImageSearchResponse {
  success: boolean;
  results: ImageSearchResult[];
}

export interface ImageGenerateResponse {
  success: boolean;
  image?: ImageItem;
}

export interface ImagesResponse {
  success: boolean;
  images: ImageItem[];
}
