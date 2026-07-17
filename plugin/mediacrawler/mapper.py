"""
MediaCrawlerMapper — MediaCrawler 参数/结果映射器

负责命令和结果的格式转换。
所有适配逻辑在 Mapper 中完成，不修改 MediaCrawler 源码。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from command.models import Command, CommandType
from plugin.context import PluginContext
from plugin.result import PluginResult


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawler 接口定义（MediaCrawler 应遵循的契约）
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class MediaCrawlerRequest:
    """MediaCrawler 请求参数

    这是 Adapter 向 MediaCrawler 传递请求的统一格式。
    """
    url: str = ""
    """目标 URL"""
    site_name: str = ""
    """站点名称"""
    fields: list[str] = field(default_factory=list)
    """目标字段"""
    keyword: str = ""
    """搜索关键词"""
    output_format: str = "csv"
    """输出格式: csv / json / excel"""
    max_items: int = 0
    """最大采集数量（0 表示不限制）"""
    mode: str = "debug"
    """采集模式: debug / full"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展参数"""

    @property
    def is_valid(self) -> bool:
        return bool(self.url) and bool(self.site_name)


@dataclass
class MediaCrawlerResponse:
    """MediaCrawler 响应结果"""
    success: bool = False
    """是否成功"""
    data: list[dict[str, Any]] = field(default_factory=list)
    """采集的数据"""
    total_count: int = 0
    """采集总条数"""
    file_path: str = ""
    """输出文件路径"""
    error: str = ""
    """错误信息"""
    duration_ms: float = 0.0
    """耗时（毫秒）"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展信息"""

    def to_plugin_result(self) -> PluginResult:
        """转换为 PluginResult"""
        if self.success:
            result_data = {
                "total_count": self.total_count,
                "file_path": self.file_path,
                "items": self.data,
            }
            # Include extra data (like raw_html) if present
            if self.extra:
                result_data.update(self.extra)
            return PluginResult.ok(
                data=result_data,
                output_files=[self.file_path] if self.file_path else [],
            )
        return PluginResult.failed(error=self.error)


@dataclass
class MappingReport:
    """映射报告"""
    success: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def __bool__(self) -> bool:
        return self.success


# ══════════════════════════════════════════════════════════════════════════
# MediaCrawlerMapper
# ══════════════════════════════════════════════════════════════════════════

class MediaCrawlerMapper:
    """命令与结果的格式映射器

    负责:
        Command → MediaCrawlerRequest
        PluginContext → MediaCrawlerRequest
        MediaCrawlerResponse → PluginResult
        MediaCrawlerResponse → WorkflowResult

    所有映射逻辑在此集中，不修改 MediaCrawler 内部。
    """

    def command_to_request(
        self,
        command: Command,
    ) -> tuple[MediaCrawlerRequest, MappingReport]:
        """将 Command 映射为 MediaCrawlerRequest

        Args:
            command: 系统 Command

        Returns:
            (MediaCrawlerRequest, MappingReport) 元组
        """
        report = MappingReport()
        params = command.params
        request = MediaCrawlerRequest(
            url=params.url or "",
            site_name=params.site_name or params.site_path or "",
            fields=list(params.fields),
            keyword=params.keyword or "",
            output_format=params.output_format or "csv",
            mode="debug" if command.type == CommandType.DEBUG else "full",
        )
        if not request.url and command.type == CommandType.CREATE_SITE:
            report.warnings.append("CREATE_SITE 请求缺少 URL")
        return request, report

    def context_to_request(
        self,
        context: PluginContext,
    ) -> MediaCrawlerRequest:
        """将 PluginContext 映射为 MediaCrawlerRequest

        Args:
            context: Plugin 上下文

        Returns:
            MediaCrawlerRequest
        """
        return MediaCrawlerRequest(
            url=context.url,
            site_name=context.site_name,
            fields=list(context.fields),
            output_format=context.config.get("output_format", "csv"),
            max_items=int(context.config.get("max_items", 0)),
            mode=context.config.get("mode", "debug"),
            extra=dict(context.extra),
        )

    def request_to_context(
        self,
        request: MediaCrawlerRequest,
    ) -> PluginContext:
        """将 MediaCrawlerRequest 反向映射为 PluginContext

        Args:
            request: MediaCrawler 请求

        Returns:
            PluginContext
        """
        return PluginContext(
            site_name=request.site_name,
            url=request.url,
            fields=list(request.fields),
            config={
                "output_format": request.output_format,
                "max_items": request.max_items,
                "mode": request.mode,
            },
        )

    def response_to_plugin_result(
        self,
        response: MediaCrawlerResponse,
    ) -> PluginResult:
        """将 MediaCrawlerResponse 映射为 PluginResult

        Args:
            response: MediaCrawler 响应

        Returns:
            PluginResult
        """
        return response.to_plugin_result()

    async def validate_request(
        self,
        request: MediaCrawlerRequest,
    ) -> MappingReport:
        """验证 MediaCrawlerRequest 的合法性

        Args:
            request: 待验证的请求

        Returns:
            MappingReport
        """
        report = MappingReport(success=True)
        if not request.url:
            report.errors.append("MediaCrawlerRequest 缺少 URL")
            report.success = False
        if not request.site_name:
            report.errors.append("MediaCrawlerRequest 缺少 site_name")
            report.success = False
        return report


# 默认 Mapper 实例
DEFAULT_MAPPER = MediaCrawlerMapper()
