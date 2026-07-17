"""
Context System — 统一的运行状态管理

Context 是整个 Universal Crawler 系统中唯一被承认的运行状态。
所有模块（Workflow、Understanding、Engine、Plugin、MCP、CLI）
都必须通过 Context 获取和传递状态，不得直接共享变量。

为什么需要 Context:
    1. 工作流可恢复 — 断网、重启、切换会话都不丢进度
    2. 状态可追踪 — 随时知道当前到了哪一步
    3. 结果可追溯 — 每条数据都能关联到执行它的 Context
    4. 无需 AI 记忆 — Context 替代了 AI 的对话记忆，更可靠
    5. 可审计 — 所有操作都有记录

设计原则:
    - 单一数据源（Single Source of Truth）
    - 整个系统只能存在一个活跃 Context
    - JSON 序列化（便于 AI 读写）
    - 文件持久化到 sites/{site_name}/.context/
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from command.models import CommandType


# ══════════════════════════════════════════════════════════════════════════
# 枚举定义
# ══════════════════════════════════════════════════════════════════════════

class SiteStatus(str, Enum):
    """站点生命周期状态

    对应 Architecture Blueprint 第 9 章状态机定义。
    用于跟踪站点在每个生命阶段的状态。
    """
    NEW = "NEW"
    """新站点，尚未开始任何处理"""
    SITE_CREATED = "SITE_CREATED"
    """目录已创建，配置占位已填充"""
    PAGE_ANALYZED = "PAGE_ANALYZED"
    """页面已分析，PageKnowledge 已生成"""
    SELECTOR_READY = "SELECTOR_READY"
    """选择器已生成并写入配置"""
    DEBUG_READY = "DEBUG_READY"
    """Debug 配置已就绪"""
    PREVIEW_READY = "PREVIEW_READY"
    """已通过 Debug，Preview 数据已展示给用户"""
    USER_CONFIRMED = "USER_CONFIRMED"
    """用户已确认 Preview，同意全量采集"""
    FULL_RUNNING = "FULL_RUNNING"
    """全量采集执行中"""
    COMPLETED = "COMPLETED"
    """全量采集完成"""
    FAILED = "FAILED"
    """采集失败（不可恢复错误）"""
    OUTDATED = "OUTDATED"
    """网站可能已改版，需要重新分析"""


class TaskStatus(str, Enum):
    """任务执行状态"""
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class StepStatus(str, Enum):
    """Workflow 步骤执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    SKIPPED = "skipped"


class FieldConfigStatus(str, Enum):
    """字段配置状态"""
    PENDING = "pending"
    INFERRED = "inferred"
    VERIFIED = "verified"
    FAILED = "failed"
    USER_HELP = "user_help"


