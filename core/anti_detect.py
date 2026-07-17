"""防检测中间件

提供随机 UA 轮换、可配置请求延迟、VPN 出口 IP 检测功能。
所有请求必须经过此模块的中间件处理。
"""

import asyncio
import os
import random
from typing import Any, Optional

import httpx


class RotatingHeaders:
    """随机 UA 轮换与请求头生成

    内置 21 个主流浏览器 UA，涵盖 Chrome / Firefox / Safari / Edge / Opera
    的 Windows / macOS / Linux / Android / iOS 各平台版本。
    """

    USER_AGENTS: list[str] = [
        # Chrome 120 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Chrome 119 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        # Chrome 118 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        # Chrome 120 macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Chrome 120 Linux
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Edge 120 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        # Edge 119 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
        # Firefox 120 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
        # Firefox 119 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0",
        # Firefox 120 macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) Gecko/20100101 Firefox/120.0",
        # Safari 17.1 macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/17.1 Safari/605.1.15",
        # Safari 16.6 macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/16.6 Safari/605.1.15",
        # Chrome 120 Android
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.6099.144 Mobile Safari/537.36",
        # Chrome 120 Android (Samsung)
        "Mozilla/5.0 (Linux; Android 13; SM-S908B) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.6099.144 Mobile Safari/537.36",
        # Chrome iOS 120
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) CriOS/120.0.6099.119 Mobile/15E148 Safari/604.1",
        # Safari iOS 17.1
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
        # Firefox 120 Android
        "Mozilla/5.0 (Android 14; Mobile; rv:120.0) Gecko/120.0 Firefox/120.0",
        # Opera 106 Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 OPR/106.0.0.0",
        # Safari 14.1 macOS (older)
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_6) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/14.1.2 Safari/605.1.15",
        # Firefox 120 Ubuntu
        "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    ]

    LANGUAGE_ACCEPTS: list[str] = [
        "zh-CN,zh;q=0.9,en;q=0.8",
        "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
        "zh-CN,zh;q=0.9",
        "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7",
        "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
        "en;q=0.9,zh-CN;q=0.8",
        "zh-TW,zh;q=0.9,en;q=0.8",
        "zh-CN,zh;q=0.9,en-US;q=0.8",
    ]

    @classmethod
    def get_random_ua(cls) -> str:
        """随机返回一个 User-Agent 字符串"""
        return random.choice(cls.USER_AGENTS)

    @classmethod
    def get_random_headers(
        cls,
        custom_headers: Optional[dict[str, str]] = None,
    ) -> dict[str, str]:
        """生成一组包含随机 UA 和语言偏好请求头

        Args:
            custom_headers: 用户自定义头，会覆盖自动生成的值

        Returns:
            完整的请求头字典
        """
        headers: dict[str, str] = {
            "User-Agent": cls.get_random_ua(),
            "Accept": (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": random.choice(cls.LANGUAGE_ACCEPTS),
            "Accept-Encoding": "gzip, deflate, br",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        }
        if custom_headers:
            headers.update(custom_headers)
        return headers


class RandomDelay:
    """可配置随机请求延迟

    在 ``delay_range`` 范围内随机等待，模拟人类浏览行为。
    """

    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0) -> None:
        """
        Args:
            min_delay: 最小延迟秒数
            max_delay: 最大延迟秒数
        """
        self.min_delay = min_delay
        self.max_delay = max_delay

    @classmethod
    def from_config(cls, config: dict) -> "RandomDelay":
        """从 site_config.yaml 解析延迟配置

        支持两种格式（按优先级）：
        1. ``delay_range: [1.0, 3.0]``
        2. ``rate_limit: { min_delay: 1.0, max_delay: 3.0 }``
        """
        # 优先检查顶层 delay_range
        delay_range = config.get("delay_range")
        if isinstance(delay_range, list) and len(delay_range) >= 2:
            return cls(float(delay_range[0]), float(delay_range[1]))

        # 回退到 rate_limit 子配置
        rate_limit = config.get("rate_limit", {})
        return cls(
            min_delay=float(rate_limit.get("min_delay", 1.0)),
            max_delay=float(rate_limit.get("max_delay", 3.0)),
        )

    async def wait(self) -> None:
        """按配置范围随机等待若干秒"""
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)


class VPNGuard:
    """VPN / 代理出口 IP 检测

    启动时查询当前出口 IP 的地理位置，帮助确认代理是否生效。
    """

    @staticmethod
    async def check_ip() -> Optional[dict[str, Any]]:
        """查询当前出口 IP 的地理位置信息

        Returns:
            含 country / regionName / city / isp / query 的字典，
            请求失败时返回 None。
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get("http://ip-api.com/json/")
                if resp.status_code == 200:
                    return resp.json()
        except Exception:
            pass
        return None

    @staticmethod
    async def print_status() -> None:
        """在控制台打印出口 IP 及系统代理状态"""
        info = await VPNGuard.check_ip()
        proxy = (
            os.environ.get("HTTPS_PROXY")
            or os.environ.get("HTTP_PROXY")
            or os.environ.get("https_proxy")
            or os.environ.get("http_proxy")
            or "未设置"
        )

        print("=" * 50)
        print("  VPN / 代理出口检测")
        print("=" * 50)
        if info:
            print(f"  IP 地址:    {info.get('query', 'N/A')}")
            print(f"  国家:       {info.get('country', 'N/A')}")
            print(f"  地区:       {info.get('regionName', 'N/A')}")
            print(f"  城市:       {info.get('city', 'N/A')}")
            print(f"  运营商:     {info.get('isp', 'N/A')}")
        else:
            print("  ⚠  无法获取 IP 信息（请求超时或被拒绝）")
        print(f"  系统代理:   {proxy}")
        print("=" * 50)
