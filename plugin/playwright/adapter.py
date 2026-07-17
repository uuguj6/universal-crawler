"""
PlaywrightAdapter — Playwright 适配器（真实实现）

通过 PlaywrightEngine 实现浏览器自动化采集。
替换之前的空桩实现。

支持:
  - 浏览器启动/关闭生命周期管理
  - Cookie 注入
  - 页面导航
  - JS 执行（page.evaluate）
  - DOM 提取
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.playwright.mapper import PlaywrightMapper, PlaywrightRequest, PlaywrightResponse
from plugin.playwright.engine import PlaywrightEngine, BrowserSession
from plugin.credential.manager import CredentialManager


@dataclass
class PlaywrightAdapterConfig:
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True
    collect_metrics: bool = True


@dataclass
class AdapterResult:
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    pw_request: Optional[PlaywrightRequest] = None
    pw_response: Optional[PlaywrightResponse] = None
    duration_ms: float = 0.0
    error: str = ""

    def __bool__(self) -> bool:
        return self.success


class PlaywrightAdapter:
    """Playwright 适配器（真实实现）

    通过 PlaywrightEngine 和 CredentialManager 实现完整浏览器自动化采集。
    """

    def __init__(
        self,
        mapper: Optional[PlaywrightMapper] = None,
        config: Optional[PlaywrightAdapterConfig] = None,
        engine: Optional[PlaywrightEngine] = None,
        credential_mgr: Optional[CredentialManager] = None,
    ) -> None:
        self._mapper = mapper or PlaywrightMapper()
        self._config = config or PlaywrightAdapterConfig()
        self._engine = engine or PlaywrightEngine()
        self._credential_mgr = credential_mgr

    @property
    def mapper(self) -> PlaywrightMapper:
        return self._mapper

    @property
    def engine(self) -> PlaywrightEngine:
        return self._engine

    async def execute(self, context: PluginContext) -> AdapterResult:
        """执行 Playwright 采集

        完整流程:
          1. PluginContext -> PlaywrightRequest（参数映射）
          2. 验证 Request 合法性
          3. 启动浏览器
          4. 注入 Cookie（如果需要）
          5. 导航到目标页面
          6. 执行 JS / 提取 DOM
          7. 关闭浏览器
          8. 返回结果
        """
        start = datetime.now()
        request = self._mapper.context_to_request(context)

        # 1. 验证
        if self._config.validate_request:
            errors = await self._mapper.validate_request(request)
            if errors:
                return AdapterResult(
                    success=False, error="; ".join(errors),
                    duration_ms=(datetime.now() - start).total_seconds() * 1000,
                )

        session: Optional[BrowserSession] = None

        try:
            # 2. 启动浏览器
            session = await self._engine.launch(headless=request.headless)

            # 3. 注入 Cookie
            if request.cookies or (self._credential_mgr and request.url):
                domain = self._extract_domain(request.url)
                if request.cookies:
                    from json import loads as json_loads
                    try:
                        cookie_list = json_loads(request.cookies) if isinstance(request.cookies, str) else request.cookies
                        await self._engine.inject_cookies(session, cookies=cookie_list)
                    except Exception:
                        pass
                elif self._credential_mgr and domain:
                    cred = await self._credential_mgr.get_cookies(domain)
                    if cred and cred.is_valid:
                        await self._engine.inject_cookies(session, credential=cred)

            # 4. 导航到页面
            nav_ok = await self._engine.navigate(
                session, request.url,
                wait_until=request.wait_until,
                timeout=request.timeout,
            )
            if not nav_ok:
                await self._engine.close(session)
                return AdapterResult(
                    success=False, error=f"页面导航失败: {request.url}",
                    duration_ms=(datetime.now() - start).total_seconds() * 1000,
                )

            # 5. 提取数据
            data = await self._extract_data(session, request)

            await self._engine.close(session)
            session = None

            response = PlaywrightResponse(
                success=True, html="",
                data=data, total_count=len(data),
            )
            pr = self._mapper.response_to_plugin_result(response)

            return AdapterResult(
                success=True, plugin_result=pr,
                pw_request=request, pw_response=response,
                duration_ms=(datetime.now() - start).total_seconds() * 1000,
            )

        except Exception as e:
            if session:
                try:
                    await self._engine.close(session)
                except Exception:
                    pass
            return AdapterResult(
                success=False, error=f"Playwright 执行异常: {e}",
                duration_ms=(datetime.now() - start).total_seconds() * 1000,
            )

    async def _extract_data(self, session: BrowserSession, request: PlaywrightRequest) -> list[dict[str, Any]]:
        """从页面提取结构化数据"""
        page = session.page
        if not page:
            return []

        data: list[dict[str, Any]] = []

        if request.fields:
            row: dict[str, Any] = {}
            for field in request.fields:
                try:
                    value = await page.evaluate(
                        """(sel) => {
                            const el = document.querySelector(sel);
                            return el ? el.textContent.trim() : '';
                        }""",
                        field,
                    )
                    row[field] = value or ""
                except Exception:
                    row[field] = ""
            if any(row.values()):
                data.append(row)
        else:
            try:
                title = await page.title()
                text_len = await page.evaluate("document.body?.innerText?.length || 0")
                links = await page.evaluate(
                    """() => Array.from(document.querySelectorAll('a[href]'))
                        .slice(0, 10).map(a => a.href)"""
                )
                data.append({
                    "title": title, "text_length": text_len, "links_found": len(links),
                })
            except Exception:
                pass

        return data

    @staticmethod
    def _extract_domain(url: str) -> str:
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            domain = parsed.netloc or parsed.hostname or ""
            return domain.lower().lstrip("www.")
        except Exception:
            return ""
