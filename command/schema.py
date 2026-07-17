"""
统一 Schema

定义整个 Universal Crawler 项目中所有核心数据类型的统一描述。
以后整个项目只允许使用这一套 Schema。

包含：
    URL        — 统一 URL 类型 + 校验
    Field      — 统一字段类型
    Resource   — 统一选择器/资源引用
    Output     — 统一输出格式
    Keyword    — 统一搜索关键词
    Params     — 统一参数容器
    Status     — 统一状态表示
    Metadata   — 统一元信息
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


# ══════════════════════════════════════════════════════════════════════════
# 1. URL
# ══════════════════════════════════════════════════════════════════════════

# URL 校验正则（支持 http/https）
_URL_PATTERN = re.compile(
    r"^https?://"
    r"([\w.-]+)"                      # 域名
    r"(:[\d]+)?"                      # 端口（可选）
    r"(/[\w\-._~:/?#\[\]@!$&'()*+,;=]*)?"  # 路径 + 查询参数
    r"$",
    re.IGNORECASE,
)

# 常见 URL 协议前缀
_VALID_SCHEMES = ("http://", "https://")


@dataclass(frozen=True)
class URL:
    """统一的 URL 类型

    用法:
        url = URL("https://taobao.com/search?q=手机")
        url.is_valid   # → True
        url.domain     # → "taobao.com"
    """
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise TypeError(f"URL 必须是字符串，收到 {type(self.value).__name__}")

    @property
    def is_valid(self) -> bool:
        return bool(_URL_PATTERN.match(self.value))

    @property
    def domain(self) -> str:
        """提取域名"""
        match = _URL_PATTERN.match(self.value)
        if match:
            return match.group(1)
        return ""

    @property
    def scheme(self) -> str:
        """提取协议"""
        if self.value.startswith("https://"):
            return "https"
        if self.value.startswith("http://"):
            return "http"
        return ""

    def __str__(self) -> str:
        return self.value


def validate_url(value: Any) -> tuple[bool, str]:
    """校验 URL 合法性

    Args:
        value: 待校验的 URL 值

    Returns:
        (is_valid, error_message) 元组
    """
    if not value:
        return False, "URL 不能为空"
    if not isinstance(value, str):
        return False, f"URL 必须是字符串，收到 {type(value).__name__}"
    value = value.strip()
    if not value.startswith(_VALID_SCHEMES):
        return False, f"URL 必须以 http:// 或 https:// 开头，收到: {value[:30]}"
    if not _URL_PATTERN.match(value):
        return False, f"URL 格式不合法: {value[:60]}"
    return True, ""


# ══════════════════════════════════════════════════════════════════════════
# 2. Field
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class Field:
    """统一的字段类型

    描述用户期望采集的一个数据字段。

    用法:
        field = Field(name="标题", hint="商品标题")
        field = Field(name="价格", resource=Resource("span.price", "css"))
    """
    name: str
    """字段名（中文，如"标题"、"价格"）"""

    hint: Optional[str] = None
    """字段提示/说明（帮助 AI 理解字段含义）"""

    resource: Optional[Resource] = None
    """字段对应的资源（选择器等）"""

    required: bool = True
    """是否为必填字段"""

    @property
    def is_valid(self) -> bool:
        return bool(self.name.strip())


def validate_fields(fields: Any) -> tuple[bool, str]:
    """校验字段列表合法性

    Args:
        fields: 待校验的字段列表

    Returns:
        (is_valid, error_message) 元组
    """
    if not fields:
        return False, "字段列表不能为空"
    if not isinstance(fields, (list, tuple)):
        return False, f"字段必须是列表，收到 {type(fields).__name__}"
    if len(fields) == 0:
        return False, "至少需要指定一个字段"
    for i, f in enumerate(fields):
        if not isinstance(f, str) or not f.strip():
            return False, f"第 {i + 1} 个字段无效: 字段名必须是非空字符串"
    return True, ""


# ══════════════════════════════════════════════════════════════════════════
# 3. Resource
# ══════════════════════════════════════════════════════════════════════════

class ResourceType(str, Enum):
    """资源/选择器类型

    遵循 Product Vision 中的选择器优先级:
    CSS > XPath > Regex > JSONPath
    """
    CSS = "css"
    XPATH = "xpath"
    REGEX = "regex"
    JSONPATH = "jsonpath"
    API = "api"          # API 端点
    UNKNOWN = "unknown"


@dataclass
class Resource:
    """统一的资源/选择器类型

    描述一个数据提取的资源引用（选择器、API 端点等）。

    用法:
        Resource("h1.title", "css")
        Resource("//div[@class='price']", "xpath")
        Resource(r"¥(\d+\.?\d*)", "regex")
    """
    value: str
    """资源值（选择器表达式、API 端点等）"""

    type: ResourceType = ResourceType.CSS
    """资源类型"""

    confidence: float = 1.0
    """匹配置信度（0.0 - 1.0）"""

    def __str__(self) -> str:
        return f"[{self.type.value}] {self.value[:40]}"


# ══════════════════════════════════════════════════════════════════════════
# 4. Output
# ══════════════════════════════════════════════════════════════════════════

class OutputFormat(str, Enum):
    """输出格式

    支持 Product Vision 规定的 3 种格式。
    """
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value.lower() in cls._value2member_map_

    @classmethod
    def valid_formats(cls) -> list[str]:
        return [m.value for m in cls]


_VALID_FORMATS = {f.value for f in OutputFormat}


@dataclass
class Output:
    """统一的输出配置

    用法:
        Output(format=OutputFormat.EXCEL)
        Output(format=OutputFormat.CSV)
    """
    format: OutputFormat = OutputFormat.CSV
    """输出格式"""


def validate_output_format(value: Any) -> tuple[bool, str]:
    """校验输出格式合法性

    Args:
        value: 待校验的输出格式

    Returns:
        (is_valid, error_message) 元组
    """
    if not value:
        return True, ""  # 允许空值（使用默认值）
    if not isinstance(value, str):
        return False, f"输出格式必须是字符串，收到 {type(value).__name__}"
    if value.lower() not in _VALID_FORMATS:
        valid = " / ".join(sorted(_VALID_FORMATS))
        return False, f"不支持的输出格式: '{value}'，支持: {valid}"
    return True, ""


# ══════════════════════════════════════════════════════════════════════════
# 5. Keyword
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class Keyword:
    """统一的搜索关键词类型

    用法:
        keyword = Keyword("iPhone 15")
    """
    value: str

    @property
    def is_valid(self) -> bool:
        return bool(self.value.strip())

    def __str__(self) -> str:
        return self.value


# ══════════════════════════════════════════════════════════════════════════
# 6. Params
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class Params:
    """统一的参数容器

    用于传递键值对参数。支持任何可序列化的值。
    """
    data: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __contains__(self, key: str) -> bool:
        return key in self.data

    def __len__(self) -> int:
        return len(self.data)


# ══════════════════════════════════════════════════════════════════════════
# 7. Status
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class Status:
    """统一的状态表示

    用法:
        Status.ok("采集完成")
        Status.error("URL 无效")
    """
    code: str
    """状态码（如 "OK"、"ERROR"、"PENDING"）"""

    message: str = ""
    """状态描述信息"""

    details: dict[str, Any] = field(default_factory=dict)
    """附加详情（可选）"""

    @classmethod
    def ok(cls, message: str = "") -> "Status":
        return cls(code="OK", message=message)

    @classmethod
    def error(cls, message: str) -> "Status":
        return cls(code="ERROR", message=message)

    @classmethod
    def pending(cls, message: str = "") -> "Status":
        return cls(code="PENDING", message=message)

    @property
    def is_ok(self) -> bool:
        return self.code == "OK"

    @property
    def is_error(self) -> bool:
        return self.code == "ERROR"


# ══════════════════════════════════════════════════════════════════════════
# 8. Metadata
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class Metadata:
    """统一的元信息

    用于携带额外的上下文信息。
    """
    version: str = "2.0"
    """Schema 版本号"""

    source: str = ""
    """信息来源标识"""

    created_at: datetime = field(default_factory=datetime.now)
    """创建时间"""

    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段（未来兼容）"""
