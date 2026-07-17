"""
Runtime Selector — Plugin Runtime 引擎选择器

Workflow 通过 Runtime Selector 调用正确的 Plugin Engine。
Workflow 不知道具体网站（xiaohongshu/weibo/zhihu），只知道 Plugin Capability。

选择规则（按优先级）:
  1. 如果站点配置了 engine_type → 直接使用指定 Engine
  2. 如果 js_render=true 且 has_login=true → PlaywrightEngine + CredentialManager
  3. 如果 js_render=true → PlaywrightEngine
  4. 默认 → MediaCrawlerEngine（纯 HTTP + BS4）
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from plugin.context import PluginContext


class RuntimeEngineType(str, Enum):
    """Runtime Engine 类型"""
    MEDIACRAWLER = "mediacrawler"       # 静态页面引擎（requests+BS4，默认）
    PLAYWRIGHT = "playwright"           # 浏览器引擎（Playwright）
    FIRECRAWL = "firecrawl"             # Firecrawl API
    CRAWL4AI = "crawl4ai"               # Crawl4AI
    BROWSER_USE = "browser_use"         # Browser Use
    API = "api"                         # 通用 API 引擎
    CREDENTIAL = "credential"           # 凭证管理引擎


class Capability(str, Enum):
    """能力枚举 — 供 Runtime Selector 决策"""
    STATIC_HTML = "static_html"         # 静态 HTML，无需 JS 渲染
    JS_RENDER = "js_render"             # 需要 JS 渲染
    LOGIN_REQUIRED = "login_required"   # 需要登录态
    API_CALL = "api_call"              # 纯 API 调用
    SCROLL_PAGINATE = "scroll_paginate" # 滚动翻页
    IMAGE_DOWNLOAD = "image_download"   # 图片下载
    FILE_PARSE = "file_parse"           # 文件解析


@dataclass
class RuntimeSelection:
    """Runtime Selector 决策结果"""
    engine_type: RuntimeEngineType = RuntimeEngineType.MEDIACRAWLER
    """选中的 Engine 类型"""
    needs_credential: bool = False
    """是否需要 Credential Manager"""
    confidence: float = 1.0
    """决策置信度"""
    reason: str = ""
    """决策理由"""
    site_config: dict[str, Any] = field(default_factory=dict)
    """站点配置（已解析）"""


class RuntimeSelector:
    """Runtime 引擎选择器

    根据站点配置和 Workflow 需求，选择合适的 Plugin Engine。
    Workflow 通过此类选择引擎，不直接知道具体网站名。
    """

    # Engine 类型 → 所需能力 映射
    ENGINE_CAPABILITIES: dict[RuntimeEngineType, set[Capability]] = {
        RuntimeEngineType.MEDIACRAWLER: {
            Capability.STATIC_HTML,
        },
        RuntimeEngineType.PLAYWRIGHT: {
            Capability.JS_RENDER,
            Capability.LOGIN_REQUIRED,
            Capability.SCROLL_PAGINATE,
            Capability.API_CALL,
        },
        RuntimeEngineType.FIRECRAWL: {
            Capability.JS_RENDER,
            Capability.STATIC_HTML,
        },
        RuntimeEngineType.CRAWL4AI: {
            Capability.JS_RENDER,
            Capability.STATIC_HTML,
        },
        RuntimeEngineType.BROWSER_USE: {
            Capability.JS_RENDER,
            Capability.LOGIN_REQUIRED,
            Capability.SCROLL_PAGINATE,
        },
        RuntimeEngineType.API: {
            Capability.API_CALL,
        },
        RuntimeEngineType.CREDENTIAL: set(),
    }

    @staticmethod
    def select(context: PluginContext) -> RuntimeSelection:
        """根据 PluginContext 选择 Runtime Engine

        Args:
            context: Plugin 运行上下文，含 site_config、url、fields 等

        Returns:
            RuntimeSelection 决策结果
        """
        site_config = context.config or {}
        engine_type_str = site_config.get("engine_type", "")

        # 1. 显式指定 engine_type
        if engine_type_str:
            try:
                et = RuntimeEngineType(engine_type_str.lower())
                return RuntimeSelection(
                    engine_type=et,
                    needs_credential=RuntimeSelector._needs_credential(site_config),
                    confidence=1.0,
                    reason=f"显式指定 engine_type={engine_type_str}",
                    site_config=site_config,
                )
            except ValueError:
                pass

        # 2. 从站点配置推断
        js_render = site_config.get("js_render", False)
        strategy_method = site_config.get("strategy", {}).get("method", "")
        cookie_file = site_config.get("cookie_file", "")
        has_login = bool(cookie_file) or site_config.get("has_login", False)

        # 2a. 纯 API 策略
        if strategy_method == "api_only":
            return RuntimeSelection(
                engine_type=RuntimeEngineType.PLAYWRIGHT,
                needs_credential=has_login,
                confidence=0.95,
                reason="strategy.api_only → PlaywrightEngine（执行页面内 API）",
                site_config=site_config,
            )

        # 2b. 需要 JS 渲染 + 登录态
        if js_render and has_login:
            return RuntimeSelection(
                engine_type=RuntimeEngineType.PLAYWRIGHT,
                needs_credential=True,
                confidence=0.95,
                reason="js_render=true + has_login → PlaywrightEngine + CredentialManager",
                site_config=site_config,
            )

        # 2c. 仅需要 JS 渲染
        if js_render:
            return RuntimeSelection(
                engine_type=RuntimeEngineType.PLAYWRIGHT,
                needs_credential=False,
                confidence=0.9,
                reason="js_render=true → PlaywrightEngine",
                site_config=site_config,
            )

        # 3. 默认：MediaCrawler（静态 HTML）
        return RuntimeSelection(
            engine_type=RuntimeEngineType.MEDIACRAWLER,
            needs_credential=False,
            confidence=1.0,
            reason="默认 → MediaCrawlerEngine（静态页面，requests+BS4）",
            site_config=site_config,
        )

    @staticmethod
    def select_by_url(url: str, js_render: bool = False) -> RuntimeSelection:
        """根据 URL 快速选择（粗略判断）"""
        config = {"js_render": js_render}
        ctx = PluginContext(url=url, config=config)
        return RuntimeSelector.select(ctx)

    @staticmethod
    def get_engine_name(selection: RuntimeSelection) -> str:
        """获取 Plugin Manager 中注册的 Plugin 名称"""
        return selection.engine_type.value

    @staticmethod
    def _needs_credential(site_config: dict) -> bool:
        """判断站点是否需要凭证"""
        if site_config.get("has_login", False):
            return True
        if site_config.get("cookie_file", ""):
            return True
        strategy = site_config.get("strategy", {})
        if strategy.get("cookie_file", ""):
            return True
        return False
