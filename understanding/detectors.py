"""
Detectors — 字段/资源/翻页/链接检测器（Stub）

当前所有实现均为空实现（Stub）。
所有识别逻辑将在后续 Milestone 中实现。
"""

from __future__ import annotations

from understanding.models import (
    FieldInfo,
    PaginationInfo,
    PaginationType,
    ResourceInfo,
    LinkInfo,
    LinkTarget,
    Confidence,
)
from understanding.base import FieldDetector, PaginationDetector, ResourceDetector


class StubFieldDetector(FieldDetector):
    """字段检测器 (Runtime)

    基于 HTML DOM 分析检测字段。
    通过 class 名称、标签和文本内容匹配用户请求的字段。
    """

    name = "runtime_field_detector"
    description = "基于 HTML DOM 的字段检测器"

    # 常见字段名到 HTML class 关键词的映射
    FIELD_PATTERNS: dict[str, list[tuple[str, str]]] = {
        "标题": [("h1", "title"), ("h2", "title"), ("h1", "heading"), ("h2", ""), ("h1", "")],
        "价格": [("span", "price"), ("div", "price"), ("span", "sale-price"), ("span", "amount")],
        "销量": [("span", "sale"), ("span", "sold"), ("span", "sales-count"), ("div", "sales")],
        "评分": [("span", "rating"), ("div", "rating"), ("span", "star"), ("div", "score")],
        "描述": [("p", "desc"), ("div", "desc"), ("p", "description"), ("div", "summary")],
        "作者": [("a", "author"), ("span", "author"), ("span", "writer"), ("a", "nickname")],
        "日期": [("span", "date"), ("time", ""), ("span", "time"), ("span", "create-time")],
        "店铺名": [("a", "shop"), ("span", "shop"), ("div", "shop-name"), ("span", "store")],
        "图片": [("img", "cover"), ("img", "thumb"), ("img", "main-img"), ("div", "image")],
        "链接": [("a", "link"), ("a", "url"), ("a", "")],
    }

    async def detect_fields(
        self,
        url: str,
        user_fields: list[str],
        html: str = "",
    ) -> list[FieldInfo]:
        if not html:
            import requests as req
            try:
                resp = req.get(url, timeout=15, headers={
                    "User-Agent": "Mozilla/5.0 (compatible; UniversalCrawler/2.0)"
                })
                resp.raise_for_status()
                html = resp.text
            except Exception:
                return []

        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        results: list[FieldInfo] = []

        for field_name in user_fields:
            patterns = self.FIELD_PATTERNS.get(field_name, [])
            best_selector = ""
            best_confidence = 0.0
            sample_value = ""
            matched = False

            for tag, class_keyword in patterns:
                if class_keyword:
                    elements = soup.find_all(tag, class_=lambda c: c and class_keyword in " ".join(c).lower() if c else False)
                else:
                    elements = soup.find_all(tag)
                for el in elements:
                    text = el.get_text(strip=True)
                    if text and len(text) < 500:
                        # Build selector
                        el_id = el.get("id", "")
                        el_classes = el.get("class", [])
                        if el_id:
                            best_selector = f"#{el_id}"
                        elif el_classes:
                            best_selector = f"{tag}.{'.'.join(el_classes[:2])}"
                        else:
                            best_selector = tag
                        best_confidence = 0.7 if tag in ("h1", "h2") else 0.5
                        sample_value = text[:200]
                        matched = True
                        break
                if matched:
                    break

            results.append(FieldInfo(
                semantic_name=field_name,
                selector=best_selector,
                selector_type="css",
                confidence=Confidence(value=best_confidence),
                sample_value=sample_value,
            ))

        return results


class StubPaginationDetector(PaginationDetector):
    """翻页检测器 (Runtime)

    基于 HTML DOM 分析检测翻页方式。
    支持检测 URL 参数翻页和"下一页"点击翻页。
    """

    name = "runtime_pagination_detector"
    description = "基于 HTML DOM 的翻页检测器"

    async def detect_pagination(
        self,
        url: str,
        html: str = "",
    ) -> PaginationInfo:
        if not html:
            return PaginationInfo(type=PaginationType.NONE, confidence=Confidence.none())

        from bs4 import BeautifulSoup
        import re
        soup = BeautifulSoup(html, "lxml")

        # 1. Check for "下一页" / "next" buttons
        next_texts = ["下一页", "下一頁", "next", "›", "»", "后页"]
        for tag in ["a", "span", "button", "li"]:
            for el in soup.find_all(tag):
                text = el.get_text(strip=True).lower()
                if any(nt in text for nt in ["next", "下一页", "下一頁"]):
                    classes = el.get("class", [])
                    sel = f"{tag}.{'.'.join(classes[:2])}" if classes else tag
                    return PaginationInfo(
                        type=PaginationType.CLICK_NEXT,
                        confidence=Confidence(value=0.8),
                        next_button_selector=sel,
                        max_pages=10,
                    )

        # 2. Check for page number links
        page_links = []
        for a in soup.find_all("a", href=True):
            text = a.get_text(strip=True)
            if text.isdigit():
                page_links.append(int(text))
        if page_links:
            max_page = max(page_links)
            return PaginationInfo(
                type=PaginationType.URL_PARAMS,
                confidence=Confidence(value=0.6),
                param_name="page",
                max_pages=max_page,
            )

        # 3. Check URL for page parameter
        if "page=" in url or "p=" in url or "offset=" in url:
            param = "page" if "page=" in url else ("p" if "p=" in url else "offset")
            return PaginationInfo(
                type=PaginationType.URL_PARAMS,
                confidence=Confidence(value=0.5),
                param_name=param,
                max_pages=10,
            )

        return PaginationInfo(type=PaginationType.NONE, confidence=Confidence.none())


class StubResourceDetector(ResourceDetector):
    """资源检测器（Stub）

    当前始终返回空列表。
    """

    name = "stub_resource_detector"
    description = "资源检测器（Stub）"

    async def detect_resources(
        self,
        url: str,
        html: str = "",
    ) -> list[ResourceInfo]:
        """Stub: 始终返回空列表

        Args:
            url: 页面 URL
            html: 页面 HTML 内容（可选）

        Returns:
            空列表
        """
        return []


# 默认检测器实例
DEFAULT_FIELD_DETECTOR: FieldDetector = StubFieldDetector()
DEFAULT_PAGINATION_DETECTOR: PaginationDetector = StubPaginationDetector()
DEFAULT_RESOURCE_DETECTOR: ResourceDetector = StubResourceDetector()
