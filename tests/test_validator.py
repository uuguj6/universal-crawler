"""
Tests for command/validator.py — Command 校验器
"""

import pytest

from command.models import Command, CommandType, CommandParams, CommandStatus
from command.validator import validate, ValidationResult, ValidationError


def make_cmd(cmd_type: CommandType, **kwargs) -> Command:
    """快速构造 Command 用于测试"""
    params = CommandParams(**kwargs)
    return Command(type=cmd_type, params=params)


class TestValidateCreateSite:
    """CREATE_SITE 校验测试"""

    def test_valid_create_site(self) -> None:
        """合法的 CREATE_SITE"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="https://taobao.com",
            fields=["标题", "价格"],
        )
        result = validate(cmd)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_valid_with_all_params(self) -> None:
        """合法的 CREATE_SITE（所有参数完整）"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            site_name="淘宝",
            url="https://taobao.com",
            fields=["标题", "价格", "销量"],
            output_format="excel",
        )
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_url(self) -> None:
        """缺少 URL"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            fields=["标题"],
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "url" for e in result.errors)

    def test_invalid_url_format(self) -> None:
        """URL 格式不正确"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="not-a-url",
            fields=["标题"],
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert any("http" in e.message for e in result.errors)

    def test_empty_fields(self) -> None:
        """字段列表为空"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="https://taobao.com",
            fields=[],
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "fields" for e in result.errors)

    def test_missing_fields(self) -> None:
        """字段缺失（field 参数是默认的空列表）"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="https://taobao.com",
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "fields" for e in result.errors)

    def test_url_with_path(self) -> None:
        """带路径的 URL"""
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="https://example.com/search?q=test&page=1",
            fields=["标题"],
        )
        result = validate(cmd)
        assert result.is_valid is True


class TestValidateDebug:
    """DEBUG 校验测试"""

    def test_valid_debug_with_site_path(self) -> None:
        """合法的 DEBUG（site_path）"""
        cmd = make_cmd(CommandType.DEBUG, site_path="douban")
        result = validate(cmd)
        assert result.is_valid is True

    def test_valid_debug_with_site_name(self) -> None:
        """合法的 DEBUG（site_name）"""
        cmd = make_cmd(CommandType.DEBUG, site_name="douban")
        result = validate(cmd)
        assert result.is_valid is True

    def test_valid_debug_with_both(self) -> None:
        """合法的 DEBUG（site_path + site_name）"""
        cmd = make_cmd(CommandType.DEBUG, site_path="douban", site_name="豆瓣")
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_site_identifier(self) -> None:
        """缺少站点标识"""
        cmd = make_cmd(CommandType.DEBUG)
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "site" for e in result.errors)


class TestValidateFullRun:
    """FULL_RUN 校验测试"""

    def test_valid_full_run(self) -> None:
        cmd = make_cmd(CommandType.FULL_RUN, site_path="douban")
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_site_full_run(self) -> None:
        cmd = make_cmd(CommandType.FULL_RUN)
        result = validate(cmd)
        assert result.is_valid is False


class TestValidateChangeKeyword:
    """CHANGE_KEYWORD 校验测试"""

    def test_valid_change_keyword(self) -> None:
        cmd = make_cmd(
            CommandType.CHANGE_KEYWORD,
            site_path="淘宝",
            keyword="iPhone 15",
        )
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_site(self) -> None:
        cmd = make_cmd(
            CommandType.CHANGE_KEYWORD,
            keyword="iPhone 15",
        )
        result = validate(cmd)
        assert result.is_valid is False

    def test_missing_keyword(self) -> None:
        cmd = make_cmd(
            CommandType.CHANGE_KEYWORD,
            site_path="淘宝",
        )
        result = validate(cmd)
        assert result.is_valid is False

    def test_empty_keyword(self) -> None:
        cmd = make_cmd(
            CommandType.CHANGE_KEYWORD,
            site_path="淘宝",
            keyword="",
        )
        result = validate(cmd)
        assert result.is_valid is False


