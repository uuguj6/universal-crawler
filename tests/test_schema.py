"""
Tests for command/schema.py — 统一 Schema
"""

import pytest

from command.schema import (
    URL,
    Field,
    Resource,
    ResourceType,
    Output,
    OutputFormat,
    Keyword,
    Params,
    Status,
    Metadata,
    validate_url,
    validate_output_format,
    validate_fields,
)


class TestURL:
    """URL Schema 测试"""

    def test_valid_url(self) -> None:
        url = URL("https://taobao.com/search?q=手机")
        assert url.is_valid is True
        assert url.domain == "taobao.com"
        assert url.scheme == "https"

    def test_http_url(self) -> None:
        url = URL("http://example.com")
        assert url.is_valid is True
        assert url.scheme == "http"

    def test_url_with_path_and_query(self) -> None:
        url = URL("https://example.com/path/to/page?key=value&foo=bar#section")
        assert url.is_valid is True
        assert url.domain == "example.com"

    def test_url_with_port(self) -> None:
        url = URL("https://example.com:8080/path")
        assert url.is_valid is True

    def test_invalid_url_no_scheme(self) -> None:
        url = URL("not-a-url")
        assert url.is_valid is False

    def test_invalid_url_empty(self) -> None:
        url = URL("")
        assert url.is_valid is False

    def test_invalid_url_ftp(self) -> None:
        """ftp 协议不支持"""
        url = URL("ftp://example.com")
        assert url.is_valid is False

    def test_url_immutable(self) -> None:
        url = URL("https://example.com")
        with pytest.raises(AttributeError):
            url.value = "changed"

    def test_url_str(self) -> None:
        url = URL("https://example.com")
        assert str(url) == "https://example.com"

    def test_url_type_error(self) -> None:
        """非字符串应当报 TypeError"""
        with pytest.raises(TypeError):
            URL(123)


class TestValidateURL:
    """URL 校验函数测试"""

    def test_valid_urls(self) -> None:
        assert validate_url("https://example.com") == (True, "")
        assert validate_url("http://example.com/path") == (True, "")
        assert validate_url("https://example.com:8080/path?q=1") == (True, "")

    def test_empty_input(self) -> None:
        valid, msg = validate_url("")
        assert valid is False
        assert "不能为空" in msg

    def test_none_input(self) -> None:
        valid, msg = validate_url(None)
        assert valid is False
        assert "不能为空" in msg

    def test_missing_scheme(self) -> None:
        valid, msg = validate_url("example.com")
        assert valid is False
        assert "http" in msg

    def test_unsupported_scheme(self) -> None:
        valid, msg = validate_url("ftp://example.com")
        assert valid is False
        assert "http" in msg

    def test_non_string(self) -> None:
        valid, msg = validate_url(123)
        assert valid is False
        assert "字符串" in msg


class TestField:
    """Field Schema 测试"""

    def test_field_name_only(self) -> None:
        field = Field(name="标题")
        assert field.name == "标题"
        assert field.is_valid is True

    def test_field_with_resource(self) -> None:
        field = Field(
            name="价格",
            resource=Resource("span.price", ResourceType.CSS),
        )
        assert field.name == "价格"
        assert field.resource is not None
        assert field.resource.value == "span.price"
        assert field.resource.type == ResourceType.CSS

    def test_field_empty_name(self) -> None:
        field = Field(name="")
        assert field.is_valid is False


class TestValidateFields:
    """字段校验测试"""

    def test_valid_fields(self) -> None:
        valid, msg = validate_fields(["标题", "价格"])
        assert valid is True
        assert msg == ""

    def test_single_field(self) -> None:
        valid, msg = validate_fields(["标题"])
        assert valid is True

    def test_empty_list(self) -> None:
        valid, msg = validate_fields([])
        assert valid is False
        assert "不能为空" in msg

    def test_none(self) -> None:
        valid, msg = validate_fields(None)
        assert valid is False
        assert "不能为空" in msg

    def test_empty_string_field(self) -> None:
        valid, msg = validate_fields(["标题", ""])
        assert valid is False
        assert "无效" in msg

    def test_not_a_list(self) -> None:
        valid, msg = validate_fields("标题,价格")
        assert valid is False
        assert "必须是列表" in msg


