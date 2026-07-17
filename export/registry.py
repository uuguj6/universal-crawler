"""
ExportRegistry — 导出格式器注册中心

管理所有格式的注册和查询。
"""

from __future__ import annotations

from typing import Optional, Type

from export.models import ExportFormat
from export.formatter import BaseExportFormatter


class ExportRegistry:
    def __init__(self) -> None:
        self._formatters: dict[ExportFormat, Type[BaseExportFormatter]] = {}

    def register(self, formatter_class: Type[BaseExportFormatter]) -> None:
        if not (isinstance(formatter_class, type) and issubclass(formatter_class, BaseExportFormatter)):
            raise TypeError(f"必须是 BaseExportFormatter 的子类: {formatter_class}")
        fmt = formatter_class.format
        if fmt in self._formatters:
            raise ValueError(f"格式已注册: {fmt.value}")
        self._formatters[fmt] = formatter_class

    def get(self, fmt: ExportFormat) -> Optional[Type[BaseExportFormatter]]:
        return self._formatters.get(fmt)

    def get_or_fail(self, fmt: ExportFormat) -> Type[BaseExportFormatter]:
        if fmt not in self._formatters:
            raise KeyError(f"未注册的导出格式: {fmt.value}")
        return self._formatters[fmt]

    def has(self, fmt: ExportFormat) -> bool:
        return fmt in self._formatters

    def unregister(self, fmt: ExportFormat) -> None:
        self._formatters.pop(fmt, None)

    def clear(self) -> None:
        self._formatters.clear()

    @property
    def count(self) -> int:
        return len(self._formatters)

    @property
    def supported_formats(self) -> list[ExportFormat]:
        return list(self._formatters.keys())

    def __contains__(self, fmt: ExportFormat) -> bool:
        return fmt in self._formatters


_STUB_FORMATTERS: list[Type[BaseExportFormatter]] = []
try:
    from export.formatter import (
        CsvFormatter, JsonFormatter, ExcelFormatter,
        MarkdownFormatter, HtmlFormatter,
    )
    _STUB_FORMATTERS = [
        CsvFormatter, JsonFormatter, ExcelFormatter,
        MarkdownFormatter, HtmlFormatter,
    ]
except ImportError:
    pass


def create_default_registry() -> ExportRegistry:
    registry = ExportRegistry()
    for cls in _STUB_FORMATTERS:
        try:
            registry.register(cls)
        except (ValueError, TypeError):
            pass
    return registry
