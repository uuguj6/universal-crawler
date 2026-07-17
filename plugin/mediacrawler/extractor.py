"""
MediaCrawler Field Extractor — 字段提取引擎

从 HTML 中提取结构化字段，支持以下策略（按优先级）:
  1. 精确选择器匹配（CSS/XPath/Regex/JSONPath）
  2. 同义词模糊匹配（SynonymMap）
  3. 兜底启发式提取

从 plugin/mediacrawler/adapter.py:_extract_field() 提取并增强。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


# 同义词映射表: 字段名 → CSS 选择器候选列表
SYNONYM_MAP: dict[str, list[str]] = {
    # 通用
    "title": ["h1", "h2", ".title", ".heading", ".subject", ".name"],
    "author": [".author", ".writer", ".creator", ".by", ".nickname"],
    "price": [".price", ".sale-price", ".amount", ".cost", ".current-price", ".discount-price"],
    "sales": [".sales", ".sold", ".sell-count", ".sale-count", ".volume"],
    "rating": [".rating", ".star", ".score", ".review-score", ".rate"],
    "description": [".desc", ".description", ".summary", ".intro", ".content", ".text"],
    "date": [".date", ".time", ".create-time", ".pub-date", ".publish-time"],
    "shop": [".shop", ".shop-name", ".store", ".store-name"],
    "image": ["img.cover", "img.thumb", ".image img", ".cover img"],
    "link": ["a.link", ".url a", "a[href]"],

    # 中文
    "标题": ["h1", "h2", ".title", ".heading", ".subject", ".name"],
    "标题": ["h1", "h2", ".title", ".heading", ".subject", ".name"],
    "作者": [".author", ".writer", ".creator", ".by", ".nickname"],
    "价格": [".price", ".sale-price", ".amount", ".cost", ".current-price"],
    "销量": [".sales", ".sold", ".sell-count", ".sale-count"],
    "评分": [".rating", ".star", ".score", ".review-score"],
    "描述": [".desc", ".description", ".summary", ".intro", ".content"],
    "日期": [".date", ".time", ".create-time", ".pub-date"],
    "店铺": [".shop", ".shop-name", ".store", ".store-name"],
    "图片": ["img.cover", "img.thumb", ".image img"],
    "链接": ["a.link", ".url a", "a[href]"],

    # 社交媒体
    "点赞": [".like", ".likes", ".like-count", ".digg", ".digg-count", ".vote"],
    "点赞数": [".like", ".likes", ".like-count", ".digg", ".digg-count"],
    "收藏": [".collect", ".collects", ".collect-count", ".favorite", ".fav", ".bookmark"],
    "收藏数": [".collect", ".collects", ".collect-count", ".favorite"],
    "评论": [".comment", ".comments", ".comment-count", ".reply", ".reply-count"],
    "评论数": [".comment", ".comments", ".comment-count", ".reply"],
    "发布时间": [".time", ".date", ".pub-date", ".publish-time", ".create-time"],
    "正文": [".content", ".article", ".post", ".text", ".desc", ".description"],
    "作者ID": [".user-id", ".author-id", ".uid", ".user_id"],
    "头像": [".avatar", ".user-avatar img", ".profile img"],

    # 英文社交媒体
    "quote": [".text", ".quote", ".content", ".title"],
    "likes": [".like", ".likes", ".like-count", ".digg", ".vote"],
    "collects": [".collect", ".collects", ".favorite", ".bookmark"],

    # 电商
    "月销量": [".month-sales", ".sales-month", ".sold-30"],
    "店铺名": [".shop", ".shop-name", ".store", ".store-name", ".seller"],
    "原价": [".original-price", ".old-price", ".origin-price"],
    "折扣价": [".discount-price", ".sale-price", ".now-price"],
}

# 所有同义词的平铺列表（用于直接匹配）
ALL_SYNONYM_KEYS = set(SYNONYM_MAP.keys())


@dataclass
class ExtractionResult:
    """字段提取结果"""
    value: str = ""
    method: str = ""             # synonym / exact / fallback / empty
    selector: str = ""           # 匹配的选择器
    confidence: float = 0.0      # 0.0 - 1.0


@dataclass
class ExtractedRow:
    """单行提取结果"""
    fields: dict[str, ExtractionResult] = field(default_factory=dict)

    def to_dict(self) -> dict[str, str]:
        return {k: v.value for k, v in self.fields.items()}


class FieldExtractor:
    """字段提取引擎

    从 HTML 中提取结构化字段。
    支持同义词映射、模糊匹配、兜底提取。
    """

    def __init__(self, synonym_map: dict[str, list[str]] | None = None):
        self._synonym_map = synonym_map or SYNONYM_MAP

    def extract_fields(
        self,
        soup: Any,
        field_names: list[str],
    ) -> ExtractedRow:
        """从 BeautifulSoup 对象中提取多个字段

        Args:
            soup: BeautifulSoup 对象
            field_names: 字段名列表

        Returns:
            ExtractedRow 对象
        """
        row = ExtractedRow()
        for fn in field_names:
            result = self.extract_field(soup, fn)
            row.fields[fn] = result
        return row

    def extract_field(
        self,
        soup: Any,
        field_name: str,
    ) -> ExtractionResult:
        """提取单个字段

        策略优先级:
          1. 同义词映射匹配
          2. 字段名直接作为 CSS class 匹配
          3. 兜底: 查找所有长文本

        Args:
            soup: BeautifulSoup 对象
            field_name: 字段名

        Returns:
            ExtractionResult
        """
        fn_lower = field_name.lower().strip()

        # 策略 1: 同义词映射匹配
        result = self._try_synonym_match(soup, fn_lower)
        if result.confidence > 0.5:
            return result

        # 策略 2: 字段名直接作为 CSS class
        result = self._try_class_match(soup, fn_lower)
        if result.confidence > 0.3:
            return result

        # 策略 3: 兜底
        result = self._try_fallback(soup, fn_lower)
        return result

    def _try_synonym_match(
        self,
        soup: Any,
        field_name: str,
    ) -> ExtractionResult:
        """策略 1: 同义词映射匹配"""
        patterns: list[str] = []

        # 精确匹配
        if field_name in self._synonym_map:
            patterns = self._synonym_map[field_name]

        # 部分匹配（如 "标题" 匹配 "标题"）
        if not patterns:
            for key, selectors in self._synonym_map.items():
                if field_name in key or key in field_name:
                    patterns = selectors
                    break

        if not patterns:
            return ExtractionResult(method="synonym", confidence=0.0)

        for sel in patterns:
            result = self._try_css_selector(soup, sel)
            if result.confidence > 0:
                return result

        return ExtractionResult(method="synonym", confidence=0.0)

    def _try_class_match(
        self,
        soup: Any,
        field_name: str,
    ) -> ExtractionResult:
        """策略 2: 字段名直接作为 CSS class 匹配"""
        for tag in ["span", "div", "p", "h1", "h2", "h3", "a", "small", "li", "td"]:
            try:
                for el in soup.find_all(
                    tag,
                    class_=lambda c: c and field_name in " ".join(c).lower() if c else False,
                ):
                    t = el.get_text(strip=True)
                    if t and len(t) < 500:
                        return ExtractionResult(
                            value=t,
                            method="class_match",
                            selector=f"{tag}.{field_name}",
                            confidence=0.6,
                        )
            except Exception:
                continue
        return ExtractionResult(method="class_match", confidence=0.0)

    def _try_fallback(
        self,
        soup: Any,
        field_name: str,
    ) -> ExtractionResult:
        """策略 3: 兜底提取"""
        # 查找所有标签，取第一个有值的长文本
        for tag in ["span", "div", "p", "h1", "h2", "h3", "li", "td", "small"]:
            try:
                for el in soup.find_all(tag):
                    t = el.get_text(strip=True)
                    if t and 10 < len(t) < 200:
                        return ExtractionResult(
                            value=t,
                            method="fallback",
                            selector=f"any {tag}",
                            confidence=0.3,
                        )
            except Exception:
                continue
        return ExtractionResult(value="", method="empty", confidence=0.0)

    def _try_css_selector(
        self,
        soup: Any,
        selector: str,
    ) -> ExtractionResult:
        """尝试 CSS 选择器匹配"""
        # 处理带 class 前缀的 selector
        if selector.startswith("."):
            cls_name = selector[1:]
            # 尝试分割多层选择器
            parts = cls_name.split()
            if len(parts) > 1:
                # 如 "img.cover" → 查找 img 标签 class 含 cover
                tag_name = parts[0]
                cls_part = parts[1].lstrip(".")
                try:
                    for el in soup.find_all(tag_name, class_=lambda c: c and cls_part in " ".join(c).lower() if c else False):
                        t = el.get_text(strip=True)
                        if t and len(t) < 500:
                            return ExtractionResult(
                                value=t if tag_name != "img" else el.get("src", ""),
                                method="synonym",
                                selector=selector,
                                confidence=0.7,
                            )
                except Exception:
                    pass
            else:
                for tag in ["span", "div", "p", "h1", "h2", "h3", "a", "small", "li", "td"]:
                    try:
                        for el in soup.find_all(tag, class_=lambda c: c and cls_name in " ".join(c).lower() if c else False):
                            t = el.get_text(strip=True)
                            if t and len(t) < 500:
                                return ExtractionResult(
                                    value=t,
                                    method="synonym",
                                    selector=selector,
                                    confidence=0.7,
                                )
                    except Exception:
                        continue
            return ExtractionResult(method="synonym", selector=selector, confidence=0.0)

        # 纯标签选择器
        try:
            el = soup.find(selector)
            if el:
                t = el.get_text(strip=True)
                if t and len(t) < 500:
                    return ExtractionResult(
                        value=t,
                        method="synonym",
                        selector=selector,
                        confidence=0.65,
                    )
        except Exception:
            pass

        return ExtractionResult(method="synonym", selector=selector, confidence=0.0)

    def extract_image_urls(self, soup: Any) -> list[str]:
        """提取页面中所有图片 URL

        Args:
            soup: BeautifulSoup 对象

        Returns:
            图片 URL 列表
        """
        urls: list[str] = []
        try:
            for img in soup.find_all("img", src=True):
                s = img["src"]
                if isinstance(s, str) and s.startswith(("http://", "https://")):
                    urls.append(s)
        except Exception:
            pass
        return urls[:20]
