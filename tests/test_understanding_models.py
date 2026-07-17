"""
Tests for understanding/models.py — Understanding 数据模型
"""

import pytest

from understanding.models import (
    PageType,
    ListType,
    Technology,
    DataType,
    PaginationType,
    ResourceFormat,
    LinkTarget,
    ConfidenceLevel,
    Confidence,
    FieldInfo,
    PaginationInfo,
    ResourceInfo,
    LinkInfo,
    UnderstandingMetadata,
    PageKnowledge,
    UnderstandingResult,
)


class TestPageType:
    def test_all_types(self) -> None:
        expected = 9
        assert len(PageType) == expected
        assert PageType.SEARCH_RESULT_LIST.value == "search_result_list"
        assert PageType.UNKNOWN.value == "unknown"


class TestListType:
    def test_all_types(self) -> None:
        assert len(ListType) == 5
        assert ListType.NONE.value == "none"


class TestTechnology:
    def test_all_types(self) -> None:
        assert len(Technology) == 5
        assert Technology.STATIC.value == "static"


class TestDataType:
    def test_all_types(self) -> None:
        assert len(DataType) == 9
        assert DataType.PRICE.value == "price"


class TestPaginationType:
    def test_all_types(self) -> None:
        expected = {"url_params", "url_pattern", "click_next", "scroll", "api_offset", "none"}
        assert {t.value for t in PaginationType} == expected


class TestResourceFormat:
    def test_all_types(self) -> None:
        assert len(ResourceFormat) == 4


class TestLinkTarget:
    def test_all_types(self) -> None:
        assert len(LinkTarget) == 4


class TestConfidenceLevel:
    def test_all_types(self) -> None:
        assert len(ConfidenceLevel) == 5
        assert ConfidenceLevel.HIGH.value == "high"
        assert ConfidenceLevel.NONE.value == "none"


class TestConfidence:
    def test_default(self) -> None:
        c = Confidence()
        assert c.value == 0.0
        assert c.level == ConfidenceLevel.NONE
        assert bool(c) is False

    def test_high(self) -> None:
        c = Confidence.high()
        assert c.value == 0.9
        assert c.is_high is True
        assert c.is_low is False
        assert bool(c) is True

    def test_medium(self) -> None:
        c = Confidence.medium()
        assert c.value == 0.6
        assert c.is_medium is True

    def test_low(self) -> None:
        c = Confidence.low()
        assert c.value == 0.3
        assert c.is_low is True

    def test_clamping(self) -> None:
        c = Confidence(value=1.5)
        assert c.value == 1.0
        c = Confidence(value=-0.5)
        assert c.value == 0.0

    def test_level_boundaries(self) -> None:
        assert Confidence(value=0.8).level == ConfidenceLevel.HIGH
        assert Confidence(value=0.79).level == ConfidenceLevel.MEDIUM
        assert Confidence(value=0.5).level == ConfidenceLevel.MEDIUM
        assert Confidence(value=0.49).level == ConfidenceLevel.LOW
        assert Confidence(value=0.2).level == ConfidenceLevel.LOW
        assert Confidence(value=0.19).level == ConfidenceLevel.VERY_LOW
        assert Confidence(value=0.01).level == ConfidenceLevel.VERY_LOW
        assert Confidence(value=0.0).level == ConfidenceLevel.NONE

    def test_frozen(self) -> None:
        c = Confidence(value=0.8)
        with pytest.raises(AttributeError):
            c.value = 0.5

    def test_str(self) -> None:
        s = str(Confidence.high())
        assert "0.90" in s
        assert "high" in s


class TestFieldInfo:
    def test_default(self) -> None:
        fi = FieldInfo()
        assert fi.semantic_name == ""
        assert fi.selector == ""
        assert fi.selector_type == "css"
        assert fi.data_type == DataType.UNKNOWN
        assert fi.confidence.value == 0.0
        assert fi.attributes == []

    def test_full_field(self) -> None:
        fi = FieldInfo(
            semantic_name="价格",
            selector="span.price",
            selector_type="css",
            confidence=Confidence.high(),
            sample_value="¥6999.00",
            data_type=DataType.PRICE,
            attributes=["href", "data-id"],
            position_hint={"row": 0, "col": 1},
        )
        assert fi.semantic_name == "价格"
        assert fi.confidence.is_high is True
        assert fi.position_hint == {"row": 0, "col": 1}


