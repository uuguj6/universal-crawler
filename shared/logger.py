"""
统一日志模块

提供带颜色的终端输出和按日期滚动的文件日志。
自动创建 ``logs/`` 目录。

Usage::

    from shared.logger import logger

    logger.info("开始采集")
    logger.warning("响应较慢")
    logger.error("请求失败")
    logger.captcha("检测到验证码，等待人工处理")
"""

import logging
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Dict

# ── 日志目录 ──────────────────────────────────────────────────────────

LOGS_DIR = Path(__file__).resolve().parent.parent / "logs"

# ── 自定义 CAPTCHA 日志级别 ──────────────────────────────────────────
# 值设在 INFO(20) 与 WARNING(30) 之间，保证两个 handler 都能捕获

CAPTCHA_LEVEL = 25
logging.addLevelName(CAPTCHA_LEVEL, "CAPTCHA")

# ── ANSI 颜色定义 ─────────────────────────────────────────────────────

_COLORS: Dict[str, str] = {
    "DEBUG": "\033[36m",        # 青色
    "INFO": "\033[32m",         # 绿色
    "WARNING": "\033[33m",      # 黄色
    "ERROR": "\033[31m",        # 红色
    "CAPTCHA": "\033[35;1m",    # 紫色加粗
    "RESET": "\033[0m",
}


# ── 终端彩色格式化器 ──────────────────────────────────────────────────

class ColoredFormatter(logging.Formatter):
    """为终端日志行包裹 ANSI 颜色代码"""

    def format(self, record: logging.LogRecord) -> str:
        levelname = record.levelname
        color = _COLORS.get(levelname, "")
        reset = _COLORS["RESET"]
        raw = super().format(record)
        return f"{color}{raw}{reset}" if color else raw


# ── 扩展 Logger ──────────────────────────────────────────────────────

class _CrawlerLogger(logging.Logger):
    """扩展标准 Logger，添加 ``captcha()`` 快捷方法"""

    def captcha(self, message: str, *args: Any, **kwargs: Any) -> None:
        """记录 CAPTCHA 级别日志（紫色加粗）

        Args:
            message: 日志消息
        """
        if self.isEnabledFor(CAPTCHA_LEVEL):
            self._log(CAPTCHA_LEVEL, message, args, **kwargs)


# 全局替换 Logger 类，使所有 ``logging.getLogger()`` 调用都返回扩展类型
logging.setLoggerClass(_CrawlerLogger)


# ── 初始化器 ──────────────────────────────────────────────────────────

def _enable_color() -> None:
    """初始化 Windows 终端 ANSI 颜色支持

    优先使用 colorama，回退到 Windows API 调用。
    """
    try:
        import colorama
        colorama.init()
    except ImportError:
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            kernel32.SetConsoleMode(handle, 0x0001 | 0x0002 | 0x0004)
        except Exception:
            pass  # 不支持颜色也不影响功能


def get_logger(name: str = "crawler") -> _CrawlerLogger:
    """获取统一日志器实例

    终端 Handler 带颜色，文件 Handler 写入 ``logs/crawler.log``，
    按天滚动，保留最近 30 天日志。

    Args:
        name: 日志器名称，默认为 ``"crawler"``

    Returns:
        配置完成的日志器（支持 ``.captcha()`` 方法）
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 防止重复注册 Handler
    if logger.handlers:
        return logger  # type: ignore[return-value]

    _enable_color()
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    fmt = "[%(asctime)s] [%(levelname)s] %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    # ── 终端 Handler ──────────────────────────────────────────────
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.DEBUG)
    console.setFormatter(ColoredFormatter(fmt, datefmt=datefmt))
    logger.addHandler(console)

    # ── 文件 Handler（按天滚动，保留 30 天） ──────────────────────
    file_handler = TimedRotatingFileHandler(
        filename=str(LOGS_DIR / "crawler.log"),
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))
    logger.addHandler(file_handler)

    return logger  # type: ignore[return-value]


# ── 模块级单例（绝大多数场景直接导入使用） ──────────────────────────

logger = get_logger()
