"""
豆瓣电影 Top250 适配器

由于豆瓣页面信息密集（导演/主演/年份/国家/类型 混排在同一个 <p> 标签中），
纯 YAML 配置无法完成精准提取，故在 adapter.py 中实现自定义解析。

翻页规则：?start=0 → ?start=25 → ?start=50 ... → ?start=225（共10页，每页25条）
"""

import re
from bs4 import BeautifulSoup
from core.base_crawler import BaseCrawler


class SiteAdapter(BaseCrawler):
    """豆瓣电影 Top250 适配器"""

    async def init(self, config_path: str) -> None:
        await self._do_init(config_path, self.mode)

    async def fetch(self, url: str) -> str:
        return await self._do_fetch(url)

    async def parse(self, raw_html: str) -> list[dict]:
        soup = BeautifulSoup(raw_html, "html.parser")
        items = soup.select("ol.grid_view li")
        results: list[dict] = []

        for item in items:
            row = {}

            title_el = item.select_one("div.hd span.title")
            row["电影名称"] = title_el.get_text(strip=True) if title_el else ""

            p_tag = item.select_one("div.bd p")
            if p_tag:
                html_str = str(p_tag)
                texts = html_str.split("<br/>")
                parts = [
                    BeautifulSoup(t, "html.parser").get_text(strip=True)
                    for t in texts
                ]

                if parts:
                    line1 = parts[0]
                    parts_line1 = [p.strip() for p in re.split(r"\s{3,}", line1)]
                    row["导演"] = (
                        parts_line1[0].replace("导演:", "").strip()
                        if parts_line1 else ""
                    )
                    row["主演"] = (
                        parts_line1[1].replace("主演:", "").strip()
                        if len(parts_line1) > 1 else ""
                    )

                if len(parts) >= 2:
                    line2 = parts[1]
                    segs = [s.strip() for s in line2.split("/")]
                    row["年份"] = segs[0] if len(segs) > 0 else ""
                    row["国家"] = segs[1] if len(segs) > 1 else ""
                    row["类型"] = "/".join(segs[2:]).strip() if len(segs) > 2 else ""
                else:
                    row["年份"] = row["国家"] = row["类型"] = ""
            else:
                row["导演"] = row["主演"] = ""
                row["年份"] = row["国家"] = row["类型"] = ""

            rating_el = item.select_one("span.rating_num")
            row["评分"] = rating_el.get_text(strip=True) if rating_el else ""

            row["评价人数"] = ""
            rating_area = item.select_one("div.bd > div")
            if rating_area:
                for s in rating_area.find_all("span"):
                    txt = s.get_text(strip=True)
                    if "人评价" in txt:
                        row["评价人数"] = txt
                        break

            quote_el = item.select_one("p.quote")
            row["一句话简介"] = quote_el.get_text(strip=True) if quote_el else ""

            results.append(row)

        return results

    async def save(self, data: list[dict]) -> None:
        from core.storage import save_data
        await save_data(data, self.config, self.site_name)

    async def run(self) -> None:
        all_data: list[dict] = []

        for page_num, start in enumerate(range(0, 250, 25)):
            if self.mode == "debug" and page_num >= 1:
                print("  [debug] 达到预览上限 1 页，停止翻页")
                break

            url = f"https://movie.douban.com/top250?start={start}&filter="
            print(f"  ▶ 第 {page_num + 1}/10 页: start={start}")
            html = await self.fetch(url)
            data = await self.parse(html)
            print(f"    本条返回 {len(data)} 条记录")
            all_data.extend(data)

        if all_data:
            await self.save(all_data)
            print(f"\n  ✅ 共采集 {len(all_data)} 条数据")
        else:
            print("  ⚠ 未采集到任何数据")

    async def get_next_page(self, current_url: str, page_num: int) -> str | None:
        next_start = page_num * 25
        if next_start >= 250:
            return None
        return f"https://movie.douban.com/top250?start={next_start}&filter="
