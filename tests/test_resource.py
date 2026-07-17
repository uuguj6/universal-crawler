import asyncio

"""
Tests for resource/ — Resource Pipeline
"""

import pytest

from resource.models import (
    ResourceType,
    ResourceStatus,
    ResourceMetadata,
    ResourceRequest,
    ResourceResult,
)
from resource.filter import ResourceFilter, FilterRule, FilterReport
from resource.registry import ResourceRegistry
from resource.pipeline import ResourcePipeline, PipelineConfig, create_default_pipeline


class TestResourceType:
    def test_all_types(self) -> None:
        assert len(ResourceType) == 18
        assert ResourceType.IMAGE.value == "image"
        assert ResourceType.CUSTOM.value == "custom"

    def test_from_extension(self) -> None:
        assert ResourceType.from_extension(".jpg") == ResourceType.IMAGE
        assert ResourceType.from_extension(".PNG") == ResourceType.IMAGE
        assert ResourceType.from_extension(".pdf") == ResourceType.PDF
        assert ResourceType.from_extension(".mp4") == ResourceType.VIDEO
        assert ResourceType.from_extension(".docx") == ResourceType.DOCX
        assert ResourceType.from_extension(".xlsx") == ResourceType.XLSX
        assert ResourceType.from_extension(".zip") == ResourceType.ZIP
        assert ResourceType.from_extension(".unknown") == ResourceType.CUSTOM


class TestResourceMetadata:
    def test_default(self) -> None:
        m = ResourceMetadata()
        assert m.url == ""
        assert m.resource_type == ResourceType.CUSTOM
        assert m.status == ResourceStatus.PENDING

    def test_image_metadata(self) -> None:
        m = ResourceMetadata(
            url="https://example.com/image.jpg",
            resource_type=ResourceType.IMAGE,
            filename="image.jpg",
            size=1024000,
            mime_type="image/jpeg",
            source_url="https://example.com/page",
        )
        assert m.is_image is True
        assert m.is_document is False
        assert m.size == 1024000

    def test_document_metadata(self) -> None:
        m = ResourceMetadata(
            url="https://example.com/doc.pdf",
            resource_type=ResourceType.PDF,
        )
        assert m.is_document is True
        assert m.is_image is False


class TestResourceRequest:
    def test_default(self) -> None:
        r = ResourceRequest()
        assert r.is_empty is True
        assert r.count == 0

    def test_with_resources(self) -> None:
        resources = [
            ResourceMetadata(url="https://a.com/1.jpg", resource_type=ResourceType.IMAGE),
            ResourceMetadata(url="https://a.com/2.pdf", resource_type=ResourceType.PDF),
        ]
        r = ResourceRequest(resources=resources, site_name="测试")
        assert r.count == 2
        assert r.is_empty is False


class TestResourceResult:
    def test_default(self) -> None:
        r = ResourceResult()
        assert r.success is False
        assert bool(r) is False

    def test_success_result(self) -> None:
        r = ResourceResult(success=True, total=10, processed=8, skipped=2)
        assert bool(r) is True
        assert r.processed == 8


class TestResourceFilter:
    def test_no_rule_passes_all(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(resource_type=ResourceType.IMAGE),
            ResourceMetadata(resource_type=ResourceType.PDF),
        ]
        passed, rejected = f.filter(resources)
        assert len(passed) == 2
        assert len(rejected) == 0

    def test_include_types(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(url="1.jpg", resource_type=ResourceType.IMAGE),
            ResourceMetadata(url="2.pdf", resource_type=ResourceType.PDF),
            ResourceMetadata(url="3.mp4", resource_type=ResourceType.VIDEO),
        ]
        rule = FilterRule(include_types={ResourceType.IMAGE, ResourceType.PDF})
        passed, rejected = f.filter(resources, rule)
        assert len(passed) == 2
        assert len(rejected) == 1

    def test_exclude_types(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(resource_type=ResourceType.IMAGE),
            ResourceMetadata(resource_type=ResourceType.PDF),
        ]
        rule = FilterRule(exclude_types={ResourceType.PDF})
        passed, rejected = f.filter(resources, rule)
        assert len(passed) == 1
        assert passed[0].resource_type == ResourceType.IMAGE

    def test_max_size(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(resource_type=ResourceType.IMAGE, size=500),
            ResourceMetadata(resource_type=ResourceType.IMAGE, size=2000),
        ]
        rule = FilterRule(max_size=1000)
        passed, rejected = f.filter(resources, rule)
        assert len(passed) == 1
        assert passed[0].size == 500

    def test_min_size(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(resource_type=ResourceType.IMAGE, size=100),
            ResourceMetadata(resource_type=ResourceType.IMAGE, size=500),
        ]
        rule = FilterRule(min_size=200)
        passed, rejected = f.filter(resources, rule)
        assert len(passed) == 1

    def test_filter_request(self) -> None:
        f = ResourceFilter()
        resources = [
            ResourceMetadata(resource_type=ResourceType.IMAGE),
            ResourceMetadata(resource_type=ResourceType.PDF),
        ]
        request = ResourceRequest(resources=resources, site_name="测试")
        rule = FilterRule(include_types={ResourceType.IMAGE})
        filtered = f.filter_request(request, rule)
        assert filtered.count == 1
        assert filtered.resources[0].resource_type == ResourceType.IMAGE

    def test_create_rule_from_dsl(self) -> None:
        f = ResourceFilter()
        rule = f.create_rule_from_dsl(["image", "pdf"])
        assert ResourceType.IMAGE in rule.include_types
        assert ResourceType.PDF in rule.include_types
        assert ResourceType.VIDEO not in rule.include_types


