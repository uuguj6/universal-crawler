"""
ExportEngine — 统一导出引擎

Workflow 通过 ExportEngine 导出数据，不得直接操作文件。
"""

from __future__ import annotations

from typing import Any, Optional

from export.models import ExportFormat, ExportRequest, ExportResult, ExportMetadata
from export.manager import ExportManager, create_default_manager
from export.validator import ExportValidator


class ExportEngine:
    """统一导出引擎

    Workflow 通过此引擎导出所有数据。

    Usage:
        engine = ExportEngine()
        result = await engine.export(
            data=[{"标题": "test"}],
            format=ExportFormat.EXCEL,
            site_name="淘宝",
        )
    """

    def __init__(
        self,
        manager: Optional[ExportManager] = None,
    ) -> None:
        self._manager = manager or create_default_manager()

    @property
    def manager(self) -> ExportManager:
        return self._manager

    async def export(
        self,
        data: list[dict[str, Any]],
        format: ExportFormat = ExportFormat.CSV,
        site_name: str = "",
        output_dir: str = "",
        filename: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """导出数据

        Args:
            data: 要导出的数据
            format: 导出格式
            site_name: 站点名
            output_dir: 输出目录
            filename: 文件名
            **kwargs: 额外配置

        Returns:
            ExportResult
        """
        request = ExportRequest(
            format=format,
            data=data,
            site_name=site_name,
            output_dir=output_dir,
            filename=filename,
            config=kwargs,
        )
        return await self._manager.execute(request)

    async def export_request(self, request: ExportRequest) -> ExportResult:
        """直接导出 ExportRequest

        Args:
            request: 导出请求

        Returns:
            ExportResult
        """
        return await self._manager.execute(request)


def create_default_engine() -> ExportEngine:
    """创建默认导出引擎"""
    return ExportEngine()
