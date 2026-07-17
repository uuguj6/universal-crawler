"""
Credential Loader — Cookie 文件加载器

统一加载各种格式的 Cookie 文件。
支持:
  - JSON 格式（Cookie-Editor 导出）
  - key=value 格式（分号分隔）
  - Netscape Cookie 文件格式
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

from plugin.credential.models import (
    CookieEntry,
    Credential,
    CredentialType,
    CredentialFormat,
)


def _detect_format(raw: str) -> CredentialFormat:
    """自动检测 Cookie 文件格式"""
    text = raw.strip()
    if text.startswith("["):
        return CredentialFormat.JSON
    if text.startswith("# Netscape HTTP Cookie File"):
        return CredentialFormat.NETSCAPE
    return CredentialFormat.KEY_VALUE


def _parse_json_cookies(raw: str, domain: str = "") -> list[CookieEntry]:
    """解析 Cookie-Editor JSON 格式"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []

    if not isinstance(data, list):
        return []

    entries: list[CookieEntry] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        name = item.get("name", item.get("Name", ""))
        value = item.get("value", item.get("Value", ""))
        if not name:
            continue
        entries.append(CookieEntry(
            name=str(name),
            value=str(value),
            domain=str(item.get("domain", item.get("Domain", domain))),
            path=str(item.get("path", item.get("Path", "/"))),
            secure=bool(item.get("secure", item.get("Secure", False))),
            http_only=bool(item.get("httpOnly", item.get("HttpOnly", False))),
            same_site=str(item.get("sameSite", item.get("SameSite", "Lax"))),
            expires=item.get("expires", None) or item.get("Expires", None),
        ))
    return entries


def _parse_key_value_cookies(raw: str, domain: str = "") -> list[CookieEntry]:
    """解析 key=value; key2=value2 格式"""
    entries: list[CookieEntry] = []
    for part in raw.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            entries.append(CookieEntry(
                name=k.strip(),
                value=v.strip(),
                domain=domain,
                path="/",
            ))
    return entries


def _parse_netscape_cookies(raw: str, domain: str = "") -> list[CookieEntry]:
    """解析 Netscape Cookie 文件格式"""
    entries: list[CookieEntry] = []
    lines = raw.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            entries.append(CookieEntry(
                domain=parts[0],
                path=parts[2],
                secure=parts[3].lower() == "true",
                expires=int(parts[4]) if parts[4].isdigit() else None,
                name=parts[5],
                value=parts[6],
            ))
    return entries


def load_cookies_from_file(filepath: str, domain: str = "") -> Credential:
    """从文件加载 Cookie 凭证

    Args:
        filepath: Cookie 文件路径
        domain: 默认域名（当 Cookie 条目未指定 domain 时使用）

    Returns:
        Credential 对象
    """
    path = Path(filepath)
    if not path.exists():
        return Credential(
            type=CredentialType.COOKIE,
            domain=domain,
            source_file=filepath,
        )

    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return Credential(
            type=CredentialType.COOKIE,
            domain=domain,
            source_file=filepath,
        )

    fmt = _detect_format(raw)

    if fmt == CredentialFormat.JSON:
        cookies = _parse_json_cookies(raw, domain)
    elif fmt == CredentialFormat.NETSCAPE:
        cookies = _parse_netscape_cookies(raw, domain)
    else:
        cookies = _parse_key_value_cookies(raw, domain)

    return Credential(
        type=CredentialType.COOKIE,
        domain=domain,
        source_file=filepath,
        cookies=cookies,
    )


def load_cookies_from_paths(paths: list[str], domain: str = "") -> tuple[Credential, str]:
    """从多个候选路径加载 Cookie（返回第一个成功的）

    Args:
        paths: 候选文件路径列表
        domain: 默认域名

    Returns:
        (Credential, loaded_path) 元组。未找到时 loaded_path 为空
    """
    for filepath in paths:
        credential = load_cookies_from_file(filepath, domain)
        if credential.is_valid:
            return credential, filepath
    return Credential(type=CredentialType.COOKIE, domain=domain), ""


def load_cookies_from_project(
    project_root: str,
    domain: str,
    cookie_file_config: str = "",
) -> tuple[Credential, str]:
    """从项目标准路径加载 Cookie

    搜索优先级:
      1. cookie_file_config 指定的路径
      2. config/cookies.json
      3. config/cookies.txt

    Args:
        project_root: 项目根目录
        domain: 域名（如 xiaohongshu.com）
        cookie_file_config: site_config 中配置的 cookie_file

    Returns:
        (Credential, loaded_path) 元组
    """
    paths: list[str] = []

    # 1. 配置中指定的路径
    if cookie_file_config:
        full_path = cookie_file_config
        if not os.path.isabs(full_path):
            full_path = os.path.join(project_root, full_path)
        paths.append(full_path)

    # 2. 项目默认路径
    paths.extend([
        os.path.join(project_root, "config", f"cookies_{domain}.json"),
        os.path.join(project_root, "config", "cookies.json"),
        os.path.join(project_root, "config", "cookies.txt"),
    ])

    return load_cookies_from_paths(paths, domain)