# ══════════════════════════════════════════════════════════════════════════
# Context ID
# ══════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class ContextID:
    """Context 唯一标识

    格式: ctx_YYYYMMDD_HHMMSS_xxxxxx_sitename
    """
    value: str

    @classmethod
    def generate(cls, site_name: str = "") -> "ContextID":
        """生成新的唯一 Context ID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        suffix = uuid.uuid4().hex[:6]
        name_part = f"_{site_name}" if site_name else ""
        return cls(value=f"ctx_{timestamp}_{suffix}{name_part}")

    def __str__(self) -> str:
        return self.value


# ══════════════════════════════════════════════════════════════════════════
# 数据模型
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class PaginationConfig:
    """翻页配置"""
    type: str = "url_params"
    """翻页类型: url_params / url_pattern / click_next / scroll / api_offset"""
    param_name: str = "page"
    """翻页参数名"""
    start_from: int = 1
    """起始页码"""
    max_pages: int = 10
    """最大页数"""
    page_size: int = 20
    """每页条目数（API翻页用）"""


@dataclass
class FieldConfig:
    """单个字段的详细配置"""
    name: str
    """字段名（中文）"""
    selector: str = ""
    """选择器表达式"""
    selector_type: str = "css"
    """选择器类型: css / xpath / regex / jsonpath"""
    confidence: float = 0.0
    """匹配置信度（0.0 - 1.0）"""
    sample_value: str = ""
    """示例值"""
    status: FieldConfigStatus = FieldConfigStatus.PENDING
    """字段配置状态"""


@dataclass
class SiteInfo:
    """站点信息"""
    name: str = ""
    """站点中文名"""
    site_path: str = ""
    """sites/ 下的路径"""
    domain: str = ""
    """域名"""
    entry_url: str = ""
    """入口 URL"""
    status: SiteStatus = SiteStatus.NEW
    """当前生命周期状态"""
    version: int = 1
    """站点配置版本号"""
    created_at: Optional[datetime] = None
    """创建时间"""
    last_modified: Optional[datetime] = None
    """最后修改时间"""


@dataclass
class TaskInfo:
    """当前任务信息"""
    command_type: Optional[str] = None
    """正在执行的 Command 类型"""
    command_id: str = ""
    """关联的 Command ID"""
    mode: str = "debug"
    """当前模式: debug / full"""
    keyword: Optional[str] = None
    """搜索关键词"""
    started_at: Optional[datetime] = None
    """任务开始时间"""
    status: TaskStatus = TaskStatus.RUNNING
    """任务状态"""
    current_step: int = 0
    """当前步骤号（从 0 开始）"""
    total_steps: int = 0
    """总步骤数"""
    error_count: int = 0
    """已发生错误次数"""
    retry_count: int = 0
    """当前步骤已重试次数"""


@dataclass
class FieldsInfo:
    """字段配置信息"""
    user_requested: list[str] = field(default_factory=list)
    """用户要求的字段名列表"""
    configured: list[FieldConfig] = field(default_factory=list)
    """已配置的字段详细信息"""
    fill_rate: float = 0.0
    """字段填充率（0.0 - 1.0）"""


@dataclass
class SiteConfig:
    """站点配置快照"""
    site_config_yaml: dict[str, Any] = field(default_factory=dict)
    """site_config.yaml 的内容快照"""
    fields_yaml: dict[str, Any] = field(default_factory=dict)
    """fields.yaml 的内容快照"""
    output_format: str = "csv"
    """输出格式: csv / json / excel"""


@dataclass
class OutputInfo:
    """输出信息"""
    preview_data: list[dict[str, Any]] = field(default_factory=list)
    """Preview 数据（最多 2 条）"""
    full_data_path: Optional[str] = None
    """全量采集文件路径"""
    total_count: int = 0
    """采集总条数"""
    output_format: str = "csv"
    """输出格式"""
    generated_at: Optional[datetime] = None
    """数据生成时间"""


@dataclass
class ContextMetadata:
    """Context 元信息"""
    version: str = "2.0"
    """Context Schema 版本"""
    source: str = "manual"
    """创建来源: claude / cli / api / mcp / test"""
    session_id: str = ""
    """关联的会话 ID"""
    created_at: Optional[datetime] = None
    """Context 创建时间"""
    updated_at: Optional[datetime] = None
    """Context 最后更新时间"""
    archived_at: Optional[datetime] = None
    """Context 归档时间"""


@dataclass
class WorkflowStep:
    """Workflow 执行步骤记录"""
    step_number: int
    """步骤号（从 0 开始）"""
    step_name: str
    """步骤名称"""
    status: StepStatus = StepStatus.PENDING
    """执行状态"""
    started_at: Optional[datetime] = None
    """步骤开始时间"""
    completed_at: Optional[datetime] = None
    """步骤完成时间"""
    error: Optional[str] = None
    """错误信息"""
    retries: int = 0
    """已重试次数"""
    details: dict[str, Any] = field(default_factory=dict)
    """附加信息"""


# ══════════════════════════════════════════════════════════════════════════
# 核心 Context 对象
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class SiteContext:
    """站点上下文 — 整个系统的唯一运行状态

    这是 Universal Crawler 中唯一被承认的状态对象。
    所有模块通过 Context 获取和传递状态。

    使用方式:
        context = ContextManager.create(site_name="淘宝", entry_url="https://taobao.com")
        context.site.status = SiteStatus.SITE_CREATED
        ContextManager.save(context)

        # 读取已有 Context
        context = ContextManager.load("淘宝")
    """
    # ── 1. 任务标识 ──────────────────────────────────────────────────
    context_id: str = ""
    """唯一标识。格式: ctx_YYYYMMDD_HHMMSS_xxxxxx"""

    # ── 2. 当前站点 ──────────────────────────────────────────────────
    site: SiteInfo = field(default_factory=SiteInfo)
    """站点信息"""

    # ── 3. 当前任务 ──────────────────────────────────────────────────
    task: TaskInfo = field(default_factory=TaskInfo)
    """当前任务信息"""

    # ── 4. 字段配置 ──────────────────────────────────────────────────
    fields: FieldsInfo = field(default_factory=FieldsInfo)
    """字段配置信息"""

    # ── 5. 站点配置 ──────────────────────────────────────────────────
    config: SiteConfig = field(default_factory=SiteConfig)
    """站点配置快照"""

    # ── 6. 输出信息 ──────────────────────────────────────────────────
    output: OutputInfo = field(default_factory=OutputInfo)
    """输出信息"""

    # ── 7. Workflow 执行记录 ─────────────────────────────────────────
    workflow_log: list[WorkflowStep] = field(default_factory=list)
    """Workflow 步骤执行记录"""

    # ── 8. 元信息 ────────────────────────────────────────────────────
    metadata: ContextMetadata = field(default_factory=ContextMetadata)
    """Context 元信息"""

    # ── 扩展字段 ─────────────────────────────────────────────────────
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段（未来兼容，Plugin/MCP 等可在此存储特定数据）"""

    # ── 实例方法 ─────────────────────────────────────────────────────

    def summary(self) -> str:
        """返回人类可读的 Context 摘要"""
        parts = [f"Context[{self.context_id}]"]
        if self.site.name:
            parts.append(f"站点:{self.site.name}")
        if self.site.entry_url:
            url_short = self.site.entry_url[:40]
            parts.append(f"URL:{url_short}")
        parts.append(f"状态:{self.site.status.value}")
        if self.fields.user_requested:
            f_str = "、".join(self.fields.user_requested[:3])
            if len(self.fields.user_requested) > 3:
                f_str += f"...共{len(self.fields.user_requested)}个"
            parts.append(f"字段:{f_str}")
        if self.output.total_count > 0:
            parts.append(f"已采:{self.output.total_count}条")
        return " | ".join(parts)

    def to_dict(self) -> dict[str, Any]:
        """将 Context 序列化为字典（用于 JSON 持久化）"""
        return _context_to_dict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SiteContext":
        """从字典反序列化 Context"""
        return _dict_to_context(data)


