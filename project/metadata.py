"""ProjectMetadata — 项目元信息"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DISABLED = "disabled"


@dataclass
class ProjectMetadata:
    project_id: str = ""
    site_name: str = ""
    site_path: str = ""
    domain: str = ""
    status: ProjectStatus = ProjectStatus.ACTIVE
    version: str = "1.0.0"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    total_tasks: int = 0
    total_exports: int = 0
    tags: list[str] = field(default_factory=list)
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
