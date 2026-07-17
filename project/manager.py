"""ProjectManager — 项目管理器（Stub）"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from project.metadata import ProjectMetadata, ProjectStatus
from project.context import ProjectContext
from project.result import ProjectResult


class ProjectManager:
    def __init__(self) -> None:
        self._projects: dict[str, ProjectContext] = {}

    def create_project(self, site_name: str, domain: str = "") -> ProjectContext:
        import uuid
        now = datetime.now()
        meta = ProjectMetadata(
            project_id=f"proj_{uuid.uuid4().hex[:8]}",
            site_name=site_name,
            domain=domain,
            status=ProjectStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        ctx = ProjectContext(project=meta)
        self._projects[meta.project_id] = ctx
        return ctx

    def get_project(self, project_id: str) -> Optional[ProjectContext]:
        return self._projects.get(project_id)

    def find_by_site(self, site_name: str) -> Optional[ProjectContext]:
        for ctx in self._projects.values():
            if ctx.project.site_name == site_name:
                return ctx
        return None

    def list_projects(self) -> list[ProjectContext]:
        return list(self._projects.values())

    def archive_project(self, project_id: str) -> ProjectResult:
        ctx = self._projects.get(project_id)
        if not ctx:
            return ProjectResult.failed(f"项目不存在: {project_id}")
        ctx.project.status = ProjectStatus.ARCHIVED
        ctx.project.updated_at = datetime.now()
        return ProjectResult.ok()

    def delete_project(self, project_id: str) -> ProjectResult:
        if project_id in self._projects:
            del self._projects[project_id]
            return ProjectResult.ok()
        return ProjectResult.failed(f"项目不存在: {project_id}")

    @property
    def count(self) -> int:
        return len(self._projects)
