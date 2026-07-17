"""ProjectContext — 项目上下文"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from project.metadata import ProjectMetadata


@dataclass
class ProjectContext:
    project: ProjectMetadata = field(default_factory=ProjectMetadata)
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def project_id(self) -> str:
        return self.project.project_id

    @property
    def site_name(self) -> str:
        return self.project.site_name
