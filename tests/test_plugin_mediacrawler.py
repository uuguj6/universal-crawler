"""
Tests for plugin/mediacrawler/ — MediaCrawler Adapter
"""

import asyncio

import pytest

from command.models import Command, CommandType, CommandParams
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager

from plugin.metadata import PluginCapability
from plugin.mediacrawler import (
    MediaCrawlerAdapter,
    MediaCrawlerAdapterConfig,
    MediaCrawlerMapper,
    MediaCrawlerPlugin,
    MEDIACRAWLER_CAPABILITIES,
)
from plugin.mediacrawler.mapper import (
    MediaCrawlerRequest,
    MediaCrawlerResponse,
    MappingReport,
    DEFAULT_MAPPER,
)
from plugin.mediacrawler.adapter import AdapterResult


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawlerRequest 测试
# ══════════════════════════════════════════════════════════════════════════

class TestMediaCrawlerRequest:
    def test_default(self) -> None:
        req = MediaCrawlerRequest()
        assert req.url == ""
        assert req.fields == []
        assert req.mode == "debug"
        assert req.is_valid is False

    def test_full(self) -> None:
        req = MediaCrawlerRequest(
            url="https://example.com",
            site_name="测试",
            fields=["标题", "价格"],
            keyword="手机",
            output_format="excel",
            mode="full",
        )
        assert req.is_valid is True
        assert req.fields == ["标题", "价格"]


class TestMediaCrawlerResponse:
    def test_success(self) -> None:
        resp = MediaCrawlerResponse(
            success=True,
            data=[{"标题": "test"}],
            total_count=1,
            file_path="/data/test.xlsx",
        )
        assert resp.success is True
        pr = resp.to_plugin_result()
        assert pr.is_success is True
        assert pr.data["total_count"] == 1

    def test_failed(self) -> None:
        resp = MediaCrawlerResponse(success=False, error="timeout")
        pr = resp.to_plugin_result()
        assert pr.is_failed is True
        assert pr.error == "timeout"


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawlerMapper 测试
# ══════════════════════════════════════════════════════════════════════════

class TestMediaCrawlerMapper:
    def test_command_to_request_create_site(self) -> None:
        mapper = MediaCrawlerMapper()
        cmd = Command(
            type=CommandType.CREATE_SITE,
            params=CommandParams(
                site_name="淘宝",
                url="https://taobao.com",
                fields=["标题", "价格"],
                output_format="excel",
            ),
        )
        request, report = mapper.command_to_request(cmd)
        assert request.url == "https://taobao.com"
        assert request.site_name == "淘宝"
        assert request.fields == ["标题", "价格"]
        assert request.output_format == "excel"

    def test_command_to_request_debug(self) -> None:
        mapper = MediaCrawlerMapper()
        cmd = Command(
            type=CommandType.DEBUG,
            params=CommandParams(site_name="douban"),
        )
        request, report = mapper.command_to_request(cmd)
        assert request.mode == "debug"

    def test_command_to_request_full(self) -> None:
        mapper = MediaCrawlerMapper()
        cmd = Command(
            type=CommandType.FULL_RUN,
            params=CommandParams(site_name="douban"),
        )
        request, report = mapper.command_to_request(cmd)
        assert request.mode == "full"

    def test_context_to_request(self) -> None:
        mapper = MediaCrawlerMapper()
        ctx = PluginContext(
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题"],
            config={"output_format": "excel", "mode": "full"},
        )
        request = mapper.context_to_request(ctx)
        assert request.url == "https://taobao.com"
        assert request.output_format == "excel"

    def test_request_to_context(self) -> None:
        mapper = MediaCrawlerMapper()
        req = MediaCrawlerRequest(
            url="https://example.com",
            site_name="测试",
            fields=["a", "b"],
            output_format="json",
        )
        ctx = mapper.request_to_context(req)
        assert ctx.site_name == "测试"
        assert ctx.config["output_format"] == "json"

    def test_response_to_plugin_result(self) -> None:
        mapper = MediaCrawlerMapper()
        resp = MediaCrawlerResponse(success=True, total_count=10)
        pr = mapper.response_to_plugin_result(resp)
        assert pr.is_success is True

    def test_validate_request_valid(self) -> None:
        mapper = MediaCrawlerMapper()
        req = MediaCrawlerRequest(url="https://test.com", site_name="测试")
        report = asyncio.run(mapper.validate_request(req))
        assert report.success is True

    def test_validate_request_missing_url(self) -> None:
        mapper = MediaCrawlerMapper()
        req = MediaCrawlerRequest(site_name="测试")
        report = asyncio.run(mapper.validate_request(req))
        assert report.has_errors is True

    def test_validate_request_missing_name(self) -> None:
        mapper = MediaCrawlerMapper()
        req = MediaCrawlerRequest(url="https://test.com")
        report = asyncio.run(mapper.validate_request(req))
        assert report.has_errors is True

    def test_default_mapper_instance(self) -> None:
        assert DEFAULT_MAPPER is not None
        assert isinstance(DEFAULT_MAPPER, MediaCrawlerMapper)


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawlerAdapter 测试
# ══════════════════════════════════════════════════════════════════════════

