"""
Runtime Config — 集中式 Runtime 配置

统一管理所有 Runtime Engine 的全局配置。
不再允许各 adapter 硬编码 Chromium 路径、Cookie 路径等。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


_CHROMIUM_PATHS = [
    os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-linux64/chrome-headless-shell"),
    os.path.expanduser("~/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome"),
    "/tmp/pw-browsers/chromium_headless_shell-1228/chrome-headless-shell-linux64/chrome-headless-shell",
    "/tmp/pw-browsers/chromium-1228/chrome-linux64/chrome",
    os.path.expanduser("~/.cache/ms-playwright/chromium-1148/chrome-linux64/chrome"),
    os.path.expanduser("~/.cache/ms-playwright/chromium-1150/chrome-linux64/chrome"),
]


_COOKIE_DIRS = [
    "config/cookies.json",
    "config/cookies.txt",
]


@dataclass
class RuntimeConfig:
    chromium_path: str = ""
    default_headless: bool = True
    default_viewport: dict = field(default_factory=lambda: {"width": 1920, "height": 1080})
    default_locale: str = "zh-CN"
    default_timezone: str = "Asia/Shanghai"
    default_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    browser_args: list = field(default_factory=lambda: [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
    ])
    browser_env: dict = field(default_factory=lambda: {
        "LD_LIBRARY_PATH": _detect_library_paths(),
    })
    default_timeout: int = 60
    default_delay_range: list[float] = field(default_factory=lambda: [1.0, 3.0])
    max_retries: int = 3
    validate_request: bool = True
    collect_metrics: bool = True
    cookie_search_dirs: list[str] = field(default_factory=lambda: list(_COOKIE_DIRS))
    project_root: str = ""
    _instance: Optional["RuntimeConfig"] = None

    def __post_init__(self):
        if not self.chromium_path:
            self.chromium_path = self._detect_chromium()
        if not self.project_root:
            self.project_root = self._detect_project_root()

    @classmethod
    def get_instance(cls) -> "RuntimeConfig":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def _detect_chromium() -> str:
        for path in _CHROMIUM_PATHS:
            expanded = os.path.expanduser(path)
            if os.path.isfile(expanded) and os.access(expanded, os.X_OK):
                return expanded
        return ""

    @staticmethod
    def _detect_project_root() -> str:
        current = Path(__file__).resolve()
        for parent in current.parents:
            if (parent / "core").is_dir() and (parent / "sites").is_dir():
                return str(parent)
        return str(current.parent.parent.parent)

    def get_cookie_path(self, filename: str = "") -> str:
        if filename:
            if not os.path.isabs(filename):
                return os.path.join(self.project_root, filename)
            return filename
        for rel_path in self.cookie_search_dirs:
            full = os.path.join(self.project_root, rel_path)
            if os.path.isfile(full):
                return full
        return ""


def _detect_library_paths() -> str:
    paths = []
    for p in ["/tmp/libxdamage/usr/lib/x86_64-linux-gnu/"]:
        if os.path.isdir(p):
            paths.append(p)
    existing = os.environ.get("LD_LIBRARY_PATH", "")
    if existing:
        paths.insert(0, existing)
    return ":".join(paths)
