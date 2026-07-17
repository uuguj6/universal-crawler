# -*- coding: utf-8 -*-
"""
小红书搜索适配器 - Playwright方案（需Cookie登录）

工作原理：
1. 从 config/cookies.json 或 sites/xiaohongshu/cookies.json 加载Cookie
2. 使用Playwright打开搜索页面，通过Cookie保持登录状态
3. 通过 page.evaluate() 在浏览器上下文中调用搜索API
4. 提取笔记列表：标题、作者、点赞、收藏、发布时间、正文等字段
5. 支持 debug（2条）和 full（全部）两种模式

使用前准备：
  1. 在Chrome浏览器中登录 xiaohongshu.com
  2. 打开开发者工具 → Application → Cookies → 全选 → Export as JSON
  3. 保存到 config/cookies.json 或 sites/xiaohongshu/cookies.json

运行：
  python sites/xiaohongshu/main.py --mode debug         # 预览2条
  python sites/xiaohongshu/main.py --mode full           # 全量导出
  python sites/xiaohongshu/main.py --mode debug --keyword 旅行  # 指定搜索词
"""

import asyncio, json, os, re, sys, time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from core.storage import save_data

# ── 常量 ──────────────────────────────────────────────────────────────

DEFAULT_KEYWORD = "美食"
MAX_DEBUG = 2
MAX_PAGES = 5            # 每页20条，共100条
MAX_PAGES_DEBUG = 1      # debug模式只爬1页

# Chromium路径（由playwright install安装）
CHROME = "/tmp/pw-browsers/chromium-1228/chrome-linux64/chrome"

# Cookie文件搜索路径
COOKIE_PATHS = [
    Path(__file__).resolve().parent / "cookies.json",          # sites/xiaohongshu/cookies.json
    Path(__file__).resolve().parent.parent.parent / "config" / "cookies.json",  # config/cookies.json
]

# 小红书搜索API
SEARCH_API_URL = "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes"

# 防检测脚本
STEALTH_JS = r"""
Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
window.chrome={runtime:{}};
Object.defineProperty(navigator,'languages',{get:()=>['zh-CN','zh']});
Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});
Object.defineProperty(navigator,'platform',{get:()=>'Win32'});
const oq=navigator.permissions?.query?.bind(navigator.permissions);
if(oq)navigator.permissions.query=(p)=>(
    ['notifications','geolocation'].includes(p.name)
    ?Promise.resolve({state:'denied',onchange:null}):oq(p));
"""

# 通过 page.evaluate 调用小红书搜索API（自动携带Cookie和签名）
SEARCH_FETCH_JS = r"""
async (args) => {
    const keyword = args.keyword;
    const page = args.page || 1;
    const pageSize = args.page_size || 20;
    const sort = args.sort || "general";
    const noteType = args.note_type || 0;

    const url = "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes";
    const body = JSON.stringify({
        keyword: keyword,
        page: page,
        page_size: pageSize,
        sort: sort,
        note_type: noteType
    });

    try {
        // 使用fetch API，浏览器会自动携带Cookie和计算x-s/x-t签名
        const resp = await fetch(url, {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json;charset=UTF-8",
                "Origin": "https://www.xiaohongshu.com",
                "Referer": "https://www.xiaohongshu.com/"
            },
            body: body
        });
        const data = await resp.json();
        if (data.code === 0 && data.success && data.data) {
            const items = data.data.items || data.data.notes || [];
            const hasMore = data.data.has_more || (items.length >= pageSize);
            return {
                success: true,
                items: items.map(item => {
                    const note = item.note_card || item;
                    const author = item.user || {};
                    const interact = note.interact_info || {};
                    const id = note.note_id || note.id || "";

                    // 处理图片列表
                    const imageList = note.image_list || [];
                    const images = imageList.map(img =>
                        (img.url_default || img.url || img.info_list?.[0]?.url || "")
                            .replace(/http:/, "https:")
                    ).filter(Boolean);

                    // 标签
                    const tagList = note.tag_list || [];
                    const tags = tagList.map(t => t.name || t.tag_name || "").filter(Boolean);

                    return {
                        id: id,
                        title: note.display_title || note.title || "",
                        desc: note.desc || "",
                        author: author.nickname || note.user_name || note.author || "",
                        author_id: author.user_id || "",
                        avatar: author.avatar || "",
                        likes: String(interact.liked_count || interact.like_count || ""),
                        collects: String(interact.collected_count || interact.collect_count || ""),
                        comments: String(interact.comment_count || ""),
                        time: note.time || note.create_time || "",
                        images: images,
                        tags: tags,
                        type: note.type || note.note_type || "",
                        url: id ? "https://www.xiaohongshu.com/explore/" + id : "",
                    };
                }),
                has_more: hasMore,
                total: data.data.total || 0,
            };
        } else {
            return { success: false, error: data.msg || data.message || "API错误", code: data.code };
        }
    } catch(e) {
        return { success: false, error: e.message || "请求异常" };
    }
}
"""