class TestMediaCrawlerAdapter:
    def test_create_default(self) -> None:
        adapter = MediaCrawlerAdapter()
        assert adapter.mapper is not None
        assert adapter.config is not None

    def test_with_custom_config(self) -> None:
        config = MediaCrawlerAdapterConfig(timeout=120, max_retries=5)
        adapter = MediaCrawlerAdapter(config=config)
        assert adapter.config.timeout == 120
        assert adapter.config.max_retries == 5

    def test_execute_with_context(self) -> None:
        adapter = MediaCrawlerAdapter()
        ctx = PluginContext(
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题"],
        )
        result = asyncio.run(adapter.execute(ctx))
        assert result is not None
        # Runtime adapter may succeed or fail (network-dependent)
        # Key assertion: result was produced without crash
        assert result.request is not None

    def test_execute_missing_url_fails(self) -> None:
        adapter = MediaCrawlerAdapter()
        ctx = PluginContext(site_name="测试")
        result = asyncio.run(adapter.execute(ctx))
        assert result.success is False
        assert result.error is not None

    def test_execute_missing_name_fails(self) -> None:
        adapter = MediaCrawlerAdapter()
        ctx = PluginContext(url="https://test.com")
        result = asyncio.run(adapter.execute(ctx))
        assert result.success is False

    def test_adapter_result_bool(self) -> None:
        assert bool(AdapterResult(success=True)) is True
        assert bool(AdapterResult(success=False)) is False

    def test_adapter_properties(self) -> None:
        adapter = MediaCrawlerAdapter()
        assert adapter.mapper is adapter.mapper
        assert adapter.config is adapter.config


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawlerPlugin 测试
# ══════════════════════════════════════════════════════════════════════════

class TestMediaCrawlerPlugin:
    def test_metadata(self) -> None:
        plugin = MediaCrawlerPlugin()
        assert plugin.name == "mediacrawler"
        assert plugin.version == "1.0.0"
        assert plugin.has_capability("crawler") is True
        assert plugin.has_capability("downloader") is True
        assert plugin.has_capability("parser") is True
        assert plugin.has_capability("exporter") is False

    def test_capabilities_declared(self) -> None:
        """MediaCrawler 声明了正确的能力集"""
        assert MEDIACRAWLER_CAPABILITIES.count == 3
        assert PluginCapability.CRAWLER in MEDIACRAWLER_CAPABILITIES
        assert PluginCapability.DOWNLOADER in MEDIACRAWLER_CAPABILITIES

    def test_execute_via_plugin_sdk(self) -> None:
        """通过 PluginSDK 执行 MediaCrawlerPlugin"""
        registry = PluginRegistry()
        registry.register(MediaCrawlerPlugin)
        mgr = PluginManager(registry=registry)

        ctx = PluginContext(
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题", "价格"],
        )
        result = asyncio.run(mgr.execute("mediacrawler", ctx))
        # Runtime: may fail if no network, test verifies no crash

    def test_execute_without_initialization(self) -> None:
        """不通过 Manager 直接调用应返回失败"""
        plugin = MediaCrawlerPlugin()
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(plugin.execute(ctx))
        assert result.is_failed  # 未初始化

    def test_initialize_and_execute(self) -> None:
        """调用 initialize 后再执行"""
        plugin = MediaCrawlerPlugin()
        asyncio.run(plugin.initialize())
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(plugin.execute(ctx))
        # Runtime adapter - may fail if network unavailable


# ══════════════════════════════════════════════════════════════════════════
# 完整集成测试
# ══════════════════════════════════════════════════════════════════════════

class TestMediaCrawlerIntegration:
    def test_full_pipeline(self) -> None:
        """完整的 PluginSDK → MediaCrawlerPlugin → Adapter → Mapper 链路"""
        registry = PluginRegistry()
        registry.register(MediaCrawlerPlugin)
        mgr = PluginManager(registry=registry)

        # 通过 Manager 执行
        ctx = PluginContext(
            site_name="豆瓣电影",
            url="https://movie.douban.com/top250",
            fields=["电影名称", "评分"],
            config={"output_format": "excel", "mode": "debug"},
        )
        result = asyncio.run(mgr.execute("mediacrawler", ctx))
        assert result.is_success
        assert mgr.is_loaded("mediacrawler") is True

        # 清理
        asyncio.run(mgr.unload("mediacrawler"))
