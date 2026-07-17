# -*- coding: utf-8 -*-
"""抖音搜索适配器 - 纯API方案（Playwright获取会话 + fetch API提取）"""
import asyncio, json, os, sys, time
from pathlib import Path
from urllib.parse import quote

_lib = "/tmp"
if os.path.isdir(_lib):
    _c = os.environ.get("LD_LIBRARY_PATH", "")
    if _lib not in _c: os.environ["LD_LIBRARY_PATH"] = _lib + (":" + _c if _c else "")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from core.storage import save_data

DEFAULT_KEYWORD = "率土之滨"
MAX_DEBUG = 2
MAX_PAGES = 5          # 相当于滚动5次，每次20条，共100条
CAPTCHA_KW = ["验证码", "captcha", "安全验证", "人机验证", "滑动验证"]
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-linux64/chrome-headless-shell")
COOKIE_FILE = Path(__file__).resolve().parent.parent.parent / "config" / "cookies.txt"

STEALTH = r"""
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

API_FETCH_JS = r"""
async (args) => {
    const keyword = args.keyword;
    const offset = args.offset;
    const kw = encodeURIComponent(keyword);
    const apiUrl = "/aweme/v1/web/search/item/?device_platform=webapp&aid=6383&channel=channel_pc_web"
        + "&search_channel=aweme_video_search&keyword=" + kw
        + "&search_source=normal_search&offset=" + offset + "&count=20&sort_type=0";
    try {
        const resp = await fetch(apiUrl, {credentials:"include", headers:{"Accept":"application/json"}});
        const data = await resp.json();
        if (data.status_code !== 0) return {error: data.status_msg || "code="+data.status_code, items:[]};
        const items = data.data || data.aweme_list || [];
        return {items: items.map(item => {
            const info = item.aweme_info || item.aweme || item;
            const desc = info.desc || "";
            const tags = (info.text_extra||[]).filter(t=>t&&t.hashtag_name).map(t=>"#"+t.hashtag_name).join("|");
            const stat = info.statistics || {};
            const aid = info.aweme_id || "";
            const author = (info.author||{}).nickname||"";
            const ct = (info.image_post_info||info.images)?"图文":"普通视频";
            return {title:desc, tags, content_type:ct,
                likes:String(stat.digg_count||""),
                favorites:String(stat.collect_count||""),
                comments:String(stat.comment_count||""),
                video_url:aid?"https://www.douyin.com/video/"+aid:"",
                author:author};
        }), has_more: items.length >= 20};
    } catch(e) { return {error:e.message, items:[]}; }
}
"""

class DouyinAdapter:
    def __init__(self, mode="debug", keyword=DEFAULT_KEYWORD):
        self.mode, self.keyword = mode, keyword
        self.site_name = "抖音搜索"
        self.config = {"name": "抖音搜索", "output": {"format": "excel"}}

    @staticmethod
    def _parse_count(t):
        if not t: return ""
        t = t.strip().replace(",","").replace(" ","")
        m = 1
        if t[-1] in "wW" or t.endswith("万"): m,t = 10000, t[:-1] if t[-1] in "wW" else t[:-1]
        elif t[-1] in "亿bB" or t.endswith("亿"): m,t = 100000000, t[:-1]
        try: return str(int(float(t)*m))
        except: return ""

    def _clean(self, results, existing_urls=None):
        """去重、标准化。existing_urls: 已有video_url集合（跨批次去重）"""
        cleaned, seen = [], set()
        if existing_urls:
            seen.update(existing_urls)
        for item in results:
            t = (item.get("title") or "").strip()
            if not t: continue
            key = item.get("video_url","") or t
            if key in seen: continue
            seen.add(key)
            item["likes"] = self._parse_count(item.get("likes",""))
            item["comments"] = self._parse_count(item.get("comments",""))
            item["favorites"] = self._parse_count(item.get("favorites",""))
            cleaned.append(item)
        return cleaned[:MAX_DEBUG] if self.mode=="debug" else cleaned

    async def fetch(self):
        """纯API方案：Playwright登录 → 循环翻页API → 去重输出"""
        from playwright.async_api import async_playwright
        all_results = []
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True, executable_path=CHROME,
                args=["--disable-blink-features=AutomationControlled","--no-sandbox","--disable-setuid-sandbox","--disable-dev-shm-usage"])
            ctx = await browser.new_context(viewport={"width":1920,"height":1080}, locale="zh-CN", timezone_id="Asia/Shanghai",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36")
            if COOKIE_FILE.exists():
                try:
                    raw = COOKIE_FILE.read_text(encoding="utf-8").strip()
                    if raw.startswith("["):
                        await ctx.add_cookies(json.loads(raw))
                        print(f"  [OK] 注入Cookie: JSON格式")
                    else:
                        for part in raw.split(";"):
                            part = part.strip()
                            if "=" in part:
                                k,v = part.split("=",1)
                                await ctx.add_cookies([{"name":k.strip(),"value":v.strip(),"domain":".douyin.com","path":"/"}])
                        print(f"  [OK] 注入Cookie: key=value格式")
                except Exception as e:
                    print(f"  [!] Cookie注入失败: {e}")

            page = await ctx.new_page()
            await page.add_init_script(STEALTH)
            print("  [>>] 加载首页获取会话...")
            try:
                await page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(2000)
                print(f"  [OK] 首页: {await page.title()}")
            except Exception as e:
                print(f"  [!] 首页加载失败: {e}")
                await browser.close()
                return all_results

            # 循环翻页API
            pages = MAX_PAGES if self.mode=="full" else 1
            for page_idx in range(pages):
                offset = page_idx * 20
                print(f"  [>>] API查询 offset={offset} ({page_idx+1}/{pages})...")
                try:
                    result = await page.evaluate(API_FETCH_JS, {"keyword": self.keyword, "offset": str(offset)})
                    if "items" in result and result["items"]:
                        all_results.extend(result["items"])
                        print(f"  [OK] 返回 {len(result['items'])} 条，累计 {len(all_results)} 条")
                        if not result.get("has_more"):
                            print("  [>>] 无更多数据，停止翻页")
                            break
                    elif "error" in result:
                        print(f"  [!] API错误: {result['error']}")
                        break
                except Exception as e:
                    print(f"  [!] API异常: {e}")
                    break
                if page_idx < pages - 1:
                    await asyncio.sleep(1.5)

            await browser.close()
        return all_results

    async def save_custom(self, data: list) -> None:
        """自定义保存 - 输出 .xlsx 文件"""
        from datetime import datetime
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment

        date_str = datetime.now().strftime("%Y-%m-%d")
        out_dir = Path(__file__).resolve().parent.parent.parent / "C:" / "Users" / "13719" / "Desktop" / "data" / self.site_name / date_str
        out_dir.mkdir(parents=True, exist_ok=True)
        filepath = out_dir / "数据.xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "抖音搜索"

        # 标题行
        headers = ["视频标题", "标签", "内容类型", "点赞数", "收藏数", "评论数", "视频链接", "作者"]
        header_fill = PatternFill(start_color="FF4472C4", end_color="FF4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # 数据行
        field_map = ["title", "tags", "content_type", "likes", "favorites", "comments", "video_url", "author"]
        for r, item in enumerate(data, 2):
            for c, field in enumerate(field_map, 1):
                ws.cell(row=r, column=c, value=item.get(field, ""))

        # 列宽
        widths = [50, 40, 10, 10, 10, 10, 45, 20]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64+i)].width = w

        # 冻结首行
        ws.freeze_panes = "A2"

        wb.save(filepath)
        print(f"  ✔ 已保存 {len(data)} 条数据 → {filepath}")


async def run(mode="debug", keyword=DEFAULT_KEYWORD, existing_urls=None):
    a = DouyinAdapter(mode=mode, keyword=keyword)
    total_cap = MAX_PAGES * 20
    print(f"  [>>] {keyword} | {'debug(2条)' if mode=='debug' else f'全量(最多{total_cap}条)'}")
    data = a._clean(await a.fetch(), existing_urls=existing_urls)
    if data:
        if mode=="full":
            await a.save_custom(data)
            print(f"\n  [OK] 本批 {len(data)} 条 -> 桌面/data/抖音搜索/")
        else:
            print(f"\n  [OK] 预览 {len(data)} 条")
    else:
        print("\n  [!] 未采集到数据")
    return data


def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["debug","full"], default="debug")
    p.add_argument("--keyword", default=DEFAULT_KEYWORD)
    args = p.parse_args()
    async def _m():
        data = await run(mode=args.mode, keyword=args.keyword)
        if args.mode=="debug" and data:
            sep = "="*60
            print(f"\n{sep}\n  采集预览 ({len(data)}条)\n{sep}")
            for i, row in enumerate(data, 1):
                print(f"\n  --- 第{i}条 ---")
                for k,v in row.items(): print(f"    {k}: {v}")
            print(f"\n{sep}\n  提示: --mode full 全量\n{sep}")
    asyncio.run(_m())

if __name__ == "__main__": main()
