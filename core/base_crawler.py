"""抽象基类 - 定义采集器生命周期

所有站点适配器都应继承 ``BaseCrawler`` 并至少实现 ``parse`` 方法。

生命周期（由 ``run()`` 编排）::

    init(config_path) → fetch(url) → parse(html) → save(data)

翻页流程支持 url_pattern、url_params、click_next、scroll、api_json 五种模式。
"""

import json
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.anti_detect import RandomDelay
from core.http_client import SmartHttpClient
from core.storage import save_data
from shared.utils import load_yaml


class BaseCrawler(ABC):
    """爬虫抽象基类

    Usage::

        class MyCrawler(BaseCrawler):
            async def parse(self, raw_html: str) -> List[Dict]:
                return self._extract_fields(raw_html)

        crawler = MyCrawler()
        await crawler.init("sites/mysite/")
        await crawler.run()
    """

    def __init__(self) -> None:
        self.config: Dict[str, Any] = {}
        self.fields: List[Dict[str, Any]] = []
        self.site_name: str = ""
        self.mode: str = "full"
        self._http_client: Optional[SmartHttpClient] = None
        self._delay: Optional[RandomDelay] = None

    # ── 生命周期：抽象方法 ──────────────────────────────────────────

    @abstractmethod
    async def init(self, config_path: str) -> None:
        """加载站点配置

        从 ``config_path`` 目录中读取 ``site_config.yaml`` 和 ``fields.yaml``。

        Args:
            config_path: 站点配置目录（如 ``sites/taobao/``）
        """
        ...

    @abstractmethod
    async def fetch(self, url: str) -> str:
        """获取页面内容

        Args:
            url: 目标 URL

        Returns:
            页面文本内容（HTML 或 JSON 字符串）
        """
        ...

    @abstractmethod
    async def parse(self, raw_html: str) -> List[Dict[str, Any]]:
        """解析原始内容，提取结构化数据

        Args:
            raw_html: 页面文本内容

        Returns:
            提取的字典列表，每个字典对应一条记录
        """
        ...

    @abstractmethod
    async def save(self, data: List[Dict[str, Any]]) -> None:
        """将采集结果持久化到本地文件

        Args:
            data: 采集的结构化数据列表
        """
        ...

    @abstractmethod
    async def run(self) -> None:
        """执行完整采集流程

        ``run()`` 编排完整的采集生命周期。
        子类应至少调用 ``_do_init → _do_fetch → _extract_fields → save_data``。
        """
        ...

    # ── 翻页钩子 ──────────────────────────────────────────────────

    async def get_next_page(
        self, current_url: str, page_num: int
    ) -> Optional[str]:
        """翻页钩子 — 子类可重写

        当 ``site_config.yaml`` 的 ``pagination.type`` 不足以表达翻页逻辑时，
        重写此方法自定义下一页 URL 的生成。

        Args:
            current_url: 当前页 URL
            page_num: 当前页码（从 1 开始）

        Returns:
            下一页 URL，返回 None 表示翻页结束
        """
        return None

    # ── 初始化实现 ──────────────────────────────────────────────────

    async def _do_init(self, config_path: str, mode: str = "full") -> None:
        """具体的初始化逻辑（供子类 init 调用）

        Args:
            config_path: 配置目录路径
            mode: debug / full
        """
        self.mode = mode
        config_dir = Path(config_path)

        self.config = load_yaml(str(config_dir / "site_config.yaml"))
        raw_fields = load_yaml(str(config_dir / "fields.yaml"))

        # 站点名称：优先取 root.name 或 site.name
        self.site_name = (
            self.config.get("name")
            or self.config.get("site", {}).get("name")
            or config_dir.name
        )

        # 归一化字段格式（支持 dict 和 list 两种写法）
        self.fields = self._normalize_fields(raw_fields.get("fields", []))

        self._http_client = SmartHttpClient(self.config, mode)
        self._delay = RandomDelay.from_config(self.config)

    # ── 获取实现 ────────────────────────────────────────────────────

    async def _do_fetch(self, url: str) -> str:
        """具体的请求实现（供子类 fetch 调用）"""
        if self._http_client is None:
            raise RuntimeError("请先调用 init() 初始化爬虫")

        if self._delay:
            await self._delay.wait()

        return await self._http_client.fetch(url)

    # ── 字段归一化 ──────────────────────────────────────────────────

    def _normalize_fields(
        self, raw: Any
    ) -> List[Dict[str, Any]]:
        """将两种格式的 fields 归一化为统一内部表示

        **格式 A（列表，旧版）**::

            fields:
              - name: "title"
                selector: "h1"
                attribute: "text"

        **格式 B（字典，新版）**::

            fields:
              标题:
                selector: "h1.product-title::text"
                type: "css"
        """
        normalized: List[Dict[str, Any]] = []

        if isinstance(raw, list):
            # 格式 A — 直接使用
            for item in raw:
                if not isinstance(item, dict):
                    continue
                normalized.append(dict(item))

        elif isinstance(raw, dict):
            # 格式 B — 将 key 作为 display / name
            for display_name, cfg in raw.items():
                if not isinstance(cfg, dict):
                    continue
                entry: Dict[str, Any] = dict(cfg)
                entry.setdefault("name", display_name)
                entry.setdefault("display", display_name)
                normalized.append(entry)

        # 解析 ``selector::attr`` 后缀
        for f in normalized:
            sel = f.get("selector", "")
            if "::" in sel:
                parts = sel.split("::", 1)
                f["selector"] = parts[0]
                f["attribute"] = parts[1]

            # type 简写 → 字段名映射
            ftype = f.get("type", "").lower()
            if ftype == "jsonpath":
                f["jsonpath"] = f.get("jsonpath") or f.get("selector", "")
            elif ftype == "xpath":
                f["xpath"] = f.get("xpath") or f.get("selector", "")
            elif ftype == "regex":
                f["regex"] = f.get("regex") or f.get("selector", "")

        return normalized

    # ── 字段提取工具 ────────────────────────────────────────────────

    def _extract_fields(self, raw_html: str) -> List[Dict[str, Any]]:
        """根据 fields.yaml 配置从 HTML/JSON 中提取字段

        尝试 JSON 解析失败后回退到 CSS / XPath / 正则 选择器。

        若 ``site_config.yaml`` 中定义了 ``item_selector``，
        则遍历每个匹配元素分别提取（列表页）；否则将整个页面
        视为单条记录处理（详情页）。

        Returns:
            提取结果列表
        """
        # ── 尝试 JSON 解析 ──────────────────────────────────────
        try:
            json_data = json.loads(raw_html)
            return self._extract_from_json(json_data)
        except json.JSONDecodeError:
            pass

        # ── 从 HTML 中提取 ──────────────────────────────────────
        return self._extract_from_html(raw_html)

    # ── JSON 提取 ──────────────────────────────────────────────────

    def _extract_from_json(self, data: Any) -> List[Dict[str, Any]]:
        """从 JSON 数据中提取字段（递归 JSONPath 查找）"""
        def _find_by_path(obj: Any, path: str) -> Optional[str]:
            if not path:
                return None
            parts = re.split(r"[./]", path.strip())
            current = obj
            try:
                for part in parts:
                    if isinstance(current, list):
                        current = current[int(part)] if part.isdigit() else current[0]
                    elif isinstance(current, dict):
                        current = current[part]
                    else:
                        return str(current)
            except (KeyError, IndexError, ValueError, TypeError):
                return None
            return str(current) if isinstance(current, (str, int, float)) else None

        items: list = data if isinstance(data, list) else [data]

        results: List[Dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            row: Dict[str, Any] = {}
            for field in self.fields:
                name = field.get("name", "")
                jsonpath = (
                    field.get("jsonpath")
                    or field.get("selector", "")
                )
                value = _find_by_path(item, jsonpath)
                if value is None and field.get("required"):
                    value = field.get("default", "")
                row[name] = self._apply_transform(value, field)
            results.append(row)

        return results

    # ── HTML 提取 ──────────────────────────────────────────────────

    def _extract_from_html(self, raw_html: str) -> List[Dict[str, Any]]:
        """从 HTML 中提取字段（CSS / XPath / Regex）"""
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")

        item_sel = self.config.get("item_selector", "")
        if item_sel:
            items = soup.select(item_sel)
        else:
            items = [soup]

        results: List[Dict[str, Any]] = []
        for item in items:
            row: Dict[str, Any] = {}
            for field in self.fields:
                value = self._extract_field(item, field, raw_html)
                row[field.get("name", "")] = value
            results.append(row)

        if self.mode == "debug":
            results = results[:2]

        return results

    def _extract_field(
        self,
        item: Any,
        field: Dict[str, Any],
        raw_html: str,
    ) -> Any:
        """从单个元素中提取一个字段的值

        按宪法优先级：CSS > XPath > Regex
        """
        value: Optional[str] = None
        from bs4 import Tag

        ftype = field.get("type", "").lower()

        # ── 1. CSS 选择器 ─────────────────────────────────────
        selector = field.get("selector", "")
        if selector and isinstance(item, Tag) and ftype in ("", "css"):
            attr = field.get("attribute", "text")
            matched = item.select_one(selector)
            if matched:
                if attr == "text" or not attr:
                    value = matched.get_text(strip=True)
                else:
                    value = matched.get(attr, "")

        # ── 2. XPath ──────────────────────────────────────────
        if not value:
            xpath = field.get("xpath", "")
            if xpath:
                try:
                    from lxml import etree
                    from io import StringIO
                    parser = etree.HTMLParser()
                    tree = etree.parse(StringIO(raw_html), parser)
                    nodes = tree.xpath(xpath)
                    if nodes:
                        value = "".join(
                            node.text or "" for node in nodes
                        ).strip()
                except Exception:
                    pass

        # ── 3. 正则表达式 ──────────────────────────────────────
        if not value:
            regex = field.get("regex", "")
            if regex:
                match = re.search(regex, raw_html)
                if match:
                    value = match.group(1) if match.lastindex else match.group(0)

        # ── 4. 默认值 ──────────────────────────────────────────
        if not value:
            value = field.get("default", "")

        return self._apply_transform(value, field)

    # ── 字段转换 ──────────────────────────────────────────────────

    @staticmethod
    def _apply_transform(value: Any, field: Dict[str, Any]) -> Any:
        """对提取的值应用转换函数"""
        if not isinstance(value, str):
            return value

        transform = field.get("transform", "")
        if not transform:
            return value

        if transform == "strip":
            return value.strip()
        elif transform == "lower":
            return value.lower()
        elif transform == "upper":
            return value.upper()
        elif transform.startswith("replace:"):
            parts = transform.split(":", 2)
            if len(parts) >= 3:
                return value.replace(parts[1], parts[2])
        elif transform.startswith("extract:"):
            pattern = transform.split(":", 1)[1]
            match = re.search(pattern, value)
            if match:
                return match.group(1) if match.lastindex else match.group(0)

        return value

    # ── 翻页枚举 ──────────────────────────────────────────────────

    def _page_urls(self) -> List[str]:
        """根据分页配置生成所有待抓取 URL 列表

        支持以下翻页类型：
        - ``url_pattern``  — URL 模板 ``{page}`` 替换
        - ``url_params``   — 查询参数递增（``?page=1``）
        - ``api_json``     — REST API 分页
        - ``click_next``   — 点击"下一页"
        - ``scroll``       — 无限滚动
        """
        pagination = self.config.get("pagination", {})
        ptype = pagination.get("type", "")

        entry_url = (
            self.config.get("entry_url")
            or self.config.get("site", {}).get("entry_url", "")
        )

        if ptype == "url_pattern":
            template = pagination.get("url_pattern", "")
            if not template:
                return [entry_url]
            return self._urls_from_template(template, pagination)

        if ptype == "url_params":
            return self._urls_from_params(entry_url, pagination)

        if ptype == "api_json":
            return [entry_url]

        # click_next / scroll / 无翻页
        return [entry_url]

    def _urls_from_template(
        self, template: str, pagination: dict
    ) -> List[str]:
        """生成 URL 模板翻页序列"""
        start = int(pagination.get("start_page", 1))
        max_pages = int(pagination.get("max_pages", 9999))
        end = pagination.get("end_page")
        if end is not None:
            max_pages = min(max_pages, int(end))
        return [
            template.replace("{page}", str(p))
            for p in range(start, start + max_pages)
        ]

    def _urls_from_params(
        self, entry_url: str, pagination: dict
    ) -> List[str]:
        """生成参数翻页序列（``?page=1&...``）"""
        param = pagination.get("param_name", "page")
        start = int(pagination.get("start_from", 1))
        max_pages = int(pagination.get("max_pages", 10))

        separator = "&" if "?" in entry_url else "?"
        return [
            f"{entry_url}{separator}{param}={p}"
            for p in range(start, start + max_pages)
        ]

    # ── 输出格式辅助 ──────────────────────────────────────────────

    def _get_output_format(self) -> str:
        """从配置中获取输出格式（优先级：config.root.output > config.output.format > 默认）"""
        return (
            self.config.get("output", {}).get("format")
            or "csv"
        )

    # ── 清理 ──────────────────────────────────────────────────────

    async def close(self) -> None:
        """释放底层 HTTP 客户端等资源"""
        if self._http_client is not None:
            await self._http_client.close()
