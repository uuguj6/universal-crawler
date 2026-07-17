"""
Tests for understanding/adapters/ — Analyzer Adapter + Builder + Validator
"""

import pytest

from understanding.adapters.analyzer_adapter import AnalyzerAdapter
from understanding.adapters.knowledge_builder import KnowledgeBuilder, DomNode
from understanding.adapters.knowledge_validator import KnowledgeValidator, ValidationReport
from understanding.models import (
    PageKnowledge,
    PageType,
    Confidence,
)


# ══════════════════════════════════════════════════════════════════════════
# DomNode 测试
# ══════════════════════════════════════════════════════════════════════════

class TestDomNode:
    def test_basic_node(self) -> None:
        node = DomNode({"tag": "div", "id": "app", "classes": ["container"], "text": "hello"})
        assert node.tag == "div"
        assert node.id == "app"
        assert node.classes == ["container"]
        assert node.text == "hello"

    def test_children(self) -> None:
        node = DomNode({
            "tag": "ul",
            "children": [
                {"tag": "li", "text": "item1", "classes": [], "dataAttrs": {}, "children": []},
                {"tag": "li", "text": "item2", "classes": [], "dataAttrs": {}, "children": []},
            ],
        })
        assert node.has_children
        assert len(node.children) == 2
        assert node.children[0].tag == "li"

    def test_find_all(self) -> None:
        root = DomNode({
            "tag": "div",
            "children": [
                {"tag": "a", "text": "link1", "classes": [], "dataAttrs": {}, "children": []},
                {"tag": "span", "children": [
                    {"tag": "a", "text": "link2", "classes": [], "dataAttrs": {}, "children": []},
                ]},
            ],
        })
        links = root.find_all("a")
        assert len(links) == 2

    def test_all_selectors(self) -> None:
        node = DomNode({"tag": "div", "id": "content", "classes": ["main", "active"]})
        sels = node.all_selectors
        assert "#content" in sels
        assert "div.main.active" in sels
        assert ".main.active" in sels
        assert "div" in sels

    def test_matches_tag(self) -> None:
        node = DomNode({"tag": "h1"})
        assert node.matches_tag("h1") is True
        assert node.matches_tag("h1", "h2") is True
        assert node.matches_tag("div") is False

    def test_has_class(self) -> None:
        node = DomNode({"tag": "div", "classes": ["price", "highlight"]})
        assert node.has_class("price") is True
        assert node.has_class("title") is False

    def test_repr(self) -> None:
        node = DomNode({"tag": "div", "id": "app", "classes": ["main"]})
        r = repr(node)
        assert "app" in r
        assert ".main" in r


# ══════════════════════════════════════════════════════════════════════════
# KnowledgeBuilder 测试
# ══════════════════════════════════════════════════════════════════════════