class TestResource:
    """Resource Schema 测试"""

    def test_css_resource(self) -> None:
        r = Resource("h1.title", ResourceType.CSS)
        assert r.type == ResourceType.CSS
        assert r.value == "h1.title"

    def test_xpath_resource(self) -> None:
        r = Resource("//div[@class='price']", ResourceType.XPATH)
        assert r.type == ResourceType.XPATH

    def test_default_type(self) -> None:
        r = Resource("span.price")
        assert r.type == ResourceType.CSS
        assert r.confidence == 1.0

    def test_confidence(self) -> None:
        r = Resource("span.price", confidence=0.85)
        assert r.confidence == 0.85

    def test_str_representation(self) -> None:
        r = Resource("h1.title")
        assert "[css]" in str(r).lower() or "[CSS]" in str(r)

    def test_all_resource_types(self) -> None:
        """验证所有资源类型存在"""
        types = {t.value for t in ResourceType}
        assert types == {"css", "xpath", "regex", "jsonpath", "api", "unknown"}


class TestOutput:
    """Output Schema 测试"""

    def test_default_format(self) -> None:
        out = Output()
        assert out.format == OutputFormat.CSV

    def test_excel_format(self) -> None:
        out = Output(format=OutputFormat.EXCEL)
        assert out.format == OutputFormat.EXCEL

    def test_json_format(self) -> None:
        out = Output(format=OutputFormat.JSON)
        assert out.format == OutputFormat.JSON

    def test_valid_formats(self) -> None:
        formats = OutputFormat.valid_formats()
        assert sorted(formats) == sorted(["csv", "json", "excel"])


class TestValidateOutputFormat:
    """输出格式校验测试"""

    def test_valid_formats(self) -> None:
        assert validate_output_format("csv") == (True, "")
        assert validate_output_format("json") == (True, "")
        assert validate_output_format("excel") == (True, "")
        # 大小写不敏感
        assert validate_output_format("CSV") == (True, "")
        assert validate_output_format("Excel") == (True, "")

    def test_empty_allowed(self) -> None:
        """空值允许（使用默认值）"""
        assert validate_output_format(None) == (True, "")
        assert validate_output_format("") == (True, "")

    def test_invalid_format(self) -> None:
        valid, msg = validate_output_format("pdf")
        assert valid is False
        assert "不支持" in msg

    def test_non_string(self) -> None:
        valid, msg = validate_output_format(123)
        assert valid is False
        assert "字符串" in msg


class TestKeyword:
    """Keyword Schema 测试"""

    def test_valid_keyword(self) -> None:
        kw = Keyword("iPhone 15")
        assert kw.is_valid is True
        assert str(kw) == "iPhone 15"

    def test_empty_keyword(self) -> None:
        kw = Keyword("")
        assert kw.is_valid is False

    def test_chinese_keyword(self) -> None:
        kw = Keyword("手机 华为")
        assert kw.is_valid is True


class TestParams:
    """Params Schema 测试"""

    def test_empty_params(self) -> None:
        p = Params()
        assert len(p) == 0

    def test_with_data(self) -> None:
        p = Params({"key1": "value1", "count": 42})
        assert p.get("key1") == "value1"
        assert p.get("count") == 42
        assert p.get("missing", "default") == "default"

    def test_contains(self) -> None:
        p = Params({"name": "test"})
        assert "name" in p
        assert "missing" not in p

    def test_getitem(self) -> None:
        p = Params({"key": "val"})
        assert p["key"] == "val"


class TestStatus:
    """Status Schema 测试"""

    def test_ok_status(self) -> None:
        s = Status.ok("采集完成")
        assert s.is_ok is True
        assert s.is_error is False
        assert s.code == "OK"
        assert s.message == "采集完成"

    def test_error_status(self) -> None:
        s = Status.error("URL 无效")
        assert s.is_ok is False
        assert s.is_error is True
        assert s.code == "ERROR"

    def test_pending_status(self) -> None:
        s = Status.pending("等待确认")
        assert s.code == "PENDING"
        assert s.is_ok is False
        assert s.is_error is False

    def test_details(self) -> None:
        s = Status(code="ERROR", message="校验失败", details={"field": "url", "reason": "empty"})
        assert s.details["field"] == "url"
        assert s.details["reason"] == "empty"


class TestMetadata:
    """Metadata Schema 测试"""

    def test_default_metadata(self) -> None:
        m = Metadata()
        assert m.version == "2.0"
        assert m.source == ""

    def test_with_extra(self) -> None:
        m = Metadata(version="2.0", source="test", extra={"key": "value"})
        assert m.extra["key"] == "value"