def load_cookies():
    """从可能的路径加载Cookie"""
    for path in COOKIE_PATHS:
        if path.exists():
            try:
                raw = path.read_text(encoding="utf-8").strip()
                if raw.startswith("["):
                    cookies = json.loads(raw)
                    return cookies, path
                else:
                    # 尝试解析 key=value 格式
                    cookies_list = []
                    for part in raw.split(";"):
                        part = part.strip()
                        if "=" in part:
                            k, v = part.split("=", 1)
                            cookies_list.append({
                                "name": k.strip(),
                                "value": v.strip(),
                                "domain": ".xiaohongshu.com",
                                "path": "/"
                            })
                    return cookies_list, path
            except Exception as e:
                print(f"  [!] Cookie文件解析失败 ({path}): {e}")
    return None, None


def format_number(n_str):
    """格式化数字：处理'1.2万'、'3.5k'等格式"""
    if not n_str:
        return "0"
    n_str = str(n_str).strip().replace(",", "").replace(" ", "")
    if not n_str:
        return "0"
    if n_str.endswith("万") or n_str.endswith("w"):
        try:
            num = float(n_str[:-1])
            return str(int(num * 10000))
        except:
            return n_str
    if n_str.endswith("亿") or n_str.endswith("b"):
        try:
            num = float(n_str[:-1])
            return str(int(num * 100000000))
        except:
            return n_str
    if n_str[-1].lower() == "k":
        try:
            num = float(n_str[:-1])
            return str(int(num * 1000))
        except:
            return n_str
    return n_str


def format_timestamp(ts):
    """统一时间格式：时间戳或ISO字符串 -> YYYY-MM-DD HH:MM"""
    if not ts:
        return ""
    # 已经是标准格式
    if isinstance(ts, str) and re.match(r"\d{4}-\d{2}-\d{2}", ts):
        return ts[:10]
    # 时间戳（毫秒）
    try:
        ts_int = int(ts)
        if ts_int > 1e11:  # 毫秒级
            ts_int = ts_int // 1000
        return datetime.fromtimestamp(ts_int).strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return str(ts)[:19]


def clean_data(items):
    """清洗和去重"""
    seen = set()
    cleaned = []
    for item in items:
        note_id = item.get("id", "")
        title = (item.get("title") or "").strip()
        if not title and not note_id:
            continue
        key = note_id or title
        if key in seen:
            continue
        seen.add(key)

        # 格式化字段
        item["likes"] = format_number(item.get("likes", ""))
        item["collects"] = format_number(item.get("collects", ""))
        item["comments"] = format_number(item.get("comments", ""))
        item["time"] = format_timestamp(item.get("time", ""))
        item["images"] = (item.get("images") or [])
        item["tags"] = (item.get("tags") or [])

        cleaned.append(item)

    return cleaned


