"""
Tests for command/parser.py — DSL → Command 解析器
"""

import pytest

from command.models import CommandType, Command, CommandSource
from command.parser import parse, parse_from_cli, Parser, ParseError


# ══════════════════════════════════════════════════════════════════════════
# CREATE_SITE 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseCreateSite:
    """解析 '新网站...' 指令"""

    def test_full_input(self) -> None:
        """完整输入：站点名 + URL + 字段 + 输出"""
        cmd = parse("新网站 淘宝 https://taobao.com/search?q=手机 字段：标题、价格、销量 输出：Excel")
        assert cmd.type == CommandType.CREATE_SITE
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.url == "https://taobao.com/search?q=手机"
        assert cmd.params.fields == ["标题", "价格", "销量"]
        assert cmd.params.output_format == "excel"
        assert cmd.metadata.source == CommandSource.NL

    def test_minimal_input(self) -> None:
        """最小输入：只有站点名 + URL"""
        cmd = parse("新网站 豆瓣 https://movie.douban.com/top250")
        assert cmd.type == CommandType.CREATE_SITE
        assert cmd.params.site_name == "豆瓣"
        assert cmd.params.url == "https://movie.douban.com/top250"
        assert cmd.params.fields == []  # 无字段为空列表
        assert cmd.params.output_format is None  # 无输出为 None

    def test_fields_only(self) -> None:
        """有字段无输出"""
        cmd = parse("新网站 京东 https://jd.com 字段：标题、价格")
        assert cmd.params.fields == ["标题", "价格"]
        assert cmd.params.output_format is None

    def test_output_only(self) -> None:
        """有输出无字段"""
        cmd = parse("新网站 京东 https://jd.com 输出：CSV")
        assert cmd.params.output_format == "csv"
        assert cmd.params.fields == []

    def test_with_colon_separator(self) -> None:
        """冒号分隔符兼容（英文:）"""
        cmd = parse("新网站 淘宝 https://taobao.com 字段:标题,价格 输出:json")
        assert cmd.params.fields == ["标题", "价格"]
        assert cmd.params.output_format == "json"

    def test_chinese_comma_fields(self) -> None:
        """中文逗号分隔字段"""
        cmd = parse("新网站 淘宝 https://taobao.com 字段：标题，价格，销量，店铺名")
        assert len(cmd.params.fields) == 4

    def test_mixed_separators(self) -> None:
        """混合分隔符"""
        cmd = parse("新网站 淘宝 https://taobao.com 字段：标题、价格,销量 和 店铺名 与 评分")
        assert len(cmd.params.fields) >= 5

    def test_complex_url(self) -> None:
        """复杂 URL（含参数）"""
        cmd = parse("新网站 测试 https://example.com/search?q=test&page=1&sort=desc 字段：标题")
        assert cmd.params.url == "https://example.com/search?q=test&page=1&sort=desc"

    def test_https_url(self) -> None:
        """HTTPS URL"""
        cmd = parse("新网站 测试 https://example.com 字段：标题")
        assert cmd.params.url == "https://example.com"

    def test_http_url(self) -> None:
        """HTTP URL"""
        cmd = parse("新网站 测试 http://example.com 字段：标题")
        assert cmd.params.url == "http://example.com"

    def test_url_without_www(self) -> None:
        """不带 www 的 URL"""
        cmd = parse("新网站 测试 https://example.org/page 字段：标题")
        assert cmd.params.url == "https://example.org/page"


# ══════════════════════════════════════════════════════════════════════════
# DEBUG 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseDebug:
    """解析 '预览...' 指令"""

    def test_preview_site(self) -> None:
        """预览 {站点名}"""
        cmd = parse("预览 淘宝")
        assert cmd.type == CommandType.DEBUG
        assert cmd.params.site_name == "淘宝"

    def test_preview_with_spaces(self) -> None:
        """预览带空格的站点名"""
        cmd = parse("预览 淘宝搜索")
        assert cmd.type == CommandType.DEBUG
        assert "淘宝" in cmd.params.site_name

    def test_site_preview_reverse(self) -> None:
        """{站点名} 预览"""
        cmd = parse("淘宝 预览")
        assert cmd.type == CommandType.DEBUG
        assert cmd.params.site_name == "淘宝"

    def test_preview_empty(self) -> None:
        """纯"预览"不跟站点名 → 应失败"""
        with pytest.raises(ParseError):
            parse("预览")


# ══════════════════════════════════════════════════════════════════════════
# FULL_RUN 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseFullRun:
    """解析 '全量...' 指令"""

    def test_full_site(self) -> None:
        """全量 {站点名}"""
        cmd = parse("全量 淘宝")
        assert cmd.type == CommandType.FULL_RUN
        assert cmd.params.site_name == "淘宝"

    def test_site_full_reverse(self) -> None:
        """{站点名} 全量"""
        cmd = parse("douban 全量")
        assert cmd.type == CommandType.FULL_RUN
        assert cmd.params.site_name == "douban"

    def test_full_empty(self) -> None:
        """纯"全量"不跟站点名 → 应失败"""
        with pytest.raises(ParseError):
            parse("全量")


# ══════════════════════════════════════════════════════════════════════════
# CHANGE_KEYWORD 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseChangeKeyword:
    """解析 '...换关键词：...' 指令"""

    def test_change_keyword(self) -> None:
        """标准换关键词"""
        cmd = parse("淘宝 换关键词：iPhone 15")
        assert cmd.type == CommandType.CHANGE_KEYWORD
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.keyword == "iPhone 15"

    def test_change_keyword_english_colon(self) -> None:
        """英文冒号"""
        cmd = parse("douyin 换关键词:手机")
        assert cmd.type == CommandType.CHANGE_KEYWORD
        assert cmd.params.keyword == "手机"

    def test_change_keyword_empty(self) -> None:
        """纯"换关键词"不跟内容 → 应失败"""
        with pytest.raises(ParseError):
            parse("换关键词：")


