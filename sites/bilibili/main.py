"""
Bilibili弹幕采集器命令行入口

支持 --mode 参数：
  debug: 仅抓取 2 条预览并打印到终端
  full:  全量抓取，写入 Excel 文件

Usage::

    python sites/bilibili/main.py --mode debug
    python sites/bilibili/main.py --mode full
"""

import argparse
import sys
from pathlib import Path

# 将项目根目录加入 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sites.bilibili.adapter import BilibiliDanmakuAdapter


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bilibili弹幕采集器 - 入口",
    )
    parser.add_argument(
        "--mode",
        choices=["debug", "full"],
        default="debug",
        help="debug=2条预览打印到终端, full=全量抓取写入文件",
    )
    args = parser.parse_args()

    config_dir = Path(__file__).resolve().parent

    adapter = BilibiliDanmakuAdapter()
    adapter.mode = args.mode
    adapter.init(str(config_dir))
    adapter.run()


if __name__ == "__main__":
    main()
