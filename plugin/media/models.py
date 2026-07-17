"""Media Models — 媒体处理数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class MediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    GIF = "gif"
    SVG = "svg"
    LIVE_STREAM = "live_stream"
    OTHER = "other"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_

    @classmethod
    def from_mime(cls, mime: str) -> MediaType:
        mime = mime.lower()
        if mime.startswith("image/"):
            if mime == "image/gif":
                return cls.GIF
            if mime == "image/svg+xml":
                return cls.SVG
            return cls.IMAGE
        if mime.startswith("video/"):
            return cls.VIDEO
        if mime.startswith("audio/"):
            return cls.AUDIO
        return cls.OTHER


class MediaCapability(str, Enum):
    IMAGE_METADATA = "image_metadata"
    VIDEO_METADATA = "video_metadata"
    AUDIO_METADATA = "audio_metadata"
    THUMBNAIL = "thumbnail"
    OCR = "ocr"
    ASR = "asr"
    FRAME_EXTRACTION = "frame_extraction"
    TRANSCODING = "transcoding"


@dataclass
class MediaCapabilitySet:
    capabilities: set[MediaCapability] = field(default_factory=set)

    def has(self, cap: MediaCapability) -> bool:
        return cap in self.capabilities

    def add(self, cap: MediaCapability) -> None:
        self.capabilities.add(cap)

    @property
    def count(self) -> int:
        return len(self.capabilities)


@dataclass
class MediaMetadata:
    media_type: MediaType = MediaType.OTHER
    mime_type: str = ""
    file_size: int = 0
    width: int = 0
    height: int = 0
    duration_ms: float = 0.0
    codec: str = ""
    bitrate: int = 0
    fps: float = 0.0
    channels: int = 0
    sample_rate: int = 0
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class MediaRequest:
    file_path: str = ""
    url: str = ""
    media_type: Optional[MediaType] = None
    inspect: bool = True
    extract_metadata: bool = True
    generate_thumbnail: bool = False
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.file_path) or bool(self.url)


@dataclass
class MediaResponse:
    metadata: MediaMetadata = field(default_factory=MediaMetadata)
    thumbnail_path: str = ""
    frames: list[str] = field(default_factory=list)
    text: str = ""
    duration_ms: float = 0.0
    error: str = ""


@dataclass
class MediaResult:
    success: bool = False
    metadata: MediaMetadata = field(default_factory=MediaMetadata)
    text: str = ""
    thumbnail_path: str = ""
    frames_count: int = 0
    error: str = ""

    @classmethod
    def ok(cls, metadata: Optional[MediaMetadata] = None) -> MediaResult:
        return cls(success=True, metadata=metadata or MediaMetadata())

    @classmethod
    def failed(cls, error: str) -> MediaResult:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
