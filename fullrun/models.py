"""
FullRun Models — 全量采集数据模型
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class FullRunStage(str, Enum):
    """全量采集阶段"""
    INIT = "init"
    """初始化"""
    FETCHING = "fetching"
    """数据采集"""
    PROCESSING = "processing"
    """数据处理"""
    EXPORTING = "exporting"
    """数据导出"""
    FINALIZING = "finalizing"
    """最终处理"""
    COMPLETED = "completed"
    """已完成"""


class FullRunStatus(str, Enum):
    """全量采集状态"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class FullRunProgress:
    """采集进度"""
    stage: FullRunStage = FullRunStage.INIT
    """当前阶段"""
    total_tasks: int = 0
    """总任务数"""
    finished: int = 0
    """已完成数"""
    failed: int = 0
    """失败数"""
    current_page: int = 0
    """当前页码"""
    total_pages: int = 0
    """总页数"""
    items_collected: int = 0
    """已采集条数"""
    errors: list[str] = field(default_factory=list)
    """错误列表"""
    stage_started_at: Optional[datetime] = None
    """阶段开始时间"""

    @property
    def percentage(self) -> float:
        """完成百分比"""
        if self.total_tasks == 0:
            return 0.0
        return min(100.0, (self.finished / self.total_tasks) * 100.0)

    @property
    def is_completed(self) -> bool:
        return self.finished + self.failed >= self.total_tasks > 0


@dataclass
class FullRunStatistics:
    """采集统计"""
    total_items: int = 0
    """总采集条数"""
    total_pages: int = 0
    """总页数"""
    total_errors: int = 0
    """总错误数"""
    total_warnings: int = 0
    """总警告数"""
    duration_ms: float = 0.0
    """总耗时"""
    items_per_second: float = 0.0
    """每秒采集条数"""
    output_files: list[str] = field(default_factory=list)
    """输出文件列表"""
    file_size_bytes: int = 0
    """输出文件总大小"""


@dataclass
class FullRunMetadata:
    """全量采集元信息"""
    site_name: str = ""
    """站点名称"""
    site_path: str = ""
    """站点路径"""
    keyword: str = ""
    """搜索关键词"""
    started_at: Optional[datetime] = None
    """开始时间"""
    completed_at: Optional[datetime] = None
    """完成时间"""
    source: str = "manual"
    """触发来源"""


@dataclass
class FullRunRequest:
    """全量采集请求

    Usage:
        req = FullRunRequest(
            site_name="淘宝",
            keyword="手机",
            max_pages=5,
        )
    """
    site_name: str = ""
    """站点名称"""
    site_path: str = ""
    """站点路径"""
    keyword: str = ""
    """搜索关键词"""
    max_pages: int = 10
    """最大采集页数"""
    max_items: int = 0
    """最大采集条数（0 表示不限制）"""
    mode: str = "full"
    """采集模式"""
    config: dict[str, Any] = field(default_factory=dict)
    """额外配置"""
    metadata: FullRunMetadata = field(default_factory=FullRunMetadata)

    @property
    def is_valid(self) -> bool:
        return bool(self.site_name)


@dataclass
class FullRunResult:
    """全量采集结果

    Usage:
        result = FullRunResult.ok(
            statistics=FullRunStatistics(total_items=250),
        )
    """
    status: FullRunStatus = FullRunStatus.PENDING
    """最终状态"""
    statistics: FullRunStatistics = field(default_factory=FullRunStatistics)
    """采集统计"""
    progress: FullRunProgress = field(default_factory=FullRunProgress)
    """最后的进度信息"""
    warnings: list[str] = field(default_factory=list)
    """警告列表"""
    errors: list[str] = field(default_factory=list)
    """错误列表"""
    metadata: FullRunMetadata = field(default_factory=FullRunMetadata)
    """元信息"""
    duration_ms: float = 0.0
    """总耗时"""

    @classmethod
    def ok(cls, statistics: Optional[FullRunStatistics] = None) -> FullRunResult:
        return cls(
            status=FullRunStatus.COMPLETED,
            statistics=statistics or FullRunStatistics(),
        )

    @classmethod
    def failed(cls, error: str) -> FullRunResult:
        return cls(
            status=FullRunStatus.FAILED,
            errors=[error],
        )

    @property
    def is_success(self) -> bool:
        return self.status == FullRunStatus.COMPLETED

    def __bool__(self) -> bool:
        return self.is_success
