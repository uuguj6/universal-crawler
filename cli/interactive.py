#!/usr/bin/env python3
"""
Universal Crawler — Interactive CLI (Presentation Layer Only)

Natural language interface for everyone.
All business logic delegated to Workflow Runtime.

Usage:  python -m cli.interactive
"""

from __future__ import annotations

import asyncio
import os
import re
import signal
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# ── 确保项目根在 sys.path ──────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ── 唯一 Runtime 入口：Workflow ────────────────────────────────────
from workflow.stubs import CreateSiteWorkflow, DebugWorkflow, FullRunWorkflow, ExportWorkflow
from workflow.context import SiteContext, ContextManager
from command.models import Command, CommandType, CommandParams


# ═══════════════════════════════════════════════════════════════════
# Workflow 调用（委托到 Runtime）
# ═══════════════════════════════════════════════════════════════════

async def _run_workflow(wf_class, url: str, fields: list[str],
                         site_name: str = "", mode: str = "debug"):
    """执行 Workflow，返回 (WorkflowResult, Context)"""
    site_name = site_name or "数据采集"
    ctx = ContextManager.create(site_name=site_name, entry_url=url)
    ctx.fields.user_requested = fields

    cmd = Command(
        type=CommandType.DEBUG if mode == "debug" else CommandType.FULL_RUN,
        params=CommandParams(site_name=site_name, url=url, fields=fields),
    )

    wf = wf_class()
    result = await wf.execute(cmd, ctx)
    await wf.on_finish(ctx, result)
    return result, ctx


# ═══════════════════════════════════════════════════════════════════
# 对话状态
# ═══════════════════════════════════════════════════════════════════

class SessionState:
    IDLE = "idle"
    AWAITING_URL = "awaiting_url"
    AWAITING_FIELDS = "awaiting_fields"
    PREVIEWING = "previewing"
    AWAITING_CONFIRM = "awaiting_confirm"
    RUNNING = "running"
    DONE = "done"


@dataclass
class Conversation:
    """完整对话上下文"""
    state: str = SessionState.IDLE
    url: str = ""
    site_name: str = ""
    keyword: str = ""
    detected_fields: dict[str, float] = field(default_factory=dict)
    selected_fields: list[str] = field(default_factory=list)
    preview_data: list[dict[str, Any]] = field(default_factory=list)
    total_count: int = 0
    output_dir: str = ""
    output_file: str = ""
    history: list[dict[str, str]] = field(default_factory=list)

    def add_message(self, role: str, msg: str) -> None:
        self.history.append({"role": role, "msg": msg})
        if len(self.history) > 100:
            self.history = self.history[-50:]

    def summary(self) -> str:
        parts = []
        if self.site_name:
            parts.append(f"网站: {self.site_name}")
        if self.selected_fields:
            parts.append(f"字段: {', '.join(self.selected_fields)}")
        if self.keyword:
            parts.append(f"关键词: {self.keyword}")
        if self.total_count:
            parts.append(f"已采集: {self.total_count}条")
        return " | ".join(parts)


# ═══════════════════════════════════════════════════════════════════
# 输出格式化（遵循技术术语黑名单）
# ═══════════════════════════════════════════════════════════════════

def say(msg: str, end: str = "\n") -> None:
    clean = _filter_terms(msg)
    print(clean, end=end, flush=True)


def _filter_terms(text: str) -> str:
    replacements = [
        (r"(?i)\bselector\b", "数据位置"), (r"(?i)\bcookie\b", "登录信息"),
        (r"(?i)\bcookies?\b", "登录信息"), (r"(?i)\bplaywright\b", "浏览器引擎"),
        (r"(?i)\bplugin\b", "采集模块"), (r"(?i)\bworkflow\b", "处理流程"),
        (r"(?i)\bengine\b", "采集器"), (r"(?i)\bruntime\b", "运行环境"),
        (r"(?i)\bmediacrawler\b", "采集器"), (r"(?i)\bdom\b", "页面结构"),
        (r"(?i)\bxpath\b", "定位方式"), (r"(?i)\bcss\b", "样式选择"),
        (r"(?i)\badapter\b", "适配模块"), (r"(?i)\bparser\b", "数据解析"),
        (r"(?i)\bcrawler\b", "采集器"), (r"(?i)\bpipeline\b", "处理流程"),
        (r"(?i)\bregistry\b", "注册中心"), (r"(?i)\brecovery\b", "恢复机制"),
        (r"(?i)\bexport\b", "导出"), (r"(?i)\bfetch\b", "获取"),
        (r"(?i)\bhttp\b", ""), (r"(?i)\bstatus.code\b", ""),
    ]
    result = text
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result)
    return result


