"""
站点适配器模板

当 site_config.yaml 和 fields.yaml 无法满足采集需求时，
修改此文件实现自定义解析逻辑。

调试模式：python adapter.py --mode debug
全量模式：python adapter.py --mode full
"""

from core.base_crawler import BaseCrawler


class SiteAdapter(BaseCrawler):
    """站点适配器 - 以此结构实现站点特定逻辑"""

    async def init(self, config_path: str) -> None:
        """加载站点配置"""
        await self._do_init(config_path, self.mode)

    async def fetch(self, url: str) -> str:
        """获取页面内容"""
        return await self._do_fetch(url)

    async def parse(self, raw_html: str) -> list[dict]:
        """解析 HTML 页面，提取字段数据

        用于处理 fields.yaml 无法表达的复杂逻辑，
        正常情况下直接调用父类方法。
        """
        return await super().parse(raw_html)  # type: ignore[misc]

    async def save(self, data: list[dict]) -> None:
        """保存数据"""
        from core.storage import save_data
        await save_data(data, self.config, self.site_name)

    async def run(self) -> None:
        """执行完整采集流程"""
        all_data: list[dict] = []

        for url in self._page_urls():
            if self.mode == "debug" and len(all_data) >= 2:
                print("  [debug] 达到预览上限 2 条，停止采集")
                break
            html = await self.fetch(url)
            data = await self.parse(html)
            all_data.extend(data)

        if all_data:
            await self.save(all_data)
        else:
            print("  ⚠ 未采集到任何数据")

    async def get_next_page(self, current_url: str, page_num: int) -> str | None:
        """自定义翻页逻辑，若配置足够则无需重写

        Args:
            current_url: 当前页 URL
            page_num: 当前页码（从 1 开始）

        Returns:
            下一页 URL，返回 None 表示翻页结束
        """
        return None
