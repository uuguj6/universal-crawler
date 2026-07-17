"""
credential — 统一凭证管理

Credential Manager 成为唯一认证入口。
任何 Plugin 不允许自行读取 Cookie 文件。

架构:
    Plugin
        ↓ (通过 CredentialManager)
    CredentialManager.get_cookies(domain)
        ↓
    CredentialLoader (JSON/k=v/Netscape)
        ↓
    Credential 对象
        ↓
    inject_to_playwright(context, credential)
"""

from plugin.credential.models import (
    Credential,
    CredentialType,
    CookieEntry,
    OAuthCredential,
    ApiKeyCredential,
    BearerTokenCredential,
    SessionCredential,
)
from plugin.credential.manager import (
    CredentialManager,
    CredentialManagerError,
    create_default_manager,
)
from plugin.credential.loader import (
    load_cookies_from_file,
    load_cookies_from_paths,
    load_cookies_from_project,
)

__all__ = [
    "Credential",
    "CredentialType",
    "CookieEntry",
    "OAuthCredential",
    "ApiKeyCredential",
    "BearerTokenCredential",
    "SessionCredential",
    "CredentialManager",
    "CredentialManagerError",
    "create_default_manager",
    "load_cookies_from_file",
    "load_cookies_from_paths",
    "load_cookies_from_project",
]
