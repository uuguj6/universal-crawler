"""
Config Manager — 统一站点配置管理器

所有站点配置的读写必须通过 ConfigManager。
Workflow / Preview / FullRun / Plugin 不得直接读写配置文件。

ConfigManager 负责:
    - 读取站点配置（site_config.yaml + fields.yaml）
    - 写入站点配置
    - 管理配置版本
    - 验证配置合法性
    - 提供统一的 Python API

当前的实现适配 V1 的 YAML 文件格式，保持向后兼容。
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from site_config.models import (
    SiteConfigData,
    FieldMapping,
    OutputConfig,
    WorkflowSettings,
    PaginationSettings,
    ConfigMetadata,
    ConfigVersion,
)


# ══════════════════════════════════════════════════════════════════════════
# 配置文件名常量
# ══════════════════════════════════════════════════════════════════════════

_SITE_CONFIG_FILE = "site_config.yaml"
_FIELDS_CONFIG_FILE = "fields.yaml"
_VERSION_FILE = ".config_version.json"
_SITES_ROOT = Path("sites")


class ConfigError(Exception):
    """配置管理基础异常"""
    pass


class ConfigNotFoundError(ConfigError):
    """站点配置不存在"""
    pass


class ConfigValidationError(ConfigError):
    """配置校验失败"""
    pass


class ConfigManager:
    """统一站点配置管理器

    所有站点配置的读写必须通过此管理器。
    不直接操作 YAML 文件。

    Usage:
        manager = ConfigManager()

        # 读取现有配置
        config = manager.load("douban")
        print(config.site_name)
        print(config.fields)

        # 保存配置
        manager.save(config)

        # 列出所有站点
        sites = manager.list_sites()

        # 检查配置是否存在
        if manager.exists("taobao"):
            config = manager.load("taobao")
    """

    # ── 读取 ──────────────────────────────────────────────────────────

    def load(self, site_name: str) -> SiteConfigData:
        """加载站点配置

        读取 sites/{site_name}/ 下的 site_config.yaml 和 fields.yaml，
        合并为一个 SiteConfigData 对象。

        Args:
            site_name: 站点名（sites/ 下的文件夹名）

        Returns:
            SiteConfigData 对象

        Raises:
            ConfigNotFoundError: 站点目录或配置文件不存在
        """
        site_dir = _SITES_ROOT / site_name
        if not site_dir.exists() or not site_dir.is_dir():
            raise ConfigNotFoundError(f"站点目录不存在: {site_name}")

        config_path = site_dir / _SITE_CONFIG_FILE
        if not config_path.exists():
            raise ConfigNotFoundError(f"站点配置文件不存在: {config_path}")

        # 读取 site_config.yaml
        site_config = self._load_yaml_file(config_path) or {}

        # 读取 fields.yaml
        fields = self._load_fields(site_dir)

        # 读取版本信息
        version = self._load_version(site_dir)

        # 解析并组装
        config = SiteConfigData(
            metadata=ConfigMetadata(
                site_name=site_config.get("name", site_name),
                site_path=site_name,
                domain=self._extract_domain(
                    site_config.get("entry_url", "")
                ),
                entry_url=site_config.get("entry_url", ""),
                version=version,
            ),
            fields=fields,
            output=OutputConfig(
                format=site_config.get("output", {}).get("format", "csv"),
            ),
            workflow=WorkflowSettings(
                js_render_enabled=self._parse_js_enabled(
                    site_config.get("js_render", False)
                ),
                proxy=site_config.get("proxy", ""),
                delay_range=self._parse_delay_range(
                    site_config.get("delay_range", [1, 3])
                ),
                headers=site_config.get("headers", {}),
                item_selector=site_config.get("item_selector", ""),
                stop_on_captcha=site_config.get("strategy", {}).get("stop_on_captcha", True),
            ),
            extra=self._collect_extra(site_config),
        )

        # 尝试解析 pagination
        pagination = site_config.get("pagination", {})
        if pagination:
            config.workflow.__dict__.update({
                "_pagination_settings": PaginationSettings(
                    type=pagination.get("type", "url_params"),
                    param_name=pagination.get("param_name", "page"),
                    start_from=pagination.get("start_from", 1),
                    max_pages=pagination.get("max_pages", 10),
                    scroll_times=pagination.get("scroll_times", 5),
                )
            })

        return config

    # ── 保存 ──────────────────────────────────────────────────────────

    def save(self, config: SiteConfigData) -> None:
        """保存站点配置

        将 SiteConfigData 写回到 site_config.yaml 和 fields.yaml。

        Args:
            config: 要保存的 SiteConfigData

        Raises:
            ConfigValidationError: 配置不合法
        """
        from site_config.validator import ConfigValidator
        report = ConfigValidator().validate(config)
        if not report:
            raise ConfigValidationError(
                f"配置校验失败: {'; '.join(report.errors)}"
            )

        site_name = config.metadata.site_path or config.metadata.site_name
        site_dir = _SITES_ROOT / site_name
        site_dir.mkdir(parents=True, exist_ok=True)

        # 构建 site_config.yaml 内容
        site_config = self._build_site_config(config)

        # 写入 site_config.yaml
        config_path = site_dir / _SITE_CONFIG_FILE
        self._save_yaml_file(config_path, site_config)

        # 写入 fields.yaml
        self._save_fields(site_dir, config.fields)

        # 更新并写入版本信息
        config.metadata.version.updated_at = datetime.now()

    # ── 查询 ──────────────────────────────────────────────────────────

    def exists(self, site_name: str) -> bool:
        """检查站点配置是否存在

        Args:
            site_name: 站点名

        Returns:
            True 表示配置存在
        """
        site_dir = _SITES_ROOT / site_name
        config_file = site_dir / _SITE_CONFIG_FILE
        return site_dir.exists() and config_file.exists()

    def list_sites(self) -> list[str]:
        """列出所有已配置的站点

        Returns:
            站点名列表
        """
        if not _SITES_ROOT.exists():
            return []
        sites = []
        for item in sorted(_SITES_ROOT.iterdir()):
            if item.is_dir() and (item / _SITE_CONFIG_FILE).exists():
                sites.append(item.name)
        return sites

    def get_site_path(self, site_name: str) -> str:
        """获取站点目录绝对路径

        Args:
            site_name: 站点名

        Returns:
            绝对路径字符串
        """
        return str((_SITES_ROOT / site_name).resolve())

    # ── 版本管理 ─────────────────────────────────────────────────────

    def get_version(self, site_name: str) -> Optional[ConfigVersion]:
        """获取站点配置版本

        Args:
            site_name: 站点名

        Returns:
            ConfigVersion 对象，站点不存在时返回 None
        """
        site_dir = _SITES_ROOT / site_name
        if not site_dir.exists():
            return None
        return self._load_version(site_dir)

    # ── 内部方法：YAML 读写 ───────────────────────────────────────────

    def _load_yaml_file(self, path: Path) -> Optional[dict[str, Any]]:
        """加载 YAML 文件（支持单文档和多文档格式）"""
        try:
            import yaml
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            try:
                return yaml.safe_load(text)
            except yaml.YAMLError:
                # 多文档格式（---开头和结尾），取第一个文档
                for doc in yaml.safe_load_all(text):
                    if isinstance(doc, dict):
                        return doc
                    return doc
                return None
        except Exception:
            return None

    def _save_yaml_file(self, path: Path, data: dict[str, Any]) -> None:
        """保存 YAML 文件"""
        import yaml
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    # ── 内部方法：字段读写 ─────────────────────────────────────────────

    def _load_fields(self, site_dir: Path) -> list[FieldMapping]:
        """从 fields.yaml 加载字段映射"""
        fields_path = site_dir / _FIELDS_CONFIG_FILE
        if not fields_path.exists():
            return []

        raw = self._load_yaml_file(fields_path) or {}
        fields_raw = raw.get("fields", {})

        result: list[FieldMapping] = []
        if isinstance(fields_raw, dict):
            for name, cfg in fields_raw.items():
                if not isinstance(cfg, dict):
                    continue
                selector_raw = cfg.get("selector", "")
                selector = selector_raw
                sel_type = cfg.get("type", "css")
                attr = ""
                if "::" in selector_raw:
                    parts = selector_raw.split("::", 1)
                    selector = parts[0]
                    attr = parts[1]
                result.append(FieldMapping(
                    name=name,
                    selector=selector,
                    selector_type=sel_type,
                    attribute=attr,
                ))
        elif isinstance(fields_raw, list):
            for item in fields_raw:
                if not isinstance(item, dict):
                    continue
                result.append(FieldMapping(
                    name=item.get("name", ""),
                    selector=item.get("selector", ""),
                    selector_type=item.get("type", "css"),
                    attribute=item.get("attribute", ""),
                ))
        return result

    def _save_fields(self, site_dir: Path, fields: list[FieldMapping]) -> None:
        """保存字段映射到 fields.yaml"""
        fields_dict: dict[str, dict[str, str]] = {}
        for f in fields:
            selector = f.selector
            if f.attribute:
                selector = f"{selector}::{f.attribute}"
            fields_dict[f.name] = {
                "selector": selector,
                "type": f.selector_type,
            }
        data = {"fields": fields_dict}
        self._save_yaml_file(site_dir / _FIELDS_CONFIG_FILE, data)

    # ── 内部方法：版本管理 ─────────────────────────────────────────────

    def _load_version(self, site_dir: Path) -> ConfigVersion:
        """加载配置版本信息"""
        version_path = site_dir / _VERSION_FILE
        if not version_path.exists():
            site_config = self._load_yaml_file(site_dir / _SITE_CONFIG_FILE) or {}
            now = datetime.now()
            return ConfigVersion(
                version="1.0.0",
                created_at=now,
                updated_at=now,
            )
        try:
            import json
            raw = json.loads(version_path.read_text(encoding="utf-8"))
            return ConfigVersion(
                version=raw.get("version", "1.0.0"),
                compatible_min=raw.get("compatible_min", "2.0.0"),
                created_at=self._parse_dt(raw.get("created_at")),
                updated_at=self._parse_dt(raw.get("updated_at")),
                changelog=raw.get("changelog", []),
            )
        except Exception:
            return ConfigVersion()

    # ── 内部方法：数据转换 ─────────────────────────────────────────────

    def _build_site_config(self, config: SiteConfigData) -> dict[str, Any]:
        """从 SiteConfigData 构建 site_config.yaml 字典"""
        result: dict[str, Any] = {
            "name": config.metadata.site_name,
            "entry_url": config.metadata.entry_url,
            "js_render": config.workflow.js_render_enabled,
        }
        if config.workflow.proxy:
            result["proxy"] = config.workflow.proxy
        if config.workflow.headers:
            result["headers"] = dict(config.workflow.headers)
        result["pagination"] = {
            "type": "url_params",
            "param_name": "page",
            "start_from": 1,
            "max_pages": 10,
        }
        result["delay_range"] = list(config.workflow.delay_range)
        result["output"] = {"format": config.output.format}
        if config.workflow.item_selector:
            result["item_selector"] = config.workflow.item_selector
        return result

    @staticmethod
    def _parse_js_enabled(js_render: Any) -> bool:
        if isinstance(js_render, dict):
            return js_render.get("enabled", False)
        return bool(js_render)

    @staticmethod
    def _parse_delay_range(val: Any) -> list[float]:
        if isinstance(val, list) and len(val) >= 2:
            return [float(val[0]), float(val[1])]
        return [1.0, 3.0]

    @staticmethod
    def _extract_domain(url: str) -> str:
        if not url:
            return ""
        try:
            from urllib.parse import urlparse
            return urlparse(url).hostname or ""
        except Exception:
            return ""

    @staticmethod
    def _collect_extra(site_config: dict[str, Any]) -> dict[str, Any]:
        known_keys = {"name", "entry_url", "js_render", "proxy", "headers",
                       "pagination", "delay_range", "output", "item_selector"}
        return {k: v for k, v in site_config.items() if k not in known_keys}

    @staticmethod
    def _parse_dt(s: Any) -> Optional[datetime]:
        if not s or not isinstance(s, str):
            return None
        try:
            return datetime.fromisoformat(s)
        except (ValueError, TypeError):
            return None


def create_default_manager() -> ConfigManager:
    """创建默认的 ConfigManager

    Returns:
        ConfigManager 实例
    """
    return ConfigManager()
