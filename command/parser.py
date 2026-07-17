"""
DSL Parser — 自然语言 → Command 解析器

Parser 接收用户输入（自然语言、CLI 参数），输出 Command。
Parser 不做校验，不做 Workflow 调度，不做页面分析。

职责：
    1. 解析 DSL 模板：将符合 7 种 DSL 模式的自然语言解析为 Command
    2. 解析 CLI 输入：将命令行参数解析为 Command
    3. 参数提取：从输入中提取 site_name、url、fields、keyword、output_format
    4. 参数补全：将缺失的可选参数填为 None（不做猜测）

非职责：
    ✗ 不校验参数合法性（Validator 负责）
    ✗ 不调用 Workflow（Dispatcher 负责）
    ✗ 不分析页面（Understanding Engine 负责）
    ✗ 不修改任何配置
    ✗ 不采集任何数据
"""

from __future__ import annotations

import re
from typing import Optional

from command.models import (
    Command,
    CommandType,
    CommandParams,
    CommandMetadata,
    CommandSource,
)


class ParseError(Exception):
    """解析错误

    当输入不符合任何 DSL 模式时抛出。
    """
    def __init__(self, message: str, origin: str = "") -> None:
        self.origin = origin
        super().__init__(f"解析失败: {message}" if not origin else f"解析失败 ('{origin[:50]}'): {message}")


# ══════════════════════════════════════════════════════════════════════════
# DSL 模式定义
# ══════════════════════════════════════════════════════════════════════════

# 注意: DSL 模式使用正则表达式定义。
# 分组命名规范:
#   site_name   — 站点中文名
#   url         — 入口 URL
#   fields_raw  — 原始字段字符串（需要进一步分割）
#   keyword     — 搜索关键词
#   fmt         — 输出格式

# 模式 1: 新网站
#   "新网站 {site_name} {url} 字段：{field1}、{field2}... 输出：{format}"
#   "新网站 {site_name} {url}"  (无字段/输出，使用默认值)
_PATTERN_CREATE_SITE = re.compile(
    r"新网站\s+"
    r"(?P<site_name>\S+?)\s+"
    r"(?P<url>https?://\S+)"
    r"(?:\s+字段[：:]\s*(?P<fields_raw>.+?))?"
    r"(?:\s+输出[：:]\s*(?P<fmt>\S+))?"
    r"\s*$"
)

# 模式 2: 预览
#   "预览 {site_name}"
#   "{site_name} 预览"
_PATTERN_DEBUG_1 = re.compile(
    r"预览\s+(?P<site_name>.+?)\s*$"
)
_PATTERN_DEBUG_2 = re.compile(
    r"(?P<site_name>.+?)\s+预览\s*$"
)

# 模式 3: 全量
#   "全量 {site_name}"
#   "{site_name} 全量"
_PATTERN_FULL_1 = re.compile(
    r"全量\s+(?P<site_name>.+?)\s*$"
)
_PATTERN_FULL_2 = re.compile(
    r"(?P<site_name>.+?)\s+全量\s*$"
)

# 模式 4: 换关键词
#   "{site_name} 换关键词：{keyword}"
#   "{site_name} 换关键词:{keyword}"
_PATTERN_KEYWORD = re.compile(
    r"(?P<site_name>.+?)\s+换关键词[：:]\s*(?P<keyword>.+?)\s*$"
)

# 模式 5: 重新分析
#   "重新分析 {site_name}"
_PATTERN_REANALYZE = re.compile(
    r"重新分析\s+(?P<site_name>.+?)\s*$"
)

# 模式 6: 重新生成
#   "重新生成 {site_name}"
_PATTERN_REBUILD = re.compile(
    r"重新生成\s+(?P<site_name>.+?)\s*$"
)

# 模式 7: 导出
#   "{site_name} 导出 {format}"
#   "导出 {site_name} 为 {format}"
_PATTERN_EXPORT_1 = re.compile(
    r"(?P<site_name>.+?)\s+导出\s+(?P<fmt>\S+?)\s*$"
)
_PATTERN_EXPORT_2 = re.compile(
    r"导出\s+(?P<site_name>.+?)\s+(?:为\s+)?(?P<fmt>\S+?)\s*$"
)


# DSL 模式注册表
# 每个条目: (模式列表, CommandType, 字段名映射)
# 顺序重要: 更具体的模式排在前面
DSL_PATTERNS: list[tuple[list[re.Pattern], CommandType, Optional[dict[str, str]]]] = [
    # 按优先级从高到低排列
    (_PATTERN_CREATE_SITE, CommandType.CREATE_SITE, None),
    (_PATTERN_KEYWORD, CommandType.CHANGE_KEYWORD, None),
    (_PATTERN_REANALYZE, CommandType.REANALYZE, None),
    (_PATTERN_REBUILD, CommandType.REBUILD, None),
    ([_PATTERN_EXPORT_1, _PATTERN_EXPORT_2], CommandType.EXPORT, None),
    ([_PATTERN_DEBUG_1, _PATTERN_DEBUG_2], CommandType.DEBUG, None),
    ([_PATTERN_FULL_1, _PATTERN_FULL_2], CommandType.FULL_RUN, None),
]


# ══════════════════════════════════════════════════════════════════════════
# 字段解析工具
# ══════════════════════════════════════════════════════════════════════════

# 字段分隔符: 中文逗号、英文逗号、中文顿号、空格、和/与
_FIELD_SEPARATORS = re.compile(r"[,，、\s]|和|与")


def _split_fields(raw: str) -> list[str]:
    """分割字段字符串为字段名列表

    支持分隔符: 逗号（中英文）、顿号、空格、"和"、"与"

    Args:
        raw: 原始字段字符串（如 "标题、价格、销量"）

    Returns:
        字段名列表，已去空去重
    """
    if not raw:
        return []
    fields = []
    seen = set()
    for f in _FIELD_SEPARATORS.split(raw):
        f = f.strip()
        if f and f not in seen:
            fields.append(f)
            seen.add(f)
    return fields