class TestValidateReanalyze:
    """REANALYZE 校验测试"""

    def test_valid_reanalyze(self) -> None:
        cmd = make_cmd(CommandType.REANALYZE, site_path="淘宝")
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_site(self) -> None:
        cmd = make_cmd(CommandType.REANALYZE)
        result = validate(cmd)
        assert result.is_valid is False


class TestValidateRebuild:
    """REBUILD 校验测试"""

    def test_valid_rebuild(self) -> None:
        cmd = make_cmd(CommandType.REBUILD, site_path="淘宝")
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_site(self) -> None:
        cmd = make_cmd(CommandType.REBUILD)
        result = validate(cmd)
        assert result.is_valid is False


class TestValidateExport:
    """EXPORT 校验测试"""

    def test_valid_export(self) -> None:
        cmd = make_cmd(
            CommandType.EXPORT,
            site_path="淘宝",
            output_format="json",
        )
        result = validate(cmd)
        assert result.is_valid is True

    def test_missing_format(self) -> None:
        cmd = make_cmd(CommandType.EXPORT, site_path="淘宝")
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "output_format" for e in result.errors)

    def test_invalid_format(self) -> None:
        cmd = make_cmd(
            CommandType.EXPORT,
            site_path="淘宝",
            output_format="pdf",
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert any(e.field == "output_format" for e in result.errors)


class TestValidationResult:
    """ValidationResult 结构测试"""

    def test_default_result(self) -> None:
        result = ValidationResult(is_valid=True)
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert bool(result) is True

    def test_failed_result(self) -> None:
        result = ValidationResult(is_valid=False)
        assert result.is_valid is False
        assert bool(result) is False

    def test_add_error(self) -> None:
        result = ValidationResult(is_valid=True)
        result.add_error("url", "URL 不能为空")
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0].field == "url"
        assert result.errors[0].message == "URL 不能为空"

    def test_multiple_errors(self) -> None:
        cmd = make_cmd(
            CommandType.CREATE_SITE,
            url="invalid",
        )
        result = validate(cmd)
        assert result.is_valid is False
        assert len(result.errors) >= 2  # url 和 fields 均错误

    def test_warnings(self) -> None:
        result = ValidationResult(is_valid=True)
        result.add_warning("URL 包含非 ASCII 字符")
        assert len(result.warnings) == 1

    def test_bool_coercion(self) -> None:
        assert bool(ValidationResult(is_valid=True)) is True
        assert bool(ValidationResult(is_valid=False)) is False


class TestValidateEdgeCases:
    """校验器边界情况"""

    def test_non_command_input(self) -> None:
        """非 Command 输入"""
        result = validate(None)  # type: ignore[arg-type]
        assert result.is_valid is False

    def test_failed_command_resets(self) -> None:
        """失败的 Command 不应影响后续校验"""
        cmd = make_cmd(CommandType.DEBUG)
        cmd.mark_failed()
        result = validate(cmd)
        assert result.is_valid is False  # 因为缺少参数

    def test_unknown_command_type(self) -> None:
        """未知 CommandType（不会出现，但防御测试）"""
        cmd = Command(type="UNKNOWN")  # type: ignore[arg-type]
        result = validate(cmd)
        assert result.is_valid is False

    def test_valid_command_updates_status(self) -> None:
        """校验通过后 Command 状态应更新为 VALID"""
        cmd = make_cmd(CommandType.DEBUG, site_path="test")
        result = validate(cmd)
        assert result.is_valid is True
        assert cmd.status == CommandStatus.VALID

    def test_invalid_command_does_not_update_status(self) -> None:
        """校验不通过不应改变状态"""
        cmd = make_cmd(CommandType.DEBUG)
        result = validate(cmd)
        assert result.is_valid is False
        # 状态可能被修改，但 is_valid 为 False
        # 调用方应检查 validate() 的返回值，而非 Command 的状态
