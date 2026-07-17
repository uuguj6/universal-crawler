"""
Understanding Engine — Page Understanding Engine 入口

Understanding Engine 是 Workflow 获取页面知识的唯一途径。
Workflow 不得直接读取 DOM。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from understanding.models import (
    PageKnowledge,
    UnderstandingResult,
    UnderstandingMetadata,
    PageType,
    ListType,
    Confidence,
    FieldInfo,
    PaginationInfo,
    PaginationType,
    ResourceInfo,
    LinkInfo,
    LinkTarget,
)
from understanding.base import (
    BaseUnderstanding,
    PageClassifier,
    FieldDetector,
    PaginationDetector,
    ResourceDetector,
)
from understanding.classifier import DEFAULT_CLASSIFIER
from understanding.detectors import (
    DEFAULT_FIELD_DETECTOR,
    DEFAULT_PAGINATION_DETECTOR,
    DEFAULT_RESOURCE_DETECTOR,
)


class UnderstandingEngine(BaseUnderstanding):
    """Understanding Engine

    负责分析页面并输出 PageKnowledge。
    Workflow 通过此接口获取页面知识。
    """

    name = "understanding_engine"
    description = "页面理解引擎"

    def __init__(
        self,
        classifier: Optional[PageClassifier] = None,
        field_detector: Optional[FieldDetector] = None,
        pagination_detector: Optional[PaginationDetector] = None,
        resource_detector: Optional[ResourceDetector] = None,
    ) -> None:
        self._classifier = classifier or DEFAULT_CLASSIFIER
        self._field_detector = field_detector or DEFAULT_FIELD_DETECTOR
        self._pagination_detector = pagination_detector or DEFAULT_PAGINATION_DETECTOR
        self._resource_detector = resource_detector or DEFAULT_RESOURCE_DETECTOR

    @property
    def classifier(self) -> PageClassifier:
        return self._classifier

    @property
    def field_detector(self) -> FieldDetector:
        return self._field_detector

    @property
    def pagination_detector(self) -> PaginationDetector:
        return self._pagination_detector

    @property
    def resource_detector(self) -> ResourceDetector:
        return self._resource_detector

    async def analyze(
        self,
        url: str,
        user_fields: Optional[list[str]] = None,
        html: Optional[str] = None,
    ) -> UnderstandingResult:
        started_at = datetime.now()

        if not await self.validate_url(url):
            return UnderstandingResult.failed(
                error=f"无效的 URL: {url}",
                url=url,
            )

        await self.on_start(url)

        try:
            knowledge = await self._build_knowledge(url, user_fields or [], html)
            await self.on_complete(UnderstandingResult.ok(knowledge))

            completed_at = datetime.now()
            delta = (completed_at - started_at).total_seconds() * 1000
            knowledge.metadata.completed_at = completed_at
            knowledge.metadata.duration_ms = delta

            return UnderstandingResult.ok(knowledge)

        except Exception as e:
            await self.on_error(url, e)
            return UnderstandingResult.failed(error=str(e), url=url)

    async def _build_knowledge(
        self,
        url: str,
        user_fields: list[str],
        html: Optional[str] = None,
    ) -> PageKnowledge:
        """Build PageKnowledge by fetching HTML and calling detectors.
        
        If html parameter is provided, reuse it instead of fetching again.
        This avoids redundant HTTP requests when Workflow already fetched the page.
        """
        from bs4 import BeautifulSoup

        knowledge = PageKnowledge(
            metadata=UnderstandingMetadata(url=url, started_at=datetime.now()),
        )

        # Reuse pre-fetched HTML or fetch it
        if html is None:
            import requests as req
            try:
                resp = req.get(url, timeout=15, headers={
                    "User-Agent": "Mozilla/5.0 (compatible; UniversalCrawler/2.0)"
                })
                resp.raise_for_status()
                if resp.encoding and resp.encoding.lower() != "utf-8":
                    resp.encoding = resp.apparent_encoding or "utf-8"
                html = resp.text
            except Exception as e:
                knowledge.metadata.dom_size = 0
                return knowledge
        knowledge.metadata.dom_size = len(html)

        soup = BeautifulSoup(html, "lxml")

        # Extract page title
        if soup.title:
            knowledge.metadata.page_title = soup.title.get_text(strip=True)

        # 1. Classify page type
        page_type, type_confidence = await self._classifier.classify(url, html)
        knowledge.page_type = page_type
        knowledge.page_type_confidence = type_confidence

        # 2. Detect list structure
        list_items = soup.find_all("li")
        if list_items:
            knowledge.has_list = True
            knowledge.item_count = len(list_items)
            knowledge.item_selector = "li"
            knowledge.list_type = ListType.LIST

            # Try to find parent container
            parent = list_items[0].parent if list_items else None
            if parent and parent.name:
                pid = parent.get("id", "")
                pclasses = parent.get("class", [])
                if pid:
                    knowledge.item_selector = f"#{pid} > li"
                elif pclasses:
                    knowledge.item_selector = f"{parent.name}.{'.'.join(pclasses[:2])} > li"

        # 3. Detect fields
        if user_fields:
            knowledge.detected_fields = await self._field_detector.detect_fields(url, user_fields, html)

        # 4. Detect pagination
        knowledge.pagination = await self._pagination_detector.detect_pagination(url, html)

        # 5. Detect links
        body = soup.find("body")
        if body:
            all_links = body.find_all("a", href=True)
            if all_links:
                sample = all_links[0].get("href", "") if all_links else ""
                knowledge.links.append(LinkInfo(
                    pattern=sample[:50] + "..." if len(sample) > 50 else sample,
                    count=len(all_links),
                    sample=sample,
                    leads_to=LinkTarget.OTHER,
                ))

        # Detect resources (scripts, images)
        for script in soup.find_all("script", src=True):
            rtype = "script"
            knowledge.resources.append(ResourceInfo(
                type=rtype,
                url=script["src"],
                purpose="page script",
            ))

        return knowledge


def create_default_engine() -> UnderstandingEngine:
    return UnderstandingEngine()
