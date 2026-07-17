"""
Tests for command/models.py — Command 数据模型
"""

from datetime import datetime

import pytest

from command.models import (
    Command,
    CommandType,
    CommandStatus,
    CommandParams,
    CommandMetadata,
    CommandSource,
)


class TestCommandType:
    """CommandType 枚举测试"""

    def test_has_seven_types(self) -> None:
        """必须有且仅有 7 种 CommandType"""
        assert len(CommandType) == 7

    def test_all_types_present(self) -> None:
        """必须包含 Product Vision 定义的 7 种"""
        expected = {
            "CREATE_SITE",
            "DEBUG",
            "FULL_RUN",
            "CHANGE_KEYWORD",
            "REANALYZE",
            "REBUILD",
            "EXPORT",
        }
        actual = {t.value for t in CommandType}
        assert actual == expected

    def test_has_value_class_method(self) -> None:
        """has_value 类方法"""
        assert CommandType.has_value("CREATE_SITE") is True
        assert CommandType.has_value("INVALID_TYPE") is False
        assert CommandType.has_value("") is False

    def test_types_are_strings(self) -> None:
        """所有类型必须是字符串（便于序列化）"""
        for t in CommandType:
            assert isinstance(t.value, str)

    def test_future_extension(self) -> None:
        """未来扩展不得改变现有类型"""
        cmd_type = CommandType.CREATE_SITE
        assert cmd_type == "CREATE_SITE"
        assert cmd_type.name == "CREATE_SITE"
        assert cmd_type.value == "CREATE_SITE"


class TestCommandStatus:
    """Command 生命周期状态测试"""

    def test_status_flow(self) -> None:
        """状态流转"""
        cmd = Command()
        assert cmd.status == CommandStatus.PARSING

        cmd.mark_valid()
        assert cmd.status == CommandStatus.VALID

        cmd.mark_dispatched()
        assert cmd.status == CommandStatus.DISPATCHED

        cmd.mark_completed()
        assert cmd.status == CommandStatus.COMPLETED

    def test_failed_status(self) -> None:
        """失败状态"""
        cmd = Command()
        cmd.mark_failed()
        assert cmd.status == CommandStatus.FAILED
        assert cmd.is_valid() is False

    def test_valid_check(self) -> None:
        """is_valid 快捷方法"""
        cmd = Command()
        assert cmd.is_valid() is False  # 默认 PARSING

        cmd.mark_valid()
        assert cmd.is_valid() is True

        cmd.mark_dispatched()
        assert cmd.is_valid() is True


class TestCommandSource:
    """Command 来源测试"""

    def test_all_sources(self) -> None:
        """必须包含所有来源类型"""
        expected = {"nl", "cli", "api", "mcp", "test"}
        actual = {s.value for s in CommandSource}
        assert actual == expected


class TestCommandCreation:
    """Command 创建测试"""

    def test_default_command(self) -> None:
        """默认 Command"""
        cmd = Command()
        assert cmd.type == CommandType.CREATE_SITE
        assert cmd.status == CommandStatus.PARSING
        assert cmd.params.fields == []
        assert cmd.params.site_name is None
        assert cmd.params.url is None
        assert cmd.timestamp is not None
        assert cmd.id.startswith("cmd_")

    def test_command_with_params(self) -> None:
        """带参数的 Command"""
        params = CommandParams(
            site_name="淘宝",
            url="https://taobao.com/search?q=手机",
            fields=["标题", "价格", "销量"],
            output_format="excel",
        )
        cmd = Command(
            type=CommandType.CREATE_SITE,
            origin="新网站 淘宝 https://taobao.com 字段：标题、价格、销量 输出：Excel",
            params=params,
        )
        assert cmd.type == CommandType.CREATE_SITE
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.url == "https://taobao.com/search?q=手机"
        assert cmd.params.fields == ["标题", "价格", "销量"]
        assert cmd.params.output_format == "excel"
        assert cmd.origin == "新网站 淘宝 https://taobao.com 字段：标题、价格、销量 输出：Excel"

    def test_debug_command(self) -> None:
        """DEBUG Command"""
        params = CommandParams(site_name="douban", site_path="douban")
        cmd = Command(type=CommandType.DEBUG, params=params)
        assert cmd.type == CommandType.DEBUG
        assert cmd.is_valid() is False

    def test_full_run_command(self) -> None:
        """FULL_RUN Command"""
        params = CommandParams(site_name="douyin")
        cmd = Command(type=CommandType.FULL_RUN, params=params)
        assert cmd.type == CommandType.FULL_RUN
        assert cmd.params.site_name == "douyin"
        # keyword 和 output_format 应为 None
        assert cmd.params.keyword is None
        assert cmd.params.output_format is None

    def test_change_keyword_command(self) -> None:
        """CHANGE_KEYWORD Command"""
        params = CommandParams(site_name="淘宝", keyword="iPhone 15")
        cmd = Command(type=CommandType.CHANGE_KEYWORD, params=params)
        assert cmd.type == CommandType.CHANGE_KEYWORD
        assert cmd.params.keyword == "iPhone 15"

    def test_reanalyze_command(self) -> None:
        """REANALYZE Command"""
        params = CommandParams(site_name="淘宝")
        cmd = Command(type=CommandType.REANALYZE, params=params)
        assert cmd.type == CommandType.REANALYZE

    def test_rebuild_command(self) -> None:
        """REBUILD Command"""
        params = CommandParams(site_name="淘宝")
        cmd = Command(type=CommandType.REBUILD, params=params)
        assert cmd.type == CommandType.REBUILD

    def test_export_command(self) -> None:
        """EXPORT Command"""
        params = CommandParams(site_name="淘宝", output_format="json")
        cmd = Command(type=CommandType.EXPORT, params=params)
        assert cmd.type == CommandType.EXPORT
        assert cmd.params.output_format == "json"


class TestCommandSummary:
    """Command 摘要测试"""

    def test_summary_create_site(self) -> None:
        """CREATE_SITE 摘要"""
        params = CommandParams(
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题", "价格"],
            output_format="excel",
        )
        cmd = Command(type=CommandType.CREATE_SITE, params=params)
        summary = cmd.summary()
        assert "CREATE_SITE" in summary
        assert "淘宝" in summary
        assert "标题" in summary
        assert "价格" in summary
        assert "excel" in summary

    def test_summary_debug(self) -> None:
        """DEBUG 摘要"""
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="测试"))
        assert "DEBUG" in cmd.summary()

    def test_summary_empty_params(self) -> None:
        """空参数摘要"""
        cmd = Command()
        assert cmd.summary()  # 不会崩溃


class TestCommandMetadata:
    """Command 元信息测试"""

    def test_default_metadata(self) -> None:
        """默认元信息"""
        meta = CommandMetadata()
        assert meta.source == CommandSource.NL
        assert meta.version == "2.0"
        assert meta.workflow_name is None

    def test_cli_metadata(self) -> None:
        """CLI 元信息"""
        meta = CommandMetadata(
            source=CommandSource.CLI,
            origin="--site douban --mode full",
        )
        assert meta.source == CommandSource.CLI
        assert meta.origin == "--site douban --mode full"
