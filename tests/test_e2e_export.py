"""
End-to-End Integration Test — Export Runtime

Tests:
  1. CSV export produces valid file
  2. JSON export produces valid file
  3. Excel export produces valid file
  4. File is written to disk
  5. Exported data matches input data
"""

import asyncio
import json
import os
import csv
import tempfile
import pytest

from export.models import ExportRequest, ExportFormat
from export.manager import ExportManager, create_default_manager

SAMPLE_DATA = [
    {"标题": "iPhone 15", "价格": "6999", "销量": "10000"},
    {"标题": "iPhone 14", "价格": "5999", "销量": "8000"},
    {"标题": "MacBook Air", "价格": "8999", "销量": "5000"},
]


class TestExportRuntime:
    """Real export tests that produce actual files"""

    OUTPUT_DIR = tempfile.mkdtemp(prefix="uc_export_")

    def test_csv_export_creates_file(self) -> None:
        """CSV export should create a valid CSV file"""
        mgr = create_default_manager()
        req = ExportRequest(
            format=ExportFormat.CSV,
            data=SAMPLE_DATA,
            site_name="淘宝测试",
            output_dir=self.OUTPUT_DIR,
        )
        result = asyncio.run(mgr.execute(req))
        assert result.is_success
        assert os.path.exists(result.file_path)
        assert result.filename.endswith(".csv")

        # Verify content
        with open(result.file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
            assert len(rows) == 4  # header + 3 data rows
            assert rows[0] == ["标题", "价格", "销量"]
            assert rows[1][0] == "iPhone 15"
            print(f"  CSV file: {result.file_path} ({len(rows)} rows)")

    def test_json_export_creates_file(self) -> None:
        """JSON export should create a valid JSON file"""
        mgr = create_default_manager()
        req = ExportRequest(
            format=ExportFormat.JSON,
            data=SAMPLE_DATA,
            site_name="淘宝测试",
            output_dir=self.OUTPUT_DIR,
        )
        result = asyncio.run(mgr.execute(req))
        assert result.is_success
        assert os.path.exists(result.file_path)

        # Verify content
        with open(result.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert len(data) == 3
            assert data[0]["标题"] == "iPhone 15"
            print(f"  JSON file: {result.file_path} ({len(data)} records)")

    def test_excel_export_creates_file(self) -> None:
        """Excel export should create a valid .xlsx file"""
        mgr = create_default_manager()
        req = ExportRequest(
            format=ExportFormat.EXCEL,
            data=SAMPLE_DATA,
            site_name="淘宝测试",
            output_dir=self.OUTPUT_DIR,
        )
        result = asyncio.run(mgr.execute(req))
        assert result.is_success
        assert os.path.exists(result.file_path)
        assert result.filename.endswith(".xlsx")

        # Verify content
        import openpyxl
        wb = openpyxl.load_workbook(result.file_path)
        ws = wb.active
        assert ws.title == "淘宝测试"
        assert ws.cell(1, 1).value == "标题"
        assert ws.cell(2, 1).value == "iPhone 15"
        assert ws.cell(4, 3).value == "5000"  # row 4, col 3 (销量)
        print(f"  Excel file: {result.file_path} ({ws.max_row} rows, {ws.max_column} cols)")

    def test_export_preserves_data_integrity(self) -> None:
        """All export formats should preserve data correctly"""
        mgr = create_default_manager()
        test_data = [{"商品": "测试", "数值": "123", "备注": "✓★中文"}]

        for fmt in [ExportFormat.CSV, ExportFormat.JSON, ExportFormat.EXCEL]:
            req = ExportRequest(
                format=fmt,
                data=test_data,
                site_name="数据校验",
                output_dir=self.OUTPUT_DIR,
            )
            result = asyncio.run(mgr.execute(req))
            assert result.is_success
            assert result.record_count == 1

            if fmt == ExportFormat.CSV:
                with open(result.file_path, "r", encoding="utf-8-sig") as f:
                    assert "中文" in f.read()
            elif fmt == ExportFormat.JSON:
                with open(result.file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    assert loaded[0]["备注"] == "✓★中文"
            elif fmt == ExportFormat.EXCEL:
                import openpyxl
                wb = openpyxl.load_workbook(result.file_path)
                ws = wb.active
                assert ws.cell(2, 3).value == "✓★中文"

            print(f"  {fmt.value}: data integrity OK")

    def test_export_with_custom_headers(self) -> None:
        """Export should support custom header ordering"""
        mgr = create_default_manager()
        req = ExportRequest(
            format=ExportFormat.CSV,
            data=SAMPLE_DATA,
            headers=["销量", "标题", "价格"],
            site_name="排序测试",
            output_dir=self.OUTPUT_DIR,
        )
        result = asyncio.run(mgr.execute(req))
        assert result.is_success

        with open(result.file_path, "r", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
            assert rows[0] == ["销量", "标题", "价格"]
            assert rows[1][1] == "iPhone 15"  # 标题 is now col 2
            print(f"  Custom headers: {rows[0]} → OK")

    def teardown_method(self) -> None:
        """Clean up exported files"""
        import shutil
        if os.path.exists(self.OUTPUT_DIR):
            shutil.rmtree(self.OUTPUT_DIR, ignore_errors=True)
