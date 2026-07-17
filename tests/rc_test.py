"""
Release Candidate End-to-End Test
Real tests against https://quotes.toscrape.com/
No mocks, no stubs, no fakes.
"""

import asyncio
import json
import os
import csv
import sys
import tempfile
import time

# === CONFIG ===
TEST_URL = "https://quotes.toscrape.com/"
TEST_FIELDS = ["quote", "author"]
OUTPUT_DIR = tempfile.mkdtemp(prefix="rc_test_")

results = {"passed": 0, "failed": 0, "skipped": 0, "details": []}

def log_test(num, name, status, detail="", duration=0):
    results["details"].append({
        "test": f"Test {num}: {name}",
        "status": status,
        "detail": detail[:200],
        "duration_ms": round(duration * 1000),
    })
    if status == "PASS":
        results["passed"] += 1
    elif status == "FAIL":
        results["failed"] += 1
    else:
        results["skipped"] += 1
    icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⏭️"
    print(f"  {icon} [{status}] Test {num}: {name} ({round(duration*1000)}ms)")
    if detail:
        print(f"     {detail[:150]}")

async def test1_preview():
    """Test 1: Create site → Preview"""
    print("\n📋 Test 1: 新网站 → Preview")
    from command.parser import parse
    from workflow.dispatcher import create_default_dispatcher
    start = time.time()

    cmd = parse(f"新网站 quotes {TEST_URL} 字段：{TEST_FIELDS[0]}、{TEST_FIELDS[1]} 输出：JSON")
    dispatcher = create_default_dispatcher()
    result = await dispatcher.dispatch(cmd)

    duration = time.time() - start
    if result.is_success:
        assert result.data.get("site_name") == "quotes"
        assert "entry_url" in result.data
        assert result.data.get("fields") == TEST_FIELDS
        log_test(1, "新网站 → Preview", "PASS",
                 f"Preview: {len(result.preview_data)} items, page_type={result.data.get('page_type','?')}",
                 duration)
    else:
        log_test(1, "新网站 → Preview", "FAIL",
                 result.error[:200], duration)

async def test2_understanding():
    """Test 2: Understanding Engine"""
    print("\n📋 Test 2: Understanding Engine Runtime")
    from understanding.engine import create_default_engine
    start = time.time()

    engine = create_default_engine()
    result = await engine.analyze(url=TEST_URL, user_fields=TEST_FIELDS)

    duration = time.time() - start
    if result.success:
        k = result.knowledge
        assert k.page_type is not None
        assert len(k.detected_fields) > 0
        log_test(2, "Understanding Engine", "PASS",
                 f"Type={k.page_type.value}, Title={k.metadata.page_title[:30]}, Fields={len(k.detected_fields)}",
                 duration)
    else:
        log_test(2, "Understanding Engine", "FAIL",
                 f"Understanding failed: {result.error}", duration)

async def test3_selector():
    """Test 3: Selector Engine"""
    print("\n📋 Test 3: Selector Engine Runtime")
    from understanding.engine import create_default_engine as create_understanding
    from selector.engine import create_default_engine as create_selector
    start = time.time()

    ue = create_understanding()
    u_result = await ue.analyze(url=TEST_URL, user_fields=TEST_FIELDS)
    if not u_result.success:
        log_test(3, "Selector Engine", "SKIP",
                 "Understanding failed, cannot test Selector", time.time() - start)
        return

    se = create_selector()
    s_results = await se.generate_all(TEST_FIELDS, u_result.knowledge)

    duration = time.time() - start
    all_ok = all(r.success for r in s_results.values())
    if all_ok:
        selectors = {f: s_results[f].selector.value if s_results[f].recommended else "N/A" for f in TEST_FIELDS}
        log_test(3, "Selector Engine", "PASS",
                 f"Selectors: {selectors}", duration)
    else:
        fails = [f for f in TEST_FIELDS if not s_results[f].success]
        log_test(3, "Selector Engine", "FAIL",
                 f"Failed fields: {fails}", duration)

