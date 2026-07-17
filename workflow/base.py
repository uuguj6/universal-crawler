"""
Workflow 基础框架

定义 Workflow 系统的核心类型：
    - WorkflowState: 工作流生命周期状态
    - WorkflowStatus: 工作流执行结果状态
    - WorkflowResult: 工作流执行结果
    - WorkflowException: 工作流异常层次
    - BaseWorkflow: 所有 Workflow 的抽象基类
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from command.models import Command
from workflow.context import SiteContext, ContextManager, SiteStatus


# ══════════════════════════════════════════════════════════════════════════
# 工作流生命周期状态
# ══════════════════════════════════════════════════════════════════════════

class WorkflowState(str, Enum):
    """Workflow 生命周期状态

    整个 Workflow 从开始到结束必须经过的状态转换链：

        START → VALIDATE → DISPATCH → WAIT → FINISH
                                             ↘
                                              FAIL
    """
    START = "START"
    """初始状态 — Workflow 刚被创建"""
    VALIDATE = "VALIDATE"
    """校验状态 — 正在校验 Command 和 Context 的合法性"""
    DISPATCH = "DISPATCH"
    """派发状态 — 正在路由到具体 Workflow 实现"""
    WAIT = "WAIT"
    """等待状态 — 具体 Workflow 正在执行"""
    FINISH = "FINISH"
    """完成状态 — Workflow 执行成功"""
    FAIL = "FAIL"
    """失败状态 — Workflow 执行失败"""


class WorkflowStatus(str, Enum):
    """Workflow 执行结果状态"""
    PENDING = "pending"
    """等待执行"""
    RUNNING = "running"
    """正在执行"""
    SUCCESS = "success"
    """执行成功"""
    FAILED = "failed"
    """执行失败"""
    CANCELLED = "cancelled"
    """被用户取消"""
    AWAITING_USER = "awaiting_user"
    """等待用户输入"""


# ══════════════════════════════════════════════════════════════════════════
# 工作流执行结果
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class WorkflowResult:
    """Workflow 执行结果

    每个 Workflow 执行完成后返回的唯一结果对象。
    包含执行状态、关联的 ID、数据负载和错误信息。

    Usage:
        result = WorkflowResult.ok(command_id="cmd_001", context_id="ctx_001")
        result = WorkflowResult.failed("解析页面失败", command_id="cmd_001")
    """
    status: WorkflowStatus = WorkflowStatus.PENDING
    """执行状态"""
    command_id: str = ""
    """关联的 Command ID"""
    context_id: str = ""
    """关联的 Context ID"""
    state: WorkflowState = WorkflowState.START
    """最终生命周期状态"""
    data: dict[str, Any] = field(default_factory=dict)
    """结果数据（各 Workflow 自定义）"""
    error: Optional[str] = None
    """错误信息"""
    preview_data: list[dict[str, Any]] = field(default_factory=list)
    """Preview 数据（最多 2 条）"""
    file_path: Optional[str] = None
    """输出文件路径"""

    @classmethod
    def ok(
        cls,
        command_id: str = "",
        context_id: str = "",
        data: dict[str, Any] | None = None,
        preview_data: list[dict[str, Any]] | None = None,
        file_path: str | None = None,
    ) -> WorkflowResult:
        """创建成功结果"""
        return cls(
            status=WorkflowStatus.SUCCESS,
            state=WorkflowState.FINISH,
            command_id=command_id,
            context_id=context_id,
            data=data or {},
            preview_data=preview_data or [],
            file_path=file_path,
        )

    @classmethod
    def failed(
        cls,
        error: str,
        command_id: str = "",
        context_id: str = "",
        data: dict[str, Any] | None = None,
    ) -> WorkflowResult:
        """创建失败结果"""
        return cls(
            status=WorkflowStatus.FAILED,
            state=WorkflowState.FAIL,
            command_id=command_id,
            context_id=context_id,
            data=data or {},
            error=error,
        )

    @classmethod
    def cancelled(
        cls,
        command_id: str = "",
        context_id: str = "",
    ) -> WorkflowResult:
        """创建取消结果"""
        return cls(
            status=WorkflowStatus.CANCELLED,
            state=WorkflowState.FAIL,
            command_id=command_id,
            context_id=context_id,
            error="用户取消",
        )

    @property
    def is_success(self) -> bool:
        """是否成功"""
        return self.status == WorkflowStatus.SUCCESS

    @property
    def is_failed(self) -> bool:
        """是否失败"""
        return self.status == WorkflowStatus.FAILED

    def __bool__(self) -> bool:
        return self.is_success


# ══════════════════════════════════════════════════════════════════════════
# 异常层次
# ══════════════════════════════════════════════════════════════════════════

class WorkflowError(Exception):
    """Workflow 模块基础异常"""
    pass


class WorkflowValidationError(WorkflowError):
    """Workflow 校验失败（Command 或 Context 不合法）"""
    pass


class WorkflowExecutionError(WorkflowError):
    """Workflow 执行期间发生错误"""
    pass


class WorkflowCancelledError(WorkflowError):
    """Workflow 被用户取消"""
    pass


class WorkflowStateTransitionError(WorkflowError):
    """非法的状态转换"""
    def __init__(self, from_state: WorkflowState, to_state: WorkflowState) -> None:
        self.from_state = from_state
        self.to_state = to_state
        super().__init__(f"非法状态转换: {from_state.value} → {to_state.value}")


# ══════════════════════════════════════════════════════════════════════════
# 状态转换规则
# ══════════════════════════════════════════════════════════════════════════

# 允许的状态转换表
# key: 当前状态 → value: 允许的下一个状态集合
_ALLOWED_TRANSITIONS: dict[WorkflowState, set[WorkflowState]] = {
    WorkflowState.START: {WorkflowState.VALIDATE, WorkflowState.FAIL},
    WorkflowState.VALIDATE: {WorkflowState.DISPATCH, WorkflowState.FAIL},
    WorkflowState.DISPATCH: {WorkflowState.WAIT, WorkflowState.FAIL},
    WorkflowState.WAIT: {WorkflowState.FINISH, WorkflowState.FAIL},
    WorkflowState.FINISH: set(),  # 终点
    WorkflowState.FAIL: set(),    # 终点
}


def validate_state_transition(
    from_state: WorkflowState,
    to_state: WorkflowState,
) -> bool:
    """检查状态转换是否合法

    Args:
        from_state: 当前状态
        to_state: 目标状态

    Returns:
        True 表示转换合法

    Raises:
        WorkflowStateTransitionError: 转换非法
    """
    allowed = _ALLOWED_TRANSITIONS.get(from_state, set())
    if to_state not in allowed:
        raise WorkflowStateTransitionError(from_state, to_state)
    return True


# ══════════════════════════════════════════════════════════════════════════
# BaseWorkflow
# ══════════════════════════════════════════════════════════════════════════

class BaseWorkflow(ABC):
    """Workflow 抽象基类

    所有具体 Workflow 必须继承此类并实现 execute() 方法。

    execute() 是 Workflow 的唯一入口。
    Workflow 的全部业务逻辑在 execute() 内部编排。

    Usage:
        class MyWorkflow(BaseWorkflow):
            name = "my_workflow"
            description = "我的工作流"

            async def execute(self, command, context):
                # 业务逻辑...
                return WorkflowResult.ok(...)
    """

    name: str = ""
    """Workflow 名称（唯一标识，用于路由匹配）"""
    description: str = ""
    """Workflow 描述"""

    # ── 核心抽象方法 ──────────────────────────────────────────────────

    @abstractmethod
    async def execute(
        self,
        command: Command,
        context: SiteContext,
    ) -> WorkflowResult:
        """执行 Workflow

        这是所有 Workflow 的唯一执行入口。
        子类必须实现此方法。

        Args:
            command: 触发本 Workflow 的 Command
            context: 当前站点上下文

        Returns:
            WorkflowResult 对象
        """
        ...

    # ── 生命周期钩子 ──────────────────────────────────────────────────

    async def on_start(self, context: SiteContext) -> None:
        """Workflow 开始时的钩子

        可用于初始化资源、记录开始时间等。
        """
        pass

    async def on_finish(
        self,
        context: SiteContext,
        result: WorkflowResult,
    ) -> None:
        """Workflow 成功完成时的钩子

        可用于清理资源、记录完成状态等。
        """
        pass

    async def on_fail(
        self,
        context: SiteContext,
        error: Exception,
    ) -> None:
        """Workflow 失败时的钩子

        可用于清理资源、记录错误日志等。
        """
        pass

    # ── 业务接口（Runtime） ─────────────────────────────────────────

    async def analyze_page(self, context: SiteContext) -> dict:
        """分析页面结构，返回推荐字段

        发送 HTTP 请求 → 解析 HTML → 识别列表 → 推荐字段。
        Returns: {"fields": {"标题": 0.9, ...}, "site_name": "...", "keyword": "..."}
        """
        import re as _re
        from bs4 import BeautifulSoup as _BS

        html = await self._fetch_page(context.site.entry_url)
        if not html:
            return {"fields": {}, "site_name": "", "keyword": ""}

        soup = _BS(html, "lxml")

        # Site name from title
        site_name = soup.title.get_text(strip=True)[:30] if soup.title else ""

        # Field detection via text pattern matching on list items
        field_scores = {}
        list_items = self._find_list_items(soup)
        if list_items:
            for item in list_items:
                texts = []
                for el in item.find_all(["span", "p", "h1", "h2", "h3", "h4", "a", "small", "td"]):
                    t = el.get_text(strip=True)
                    if t and len(t) < 200:
                        texts.append(t)
                for t in texts:
                    if _re.match(r"^[\u00a5$\u00a3\u20ac]?\d+[\.\d]*(\u4e07|k|K)?$", t.strip()):
                        field_scores["\u4ef7\u683c"] = field_scores.get("\u4ef7\u683c", 0) + 0.5
                    elif _re.match(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", t):
                        field_scores["\u65e5\u671f"] = field_scores.get("\u65e5\u671f", 0) + 0.4
                    elif 5 < len(t) < 80:
                        field_scores["\u6807\u9898"] = field_scores.get("\u6807\u9898", 0) + 0.3
                        low = t.lower()
                        if any(w in low for w in ["author", "by ", "writer"]):
                            field_scores["\u4f5c\u8005"] = field_scores.get("\u4f5c\u8005", 0) + 0.5
                        if any(w in low for w in ["price", "\u00a5", "$", "\u00a3", "\u20ac"]):
                            field_scores["\u4ef7\u683c"] = field_scores.get("\u4ef7\u683c", 0) + 0.6
        else:
            for el in soup.find_all(["h1", "h2", "h3", ".title", ".heading"]):
                t = el.get_text(strip=True)
                if t and len(t) < 100:
                    field_scores["\u6807\u9898"] = max(field_scores.get("\u6807\u9898", 0), 0.7)
                    break

        fields = {k: min(v, 1.0) for k, v in sorted(field_scores.items(), key=lambda x: -x[1]) if v > 0.2}

        # Extract keyword from URL
        keyword = ""
        from urllib.parse import urlparse as _up, parse_qs as _pq
        parsed = _up(context.site.entry_url)
        for param in ["q", "keyword", "kw", "search", "query", "wd"]:
            vals = _pq(parsed.query).get(param, [])
            if vals:
                keyword = vals[0]
                break

        return {"fields": fields, "site_name": site_name, "keyword": keyword}

    async def generate_selector(self, context: SiteContext) -> None:
        """生成选择器（Stub - 当前跳过）

        未来由 Understanding Engine 实现。
        当前为空实现。
        """
        pass

    async def preview(self, context: SiteContext) -> list[dict[str, Any]]:
        """执行调试采集（Runtime）

        获取 HTML → 查找列表项 → 逐项提取字段 → 返回 5 条预览。
        """
        html = await self._fetch_page(context.site.entry_url)
        if not html:
            return []

        from bs4 import BeautifulSoup as _BS
        soup = _BS(html, "lxml")
        items = self._find_list_items(soup)
        if not items:
            return []

        fields = context.fields.user_requested or []
        from plugin.mediacrawler.extractor import FieldExtractor as _FE
        extractor = _FE()
        rows = []
        for item in items[:10]:
            row = {}
            for fn in fields:
                result = extractor.extract_field(item, fn)
                row[fn] = result.value
            if any(row.values()):
                rows.append(row)
        return rows[:5]

    async def run_collection(self, context: SiteContext) -> list[dict[str, Any]]:
        """执行全量采集（Runtime）

        翻页获取全部 HTML → 提取列表项 → 逐项提取字段。
        Returns: list[dict] 所有数据行
        """
        import asyncio as _asyncio
        import requests as _req
        from bs4 import BeautifulSoup as _BS
        from plugin.mediacrawler.extractor import FieldExtractor as _FE

        fields = context.fields.user_requested or []
        extractor = _FE()
        all_data = []
        max_pages = 5
        hdrs = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,*/*;q=0.9",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        loop = _asyncio.get_event_loop()

        for page in range(1, max_pages + 1):
            page_url = self._paginate_url(context.site.entry_url, page)
            try:
                html = await loop.run_in_executor(
                    None, lambda: _req.get(page_url, headers=hdrs, timeout=15).text
                )
            except Exception:
                if page == 1:
                    return []
                break

            soup = _BS(html, "lxml")
            items = self._find_list_items(soup)
            if not items:
                if page == 1:
                    return []
                break

            page_data = []
            for item in items:
                row = {}
                for fn in fields:
                    result = extractor.extract_field(item, fn)
                    row[fn] = result.value
                if any(row.values()):
                    page_data.append(row)

            all_data.extend(page_data)
            if page < max_pages:
                await _asyncio.sleep(1.5)

        return all_data

    # ── 工具方法 ──────────────────────────────────────────────────

    @staticmethod
    def _find_list_items(soup) -> list:
        """在 BeautifulSoup 对象中查找列表项容器"""
        for sel in [".quote", ".item", ".post", ".entry", ".card", ".result", ".product",
                      "li", "tr", "article", "[class*=item]", "[class*=card]", "[class*=post]",
                      "[class*=list] > div", "[class*=grid] > div"]:
            containers = soup.select(sel) if "." in sel or "[" in sel else soup.find_all(sel)
            if len(containers) >= 3:
                return containers
        return []

    @staticmethod
    async def _fetch_page(url: str) -> str:
        """获取页面 HTML"""
        import asyncio as _a
        try:
            import requests as _r
            hdrs = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,*/*;q=0.9",
                "Accept-Language": "zh-CN,zh;q=0.9",
            }
            loop = _a.get_event_loop()
            return await loop.run_in_executor(None, lambda: _r.get(url, headers=hdrs, timeout=15).text)
        except Exception:
            return ""

    @staticmethod
    def _paginate_url(url: str, page: int) -> str:
        """翻页 URL 生成"""
        if page <= 1:
            return url
        from urllib.parse import urlparse as _up, urlunparse as _uup, parse_qs as _pqs, urlencode as _ue
        parsed = _up(url)
        params = _pqs(parsed.query, keep_blank_values=True)
        for param in ["page", "p", "offset", "start", "pg"]:
            if param in params:
                params[param] = [str(page)]
                break
        else:
            params["page"] = [str(page)]
        new_query = _ue(params, doseq=True)
        return _uup(parsed._replace(query=new_query))

    # ── 工具方法 ──────────────────────────────────────────────────────

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name})"
