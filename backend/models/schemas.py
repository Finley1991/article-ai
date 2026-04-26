from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
import uuid


class ProjectStatus(str, Enum):
    TOPIC_SELECTION = "topic_selection"
    WRITING = "writing"
    REVIEWING = "reviewing"
    FORMATTING = "formatting"
    COMPLETED = "completed"


class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"


# ============== Settings Schemas ==============

class LLMConfig(BaseModel):
    provider: LLMProvider = LLMProvider.OLLAMA
    base_url: str = "http://localhost:11434"
    api_key: str = ""
    model: str = "qwen3.5:9b"
    proxy: Optional[str] = None


class ComfyUIProvider(str, Enum):
    LOCAL = "local"
    RUNNINGHUB = "runninghub"


class ComfyUINodeMappings(BaseModel):
    # 提示词相关
    positivePromptNodeId: Optional[str] = None
    positivePromptField: str = "text"

    negativePromptNodeId: Optional[str] = None
    negativePromptField: str = "text"

    # 尺寸相关
    widthNodeId: Optional[str] = None
    widthField: str = "width"

    heightNodeId: Optional[str] = None
    heightField: str = "height"

    # 采样相关
    samplerNodeId: Optional[str] = None
    samplerField: str = "sampler_name"
    stepsField: str = "steps"
    cfgField: str = "cfg"
    seedField: str = "seed"

    # 批次相关
    batchNodeId: Optional[str] = None
    batchSizeField: str = "batch_size"


class ComfyUIWorkflowParams(BaseModel):
    """工作流默认参数配置"""
    # 尺寸参数
    width: int = 1024
    height: int = 768

    # 采样参数
    steps: int = 9
    cfg: float = 1.0
    samplerName: Optional[str] = None  # None = 使用工作流原值
    seed: int = 0  # 0 = 随机

    # 批次参数
    batchSize: int = 1

    # 提示词参数
    positivePromptPrefix: str = ""
    positivePromptSuffix: str = ""
    negativePromptOverride: Optional[str] = None  # None = 不覆盖