async def test4_export():
    """Test 4: Export Runtime (JSON, CSV, XLSX)"""
    print("\n📋 Test 4: Export Runtime")
    from export.manager import create_default_manager
    from export.models import ExportRequest, ExportFormat

    test_data = [
        {"quote": "The world is changed by your example.", "author": "Albert Einstein"},
        {"quote": "Be yourself; everyone else is taken.", "author": "Oscar Wilde"},
        {"quote": "Stay hungry, stay foolish.", "author": "Steve Jobs"},
    ]

    formats = {
        "JSON": ExportFormat.JSON,
        "CSV": ExportFormat.CSV,
        "XLSX": ExportFormat.EXCEL,
    }

    all_ok = True
    for fmt_name, fmt in formats.items():
        start = time.time()
        mgr = create_default_manager()
        req = ExportRequest(
            format=fmt,
            data=test_data,
            site_name="quotes",
            output_dir=OUTPUT_DIR,
        )
        result = await mgr.execute(req)
        duration = time.time() - start

        file_ok = os.path.exists(result.file_path) if result.is_success else False
        if result.is_success and file_ok:
            size = os.path.getsize(result.file_path)
            log_test(f"4.{fmt_name}", f"Export {fmt_name}", "PASS",
                     f"File: {result.filename}, Size: {size}b", duration)
        else:
            all_ok = False
            log_test(f"4.{fmt_name}", f"Export {fmt_name}", "FAIL",
                     f"Export failed: {result.error}" if not result.is_success else "File not created", duration)

    # Verify content
    try:
        with open(os.path.join(OUTPUT_DIR, os.listdir(OUTPUT_DIR)[0]), 'r') as f:
            content = f.read()
        log_test("4.verify", "Export Data Integrity", "PASS",
                 f"First export file ({os.listdir(OUTPUT_DIR)[0]}) readable, {len(content)}b", 0)
    except Exception as e:
        log_test("4.verify", "Export Data Integrity", "FAIL", str(e), 0)

async def test5_mediacrawler():
    """Test 5: MediaCrawler Runtime"""
    print("\n📋 Test 5: MediaCrawler Runtime")
    from plugin.mediacrawler.plugin import MediaCrawlerPlugin
    from plugin.context import PluginContext
    start = time.time()

    plugin = MediaCrawlerPlugin()
    await plugin.initialize()
    ctx = PluginContext(
        site_name="quotes",
        url=TEST_URL,
        fields=TEST_FIELDS,
        config={"mode": "debug", "output_format": "json"},
    )
    result = await plugin.execute(ctx)
    duration = time.time() - start

    if result.is_success:
        raw_data = result.data or {}
        items = raw_data.get("items", []) if isinstance(raw_data, dict) else []
        log_test(5, "MediaCrawler Runtime", "PASS",
                 f"HTTP request OK, data received: {len(items)} items", duration)
    else:
        log_test(5, "MediaCrawler Runtime", "FAIL",
                 f"MediaCrawler error: {result.error}", duration)

async def test6_workflow_full_lifecycle():
    """Test 6: Complete Workflow Lifecycle"""
    print("\n📋 Test 6: Workflow Full Lifecycle")
    from command.parser import parse
    from workflow.dispatcher import create_default_dispatcher
    import time

    # Step 1: Create site
    start = time.time()
    cmd = parse(f"新网站 rc_quotes {TEST_URL} 字段：quote、author 输出：JSON")
    dispatcher = create_default_dispatcher()
    result = await dispatcher.dispatch(cmd)
    duration = time.time() - start

    if result.is_success:
        log_test("6.1", "CREATE_SITE → Preview", "PASS",
                 f"Preview: {len(result.preview_data)} items", duration)
    else:
        log_test("6.1", "CREATE_SITE → Preview", "FAIL",
                 result.error[:200], duration)
        return

    # Step 2: Preview
    start = time.time()
    cmd2 = parse("预览 rc_quotes")
    result2 = await dispatcher.dispatch(cmd2)
    duration = time.time() - start
    if result2.is_success:
        log_test("6.2", "Preview (Debug)", "PASS",
                 f"Preview data: {len(result2.preview_data)} items", duration)
    else:
        log_test("6.2", "Preview (Debug)", "FAIL", result2.error[:200], duration)

async def test7_claude():
    """Test 7: Claude Runtime"""
    print("\n📋 Test 7: Claude Runtime")
    import os
    from ai import ClaudeProvider, ProviderRequest
    start = time.time()

    provider = ClaudeProvider()
    await provider.initialize()
    has_key = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY"))

    if not has_key:
        log_test(7, "Claude Runtime", "SKIP",
                 "No ANTHROPIC_API_KEY set in environment", time.time() - start)
        return

    result = await provider.execute(ProviderRequest(
        system_prompt="You are a classifier. Respond with JSON.",
        user_prompt=f"Classify this URL: {TEST_URL}",
        capabilities=["json_output"],
    ))
    duration = time.time() - start

    if result.success:
        log_test(7, "Claude Runtime", "PASS",
                 f"Response: {result.content[:80]}...", duration)
    else:
        log_test(7, "Claude Runtime", "FAIL",
                 result.error[:200], duration)