class TestKnowledgeBuilder:
    def test_empty_dom(self) -> None:
        builder = KnowledgeBuilder()
        knowledge = builder.build([], url="https://test.com")
        assert knowledge.page_type == PageType.UNKNOWN
        assert knowledge.detected_fields == []

    def test_build_returns_knowledge(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "head", "classes": [], "dataAttrs": {}, "text": "", "children": [
                    {"tag": "title", "classes": [], "dataAttrs": {}, "text": "淘宝 - 搜索",
                     "children": []},
                ]},
                {"tag": "body", "classes": [], "dataAttrs": {}, "text": "", "children": [
                    {"tag": "ul", "classes": ["list", "items"], "dataAttrs": {}, "text": "",
                     "children": [
                         {"tag": "li", "classes": ["item"], "dataAttrs": {},
                          "text": "iPhone 15", "children": []},
                         {"tag": "li", "classes": ["item"], "dataAttrs": {},
                          "text": "iPhone 14", "children": []},
                     ]},
                ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://taobao.com", user_fields=["标题", "价格"])
        assert knowledge is not None
        assert knowledge.metadata.url == "https://taobao.com"
        assert knowledge.metadata.page_title == "淘宝 - 搜索"

    def test_title_extraction(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "head", "classes": [], "dataAttrs": {}, "text": "", "children": [
                    {"tag": "title", "classes": [], "dataAttrs": {}, "text": "豆瓣电影 Top250",
                     "children": []},
                ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://movie.douban.com")
        assert knowledge.metadata.page_title == "豆瓣电影 Top250"

    def test_rank_list_classification(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "body", "classes": [], "dataAttrs": {}, "text": "Top250 排行榜",
                 "children": []},
            ]},
        ]
        knowledge = builder.build(dom, url="https://movie.douban.com/top250")
        assert knowledge.page_type == PageType.RANK_LIST
        assert knowledge.page_type_confidence.value >= 0.5

    def test_category_list_classification(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "body", "classes": [], "dataAttrs": {}, "text": "",
                 "children": [
                     {"tag": "ul", "classes": ["list"], "dataAttrs": {}, "text": "",
                      "children": [{"tag": "li", "classes": [], "dataAttrs": {},
                                    "text": "item1", "children": []}] * 10},
                 ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://example.com")
        assert knowledge.page_type == PageType.CATEGORY_LIST

    def test_list_detection(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "body", "classes": [], "dataAttrs": {}, "text": "",
                 "children": [
                     {"tag": "ol", "classes": ["grid_view", "list"], "dataAttrs": {},
                      "text": "", "children": [
                          {"tag": "li", "classes": [], "dataAttrs": {},
                           "text": "Item 1", "children": []},
                          {"tag": "li", "classes": [], "dataAttrs": {},
                           "text": "Item 2", "children": []},
                      ]},
                 ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://example.com")
        assert knowledge.has_list is True
        assert knowledge.item_count >= 2
        assert knowledge.item_selector != ""

    def test_field_detection(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "html", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "body", "classes": [], "dataAttrs": {}, "text": "",
                 "children": [
                     {"tag": "h1", "classes": ["product-title", "title"],
                      "dataAttrs": {}, "text": "iPhone 15", "children": []},
                     {"tag": "span", "classes": ["price"],
                      "dataAttrs": {}, "text": "¥6999.00", "children": []},
                 ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://example.com",
                                  user_fields=["标题", "价格"])
        field_names = [f.semantic_name for f in knowledge.detected_fields]
        assert "标题" in field_names
        assert "价格" in field_names

    def test_dom_size_counting(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "div", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "div", "classes": [], "dataAttrs": {}, "text": "", "children": [
                    {"tag": "span", "classes": [], "dataAttrs": {},
                     "text": "text", "children": []},
                ]},
            ]},
        ]
        knowledge = builder.build(dom, url="https://example.com")
        assert knowledge.metadata.dom_size == 3


class TestKnowledgeBuilderPagination:
    def test_click_next_pagination(self) -> None:
        builder = KnowledgeBuilder()
        dom = [
            {"tag": "div", "classes": [], "dataAttrs": {}, "text": "", "children": [
                {"tag": "a", "classes": [], "dataAttrs": {}, "text": "1", "children": []},
                {"tag": "a", "classes": [], "dataAttrs": {}, "text": "2", "children": []},
                {"tag": "a", "classes": [], "dataAttrs": {}, "text": "3", "children": []},
                {"tag": "a", "classes": [], "dataAttrs": {}, "text": "下一页", "children": []},
            ]},
        ]
        knowledge = builder.build(dom, url="https://example.com")
        assert knowledge.pagination.type.value == "click_next"

    def test_no_pagination(self) -> None:
        builder = KnowledgeBuilder()
        dom = [{"tag": "div", "classes": [], "dataAttrs": {}, "text": "single page",
                "children": []}]
        knowledge = builder.build(dom, url="https://example.com")
        assert knowledge.pagination.type.value == "none"


# ══════════════════════════════════════════════════════════════════════════
# KnowledgeValidator 测试
# ══════════════════════════════════════════════════════════════════════════

class TestKnowledgeValidator:
    def test_empty_knowledge(self) -> None:
        k = PageKnowledge()
        k.metadata.url = "https://test.com"
        v = KnowledgeValidator()
        report = v.validate(k, user_fields=["标题"])
        assert report.is_valid is True  # 只有 warning，没有 error
        assert report.field_count == 0
        assert report.page_type == "unknown"

    def test_missing_url_is_error(self) -> None:
        k = PageKnowledge()
        k.page_type = PageType.SEARCH_RESULT_LIST
        k.metadata.url = ""  # missing
        v = KnowledgeValidator()
        report = v.validate(k)
        assert report.is_valid is False
        assert report.error_count >= 1

    def test_list_page_no_selector(self) -> None:
        k = PageKnowledge()
        k.page_type = PageType.SEARCH_RESULT_LIST
        k.metadata.url = "https://test.com"
        v = KnowledgeValidator()
        report = v.validate(k)
        assert report.is_valid is True  # warning not error
        assert report.warning_count >= 1

    def test_missing_fields_report(self) -> None:
        k = PageKnowledge()
        k.metadata.url = "https://test.com"
        v = KnowledgeValidator()
        report = v.validate(k, user_fields=["标题", "价格", "销量"])
        # No fields detected at all
        field_warnings = [i for i in report.issues
                         if i.field == "detected_fields"]
        assert len(field_warnings) >= 1

    def test_full_knowledge_valid(self) -> None:
        """完整 Knowledge 应通过校验"""
        from understanding.models import FieldInfo, ListType
        k = PageKnowledge(
            page_type=PageType.RANK_LIST,
            page_type_confidence=Confidence.high(),
            has_list=True,
            item_selector="ol.grid_view li",
            list_type=ListType.LIST,
        )
        k.metadata.url = "https://movie.douban.com/top250"
        k.metadata.dom_size = 500
        k.detected_fields.append(
            FieldInfo(semantic_name="标题", confidence=Confidence.high())
        )
        k.detected_fields.append(
            FieldInfo(semantic_name="评分", confidence=Confidence.high())
        )
        v = KnowledgeValidator()
        report = v.validate(k)
        assert report.is_valid is True


# ══════════════════════════════════════════════════════════════════════════
# AnalyzerAdapter 测试
# ══════════════════════════════════════════════════════════════════════════

class TestAnalyzerAdapter:
    def test_adapter_has_builder_and_validator(self) -> None:
        adapter = AnalyzerAdapter()
        assert adapter.builder is not None
        assert adapter.validator is not None

    def test_adapter_creation_with_overrides(self) -> None:
        builder = KnowledgeBuilder()
        validator = KnowledgeValidator()
        adapter = AnalyzerAdapter(builder=builder, validator=validator)
        assert adapter.builder is builder
        assert adapter.validator is validator

    def test_adapter_repr(self) -> None:
        adapter = AnalyzerAdapter()
        assert adapter.builder is not None
        assert adapter.validator is not None
