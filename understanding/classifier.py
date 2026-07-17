"""
Page Classifier — 页面类型分类器（Stub）

当前实现为空实现（Stub）。
所有识别逻辑将在后续 Milestone 中实现。

职责（未来）:
    1. 基于 DOM 结构分析页面类型
    2. 检测列表结构
    3. 输出页面分类结果
"""

from __future__ import annotations

from understanding.models import (
    PageType,
    ListType,
    Confidence,
    UnderstandingMetadata,
)
from understanding.base import PageClassifier


class StubPageClassifier(PageClassifier):
    """页面类型分类器 (Runtime)

    基于 HTML DOM 结构和内容特征进行页面分类。
    使用规则引擎而非 AI。
    """

    name = "runtime_page_classifier"
    description = "基于 HTML DOM 的页面分类器"

    async def classify(self, url: str, html: str = "") -> tuple[PageType, Confidence]:
        if not html:
            # 从 URL 获取 HTML
            import requests as req
            try:
                resp = req.get(url, timeout=15, headers={
                    "User-Agent": "Mozilla/5.0 (compatible; UniversalCrawler/2.0)"
                })
                resp.raise_for_status()
                html = resp.text
            except Exception:
                return (PageType.UNKNOWN, Confidence.none())

        from bs4 import BeautifulSoup
        import re
        soup = BeautifulSoup(html, "lxml")

        title = (soup.title.get_text(strip=True) or "").lower() if soup.title else ""

        # Check for known page patterns in URL
        url_lower = url.lower()

        # 1. Search result page
        if any(k in url_lower for k in ["/search?", "s?q=", "/find?", "query=", "/s?", "kw="]):
            return (PageType.SEARCH_RESULT_LIST, Confidence(value=0.8))

        # 2. Rank list page
        if any(k in title for k in ["top", "排行榜", "排名", "榜单", "rank", "hot"]):
            return (PageType.RANK_LIST, Confidence(value=0.8))

        # 3. Category / list page with many links
        body = soup.find("body")
        if body:
            links = body.find_all("a", href=True)
            list_items = soup.find_all("li")
            if len(list_items) >= 5 or len(links) >= 20:
                return (PageType.CATEGORY_LIST, Confidence(value=0.7))

        # 4. List-like structure (ul/ol with many li)
        lists = soup.find_all(["ul", "ol"])
        for lst in lists:
            items = lst.find_all("li")
            if len(items) >= 5:
                return (PageType.SEARCH_RESULT_LIST, Confidence(value=0.6))

        # 5. Detail page: single h1, article, or product structure
        h1_count = len(soup.find_all("h1"))
        if h1_count == 1 and len(soup.find_all("h2")) <= 3:
            return (PageType.DETAIL_PAGE, Confidence(value=0.7))

        if soup.find("article"):
            return (PageType.DETAIL_PAGE, Confidence(value=0.6))

        # 6. Table data
        tables = soup.find_all("table")
        if len(tables) >= 2:
            return (PageType.TABLE_DATA, Confidence(value=0.7))

        # 7. API response
        if not html.strip().startswith("<"):
            try:
                import json
                json.loads(html)
                return (PageType.API_RESPONSE, Confidence(value=0.9))
            except (ValueError, TypeError):
                pass

        return (PageType.UNKNOWN, Confidence(value=0.2))


class RuleBasedPageClassifier(PageClassifier):
    """基于规则的页面分类器（Stub）

    未来将基于常见页面模式使用规则匹配。
    当前为空实现。
    """

    name = "rule_based_page_classifier"
    description = "基于规则的页面分类器（Stub）"

    async def classify(self, url: str, html: str = "") -> tuple[PageType, Confidence]:
        return (PageType.UNKNOWN, Confidence.none())


# 默认分类器实例
DEFAULT_CLASSIFIER: PageClassifier = StubPageClassifier()