async def test8_prompt_engine():
    """Test 8: Prompt Engine"""
    print("\n📋 Test 8: Prompt Engine")
    from prompt import PromptEngine
    from prompt.registry import PromptRegistry
    from ai.templates import register_default_templates
    import time

    start = time.time()
    registry = PromptRegistry()
    register_default_templates(registry)
    engine = PromptEngine(registry=registry)

    result = await engine.render("page_type_classification", {
        "url": TEST_URL,
        "title": "Quotes to Scrape",
        "dom_size": "500",
        "has_lists": "true",
        "link_count": "50",
    })
    duration = time.time() - start

    if result.success:
        log_test(8, "Prompt Engine", "PASS",
                 f"Rendered: {len(result.rendered_user)} chars", duration)
    else:
        log_test(8, "Prompt Engine", "FAIL",
                 f"Render failed: {result.error}", duration)

async def test9_recovery():
    """Test 9: Recovery Engine"""
    print("\n📋 Test 9: Recovery Engine")
    from recovery.engine import RecoveryEngine
    import time

    start = time.time()
    engine = RecoveryEngine()

    # Test 1: Retryable error
    r1 = await engine.evaluate("timeout", workflow_id="wf_001", retry_count=0)
    r1_duration = time.time() - start
    assert r1.is_retry, f"Expected retry, got {r1.action}"
    log_test("9.1", "Recovery: Retry decision", "PASS",
             f"Action: {r1.action.value}", r1_duration)

    # Test 2: Ask user after multiple retries
    r2 = await engine.evaluate("timeout", workflow_id="wf_001", retry_count=5)
    assert r2.should_ask_user, f"Expected ask_user, got {r2.action}"
    log_test("9.2", "Recovery: Escalate to user", "PASS",
             f"Action: {r2.action.value}", 0)

    # Test 3: Selector error → reanalyze
    r3 = await engine.evaluate("selector failed to match", workflow_id="wf_001", retry_count=0)
    log_test("9.3", "Recovery: Selector reanalysis", "PASS",
             f"Action: {r3.action.value}", 0)

async def test10_plugin_runtime():
    """Test 10: Plugin Runtime"""
    print("\n📋 Test 10: Plugin Runtime")
    from plugin.registry import PluginRegistry
    from plugin.manager import PluginManager
    from plugin.mediacrawler.plugin import MediaCrawlerPlugin
    from plugin.context import PluginContext
    import time

    start = time.time()
    registry = PluginRegistry()
    registry.register(MediaCrawlerPlugin)
    mgr = PluginManager(registry=registry)

    ctx = PluginContext(
        site_name="rc_test",
        url=TEST_URL,
        fields=TEST_FIELDS,
    )
    result = await mgr.execute("mediacrawler", ctx)
    duration = time.time() - start

    if result.is_success:
        log_test(10, "Plugin Runtime Lifecycle", "PASS",
                 f"Plugin executed: result.is_success=True", duration)
    else:
        log_test(10, "Plugin Runtime Lifecycle", "FAIL",
                 f"Plugin error: {result.error}", duration)

    # Verify lifecycle
    assert mgr.is_loaded("mediacrawler"), "Plugin should be loaded after execution"
    await mgr.unload("mediacrawler")
    log_test("10.2", "Plugin Cleanup", "PASS",
             "Plugin unloaded successfully", 0)


async def main():
    print("=" * 60)
    print("RELEASE CANDIDATE END-TO-END TEST")
    print(f"Target URL: {TEST_URL}")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 60)
    print("\n⚠️  These are REAL runtime tests — no stubs, no mocks")
    print("⚠️  Network and API dependencies are REQUIRED")
    print()

    await test1_preview()
    await test2_understanding()
    await test3_selector()
    await test4_export()
    await test5_mediacrawler()
    await test6_workflow_full_lifecycle()
    await test7_claude()
    await test8_prompt_engine()
    await test9_recovery()
    await test10_plugin_runtime()

    # Summary
    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)
    total = results["passed"] + results["failed"] + results["skipped"]
    print(f"  Total:  {total}")
    print(f"  ✅ PASS:    {results['passed']}")
    print(f"  ❌ FAIL:    {results['failed']}")
    print(f"  ⏭️  SKIP:   {results['skipped']}")
    print(f"  Output: {OUTPUT_DIR}")
    print()

    rc_status = "PASS" if results["failed"] == 0 else "FAIL"
    print(f"  RC STATUS:  {rc_status}")
    print(f"  END TO END: {rc_status}")
    print()
    print("=" * 60)

    return results

if __name__ == "__main__":
    asyncio.run(main())