# ══════════════════════════════════════════════════════════════════════════
# 序列化工具
# ══════════════════════════════════════════════════════════════════════════

def _datetime_to_str(dt: Optional[datetime]) -> Optional[str]:
    """将 datetime 转为 ISO 字符串"""
    if dt is None:
        return None
    return dt.isoformat()


def _str_to_datetime(s: Optional[str]) -> Optional[datetime]:
    """将 ISO 字符串转为 datetime"""
    if s is None or s == "":
        return None
    try:
        return datetime.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def _context_to_dict(ctx: SiteContext) -> dict[str, Any]:
    """将 SiteContext 序列化为纯 Python 字典"""
    return {
        "context_id": ctx.context_id,
        "site": {
            "name": ctx.site.name,
            "site_path": ctx.site.site_path,
            "domain": ctx.site.domain,
            "entry_url": ctx.site.entry_url,
            "status": ctx.site.status.value,
            "version": ctx.site.version,
            "created_at": _datetime_to_str(ctx.site.created_at),
            "last_modified": _datetime_to_str(ctx.site.last_modified),
        },
        "task": {
            "command_type": ctx.task.command_type,
            "command_id": ctx.task.command_id,
            "mode": ctx.task.mode,
            "keyword": ctx.task.keyword,
            "started_at": _datetime_to_str(ctx.task.started_at),
            "status": ctx.task.status.value,
            "current_step": ctx.task.current_step,
            "total_steps": ctx.task.total_steps,
            "error_count": ctx.task.error_count,
            "retry_count": ctx.task.retry_count,
        },
        "fields": {
            "user_requested": list(ctx.fields.user_requested),
            "configured": [
                {
                    "name": f.name,
                    "selector": f.selector,
                    "selector_type": f.selector_type,
                    "confidence": f.confidence,
                    "sample_value": f.sample_value,
                    "status": f.status.value,
                }
                for f in ctx.fields.configured
            ],
            "fill_rate": ctx.fields.fill_rate,
        },
        "config": {
            "site_config_yaml": dict(ctx.config.site_config_yaml),
            "fields_yaml": dict(ctx.config.fields_yaml),
            "output_format": ctx.config.output_format,
        },
        "output": {
            "preview_data": list(ctx.output.preview_data),
            "full_data_path": ctx.output.full_data_path,
            "total_count": ctx.output.total_count,
            "output_format": ctx.output.output_format,
            "generated_at": _datetime_to_str(ctx.output.generated_at),
        },
        "workflow_log": [
            {
                "step_number": w.step_number,
                "step_name": w.step_name,
                "status": w.status.value,
                "started_at": _datetime_to_str(w.started_at),
                "completed_at": _datetime_to_str(w.completed_at),
                "error": w.error,
                "retries": w.retries,
                "details": dict(w.details),
            }
            for w in ctx.workflow_log
        ],
        "metadata": {
            "version": ctx.metadata.version,
            "source": ctx.metadata.source,
            "session_id": ctx.metadata.session_id,
            "created_at": _datetime_to_str(ctx.metadata.created_at),
            "updated_at": _datetime_to_str(ctx.metadata.updated_at),
            "archived_at": _datetime_to_str(ctx.metadata.archived_at),
        },
        "extra": dict(ctx.extra),
    }