def title(text: str) -> None:
    width = 60
    print(f"\n{'=' * width}")
    print(f"  {text}")
    print(f"{'=' * width}")


def show_help() -> None:
    print()
    print("=" * 60)
    print("  万能爬虫 — 说句话就能采集数据")
    print("=" * 60)
    print()
    print("  常用指令：")
    print("    📝 新网站      — 开始采集一个新网站")
    print("    👀 预览        — 先看几条数据")
    print("    📊 全量        — 采集全部数据")
    print("    🔑 换关键词    — 换个关键词重新采集")
    print("    📋 导出        — 换成其他格式保存")
    print()
    print("  系统指令：")
    print("    ❓ 帮助 / help — 显示本帮助")
    print("    🧹 clear       — 清屏")
    print("    🚪 退出 / exit — 退出程序")
    print()
    print("  💡 试试说：新网站")
    print()


def show_welcome() -> None:
    print()
    print("=" * 60)
    print("  🌐  万能爬虫")
    print("      说句话就能从任何网站采集数据")
    print("=" * 60)
    print()
    print("  💡 试试说「新网站」开始")
    print("  💡 或说「帮助」查看使用说明")
    print()


def show_preview_table(data: list[dict[str, Any]], fields: list[str]) -> None:
    if not data:
        say("  ⚠️ 暂时没有获取到数据。")
        return

    print(f"\n  📋 已获取 {len(data)} 条数据：\n")

    headers = ["#"] + fields[:6]
    col_widths = [3]
    for f in fields[:6]:
        max_w = len(f) * 2
        for row in data:
            val = str(row.get(f, ""))
            w = sum(2 if ord(ch) > 127 else 1 for ch in val[:40])
            max_w = max(max_w, min(w, 40))
        col_widths.append(min(max_w + 2, 42))

    header_line = "  " + " │ ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    sep = "  " + "─".join("─" * w for w in col_widths)

    print(sep)
    print(header_line)
    print(sep)

    for i, row in enumerate(data[:5], 1):
        vals = [str(i).ljust(2)]
        for j, f in enumerate(fields[:6]):
            val = str(row.get(f, ""))
            display = val[:35] + "..." if len(val) > 35 else val
            vals.append(display.ljust(col_widths[j + 1]))
        print("  " + " │ ".join(vals))

    print(sep)
    print()


# ═══════════════════════════════════════════════════════════════════
# 命令解析（自然语言）
# ═══════════════════════════════════════════════════════════════════

def parse_intent(text: str) -> tuple[str, dict[str, str]]:
    t = text.strip().lower()

    if t in ("exit", "quit", "退出", "结束", "再见", "拜拜", "q"):
        return "exit", {}
    if t in ("help", "h", "帮助", "说明", "?", "怎么用"):
        return "help", {}
    if t in ("clear", "cls", "清屏"):
        return "clear", {}
    if any(t.startswith(w) for w in ("新网站", "帮我", "新站点", "new")):
        url = _extract_url(text)
        return ("new_site", {"url": url}) if url else ("new_site", {})
    if t in ("预览", "看看", "查看", "preview", "先看") or t.startswith("看看"):
        return "preview", {}
    if t in ("全量", "全部", "全部采集", "full", "全量采集", "全部导出", "开始采集", "开始"):
        return "full_run", {}
    if any(t.startswith(w) for w in ("换关键词", "换词", "搜索", "搜")):
        kw = text.split(":", 1)[-1].strip() if ":" in text else text[3:].strip()
        if kw and kw != t:
            return "change_keyword", {"keyword": kw}
        return "ask_keyword", {}
    if any(t.startswith(w) for w in ("导出", "保存", "转成", "export", "save")):
        fmt = "excel"
        if "csv" in t:
            fmt = "csv"
        elif "json" in t:
            fmt = "json"
        elif "excel" in t or "xlsx" in t:
            fmt = "excel"
        return "export", {"format": fmt}
    if re.match(r"^[\d\s,\-\.]+$", t) or any(c in t for c in ("标题", "作者", "价格", "名称", "描述", "内容")):
        return "select_fields", {"fields": text}
    if t.startswith("http://") or t.startswith("https://"):
        return "url", {"url": text.strip()}
    if t in ("是", "好", "确认", "y", "yes", "ok", "嗯", "对"):
        return "confirm", {}
    if t in ("否", "不", "不要", "取消", "n", "no", "不用"):
        return "cancel", {}
    if any(t.startswith(w) for w in ("关键词", "keyword")):
        kw = text.split(":", 1)[-1].strip() if ":" in text else text[3:].strip()
        if kw:
            return "change_keyword", {"keyword": kw}

    return "unknown", {"text": text}