class TestPaginationInfo:
    def test_default(self) -> None:
        pi = PaginationInfo()
        assert pi.type == PaginationType.NONE
        assert pi.confidence.value == 0.0

    def test_url_params(self) -> None:
        pi = PaginationInfo(
            type=PaginationType.URL_PARAMS,
            confidence=Confidence.high(),
            param_name="page",
            max_pages=10,
        )
        assert pi.confidence.is_high is True
        assert pi.param_name == "page"

    def test_api_pagination(self) -> None:
        pi = PaginationInfo(
            type=PaginationType.API_OFFSET,
            confidence=Confidence.medium(),
            api_endpoint="/api/v1/search",
            api_params={"offset": "0", "count": "20"},
        )
        assert pi.api_params["offset"] == "0"


class TestResourceInfo:
    def test_default(self) -> None:
        ri = ResourceInfo()
        assert ri.type == ""

    def test_api_resource(self) -> None:
        ri = ResourceInfo(
            type="api",
            url="https://api.example.com/data",
            purpose="搜索数据",
            data_format=ResourceFormat.JSON,
        )
        assert ri.data_format == ResourceFormat.JSON


class TestLinkInfo:
    def test_default(self) -> None:
        li = LinkInfo()
        assert li.count == 0

    def test_detail_link(self) -> None:
        li = LinkInfo(
            pattern="/detail/{id}",
            count=25,
            sample="/detail/123",
            leads_to=LinkTarget.DETAIL,
        )
        assert li.leads_to == LinkTarget.DETAIL


class TestUnderstandingMetadata:
    def test_default(self) -> None:
        meta = UnderstandingMetadata()
        assert meta.url == ""
        assert meta.duration_ms == 0.0
        assert meta.encoding == "utf-8"

    def test_full_metadata(self) -> None:
        meta = UnderstandingMetadata(
            url="https://taobao.com",
            page_title="淘宝 - 搜索",
            requires_js=True,
            technology=Technology.SPA,
        )
        assert meta.page_title == "淘宝 - 搜索"
        assert meta.requires_js is True


class TestPageKnowledge:
    def test_default(self) -> None:
        k = PageKnowledge()
        assert k.page_type == PageType.UNKNOWN
        assert k.page_type_confidence.value == 0.0
        assert k.detected_fields == []
        assert k.resources == []
        assert k.links == []
        assert k.has_list is False

    def test_with_fields(self) -> None:
        k = PageKnowledge(
            page_type=PageType.SEARCH_RESULT_LIST,
            page_type_confidence=Confidence.high(),
        )
        k.detected_fields.append(
            FieldInfo(
                semantic_name="标题",
                selector="h1.title",
                confidence=Confidence.high(),
            )
        )
        k.detected_fields.append(
            FieldInfo(
                semantic_name="价格",
                selector="span.price",
                confidence=Confidence.low(),
            )
        )
        assert k.is_list_page is True
        assert k.field_count == 2
        assert len(k.high_confidence_fields) == 1
        assert len(k.low_confidence_fields) == 1
        assert k.high_confidence_fields[0].semantic_name == "标题"

    def test_is_detail(self) -> None:
        k = PageKnowledge(page_type=PageType.DETAIL_PAGE)
        assert k.is_detail_page is True
        assert k.is_list_page is False

    def test_summary(self) -> None:
        k = PageKnowledge(
            page_type=PageType.RANK_LIST,
            page_type_confidence=Confidence.high(),
            metadata=UnderstandingMetadata(page_title="豆瓣电影 Top250"),
        )
        k.detected_fields.append(FieldInfo(semantic_name="电影名称"))
        summary = k.summary()
        assert "rank_list" in summary
        assert "豆瓣电影" in summary
        assert "1 detected" in summary


class TestUnderstandingResult:
    def test_ok_result(self) -> None:
        k = PageKnowledge(page_type=PageType.SEARCH_RESULT_LIST)
        result = UnderstandingResult.ok(k)
        assert result.success is True
        assert bool(result) is True
        assert result.knowledge is k
        assert result.error is None

    def test_failed_result(self) -> None:
        result = UnderstandingResult.failed("页面加载失败", url="https://test.com")
        assert result.success is False
        assert bool(result) is False
        assert result.error == "页面加载失败"
        assert result.metadata.url == "https://test.com"
