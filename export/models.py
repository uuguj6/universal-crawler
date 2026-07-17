"""
Export Models — 导出数据模型

定义导出格式和请求/结果的数据结构。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class ExportFormat(str, Enum):
    """导出格式枚举"""

    @property
    def extension(self) -> str:
        mapping = {
            "csv": ".csv", "json": ".json", "excel": ".xlsx",
            "markdown": ".md", "html": ".html", "sqlite": ".db",
        }
        return mapping.get(self.value, f".{self.value}")
    """导出格式枚举"""
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"
    MARKDOWN = "markdown"
    HTML = "html"
    SQLITE = "sqlite"

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value.lower() in cls._value2member_map_

    @classmethod
    def supported_formats(cls) -> list[str]:
        return [m.value for m in cls]


class ExportStatus(str, Enum):
    """导出状态"""
    PENDING = "pending"
    FORMATTING = "formatting"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ExportMetadata:
    """导出元信息"""
    source: str = ""
    """数据来源"""
    created_at: Optional[datetime] = None
    """创建时间"""
    site_name: str = ""
    """站点名称"""
    record_count: int = 0
    """记录条数"""
    version: str = "2.0"
    """格式版本"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段"""


@dataclass
class ExportRequest:
    """导出请求

    描述一次导出任务的全部参数。

    Usage:
        req = ExportRequest(
            format=ExportFormat.EXCEL,
            data=[{"标题": "test"}],
            site_name="淘宝",
        )
    """
    format: ExportFormat = ExportFormat.CSV
    """目标格式"""
    data: list[dict[str, Any]] = field(default_factory=list)
    """要导出的数据"""
    site_name: str = ""
    """站点名称（用于输出目录命名）"""
    output_dir: str = ""
    """输出目录（空则使用默认路径）"""
    filename: str = ""
    """文件名（空则自动生成）"""
    metadata: ExportMetadata = field(default_factory=ExportMetadata)
    """导出元信息"""
    config: dict[str, Any] = field(default_factory=dict)
    """额外配置"""
    headers: Optional[list[str]] = None
    """自定义表头（None 则使用数据中的 keys）"""

    @property
    def record_count(self) -> int:
        return len(self.data)

    @property
    def is_empty(self) -> bool:
        return len(self.data) == 0

    @property
    def effective_headers(self) -> list[str]:
        if self.headers:
            return self.headers
        if self.data:
            return list(self.data[0].keys())
        return []


@dataclass
class ExportResult:
    """导出结果

    导出完成后返回的完整信息。
    """
    status: ExportStatus = ExportStatus.PENDING
    """导出状态"""
    format: ExportFormat = ExportFormat.CSV
    """导出格式"""
    file_path: str = ""
    """输出文件路径"""
    filename: str = ""
    """输出文件名"""
    record_count: int = 0
    """导出的记录条数"""
    error: str = ""
    """错误信息"""
    warnings: list[str] = field(default_factory=list)
    """警告列表"""
    duration_ms: float = 0.0
    """耗时"""

    @classmethod
    def ok(
        cls,
        file_path: str,
        filename: str = "",
        format: ExportFormat = ExportFormat.CSV,
        record_count: int = 0,
    ) -> ExportResult:
        return cls(
            status=ExportStatus.COMPLETED,
            format=format,
            file_path=file_path,
            filename=filename or file_path.split("/")[-1],
            record_count=record_count,
        )

    @classmethod
    def failed(
        cls,
        error: str,
        format: ExportFormat = ExportFormat.CSV,
    ) -> ExportResult:
        return cls(
            status=ExportStatus.FAILED,
            format=format,
            error=error,
        )

    @property
    def is_success(self) -> bool:
        return self.status == ExportStatus.COMPLETED

    @property
    def is_failed(self) -> bool:
        return self.status == ExportStatus.FAILED

    def __bool__(self) -> bool:
        return self.is_success
