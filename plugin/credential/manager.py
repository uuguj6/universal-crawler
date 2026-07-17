"""
Credential Manager — 统一凭证管理器

Credential Manager 成为唯一认证入口。
任何 Plugin 不允许自行读取 Cookie 文件。

管理三类凭证:
  - COOKIE: 浏览器 Cookie
  - OAUTH: OAuth Token（access_token + refresh_token）
  - API_KEY: API Key
  - BEARER_TOKEN: Bearer Token
  - SESSION: 会话 ID
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from plugin.credential.models import (
    CookieEntry,
    Credential,
    CredentialType,
    OAuthCredential,
    ApiKeyCredential,
    BearerTokenCredential,
    SessionCredential,
)
from plugin.credential.loader import (
    load_cookies_from_file,
    load_cookies_from_project,
)


class CredentialManagerError(Exception):
    """凭证管理异常"""
    pass


class CredentialManager:
    """统一凭证管理器

    所有 Plugin 通过此管理器获取凭证。
    不允许直接读取 Cookie 文件。

    Usage:
        mgr = CredentialManager(project_root="/path/to/project")
        cred = await mgr.get_cookies("xiaohongshu.com")
        if cred.is_valid:
            await mgr.inject_to_playwright(playwright_context, cred)
    """

    def __init__(
        self,
        project_root: str = "",
        credential_dir: str = "",
    ):
        self._project_root = project_root or self._detect_project_root()
        self._credential_dir = credential_dir or os.path.join(self._project_root, "config", "credentials")
        self._cache: dict[str, Credential] = {}
        """域名 → Credential 缓存"""

    # ── 公开 API ──────────────────────────────────────────────────

    async def get_cookies(self, domain: str, cookie_file: str = "") -> Credential:
        """获取指定域名的 Cookie

        优先从缓存读取，缓存未命中时从文件加载。

        Args:
            domain: 域名（如 xiaohongshu.com）
            cookie_file: 可选，指定 Cookie 文件路径

        Returns:
            Credential 对象（可能为空但不会抛出异常）
        """
        cache_key = f"cookie:{domain}"

        # 1. 检查缓存
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 2. 从文件加载
        if cookie_file:
            full_path = cookie_file
            if not os.path.isabs(full_path):
                full_path = os.path.join(self._project_root, full_path)
            credential = load_cookies_from_file(full_path, domain)
        else:
            credential, _ = load_cookies_from_project(self._project_root, domain)

        self._cache[cache_key] = credential
        return credential

    async def get_api_key(self, name: str) -> Optional[str]:
        """获取 API Key"""
        # V1: 从环境变量读取（后续可扩展为加密存储）
        return os.environ.get(name.upper(), os.environ.get(name, ""))

    async def get_bearer_token(self, domain: str) -> str:
        """获取 Bearer Token"""
        cache_key = f"bearer:{domain}"
        if cache_key in self._cache:
            cred = self._cache[cache_key]
            if cred and cred.bearer:
                return cred.bearer.token
        return ""

    async def has_credentials(self, domain: str) -> bool:
        """检查是否存在凭证"""
        cred = await self.get_cookies(domain)
        return cred.is_valid

    async def inject_to_playwright(self, context: Any, credential: Credential) -> bool:
        """将 Cookie 注入 Playwright browser context

        Args:
            context: Playwright BrowserContext 对象
            credential: Credential 对象

        Returns:
            是否成功注入
        """
        if credential.type != CredentialType.COOKIE or not credential.is_valid:
            return False
        try:
            cookies = credential.to_playwright_cookies()
            if cookies:
                await context.add_cookies(cookies)
            return True
        except Exception:
            return False

    async def set_cookies(self, domain: str, cookies: list[CookieEntry]) -> None:
        """设置（覆盖）指定域名的 Cookie"""
        credential = Credential(
            type=CredentialType.COOKIE,
            domain=domain,
            cookies=cookies,
        )
        self._cache[f"cookie:{domain}"] = credential

        # 持久化到文件
        await self._persist_credential(domain, credential)

    async def clear_cache(self, domain: str = "") -> None:
        """清除缓存"""
        if domain:
            self._cache.pop(f"cookie:{domain}", None)
            self._cache.pop(f"bearer:{domain}", None)
        else:
            self._cache.clear()

    def list_domains(self) -> list[str]:
        """列出所有已缓存的域名"""
        domains = set()
        for key in self._cache:
            parts = key.split(":", 1)
            if len(parts) == 2:
                domains.add(parts[1])
        return sorted(domains)

    # ── 内部方法 ──────────────────────────────────────────────────

    async def _persist_credential(self, domain: str, credential: Credential) -> None:
        """持久化凭证到文件"""
        try:
            import json
            cred_dir = Path(self._credential_dir)
            cred_dir.mkdir(parents=True, exist_ok=True)

            domain_dir = cred_dir / domain.replace(".", "_")
            domain_dir.mkdir(exist_ok=True)

            if credential.type == CredentialType.COOKIE:
                filepath = domain_dir / "cookies.json"
                data = [
                    {"name": c.name, "value": c.value, "domain": c.domain, "path": c.path}
                    for c in credential.cookies
                ]
                filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass  # 持久化失败不影响主流程

    @staticmethod
    def _detect_project_root() -> str:
        """自动检测项目根目录"""
        current = Path(__file__).resolve()
        for parent in current.parents:
            if (parent / "core").is_dir() and (parent / "sites").is_dir():
                return str(parent)
        return str(current.parent.parent.parent)


def create_default_manager() -> CredentialManager:
    """创建默认 CredentialManager"""
    return CredentialManager()
