"""
ExportManager — 导出生命周期管理器

管理单个导出任务的完整生命周期。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from export.models import ExportFormat, ExportRequest, ExportResult, ExportStatus
from export.registry import ExportRegistry, create_default_registry
from export.formatter import BaseExportFormatter
from export.validator import ExportValidator, ExportValidationReport


class ExportManagerError(Exception):
    """导出管理异常"""
    pass


class ExportManager:
    """导出管理器

    管理单个导出任务的完整生命周期。

    Usage:
        mgr = ExportManager(registry)
        result = await mgr.execute(request)
    """

    def __init__(
        self,
        registry: Optional[ExportRegistry] = None,
        validator: Optional[ExportValidator] = None,
    ) -> None:
        self._registry = registry or create_default_registry()
        self._validator = validator or ExportValidator()

    @property
    def registry(self) -> ExportRegistry:
        return self._registry

    @property
    def validator(self) -> ExportValidator:
        return self._validator

    async def execute(self, request: ExportRequest) -> ExportResult:
        start = datetime.now()

        validation = self._validator.validate(request)
        if not validation:
            return ExportResult.failed(
                error="; ".join(validation.errors),
                format=request.format,
            )

        formatter_cls = self._registry.get(request.format)
        if formatter_cls is None:
            return ExportResult.failed(
                error=f"未注册的格式: {request.format.value}",
                format=request.format,
            )

        formatter = formatter_cls()
        try:
            data = await formatter.format_data(request)
        except Exception as e:
            return ExportResult.failed(error=str(e), format=request.format)

        # File write
        filename = request.filename or self._generate_filename(request)
        if request.output_dir:
            import os
            os.makedirs(request.output_dir, exist_ok=True)
            file_path = os.path.join(request.output_dir, filename)
        else:
            file_path = filename

        try:
            with open(file_path, "wb") as f:
                f.write(data)
        except Exception as e:
            return ExportResult.failed(error=f"File write failed: {e}", format=request.format)

        duration = (datetime.now() - start).total_seconds() * 1000
        return ExportResult.ok(
            file_path=file_path,
            filename=filename,
            format=request.format,
            record_count=request.record_count,
        )

    @staticmethod
    def _generate_filename(request: ExportRequest) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = request.format.extension
        name = request.site_name or "export"
        return f"{name}_{timestamp}{ext}"


def create_default_manager() -> ExportManager:
    return ExportManager(
        registry=create_default_registry(),
        validator=ExportValidator(),
    )
