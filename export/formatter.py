"""
ExportFormatter — 导出的统一接口

所有导出格式通过 BaseExportFormatter 实现。
当前仅实现 CSV、JSON、Excel 三种格式。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from export.models import ExportFormat, ExportRequest, ExportResult


class BaseExportFormatter(ABC):
    """导出格式化器接口

    每种导出格式实现一个子类。
    """

    format: ExportFormat = ExportFormat.CSV
    """支持的格式"""

    @abstractmethod
    async def format_data(
        self,
        request: ExportRequest,
    ) -> bytes:
        """将数据格式化为目标格式的字节流

        Args:
            request: 导出请求

        Returns:
            格式化后的字节数据
        """
        ...

    async def validate(
        self,
        request: ExportRequest,
    ) -> list[str]:
        """验证请求是否可以被格式化"""
        errors = []
        if request.is_empty:
            errors.append("没有要导出的数据")
        return errors

    async def get_extension(self) -> str:
        return self.format.extension


class CsvFormatter(BaseExportFormatter):
    """CSV 格式化器 (Runtime)"""
    format = ExportFormat.CSV

    async def format_data(self, request: ExportRequest) -> bytes:
        import csv
        import io

        headers = request.effective_headers
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        for row in request.data:
            writer.writerow([str(row.get(h, "")) for h in headers])
        return output.getvalue().encode("utf-8-sig")


class JsonFormatter(BaseExportFormatter):
    """JSON 格式化器 (Runtime)"""
    format = ExportFormat.JSON

    async def format_data(self, request: ExportRequest) -> bytes:
        import json
        data = request.data
        return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


class ExcelFormatter(BaseExportFormatter):
    """Excel 格式化器 (Runtime)"""
    format = ExportFormat.EXCEL

    async def format_data(self, request: ExportRequest) -> bytes:
        import openpyxl
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = request.site_name or "Data"

        headers = request.effective_headers
        if headers:
            ws.append(headers)

        for row in request.data:
            ws.append([str(row.get(h, "")) for h in headers])

        # Auto-adjust column widths
        for i, header in enumerate(headers, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(12, len(header) * 2)

        output = __import__("io").BytesIO()
        wb.save(output)
        return output.getvalue()


class MarkdownFormatter(BaseExportFormatter):
    """Markdown 格式化器 (Runtime)"""
    format = ExportFormat.MARKDOWN

    async def format_data(self, request: ExportRequest) -> bytes:
        headers = request.effective_headers
        lines = []
        if headers:
            lines.append("| " + " | ".join(headers) + " |")
            lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for row in request.data:
                lines.append("| " + " | ".join(str(row.get(h, "")) for h in headers) + " |")
        return "\n".join(lines).encode("utf-8")


class HtmlFormatter(BaseExportFormatter):
    """HTML 表格格式化器 (Runtime)"""
    format = ExportFormat.HTML

    async def format_data(self, request: ExportRequest) -> bytes:
        headers = request.effective_headers
        html = ["<table border='1'><tr>"]
        if headers:
            html.append("".join(f"<th>{h}</th>" for h in headers))
            html.append("</tr>")
            for row in request.data:
                html.append("<tr>" + "".join(f"<td>{str(row.get(h, ''))}</td>" for h in headers) + "</tr>")
        html.append("</table>")
        return "".join(html).encode("utf-8")


class SqliteFormatter(BaseExportFormatter):
    """SQLite 格式化器 (Runtime)"""
    format = ExportFormat.SQLITE

    async def format_data(self, request: ExportRequest) -> bytes:
        import sqlite3
        import io

        headers = request.effective_headers
        db = sqlite3.connect(":memory:")
        cursor = db.cursor()

        table_name = (request.site_name or "data").replace(" ", "_")
        cols = ", ".join(f'"{h}" TEXT' for h in headers)
        cursor.execute(f'CREATE TABLE "{table_name}" ({cols})')

        placeholders = ", ".join("?" for _ in headers)
        for row in request.data:
            cursor.execute(
                f'INSERT INTO "{table_name}" VALUES ({placeholders})',
                [str(row.get(h, "")) for h in headers],
            )
        db.commit()

        output = io.BytesIO()
        for chunk in db.iterdump():
            output.write(chunk.encode("utf-8"))
        db.close()
        return output.getvalue()
