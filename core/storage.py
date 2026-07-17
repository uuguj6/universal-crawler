"""多后端存储

支持将采集结果保存为 JSON、CSV、Excel 三种格式。
输出根路径统一为 ``C:/Users/13719/Desktop/data/``，
按 ``站点名 / 日期 / `` 自动归类。
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# ── 常量 ──────────────────────────────────────────────────────────────

OUTPUT_ROOT = Path("C:/Users/13719/Desktop/data")


# ── 入口 ──────────────────────────────────────────────────────────────

async def save_data(
    data: List[Dict[str, Any]],
    config: dict,
    site_name: str,
) -> Path:
    """将采集数据写入指定格式的本地文件

    执行流程：
    1. 确定输出格式（优先取 config, 默认 json）
    2. 构建输出目录 ``OUTPUT_ROOT / site_name / date / ``
    3. 按格式调用对应写入函数

    Args:
        data:      采集的结构化数据列表
        config:    site_config.yaml 字典，可含 ``output`` 字段指定格式
        site_name: 站点名称（用于目录命名）

    Returns:
        写入文件的完整路径

    Raises:
        ValueError: 不支持的输出格式
    """
    # 确定输出格式
    output_cfg = config.get("output", {})
    fmt = (output_cfg.get("format") or "json").lower()

    # 构建输出目录
    date_str = datetime.now().strftime("%Y-%m-%d")
    out_dir = OUTPUT_ROOT / _sanitize_name(site_name) / date_str
    out_dir.mkdir(parents=True, exist_ok=True)

    # 写入
    filename = f"数据.{fmt}"
    filepath = out_dir / filename

    writers: dict[str, _WriterFn] = {
        "json": _save_json,
        "csv": _save_csv,
        "excel": _save_excel,
    }

    writer = writers.get(fmt)
    if writer is None:
        raise ValueError(
            f"不支持的输出格式: {fmt}，可选: {', '.join(writers)}"
        )

    writer(data, filepath)
    print(f"  ✔ 已保存 {len(data)} 条数据 → {filepath}")
    return filepath


# ── 写入器类型 ────────────────────────────────────────────────────────

_WriterFn = Any  # (List[Dict], Path) -> None


# ── JSON ──────────────────────────────────────────────────────────────

def _save_json(data: List[Dict[str, Any]], path: Path) -> None:
    """写入 JSON 文件（UTF-8，中文字符不转义）"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── CSV ───────────────────────────────────────────────────────────────

def _save_csv(data: List[Dict[str, Any]], path: Path) -> None:
    """写入 CSV 文件（UTF-8 BOM，兼容 Excel 中文）"""
    if not data:
        path.write_text("", encoding="utf-8-sig")
        return

    fieldnames = list(data[0].keys())
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in data:
            writer.writerow(row)


# ── Excel ─────────────────────────────────────────────────────────────

def _save_excel(data: List[Dict[str, Any]], path: Path) -> None:
    """写入 Excel (.xlsx) 文件"""
    try:
        from openpyxl import Workbook
    except ImportError:
        raise ImportError(
            "Excel 输出需要安装 openpyxl:\n  pip install openpyxl"
        )

    wb = Workbook()
    ws = wb.active
    ws.title = "数据"

    if data:
        # 写表头
        headers = list(data[0].keys())
        ws.append(headers)
        # 写数据
        for row in data:
            ws.append([row.get(h, "") for h in headers])

    wb.save(path)


# ── 辅助 ──────────────────────────────────────────────────────────────

def _sanitize_name(name: str) -> str:
    """过滤不安全的文件名字符"""
    return "".join(c if c.isalnum() or c in "._- " else "_" for c in name)


def get_output_root() -> Path:
    """获取当前输出根路径（用于外部访问）"""
    return OUTPUT_ROOT