def _dict_to_context(data: dict[str, Any]) -> SiteContext:
    """从字典反序列化为 SiteContext"""
    ctx = SiteContext()
    ctx.context_id = data.get("context_id", "")

    site_data = data.get("site", {})
    ctx.site = SiteInfo(
        name=site_data.get("name", ""),
        site_path=site_data.get("site_path", ""),
        domain=site_data.get("domain", ""),
        entry_url=site_data.get("entry_url", ""),
        status=SiteStatus(site_data.get("status", "NEW")),
        version=site_data.get("version", 1),
        created_at=_str_to_datetime(site_data.get("created_at")),
        last_modified=_str_to_datetime(site_data.get("last_modified")),
    )

    task_data = data.get("task", {})
    ctx.task = TaskInfo(
        command_type=task_data.get("command_type"),
        command_id=task_data.get("command_id", ""),
        mode=task_data.get("mode", "debug"),
        keyword=task_data.get("keyword"),
        started_at=_str_to_datetime(task_data.get("started_at")),
        status=TaskStatus(task_data.get("status", "running")),
        current_step=task_data.get("current_step", 0),
        total_steps=task_data.get("total_steps", 0),
        error_count=task_data.get("error_count", 0),
        retry_count=task_data.get("retry_count", 0),
    )

    fields_data = data.get("fields", {})
    ctx.fields.user_requested = list(fields_data.get("user_requested", []))
    ctx.fields.configured = [
        FieldConfig(
            name=f.get("name", ""),
            selector=f.get("selector", ""),
            selector_type=f.get("selector_type", "css"),
            confidence=f.get("confidence", 0.0),
            sample_value=f.get("sample_value", ""),
            status=FieldConfigStatus(f.get("status", "pending")),
        )
        for f in fields_data.get("configured", [])
    ]
    ctx.fields.fill_rate = fields_data.get("fill_rate", 0.0)

    config_data = data.get("config", {})
    ctx.config = SiteConfig(
        site_config_yaml=dict(config_data.get("site_config_yaml", {})),
        fields_yaml=dict(config_data.get("fields_yaml", {})),
        output_format=config_data.get("output_format", "csv"),
    )

    output_data = data.get("output", {})
    ctx.output = OutputInfo(
        preview_data=list(output_data.get("preview_data", [])),
        full_data_path=output_data.get("full_data_path"),
        total_count=output_data.get("total_count", 0),
        output_format=output_data.get("output_format", "csv"),
        generated_at=_str_to_datetime(output_data.get("generated_at")),
    )

    ctx.workflow_log = [
        WorkflowStep(
            step_number=w.get("step_number", 0),
            step_name=w.get("step_name", ""),
            status=StepStatus(w.get("status", "pending")),
            started_at=_str_to_datetime(w.get("started_at")),
            completed_at=_str_to_datetime(w.get("completed_at")),
            error=w.get("error"),
            retries=w.get("retries", 0),
            details=dict(w.get("details", {})),
        )
        for w in data.get("workflow_log", [])
    ]

    meta_data = data.get("metadata", {})
    ctx.metadata = ContextMetadata(
        version=meta_data.get("version", "2.0"),
        source=meta_data.get("source", "manual"),
        session_id=meta_data.get("session_id", ""),
        created_at=_str_to_datetime(meta_data.get("created_at")),
        updated_at=_str_to_datetime(meta_data.get("updated_at")),
        archived_at=_str_to_datetime(meta_data.get("archived_at")),
    )

    ctx.extra = dict(data.get("extra", {}))

    return ctx


