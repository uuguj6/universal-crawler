"""
Site Test: 政府公开数据 (stats.gov.cn)

验证 MediaCrawler Runtime 对静态中文政府网站的采集能力。
注意: 国家统计局网站当前返回 502 (服务器端故障)，非 Runtime 问题。
"""

import asyncio, sys, os, time, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from tests.real_world.runner import (
    SiteTestResult, TestStep, PluginRuntimeRunner,
    assert_not_empty, ReportGenerator,
)


async def run() -> SiteTestResult:
    result = SiteTestResult(
        site_name="gov_data",
        site_url="http://www.stats.gov.cn/sj/zxfb/",
        plugin_used="mediacrawler",
    )
    runner = PluginRuntimeRunner(os.path.join(os.path.dirname(__file__), "../.."))

    # Step 0: 前置检查 — 测试网站是否可以正常访问
    step0 = TestStep(name="前置检查: 网站可达性")
    t0 = time.time()
    server_down = False
    try:
        # 使用 requests 做快速检查
        head_resp = requests.get(
            "http://www.stats.gov.cn/sj/zxfb/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=8,
        )
        step0.duration_ms = (time.time() - t0) * 1000
        if head_resp.status_code == 502:
            step0.status = "SKIP"
            step0.detail = "国家统计局网站 502 Bad Gateway (服务器端故障)"
            step0.error = ""
            server_down = True
            result.runtime_errors.append(
                "国家统计局 (stats.gov.cn) 返回 HTTP 502 Bad Gateway。"
                "这是网站服务器端故障，不是 Runtime Bug。"
                "测试跳过。"
            )
        elif head_resp.status_code == 200:
            step0.status = "PASS"
            step0.detail = f"网站可达，状态: {head_resp.status_code}"
        else:
            step0.status = "SKIP"
            step0.detail = f"网站返回 {head_resp.status_code}"
            server_down = True
    except requests.ConnectionError as e:
        step0.duration_ms = (time.time() - t0) * 1000
        step0.status = "SKIP"
        step0.detail = f"网站连接失败: {str(e)[:60]}"
        server_down = True
    except Exception as e:
        step0.duration_ms = (time.time() - t0) * 1000
        step0.status = "ERROR"
        step0.error = str(e)
    result.steps.append(step0)
    if step0.status == "PASS":
        result.passed += 1
    elif step0.status == "FAIL":
        result.failed += 1
    else:
        result.skipped += 1

    # 如果服务器不可用，跳过后续测试
    if server_down:
        result.steps.append(TestStep(
            name="页面抓取", status="SKIP",
            detail="服务器不可用，跳过",
        ))
        result.steps.append(TestStep(
            name="页面可访问性验证", status="SKIP",
            detail="服务器不可用，跳过",
        ))
        result.skipped += 2
        result.http_requests = 1
        result.total_duration_ms = sum(s.duration_ms for s in result.steps)
        return result

    # Step 1: Plugin 初始化 + 抓取
    step = TestStep(name="Plugin 初始化 + 页面抓取")
    t0 = time.time()
    try:
        resp = await runner.run_mediacrawler(
            url="http://www.stats.gov.cn/sj/zxfb/",
            fields=["标题", "日期", "链接"],
            site_name="gov_data",
            output_format="json",
        )
        step.duration_ms = (time.time() - t0) * 1000
        if resp["success"]:
            step.status = "PASS"
            items = resp.get("data", {}).get("items", [])
            step.detail = f"抓取成功，数据量: {len(items)} 条"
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

    # Step 2: 页面可访问性验证
    step = TestStep(name="页面可访问性验证")
    t0 = time.time()
    try:
        raw = resp.get("data", {}).get("raw_html", "")
        if raw and len(raw) > 100:
            has_chinese = any('一' <= c <= '鿿' for c in raw)
            step.status = "PASS"
            step.detail = f"页面大小: {len(raw)} bytes，含中文: {has_chinese}"
        else:
            step.status = "FAIL"
            step.error = "页面内容过短或为空"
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