def _extract_url(text: str) -> str:
    urls = re.findall(r"https?://[^\s,，。]+", text)
    return urls[0] if urls else ""


# ═══════════════════════════════════════════════════════════════════
# 核心交互循环
# ═══════════════════════════════════════════════════════════════════

class InteractiveCLI:
    def __init__(self):
        self.conv = Conversation()
        self._running = True

    def prompt(self) -> str:
        return "> "

    async def run(self) -> None:
        signal.signal(signal.SIGINT, self._handle_sigint)
        show_welcome()
        while self._running:
            try:
                raw = input(self.prompt()).strip()
            except (EOFError, KeyboardInterrupt):
                self._handle_sigint(None, None)
                continue
            if not raw:
                continue
            self.conv.add_message("user", raw)
            intent, params = parse_intent(raw)
            await self._handle_intent(intent, params, raw)

    def _handle_sigint(self, sig, frame) -> None:
        print()
        say("  👋 下次见！")
        self._running = False
        sys.exit(0)

    async def _handle_intent(self, intent: str, params: dict, raw: str) -> None:
        handlers = {
            "exit": self._cmd_exit, "help": self._cmd_help, "clear": self._cmd_clear,
            "new_site": self._cmd_new_site, "url": self._cmd_url,
            "preview": self._cmd_preview, "full_run": self._cmd_full_run,
            "change_keyword": self._cmd_change_keyword, "ask_keyword": self._cmd_ask_keyword,
            "export": self._cmd_export,
            "select_fields": self._cmd_select_fields,
            "confirm": self._cmd_confirm, "cancel": self._cmd_cancel,
            "unknown": self._cmd_unknown,
        }
        handler = handlers.get(intent, self._cmd_unknown)
        await handler(params, raw)

    # ── Presentation commands ──────────────────────────────────

    async def _cmd_exit(self, params: dict, raw: str) -> None:
        say("  👋 下次见！")
        self._running = False

    async def _cmd_help(self, params: dict, raw: str) -> None:
        show_help()

    async def _cmd_clear(self, params: dict, raw: str) -> None:
        os.system("clear" if sys.platform != "win32" else "cls")
        show_welcome()
        if self.conv.site_name:
            say(f"  📌 当前: {self.conv.summary()}\n")

    async def _cmd_new_site(self, params: dict, raw: str) -> None:
        url = params.get("url", "")
        if url:
            self.conv.url = url
            await self._process_url(url)
        else:
            self.conv.state = SessionState.AWAITING_URL
            say("  📎 好的！把要采集的网页链接发给我。")
            say("     比如 https://quotes.toscrape.com/\n")

    async def _cmd_url(self, params: dict, raw: str) -> None:
        url = params.get("url", "")
        self.conv.url = url
        self.conv.state = SessionState.AWAITING_URL
        await self._process_url(url)

    async def _process_url(self, url: str) -> None:
        """分析 URL → 推荐字段（委托 CreateSiteWorkflow）"""
        say(f"\n  📎 正在分析: {url}")

        result, ctx = await _run_workflow(CreateSiteWorkflow, url, [], mode="debug")
        data = result.data or {}

        detected = data.get("detected_fields", {})
        site_name = data.get("site_name", "") or "数据采集"

        self.conv.site_name = site_name
        self.conv.detected_fields = detected

        if detected:
            say("\n  ✅ 分析完成！这个页面包含以下内容：\n")
            for i, (field, _) in enumerate(detected.items(), 1):
                say(f"    {i}. {field}")
            say("\n  你想采集哪些内容？")
            say("  直接说字段名（逗号分隔），或说「全部」\n")
        else:
            say("\n  ⚠️ 没能自动识别页面内容。")
            say("  请告诉我你想获取哪些信息，比如：标题、价格、作者\n")

        self.conv.state = SessionState.AWAITING_FIELDS

    async def _cmd_select_fields(self, params: dict, raw: str) -> None:
        if self.conv.state != SessionState.AWAITING_FIELDS:
            say("  ⚠️ 现在不需要选择字段。说「新网站」开始采集吧。\n")
            return

        text = params.get("fields", "")
        selected = list(self.conv.detected_fields.keys())

        if text.lower().strip() in ("全部", "all", "所有", "全"):
            selected = list(self.conv.detected_fields.keys()) or ["标题"]
        elif re.match(r"^[\d\s,\-\.]+$", text.strip()):
            indices = [int(x.strip()) for x in re.split(r"[,，\s]+", text) if x.strip().isdigit()]
            field_names = list(self.conv.detected_fields.keys())
            selected = [field_names[i - 1] for i in indices if 1 <= i <= len(field_names)]
        else:
            parts = re.split(r"[,，、\s]+", text)
            for p in parts:
                p = p.strip()
                for fn in self.conv.detected_fields:
                    if p in fn or fn in p:
                        if fn not in selected:
                            selected.append(fn)
                        break
                else:
                    if p and p not in selected:
                        selected.append(p)

        if not selected:
            selected = list(self.conv.detected_fields.keys())[:3] if self.conv.detected_fields else ["标题"]

        self.conv.selected_fields = selected
        say(f"  ✅ 好的，采集：{'、'.join(selected)}\n")
        await self._do_preview()

    async def _cmd_preview(self, params: dict, raw: str) -> None:
        if not self.conv.url:
            say("  ⚠️ 还没有设置采集目标。说「新网站」开始吧。\n")
            return
        if not self.conv.selected_fields:
            say("  ⚠️ 还没有选择要采集的内容。说「全部」试试。\n")
            return
        await self._do_preview()

    async def _do_preview(self) -> None:
        """预览（委托 DebugWorkflow）"""
        self.conv.state = SessionState.PREVIEWING

        result, _ = await _run_workflow(
            DebugWorkflow, self.conv.url, self.conv.selected_fields,
            site_name=self.conv.site_name, mode="debug"
        )
        data = result.preview_data if result.is_success else []

        if not data:
            say("  ⚠️ 暂时没有获取到数据。可能是因为：")
            say("    1. 网站需要登录才能查看")
            say("    2. 内容是通过 JavaScript 动态加载的")
            say("    3. 页面结构比较复杂")
            say("\n  试试换个网站，或者告诉我你想采集什么？\n")
            self.conv.state = SessionState.AWAITING_URL
            return

        self.conv.preview_data = data
        show_preview_table(data, self.conv.selected_fields)

        say("  💡 数据看起来对吗？")
        say("     • 说「全量」→ 开始采集所有数据")
        say("     • 说「换字段」→ 重新选择字段")
        if self.conv.keyword:
            say("     • 说「换关键词」→ 搜索其他内容")
        say("")
        self.conv.state = SessionState.AWAITING_CONFIRM

    async def _cmd_full_run(self, params: dict, raw: str) -> None:
        if not self.conv.url or not self.conv.selected_fields:
            say("  ⚠️ 还没有设置采集目标和字段。说「新网站」开始吧。\n")
            return
        if self.conv.state == SessionState.AWAITING_CONFIRM:
            await self._do_full_run()
        else:
            say("  ⏳ 正在准备采集...")
            if not self.conv.preview_data:
                await self._do_preview()
            else:
                await self._do_full_run()

    async def _do_full_run(self) -> None:
        """全量采集（委托 FullRunWorkflow + ExportWorkflow）"""
        self.conv.state = SessionState.RUNNING
        title("  📊 开始采集全部数据")

        result, _ = await _run_workflow(
            FullRunWorkflow, self.conv.url, self.conv.selected_fields,
            site_name=self.conv.site_name, mode="full"
        )
        data = result.data or {}
        total = data.get("total_count", 0)
        filepath = data.get("file_path", "")

        if total == 0:
            say("  ⚠️ 采集没有获取到数据。\n")
            self.conv.state = SessionState.IDLE
            return

        self.conv.total_count = total
        self.conv.preview_data = result.preview_data or []
        self.conv.output_file = filepath

        say(f"\n  ✅ 采集完成！共 {total} 条数据")

        if filepath:
            say(f"\n  ✅ 已保存到：{filepath}")
        else:
            say("  ⚠️ 文件生成时遇到问题。\n")

        say("\n  💡 还需要其他内容吗？")
        say("     • 说「新网站」→ 采集另一个网站")
        if self.conv.keyword:
            say("     • 说「换关键词」→ 换一个关键词再采集")
        say("     • 说「退出」→ 完成")
        self.conv.state = SessionState.DONE

    async def _cmd_change_keyword(self, params: dict, raw: str) -> None:
        keyword = params.get("keyword", "")
        if not keyword:
            self.conv.state = SessionState.AWAITING_URL
            say("  搜索什么关键词？\n")
            return
        self.conv.keyword = keyword
        say(f"  ✅ 关键词已更新：{keyword}")

        from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
        parsed = urlparse(self.conv.url)
        qparams = parse_qs(parsed.query, keep_blank_values=True)
        for param in ["q", "keyword", "kw", "search", "query", "wd"]:
            if param in qparams:
                qparams[param] = [keyword]
                break
        new_query = urlencode(qparams, doseq=True)
        self.conv.url = urlunparse(parsed._replace(query=new_query))
        await self._do_preview()

    async def _cmd_ask_keyword(self, params: dict, raw: str) -> None:
        say("  搜索什么关键词？\n")

    async def _cmd_export(self, params: dict, raw: str) -> None:
        """导出（委托 ExportWorkflow）"""
        fmt = params.get("format", "excel")

        if not self.conv.preview_data and not self.conv.total_count:
            say("  ⚠️ 还没有采集到数据。说「新网站」开始吧。\n")
            return

        data = self.conv.preview_data
        if not data:
            say("  ⚠️ 没有可以导出的数据。\n")
            return

        say(f"  ⏳ 正在生成 {fmt} 文件...")

        ctx = ContextManager.create(
            site_name=self.conv.site_name or "数据采集",
            entry_url=self.conv.url,
        )
        ctx.extra["data"] = data

        cmd = Command(
            type=CommandType.EXPORT,
            params=CommandParams(
                site_name=self.conv.site_name or "",
                output_format=fmt,
            ),
        )
        wf = ExportWorkflow()
        await wf.initialize()
        result = await wf.execute(cmd, ctx)

        if result.is_success:
            fp = (result.data or {}).get("file_path", "")
            if fp:
                say(f"  ✅ 已保存到：{fp}\n")
                return
        say("  ⚠️ 文件生成时遇到了问题。\n")

    async def _cmd_confirm(self, params: dict, raw: str) -> None:
        if self.conv.state == SessionState.AWAITING_CONFIRM:
            await self._do_full_run()
        else:
            say("  ℹ️ 现在不需要确认。\n")

    async def _cmd_cancel(self, params: dict, raw: str) -> None:
        say("  好的，取消。\n")

    async def _cmd_unknown(self, params: dict, raw: str) -> None:
        text = params.get("text", raw)
        if self.conv.state == SessionState.AWAITING_FIELDS:
            await self._cmd_select_fields({"fields": text}, raw)
            return
        if self.conv.state == SessionState.AWAITING_URL:
            if "." in text and " " not in text:
                await self._cmd_url({"url": f"https://{text}"}, raw)
                return
        say(f"  🤔 没太明白「{text[:30]}」的意思。")
        say("     试试说「新网站」「预览」「全量」或「帮助」\n")


# ═══════════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════════

def main():
    cli = InteractiveCLI()
    try:
        asyncio.run(cli.run())
    except KeyboardInterrupt:
        print()
        say("  👋 下次见！")
    except Exception as e:
        say(f"\n  ⚠️ 程序遇到了意外问题：{e}")
        say("  重新打开即可继续使用。\n")


if __name__ == "__main__":
    main()
