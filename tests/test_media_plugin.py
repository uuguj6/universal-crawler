"""Tests for plugin/media/ — Media Processing Plugin Foundation"""

import asyncio
import pytest

from plugin.media.models import (
    MediaType, MediaCapability, MediaCapabilitySet,
    MediaRequest, MediaResponse, MediaResult,
    MediaMetadata,
)
from plugin.media.base import BaseMediaPlugin
from plugin.media.registry import MediaRegistry, create_default_registry
from plugin.media.validator import MediaValidator


class TestMediaType:
    def test_all(self) -> None:
        expected = {"image", "video", "audio", "gif", "svg", "live_stream", "other"}
        assert {t.value for t in MediaType} == expected

    def test_from_mime(self) -> None:
        assert MediaType.from_mime("image/jpeg") == MediaType.IMAGE
        assert MediaType.from_mime("image/gif") == MediaType.GIF
        assert MediaType.from_mime("image/svg+xml") == MediaType.SVG
        assert MediaType.from_mime("video/mp4") == MediaType.VIDEO
        assert MediaType.from_mime("audio/mp3") == MediaType.AUDIO
        assert MediaType.from_mime("text/plain") == MediaType.OTHER

    def test_has_value(self) -> None:
        assert MediaType.has_value("image") is True
        assert MediaType.has_value("unknown") is False


class TestMediaCapability:
    def test_all(self) -> None:
        expected = {"image_metadata", "video_metadata", "audio_metadata",
                     "thumbnail", "ocr", "asr", "frame_extraction", "transcoding"}
        assert {c.value for c in MediaCapability} == expected


class TestMediaCapabilitySet:
    def test_add_and_check(self) -> None:
        cs = MediaCapabilitySet()
        cs.add(MediaCapability.IMAGE_METADATA)
        assert cs.has(MediaCapability.IMAGE_METADATA) is True


class TestMediaMetadata:
    def test_default(self) -> None:
        m = MediaMetadata()
        assert m.media_type == MediaType.OTHER


class TestMediaRequest:
    def test_default(self) -> None:
        r = MediaRequest()
        assert r.is_valid is False

    def test_file_path(self) -> None:
        r = MediaRequest(file_path="/img/photo.jpg")
        assert r.is_valid is True

    def test_url(self) -> None:
        r = MediaRequest(url="https://example.com/video.mp4")
        assert r.is_valid is True


class TestMediaResult:
    def test_ok(self) -> None:
        m = MediaMetadata(media_type=MediaType.IMAGE, width=1920, height=1080)
        r = MediaResult.ok(metadata=m)
        assert r.success is True
        assert bool(r) is True
        assert r.metadata.width == 1920

    def test_failed(self) -> None:
        r = MediaResult.failed("unsupported format")
        assert r.success is False


class TestBaseMediaPlugin:
    def test_concrete(self) -> None:
        class ImagePlugin(BaseMediaPlugin):
            name = "image_analyzer"
            supported_types = [MediaType.IMAGE, MediaType.GIF]
            capabilities = MediaCapabilitySet({MediaCapability.IMAGE_METADATA})

            async def inspect(self, request):
                return MediaResult.ok(MediaMetadata(media_type=MediaType.IMAGE))

        p = ImagePlugin()
        assert p.name == "image_analyzer"
        assert p.supports_type(MediaType.IMAGE) is True
        assert p.supports_type(MediaType.VIDEO) is False
        assert p.has_capability("image_metadata") is True

        result = asyncio.run(p.inspect(MediaRequest(file_path="test.jpg")))
        assert result.success is True


class TestMediaRegistry:
    def test_register_and_query(self) -> None:
        class IP(BaseMediaPlugin):
            name = "img_proc"
            supported_types = [MediaType.IMAGE]
            async def inspect(self, request):
                return MediaResult.ok()

        r = MediaRegistry()
        r.register(IP)
        assert r.count == 1
        assert r.has("img_proc") is True
        assert len(r.list_by_type(MediaType.IMAGE)) == 1
        assert len(r.list_by_type(MediaType.VIDEO)) == 0


class TestMediaValidator:
    def test_valid(self) -> None:
        v = MediaValidator()
        r = MediaRequest(file_path="test.jpg", media_type=MediaType.IMAGE)
        assert v.validate(r).is_valid is True

    def test_missing_path_and_url(self) -> None:
        v = MediaValidator()
        assert v.validate(MediaRequest()).is_valid is False
