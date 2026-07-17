"""
Credential Models — 凭证数据模型

定义所有认证凭证类型的统一数据模型。
Credential Manager 基于此模型管理凭证。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class CredentialType(str, Enum):
    """凭证类型"""
    COOKIE = "cookie"                 # 浏览器 Cookie
    OAUTH = "oauth"                   # OAuth Token
    API_KEY = "api_key"               # API Key
    BEARER_TOKEN = "bearer_token"     # Bearer Token
    SESSION = "session"               # 会话 ID


class CredentialFormat(str, Enum):
    """Cookie 文件格式"""
    JSON = "json"                     # Cookie-Editor 格式 [{name, value, domain, path}]
    KEY_VALUE = "key_value"          # key=value; key2=value2 格式
    NETSCAPE = "netscape"             # Netscape Cookie 文件格式


@dataclass
class CookieEntry:
    """单个 Cookie 条目"""
    name: str = ""
    value: str = ""
    domain: str = ""
    path: str = "/"
    secure: bool = False
    http_only: bool = False
    same_site: str = "Lax"
    expires: Optional[int] = None

    def to_playwright_dict(self) -> dict[str, Any]:
        """转换为 Playwright context.add_cookies() 格式"""
        result: dict[str, Any] = {
            "name": self.name,
            "value": self.value,
            "domain": self.domain,
            "path": self.path,
        }
        if self.secure:
            result["secure"] = True
        if self.http_only:
            result["httpOnly"] = True
        if self.same_site:
            result["sameSite"] = self.same_site
        if self.expires:
            result["expires"] = self.expires
        return result


@dataclass
class OAuthCredential:
    """OAuth 凭证"""
    access_token: str = ""
    token_type: str = "Bearer"
    refresh_token: str = ""
    expires_in: int = 3600
    scope: str = ""
    domain: str = ""


@dataclass
class ApiKeyCredential:
    """API Key 凭证"""
    api_key: str = ""
    header_name: str = "X-API-Key"
    domain: str = ""


@dataclass
class BearerTokenCredential:
    """Bearer Token 凭证"""
    token: str = ""
    domain: str = ""


@dataclass
class SessionCredential:
    """会话凭证"""
    session_id: str = ""
    domain: str = ""
    extra: dict[str, str] = field(default_factory=dict)


@dataclass
class Credential:
    """统一凭证容器

    支持所有凭证类型，根据 type 字段区分。
    使用对应的子结构存储具体数据。
    """
    type: CredentialType = CredentialType.COOKIE
    domain: str = ""
    """所属域名"""
    label: str = ""
    """用户可读的标签"""
    source_file: str = ""
    """来源文件路径（可选）"""
    created_at: str = ""

    # 子结构（根据 type 使用对应的一个）
    cookies: list[CookieEntry] = field(default_factory=list)
    oauth: Optional[OAuthCredential] = None
    api_key: Optional[ApiKeyCredential] = None
    bearer: Optional[BearerTokenCredential] = None
    session: Optional[SessionCredential] = None

    @property
    def is_valid(self) -> bool:
        if self.type == CredentialType.COOKIE:
            return len(self.cookies) > 0
        if self.type == CredentialType.OAUTH and self.oauth:
            return bool(self.oauth.access_token)
        if self.type == CredentialType.API_KEY and self.api_key:
            return bool(self.api_key.api_key)
        if self.type == CredentialType.BEARER_TOKEN and self.bearer:
            return bool(self.bearer.token)
        if self.type == CredentialType.SESSION and self.session:
            return bool(self.session.session_id)
        return False

    def to_playwright_cookies(self) -> list[dict[str, Any]]:
        """转换为 Playwright cookie 列表"""
        if self.type != CredentialType.COOKIE:
            return []
        return [c.to_playwright_dict() for c in self.cookies]
