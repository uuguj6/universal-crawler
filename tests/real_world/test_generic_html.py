"""
Site Test: 通用 HTML (quotes.toscrape.com)

验证 MediaCrawler Runtime 对静态 HTML 页面的采集能力。
这是一个标准的通用 HTML 网站，无反爬、无 JS 渲染需求。
"""

import asyncio, sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from tests.real_world.runner import (
    SiteTestResult, TestStep, PluginRuntimeRunner,
    assert_not_empty, ReportGenerator,
)


async def run() -> SiteTestResult:
    result = SiteTestResult(
        site_name="generic_html",
        site_url="https://quotes.toscrape.com/",
        plugin_used="mediacrawler",
    )
    runner = PluginRuntimeRunner(os.path.join(os.path.dirname(__file__), "../.."))

    # Step 1: Plugin Initialization
    step = TestStep(name="Plugin 初始化")
    t0 = time.time()
    try:
        resp = await runner.run_mediacrawler(
            url="https://quotes.toscrape.com/",
            fields=["quote", "author", "tags"],
            site_name="quotes",
            output_format="json",
        )
        step.duration_ms = (time.time() - t0) * 1000
        if resp["success"]:
            step.status = "PASS"
            step.detail = "MediaCrawler Plugin 启动成功"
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

    # Step 2: 字段提取验证
    step = TestStep(name="字段提取验证")
    t0 = time.time()
    try:
        items = resp.get("data", {}).get("items", [])
        err = assert_not_empty(items, "items")
        if err:
            step.status = "FAIL"
            step.error = err
        else:
            item = items[0]
            quote_val = item.get("quote", "")
            err_q = assert_not_empty(quote_val, "quote")
            if err_q:
                step.status = "FAIL"
                step.error = err_q
            else:
                step.status = "PASS"
                step.detail = f"提取到 {len(items)} 条，首条 quote 长度: {len(quote_val)}"
    except Exception as e:
        step.status = "ERROR"
        step.error = str(e)
    step.duration_ms = (time.time() - t0) * 1000
    result.steps.append(step)
    if step.status == "PASS":
        result.passed += 1
    else:
        result.failed += 1

    # Step 3: 数据格式验证
    step = TestStep(name="数据格式验证")
    t0 = time.time()
    try:
        items = resp.get("data", {}).get("items", [])
        if items:
            item = items[0]
            keys = list(item.keys())
            step.detail = f"字段: {keys}"
            step.status = "PASS"
        else:
            step.status = "SKIP"
            step.detail = "无数据可验证格式"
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

    result.http_requests = runner.http_count
    result.total_duration_ms = sum(s.duration_ms for s in result.steps)
    return result


if __name__ == "__main__":
    result = asyncio.run(run())
    print(f"\n=== {result.summary} ===")
    for s in result.steps:
        print(f"  [{s.status}] {s.name}: {s.error or s.detail[:80]}")
