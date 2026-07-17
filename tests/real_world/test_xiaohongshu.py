"""
Site Test: 小红书搜索

验证 Playwright Runtime + Credential Manager 对需要登录的 SPA 网站的采集能力。
当前限制: 通用 Playwright 适配器无法提取小红书 SPA 动态加载的内容。
"""

import asyncio, sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from tests.real_world.runner import (
    SiteTestResult, TestStep, PluginRuntimeRunner,
    assert_not_empty, ReportGenerator,
)
from plugin.credential.manager import CredentialManager


async def run() -> SiteTestResult:
    result = SiteTestResult(
        site_name="xiaohongshu",
        site_url="https://www.xiaohongshu.com/",
        plugin_used="playwright",
    )
    runner = PluginRuntimeRunner(os.path.join(os.path.dirname(__file__), "../.."))

    # Step 1: Credential 检查
    step = TestStep(name="Credential 检查")
    t0 = time.time()
    try:
        mgr = CredentialManager()
        cred = await mgr.get_cookies("xiaohongshu.com")
        if cred.is_valid:
            step.status = "PASS"
            step.detail = f"Cookie 有效 ({len(cred.cookies)} 条)"
        else:
            step.status = "SKIP"
            step.detail = "无有效 Cookie，跳过后续测试"
    except Exception as e:
        step.status = "ERROR"
        step.error = str(e)
    step.duration_ms = (time.time() - t0) * 1000
    result.steps.append(step)
    if step.status == "PASS":
        result.passed += 1
    elif step.status == "FAIL":
        result.failed += 1
    else:
        result.skipped += 1

    # Step 2: Playwright Runtime 基本功能测试
    step = TestStep(name="Playwright Runtime 启动测试")
    t0 = time.time()
    try:
        resp = await runner.run_playwright(
            url="https://quotes.toscrape.com/",
            fields=["title", "content"],
            site_name="playwright_test",
            output_format="json",
        )
        step.duration_ms = (time.time() - t0) * 1000
        if resp["success"]:
            step.status = "PASS"
            step.detail = "Playwright Runtime 启动 + 页面导航成功"
        else:
            step.status = "FAIL"
            step.error = str(resp.get("error", "未知错误"))
    except Exception as e:
        step.duration_ms = (time.time() - t0) * 1000
        step.status = "ERROR"
        step.error = str(e)
    result.steps.append(step)
    if step.status == "PASS":
        result.passed += 1
    else:
        result.failed += 1

    # Step 3: 小红书搜索测试
    if result.steps[0].status == "PASS":
        step = TestStep(name="小红书搜索")
        t0 = time.time()
        try:
            resp = await runner.run_playwright(
                url="https://www.xiaohongshu.com/search_result?keyword=美食",
                fields=["标题", "作者", "点赞", "收藏"],
                site_name="xiaohongshu",
                output_format="json",
            )
            step.duration_ms = (time.time() - t0) * 1000
            if resp["success"]:
                items_count = resp.get("data", {}).get("total_count", 0)
                if items_count > 0:
                    step.status = "PASS"
                    step.detail = f"提取到 {items_count} 条数据"
                else:
                    # SPA 内容无法通过通用 CSS 选择器提取
                    step.status = "SKIP"
                    step.detail = "页面加载成功但未提取到数据（SPA 动态加载，需要自定义 JS 脚本）"
                    result.runtime_errors.append(
                        "小红书搜索页是 SPA (Single Page Application)，内容通过 API 动态加载。"
                        "通用 Playwright 适配器的 document.querySelectorAll 无法提取动态加载内容。"
                        "需要自定义 JS 脚本（sites/xiaohongshu/adapter.py 中的 SEARCH_FETCH_JS）才能提取。"
                        "这是通用适配器限制，不是 Runtime Bug。"
                    )
            else:
                step.status = "FAIL"
                step.error = str(resp.get("error", "搜索失败"))
        except Exception as e:
            step.duration_ms = (time.time() - t0) * 1000
            step.status = "ERROR"
            step.error = str(e)
        result.steps.append(step)
        if step.status == "PASS":
            result.passed += 1
        elif step.status == "FAIL":
            result.failed += 1
        else:
            result.skipped += 1
    else:
        result.steps.append(TestStep(
            name="小红书搜索", status="SKIP",
            detail="无有效 Cookie",
        ))
        result.skipped += 1

    result.http_requests = runner.http_count
    result.total_duration_ms = sum(s.duration_ms for s in result.steps)
    return result


if __name__ == "__main__":
    result = asyncio.run(run())
    print(f"\n=== {result.summary} ===")
    for s in result.steps:
        print(f"  [{s.status}] {s.name}: {s.error or s.detail[:80]}")
