"""
Workflow Stubs — 所有 7 种 Workflow 的实现

注意：CreateSiteWorkflow 和 DebugWorkflow 已实现为真实 Runtime。
其他 Workflow 仍为 Stub。
"""

from __future__ import annotations

from workflow.base import BaseWorkflow, WorkflowResult
from command.models import Command, CommandParams
from workflow.context import SiteContext


class CreateSiteWorkflow(BaseWorkflow):
    """Workflow 1: 一键建站 (Runtime)"""
    name = "create_site"
    description = "一键建站：分析页面 -> 推荐字段 -> 配置生成"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        url = command.params.url or context.site.entry_url
        fields = command.params.fields or context.fields.user_requested
        if not url:
            return WorkflowResult.failed(error="Missing URL", command_id=command.id, context_id=context.context_id)

        analysis = await self.analyze_page(context)
        preview_data = []
        if analysis["fields"]:
            await self._fetch_page(url)
            preview_data = await self.preview(context)

        result_data = {
            "site_name": analysis.get("site_name", "") or command.params.site_name,
            "entry_url": url,
            "fields": list(fields),
            "detected_fields": analysis.get("fields", {}),
            "total_count": len(preview_data),
        }
        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                  preview_data=preview_data, data=result_data)


class DebugWorkflow(BaseWorkflow):
    """Workflow 2: 调试采集 (Runtime)"""
    name = "debug"
    description = "调试采集：加载已有配置 -> 抓取 2 条预览 -> 展示数据"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        url = context.site.entry_url or command.params.url
        fields = context.fields.user_requested or command.params.fields
        if not url:
            return WorkflowResult.failed(error="No entry URL configured", command_id=command.id, context_id=context.context_id)

        preview_data = await self.preview(context)
        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                  preview_data=preview_data, data={"mode": "debug", "site_name": context.site.name})


class FullRunWorkflow(BaseWorkflow):
    """Workflow 3: 全量采集 (Runtime)"""
    name = "full_run"
    description = "全量采集：加载已有配置 -> 全量抓取 -> 保存文件"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        all_data = await self.run_collection(context)
        preview_data = all_data[:5] if all_data else []
        file_path = ""
        if all_data:
            from export.engine import ExportEngine as _EE
            from export.models import ExportFormat as _EF
            import os as _os, re as _re
            from datetime import datetime as _dt
            fmt = command.params.output_format or "excel"
            fmt_map = {"excel": _EF.EXCEL, "csv": _EF.CSV, "json": _EF.JSON}
            export_fmt = fmt_map.get(fmt, _EF.EXCEL)
            desktop = _os.path.expanduser("~/Desktop/data" if __import__("sys").platform != "win32"
                                          else _os.path.join(_os.environ.get("USERPROFILE", "C:/Users/Public"), "Desktop", "data"))
            safe_name = _re.sub(r'[\\/:*?"<>|]', "_", context.site.name or "data")
            date_str = _dt.now().strftime("%Y-%m-%d")
            out_dir = _os.path.join(desktop, safe_name, date_str)
            _os.makedirs(out_dir, exist_ok=True)
            engine = _EE()
            ext = {"excel": "xlsx", "csv": "csv", "json": "json"}.get(fmt, "xlsx")
            export_result = await engine.export(data=all_data, format=export_fmt, site_name=safe_name,
                                                 output_dir=out_dir, filename=f"{safe_name}.{ext}")
            if export_result.is_success:
                file_path = str(export_result.file_path)

        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id, preview_data=preview_data,
                                  data={"total_count": len(all_data), "site_name": context.site.name, "file_path": file_path})


class ChangeKeywordWorkflow(BaseWorkflow):
    """Workflow 4: 换词重采 (Stub)"""
    name = "change_keyword"
    description = "换词重采：更新关键词 -> 执行全量采集"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        keyword = command.params.keyword or ""
        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                  data={"keyword": keyword, "site_name": context.site.name})


class ReanalyzeWorkflow(BaseWorkflow):
    """Workflow 5: 增量更新 (Stub)"""
    name = "reanalyze"
    description = "增量更新：重新分析页面 -> 更新选择器 -> Debug"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        await self.analyze_page(context)
        await self.generate_selector(context)
        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                  data={"site_name": context.site.name})


class RebuildWorkflow(BaseWorkflow):
    """Workflow 6: 完全重建 (Stub)"""
    name = "rebuild"
    description = "完全重建：备份 -> 完整重建 -> 对比差异"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                  data={"site_name": context.site.name})


class ExportWorkflow(BaseWorkflow):
    """Workflow 7: 格式转换 (Runtime)"""
    name = "export"
    description = "格式转换：读取已有数据 -> 转换格式 -> 保存文件"

    async def execute(self, command: Command, context: SiteContext) -> WorkflowResult:
        from export.engine import ExportEngine as _EE
        from export.models import ExportFormat as _EF
        import os as _os, re as _re
        from datetime import datetime as _dt

        data = context.extra.get("data", [])
        if not data:
            data = context.fields.user_requested or []

        fmt = command.params.output_format or "excel"
        fmt_map = {"excel": _EF.EXCEL, "csv": _EF.CSV, "json": _EF.JSON}
        export_fmt = fmt_map.get(fmt, _EF.EXCEL)
        desktop = _os.path.expanduser("~/Desktop/data" if __import__("sys").platform != "win32"
                                      else _os.path.join(_os.environ.get("USERPROFILE", "C:/Users/Public"), "Desktop", "data"))
        safe_name = _re.sub(r'[\\/:*?"<>|]', "_", context.site.name or "data")
        date_str = _dt.now().strftime("%Y-%m-%d")
        out_dir = _os.path.join(desktop, safe_name, date_str)
        _os.makedirs(out_dir, exist_ok=True)
        engine = _EE()
        ext = {"excel": "xlsx", "csv": "csv", "json": "json"}.get(fmt, "xlsx")
        result = await engine.export(data=data, format=export_fmt, site_name=safe_name,
                                      output_dir=out_dir, filename=f"{safe_name}.{ext}")
        if result.is_success:
            return WorkflowResult.ok(command_id=command.id, context_id=context.context_id,
                                      data={"file_path": result.file_path, "format": fmt, "site_name": context.site.name})
        return WorkflowResult.failed(error=result.error or "Export failed", command_id=command.id, context_id=context.context_id)


# 所有 Workflow 实例的注册表（lazy import to avoid circular deps）
ALL_WORKFLOWS: list[BaseWorkflow] = []
