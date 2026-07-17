"""
Playwright Engine — 浏览器生命周期管理器

统一管理 Playwright 浏览器的启动、上下文、页面。
从 sites/douyin/adapter.py 和 sites/xiaohongshu/adapter.py 提取并合并。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.credential.models import Credential
from plugin.runtime.config import RuntimeConfig


@dataclass
class BrowserSession:
    browser: Any = None
    context: Any = None
    page: Any = None
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = False

    @property
    def elapsed_seconds(self) -> float:
        return (datetime.now() - self.created_at).total_seconds()


class PlaywrightEngine:
    def __init__(self, config: Optional[RuntimeConfig] = None):
        self._config = config or RuntimeConfig.get_instance()

    async def launch(self, headless: bool = True) -> BrowserSession:
        from playwright.async_api import async_playwright

        pw = await async_playwright().start()

        env = dict(self._config.browser_env)
        for k, v in os.environ.items():
            if k not in env:
                env[k] = v

        browser = await pw.chromium.launch(
            headless=headless,
            executable_path=self._config.chromium_path or None,
            args=self._config.browser_args,
            env=env,
        )

        context = await browser.new_context(
            viewport=self._config.default_viewport,
            locale=self._config.default_locale,
            timezone_id=self._config.default_timezone,
            user_agent=self._config.default_user_agent,
        )

        page = await context.new_page()
        await page.add_init_script(self._get_stealth_script())

        session = BrowserSession(
            browser=browser,
            context=context,
            page=page,
            is_active=True,
        )
        session.context._pw_instance = pw
        return session

    async def inject_cookies(
        self,
        session: BrowserSession,
        credential: Optional[Credential] = None,
        cookies: Optional[list[dict[str, Any]]] = None,
    ) -> bool:
        try:
            if credential and credential.is_valid:
                await session.context.add_cookies(credential.to_playwright_cookies())
                return True
            elif cookies:
                await session.context.add_cookies(cookies)
                return True
            return False
        except Exception:
            return False

    async def navigate(
        self,
        session: BrowserSession,
        url: str,
        wait_until: str = "domcontentloaded",
        timeout: int = 30,
    ) -> bool:
        try:
            await session.page.goto(url, wait_until=wait_until, timeout=timeout * 1000)
            return True
        except Exception:
            return False

    async def evaluate(
        self,
        session: BrowserSession,
        js_code: str,
        args: dict[str, Any] | None = None,
    ) -> Any:
        if session.page is None:
            return None
        try:
            return await session.page.evaluate(js_code, args or {})
        except Exception:
            return None

    async def close(self, session: BrowserSession) -> None:
        if not session.is_active:
            return
        try:
            if session.page:
                await session.page.close()
        except Exception:
            pass
        try:
            if session.context:
                await session.context.close()
        except Exception:
            pass
        try:
            if session.browser:
                await session.browser.close()
        except Exception:
            pass
        try:
            pw = getattr(session.context, "_pw_instance", None) if session.context else None
            if pw:
                await pw.stop()
        except Exception:
            pass
        session.is_active = False

    def _get_stealth_script(self) -> str:
        from plugin.playwright.stealth import get_stealth_script
        return get_stealth_script()
