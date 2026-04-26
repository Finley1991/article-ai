"""
Lazy Writer Agent - 懒人一键写文协调器
"""
import re
import uuid
import logging
from typing import List, Tuple, Callable, Optional
from pathlib import Path
from datetime import datetime

from models.schemas import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    ProjectStatus,
    SearchResult,
    ResearchItem,
    ImageItem,
    LazyWriteStatus,
)
from core.llm_client import get_llm_client, Message
from core.search_provider import get_search_provider
from core.comfyui import get_comfyui_client
from core.prompt_manager import get_prompt_manager
from config import get_settings

logger = logging.getLogger(__name__)


class LazyWriterAgent:
    def __init__(self):
        self.settings = get_settings()
        self.search_provider = get_search_provider()
        self.prompt_manager = get_prompt_manager()

    @property
    def llm_client(self):
        return get_llm_client()

    @property
    def comfyui_client(self):
        return get_comfyui_client()

    def _load_project(self, project_id: str) -> Project:
        """加载项目"""
        from api.projects import _load_project
        return _load_project(project_id)

    def _save_project(self, project: Project) -> None:
        """保存项目"""
        from api.projects import _save_project
        _save_project(project)

    async def _create_project(self, topic: str) -> Project:
        """创建新项目"""
        project = Project(
            title=topic,
            status=ProjectStatus.TOPIC_SELECTION,
        )
        self._save_project(project)
        logger.info(f"Created project: {project.id}")
        return project

    async def _search_topic(self, topic: str) -> Tuple[List[SearchResult], List[str]]:
        """搜索主题相关内容"""
        # 文本搜索
        search_results = await self.search_provider.search(topic, num_results=10)
        logger.info(f"Found {len(search_results)} search results")

        # 图片搜索占位（Tavily 图片搜索需要单独实现，这里先返回空列表）
        image_urls = []

        return search_results, image_urls

    async def _save_search_results(
        self,
        project_id: str,
        search_results: List[SearchResult],
        image_urls: List[str]
    ) -> None:
        """保存搜索结果到项目"""
        project = self._load_project(project_id)

        # 将搜索结果转换为 ResearchItem
        for result in search_results:
            research_item = ResearchItem(
                id=str(uuid.uuid4()),
                title=result.title,
                url=result.url,
                summary=result.snippet,
                content=result.snippet,
                confirmed=True
            )
            project.research.append(research_item)

        project.updated_at = datetime.now()
        self._save_project(project)
        logger.info(f"Saved {len(search_results)} research items to project {project_id}")

    async def _generate_article(
        self,
        topic: str,
        search_results: List[SearchResult],
        template_id: Optional[str] = None,
        custom_prompt: Optional[str] = None
    ) -> str:
        """使用 LLM 生成文章"""
        # 格式化搜索结果
        search_text = "\n\n".join([
            f"【{i+1}】{result.title}\n{result.snippet}\nURL: {result.url}"
            for i, result in enumerate(search_results)
        ])

        # 构建提示词
        if custom_prompt:
            prompt_template = custom_prompt
        elif template_id:
            template = self.prompt_manager.get_template(template_id)
            if template:
                prompt_template = template.content
            else:
                template = self.prompt_manager.get_template("default_lazy_writer")
                prompt_template = template.content if template else ""
        else:
            template = self.prompt_manager.get_template("default_lazy_writer")
            prompt_template = template.content if template else ""

        # 替换变量 - 使用安全的方式，提供所有可能的变量
        from string import Formatter

        # 准备所有可能用到的变量
        variables = {
            "topic": topic,
            "search_results": search_text,
            "research_context": search_text,  # 兼容 article 模板
            "outline": "",  # 兼容 article 模板
            "style": "deep_analysis",  # 兼容 article 模板
        }

        # 安全格式化：只替换模板中实际存在的变量
        formatter = Formatter()
        prompt = prompt_template
        for literal_text, field_name, format_spec, conversion in formatter.parse(prompt_template):
            if field_name and field_name in variables:
                prompt = prompt.replace(f"{{{field_name}}}", str(variables[field_name]))

        messages = [
            Message(role="system", content="你是一位专业的微信公众号文章写作专家。"),
            Message(role="user", content=prompt)
        ]

        logger.info("Generating article with LLM...")
        article = await self.llm_client.chat(messages, temperature=0.7)
        logger.info(f"Article generated, length: {len(article)} characters")

        return article

    def _extract_img_prompts(self, article_content: str) -> List[Tuple[int, str]]:
        """从文章中提取 IMG_PROMPT 标签"""
        pattern = r'\[\[IMG_PROMPT:\s*(.*?)\s*\]\]'
        matches = list(re.finditer(pattern, article_content))

        prompts = []
        for match in matches:
            prompts.append((match.start(), match.group(1)))

        logger.info(f"Extracted {len(prompts)} image prompts from article (article length: {len(article_content)})")
        if len(prompts) == 0:
            logger.warning("No [[IMG_PROMPT]] tags found in article!")
            # Print first 500 chars to debug
            logger.debug(f"Article preview: {article_content[:500]}...")
        return prompts

    async def _generate_images(
        self,
        img_prompts: List[Tuple[int, str]],
        status_callback: Callable[[LazyWriteStatus, str, int], None]
    ) -> List[Tuple[int, ImageItem]]:
        """生成图片"""
        images = []
        total = len(img_prompts)

        logger.info(f"Starting image generation with ComfyUI provider: {self.comfyui_client.provider}")

        for i, (position, prompt) in enumerate(img_prompts):
            progress = 60 + int((i / total) * 25)
            status_callback(
                LazyWriteStatus.GENERATING_IMAGES,
                f"正在生成第 {i+1}/{total} 张图片...",
                progress
            )

            logger.info(f"Generating image {i+1}/{total} with prompt: {prompt}")
            try:
                # 生成图片
                img_data = await self.comfyui_client.generate_image(
                    prompt=prompt,
                    width=1024,
                    height=768,
                    steps=9,
                    cfg=1.0,
                    sampler_name="euler",
                    seed=0
                )

                if img_data:
                    # 保存图片
                    images_path = self.settings.data_dir / "images"
                    images_path.mkdir(parents=True, exist_ok=True)

                    img_id = str(uuid.uuid4())
                    img_filename = f"{img_id}.png"
                    img_path = images_path / img_filename

                    with open(img_path, "wb") as f:
                        f.write(img_data)

                    # 创建 ImageItem
                    image_item = ImageItem(
                        id=img_id,
                        url=f"/api/images/static/{img_filename}",
                        local_path=str(img_path),
                        source="comfyui",
                        prompt=prompt,
                        selected=True
                    )
                    images.append((position, image_item))
                    logger.info(f"Generated image {i+1}/{total}: {img_id}")
                else:
                    logger.warning(f"Failed to generate image for prompt: {prompt}")
            except Exception as e:
                logger.error(f"Error generating image {i+1}: {e}")

        return images

    def _insert_images(
        self,
        article_content: str,
        images: List[Tuple[int, ImageItem]]
    ) -> str:
        """将图片插入文章"""
        # 按位置倒序处理，避免插入影响后续位置
        sorted_images = sorted(images, key=lambda x: x[0], reverse=True)

        result = article_content
        pattern = r'\[\[IMG_PROMPT:\s*.*?\s*\]\]'

        for position, image_item in sorted_images:
            # 构建 Markdown 图片语法
            img_markdown = f"\n\n![{image_item.prompt}]({image_item.url})\n\n"

            # 替换标签
            # 先找到匹配的标签
            matches = list(re.finditer(pattern, result))
            # 找到最接近 position 的匹配
            best_match = None
            for match in matches:
                if best_match is None or abs(match.start() - position) < abs(best_match.start() - position):
                    best_match = match

            if best_match:
                result = result[:best_match.start()] + img_markdown + result[best_match.end():]

        logger.info("Images inserted into article")
        return result

    async def run_full_flow(
        self,
        topic: str,
        task_id: str,
        status_callback: Callable[[LazyWriteStatus, str, int], None],
        template_id: Optional[str] = None,
        custom_prompt: Optional[str] = None
    ) -> Project:
        """执行完整流程"""
        try:
            # 步骤1: 创建项目
            status_callback(LazyWriteStatus.CREATING_PROJECT, "正在创建项目...", 5)
            project = await self._create_project(topic)

            # 步骤2: Tavily 搜索
            status_callback(LazyWriteStatus.SEARCHING, "正在搜索资料...", 15)
            search_results, image_urls = await self._search_topic(topic)
            await self._save_search_results(project.id, search_results, image_urls)

            # 步骤3: 生成文章（带 [[IMG_PROMPT:]] 标签）
            status_callback(LazyWriteStatus.GENERATING_ARTICLE, "正在生成文章...", 40)
            article_content = await self._generate_article(
                topic,
                search_results,
                template_id,
                custom_prompt
            )

            project = self._load_project(project.id)
            project.content = article_content
            project.status = ProjectStatus.WRITING
            project.updated_at = datetime.now()
            self._save_project(project)

            # 步骤4: 提取 IMG_PROMPT 并生成图片
            status_callback(LazyWriteStatus.GENERATING_IMAGES, "正在生成图片...", 60)
            img_prompts_with_pos = self._extract_img_prompts(article_content)
            images_with_pos = await self._generate_images(img_prompts_with_pos, status_callback)

            # 步骤5: 替换标签为实际图片 Markdown
            status_callback(LazyWriteStatus.INSERTING_IMAGES, "正在插入图片...", 90)
            final_content = self._insert_images(article_content, images_with_pos)

            # 保存图片和最终文章
            project = self._load_project(project.id)
            project.content = final_content
            project.images = [img for _, img in images_with_pos]
            project.status = ProjectStatus.COMPLETED
            project.updated_at = datetime.now()
            self._save_project(project)

            status_callback(LazyWriteStatus.COMPLETED, "完成！", 100)
            return project

        except Exception as e:
            logger.error(f"Error in lazy writer flow: {e}")
            import traceback
            traceback.print_exc()
            raise


# Singleton instance
_lazy_writer_agent: Optional[LazyWriterAgent] = None


def get_lazy_writer_agent() -> LazyWriterAgent:
    """获取 LazyWriterAgent 单例"""
    global _lazy_writer_agent
    if _lazy_writer_agent is None:
        _lazy_writer_agent = LazyWriterAgent()
    return _lazy_writer_agent
