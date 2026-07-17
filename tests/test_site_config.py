"""
Tests for site_config/ — Site Configuration Manager
"""

import pytest

from site_config.models import (
    SiteConfigData,
    FieldMapping,
    OutputConfig,
    WorkflowSettings,
    ConfigMetadata,
    ConfigVersion,
)
from site_config.manager import (
    ConfigManager,
    ConfigError,
    ConfigNotFoundError,
    ConfigValidationError,
    create_default_manager,
)
from site_config.validator import (
    ConfigValidator,
    ConfigValidationReport,
)


# ══════════════════════════════════════════════════════════════════════════
# Models 测试
# ══════════════════════════════════════════════════════════════════════════

class TestSiteConfigData:
    def test_default(self) -> None:
        c = SiteConfigData()
        assert c.fields == []
        assert c.output.format == "csv"
        assert c.field_count == 0
        assert c.site_name == ""

    def test_with_fields(self) -> None:
        c = SiteConfigData(
            metadata=ConfigMetadata(site_name="淘宝", entry_url="https://taobao.com"),
            fields=[
                FieldMapping(name="标题", selector="h1.title"),
                FieldMapping(name="价格", selector="span.price"),
            ],
            output=OutputConfig(format="excel"),
        )
        assert c.field_count == 2
        assert c.site_name == "淘宝"
        assert c.entry_url == "https://taobao.com"

    def test_summary(self) -> None:
        c = SiteConfigData(
            metadata=ConfigMetadata(site_name="豆瓣", entry_url="https://movie.douban.com/top250"),
            fields=[FieldMapping(name="电影名称")],
            output=OutputConfig(format="excel"),
        )
        s = c.summary()
        assert "豆瓣" in s
        assert "excel" in s


class TestFieldMapping:
    def test_default(self) -> None:
        f = FieldMapping()
        assert f.name == ""
        assert f.selector == ""
        assert f.selector_type == "css"

    def test_full(self) -> None:
        f = FieldMapping(
            name="价格",
            selector="span.price",
            selector_type="css",
            attribute="text",
            transform="strip",
        )
        assert f.name == "价格"


class TestOutputConfig:
    def test_default(self) -> None:
        o = OutputConfig()
        assert o.format == "csv"


class TestWorkflowSettings:
    def test_default(self) -> None:
        w = WorkflowSettings()
        assert w.js_render_enabled is False
        assert w.delay_range == [1.0, 3.0]


class TestConfigVersion:
    def test_default(self) -> None:
        v = ConfigVersion()
        assert v.version == "1.0.0"
        assert v.compatible_min == "2.0.0"

    def test_with_changelog(self) -> None:
        v = ConfigVersion(
            version="2.0.0",
            changelog=["初始版本", "增加字段"],
        )
        assert len(v.changelog) == 2


# ══════════════════════════════════════════════════════════════════════════
# ConfigManager 测试
# ══════════════════════════════════════════════════════════════════════════

