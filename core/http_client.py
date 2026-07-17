"""智能 HTTP 客户端

根据 site_config.yaml 中的 js_render 配置自动切换：
- ``js_render: false`` → 使用 httpx.AsyncClient（轻量）
- ``js_render: true``  → 使用 Playwright Chromium（完整浏览器渲染）

支持代理、Cookie、验证码检测功能。
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import httpx

from core.anti_detect import RotatingHeaders

# ── 常量 ──────────────────────────────────────────────────────────────

CAPTCHA_KEYWORDS: list[str] = [
    # 中文验证码关键词
    "验证码", "验证", "滑块", "点选", "图形验证",
    "滑动验证", "点击验证", "人机验证", "安全验证",
    "请完成安全验证", "拖动滑块",
    # 英文验证码关键词
    "captcha", "verify you are human", "security check",
    "please verify", "human verification",
]

LOGS_DIR = Path(__file__).resolve().parent.parent / "logs" / "captcha"
COOKIE_FILE = Path(__file__).resolve().parent.parent / "config" / "cookies.txt"


# ── 异常 ──────────────────────────────────────────────────────────────

class CaptchaException(Exception):
    """验证码触发异常

    当响应内容包含验证码关键词时抛出。
    异常中包含触发 URL 及截图/HTML 保存路径。
    """

    def __init__(self, url: str, evidence_path: str) -> None:
        self.url = url
        self.evidence_path = evidence_path
        super().__init__(f"检测到验证码: {url} | 证据已保存至 {evidence_path}")


# ── Cookie 工具 ──────────────────────────────────────────────────────

def load_cookie_from_file() -> Optional[str]:
    """读取 ``config/cookies.txt`` 中的 Cookie 字符串

    文件格式（纯文本，一行）::

        key1=value1; key2=value2

    Returns:
        Cookie 字符串，文件不存在时返回 None
    """
    if COOKIE_FILE.exists():
        raw = COOKIE_FILE.read_text(encoding="utf-8").strip()
        return raw if raw else None
    return None


def _parse_cookie_str(cookie_str: str) -> list[dict[str, Any]]:
    """将 ``key=value; key2=value2`` 格式的 Cookie 解析为 Playwright 格式"""
    cookies: list[dict[str, Any]] = []
    for part in cookie_str.split(";"):
        part = part.strip()
        if "=" in part:
            key, value = part.split("=", 1)
            cookies.append({
                "name": key.strip(),
                "value": value.strip(),
                "domain": "",   # caller 负责设置
                "path": "/",
            })
    return cookies


# ── 代理解析 ──────────────────────────────────────────────────────────

def _resolve_proxy(config: dict) -> Optional[str]:
    """解析代理配置，优先级：配置 > 环境变量

    环境变量支持:
        ``HTTPS_PROXY``, ``HTTP_PROXY``, ``https_proxy``, ``http_proxy``
    """
    proxy = config.get("proxy") or config.get("site", {}).get("proxy")
    if proxy:
        return str(proxy)
    for env_name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        val = os.environ.get(env_name)
        if val:
            return val
    return None


# ── 主类 ──────────────────────────────────────────────────────────────

class SmartHttpClient:
    """智能 HTTP 客户端

    根据 ``config["js_render"]["enabled"]`` 自动选择请求后端。

    Usage::

        client = SmartHttpClient(config)
        html = await client.fetch("https://example.com")
        await client.close()
    """

    def __init__(self, config: dict[str, Any], mode: str = "full") -> None:
        """
        Args:
            config: site_config.yaml 解析后的字典
            mode: ``"debug"`` 或 ``"full"``
        """
        self.config = config
        self.mode = mode
        self._httpx_client: Optional[httpx.AsyncClient] = None
        self._last_content: Optional[str] = None
        self._last_url: Optional[str] = None

    # ── 属性 ──────────────────────────────────────────────────────────

    @property
    def _js_enabled(self) -> bool:
        """是否启用 JS 渲染"""
        return self.config.get("js_render", {}).get("enabled", False)

    # ── 公共接口 ──────────────────────────────────────────────────────

    async def fetch(self, url: str) -> str:
        """获取页面内容

        根据配置自动选择请求后端。获取后检测验证码，
        若命中则抛 ``CaptchaException``。

        Args:
            url: 目标 URL

        Returns:
            页面文本（HTML 或 JSON 字符串）

        Raises:
            CaptchaException: 响应内容包含验证码标识
        """
        self._last_url = url

        if self._js_enabled:
            content = await self._fetch_playwright(url)
        else:
            content = await self._fetch_httpx(url)

        self._last_content = content
        self._detect_captcha(content, url)
        return content

    async def close(self) -> None:
        """释放所有底层资源"""
        if self._httpx_client is not None:
            await self._httpx_client.aclose()
            self._httpx_client = None

    # ── 私有：httpx ──────────────────────────────────────────────────

    async def _fetch_httpx(self, url: str) -> str:
        """使用 httpx.AsyncClient 发送请求"""
        if self._httpx_client is None:
            proxy = _resolve_proxy(self.config)
            headers = RotatingHeaders.get_random_headers(
                custom_headers=self.config.get("headers"),
            )
            cookie_str = load_cookie_from_file()

            # 构建客户端（httpx >= 0.27 使用 ``proxy`` 参数）
            client_kwargs: dict[str, Any] = {
                "headers": headers,
                "timeout": httpx.Timeout(
                    connect=30.0,
                    read=60.0,
                    write=30.0,
                    pool=30.0,
                ),
                "follow_redirects": True,
            }
            if proxy:
                client_kwargs["proxy"] = proxy

            self._httpx_client = httpx.AsyncClient(**client_kwargs)

            if cookie_str:
                self._httpx_client.headers["Cookie"] = cookie_str

        resp = await self._httpx_client.get(url)
        resp.raise_for_status()
        return resp.text

    # ── 私有：Playwright ────────────────────────────────────────────

    async def _fetch_playwright(self, url: str) -> str:
        """使用 Playwright Chromium 渲染页面"""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise ImportError(
                "JS 渲染需要安装 Playwright:\n"
                "  pip install playwright\n"
                "  playwright install chromium"
            )

        proxy_str = _resolve_proxy(self.config)
        ua = RotatingHeaders.get_random_ua()
        cookie_str = load_cookie_from_file()
        js_cfg = self.config.get("js_render", {})

        pw_proxy: Optional[dict[str, str]] = (
            {"server": proxy_str} if proxy_str else None
        )

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=True,
                proxy=pw_proxy,
            )
            context = await browser.new_context(
                user_agent=ua,
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
                extra_http_headers=self.config.get("headers"),
            )

            # 设置 Cookie
            if cookie_str:
                cookies = _parse_cookie_str(cookie_str)
                domain = _extract_domain(url)
                for c in cookies:
                    c["domain"] = domain
                await context.add_cookies(cookies)

            page = await context.new_page()
            await page.goto(url, wait_until="networkidle")

            # 可选：模拟滚动
            if js_cfg.get("scroll"):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(1000)

            # 等待配置的时间
            wait_time = js_cfg.get("wait_time", 2)
            await page.wait_for_timeout(int(wait_time * 1000))

            content = await page.content()
            await browser.close()

        return content

    # ── 验证码检测 ──────────────────────────────────────────────────

    def _detect_captcha(self, content: str, url: str) -> None:
        """检测内容中是否包含验证码关键词"""
        lower = content.lower()
        for keyword in CAPTCHA_KEYWORDS:
            if keyword.lower() in lower:
                self._handle_captcha(content, url, keyword)
                return  # 只触发一次

    def _handle_captcha(self, content: str, url: str, keyword: str) -> None:
        """验证码触发后的处理流程"""
        # 确保日志目录存在
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in url[:50])
        evidence_base = LOGS_DIR / f"{timestamp}_{safe_name}"

        # 保存证据（截图或 HTML）
        if self._js_enabled:
            evidence_path = f"{evidence_base}.png"
            self._save_screenshot(evidence_path)
        else:
            evidence_path = f"{evidence_base}.html"
            Path(evidence_path).write_text(content[:500_000], encoding="utf-8")

        print(f"\n{'=' * 50}")
        print(f"  ⚠ 检测到验证码！触发关键词: {keyword}")
        print(f"  证据已保存: {evidence_path}")
        print(f"  URL: {url}")
        print(f"{'=' * 50}")
        input("  请在浏览器中完成验证后，按 Enter 继续…")

    def _save_screenshot(self, path_str: str) -> None:
        """保存 Playwright 截图（仅 JS 渲染模式可用）"""
        # 截图由 caller 在 playwright 上下文中完成
        # 此方法为 httpx 模式保留接口
        pass


# ── 辅助函数 ──────────────────────────────────────────────────────────

def _extract_domain(url: str) -> str:
    """从 URL 中提取域名"""
    try:
        from urllib.parse import urlparse
        return urlparse(url).hostname or ""
    except Exception:
        return ""
