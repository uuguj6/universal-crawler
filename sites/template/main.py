"""
站点适配器命令行入口

支持 --mode 参数：
  debug: 仅抓取 2 条预览并打印到终端
  full:  全量抓取，写入本地文件

Usage::

    python sites/template/main.py --mode debug
    python sites/template/main.py --mode full
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

# 将项目根目录加入 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from core.base_crawler import BaseCrawler
from core.storage import save_data


class MainAdapter(BaseCrawler):
    """命令行入口适配器"""

    async def init(self, config_path: str) -> None:
        await self._do_init(config_path, self.mode)

    async def fetch(self, url: str) -> str:
        return await self._do_fetch(url)

    async def parse(self, raw_html: str) -> list[dict]:
        return self._extract_fields(raw_html)

    async def save(self, data: list[dict]) -> None:
        await save_data(data, self.config, self.site_name)

    async def run(self) -> None:
        all_data: list[dict] = []

        for url in self._page_urls():
            if self.mode == "debug" and len(all_data) >= 2:
                print("  [debug] 达到预览上限 2 条，停止采集")
                break

            print(f"  ▶ 正在请求: {url}")
            html = await self.fetch(url)
            data = await self.parse(html)
            all_data.extend(data)

        # debug 模式：打印到终端
        if self.mode == "debug":
            if all_data:
                print("\n" + "=" * 60)
                print("  采集预览（前 {} 条）".format(len(all_data)))
                print("=" * 60)
                for i, row in enumerate(all_data, 1):
                    print(f"\n  --- 第 {i} 条 ---")
                    for key, val in row.items():
                        print(f"    {key}: {val}")
                print("\n" + "=" * 60)
                print("  提示: 使用 --mode full 执行全量抓取")
                print("=" * 60)
            else:
                print("  ⚠ 未采集到数据")
        else:
            # full 模式：保存到文件
            if all_data:
                await self.save(all_data)
            else:
                print("  ⚠ 未采集到任何数据")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="通用爬虫 - 站点适配器入口",
    )
    parser.add_argument(
        "--mode",
        choices=["debug", "full"],
        default="debug",
        help="debug=2条预览打印到终端, full=全量抓取写入文件",
    )
    args = parser.parse_args()

    # 当前文件所在目录即为站点配置目录
    config_dir = Path(__file__).resolve().parent

    adapter = MainAdapter()
    adapter.mode = args.mode

    async def _run() -> None:
        await adapter.init(str(config_dir))
        await adapter.run()
        await adapter.close()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
