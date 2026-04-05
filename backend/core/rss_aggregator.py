"""
RSS and Hot Trend Aggregator
Aggregates trends from various RSS feeds and hot lists
"""
import feedparser
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import re
import html

from models.schemas import RSSSource, HotTrend


def clean_html(raw_html: str) -> str:
    """Clean HTML tags from text"""
    # First unescape HTML entities
    clean_text = html.unescape(raw_html)
    # Then remove HTML tags
    clean_text = re.sub(r'<[^>]+>', '', clean_text)
    # Remove extra whitespace
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    return clean_text


# Default RSS sources - popular Chinese tech/social hot lists
DEFAULT_SOURCES: List[RSSSource] = [
    RSSSource(
        id="36kr",
        name="36氪",
        url="https://36kr.com/feed",
        enabled=True,
        source_type="rss"
    ),
    RSSSource(
        id="infoq_cn",
        name="InfoQ 中国",
        url="https://www.infoq.cn/feed",
        enabled=True,
        source_type="rss"
    ),
    RSSSource(
        id="csdn_news",
        name="CSDN 资讯",
        url="https://rss.csdn.net/rss/csdnnews",
        enabled=True,
        source_type="rss"
    ),
    RSSSource(
        id="sspai",
        name="少数派",
        url="https://sspai.com/feed",
        enabled=True,
        source_type="rss"
    ),
    RSSSource(
        id="geekpark",
        name="极客公园",
        url="https://www.geekpark.net/rss",
        enabled=True,
        source_type="rss"
    ),
]


class RSSAggregator:
    def __init__(self):
        self._sources: Dict[str, RSSSource] = {s.id: s for s in DEFAULT_SOURCES}

    def get_sources(self) -> List[RSSSource]:
        """Get all available sources"""
        return list(self._sources.values())

    def get_source(self, source_id: str) -> Optional[RSSSource]:
        """Get a specific source by ID"""
        return self._sources.get(source_id)

    async def _parse_rss_feed(self, source: RSSSource) -> List[HotTrend]:
        """Parse a single RSS feed"""
        trends: List[HotTrend] = []

        try:
            # Use feedparser to parse the feed
            feed = feedparser.parse(source.url)

            # Check if feed is valid
            if feed.get('bozo', False):
                print(f"Warning: Feed {source.name} has parsing errors: {feed.get('bozo_exception', 'Unknown error')}")

            if not feed.entries:
                print(f"Warning: No entries found in feed {source.name}")
                return trends

            for entry in feed.entries[:20]:  # Limit to 20 entries
                # Parse published date if available
                published_at = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    try:
                        published_at = datetime(*entry.published_parsed[:6])
                    except (ValueError, TypeError):
                        pass
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    try:
                        published_at = datetime(*entry.updated_parsed[:6])
                    except (ValueError, TypeError):
                        pass

                # Get title
                title = getattr(entry, 'title', 'Untitled')
                title = clean_html(title)

                # Get description/summary
                description = ""
                if hasattr(entry, 'summary'):
                    description = entry.summary
                elif hasattr(entry, 'description'):
                    description = entry.description

                # Clean HTML from description
                if description:
                    description = clean_html(description)

                # Get URL
                url = getattr(entry, 'link', None)

                trend = HotTrend(
                    id=str(uuid.uuid4()),
                    title=title,
                    source=source.name,
                    url=url,
                    score=None,
                    description=description[:200] if description else None,
                    published_at=published_at
                )
                trends.append(trend)

        except Exception as e:
            print(f"Error parsing RSS feed {source.name}: {e}")
            import traceback
            traceback.print_exc()

        return trends

    async def _fetch_hot_list(self, source: RSSSource) -> List[HotTrend]:
        """Fetch from a hot list (non-RSS) - placeholder implementation"""
        # For now, return empty - these would need custom scrapers
        # In a real implementation, you'd add scrapers for each hot list
        return []

    async def aggregate_trends(
        self,
        source_ids: Optional[List[str]] = None,
        limit_per_source: int = 20
    ) -> List[HotTrend]:
        """
        Aggregate trends from multiple sources

        Args:
            source_ids: List of source IDs to use, None = all enabled sources
            limit_per_source: Maximum trends per source

        Returns:
            List of hot trends, sorted by relevance (newest first)
        """
        all_trends: List[HotTrend] = []

        # Determine which sources to use
        sources_to_use: List[RSSSource] = []
        if source_ids:
            for sid in source_ids:
                source = self._sources.get(sid)
                if source and source.enabled:
                    sources_to_use.append(source)
        else:
            sources_to_use = [s for s in self._sources.values() if s.enabled]

        # Fetch from all sources in parallel
        tasks = []
        for source in sources_to_use:
            if source.source_type == "rss":
                tasks.append(self._parse_rss_feed(source))
            else:
                tasks.append(self._fetch_hot_list(source))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        for result in results:
            if isinstance(result, list):
                all_trends.extend(result[:limit_per_source])

        # If no trends found, use fallback sample trends
        if not all_trends:
            print("No trends found from RSS sources, using fallback trends")
            all_trends = self._get_fallback_trends()

        # Sort by published date (newest first)
        all_trends.sort(
            key=lambda t: t.published_at or datetime.min,
            reverse=True
        )

        return all_trends

    def _get_fallback_trends(self) -> List[HotTrend]:
        """Get fallback sample trends when RSS sources are unavailable"""
        sample_topics = [
            ("AI 大模型应用落地指南", "探索如何在实际业务中有效应用大语言模型", "AI"),
            ("2024 年技术趋势展望", "回顾过去一年技术发展，展望新一年的技术方向", "科技"),
            ("远程办公最佳实践", "分享高效远程办公的经验和工具推荐", "职场"),
            ("产品经理思维模型", "介绍产品工作中常用的思维模型和方法论", "产品"),
            ("程序员副业指南", "探讨程序员如何开展副业和增加收入来源", "程序员"),
            ("内容创作方法论", "分享高质量内容创作的技巧和心得", "创作"),
            ("个人知识管理", "构建个人知识库的方法和工具推荐", "知识管理"),
            ("创业经验分享", "创业者的心路历程和经验教训总结", "创业"),
            ("技术写作技巧", "如何写出清晰易懂的技术文章和文档", "写作"),
            ("职业发展规划", "技术人员的职业发展路径和规划建议", "职业发展"),
        ]

        trends = []
        for i, (title, description, source) in enumerate(sample_topics):
            trend = HotTrend(
                id=str(uuid.uuid4()),
                title=title,
                source=source,
                url=None,
                score=None,
                description=description,
                published_at=datetime.now()
            )
            trends.append(trend)

        return trends


# Singleton instance
_aggregator: Optional[RSSAggregator] = None


def get_rss_aggregator() -> RSSAggregator:
    """Get the RSS aggregator singleton"""
    global _aggregator
    if _aggregator is None:
        _aggregator = RSSAggregator()
    return _aggregator