class TestConfigManager:
    def test_create_default(self) -> None:
        mgr = create_default_manager()
        assert mgr is not None

    def test_list_sites(self) -> None:
        mgr = ConfigManager()
        sites = mgr.list_sites()
        assert "template" in sites
        assert "douban" in sites
        assert "douyin" in sites

    def test_load_template(self) -> None:
        mgr = ConfigManager()
        config = mgr.load("template")
        assert config.site_name == "示例站点" or config.site_name == "template"
        assert config.entry_url is not None
        assert config.output.format == "csv"

    def test_load_douban(self) -> None:
        mgr = ConfigManager()
        config = mgr.load("douban")
        assert config.metadata.site_name == "豆瓣电影Top250"
        assert "movie.douban.com" in config.entry_url
        assert config.output.format == "excel"

    def test_load_douyin(self) -> None:
        mgr = ConfigManager()
        config = mgr.load("douyin")
        assert config.metadata.site_name == "抖音搜索"
        assert config.workflow.js_render_enabled is True

    def test_load_nonexistent(self) -> None:
        mgr = ConfigManager()
        with pytest.raises(ConfigNotFoundError):
            mgr.load("__nonexistent__")

    def test_exists(self) -> None:
        mgr = ConfigManager()
        assert mgr.exists("template") is True
        assert mgr.exists("__nonexistent__") is False

    def test_get_site_path(self) -> None:
        mgr = ConfigManager()
        path = mgr.get_site_path("template")
        assert "sites" in path
        assert "template" in path

    def test_load_fields_from_template(self) -> None:
        mgr = ConfigManager()
        config = mgr.load("template")
        assert len(config.fields) >= 1
        field_names = {f.name for f in config.fields}
        assert "标题" in field_names or "描述" in field_names

    def test_load_fields_from_douban(self) -> None:
        mgr = ConfigManager()
        config = mgr.load("douban")
        # douban fields.yaml has empty fields, so adapter handles it
        # but the config should still load
        assert config is not None

    def test_get_version(self) -> None:
        mgr = ConfigManager()
        version = mgr.get_version("template")
        assert version is not None
        assert version.version == "1.0.0"

    def test_get_version_nonexistent(self) -> None:
        mgr = ConfigManager()
        version = mgr.get_version("__nonexistent__")
        assert version is None

    def test_save_and_reload(self) -> None:
        """保存配置后应能重新加载"""
        import tempfile
        from pathlib import Path

        # Save to a test site
        site_name = "_test_config_save"
        config = SiteConfigData(
            metadata=ConfigMetadata(
                site_name="测试站点",
                site_path=site_name,
                entry_url="https://example.com",
            ),
            fields=[
                FieldMapping(name="标题", selector="h1.title", selector_type="css"),
                FieldMapping(name="价格", selector="span.price", selector_type="css"),
            ],
            output=OutputConfig(format="json"),
            workflow=WorkflowSettings(delay_range=[2.0, 5.0]),
        )

        mgr = ConfigManager()
        mgr.save(config)

        # Verify it exists
        assert mgr.exists(site_name)
        assert site_name in mgr.list_sites()

        # Reload and verify
        loaded = mgr.load(site_name)
        assert loaded.site_name == "测试站点"
        assert len(loaded.fields) == 2
        assert loaded.output.format == "json"

        # Cleanup
        import shutil
        try:
            shutil.rmtree(Path("sites") / site_name, ignore_errors=True)
        except PermissionError:
            pass

    def test_save_invalid_config_raises(self) -> None:
        """无效配置应抛出异常"""
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name=""),
            output=OutputConfig(format="invalid"),
        )
        mgr = ConfigManager()
        with pytest.raises(ConfigValidationError):
            mgr.save(config)


# ══════════════════════════════════════════════════════════════════════════
# ConfigValidator 测试
# ══════════════════════════════════════════════════════════════════════════

class TestConfigValidator:
    def test_valid_config(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="淘宝", entry_url="https://taobao.com"),
            fields=[FieldMapping(name="标题")],
            output=OutputConfig(format="excel"),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is True

    def test_empty_site_name(self) -> None:
        config = SiteConfigData(metadata=ConfigMetadata(site_name=""))
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is False
        assert any("站点名" in e for e in report.errors)

    def test_missing_url(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试"),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is False

    def test_invalid_url_format(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试", entry_url="not-a-url"),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is False

    def test_invalid_output_format(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试", entry_url="https://test.com"),
            output=OutputConfig(format="pdf"),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is False

    def test_no_fields_warning(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试", entry_url="https://test.com"),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is True
        assert len(report.warnings) >= 1

    def test_field_without_name(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试", entry_url="https://test.com"),
            fields=[FieldMapping(name=""), FieldMapping(name="价格")],
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is False
        assert any("缺少名称" in e for e in report.errors)

    def test_delay_range_warning(self) -> None:
        config = SiteConfigData(
            metadata=ConfigMetadata(site_name="测试", entry_url="https://test.com"),
            fields=[FieldMapping(name="标题")],
            workflow=WorkflowSettings(delay_range=[5.0, 1.0]),
        )
        v = ConfigValidator()
        report = v.validate(config)
        assert report.is_valid is True
        assert any("最小值大于最大值" in w for w in report.warnings)


class TestConfigValidationReport:
    def test_bool_coercion(self) -> None:
        assert bool(ConfigValidationReport(is_valid=True)) is True
        assert bool(ConfigValidationReport(is_valid=False)) is False

    def test_counts(self) -> None:
        r = ConfigValidationReport(
            is_valid=False,
            errors=["err1", "err2"],
            warnings=["warn1"],
        )
        assert r.error_count == 2
        assert r.warning_count == 1
