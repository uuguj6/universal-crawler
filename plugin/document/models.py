"""Document Models — 文档处理数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class DocumentType(str, Enum):
    PDF = "pdf"
    DOC = "doc"
    DOCX = "docx"
    XLS = "xls"
    XLSX = "xlsx"
    PPT = "ppt"
    PPTX = "pptx"
    TXT = "txt"
    MARKDOWN = "markdown"
    CSV = "csv"
    JSON = "json"
    XML = "xml"
    HTML = "html"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_

    @classmethod
    def from_extension(cls, ext: str) -> DocumentType:
        mapping = {
            ".pdf": cls.PDF, ".doc": cls.DOC, ".docx": cls.DOCX,
            ".xls": cls.XLS, ".xlsx": cls.XLSX,
            ".ppt": cls.PPT, ".pptx": cls.PPTX,
            ".txt": cls.TXT, ".md": cls.MARKDOWN,
            ".csv": cls.CSV, ".json": cls.JSON, ".xml": cls.XML,
            ".html": cls.HTML, ".htm": cls.HTML,
        }
        return mapping.get(ext.lower(), cls.TXT)


class DocumentCapability(str, Enum):
    TEXT_EXTRACTION = "text_extraction"
    METADATA_EXTRACTION = "metadata_extraction"
    TABLE_EXTRACTION = "table_extraction"
    IMAGE_EXTRACTION = "image_extraction"
    ATTACHMENT_DETECTION = "attachment_detection"
    OCR = "ocr"


@dataclass
class DocumentCapabilitySet:
    capabilities: set[DocumentCapability] = field(default_factory=set)

    def has(self, cap: DocumentCapability) -> bool:
        return cap in self.capabilities

    def add(self, cap: DocumentCapability) -> None:
        self.capabilities.add(cap)

    @property
    def count(self) -> int:
        return len(self.capabilities)


@dataclass
class DocumentMetadata:
    file_type: DocumentType = DocumentType.TXT
    filename: str = ""
    file_size: int = 0
    encoding: str = "utf-8"
    page_count: int = 0
    language: str = ""
    author: str = ""
    title: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentRequest:
    file_path: str = ""
    file_type: Optional[DocumentType] = None
    extract_text: bool = True
    extract_metadata: bool = True
    extract_tables: bool = False
    extract_images: bool = False
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.file_path)


@dataclass
class DocumentResponse:
    text: str = ""
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    tables: list[list[list[str]]] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    error: str = ""
    duration_ms: float = 0.0


@dataclass
class DocumentResult:
    success: bool = False
    text: str = ""
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    tables: list[list[list[str]]] = field(default_factory=list)
    records_count: int = 0
    error: str = ""

    @classmethod
    def ok(cls, text: str = "", records: int = 0) -> DocumentResult:
        return cls(success=True, text=text, records_count=records)

    @classmethod
    def failed(cls, error: str) -> DocumentResult:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
