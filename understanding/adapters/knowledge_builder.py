"""
Knowledge Builder — DOM 树 → PageKnowledge 转换器

负责将 V1 Analyzer 输出的 DOM 树结构转换为 V2 的 PageKnowledge。
所有转换逻辑在此集中，不修改 Analyzer。

当前实现为规则基础版（Stub），仅做结构转换。
复杂算法在后续 Milestone 中实现。

DOM 节点结构（来自 scripts/analyzer.py）:
    {
        "tag": "div",
        "id": "app",
        "classes": ["container"],
        "dataAttrs": {"data-id": "123"},
        "text": "some text",
        "children": [...]
    }
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from understanding.models import (
    PageKnowledge,
    PageType,
    ListType,
    Technology,
    Confidence,
    ConfidenceLevel,
    FieldInfo,
    DataType,
    PaginationInfo,
    PaginationType,
    ResourceInfo,
    ResourceFormat,
    LinkInfo,
    LinkTarget,
    UnderstandingMetadata,
)


# ══════════════════════════════════════════════════════════════════════════
# DOM 节点类型（从 analyzer 输出的结构）
# ══════════════════════════════════════════════════════════════════════════

class DomNode:
    """DOM 节点包装器

    提供对 analyzer 输出的 DOM 树节点的类型安全访问。
    """

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    @property
    def tag(self) -> str:
        return self._data.get("tag", "")

    @property
    def id(self) -> str:
        return self._data.get("id", "")

    @property
    def classes(self) -> list[str]:
        return list(self._data.get("classes", []))

    @property
    def data_attrs(self) -> dict[str, str]:
        return dict(self._data.get("dataAttrs", {}))

    @property
    def text(self) -> str:
        return self._data.get("text", "")

    @property
    def children(self) -> list[DomNode]:
        return [DomNode(c) for c in self._data.get("children", [])]

    @property
    def has_children(self) -> bool:
        return len(self._data.get("children", [])) > 0

    @property
    def all_selectors(self) -> list[str]:
        """生成此元素的所有可能选择器"""
        selectors = []
        if self.id:
            selectors.append(f"#{self.id}")
        if self.classes:
            selectors.append(f"{self.tag}.{'.'.join(self.classes)}")
            selectors.append(f".{'.'.join(self.classes)}")
        selectors.append(self.tag)
        return selectors

    def matches_tag(self, *tags: str) -> bool:
        return self.tag.lower() in {t.lower() for t in tags}

    def has_class(self, *names: str) -> bool:
        return any(n in self.classes for n in names)

    def find_all(self, tag: str) -> list[DomNode]:
        """递归查找所有匹配标签的子节点"""
        result = []
        for child in self.children:
            if child.tag == tag:
                result.append(child)
            result.extend(child.find_all(tag))
        return result

    def __repr__(self) -> str:
        parts = [self.tag]
        if self.id:
            parts.append(f"#{self.id}")
        if self.classes:
            parts.append(f".{'.'.join(self.classes)}")
        return f"<{''.join(parts)}>"


# ══════════════════════════════════════════════════════════════════════════
# Knowledge Builder
# ══════════════════════════════════════════════════════════════════════════

_COMMON_LIST_CLASSES = {"list", "grid", "cards", "items", "results", "products", "search"}
_COMMON_LAYOUT_CLASSES = {"container", "wrapper", "main", "content", "page"}


class KnowledgeBuilder:
    """DOM 树 → PageKnowledge 转换器

    接收 analyzer 输出的 DOM 树结构，
    转换为 Understanding Engine 使用的 PageKnowledge。

    Usage:
        builder = KnowledgeBuilder()
        dom_tree = await scripts.analyzer.analyze(url)
        knowledge = builder.build(dom_tree, url=url, user_fields=["标题", "价格"])
    """

    def build(
        self,
        dom_tree: list[dict[str, Any]],
        url: str = "",
        user_fields: Optional[list[str]] = None,
    ) -> PageKnowledge:
        """将 DOM 树转换为 PageKnowledge

        Args:
            dom_tree: analyzer 输出的 DOM 树（list of dicts）
            url: 原始 URL
            user_fields: 用户期望的字段列表（可选）

        Returns:
            PageKnowledge 对象
        """
        nodes = [DomNode(n) for n in dom_tree]
        now = datetime.now()

        knowledge = PageKnowledge(
            page_type=PageType.UNKNOWN,
            page_type_confidence=Confidence.none(),
            list_type=ListType.NONE,
            metadata=UnderstandingMetadata(
                url=url,
                started_at=now,
            ),
        )

        if not nodes:
            return knowledge

        # 构建 Knowledge
        knowledge = self._classify_page_type(knowledge, nodes)
        knowledge = self._detect_list(knowledge, nodes)
        knowledge = self._detect_fields(knowledge, nodes, user_fields or [])
        knowledge = self._detect_pagination(knowledge, nodes)
        knowledge = self._detect_resources(knowledge, nodes)
        knowledge = self._detect_links(knowledge, nodes)
        knowledge = self._extract_metadata(knowledge, nodes, url)

        knowledge.metadata.completed_at = datetime.now()
        return knowledge

    # ── 页面类型分类 ──────────────────────────────────────────────────

    def _classify_page_type(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
    ) -> PageKnowledge:
        """识别页面类型（规则基础版）

        基于页面中存在的 DOM 结构和 class 名称进行判断。
        """
        root = nodes[0] if nodes else DomNode({})
        all_text = self._collect_text(root).lower()
        all_classes = self._collect_classes(root)

        # 检查是否有列表结构
        has_list_class = any(
            cls in _COMMON_LIST_CLASSES for cls in all_classes
        )

        # 计数列表项
        list_items = root.find_all("li")
        item_count = len(list_items)

        if item_count >= 10 and has_list_class:
            knowledge.page_type = PageType.CATEGORY_LIST
            knowledge.page_type_confidence = Confidence(value=0.6)
        elif "top250" in all_text or "排行榜" in all_text:
            knowledge.page_type = PageType.RANK_LIST
            knowledge.page_type_confidence = Confidence(value=0.7)
        elif item_count > 0 and has_list_class:
            knowledge.page_type = PageType.SEARCH_RESULT_LIST
            knowledge.page_type_confidence = Confidence(value=0.5)
        elif "detail" in all_classes or "product" in all_classes:
            knowledge.page_type = PageType.DETAIL_PAGE
            knowledge.page_type_confidence = Confidence(value=0.5)
        else:
            knowledge.page_type = PageType.UNKNOWN
            knowledge.page_type_confidence = Confidence.none()

        return knowledge

    # ── 列表检测 ──────────────────────────────────────────────────────

    def _detect_list(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
    ) -> PageKnowledge:
        """检测列表结构"""
        root = nodes[0] if nodes else DomNode({})
        list_items = root.find_all("li")
        all_classes = self._collect_classes(root)

        if list_items:
            knowledge.has_list = True
            knowledge.item_count = len(list_items)
            # 尝试检测列表选择器
            parent = self._find_common_parent(list_items)
            if parent:
                sels = parent.all_selectors
                knowledge.item_selector = sels[0] if sels else "li"
            else:
                knowledge.item_selector = "li"

            if "grid" in all_classes:
                knowledge.list_type = ListType.GRID
            elif "card" in all_classes:
                knowledge.list_type = ListType.CARD
            else:
                knowledge.list_type = ListType.LIST
        else:
            knowledge.has_list = False

        return knowledge

    # ── 字段检测 ──────────────────────────────────────────────────────

    # 常见字段关键词映射
    _FIELD_KEYWORDS: dict[str, tuple[list[str], DataType]] = {
        "标题": (["title", "product-title", "subject", "name", "标题", "h1", "h2"], DataType.TEXT),
        "价格": (["price", "sale-price", "current-price", "amount", "价格"], DataType.PRICE),
        "销量": (["sales", "sold", "sell-count", "销量"], DataType.NUMBER),
        "评分": (["rating", "star", "score", "评分"], DataType.RATING),
        "日期": (["date", "time", "create-time", "日期"], DataType.DATE),
        "作者": (["author", "creator", "writer", "nickname", "作者"], DataType.TEXT),
        "描述": (["desc", "description", "summary", "简介"], DataType.TEXT),
        "图片": (["image", "img", "cover", "pic", "图片"], DataType.IMAGE),
        "链接": (["link", "url", "href", "链接"], DataType.LINK),
    }

    def _detect_fields(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
        user_fields: list[str],
    ) -> PageKnowledge:
        """检测字段

        为每个用户期望的字段尝试在 DOM 中寻找匹配的元素。
        """
        root = nodes[0] if nodes else DomNode({})
        all_text = self._collect_text(root)

        for user_field in user_fields:
            field_info = self._infer_field(user_field, root, all_text)
            if field_info:
                knowledge.detected_fields.append(field_info)

        return knowledge

    def _infer_field(
        self,
        field_name: str,
        root: DomNode,
        all_text: str,
    ) -> Optional[FieldInfo]:
        """推断单个字段

        尝试通过关键词匹配找到字段对应的选择器。
        """
        keywords, data_type = self._FIELD_KEYWORDS.get(
            field_name, ([field_name], DataType.TEXT)
        )

        # 搜索匹配的选择器
        selector = self._find_selector_by_keywords(root, keywords)
        if not selector:
            # 尝试在文本中搜索
            sample = self._find_sample_in_text(field_name, all_text)
            return FieldInfo(
                semantic_name=field_name,
                confidence=Confidence.low(),
                data_type=data_type,
                sample_value=sample,
            )

        return FieldInfo(
            semantic_name=field_name,
            selector=selector,
            selector_type="css",
            confidence=Confidence.medium(),
            data_type=data_type,
        )

    # ── 翻页检测 ──────────────────────────────────────────────────────

    def _detect_pagination(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
    ) -> PageKnowledge:
        """检测翻页方式"""
        root = nodes[0] if nodes else DomNode({})
        pagination = PaginationInfo()

        # 查找分页相关的元素
        pagers = root.find_all("a")
        pager_texts = [p.text for p in pagers if p.text]

        # 检查是否有"下一页"按钮
        has_next = any("下一页" in t or "next" in t.lower() for t in pager_texts)
        # 检查是否有页码（数字链接）
        has_page_numbers = any(t.strip().isdigit() for t in pager_texts)

        if has_next and has_page_numbers:
            pagination.type = PaginationType.CLICK_NEXT
            pagination.confidence = Confidence.medium()
            pagination.max_pages = self._estimate_max_pages(pager_texts)
        elif has_page_numbers:
            pagination.type = PaginationType.URL_PARAMS
            pagination.confidence = Confidence.low()
            pagination.max_pages = self._estimate_max_pages(pager_texts)
        else:
            pagination.type = PaginationType.NONE
            pagination.confidence = Confidence.none()

        knowledge.pagination = pagination
        return knowledge

    # ── 资源检测 ──────────────────────────────────────────────────────

    def _detect_resources(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
    ) -> PageKnowledge:
        """检测资源（Stub）"""
        return knowledge

    # ── 链接检测 ──────────────────────────────────────────────────────

    def _detect_links(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
    ) -> PageKnowledge:
        """检测链接（Stub）"""
        root = nodes[0] if nodes else DomNode({})
        anchors = root.find_all("a")

        if anchors:
            sample = self._find_common_link_pattern(anchors)
            if sample:
                knowledge.links.append(
                    LinkInfo(
                        pattern=sample,
                        count=len(anchors),
                        sample=sample,
                        leads_to=LinkTarget.OTHER,
                    )
                )

        return knowledge

    # ── 元信息提取 ────────────────────────────────────────────────────

    def _extract_metadata(
        self,
        knowledge: PageKnowledge,
        nodes: list[DomNode],
        url: str,
    ) -> PageKnowledge:
        """提取页面元信息"""
        root = nodes[0] if nodes else DomNode({})

        # 查找标题
        titles = root.find_all("title")
        if titles:
            knowledge.metadata.page_title = titles[0].text

        # 计算 DOM 大小
        dom_size = self._count_nodes(root)
        knowledge.metadata.dom_size = dom_size

        return knowledge

    # ══════════════════════════════════════════════════════════════════════
    # 辅助方法
    # ══════════════════════════════════════════════════════════════════════

    @staticmethod
    def _collect_text(node: DomNode) -> str:
        """递归收集所有文本"""
        texts = [node.text] if node.text else []
        for child in node.children:
            texts.append(KnowledgeBuilder._collect_text(child))
        return " ".join(t for t in texts if t)

    @staticmethod
    def _collect_classes(node: DomNode) -> list[str]:
        """递归收集所有 class"""
        classes = list(node.classes)
        for child in node.children:
            classes.extend(KnowledgeBuilder._collect_classes(child))
        return classes

    @staticmethod
    def _count_nodes(node: DomNode) -> int:
        """递归统计节点数"""
        count = 1
        for child in node.children:
            count += KnowledgeBuilder._count_nodes(child)
        return count

    @staticmethod
    def _find_common_parent(items: list[DomNode]) -> Optional[DomNode]:
        """查找列表项的公共父节点"""
        return None  # Stub

    def _find_selector_by_keywords(
        self,
        root: DomNode,
        keywords: list[str],
    ) -> str:
        """通过关键词搜索选择器

        在 DOM 树中查找 class 或 id 包含关键词的元素，
        返回建议的选择器。
        """
        for keyword in keywords:
            # 搜索 class 匹配
            result = self._search_class(root, keyword)
            if result:
                return result
        return ""

    @staticmethod
    def _search_class(node: DomNode, keyword: str) -> str:
        """递归搜索 class 或 id 包含关键词的元素"""
        # 检查当前节点
        classes_lower = [c.lower() for c in node.classes]
        for cls in classes_lower:
            if keyword.lower() in cls:
                return f".{cls}"
        if node.id and keyword.lower() in node.id.lower():
            return f"#{node.id}"

        # 递归子节点
        for child in node.children:
            result = KnowledgeBuilder._search_class(child, keyword)
            if result:
                return result
        return ""

    @staticmethod
    def _find_sample_in_text(field_name: str, text: str) -> str:
        """在文本中搜索字段的示例值"""
        return ""

    @staticmethod
    def _estimate_max_pages(pager_texts: list[str]) -> int:
        """从页码文本估计最大页数"""
        numbers = []
        for t in pager_texts:
            t = t.strip()
            if t.isdigit():
                numbers.append(int(t))
        return max(numbers) if numbers else 10

    @staticmethod
    def _find_common_link_pattern(anchors: list[DomNode]) -> str:
        """找出链接的公共模式"""
        return "/detail/{id}" if len(anchors) > 5 else ""
