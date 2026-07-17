"""
豆瓣电影 Top250 命令行入口

Usage:
    python sites/douban/main.py --mode debug   # 抓 1 页预览
    python sites/douban/main.py --mode full    # 全量 10 页 250 条
"""

import argparse
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from bs4 import BeautifulSoup
from core.base_crawler import BaseCrawler
from core.storage import save_data


class DoubanCrawler(BaseCrawler):
    """豆瓣电影 Top250 爬虫"""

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

            # 1. 电影名称
            title_el = item.select_one("div.hd span.title")
            row["电影名称"] = title_el.get_text(strip=True) if title_el else ""

            # 2. 导演、主演、年份、国家、类型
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
                    # 导演/主演：用 3+ 连续空白分割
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

            # 3. 评分
            rating_el = item.select_one("span.rating_num")
            row["评分"] = rating_el.get_text(strip=True) if rating_el else ""

            # 4. 评价人数
            row["评价人数"] = ""
            rating_area = item.select_one("div.bd > div")
            if rating_area:
                for s in rating_area.find_all("span"):
                    txt = s.get_text(strip=True)
                    if "人评价" in txt:
                        row["评价人数"] = txt
                        break

            # 5. 一句话简介
            quote_el = item.select_one("p.quote")
            row["一句话简介"] = quote_el.get_text(strip=True) if quote_el else ""

            results.append(row)

        return results

    async def save(self, data: list[dict]) -> None:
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

        if self.mode == "debug":
            if all_data:
                print(f"\n{'=' * 60}")
                print(f"  采集预览（前 {len(all_data)} 条）")
                print(f"{'=' * 60}")
                for i, row in enumerate(all_data, 1):
                    print(f"\n  --- 第 {i} 条 ---")
                    for key, val in row.items():
                        print(f"    {key}: {val}")
                print(f"\n{'=' * 60}")
                print("  提示: 使用 --mode full 执行全量抓取")
                print(f"{'=' * 60}")
            else:
                print("  ⚠ 未采集到数据")
        else:
            if all_data:
                await self.save(all_data)
                print(f"\n  ✅ 共采集 {len(all_data)} 条数据")
            else:
                print("  ⚠ 未采集到任何数据")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="豆瓣电影 Top250 爬虫",
    )
    parser.add_argument(
        "--mode",
        choices=["debug", "full"],
        default="debug",
        help="debug=预览, full=全量",
    )
    args = parser.parse_args()

    config_dir = Path(__file__).resolve().parent

    crawler = DoubanCrawler()
    crawler.mode = args.mode

    async def _run() -> None:
        await crawler.init(str(config_dir))
        await crawler.run()
        await crawler.close()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