class TestResourceRegistry:
    def test_empty(self) -> None:
        r = ResourceRegistry()
        assert r.count == 0

    def test_register_and_get(self) -> None:
        r = ResourceRegistry()
        async def handler(resource): return ResourceResult()
        r.register(ResourceType.IMAGE, handler, name="img_handler")
        assert r.count == 1
        entries = r.get(ResourceType.IMAGE)
        assert len(entries) == 1
        assert entries[0].name == "img_handler"

    def test_get_unregistered(self) -> None:
        r = ResourceRegistry()
        assert r.get(ResourceType.VIDEO) == []

    def test_has_handler(self) -> None:
        r = ResourceRegistry()
        async def handler(resource): return ResourceResult()
        assert r.has_handler(ResourceType.IMAGE) is False
        r.register(ResourceType.IMAGE, handler)
        assert r.has_handler(ResourceType.IMAGE) is True

    def test_supported_types(self) -> None:
        r = ResourceRegistry()
        async def handler(resource): return ResourceResult()
        r.register(ResourceType.IMAGE, handler)
        r.register(ResourceType.PDF, handler)
        types = r.supported_types()
        assert ResourceType.IMAGE in types
        assert ResourceType.PDF in types

    def test_clear(self) -> None:
        r = ResourceRegistry()
        async def handler(resource): return ResourceResult()
        r.register(ResourceType.IMAGE, handler)
        r.clear()
        assert r.count == 0


class TestResourcePipeline:
    def test_create_default(self) -> None:
        p = create_default_pipeline()
        assert p.registry is not None
        assert p.filter is not None
        assert p.config is not None

    def test_process_empty(self) -> None:
        p = ResourcePipeline()
        request = ResourceRequest()
        result = asyncio.run(p.process(request))
        assert result.success is True
        assert result.total == 0

    def test_process_with_resources(self) -> None:
        p = ResourcePipeline()
        resources = [
            ResourceMetadata(url="https://a.com/1.jpg", resource_type=ResourceType.IMAGE),
            ResourceMetadata(url="https://a.com/2.pdf", resource_type=ResourceType.PDF),
        ]
        request = ResourceRequest(resources=resources, site_name="测试")
        result = asyncio.run(p.process(request))
        assert result.success is True
        assert result.total == 2

    def test_process_with_filter(self) -> None:
        p = ResourcePipeline()
        resources = [
            ResourceMetadata(url="1.jpg", resource_type=ResourceType.IMAGE),
            ResourceMetadata(url="2.pdf", resource_type=ResourceType.PDF),
            ResourceMetadata(url="3.png", resource_type=ResourceType.IMAGE),
        ]
        request = ResourceRequest(
            resources=resources,
            filter_types=[ResourceType.IMAGE],
            site_name="测试",
        )
        result = asyncio.run(p.process(request))
        assert result.success is True
        assert result.total == 3

    def test_disabled_pipeline(self) -> None:
        p = ResourcePipeline(config=PipelineConfig(enabled=False))
        resources = [
            ResourceMetadata(url="1.jpg", resource_type=ResourceType.IMAGE),
        ]
        request = ResourceRequest(resources=resources)
        result = asyncio.run(p.process(request))
        assert result.skipped == 1

    def test_process_urls(self) -> None:
        p = ResourcePipeline()
        urls = [
            "https://example.com/image.jpg",
            "https://example.com/doc.pdf",
            "https://example.com/video.mp4",
        ]
        result = asyncio.run(p.process_urls(urls, site_name="测试"))
        assert result.success is True
        assert result.total == 3

    def test_process_urls_with_filter(self) -> None:
        p = ResourcePipeline()
        urls = ["https://example.com/1.jpg", "https://example.com/2.pdf"]
        result = asyncio.run(p.process_urls(
            urls, site_name="测试",
            filter_types=[ResourceType.IMAGE],
        ))
        assert result.total == 2

    def test_guess_extension(self) -> None:
        assert ResourcePipeline._guess_extension("https://a.com/image.jpg") == ".jpg"
        assert ResourcePipeline._guess_extension("https://a.com/file.pdf?token=123") == ".pdf"
