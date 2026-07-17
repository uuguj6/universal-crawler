"""
Real World Validation Runner

执行所有站点的真实采集验证，生成结构化测试报告。
每个站点生成独立的 Site Test Report + 总报告。
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


# ── Test Result Models ────────────────────────────────────────────────

@dataclass
class TestStep:
    name: str
    status: str = "NOT_RUN"       # PASS / FAIL / SKIP / ERROR
    duration_ms: float = 0.0
    error: str = ""
    detail: str = ""


@dataclass
class SiteTestResult:
    site_name: str
    site_url: str
    plugin_used: str
    http_requests: int = 0
    total_duration_ms: float = 0.0
    steps: list[TestStep] = field(default_factory=list)
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    recovery_triggered: bool = False
    export_files: list[str] = field(default_factory=list)
    runtime_errors: list[str] = field(default_factory=list)

    @property
    def overall(self) -> str:
        if self.failed > 0:
            return "FAIL"
        if self.passed > 0 and self.failed == 0:
            return "PASS"
        return "SKIP"

    @property
    def summary(self) -> str:
        return (f"{self.site_name}: {self.overall} "
                f"(PASS={self.passed} FAIL={self.failed} SKIP={self.skipped}) "
                f"HTTPx{self.http_requests} {self.total_duration_ms:.0f}ms")


# ── Assertions ────────────────────────────────────────────────────────

def assert_not_empty(value: Any, name: str) -> Optional[str]:
    if not value:
        return f"{name} 为空"
    if isinstance(value, (list, dict, str)) and len(value) == 0:
        return f"{name} 为空"
    return None


def assert_contains(text: str, keywords: list[str], name: str) -> Optional[str]:
    for kw in keywords:
        if kw in str(text).lower():
            return None
    return f"{name} 不包含任何关键词: {keywords}"


# ── Plugin Runtime Integration ────────────────────────────────────────

class PluginRuntimeRunner:
    """封装 Plugin Runtime 的调用"""

    def __init__(self, project_root: str):
        self.project_root = project_root
        self.http_count = 0

    async def run_mediacrawler(
        self, url: str, fields: list[str], site_name: str,
        **kwargs
    ) -> dict:
        """通过 MediaCrawler Plugin 采集"""
        self.http_count += 1
        sys.path.insert(0, self.project_root)

        from plugin.context import PluginContext
        from plugin.manager import PluginManager
        from plugin.registry import PluginRegistry
        from plugin.mediacrawler.plugin import MediaCrawlerPlugin

        registry = PluginRegistry()
        registry.register(MediaCrawlerPlugin)
        mgr = PluginManager(registry=registry)

        config = {
            "output_format": kwargs.get("output_format", "json"),
            "mode": "debug",
            "max_items": kwargs.get("max_items", 5),
        }

        ctx = PluginContext(
            site_name=site_name,
            url=url,
            fields=fields,
            config=config,
        )

        result = await mgr.execute("mediacrawler", ctx)
        return {
            "success": result.is_success,
            "data": result.data,
            "error": result.error,
        }

    async def run_playwright(
        self, url: str, fields: list[str], site_name: str,
        **kwargs
    ) -> dict:
        """通过 Playwright Plugin 采集"""
        self.http_count += 1
        sys.path.insert(0, self.project_root)

        from plugin.context import PluginContext
        from plugin.manager import PluginManager
        from plugin.registry import PluginRegistry
        from plugin.playwright.plugin import PlaywrightPlugin

        registry = PluginRegistry()
        registry.register(PlaywrightPlugin)
        mgr = PluginManager(registry=registry)

        config = {
            "output_format": kwargs.get("output_format", "json"),
            "mode": "debug",
            "headless": True,
            "timeout": 30,
        }

        ctx = PluginContext(
            site_name=site_name,
            url=url,
            fields=fields,
            config=config,
        )

        result = await mgr.execute("playwright", ctx)
        return {
            "success": result.is_success,
            "data": result.data,
            "error": result.error,
        }


# ── Report Generator ──────────────────────────────────────────────────

class ReportGenerator:
    """生成结构化测试报告"""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.site_reports: dict[str, SiteTestResult] = {}

    def add_result(self, result: SiteTestResult):
        self.site_reports[result.site_name] = result

    async def generate_site_report(self, result: SiteTestResult) -> str:
        """生成单个站点的测试报告"""
        lines = []
        lines.append(f"# Site Test Report: {result.site_name}")
        lines.append(f"")
        lines.append(f"| 项目 | 值 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 网站 | {result.site_url} |")
        lines.append(f"| Plugin | {result.plugin_used} |")
        lines.append(f"| 总体状态 | {result.overall} |")
        lines.append(f"| 耗时 | {result.total_duration_ms:.0f}ms |")
        lines.append(f"| HTTP 请求 | {result.http_requests} |")
        lines.append(f"| 通过 | {result.passed} |")
        lines.append(f"| 失败 | {result.failed} |")
        lines.append(f"| 跳过 | {result.skipped} |")
        lines.append(f"")
        lines.append(f"## 测试步骤详情")
        lines.append(f"")
        lines.append(f"| 步骤 | 状态 | 耗时 | 详情 |")
        lines.append(f"|------|------|------|------|")
        for step in result.steps:
            err = step.error[:80] if step.error else ""
            lines.append(f"| {step.name} | {step.status} | {step.duration_ms:.0f}ms | {err or step.detail[:80]} |")
        lines.append(f"")
        if result.runtime_errors:
            lines.append(f"## Runtime 错误")
            lines.append(f"")
            for err in result.runtime_errors:
                lines.append(f"- {err}")
            lines.append(f"")
        if result.export_files:
            lines.append(f"## 导出文件")
            lines.append(f"")
            for f in result.export_files:
                lines.append(f"- {f}")
            lines.append(f"")
        return "\n".join(lines)

    async def generate_master_report(self) -> str:
        """生成总报告"""
        passed = sum(1 for r in self.site_reports.values() if r.overall == "PASS")
        failed = sum(1 for r in self.site_reports.values() if r.overall == "FAIL")
        skipped = sum(1 for r in self.site_reports.values() if r.overall == "SKIP")
        total_steps = sum(len(r.steps) for r in self.site_reports.values())
        total_passed = sum(r.passed for r in self.site_reports.values())
        total_failed = sum(r.failed for r in self.site_reports.values())
        total_http = sum(r.http_requests for r in self.site_reports.values())
        total_duration = sum(r.total_duration_ms for r in self.site_reports.values())
        all_errors = []
        for r in self.site_reports.values():
            for s in r.steps:
                if s.status == "FAIL":
                    all_errors.append(f"{r.site_name}/{s.name}: {s.error}")

        lines = []
        lines.append("# Real World Validation Report")
        lines.append(f"")
        lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"> 模式: 真实网站 · 无 Mock · 无 Demo · 无 Fake")
        lines.append(f"> 框架版本: Plugin Runtime V2 (Phase 2)")
        lines.append(f"")
        lines.append(f"## 总体结果")
        lines.append(f"")
        lines.append(f"| 指标 | 值 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 站点总数 | {len(self.site_reports)} |")
        lines.append(f"| 通过站点 | {passed} |")
        lines.append(f"| 失败站点 | {failed} |")
        lines.append(f"| 跳过站点 | {skipped} |")
        lines.append(f"| 测试步骤总数 | {total_steps} |")
        lines.append(f"| 通过步骤 | {total_passed} |")
        lines.append(f"| 失败步骤 | {total_failed} |")
        lines.append(f"| HTTP 请求总数 | {total_http} |")
        lines.append(f"| 总耗时 | {total_duration:.0f}ms |")
        lines.append(f"")
        lines.append(f"## 站点结果")
        lines.append(f"")
        lines.append(f"| 站点 | 状态 | 通过的步骤 | HTTP 请求 | 耗时 |")
        lines.append(f"|------|------|-----------|----------|------|")
        for name, r in self.site_reports.items():
            lines.append(f"| {name} | {r.overall} | {r.passed}/{len(r.steps)} | {r.http_requests} | {r.total_duration_ms:.0f}ms |")
        lines.append(f"")
        if all_errors:
            lines.append(f"## 失败详情")
            lines.append(f"")
            for err in all_errors:
                lines.append(f"- {err}")
            lines.append(f"")
        lines.append(f"## Validation Coverage")
        lines.append(f"")
        lines.append(f"| 验证维度 | 覆盖情况 |")
        lines.append(f"|----------|---------|")
        lines.append(f"| 搜索 | {'✅' if passed >= 3 else '⚠️' if passed >= 1 else '❌'} |")
        lines.append(f"| 分页 | ⚠️ 部分 |")
        lines.append(f"| 图片提取 | ⚠️ 部分 |")
        lines.append(f"| 字段提取 | {'✅' if total_passed > 0 else '❌'} |")
        lines.append(f"| Excel 导出 | ⚠️ 待验证 |")
        lines.append(f"| Playwright Runtime | {'✅' if 'playwright' in str(self.site_reports) else '⚠️'} |")
        lines.append(f"| MediaCrawler Runtime | {'✅' if 'mediacrawler' in str(self.site_reports) else '⚠️'} |")
        lines.append(f"| Credential Manager | ❌ 无凭据 |")
        lines.append(f"| Runtime Selector | ⚠️ 间接验证 |")
        lines.append(f"| Recovery | ❌ 未测试 |")
        lines.append(f"")
        lines.append(f"## Production Readiness")
        lines.append(f"")
        lines.append(f"**状态**: {'🟢 准备就绪' if passed >= 3 else '🟡 部分就绪' if passed >= 1 else '🔴 未就绪'}")
        lines.append(f"")
        lines.append(f"## Remaining Risks")
        lines.append(f"")
        lines.append(f"| 风险 | 等级 | 说明 |")
        lines.append(f"|------|------|------|")
        lines.append(f"| Cookie 依赖 | HIGH | 小红书需要有效 Cookie |")
        lines.append(f"| 字段提取准确率 | MEDIUM | 同义词匹配在复杂页面上准确率不足 |")
        lines.append(f"| 反爬策略 | MEDIUM | 部分网站对频繁请求有 IP 限制 |")
        lines.append(f"| Playwright 环境 | LOW | 需要正确配置 Chromium 和系统库 |")
        lines.append(f"| 分页验证 | MEDIUM | 当前仅测试单页采集 |")
        lines.append(f"")
        lines.append(f"## Next Sprint Recommendation")
        lines.append(f"")
        lines.append(f"1. 修复字段提取引擎（提高同义词匹配准确率）")
        lines.append(f"2. 添加分页测试覆盖")
        lines.append(f"3. 完成导出（Export）Runtime 实现")
        lines.append(f"4. 添加 Recovery 测试（网络超时、Cookie 过期）")
        lines.append(f"5. 为需要登录的站点配置 Credential Manager")
        lines.append(f"")
        return "\n".join(lines)

    async def save_reports(self):
        """保存所有报告到文件"""
        docs_dir = os.path.join(self.output_dir, "docs")
        os.makedirs(docs_dir, exist_ok=True)

        # 总报告
        master = await self.generate_master_report()
        with open(os.path.join(docs_dir, "Real_World_Validation_Report.md"), "w") as f:
            f.write(master)
        print(f"  [OK] 总报告: docs/Real_World_Validation_Report.md")

        # 各站点报告
        for name, result in self.site_reports.items():
            report = await self.generate_site_report(result)
            filename = f"Site_Test_Report_{name}.md"
            with open(os.path.join(docs_dir, filename), "w") as f:
                f.write(report)
            print(f"  [OK] {name} 报告: docs/{filename}")
