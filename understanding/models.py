"""
Understanding Models — Page Knowledge 数据模型

定义 Understanding Engine 的完整数据模型。
Workflow 未来只能读取 PageKnowledge，不得直接读取 DOM。

包含:
    - PageType: 页面类型枚举
    - ListType: 列表类型枚举
    - Technology: 技术栈枚举
    - DataType: 数据类型枚举
    - ResourceFormat: 资源格式枚举
    - LinkTarget: 链接目标枚举
    - PaginationType: 翻页类型枚举
    - FieldInfo: 字段信息
    - PaginationInfo: 翻页信息
    - ResourceInfo: 资源信息
    - LinkInfo: 链接信息
    - UnderstandingMetadata: 理解元信息
    - PageKnowledge: 页面知识（顶层模型）
    - UnderstandingResult: 理解结果
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


# ══════════════════════════════════════════════════════════════════════════
# 枚举
# ══════════════════════════════════════════════════════════════════════════

class PageType(str, Enum):
    """页面类型枚举

    识别目标页面属于哪种常见的页面模式。
    """
    SEARCH_RESULT_LIST = "search_result_list"
    """搜索结果列表（淘宝搜索、百度搜索等）"""
    CATEGORY_LIST = "category_list"
    """分类列表页（京东分类、知乎话题等）"""
    DETAIL_PAGE = "detail_page"
    """详情页（商品详情、文章内容等）"""
    RANK_LIST = "rank_list"
    """排行榜（豆瓣Top250、App Store排行等）"""
    FEED_STREAM = "feed_stream"
    """信息流（抖音推荐、微博时间线等）"""
    GALLERY = "gallery"
    """图库/卡片（Pinterest、花瓣等）"""
    TABLE_DATA = "table_data"
    """表格数据（股票行情、统计报表等）"""
    API_RESPONSE = "api_response"
    """纯 API 响应（JSON 数据接口等）"""
    UNKNOWN = "unknown"
    """未识别（兜底）"""


class ListType(str, Enum):
    """列表结构类型"""
    GRID = "grid"
    """网格布局"""
    LIST = "list"
    """线性列表"""
    CARD = "card"
    """卡片布局"""
    TABLE = "table"
    """表格布局"""
    NONE = "none"
    """无列表结构"""


class Technology(str, Enum):
    """页面技术栈"""
    SPA = "spa"
    """单页应用（React/Vue/Angular）"""
    SSR = "ssr"
    """服务端渲染"""
    STATIC = "static"
    """静态页面"""
    AMP = "amp"
    """AMP 页面"""
    UNKNOWN = "unknown"
    """未知"""


class DataType(str, Enum):
    """字段数据类型"""
    TEXT = "text"
    """文本"""
    NUMBER = "number"
    """数字"""
    PRICE = "price"
    """价格"""
    DATE = "date"
    """日期"""
    IMAGE = "image"
    """图片"""
    LINK = "link"
    """链接"""
    RATING = "rating"
    """评分"""
    BOOLEAN = "boolean"
    """布尔值"""
    UNKNOWN = "unknown"
    """未知"""


class PaginationType(str, Enum):
    """翻页类型"""
    URL_PARAMS = "url_params"
    """URL 参数递增（?page=1,2,3...）"""
    URL_PATTERN = "url_pattern"
    """URL 模板替换（{page}）"""
    CLICK_NEXT = "click_next"
    """点击"下一页"按钮"""
    SCROLL = "scroll"
    """无限滚动加载"""
    API_OFFSET = "api_offset"
    """API Offset 分页"""
    NONE = "none"
    """无翻页"""


class ResourceFormat(str, Enum):
    """资源数据格式"""
    JSON = "json"
    HTML = "html"
    PROTOBUF = "protobuf"
    UNKNOWN = "unknown"


class LinkTarget(str, Enum):
    """链接指向类型"""
    DETAIL = "detail"
    """详情页"""
    CATEGORY = "category"
    """分类页"""
    OTHER = "other"
    """其他"""
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    """置信度等级"""
    HIGH = "high"
    """高置信度（>= 0.8）"""
    MEDIUM = "medium"
    """中置信度（>= 0.5）"""
    LOW = "low"
    """低置信度（>= 0.2）"""
    VERY_LOW = "very_low"
    """极低置信度（< 0.2）"""
    NONE = "none"
    """无置信度（0.0）"""


# ══════════════════════════════════════════════════════════════════════════
# 置信度工具
# ══════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class Confidence:
    """统一的置信度表示

    所有 Understanding Engine 的输出都带有置信度。
    """
    value: float = 0.0
    """置信度值（0.0 - 1.0）"""

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def level(self) -> ConfidenceLevel:
        """获取置信度等级"""
        if self.value >= 0.8:
            return ConfidenceLevel.HIGH
        elif self.value >= 0.5:
            return ConfidenceLevel.MEDIUM
        elif self.value >= 0.2:
            return ConfidenceLevel.LOW
        elif self.value > 0.0:
            return ConfidenceLevel.VERY_LOW
        return ConfidenceLevel.NONE

    @property
    def is_high(self) -> bool:
        """是否高置信度"""
        return self.value >= 0.8

    @property
    def is_medium(self) -> bool:
        """是否中置信度"""
        return 0.5 <= self.value < 0.8

    @property
    def is_low(self) -> bool:
        """是否低置信度"""
        return self.value < 0.5

    @classmethod
    def high(cls) -> Confidence:
        return cls(value=0.9)

    @classmethod
    def medium(cls) -> Confidence:
        return cls(value=0.6)

    @classmethod
    def low(cls) -> Confidence:
        return cls(value=0.3)

    @classmethod
    def none(cls) -> Confidence:
        return cls(value=0.0)

    def __bool__(self) -> bool:
        return self.value > 0.0

    def __str__(self) -> str:
        return f"Confidence({self.value:.2f}, {self.level.value})"


# ══════════════════════════════════════════════════════════════════════════
# 嵌套模型
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class FieldInfo:
    """字段信息

    描述一个被识别出的数据字段。
    """
    semantic_name: str = ""
    """语义名称（如"标题"、"价格"）"""
    selector: str = ""
    """建议的选择器表达式"""
    selector_type: str = "css"
    """选择器类型: css / xpath / regex / jsonpath"""
    confidence: Confidence = field(default_factory=Confidence.none)
    """匹配置信度"""
    sample_value: str = ""
    """示例值（如"¥6999.00"）"""
    data_type: DataType = DataType.UNKNOWN
    """字段数据类型"""
    attributes: list[str] = field(default_factory=list)
    """关联的 HTML 属性（href, src, data-id）"""
    position_hint: Optional[dict[str, int]] = None
    """在列表中的位置提示（如 {"row": 0, "col": 1}）"""


@dataclass
class PaginationInfo:
    """翻页信息

    描述页面的翻页机制。
    """
    type: PaginationType = PaginationType.NONE
    """翻页类型"""
    confidence: Confidence = field(default_factory=Confidence.none)
    """检测置信度"""
    param_name: str = ""
    """URL 参数名（url_params 类型时使用）"""
    pattern: str = ""
    """URL 模板（url_pattern 类型时使用）"""
    max_pages: int = 0
    """估计最大页数"""
    next_button_selector: str = ""
    """"下一页"按钮的选择器（click_next 类型时使用）"""
    api_endpoint: str = ""
    """API 端点（api_offset 类型时使用）"""
    api_params: dict[str, str] = field(default_factory=dict)
    """API 参数"""


@dataclass
class ResourceInfo:
    """资源信息

    描述页面上发现的数据资源。
    """
    type: str = ""
    """资源类型: script / api / iframe / image"""
    url: str = ""
    """资源 URL"""
    purpose: str = ""
    """资源用途描述"""
    data_format: ResourceFormat = ResourceFormat.UNKNOWN
    """数据格式"""


@dataclass
class LinkInfo:
    """链接信息

    描述页面上发现的链接模式。
    """
    pattern: str = ""
    """URL 模式（如 "/detail/{id}"）"""
    count: int = 0
    """出现次数"""
    sample: str = ""
    """示例链接"""
    leads_to: LinkTarget = LinkTarget.UNKNOWN
    """链接指向"""


@dataclass
class UnderstandingMetadata:
    """理解元信息

    记录 Understanding Engine 执行过程中的诊断数据。
    """
    url: str = ""
    """分析的 URL"""
    started_at: Optional[datetime] = None
    """分析开始时间"""
    completed_at: Optional[datetime] = None
    """分析完成时间"""
    duration_ms: float = 0.0
    """分析耗时（毫秒）"""
    dom_size: int = 0
    """DOM 节点数量"""
    page_title: str = ""
    """页面标题"""
    requires_js: bool = False
    """是否需要 JS 渲染"""
    requires_login: bool = False
    """是否需要登录"""
    has_captcha_risk: bool = False
    """是否有验证码风险"""
    encoding: str = "utf-8"
    """页面编码"""
    technology: Technology = Technology.UNKNOWN
    """技术栈"""


# ══════════════════════════════════════════════════════════════════════════
# 顶层模型
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class PageKnowledge:
    """页面知识 — Understanding Engine 的核心输出

    这是 Understanding Engine 的完整输出模型。
    Workflow 只能通过 PageKnowledge 获取页面信息，不得直接读取 DOM。

    Usage:
        knowledge = PageKnowledge(
            page_type=PageType.SEARCH_RESULT_LIST,
            page_type_confidence=Confidence.high(),
        )
        knowledge.detected_fields.append(
            FieldInfo(semantic_name="标题", selector="h1.title", confidence=Confidence.high())
        )
    """
    # ── 1. 页面类型 ──────────────────────────────────────────────────
    page_type: PageType = PageType.UNKNOWN
    """页面类型"""
    page_type_confidence: Confidence = field(default_factory=Confidence.none)
    """页面类型置信度"""

    # ── 2. 列表识别 ──────────────────────────────────────────────────
    has_list: bool = False
    """是否存在列表结构"""
    item_selector: str = ""
    """列表项容器选择器"""
    item_count: int = 0
    """可见列表项数量"""
    total_estimate: int = 0
    """总条目估计值（如有翻页）"""
    list_type: ListType = ListType.NONE
    """列表布局类型"""

    # ── 3. 字段识别 ──────────────────────────────────────────────────
    detected_fields: list[FieldInfo] = field(default_factory=list)
    """检测到的字段列表"""

    # ── 4. 翻页识别 ──────────────────────────────────────────────────
    pagination: PaginationInfo = field(default_factory=PaginationInfo)
    """翻页信息"""

    # ── 5. 资源识别 ──────────────────────────────────────────────────
    resources: list[ResourceInfo] = field(default_factory=list)
    """检测到的资源列表"""

    # ── 6. 链接识别 ──────────────────────────────────────────────────
    links: list[LinkInfo] = field(default_factory=list)
    """检测到的链接列表"""

    # ── 7. 元信息 ────────────────────────────────────────────────────
    metadata: UnderstandingMetadata = field(default_factory=UnderstandingMetadata)
    """理解过程的元信息"""

    # ── 扩展字段 ─────────────────────────────────────────────────────
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段"""

    # ── 实例方法 ─────────────────────────────────────────────────────

    @property
    def is_list_page(self) -> bool:
        """是否为列表类页面"""
        return self.page_type in (
            PageType.SEARCH_RESULT_LIST,
            PageType.CATEGORY_LIST,
            PageType.RANK_LIST,
        )

    @property
    def is_detail_page(self) -> bool:
        """是否为详情页"""
        return self.page_type == PageType.DETAIL_PAGE

    @property
    def field_count(self) -> int:
        """检测到的字段数量"""
        return len(self.detected_fields)

    @property
    def high_confidence_fields(self) -> list[FieldInfo]:
        """高置信度字段"""
        return [f for f in self.detected_fields if f.confidence.is_high]

    @property
    def low_confidence_fields(self) -> list[FieldInfo]:
        """低置信度字段"""
        return [f for f in self.detected_fields if f.confidence.is_low]

    def summary(self) -> str:
        """返回人类可读的 Knowledge 摘要"""
        parts = [f"PageType: {self.page_type.value}"]
        if self.metadata.page_title:
            parts.append(f"Title: {self.metadata.page_title[:30]}")
        parts.append(f"Confidence: {self.page_type_confidence.value:.2f}")
        if self.detected_fields:
            parts.append(f"Fields: {len(self.detected_fields)} detected")
        if self.pagination.type != PaginationType.NONE:
            parts.append(f"Pagination: {self.pagination.type.value}")
        return " | ".join(parts)


# ══════════════════════════════════════════════════════════════════════════
# Understanding Result
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class UnderstandingResult:
    """Understanding Engine 的执行结果

    包含分析产生的 PageKnowledge 和执行状态。
    """
    success: bool = False
    """是否成功"""
    knowledge: Optional[PageKnowledge] = None
    """页面知识（成功时）"""
    error: Optional[str] = None
    """错误信息（失败时）"""
    metadata: UnderstandingMetadata = field(default_factory=UnderstandingMetadata)
    """执行元信息"""

    @classmethod
    def ok(cls, knowledge: PageKnowledge) -> UnderstandingResult:
        """创建成功结果"""
        return cls(success=True, knowledge=knowledge, metadata=knowledge.metadata)

    @classmethod
    def failed(cls, error: str, url: str = "") -> UnderstandingResult:
        """创建失败结果"""
        meta = UnderstandingMetadata(url=url)
        return cls(success=False, error=error, metadata=meta)

    def __bool__(self) -> bool:
        return self.success