# ══════════════════════════════════════════════════════════════════════════
# REANALYZE 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseReanalyze:
    """解析 '重新分析...' 指令"""

    def test_reanalyze(self) -> None:
        """重新分析 {站点名}"""
        cmd = parse("重新分析 淘宝")
        assert cmd.type == CommandType.REANALYZE
        assert cmd.params.site_name == "淘宝"

    def test_reanalyze_empty(self) -> None:
        """纯"重新分析"不跟站点名 → 应失败"""
        with pytest.raises(ParseError):
            parse("重新分析")


# ══════════════════════════════════════════════════════════════════════════
# REBUILD 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseRebuild:
    """解析 '重新生成...' 指令"""

    def test_rebuild(self) -> None:
        """重新生成 {站点名}"""
        cmd = parse("重新生成 淘宝")
        assert cmd.type == CommandType.REBUILD
        assert cmd.params.site_name == "淘宝"

    def test_rebuild_empty(self) -> None:
        """纯"重新生成"不跟站点名 → 应失败"""
        with pytest.raises(ParseError):
            parse("重新生成")


# ══════════════════════════════════════════════════════════════════════════
# EXPORT 解析测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseExport:
    """解析 '...导出...' 指令"""

    def test_export_format(self) -> None:
        """{站点名} 导出 {格式}"""
        cmd = parse("淘宝 导出 JSON")
        assert cmd.type == CommandType.EXPORT
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.output_format == "json"

    def test_export_excel(self) -> None:
        """导出 Excel"""
        cmd = parse("豆瓣 导出 Excel")
        assert cmd.params.output_format == "excel"

    def test_export_csv(self) -> None:
        """导出 CSV"""
        cmd = parse("数据 导出 csv")
        assert cmd.params.output_format == "csv"

    def test_export_with_为(self) -> None:
        """导出 {站点名} 为 {格式}"""
        cmd = parse("导出 淘宝 为 JSON")
        assert cmd.type == CommandType.EXPORT
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.output_format == "json"

    def test_export_empty(self) -> None:
        """纯"导出"不跟参数 → 应失败"""
        with pytest.raises(ParseError):
            parse("导出")


# ══════════════════════════════════════════════════════════════════════════
# 边缘情况测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseEdgeCases:
    """解析器边界情况"""

    def test_empty_input(self) -> None:
        """空输入"""
        with pytest.raises(ParseError, match="不能为空"):
            parse("")

    def test_whitespace_only(self) -> None:
        """纯空格"""
        with pytest.raises(ParseError, match="不能为空"):
            parse("   ")

    def test_unknown_command(self) -> None:
        """完全无法识别的输入"""
        with pytest.raises(ParseError, match="无法识别"):
            parse("帮我查一下天气")

    def test_extra_whitespace(self) -> None:
        """多余的空白"""
        cmd = parse("  新网站   淘宝   https://taobao.com   字段：  标题、价格   输出：  Excel  ")
        assert cmd.type == CommandType.CREATE_SITE
        assert cmd.params.site_name == "淘宝"
        assert cmd.params.fields == ["标题", "价格"]

    def test_keyword_with_special_chars(self) -> None:
        """含特殊字符的关键词"""
        cmd = parse("淘宝 换关键词：iPhone 15 Pro Max (2026)")
        assert cmd.params.keyword == "iPhone 15 Pro Max (2026)"

    def test_site_name_with_special_chars(self) -> None:
        """含特殊字符的站点名"""
        cmd = parse("预览 淘宝-手机-搜索")
        assert cmd.params.site_name == "淘宝-手机-搜索"


# ══════════════════════════════════════════════════════════════════════════
# parse_from_cli 测试
# ══════════════════════════════════════════════════════════════════════════

class TestParseFromCLI:
    """CLI 参数解析"""

    def test_cli_debug(self) -> None:
        """CLI debug 模式"""
        cmd = parse_from_cli(site="douban", mode="debug")
        assert cmd.type == CommandType.DEBUG
        assert cmd.params.site_name == "douban"
        assert cmd.metadata.source == CommandSource.CLI

    def test_cli_full(self) -> None:
        """CLI full 模式"""
        cmd = parse_from_cli(site="douban", mode="full")
        assert cmd.type == CommandType.FULL_RUN

    def test_cli_with_keyword(self) -> None:
        """CLI 带关键词"""
        cmd = parse_from_cli(site="douyin", mode="debug", keyword="手机")
        assert cmd.params.keyword == "手机"

    def test_cli_with_output(self) -> None:
        """CLI 带输出格式"""
        cmd = parse_from_cli(site="douban", mode="full", output_format="json")
        assert cmd.params.output_format == "json"

    def test_cli_empty_site(self) -> None:
        """CLI 缺少站点名"""
        with pytest.raises(ParseError, match="站点名"):
            parse_from_cli(site="")


# ══════════════════════════════════════════════════════════════════════════
# Parser 类实例化测试
# ══════════════════════════════════════════════════════════════════════════

class TestParserClass:
    """Parser 类实例"""

    def test_parser_instance_parse(self) -> None:
        """Parser 实例也能解析"""
        parser = Parser()
        cmd = parser.parse("新网站 测试 https://test.com 字段：标题")
        assert cmd.type == CommandType.CREATE_SITE

    def test_parser_instance_cli(self) -> None:
        """Parser 实例 CLI 解析"""
        parser = Parser()
        cmd = parser.parse_from_cli(site="test", mode="debug")
        assert cmd.type == CommandType.DEBUG
