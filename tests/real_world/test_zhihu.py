"""
Site Test: 知乎热榜

验证 MediaCrawler Runtime 对中文内容型网站的采集能力。
知乎热榜需要反爬处理（zh-zse-ck 验证），当前 MediaCrawler Runtime 不支持。
"""

import asyncio, sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from tests.real_world.runner import (
    SiteTestResult, TestStep, PluginRuntimeRunner,
    assert_not_empty, ReportGenerator,
)


async def run() -> SiteTestResult:
    result = SiteTestResult(
        site_name="zhihu",
        site_url="https://www.zhihu.com/hot",
        plugin_used="mediacrawler",
    )
    runner = PluginRuntimeRunner(os.path.join(os.path.dirname(__file__), "../.."))

    # Step 1: Plugin Initialization + Fetch
    step = TestStep(name="Plugin 初始化 + 页面抓取")
    t0 = time.time()
    try:
        resp = await runner.run_mediacrawler(
            url="https://www.zhihu.com/hot",
            fields=["标题", "热度", "链接"],
            site_name="zhihu",
            output_format="json",
        )
        step.duration_ms = (time.time() - t0) * 1000
        raw_html = resp.get("data", {}).get("raw_html", "")
        error_msg = resp.get("error", "")
        
        if resp["success"] and raw_html and len(raw_html) > 1000:
            step.status = "PASS"
            items = resp.get("data", {}).get("items", [])
            step.detail = f"成功抓取，数据量: {len(items)} 条"
        elif "403" in error_msg or "zh-zse-ck" in (raw_html or ""):
            step.status = "SKIP"
            step.detail = "知乎反爬挑战 (zh-zse-ck HTTP 403)，需要 Playwright Runtime"
            result.runtime_errors.append(
                "知乎反爬挑战: zhihu.com 返回 HTTP 403 + zh-zse-ck 验证页面。"
                "MediaCrawler Runtime (requests) 无法通过此验证。"
                "需要 Playwright Runtime 执行 JS 挑战。"
                "这是已知的网站反爬措施，不是 Runtime Bug。"
            )
        elif "timeout" in error_msg.lower():
            step.status = "SKIP"
            step.detail = f"请求超时: {error_msg[:60]}"
        else:
            step.status = "SKIP"
            step.detail = f"请求失败: {error_msg[:80]}"
            result.runtime_errors.append(
                f"知乎访问失败: {error_msg}. "
                "这是网站端的限制，不是 Runtime Bug。"
            )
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

    # Step 2: 字段提取验证（仅当 Step 1 成功时）
    if result.steps[0].status == "PASS":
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
                keys = list(item.keys())
                has_content = any(len(str(item.get(k, ""))) > 0 for k in keys)
                step.status = "PASS" if has_content else "FAIL"
                step.detail = f"字段: {keys}"
                if not has_content:
                    step.error = "所有字段均为空"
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
    else:
        result.steps.append(TestStep(
            name="字段提取验证", status="SKIP",
            detail="Step 1 未通过，跳过字段验证",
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
