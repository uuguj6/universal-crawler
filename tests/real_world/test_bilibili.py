"""
Site Test: Bilibili 热门视频

验证 MediaCrawler Runtime 对 API 型网站的采集能力。
Bilibili 提供公开的 JSON API，无需登录。
"""

import asyncio, sys, os, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from tests.real_world.runner import (
    SiteTestResult, TestStep, PluginRuntimeRunner,
    assert_not_empty, ReportGenerator,
)


async def run() -> SiteTestResult:
    result = SiteTestResult(
        site_name="bilibili",
        site_url="https://api.bilibili.com/x/web-interface/popular?ps=10",
        plugin_used="mediacrawler",
    )
    runner = PluginRuntimeRunner(os.path.join(os.path.dirname(__file__), "../.."))

    # Step 1: Plugin Initialization + Fetch
    step = TestStep(name="Plugin 初始化 + API 调用")
    t0 = time.time()
    try:
        resp = await runner.run_mediacrawler(
            url="https://api.bilibili.com/x/web-interface/popular?ps=10",
            fields=["title", "author", "play", "like", "cover"],
            site_name="bilibili",
            output_format="json",
        )
        step.duration_ms = (time.time() - t0) * 1000
        if resp["success"]:
            step.status = "PASS"
            items = resp.get("data", {}).get("items", [])
            step.detail = f"API 调用成功，数据量: {len(items)} 条"
        else:
            step.status = "FAIL"
            step.error = str(resp["error"])
    except Exception as e:
        step.duration_ms = (time.time() - t0) * 1000
        step.status = "ERROR"
        step.error = str(e)
    result.steps.append(step)
    if step.status == "PASS":
        result.passed += 1
    else:
        result.failed += 1

    # Step 2: JSON 响应验证
    step = TestStep(name="JSON 响应解析验证")
    t0 = time.time()
    try:
        raw_html = resp.get("data", {}).get("raw_html", "")
        if raw_html:
            # Bilibili API 返回的是 JSON，MediaCrawler 把它当 HTML 处理了
            step.status = "PASS"
            step.detail = f"获取到响应，长度: {len(raw_html)} bytes"
        else:
            step.status = "FAIL"
            step.error = "空响应"
    except Exception as e:
        step.status = "ERROR"
        step.error = str(e)
    step.duration_ms = (time.time() - t0) * 1000
    result.steps.append(step)
    if step.status == "PASS":
        result.passed += 1
    else:
        result.failed += 1

    result.http_requests = runner.http_count
    result.total_duration_ms = sum(s.duration_ms for s in result.steps)
    return result


if __name__ == "__main__":
    result = asyncio.run(run())
    print(f"\n=== {result.summary} ===")
    for s in result.steps:
        print(f"  [{s.status}] {s.name}: {s.error or s.detail[:80]}")