class ComfyUIWorkflow(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    workflowJson: Dict[str, Any]
    nodeMappings: ComfyUINodeMappings = Field(default_factory=ComfyUINodeMappings)
    defaultParams: ComfyUIWorkflowParams = Field(default_factory=ComfyUIWorkflowParams)
    createdAt: datetime = Field(default_factory=datetime.now)


class ComfyUIConfig(BaseModel):
    provider: ComfyUIProvider = ComfyUIProvider.LOCAL
    base_url: str = "http://localhost:8188"
    api_key: Optional[str] = None
    workflow_id: Optional[str] = None
    activeWorkflowId: Optional[str] = None


class TavilyConfig(BaseModel):
    api_key: str = ""


class ImageAPIConfig(BaseModel):
    unsplash_access_key: str = ""
    pexels_api_key: str = ""


class Settings(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    comfyui: ComfyUIConfig = Field(default_factory=ComfyUIConfig)
    tavily: TavilyConfig = Field(default_factory=TavilyConfig)
    image_apis: ImageAPIConfig = Field(default_factory=ImageAPIConfig)


class TestConnectionRequest(BaseModel):
    config: LLMConfig


class TestConnectionResponse(BaseModel):
    success: bool
    message: str


# ============== Topic Schemas ==============

class RSSSource(BaseModel):
    id: str
    name: str
    url: str
    enabled: bool = True
    source_type: str = "rss"  # "rss", "hot_list", "custom"


class HotTrend(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    source: str
    url: Optional[str] = None
    score: Optional[float] = None
    description: Optional[str] = None
    published_at: Optional[datetime] = None


class TopicCandidate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    angle: str  # The angle/perspective for this topic
    appeal_score: float = 0.0  # 0-100, how appealing this topic is
    reason: str = ""  # Why this topic is good
    tags: List[str] = Field(default_factory=list)


class TopicAggregationRequest(BaseModel):
    sources: Optional[List[str]] = None  # List of source IDs to use, None = all enabled
    limit: int = 20  # Max trends per source


class TopicGenerationRequest(BaseModel):
    project_id: str
    user_input: str = ""  # User's keywords/interest direction
    trends: Optional[List[HotTrend]] = None  # Trends to use (if None, will aggregate)
    num_topics: int = 10  # Number of topics to generate
    style: Optional[str] = None  # Optional: "deep_analysis", "light_entertainment", "tutorial", etc.


class TopicSelectionRequest(BaseModel):
    project_id: str
    topic: TopicCandidate


# ============== Writing Schemas ==============

class PromptTemplate(BaseModel):
    id: str
    name: str
    description: str
    category: str  # "outline", "article", "title", "custom"
    content: str
    variables: List[str] = Field(default_factory=list)
    is_default: bool = False


class OutlineGenerateRequest(BaseModel):
    project_id: str
    topic: str
    style: Optional[str] = None  # "deep_analysis", "light_entertainment", etc.
    template_id: Optional[str] = None
    additional_context: Optional[str] = None


class ArticleGenerateRequest(BaseModel):
    project_id: str
    outline: str
    research_context: Optional[str] = None  # Confirmed research items as context
    style: Optional[str] = None
    template_id: Optional[str] = None


class TitleOptimizeRequest(BaseModel):
    project_id: str
    current_title: str
    content: str
    num_options: int = 5


class WritingStep(str, Enum):
    OUTLINE = "outline"
    ARTICLE = "article"
    TITLE = "title"
    COMPLETED = "completed"


# ============== Project Schemas ==============

class TopicInfo(BaseModel):
    title: str = ""
    description: str = ""
    source: Optional[str] = None
    score: Optional[float] = None


class ResearchItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    url: Optional[str] = None
    summary: str = ""
    content: str = ""
    confirmed: bool = False


class SearchResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    url: str
    snippet: str  # Preview snippet from search
    source: str   # "tavily", "bing", etc.
    score: Optional[float] = None
    raw_content: Optional[str] = None  # Full content if available


class SearchRequest(BaseModel):
    project_id: str
    query: str
    num_results: int = 15  # Default: 10-20 results


class SummarizeRequest(BaseModel):
    project_id: str
    search_results: List[SearchResult]


class ConfirmResearchRequest(BaseModel):
    project_id: str
    research_items: List[ResearchItem]


class ImageSource(str, Enum):
    """图片来源枚举"""
    TAVILY = "tavily"
    UNSPLASH = "unsplash"
    PEXELS = "pexels"
    COMFYUI = "comfyui"


class ImageSearchResult(BaseModel):
    """图片搜索结果（临时结果，未保存到项目）"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str
    thumbnail_url: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    source: ImageSource
    title: Optional[str] = None
    author: Optional[str] = None
    attribution: Optional[str] = None  # Unsplash/Pexels 署名


class ReviewDimension(str, Enum):
    """评分维度枚举"""
    TITLE = "title"
    STRUCTURE = "structure"
    LOGIC = "logic"
    READABILITY = "readability"
    INNOVATION = "innovation"
    INFORMATIVENESS = "informativeness"
    TIMELINESS = "timeliness"
    PRACTICALITY = "practicality"
    APPEAL = "appeal"
    RESONANCE = "resonance"
    TITLE_CTR = "title_ctr"


class DimensionScore(BaseModel):
    """单个维度评分"""
    dimension: ReviewDimension
    score: int  # 1-5 星
    comment: str  # 简短评价


class ContentVersion(BaseModel):
    """文章内容版本"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    version_type: str  # "original", "reviewed", "user_edited"
    created_at: datetime = Field(default_factory=datetime.now)
    description: str = ""  # 版本说明，如"AI 润色版"


class ImageItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str = ""
    local_path: Optional[str] = None
    source: str = ""  # "tavily", "unsplash", "pexels", "comfyui"
    prompt: Optional[str] = None
    selected: bool = False


class ReviewScore(BaseModel):
    """审稿评分"""
    overall_score: int  # 1-5 星，总体评分
    dimension_scores: List[DimensionScore]  # 各维度详细评分
    suggestions: List[str] = Field(default_factory=list)  # 改进建议
    reviewed_at: Optional[datetime] = None


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    status: ProjectStatus = ProjectStatus.TOPIC_SELECTION
    topic: TopicInfo = Field(default_factory=TopicInfo)
    content: str = ""  # Markdown content
    outline: str = ""  # Article outline
    research: List[ResearchItem] = Field(default_factory=list)
    images: List[ImageItem] = Field(default_factory=list)
    review: Optional[ReviewScore] = None
    content_versions: List[ContentVersion] = Field(default_factory=list)
    current_version_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ProjectCreate(BaseModel):
    title: str


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[ProjectStatus] = None
    topic: Optional[TopicInfo] = None
    content: Optional[str] = None
    outline: Optional[str] = None
    research: Optional[List[ResearchItem]] = None
    images: Optional[List[ImageItem]] = None
    review: Optional[ReviewScore] = None


# ============== Image Schemas ==============

class ImageSearchRequest(BaseModel):
    """图片搜索请求"""
    project_id: str
    query: str
    source: ImageSource = ImageSource.TAVILY
    num_results: int = 20


class ImageGenerateRequest(BaseModel):
    """图片生成请求"""
    project_id: str
    prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    steps: int = 30
    cfg: float = 7.0
    sampler_name: Optional[str] = None
    seed: int = 0


class SelectImagesRequest(BaseModel):
    """选择/保存图片请求"""
    project_id: str
    images: List[ImageItem]
    mark_as_selected: bool = True  # true=设为精选, false=仅保存


class ImageSearchResponse(BaseModel):
    """图片搜索响应"""
    success: bool
    results: List[ImageSearchResult]


class ImageGenerateResponse(BaseModel):
    """图片生成响应"""
    success: bool
    image: Optional[ImageItem] = None


class ImagesResponse(BaseModel):
    """获取项目图片响应"""
    success: bool
    images: List[ImageItem]


# ============== Review Schemas ==============

class ReviewScoreRequest(BaseModel):
    """AI 评分请求"""
    project_id: str


class ReviewPolishRequest(BaseModel):
    """AI 润色请求"""
    project_id: str


class VersionSwitchRequest(BaseModel):
    """切换版本请求"""
    version_id: str


class ReviewCompleteRequest(BaseModel):
    """完成审稿请求"""
    project_id: str


class ReviewScoreResponse(BaseModel):
    """AI 评分响应"""
    success: bool
    review: ReviewScore


class ReviewPolishResponse(BaseModel):
    """AI 润色响应"""
    success: bool
    project: Project


class VersionsResponse(BaseModel):
    """获取版本列表响应"""
    success: bool
    versions: List[ContentVersion]


# ============== Prompt Management Schemas ==============

class PromptCreate(BaseModel):
    """创建提示词请求"""
    name: str
    description: str
    category: str
    content: str


class PromptUpdate(BaseModel):
    """更新提示词请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None


class PromptsResponse(BaseModel):
    """获取提示词列表响应"""
    success: bool
    templates: List[PromptTemplate]


class PromptResponse(BaseModel):
    """获取单个提示词响应"""
    success: bool
    template: Optional[PromptTemplate] = None


# ============== Lazy Writer Schemas ==============

class LazyWriteStatus(str, Enum):
    """懒人写文状态枚举"""
    CREATING_PROJECT = "creating_project"
    SEARCHING = "searching"
    GENERATING_ARTICLE = "generating_article"
    GENERATING_IMAGES = "generating_images"
    INSERTING_IMAGES = "inserting_images"
    COMPLETED = "completed"
    FAILED = "failed"


class LazyWriteRequest(BaseModel):
    """懒人写文启动请求"""
    topic: str
    template_id: Optional[str] = None
    custom_prompt: Optional[str] = None


class LazyWriteStatusResponse(BaseModel):
    """懒人写文状态响应"""
    task_id: Optional[str] = None
    status: LazyWriteStatus
    message: str
    progress: int  # 0-100
    project_id: Optional[str] = None
    error: Optional[str] = None


class LazyWriteTask(BaseModel):
    """懒人写文任务（内存存储）"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: LazyWriteStatus = LazyWriteStatus.CREATING_PROJECT
    message: str = "正在创建项目..."
    progress: int = 0
    project_id: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


# ============== ComfyUI Workflow Management Schemas ==============

class CreateComfyUIWorkflowRequest(BaseModel):
    name: str
    workflowJson: Dict[str, Any]


class UpdateComfyUIWorkflowRequest(BaseModel):
    name: Optional[str] = None
    nodeMappings: Optional[ComfyUINodeMappings] = None
    defaultParams: Optional[ComfyUIWorkflowParams] = None


class SetActiveWorkflowRequest(BaseModel):
    workflowId: str


class ComfyUINodeInfo(BaseModel):
    id: str
    classType: str
    title: Optional[str] = None
    fields: List[str]
