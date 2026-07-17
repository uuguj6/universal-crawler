"""
Bilibili 弹幕采集器（基于 XML API 获取全部弹幕）

使用 bilibili-api-python 获取视频 CID，通过 B 站 XML 弹幕接口
(https://api.bilibili.com/x/v1/dm/list.so?oid={cid}) 获取全部弹幕。

用法:
  python adapter.py --mode debug   # 预览 2 条
  python adapter.py --mode full    # 全量采集并保存 Excel
"""

import argparse
import asyncio
import re
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from bilibili_api import video, sync
from core.storage import save_data
from shared.utils import load_yaml


MODE_MAP = {
    1: "滚动",
    4: "底部",
    5: "顶部",
    6: "逆向滚动",
    7: "特殊定位",
    8: "高级",
}


def parse_mode(mode_int: int) -> str:
    return MODE_MAP.get(mode_int, str(mode_int))


class BilibiliDanmakuAdapter:
    """Bilibili 弹幕采集器（XML API 版）"""

    def __init__(self):
        self.config = {}
        self.site_name = "Bilibili弹幕"
        self.mode = "debug"
        self.bvid = ""
        self.cid = None
        self._video = None

    def init(self, config_path: str) -> None:
        """初始化配置"""
        config_dir = Path(config_path)
        self.config = load_yaml(str(config_dir / "site_config.yaml"))
        self.site_name = self.config.get("name", "Bilibili弹幕")

        entry_url = self.config.get("entry_url", "")
        self.bvid = self._extract_bvid(entry_url)
        if not self.bvid:
            raise ValueError(f"无法从入口URL中提取BVID: {entry_url}")

        self._video = video.Video(bvid=self.bvid)

    def _extract_bvid(self, url: str) -> str:
        """从URL中提取BVID"""
        match = re.search(r'(BV[a-zA-Z0-9]+)', url)
        return match.group(1) if match else ""

    def fetch(self) -> list[dict]:
        """通过 XML API 获取全部弹幕"""
        if self._video is None:
            raise RuntimeError("请先调用 init()")

        # 获取视频信息得到 CID
        try:
            info = sync(self._video.get_info())
            self.cid = info.get('cid')
            video_title = info.get('title', '')
            print(f"  视频标题: {video_title}")
            print(f"  CID: {self.cid}")
            total_danmaku = info.get('stat', {}).get('danmaku', 0)
            print(f"  弹幕总数: {total_danmaku}")
        except Exception as e:
            print(f"  ⚠ 获取视频信息失败: {e}")
            raise

        # 通过 XML API 获取全部弹幕
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com/",
        }
        url = f"https://api.bilibili.com/x/v1/dm/list.so?oid={self.cid}"
        resp = requests.get(url, headers=headers, timeout=15)
        resp.encoding = 'utf-8'

        if resp.status_code != 200:
            print(f"  ⚠ XML API 请求失败: {resp.status_code}")
            return []

        root = ET.fromstring(resp.content)
        dm_elements = root.findall('.//d')

        if not dm_elements:
            print("  ⚠ 未找到弹幕元素")
            return []

        results = []
        for dm in dm_elements:
            p_attr = dm.get('p', '')
            parts = p_attr.split(',')
            if len(parts) < 5:
                continue

            dm_time = float(parts[0])
            dm_type = int(parts[1])
            font_size = parts[2]
            color = parts[3]
            send_ts = int(parts[4])
            send_time = datetime.fromtimestamp(send_ts).strftime("%Y-%m-%d %H:%M:%S")
            text = dm.text or ""

            results.append({
                "发送时间": send_time,
                "弹幕内容": text,
                "弹幕时间(秒)": f"{dm_time:.3f}",
                "颜色": f"#{color}" if color != "16777215" else "#ffffff",
                "字体大小": str(font_size),
                "弹幕类型": parse_mode(dm_type),
            })

        return results

    async def save(self, data: list[dict]) -> None:
        """保存数据"""
        filepath = await save_data(data, self.config, self.site_name)
        # .excel → .xlsx 重命名
        if str(filepath).endswith(".excel"):
            xlsx_path = filepath.with_suffix(".xlsx")
            if filepath.exists():
                import shutil
                shutil.move(str(filepath), str(xlsx_path))
                print(f"  重命名导出文件: {xlsx_path}")

    def run(self) -> list[dict]:
        """运行入口"""
        print(f"  BVID: {self.bvid}")
        print(f"  模式: {self.mode}")

        data = self.fetch()

        if self.mode == "debug":
            if data:
                print(f"\n{'=' * 60}")
                print(f"  采集到 {len(data)} 条弹幕（预览前2条）")
                print(f"{'=' * 60}")
                for i, row in enumerate(data[:2], 1):
                    print(f"\n  --- 弹幕 {i} ---")
                    for key, val in row.items():
                        print(f"    {key}: {val}")
                print(f"\n{'=' * 60}")
                print(f"  共 {len(data)} 条弹幕，预览 {min(2, len(data))} 条")
                print(f"  提示: 使用 --mode full 全量采集保存")
                print(f"{'=' * 60}")
            else:
                print("  未能采集到弹幕数据。")
        else:
            if data:
                asyncio.run(self.save(data))
                print(f"  完成！采集 {len(data)} 条弹幕")
            else:
                print("  未能采集到弹幕数据。")

        return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bilibili弹幕采集器（XML API 版）",
    )
    parser.add_argument(
        "--mode",
        choices=["debug", "full"],
        default="debug",
        help="debug=预览2条数据, full=全量采集并保存Excel",
    )
    args = parser.parse_args()

    config_dir = Path(__file__).resolve().parent

    adapter = BilibiliDanmakuAdapter()
    adapter.mode = args.mode
    adapter.init(str(config_dir))
    adapter.run()


if __name__ == "__main__":
    main()
