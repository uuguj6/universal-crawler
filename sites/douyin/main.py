#!/usr/bin/env python3
"""抖音搜索入口"""
import argparse, asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

def main():
    from sites.douyin.adapter import run, DEFAULT_KEYWORD
    p = argparse.ArgumentParser(description="抖音搜索采集")
    p.add_argument("--mode", choices=["debug","full"], default="debug")
    p.add_argument("--keyword", default=DEFAULT_KEYWORD)
    args = p.parse_args()
    asyncio.run(run(mode=args.mode, keyword=args.keyword))

if __name__ == "__main__":
    main()
