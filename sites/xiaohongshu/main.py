# -*- coding: utf-8 -*-
"""
小红书搜索爬虫 - 命令行入口

用法:
  python sites/xiaohongshu/main.py --mode debug               # 预览2条
  python sites/xiaohongshu/main.py --mode full                 # 全量导出到Excel
  python sites/xiaohongshu/main.py --mode debug --keyword 旅行  # 指定关键词
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sites.xiaohongshu.adapter import main

if __name__ == "__main__":
    main()
