"""
Tests for plugin/ — Plugin SDK
"""

import pytest

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.registry import PluginRegistry, create_default_registry
from plugin.manager import PluginManager, PluginManagerError, create_default_manager
from plugin.context import PluginContext
from plugin.result import PluginResult, PluginStatus


# ══════════════════════════════════════════════════════════════════════════
# PluginCapability 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginCapability:
    def test_all_capabilities(self) -> None:
        expected = {
            "crawler", "parser", "downloader", "exporter", "analyzer",
            "resource", "selector", "transformer", "scheduler", "notifier",
        }
        assert {c.value for c in PluginCapability} == expected


class TestPluginCapabilitySet:
    def test_default(self) -> None:
        caps = PluginCapabilitySet()
        assert caps.count == 0

    def test_add_and_check(self) -> None:
        caps = PluginCapabilitySet()
        caps.add(PluginCapability.CRAWLER)
        assert caps.has(PluginCapability.CRAWLER) is True
        assert caps.has(PluginCapability.PARSER) is False

    def test_remove(self) -> None:
        caps = PluginCapabilitySet({PluginCapability.CRAWLER})
        caps.remove(PluginCapability.CRAWLER)
        assert caps.count == 0

    def test_names(self) -> None:
        caps = PluginCapabilitySet({PluginCapability.CRAWLER, PluginCapability.PARSER})
        assert "crawler" in caps.names
        assert "parser" in caps.names

    def test_iter(self) -> None:
        caps = PluginCapabilitySet({PluginCapability.CRAWLER})
        assert list(caps) == [PluginCapability.CRAWLER]


# ══════════════════════════════════════════════════════════════════════════
# PluginMetadata 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginMetadata:
    def test_default(self) -> None:
        m = PluginMetadata()
        assert m.name == ""
        assert m.version == "1.0.0"
        assert m.compatible_min == "2.0.0"

    def test_full(self) -> None:
        m = PluginMetadata(
            name="taobao_crawler",
            version="2.0.0",
            author="community",
            description="淘宝商品采集",
            capabilities=PluginCapabilitySet({PluginCapability.CRAWLER}),
            dependencies=["base_crawler"],
        )
        assert m.name == "taobao_crawler"
        assert m.capabilities.has(PluginCapability.CRAWLER)

    def test_to_dict(self) -> None:
        m = PluginMetadata(name="test", version="1.0.0")
        d = m.to_dict()
        assert d["name"] == "test"
        assert d["version"] == "1.0.0"


# ══════════════════════════════════════════════════════════════════════════
# PluginContext 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginContext:
    def test_default(self) -> None:
        ctx = PluginContext()
        assert ctx.site_name == ""
        assert ctx.is_ready is False

    def test_full(self) -> None:
        ctx = PluginContext(
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题", "价格"],
            config={"output_format": "csv"},
        )
        assert ctx.is_ready is True
        assert ctx.config["output_format"] == "csv"


# ══════════════════════════════════════════════════════════════════════════
# PluginResult 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginResult:
    def test_ok(self) -> None:
        r = PluginResult.ok(data={"count": 10})
        assert r.is_success is True
        assert bool(r) is True
        assert r.data["count"] == 10

    def test_failed(self) -> None:
        r = PluginResult.failed("timeout")
        assert r.is_failed is True
        assert bool(r) is False
        assert r.error == "timeout"

    def test_skipped(self) -> None:
        r = PluginResult.skipped("no data")
        assert r.status == PluginStatus.SKIPPED


# ══════════════════════════════════════════════════════════════════════════
# BasePlugin 测试
# ══════════════════════════════════════════════════════════════════════════

class TestBasePlugin:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BasePlugin()  # type: ignore

    def test_concrete_plugin(self) -> None:
        class TestPlugin(BasePlugin):
            metadata = PluginMetadata(name="test", version="1.0.0")
            capabilities = PluginCapabilitySet({PluginCapability.CRAWLER})

            async def execute(self, context):
                return PluginResult.ok()

        p = TestPlugin()
        assert p.name == "test"
        assert p.version == "1.0.0"
        assert p.has_capability("crawler") is True
        assert p.has_capability("parser") is False
        assert "test" in str(p)

    def test_unknown_capability(self) -> None:
        class TestPlugin(BasePlugin):
            metadata = PluginMetadata(name="test")
            async def execute(self, context):
                return PluginResult.ok()

        p = TestPlugin()
        assert p.has_capability("nonexistent") is False

    def test_lifecycle(self) -> None:
        import asyncio

        class LifecyclePlugin(BasePlugin):
            metadata = PluginMetadata(name="lifecycle_test")
            init_called = False
            cleanup_called = False

            async def initialize(self):
                self.init_called = True

            async def cleanup(self):
                self.cleanup_called = True

            async def execute(self, context):
                return PluginResult.ok(data={"init": self.init_called})

        p = LifecyclePlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="test")
        result = asyncio.run(p.execute(ctx))
        assert result.is_success
        assert result.data["init"] is True
        assert p.init_called is True