def _normalize_site_name(raw: str) -> str:
    """规范化站点名

    Args:
        raw: 原始站点名

    Returns:
        规范化后的站点名（去首尾空格）
    """
    return raw.strip()


def _normalize_output_format(raw: Optional[str]) -> Optional[str]:
    """规范化输出格式

    Args:
        raw: 原始输出格式字符串（如 "Excel"、"excel"、"xlsx"）

    Returns:
        规范化后的格式名（小写），无法识别时返回 None
    """
    if not raw:
        return None
    raw = raw.strip().lower()
    # 兼容常见别名
    alias_map = {
        "xlsx": "excel",
        "xls": "excel",
        "excel": "excel",
        "csv": "csv",
        "json": "json",
        "js": "json",
    }
    return alias_map.get(raw, raw)


# ══════════════════════════════════════════════════════════════════════════
# 主解析函数
# ══════════════════════════════════════════════════════════════════════════

def parse(text: str) -> Command:
    """将自然语言（DSL 指令）解析为 Command

    这是最主要的解析入口。接收用户的 DSL 指令文本，
    输出一个结构化的 Command 对象。

    Args:
        text: 用户输入的自然语言 / DSL 指令

    Returns:
        解析后的 Command 对象

    Raises:
        ParseError: 输入不符合任何 DSL 模式

    Usage:
        cmd = parse("新网站 淘宝 https://taobao.com 字段：标题、价格 输出：Excel")
        cmd.type    # CommandType.CREATE_SITE
        cmd.params.site_name  # "淘宝"
        cmd.params.url        # "https://taobao.com"
        cmd.params.fields     # ["标题", "价格"]
        cmd.params.output_format  # "excel"
    """
    if not text or not text.strip():
        raise ParseError("输入不能为空")

    text = text.strip()

    # 依次尝试匹配所有 DSL 模式
    for patterns, cmd_type, _ in DSL_PATTERNS:
        pattern_list = patterns if isinstance(patterns, list) else [patterns]
        for pattern in pattern_list:
            match = pattern.search(text)
            if match:
                return _build_command(match, cmd_type, text)

    raise ParseError("无法识别的 DSL 指令", origin=text)


def parse_from_cli(
    site: str = "",
    mode: str = "debug",
    keyword: str = "",
    output_format: str = "",
) -> Command:
    """从 CLI 参数解析 Command

    用于命令行入口的统一封装。

    Args:
        site: 站点名或 sites/ 下的路径
        mode: "debug" 或 "full"
        keyword: 搜索关键词（可选）
        output_format: 输出格式（可选）

    Returns:
        解析后的 Command 对象

    Usage:
        cmd = parse_from_cli(site="douban", mode="full")
        cmd.type  # CommandType.FULL_RUN

        cmd = parse_from_cli(site="douyin", mode="debug", keyword="手机")
        cmd.type  # CommandType.DEBUG
    """
    if not site:
        raise ParseError("CLI 参数缺少站点名")

    if mode == "full":
        cmd_type = CommandType.FULL_RUN
    else:
        cmd_type = CommandType.DEBUG

    params = CommandParams(
        site_name=_normalize_site_name(site),
        site_path=_normalize_site_name(site),
        keyword=keyword.strip() or None,
        output_format=_normalize_output_format(output_format) or None,
    )

    cmd = Command(
        type=cmd_type,
        origin=f"cli --site {site} --mode {mode}",
        params=params,
        metadata=CommandMetadata(
            source=CommandSource.CLI,
            origin=f"--site {site} --mode {mode}",
        ),
    )
    return cmd


# ══════════════════════════════════════════════════════════════════════════
# 内部构建函数
# ══════════════════════════════════════════════════════════════════════════

def _build_command(match: re.Match, cmd_type: CommandType, origin: str) -> Command:
    """从正则匹配结果构建 Command

    Args:
        match: 正则匹配结果
        cmd_type: 匹配的 Command 类型
        origin: 原始输入文本

    Returns:
        构建完成的 Command
    """
    groups = match.groupdict()

    # 提取并规范化各参数
    site_name = _normalize_site_name(groups.get("site_name", "") or "")
    url = (groups.get("url") or "").strip() or None

    fields_raw = (groups.get("fields_raw") or "").strip()
    fields = _split_fields(fields_raw) if fields_raw else []

    keyword = (groups.get("keyword") or "").strip() or None
    fmt_raw = (groups.get("fmt") or "").strip() or None
    output_format = _normalize_output_format(fmt_raw)

    # 构建参数
    params = CommandParams(
        site_name=site_name,
        url=url,
        fields=fields,
        keyword=keyword,
        output_format=output_format,
        site_path=site_name if site_name else None,
    )

    # 构建 Command
    cmd = Command(
        type=cmd_type,
        origin=origin,
        params=params,
        metadata=CommandMetadata(
            source=CommandSource.NL,
            origin=origin,
        ),
    )

    return cmd


# 快捷解析器类（保留实例化方式，兼容 future 扩展）

class Parser:
    """DSL 解析器

    保留为类的形式，便于 future 扩展（如注入配置、定制模式）。

    当前的使用方式为函数式（parse / parse_from_cli），
    同时也支持实例化调用：

        parser = Parser()
        cmd = parser.parse("新网站 淘宝 https://taobao.com")
    """

    def parse(self, text: str) -> Command:
        """解析 DSL 指令"""
        return parse(text)

    def parse_from_cli(self, **kwargs) -> Command:
        """从 CLI 参数解析"""
        return parse_from_cli(**kwargs)
