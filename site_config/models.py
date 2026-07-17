"""
Site Config Models — 站点配置数据模型

所有站点配置的数据模型定义。
ConfigManager 基于这些模型进行读写。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class PaginationSettings:
    """翻页设置"""
    type: str = "url_params"
    """翻页类型: url_params / url_pattern / click_next / scroll / api_offset"""
    param_name: str = "page"
    """翻页参数名"""
    start_from: int = 1
    """起始页码"""
    max_pages: int = 10
    """最大页数"""
    page_size: int = 20
    """每页条目数（API翻页用）"""
    scroll_times: int = 5
    """滚动次数（scroll 类型用）"""


@dataclass
class OutputConfig:
    """输出配置"""
    format: str = "csv"
    """输出格式: csv / json / excel"""


@dataclass
class WorkflowSettings:
    """Workflow 设置"""
    js_render_enabled: bool = False
    """是否启用 JS 渲染"""
    js_wait_time: int = 2
    """JS 渲染等待时间（秒）"""
    js_scroll: bool = False
    """是否模拟滚动"""
    proxy: str = ""
    """代理地址"""
    delay_range: list[float] = field(default_factory=lambda: [1.0, 3.0])
    """随机延迟范围 [min, max]"""
    headers: dict[str, str] = field(default_factory=dict)
    """自定义请求头"""
    item_selector: str = ""
    """列表项容器选择器"""
    strategy_method: str = ""
    """采集策略（如 api_only）"""
    stop_on_captcha: bool = True
    """遇到验证码是否停止"""


@dataclass
class FieldMapping:
    """字段映射

    描述一个输出字段与选择器之间的映射关系。
    """
    name: str = ""
    """字段名（中文）"""
    selector: str = ""
    """选择器表达式"""
    selector_type: str = "css"
    """选择器类型: css / xpath / regex / jsonpath"""
    attribute: str = ""
    """要提取的 HTML 属性（如 href, src）"""
    transform: str = ""
    """值转换函数（如 strip, lower, replace:old:new）"""


@dataclass
class ConfigVersion:
    """配置版本信息

    每条站点配置都有版本号，用于追踪变更和向后兼容。
    """
    version: str = "1.0.0"
    """当前版本号（语义化版本）"""
    compatible_min: str = "2.0.0"
    """最低兼容产品版本"""
    created_at: Optional[datetime] = None
    """配置创建时间"""
    updated_at: Optional[datetime] = None
    """配置最后更新时间"""
    changelog: list[str] = field(default_factory=list)
    """变更记录"""


@dataclass
class ConfigMetadata:
    """配置元信息"""
    site_name: str = ""
    """站点中文名"""
    site_path: str = ""
    """sites/ 下的文件夹名"""
    domain: str = ""
    """域名"""
    entry_url: str = ""
    """入口 URL"""
    version: ConfigVersion = field(default_factory=ConfigVersion)
    """版本信息"""
    source: str = "manual"
    """创建来源: auto / manual / plugin"""


@dataclass
class SiteConfigData:
    """完整站点配置

    这是 ConfigManager 读写配置的统一数据结构。
    包含站点信息、字段映射、输出配置、Workflow 设置等。

    此模型适配现有的 site_config.yaml + fields.yaml 格式。
    """
    metadata: ConfigMetadata = field(default_factory=ConfigMetadata)
    """配置元信息"""
    fields: list[FieldMapping] = field(default_factory=list)
    """字段映射列表"""
    output: OutputConfig = field(default_factory=OutputConfig)
    """输出配置"""
    workflow: WorkflowSettings = field(default_factory=WorkflowSettings)
    """Workflow 设置"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段（未来兼容）"""

    @property
    def field_count(self) -> int:
        return len(self.fields)

    @property
    def site_name(self) -> str:
        return self.metadata.site_name

    @property
    def entry_url(self) -> str:
        return self.metadata.entry_url

    def summary(self) -> str:
        parts = [f"Site: {self.metadata.site_name}"]
        if self.metadata.entry_url:
            parts.append(f"URL: {self.metadata.entry_url[:40]}")
        parts.append(f"Fields: {self.field_count}")
        parts.append(f"Output: {self.output.format}")
        parts.append(f"Version: {self.metadata.version.version}")
        return " | ".join(parts)