# ══════════════════════════════════════════════════════════════════════════
# PluginRegistry 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginRegistry:
    def test_empty(self) -> None:
        r = PluginRegistry()
        assert r.count == 0

    def test_register(self) -> None:
        class TestPlugin(BasePlugin):
            metadata = PluginMetadata(name="test")
            async def execute(self, context):
                return PluginResult.ok()

        r = PluginRegistry()
        r.register(TestPlugin)
        assert r.count == 1
        assert r.has("test") is True

    def test_register_duplicate_raises(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="dup")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        with pytest.raises(ValueError, match="已存在"):
            r.register(TP)

    def test_register_invalid_type_raises(self) -> None:
        r = PluginRegistry()
        with pytest.raises(TypeError, match="BasePlugin"):
            r.register(str)  # type: ignore

    def test_register_empty_name_raises(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        with pytest.raises(ValueError, match="名称"):
            r.register(TP)

    def test_get(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="finder")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        cls = r.get("finder")
        assert cls is TP

    def test_get_not_found(self) -> None:
        r = PluginRegistry()
        assert r.get("nonexistent") is None

    def test_get_or_fail(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="exists")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        assert r.get_or_fail("exists") is TP
        with pytest.raises(KeyError):
            r.get_or_fail("missing")

    def test_unregister(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="removable")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        r.unregister("removable")
        assert r.count == 0

    def test_clear(self) -> None:
        class TP1(BasePlugin):
            metadata = PluginMetadata(name="a")
            async def execute(self, context): return PluginResult.ok()
        class TP2(BasePlugin):
            metadata = PluginMetadata(name="b")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP1)
        r.register(TP2)
        r.clear()
        assert r.count == 0

    def test_list_by_capability(self) -> None:
        class CrawlerPlugin(BasePlugin):
            metadata = PluginMetadata(name="crawler")
            capabilities = PluginCapabilitySet({PluginCapability.CRAWLER})
            async def execute(self, context): return PluginResult.ok()
        class ParserPlugin(BasePlugin):
            metadata = PluginMetadata(name="parser")
            capabilities = PluginCapabilitySet({PluginCapability.PARSER})
            async def execute(self, context): return PluginResult.ok()

        r = PluginRegistry()
        r.register(CrawlerPlugin)
        r.register(ParserPlugin)
        crawlers = r.list_by_capability(PluginCapability.CRAWLER)
        assert len(crawlers) == 1
        assert crawlers[0].metadata.name == "crawler"

    def test_contains(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="contained")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        assert "contained" in r
        assert "missing" not in r

    def test_names_property(self) -> None:
        class TP(BasePlugin):
            metadata = PluginMetadata(name="named")
            async def execute(self, context): return PluginResult.ok()
        r = PluginRegistry()
        r.register(TP)
        assert r.names == ["named"]


class TestCreateDefaultRegistry:
    def test_empty(self) -> None:
        r = create_default_registry()
        assert r.count == 0


# ══════════════════════════════════════════════════════════════════════════
# PluginManager 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPluginManager:
    def test_create_default(self) -> None:
        mgr = create_default_manager()
        assert mgr.registry.count == 0

    def test_load_plugin(self) -> None:
        import asyncio

        class TestPlugin(BasePlugin):
            metadata = PluginMetadata(name="loader_test")
            init_called = False

            async def initialize(self):
                self.init_called = True

            async def execute(self, context):
                return PluginResult.ok(data={"init": self.init_called})

        r = PluginRegistry()
        r.register(TestPlugin)
        mgr = PluginManager(registry=r)

        result = asyncio.run(mgr.execute("loader_test"))
        assert result.is_success
        assert result.data["init"] is True
        assert mgr.is_loaded("loader_test") is True

    def test_execute_unregistered(self) -> None:
        import asyncio
        mgr = create_default_manager()
        result = asyncio.run(mgr.execute("nonexistent"))
        assert result.is_failed
        assert "未注册" in (result.error or "")

    def test_load_unregistered_raises(self) -> None:
        import asyncio
        mgr = create_default_manager()
        with pytest.raises(PluginManagerError):
            asyncio.run(mgr.load("nonexistent"))

    def test_unload(self) -> None:
        import asyncio

        class CleanupPlugin(BasePlugin):
            metadata = PluginMetadata(name="cleanup_test")
            cleanup_called = False

            async def cleanup(self):
                self.cleanup_called = True

            async def execute(self, context):
                return PluginResult.ok()

        r = PluginRegistry()
        r.register(CleanupPlugin)
        mgr = PluginManager(registry=r)

        asyncio.run(mgr.execute("cleanup_test"))
        assert mgr.is_loaded("cleanup_test") is True

        asyncio.run(mgr.unload("cleanup_test"))
        assert mgr.is_loaded("cleanup_test") is False

    def test_unload_nonexistent(self) -> None:
        import asyncio
        mgr = create_default_manager()
        asyncio.run(mgr.unload("nonexistent"))  # 不应抛异常

    def test_unload_all(self) -> None:
        import asyncio
        class P1(BasePlugin):
            metadata = PluginMetadata(name="p1")
            async def execute(self, context): return PluginResult.ok()
        class P2(BasePlugin):
            metadata = PluginMetadata(name="p2")
            async def execute(self, context): return PluginResult.ok()

        r = PluginRegistry()
        r.register(P1)
        r.register(P2)
        mgr = PluginManager(registry=r)

        asyncio.run(mgr.execute("p1"))
        asyncio.run(mgr.execute("p2"))
        assert len(mgr.active_plugins) == 2

        asyncio.run(mgr.unload_all())
        assert mgr.active_plugins == []

    def test_execute_with_context(self) -> None:
        import asyncio

        class ContextPlugin(BasePlugin):
            metadata = PluginMetadata(name="ctx_test")
            async def execute(self, context):
                return PluginResult.ok(data={"site": context.site_name})

        r = PluginRegistry()
        r.register(ContextPlugin)
        mgr = PluginManager(registry=r)

        ctx = PluginContext(site_name="淘宝", url="https://taobao.com")
        result = asyncio.run(mgr.execute("ctx_test", ctx))
        assert result.data["site"] == "淘宝"
