"""
Resource Models — 资源数据模型

定义所有资源类型和元数据结构。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class ResourceType(str, Enum):
    """资源类型枚举

    定义所有支持处理的资源类型。
    """
    IMAGE = "image"
    """图片: jpg, png, gif, webp, svg"""
    VIDEO = "video"
    """视频: mp4, avi, mov, mkv, flv"""
    AUDIO = "audio"
    """音频: mp3, wav, flac, aac, ogg"""
    PDF = "pdf"
    """PDF 文档"""
    DOC = "doc"
    """Word 文档 (.doc)"""
    DOCX = "docx"
    """Word 文档 (.docx)"""
    XLS = "xls"
    """Excel 文档 (.xls)"""
    XLSX = "xlsx"
    """Excel 文档 (.xlsx)"""
    PPT = "ppt"
    """PPT 文档"""
    PPTX = "pptx"
    """PPT 文档 (.pptx)"""
    CSV = "csv"
    """CSV 文件"""
    JSON = "json"
    """JSON 文件"""
    XML = "xml"
    """XML 文件"""
    ZIP = "zip"
    """压缩包: zip, rar, 7z, tar, gz"""
    ARCHIVE = "archive"
    """归档文件"""
    TEXT = "text"
    """文本文件"""
    HTML = "html"
    """HTML 文件"""
    CUSTOM = "custom"
    """自定义类型"""

    @classmethod
    def from_extension(cls, ext: str) -> ResourceType:
        """根据文件扩展名推断资源类型"""
        mapping = {
            ".jpg": cls.IMAGE, ".jpeg": cls.IMAGE, ".png": cls.IMAGE,
            ".gif": cls.IMAGE, ".webp": cls.IMAGE, ".svg": cls.IMAGE,
            ".mp4": cls.VIDEO, ".avi": cls.VIDEO, ".mov": cls.VIDEO,
            ".mkv": cls.VIDEO, ".flv": cls.VIDEO,
            ".mp3": cls.AUDIO, ".wav": cls.AUDIO, ".flac": cls.AUDIO,
            ".aac": cls.AUDIO, ".ogg": cls.AUDIO,
            ".pdf": cls.PDF,
            ".doc": cls.DOC, ".docx": cls.DOCX,
            ".xls": cls.XLS, ".xlsx": cls.XLSX,
            ".ppt": cls.PPT, ".pptx": cls.PPTX,
            ".csv": cls.CSV, ".json": cls.JSON, ".xml": cls.XML,
            ".zip": cls.ZIP, ".rar": cls.ZIP, ".7z": cls.ZIP,
            ".tar": cls.ARCHIVE, ".gz": cls.ARCHIVE,
            ".txt": cls.TEXT, ".md": cls.TEXT,
            ".html": cls.HTML, ".htm": cls.HTML,
        }
        return mapping.get(ext.lower(), cls.CUSTOM)


class ResourceStatus(str, Enum):
    """资源处理状态"""
    PENDING = "pending"
    """等待处理"""
    DOWNLOADING = "downloading"
    """下载中（预留）"""
    DOWNLOADED = "downloaded"
    """已下载（预留）"""
    PROCESSING = "processing"
    """处理中（预留）"""
    COMPLETED = "completed"
    """处理完成（预留）"""
    FAILED = "failed"
    """处理失败（预留）"""
    SKIPPED = "skipped"
    """已跳过"""


@dataclass
class ResourceMetadata:
    """资源元信息

    描述一个资源的完整元数据。
    """
    url: str = ""
    """资源 URL"""
    resource_type: ResourceType = ResourceType.CUSTOM
    """资源类型"""
    filename: str = ""
    """文件名"""
    size: int = 0
    """文件大小（字节）"""
    mime_type: str = ""
    """MIME 类型"""
    source_url: str = ""
    """来源页面 URL"""
    status: ResourceStatus = ResourceStatus.PENDING
    """处理状态"""
    hash_value: str = ""
    """文件哈希（预留）"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段"""

    @property
    def is_image(self) -> bool:
        return self.resource_type == ResourceType.IMAGE

    @property
    def is_document(self) -> bool:
        return self.resource_type in {
            ResourceType.PDF, ResourceType.DOC, ResourceType.DOCX,
            ResourceType.XLS, ResourceType.XLSX,
        }


@dataclass
class ResourceRequest:
    """资源处理请求

    向资源处理流水线提交的处理请求。
    """
    resources: list[ResourceMetadata] = field(default_factory=list)
    """待处理的资源列表"""
    filter_types: list[ResourceType] = field(default_factory=list)
    """需要处理的资源类型（空表示全部）"""
    site_name: str = ""
    """来源站点"""
    output_dir: str = ""
    """输出目录"""
    config: dict[str, Any] = field(default_factory=dict)
    """处理配置"""

    @property
    def count(self) -> int:
        return len(self.resources)

    @property
    def is_empty(self) -> bool:
        return len(self.resources) == 0


@dataclass
class ResourceResult:
    """资源处理结果"""
    success: bool = False
    """是否成功"""
    total: int = 0
    """总资源数"""
    processed: int = 0
    """已处理数"""
    skipped: int = 0
    """跳过数"""
    failed: int = 0
    """失败数"""
    output_files: list[str] = field(default_factory=list)
    """输出文件列表"""
    error: str = ""
    """错误信息"""

    def __bool__(self) -> bool:
        return self.success
