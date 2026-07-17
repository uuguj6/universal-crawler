"""
DOM Structure Analyzer

使用 Playwright 打开目标网页，递归遍历 DOM 树并打印为树状结构图，
方便用户快速了解页面结构，从而配置 fields.yaml 中的选择器。

Usage:
    python scripts/analyzer.py --url https://example.com
    python scripts/analyzer.py --url https://example.com --timeout 60
"""

import argparse
import json
import os
import sys
from pathlib import Path

# 将项目根目录加入 sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# ── JavaScript 注入脚本 ──────────────────────────────────────────────

EXTRACTOR_JS: str = """
(() => {
    const IGNORED_TAGS = new Set([
        'script', 'style', 'noscript', 'iframe', 'svg',
        'path', 'meta', 'link', 'br', 'hr', 'wbr'
    ]);

    /** 获取元素的直接文本（非递归，仅文本子节点） */
    function getDirectText(el) {
        let text = '';
        for (const node of el.childNodes) {
            if (node.nodeType === Node.TEXT_NODE) {
                text += node.textContent;
            }
        }
        return text.replace(/\\s+/g, ' ').trim();
    }

    /** 递归遍历 DOM 子树 */
    function walk(node, depth) {
        if (depth > 24) return null;

        const items = [];
        for (const child of node.children) {
            const tag = child.tagName.toLowerCase();
            if (IGNORED_TAGS.has(tag)) continue;

            const info = {
                tag: tag,
                id: child.id || '',
                classes: Array.from(child.classList).slice(0, 3),
                dataAttrs: {},
                text: getDirectText(child).slice(0, 50),
                children: [],
            };

            // 收集 data-* 属性
            for (const attr of child.attributes) {
                if (attr.name.startsWith('data-')) {
                    info.dataAttrs[attr.name] = attr.value;
                }
            }

            const sub = walk(child, depth + 1);
            if (sub) info.children = sub;

            items.push(info);
        }
        return items;
    }

    return JSON.stringify(walk(document.documentElement, 0));
})();
"""


# ── 树状打印 ─────────────────────────────────────────────────────────

def print_tree(nodes: list[dict], prefix: str = "") -> None:
    """递归打印 DOM 树

    Args:
        nodes: 节点列表（由 ``analyze()`` 返回）
        prefix: 行前缀（递归内部使用）
    """
    for i, node in enumerate(nodes):
        is_last = i == len(nodes) - 1
        connector = "└── " if is_last else "├── "

        # 标签 + id + class
        label = node["tag"]
        if node["id"]:
            label += f"#{node['id']}"
        if node["classes"]:
            label += "." + ".".join(node["classes"])

        # 注解（data-* 属性 + 文本）
        annotations: list[str] = []

        for k, v in node["dataAttrs"].items():
            val = v if len(v) <= 20 else v[:17] + "..."
            annotations.append(f"{k}={val}")

        # 仅在无子元素或只有文字时显示文本
        if not node["children"] and node["text"]:
            annotations.append(f'文本: "{node["text"]}"')
        # 容器型元素也可显示少量文本帮助识别
        elif node["text"] and len(annotations) < 2:
            annotations.append(f'文本: "{node["text"]}"')

        line = prefix + connector + label
        if annotations:
            line += "  (" + ";  ".join(annotations) + ")"

        print(line)

        if node["children"]:
            child_prefix = prefix + ("    " if is_last else "│   ")
            print_tree(node["children"], child_prefix)


# ── 分析入口 ─────────────────────────────────────────────────────────

async def analyze(url: str, timeout: int = 30) -> list[dict]:
    """使用 Playwright 打开页面并提取 DOM 树

    Args:
        url:     目标页面地址
        timeout: 页面加载超时秒数

    Returns:
        树状节点列表

    Raises:
        RuntimeError: 页面加载失败或 DOM 提取异常
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        raise ImportError(
            "Playwright 未安装。执行:\n"
            "  pip install playwright\n"
            "  playwright install chromium"
        )

    # 代理自动检测（环境变量 + config）
    proxy: str | None = (
        os.environ.get("HTTPS_PROXY")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("https_proxy")
        or os.environ.get("http_proxy")
    )

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            proxy={"server": proxy} if proxy else None,
        )
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
        except Exception as exc:
            await browser.close()
            raise RuntimeError(f"页面加载失败: {url}\n  {exc}")

        # 额外等待，确保动态内容渲染完毕
        await page.wait_for_timeout(2000)

        # 执行 DOM 提取
        try:
            raw = await page.evaluate(EXTRACTOR_JS)
        except Exception as exc:
            await browser.close()
            raise RuntimeError(f"DOM 提取失败: {exc}")

        await browser.close()

    tree: list[dict] = json.loads(raw)
    return tree


# ── CLI ──────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="DOM Structure Analyzer — 打印页面 DOM 树结构",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  python scripts/analyzer.py --url https://example.com\n"
            "  python scripts/analyzer.py --url https://taobao.com --timeout 60\n"
        ),
    )
    parser.add_argument(
        "--url",
        required=True,
        help="目标页面地址 (必填)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="页面加载超时秒数 (默认 30)",
    )
    args = parser.parse_args()

    import asyncio

    print(f"\n  ▶ 正在打开: {args.url}")
    print(f"  ▶ 超时设置: {args.timeout}s\n")

    try:
        tree = asyncio.run(analyze(args.url, args.timeout))
    except (ImportError, RuntimeError) as exc:
        print(f"  ✗ 错误: {exc}", file=sys.stderr)
        sys.exit(1)

    if not tree:
        print("  ⚠ 页面无有效内容节点")
        sys.exit(0)

    print("📄 页面 DOM 结构树：\n")
    print_tree(tree)
    print()


if __name__ == "__main__":
    main()