# ══════════════════════════════════════════════════════════════════════════
# 异常
# ══════════════════════════════════════════════════════════════════════════

class ContextError(Exception):
    """Context 模块基础异常"""
    pass


class ContextNotFoundError(ContextError):
    """Context 未找到"""
    pass


class ContextValidationError(ContextError):
    """Context 校验失败"""
    pass


# ══════════════════════════════════════════════════════════════════════════
# Context Manager
# ══════════════════════════════════════════════════════════════════════════

class ContextManager:
    """Context 管理器 — 管理 Context 的完整生命周期

    职责:
        - CREATE: 创建新的 Context
        - LOAD: 从磁盘加载已有 Context
        - UPDATE: 更新 Context 字段
        - SAVE: 持久化 Context 到磁盘
        - RESET: 重置 Context 到初始状态
        - ARCHIVE: 归档已完成/失败的 Context

    用法:
        # 创建新 Context
        ctx = ContextManager.create(site_name="淘宝", entry_url="https://taobao.com")

        # 更新并保存
        ctx.site.status = SiteStatus.SITE_CREATED
        ContextManager.save(ctx)

        # 加载已有 Context
        ctx = ContextManager.load("淘宝")

        # 归档 Context
        ContextManager.archive(ctx)
    """

    # Context 存储根目录
    _CONTEXT_DIR = ".context"

    @classmethod
    def _get_context_dir(cls, site_name: str) -> Path:
        """获取 Context 存储目录

        Context 存储位置约定:
            sites/{site_name}/.context/

        Args:
            site_name: 站点名

        Returns:
            Path 对象指向 Context 存储目录
        """
        base = Path("sites") / site_name / cls._CONTEXT_DIR
        return base

    @classmethod
    def _get_current_path(cls, site_name: str) -> Path:
        """获取当前 Context 文件路径"""
        return cls._get_context_dir(site_name) / "current.json"

    @classmethod
    def _get_history_dir(cls, site_name: str) -> Path:
        """获取历史 Context 目录路径"""
        return cls._get_context_dir(site_name) / "history"

    @classmethod
    def _get_index_path(cls, site_name: str) -> Path:
        """获取 Context 索引文件路径"""
        return cls._get_context_dir(site_name) / "index.json"

    # ── CREATE ──────────────────────────────────────────────────────

    @classmethod
    def create(
        cls,
        site_name: str = "",
        entry_url: str = "",
        source: str = "manual",
        session_id: str = "",
    ) -> SiteContext:
        """创建新的 Context

        这是初始化 Context 的唯一入口。
        每次创建都会生成新的唯一 context_id。

        Args:
            site_name: 站点中文名
            entry_url: 入口 URL
            source: 创建来源（claude / cli / api / mcp / test）
            session_id: 关联的会话 ID

        Returns:
            新创建的 SiteContext 对象

        Usage:
            ctx = ContextManager.create(
                site_name="淘宝",
                entry_url="https://taobao.com",
            )
        """
        now = datetime.now()
        ctx = SiteContext(
            context_id=str(ContextID.generate(site_name)),
            site=SiteInfo(
                name=site_name,
                entry_url=entry_url,
                domain=_extract_domain(entry_url),
                status=SiteStatus.NEW,
                created_at=now,
                last_modified=now,
            ),
            metadata=ContextMetadata(
                source=source,
                session_id=session_id,
                created_at=now,
                updated_at=now,
            ),
        )
        return ctx

    # ── LOAD ────────────────────────────────────────────────────────

    @classmethod
    def load(cls, site_name: str) -> SiteContext:
        """从磁盘加载已有的 Context

        读取 sites/{site_name}/.context/current.json

        Args:
            site_name: 站点名

        Returns:
            加载的 SiteContext 对象

        Raises:
            ContextNotFoundError: Context 文件不存在或无法读取
            ContextValidationError: Context 数据格式不合法

        Usage:
            ctx = ContextManager.load("淘宝")
        """
        path = cls._get_current_path(site_name)
        if not path.exists():
            raise ContextNotFoundError(
                f"Context 未找到: {site_name}（文件不存在: {path}）"
            )

        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            ctx = _dict_to_context(data)
            return ctx
        except json.JSONDecodeError as e:
            raise ContextValidationError(f"Context 数据格式不合法: {e}")
        except Exception as e:
            raise ContextError(f"Context 加载失败: {e}")

    # ── SAVE ────────────────────────────────────────────────────────

    @classmethod
    def save(cls, context: SiteContext) -> None:
        """保存 Context 到磁盘

        写入 sites/{site_name}/.context/current.json
        创建中间目录（如果不存在）。

        Args:
            context: 要保存的 SiteContext 对象

        Raises:
            ContextValidationError: Context 数据不合法
            ContextError: 保存失败

        Usage:
            ContextManager.save(ctx)
        """
        if not context.site.name:
            raise ContextValidationError("Context 缺少站点名，无法保存")

        # 更新元信息
        context.metadata.updated_at = datetime.now()
        context.site.last_modified = datetime.now()

        # 序列化
        data = context.to_dict()

        # 确保目录存在
        path = cls._get_current_path(context.site.name)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 写入文件
        try:
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            raise ContextError(f"Context 保存失败: {e}")

    # ── UPDATE ──────────────────────────────────────────────────────

    @classmethod
    def update(cls, context: SiteContext, **kwargs: Any) -> SiteContext:
        """更新 Context 字段并自动保存

        提供快捷方式更新 Context 的顶层字段。
        复杂更新建议直接修改对象属性后调用 save()。

        Args:
            context: 要更新的 Context
            **kwargs: 要更新的字段

        Returns:
            更新后的 Context

        Usage:
            ctx = ContextManager.update(ctx, site__status=SiteStatus.SITE_CREATED)
            ctx = ContextManager.update(ctx, task__keyword="iPhone 15")
        """
        for key, value in kwargs.items():
            # 支持点号分隔的深层路径: site__status -> context.site.status
            if "__" in key:
                parts = key.split("__")
                obj = context
                for part in parts[:-1]:
                    obj = getattr(obj, part)
                setattr(obj, parts[-1], value)
            else:
                setattr(context, key, value)

        ContextManager.save(context)
        return context

    # ── EXISTS ──────────────────────────────────────────────────────

    @classmethod
    def exists(cls, site_name: str) -> bool:
        """检查指定站点是否存在 Context

        Args:
            site_name: 站点名

        Returns:
            True 表示 Context 存在，False 表示不存在
        """
        path = cls._get_current_path(site_name)
        return path.exists()

    # ── HISTORY ─────────────────────────────────────────────────────

    @classmethod
    def list_history(cls, site_name: str) -> list[dict[str, Any]]:
        """列出指定站点的 Context 历史

        读取 sites/{site_name}/.context/index.json

        Args:
            site_name: 站点名

        Returns:
            历史 Context 索引列表
        """
        path = cls._get_index_path(site_name)
        if not path.exists():
            return []
        try:
            raw = path.read_text(encoding="utf-8")
            return json.loads(raw)
        except (json.JSONDecodeError, Exception):
            return []

    # ── ARCHIVE ────────────────────────────────────────────────────

    @classmethod
    def archive(cls, context: SiteContext) -> None:
        """归档 Context

        将 current.json 移到 history/ 目录，并更新索引。
        归档后，current.json 被清空。

        Args:
            context: 要归档的 Context

        Usage:
            ContextManager.archive(ctx)
        """
        if not context.site.name:
            raise ContextValidationError("Context 缺少站点名，无法归档")

        now = datetime.now()
        context.metadata.archived_at = now
        context.metadata.updated_at = now

        # 生成历史文件名
        timestamp = now.strftime("%Y%m%d_%H%M%S")
        history_filename = f"{timestamp}_{context.context_id}.json"

        # 确保历史目录存在
        history_dir = cls._get_history_dir(context.site.name)
        history_dir.mkdir(parents=True, exist_ok=True)

        history_path = history_dir / history_filename

        # 写入历史文件
        history_path.write_text(
            json.dumps(context.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # 更新索引
        index_path = cls._get_index_path(context.site.name)
        index: list[dict[str, Any]] = []
        if index_path.exists():
            try:
                index = json.loads(index_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, Exception):
                index = []

        index.append({
            "context_id": context.context_id,
            "site_name": context.site.name,
            "status": context.site.status.value,
            "total_count": context.output.total_count,
            "archived_at": _datetime_to_str(now),
            "history_file": history_filename,
        })

        index_path.write_text(
            json.dumps(index, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # 删除 current.json（忽略权限错误）
        current_path = cls._get_current_path(context.site.name)
        if current_path.exists():
            try:
                current_path.unlink()
            except PermissionError:
                # 文件系统限制，跳过删除（不影响功能）
                pass

    # ── RESET ──────────────────────────────────────────────────────

    @classmethod
    def reset(cls, context: SiteContext) -> SiteContext:
        """重置 Context 到初始状态

        保留 context_id、站点基本信息、创建时间。
        清空任务状态、字段配置、输出信息、Workflow 日志。

        Args:
            context: 要重置的 Context

        Returns:
            重置后的新 Context

        Usage:
            ctx = ContextManager.reset(ctx)
        """
        now = datetime.now()
        new_ctx = SiteContext(
            context_id=context.context_id,
            site=SiteInfo(
                name=context.site.name,
                site_path=context.site.site_path,
                domain=context.site.domain,
                entry_url=context.site.entry_url,
                status=SiteStatus.NEW,
                created_at=context.site.created_at or now,
                last_modified=now,
            ),
            metadata=ContextMetadata(
                source=context.metadata.source,
                session_id=context.metadata.session_id,
                created_at=context.metadata.created_at or now,
                updated_at=now,
            ),
        )
        return new_ctx

    # ── DELETE ──────────────────────────────────────────────────────

    @classmethod
    def delete(cls, site_name: str) -> None:
        """删除指定站点的 Context（current.json + 索引）

        注意：不会删除历史归档。

        Args:
            site_name: 站点名
        """
        current_path = cls._get_current_path(site_name)
        if current_path.exists():
            try:
                current_path.unlink()
            except PermissionError:
                pass

        index_path = cls._get_index_path(site_name)
        if index_path.exists():
            try:
                index_path.unlink()
            except PermissionError:
                pass


# ══════════════════════════════════════════════════════════════════════════
# 工具函数
# ════════════════════════════════════════════�

def _extract_domain(url: str) -> str:
    """从 URL 中提取域名"""
    if not url:
        return ""
    try:
        from urllib.parse import urlparse
        return urlparse(url).hostname or ""
    except Exception:
        return ""
