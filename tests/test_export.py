"""
Tests for export/ — Export Framework
"""

import asyncio
import pytest

from export.models import (
    ExportFormat,
    ExportStatus,
    ExportRequest,
    ExportResult,
    ExportMetadata,
)
from export.engine import ExportEngine, create_default_engine
from export.manager import ExportManager, create_default_manager
from export.registry import ExportRegistry, create_default_registry
from export.formatter import (
    BaseExportFormatter,
    CsvFormatter, JsonFormatter, ExcelFormatter,
    MarkdownFormatter, HtmlFormatter,
)
from export.validator import ExportValidator, ExportValidationReport


class TestExportFormat:
    def test_all_formats(self) -> None:
        expected = {"csv", "json", "excel", "markdown", "html", "sqlite"}
        assert {f.value for f in ExportFormat} == expected
        assert len(ExportFormat) == 6

    def test_has_value(self) -> None:
        assert ExportFormat.has_value("csv") is True
        assert ExportFormat.has_value("excel") is True
        assert ExportFormat.has_value("pdf") is False

    def test_supported_formats(self) -> None:
        formats = ExportFormat.supported_formats()
        assert "csv" in formats


class TestExportRequest:
    def test_default(self) -> None:
        r = ExportRequest()
        assert r.format == ExportFormat.CSV
        assert r.is_empty is True
        assert r.record_count == 0

    def test_with_data(self) -> None:
        r = ExportRequest(
            format=ExportFormat.EXCEL,
            data=[{"标题": "test", "价格": "100"}],
            site_name="淘宝",
        )
        assert r.record_count == 1
        assert r.is_empty is False
        assert r.effective_headers == ["标题", "价格"]

    def test_custom_headers(self) -> None:
        r = ExportRequest(
            data=[{"a": 1, "b": 2}],
            headers=["b", "a"],
        )
        assert r.effective_headers == ["b", "a"]

    def test_empty_headers(self) -> None:
        r = ExportRequest(data=[])
        assert r.effective_headers == []


class TestExportResult:
    def test_ok(self) -> None:
        r = ExportResult.ok(
            file_path="/data/test.csv",
            format=ExportFormat.CSV,
            record_count=10,
        )
        assert r.is_success is True
        assert bool(r) is True
        assert r.filename == "test.csv"

    def test_failed(self) -> None:
        r = ExportResult.failed("write error")
        assert r.is_success is False
        assert bool(r) is False


class TestExportFormatter:
    def test_csv_formatter(self) -> None:
        f = CsvFormatter()
        assert f.format == ExportFormat.CSV
        data = asyncio.run(f.format_data(ExportRequest()))
        # Runtime: returns CSV header with BOM
        assert isinstance(data, bytes)

    def test_json_formatter(self) -> None:
        f = JsonFormatter()
        assert f.format == ExportFormat.JSON

    def test_excel_formatter(self) -> None:
        f = ExcelFormatter()
        assert f.format == ExportFormat.EXCEL

    def test_markdown_formatter(self) -> None:
        f = MarkdownFormatter()
        assert f.format == ExportFormat.MARKDOWN

    def test_html_formatter(self) -> None:
        f = HtmlFormatter()
        assert f.format == ExportFormat.HTML

    def test_formatter_validate(self) -> None:
        f = CsvFormatter()
        errors = asyncio.run(f.validate(ExportRequest()))
        assert len(errors) >= 1

    def test_formatter_extension(self) -> None:
        f = CsvFormatter()
        ext = asyncio.run(f.get_extension())
        assert ext == ".csv"


class TestExportRegistry:
    def test_empty(self) -> None:
        r = ExportRegistry()
        assert r.count == 0

    def test_register(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        assert r.count == 1
        assert r.has(ExportFormat.CSV) is True

    def test_register_duplicate_raises(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        with pytest.raises(ValueError, match="已注册"):
            r.register(CsvFormatter)

    def test_get_not_found(self) -> None:
        r = ExportRegistry()
        assert r.get(ExportFormat.HTML) is None

    def test_get_or_fail(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        cls = r.get_or_fail(ExportFormat.CSV)
        assert cls is CsvFormatter

    def test_unregister(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        r.unregister(ExportFormat.CSV)
        assert r.count == 0

    def test_clear(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        r.register(JsonFormatter)
        r.clear()
        assert r.count == 0

    def test_supported_formats(self) -> None:
        r = ExportRegistry()
        r.register(CsvFormatter)
        r.register(JsonFormatter)
        assert ExportFormat.CSV in r
        assert ExportFormat.JSON in r
        assert ExportFormat.EXCEL not in r


class TestCreateDefaultRegistry:
    def test_default_has_csv_json_excel(self) -> None:
        r = create_default_registry()
        assert r.has(ExportFormat.CSV) is True
        assert r.has(ExportFormat.JSON) is True
        assert r.has(ExportFormat.EXCEL) is True


class TestExportValidator:
    def test_valid_request(self) -> None:
        v = ExportValidator()
        r = ExportRequest(
            format=ExportFormat.EXCEL,
            data=[{"a": 1}],
            site_name="测试",
        )
        report = v.validate(r)
        assert report.is_valid is True

    def test_empty_data_warning(self) -> None:
        v = ExportValidator()
        r = ExportRequest(format=ExportFormat.CSV, data=[], site_name="测试")
        report = v.validate(r)
        assert report.is_valid is True  # warning not error
        assert len(report.warnings) >= 1

    def test_missing_site_name_warning(self) -> None:
        v = ExportValidator()
        r = ExportRequest(format=ExportFormat.CSV, data=[{"a": 1}])
        report = v.validate(r)
        assert len(report.warnings) >= 1


class TestExportManager:
    def test_create_default(self) -> None:
        m = create_default_manager()
        assert m.registry.count >= 3
        assert m.validator is not None

    def test_execute(self) -> None:
        m = create_default_manager()
        r = ExportRequest(
            format=ExportFormat.CSV,
            data=[{"标题": "test"}],
            site_name="测试",
        )
        result = asyncio.run(m.execute(r))
        assert result.is_success
        assert "测试" in result.filename

    def test_execute_unregistered_format(self) -> None:
        m = create_default_manager()
        r = ExportRequest(format=ExportFormat.SQLITE, data=[{"a": 1}])
        result = asyncio.run(m.execute(r))
        assert result.is_failed


class TestExportEngine:
    def test_create_default(self) -> None:
        e = create_default_engine()
        assert e.manager is not None

    def test_export_data(self) -> None:
        e = ExportEngine()
        data = [{"标题": "test1"}, {"标题": "test2"}]
        result = asyncio.run(e.export(
            data=data,
            format=ExportFormat.EXCEL,
            site_name="测试导出",
        ))
        assert result.is_success

    def test_export_with_custom_filename(self) -> None:
        e = ExportEngine()
        result = asyncio.run(e.export(
            data=[{"a": 1}],
            format=ExportFormat.JSON,
            site_name="test",
            filename="my_export.json",
        ))
        assert result.filename == "my_export.json"

    def test_export_empty_data(self) -> None:
        e = ExportEngine()
        result = asyncio.run(e.export(data=[], site_name="测试"))
        assert result.is_success  # warning but not error
