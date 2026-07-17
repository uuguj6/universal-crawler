"""Tests for project/"""

import pytest
from project.metadata import ProjectMetadata, ProjectStatus
from project.context import ProjectContext
from project.result import ProjectResult
from project.manager import ProjectManager


class TestProjectStatus:
    def test_all_statuses(self) -> None:
        expected = {"active", "archived", "disabled"}
        assert {s.value for s in ProjectStatus} == expected


class TestProjectMetadata:
    def test_default(self) -> None:
        m = ProjectMetadata()
        assert m.status == ProjectStatus.ACTIVE
        assert m.total_tasks == 0

    def test_full(self) -> None:
        m = ProjectMetadata(
            project_id="proj_001", site_name="淘宝", domain="taobao.com"
        )
        assert m.site_name == "淘宝"


class TestProjectContext:
    def test_default(self) -> None:
        ctx = ProjectContext()
        assert ctx.project_id == ""
        assert ctx.site_name == ""


class TestProjectResult:
    def test_ok(self) -> None:
        r = ProjectResult.ok({"id": "p1"})
        assert bool(r) is True

    def test_failed(self) -> None:
        r = ProjectResult.failed("not found")
        assert bool(r) is False


class TestProjectManager:
    def test_create_project(self) -> None:
        m = ProjectManager()
        ctx = m.create_project("淘宝", "taobao.com")
        assert ctx.project_id != ""
        assert ctx.site_name == "淘宝"
        assert m.count == 1

    def test_get_project(self) -> None:
        m = ProjectManager()
        ctx = m.create_project("豆瓣")
        found = m.get_project(ctx.project_id)
        assert found is not None
        assert found.site_name == "豆瓣"

    def test_get_nonexistent(self) -> None:
        m = ProjectManager()
        assert m.get_project("nope") is None

    def test_find_by_site(self) -> None:
        m = ProjectManager()
        m.create_project("淘宝")
        ctx = m.find_by_site("淘宝")
        assert ctx is not None

    def test_find_by_site_not_found(self) -> None:
        m = ProjectManager()
        assert m.find_by_site("nonexistent") is None

    def test_list_projects(self) -> None:
        m = ProjectManager()
        m.create_project("A")
        m.create_project("B")
        assert len(m.list_projects()) == 2

    def test_archive_project(self) -> None:
        m = ProjectManager()
        ctx = m.create_project("test")
        r = m.archive_project(ctx.project_id)
        assert bool(r) is True
        assert ctx.project.status == ProjectStatus.ARCHIVED

    def test_archive_nonexistent(self) -> None:
        m = ProjectManager()
        r = m.archive_project("nope")
        assert bool(r) is False

    def test_delete_project(self) -> None:
        m = ProjectManager()
        ctx = m.create_project("test")
        assert m.count == 1
        r = m.delete_project(ctx.project_id)
        assert bool(r) is True
        assert m.count == 0

    def test_delete_nonexistent(self) -> None:
        m = ProjectManager()
        r = m.delete_project("nope")
        assert bool(r) is False