class XiaohongshuAdapter:
    """小红书搜索爬虫适配器"""

    def __init__(self, mode="debug", keyword=DEFAULT_KEYWORD):
        self.mode = mode
        self.keyword = keyword
        self.site_name = "小红书搜索"
        self.config = {"name": "小红书搜索", "output": {"format": "excel"}}
        self.cookies = None

    async def run(self):
        """执行采集流程"""
        # 加载Cookie
        self.cookies, cookie_path = load_cookies()
        if self.cookies:
            print(f"  [OK] 加载Cookie: {cookie_path}")
        else:
            print("  [!] 未找到Cookie文件！")
            print("  [!] 小红书需要登录后才能查看搜索结果。")
            print("  [!] 请按以下步骤操作：")
            print("      1. 在Chrome中登录 www.xiaohongshu.com")
            print("      2. F12 → Application → Cookies → 全选 → 导出为JSON")
            print("      3. 保存到 config/cookies.json")
            print()
            return []

        # 开始采集
        page_cap = MAX_PAGES_DEBUG if self.mode == "debug" else MAX_PAGES
        total_limit = MAX_DEBUG if self.mode == "debug" else page_cap * 20
        print(f"  [>>] 搜索关键词: {self.keyword}")
        print(f"  [>>] 模式: {'debug(2条)' if self.mode == 'debug' else f'全量(最多{total_limit}条)'}")

        all_items = await self._fetch_all(page_cap)
        cleaned = clean_data(all_items)

        if self.mode == "debug":
            cleaned = cleaned[:MAX_DEBUG]

        if cleaned:
            print(f"\n  [OK] 采集完成: {len(cleaned)} 条数据")
            if self.mode == "full":
                await self._save(cleaned)
        else:
            print("\n  [!] 未采集到数据")

        return cleaned

    async def _fetch_all(self, max_pages):
        """使用Playwright循环翻页采集"""
        from playwright.async_api import async_playwright

        all_items = []

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=True,
                executable_path=CHROME,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ]
            )

            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
                timezone_id="Asia/Shanghai",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/120.0.0.0 Safari/537.36"
            )

            # 注入Cookie
            await context.add_cookies(self.cookies)

            page = await context.new_page()
            await page.add_init_script(STEALTH_JS)

            # 先访问首页建立会话
            print("  [>>] 建立会话...")
            try:
                await page.goto("https://www.xiaohongshu.com/",
                                wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(3000)
                print(f"  [OK] 首页加载完成")
            except Exception as e:
                print(f"  [!] 首页加载异常: {e}")

            # 检查登录状态
            is_logged_in = await page.evaluate(
                "document.cookie.includes('web_session') || "
                "document.cookie.includes('session')"
            )
            print(f"  [OK] 登录状态: {'已登录' if is_logged_in else 'Cookie注入但可能未登录'}")

            # 循环翻页调用API
            for page_idx in range(1, max_pages + 1):
                if self.mode == "debug" and len(all_items) >= MAX_DEBUG:
                    print("  [debug] 达到预览上限，停止")
                    break

                print(f"  [>>] 第 {page_idx}/{max_pages} 页...")
                try:
                    result = await page.evaluate(SEARCH_FETCH_JS, {
                        "keyword": self.keyword,
                        "page": page_idx,
                        "page_size": 20,
                        "sort": "general",
                        "note_type": 0,
                    })

                    if result.get("success") and result.get("items"):
                        items = result["items"]
                        all_items.extend(items)
                        print(f"  [OK] 第{page_idx}页: {len(items)}条，累计{len(all_items)}条")

                        if not result.get("has_more"):
                            print("  [>>] 无更多数据")
                            break
                    else:
                        error = result.get("error", "未知错误")
                        code = result.get("code", "")
                        print(f"  [!] API错误: {error} (code={code})")

                        if code in [-101, -100, 401]:
                            print("  [!] 需要有效的登录Cookie")
                            break
                        if "captcha" in str(error).lower() or "验证" in str(error):
                            print("  [!] 触发验证码，暂停后重试...")
                            await page.wait_for_timeout(5000)
                            continue
                        break

                except Exception as e:
                    print(f"  [!] 请求异常: {e}")
                    break

                if page_idx < max_pages:
                    delay = 2 + (page_idx * 0.5)
                    await asyncio.sleep(min(delay, 4))

            await browser.close()

        return all_items

    async def _save(self, data: list) -> None:
        """保存为Excel"""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        date_str = datetime.now().strftime("%Y-%m-%d")
        out_dir = Path(
            "C:/Users/13719/Desktop/data"
        ) / self.site_name / date_str
        out_dir.mkdir(parents=True, exist_ok=True)
        filepath = out_dir / "小红书搜索.xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "小红书搜索"

        # 表头
        headers = [
            "笔记ID", "标题", "正文摘要", "作者", "作者ID",
            "点赞", "收藏", "评论", "发布时间",
            "笔记类型", "标签", "笔记链接", "图片数量", "图片链接"
        ]

        header_fill = PatternFill(start_color="FFFF4444", end_color="FFFF4444", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11, name="微软雅黑")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin", color="FFCCCCCC"),
            right=Side(style="thin", color="FFCCCCCC"),
            top=Side(style="thin", color="FFCCCCCC"),
            bottom=Side(style="thin", color="FFCCCCCC"),
        )

        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_align
            cell.border = thin_border

        # 数据
        field_map = [
            "id", "title", "desc", "author", "author_id",
            "likes", "collects", "comments", "time",
            "type", "tags", "url", "images",
        ]

        data_font = Font(size=10, name="微软雅黑")
        data_align = Alignment(vertical="center", wrap_text=True)

        for r, item in enumerate(data, 2):
            row_data = []
            for field in field_map:
                val = item.get(field, "")
                if field == "tags":
                    val = ", ".join(item.get("tags", [])) if isinstance(item.get("tags"), list) else ""
                elif field == "images":
                    val = len(item.get("images", []))
                    row_data.append(val)
                    val = "\n".join(item.get("images", [])) if item.get("images") else ""
                elif field == "url":
                    val = item.get("id", "")
                    if val:
                        val = f"https://www.xiaohongshu.com/explore/{val}"
                row_data.append(val)

            for c, val in enumerate(row_data, 1):
                cell = ws.cell(row=r, column=c, value=val)
                cell.font = data_font
                cell.alignment = data_align
                cell.border = thin_border

        # 图片链接列（额外增加一列显示完整图片URL）
        img_col = len(headers) + 1
        ws.cell(row=1, column=img_col, value="图片URL列表")
        ws.cell(row=1, column=img_col).fill = header_fill
        ws.cell(row=1, column=img_col).font = header_font
        ws.cell(row=1, column=img_col).alignment = header_align
        ws.cell(row=1, column=img_col).border = thin_border

        for r, item in enumerate(data, 2):
            imgs = item.get("images", [])
            val = "\n".join(imgs) if imgs else ""
            cell = ws.cell(row=r, column=img_col, value=val)
            cell.font = data_font
            cell.alignment = data_align
            cell.border = thin_border

        # 列宽
        widths = [30, 50, 50, 15, 15, 10, 10, 10, 20, 10, 30, 45, 10, 60]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i) if i <= 26 else chr(64 + (i - 1) // 26) + chr(65 + (i - 1) % 26)].width = w

        # 冻结首行
        ws.freeze_panes = "A2"
        # 自动筛选
        ws.auto_filter.ref = f"A1:{chr(64 + img_col)}{len(data) + 1}"

        wb.save(filepath)
        print(f"  ✔ 已保存 {len(data)} 条数据 → {filepath}")


async def run(mode="debug", keyword=DEFAULT_KEYWORD):
    """运行入口"""
    adapter = XiaohongshuAdapter(mode=mode, keyword=keyword)
    data = await adapter.run()
    return data


def main():
    import argparse
    parser = argparse.ArgumentParser(description="小红书搜索爬虫")
    parser.add_argument("--mode", choices=["debug", "full"], default="debug",
                        help="debug=预览2条, full=全量导出")
    parser.add_argument("--keyword", default=DEFAULT_KEYWORD,
                        help="搜索关键词（默认: 美食）")
    args = parser.parse_args()

    async def _m():
        data = await run(mode=args.mode, keyword=args.keyword)

        if args.mode == "debug" and data:
            sep = "=" * 60
            print(f"\n{sep}")
            print(f"  采集预览 ({len(data)}条)")
            print(sep)
            for i, row in enumerate(data, 1):
                print(f"\n  --- 第{i}条 ---")
                for k, v in row.items():
                    if k == "images":
                        print(f"    {k}: {len(v)}张图片")
                        if v:
                            for idx, img in enumerate(v[:3], 1):
                                print(f"      图片{idx}: {img[:80]}...")
                    elif k == "tags":
                        print(f"    {k}: {', '.join(v) if v else ''}")
                    else:
                        print(f"    {k}: {v}")
            print(f"\n{sep}")
            print(f"  提示: --mode full 全量导出Excel")
            print(sep)
        elif not data:
            print("\n  [!] 未采集到数据。")
            print("  请确保：1) 配置了正确的Cookie  2) 关键词有搜索结果")

    asyncio.run(_m())


if __name__ == "__main__":
    main()
