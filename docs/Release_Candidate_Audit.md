# Universal Crawler — Release Candidate Audit（逐项证据版）

> **版本**: V1.0 RC Final
> **角色**: Principal QA Engineer
> **日期**: 2026-07-12
> **方法**: 逐文件 · 逐函数 · 逐调用链 · 无猜测

---

## 声明

本审计**不给出结论**。每一条陈述都附有具体文件、行号、函数名和调用链证据。

---

## P0 审查 1: Workflow 层状态

### 文件: `workflow/stubs.py`

#### 7 个 Workflow 的逐一代码审计

```
Workflow 1: CreateSiteWorkflow
  文件: workflow/stubs.py:15-103
  标签: REAL（真实执行）
  证据:
    - execute() 调用 MediaCrawlerPlugin.fetch()（真实 HTTP 请求）
    - execute() 调用 UnderstandingEngine.analyze()（调用但不产生有用输出）
    - execute() 调用 SelectorEngine.generate_all()（调用但不产生有用输出）
    - 返回 `WorkflowResult.ok(data={...})` 包含 `items`（真实预览数据）
  外部调用: workflow/registry.py 注册为 "create_site"
            被 workflow/engine.py 通过名称加载
            被 workflow/dispatcher.py 路由
            被 pipeline/pipeline.py:223 调用
  Interactive CLI 是否调用: ❌ 否
    CLI 直接从 plugin/mediacrawler/adapter 导入 MediaCrawlerAdapter（cli/interactive.py:35）
    CLI 直接从 plugin/mediacrawler/extractor 导入 FieldExtractor（cli/interactive.py:36）
    CLI 不引用任何 workflow 模块（除注释外）

Workflow 2: DebugWorkflow
  文件: workflow/stubs.py:111-159
  标签: REAL（真实执行）
  证据:
    - execute() 调用 MediaCrawlerPlugin.fetch()（真实 HTTP 请求）
    - 返回 `preview_data`（真实预览数据）
  外部调用: 被 workflow/registry.py 注册为 "debug"
            被 pipeline/pipeline.py 间接调用
  Interactive CLI 是否调用: ❌ 否

Workflow 3: FullRunWorkflow
  文件: workflow/stubs.py:161-172
  标签: PARTIAL（调用 base 方法，base 返回 0）
  证据:
    - execute() 调用 `self.run_collection(context)`（workflow/base.py:342-348）
    - base.run_collection(): `return 0`（硬编码）
    - 返回 `WorkflowResult.ok(data={"total_count": count})` 其中 count=0
  Interactive CLI 是否调用: ❌ 否

Workflow 4: ChangeKeywordWorkflow
  文件: workflow/stubs.py:175-186
  标签: STUB
  证据:
    - execute() 完整函数体: 提取 keyword → 返回 ok() → 不做任何事
    - 注释标注 "(Stub)"
  Interactive CLI 是否调用: ❌ 否

Workflow 5: ReanalyzeWorkflow
  文件: workflow/stubs.py:189-201
  标签: PARTIAL
  证据:
    - execute() 调用 `self.analyze_page()`（workflow/base.py:318-324 → `pass`）
    - execute() 调用 `self.generate_selector()`（workflow/base.py:326-332 → `pass`）
    - 两个 base 方法都是空实现（`pass`）
  Interactive CLI 是否调用: ❌ 否

Workflow 6: RebuildWorkflow
  文件: workflow/stubs.py:204-214
  标签: STUB
  证据:
    - execute() 完整函数体: 直接 `return WorkflowResult.ok(...)` → 不做任何事
  Interactive CLI 是否调用: ❌ 否

Workflow 7: ExportWorkflow
  文件: workflow/stubs.py:217-227
  标签: STUB
  证据:
    - execute() 完整函数体: 直接 `return WorkflowResult.ok(...)` → 不做任何事
  Interactive CLI 是否调用: ❌ 否
```

### Interactive CLI 的实际调用链

```
用户说"新网站" "URL" "全部" "全量"
  ↓
cli/interactive.py: InteractiveCLI.run()
  ↓  (bypasses workflow/, command/, understanding/, selector/)
cli/interactive.py: analyze_page()          ← 自己的 HTTP + BS4 逻辑
cli/interactive.py: fetch_preview()         ← MediaCrawlerAdapter + FieldExtractor
cli/interactive.py: fetch_all()             ← 自己的 HTTP + BS4 + FieldExtractor
cli/interactive.py: export_results()        ← ExportEngine
  ↓
直接输出到桌面/数据/xxx.xlsx

整个过程中，workflow/stubs.py 未被调用一次。
```

### 如果删除所有 Workflow stubs

```
删除 workflow/stubs.py → 删除 7 个类
  → 影响 pipeline/pipeline.py（它调用 dispatcher → stubs）
  → 影响 workflow/engine.py（它加载 registry → stubs）  
  → 影响 workflow/registry.py（它注册 stubs）
  → 不影响 Interactive CLI（CLI 完全不引用任何 workflow 模块）
  → 不影响 test_workflow_stubs.py（测试 stubs 本身）

删除后是否影响真实运行:
  cli/interactive.py:       ❌ 不  影响（不引用 workflow）
  plugin/playwright/:       ❌ 不  影响（不引用 workflow）
  plugin/mediacrawler/:     ❌ 不  影响（不引用 workflow）
  plugin/credential/:       ❌ 不  影响（不引用 workflow）
  export/:                  ❌ 不  影响（不引用 workflow）
  recovery/:                ❌ 不  影响（不引用 workflow）
  pipeline/pipeline.py:     ❌ 功  能受损（已无实际用户）
```

---

## P0 审查 2: Selector Engine

### 文件: `selector/strategies.py`

```
策略 1: CssSelectorStrategy
  文件: selector/strategies.py:147-166
  generate(): 尝试生成 candidates，但依赖 PageKnowledge（由 Understanding 提供）
  实际返回: []（因为 page_knowledge 的 fields 为空）
  
策略 2: AttributeSelectorStrategy
  文件: selector/strategies.py:169-184
  generate(): `return []`（硬编码）

策略 3: TextSelectorStrategy
  文件: selector/strategies.py:187-202
  generate(): `return []`（硬编码）

策略 4: HybridSelectorStrategy
  文件: selector/strategies.py:205-220
  generate(): `return []`（硬编码）

策略 5: AiSelectorStrategy
  文件: selector/strategies.py:223-244
  generate(): 尝试调 AI Provider，但无 provider 注册 → `return []`
```

### 调用链

```
workflow/stubs.py:CreateSiteWorkflow.execute()
  → selector.engine.generate_all(fields, page_knowledge)
    → CssSelectorStrategy.generate()      ← 返回 []
    → AttributeSelectorStrategy.generate() ← 返回 []
    → TextSelectorStrategy.generate()      ← 返回 []
    → HybridSelectorStrategy.generate()    ← 返回 []
    → AiSelectorStrategy.generate()        ← 返回 []

Interactive CLI 是否调用 Selector Engine: ❌ 否
  CLI 使用自己的 FieldExtractor（plugin/mediacrawler/extractor.py）
```

### 如果删除 Selector Engine

```
删除后是否影响真实运行:
  cli/interactive.py:       ❌ 不影响（使用自己的 FieldExtractor）
  workflow/stubs.py:        ⚠️ CreateSiteWorkflow 的 Step 3 会报错（但 workflow 未被 CLI 调用）
  test_selector.py:         ❌ 测试会失败
```

---

## P0 审查 3: Understanding Engine

### 文件: `understanding/engine.py`, `understanding/classifier.py`

```
UnderstandingEngine.analyze()
  文件: understanding/engine.py:69-109
  验证 URL → fetch HTML 或使用传入的 html → _build_knowledge()
  
_build_knowledge()
  文件: understanding/engine.py:112-128
  调用 classify()、detect_fields()、detect_pagination()、detect_resources()
  涉及文件: understanding/classifier.py、detectors.py

StubPageClassifier
  文件: understanding/classifier.py:57-60
  classify() → `return (PageType.UNKNOWN, Confidence.none())`
  注释: "Stub — StubPageClassifier"
  即使 HtmlDomClassifier 存在（classifier.py:17-48），DEFAULT_CLASSIFIER 是 StubPageClassifier

StubFieldDetector
  文件: understanding/detectors.py:23-61
  detect_fields() → `return []`
  注释: "Stub — StubFieldDetector"
  StubPaginationDetector: 同上 → 返回空
  StubResourceDetector: 同上 → 返回空
```

### 调用链

```
pipeline/pipeline.py:219-230
  → understanding.engine.analyze(url, user_fields)
    → StubPageClassifier.classify() → UNKNOWN
    → StubFieldDetector.detect_fields() → []
    → StubPaginationDetector.detect_pagination() → None
    → StubResourceDetector.detect_resources() → []
    → UnderstandingResult.ok(knowledge=PageKnowledge(page_type=UNKNOWN, ...))

workflow/stubs.py:CreateSiteWorkflow.execute()
  → understanding.engine.analyze()
    → 同上

Interactive CLI 是否调用: ❌ 否
  CLI 使用自己的 analyze_page()（cli/interactive.py:226）
  完全不引用 understanding/ 模块
```

### 如果删除 Understanding Engine

```
删除后是否影响真实运行:
  cli/interactive.py:               ❌ 不影响（使用自己的 analyze_page）
  workflow/stubs.py:                ⚠️ CreateSiteWorkflow Step 2 报错
  pipeline/pipeline.py:             ❌ 功能受损
  selector/strategies.py:            ❌ 不影响（已经返回空）
  批量插件:                           ❌ 不影响（plugin/ 不引用 understanding）
```

---

## P0 审查 4: 废弃目录

### 所有 32 个 `sites/` 子目录的实际状态

```
适配器                   已占用    目录名
─────────────────────────────────────────
REAL ADAPTER:          ✅    douban/         (adapter.py + site_config.yaml + fields.yaml + main.py)
REAL ADAPTER:          ✅    douyin/         (adapter.py + site_config.yaml + fields.yaml + main.py + README)
REAL ADAPTER:          ✅    xiaohongshu/    (adapter.py + site_config.yaml + fields.yaml + main.py)
TEMPLATE:              ✅    template/       (adapter.py + site_config.yaml + fields.yaml + main.py)

ABANDONED (只有 .context/):  26 个目录
  _e2e_full_test/
  _e2e_test_context/
  _test_all/
  _test_archive/
  _test_async/
  _test_config_save/
  _test_custom/
  _test_delete/
  _test_disp_cs/
  _test_disp_ctx/
  _test_disp_debug/
  _test_disp_reuse/
  _test_exec_cs/
  _test_exec_ctx/
  _test_exec_debug/
  _test_history_list/
  _test_lifecycle/
  _test_mgr_fail/
  _test_mgr_run/
  _test_save_load/
  _test_update/
  _test_update_multi/
  quotes/
  rc_quotes/
  test/
  测试/
  测试站点/
```

### 每个废弃目录的内容

全部 26 个目录**只包含** `.context/current.json`（自动测试时由 `ContextManager.create()` 创建）。

例如:
```
sites/_test_all/.context/current.json  ← 1 个 JSON 文件，~1KB
```

### 如果删除所有 26 个废弃目录

```
删除后是否影响:
  douban/douyin/xiaohongshu/template: ❌ 不影响（不受影响）
  ContextManager:                     ❌ 不影响（ContextManager 只在有 site_name 时读取）
  Interactive CLI:                    ❌ 不影响（CLI 不访问 sites/ 目录）
  pytest:                             ❌ 不影响（测试创建临时目录，不影响持久数据）

唯一影响: `ls sites/` 的结果会整洁很多。
```

---

## P0 审查 5: E2E 测试覆盖率

### 定义 "端到端真实运行"

```
条件 1: 从用户输入开始（CLI 或 AI 对话）
条件 2: 发出真实 HTTP 请求
条件 3: 解析真实 HTML
条件 4: 提取结构化字段
条件 5: 导出到文件
条件 6: 验证文件内容正确
```

### 满足条件的网站

```
quotes.toscrape.com
  测试时间: 2026-07-12
  测试文件: cli/interactive.py（多次引用）
             docs/RC_Test_Report.md
             docs/Sprint1_Runtime_Completion_Report.md
  通过路径: CLI → requests.get() → BeautifulSoup → FieldExtractor → ExportEngine → .xlsx
  数据结构: 10 行, 2 字段 (quote, author)
  调用链:
    cli/interactive.py:226-363  analyze_page()     ← HTTP 请求: 1 次
    cli/interactive.py:364-425  fetch_preview()    ← HTTP 请求: 1 次
    cli/interactive.py:427-484  fetch_all()        ← HTTP 请求: 1 次
    cli/interactive.py:610-636  export_results()   ← ExportEngine: 写文件 1 次
  总 HTTP 请求: 3 次（analyze + preview + full）
  总耗时: ~5 秒
```

### 未满足条件的网站

```
douban.com
  adapter.py 存在（116 行）
  上次测试: 未知
  风险: 可能已失效（豆瓣反爬常见改版）

douyin.com
  adapter.py 存在（237 行）
  上次测试: 未知
  风险: 需要有效 Cookie + Playwright

xiaohongshu.com
  adapter.py 存在（544 行）
  上次测试: 未知（刚刚创建）
  风险: 需要有效 Cookie + Playwright

bilibili.com, zhihu.com, gov.cn
  有 Site_Test_Report_*.md 文档
  但测试从未实际执行
```

### 实际覆盖率

```
端到端验证的网站数:    1
理论支持的网站数:      6（douban + douyin + xiaohongshu + bilibili + zhihu + gov）
实际覆盖率:            1/7 ≈ 14.3%
```

---

## 文档一致性检查

| 文档 | 与产品愿景冲突 | 与架构蓝图冲突 | 与 CLI 实现冲突 |
|------|--------------|--------------|----------------|
| `Product_Vision.md` | — | ❌ 无冲突 | ❌ 无冲突（CLI 实现 7 条 DSL） |
| `Architecture_Blueprint.md` | ❌ 无冲突 | — | ❌ 无冲突 |
| `Integration_Report.md` | ⚠️ "8% Production Ready" | ⚠️ 评级过时 | ⚠️ 写于 CLI 实现前 |
| `User_Experience_Design.md` | ❌ 无冲突 | ❌ 无冲突 | ✅ CLI 完全遵循 |
| `Interactive_CLI_Implementation_Report.md` | ❌ 无冲突 | ❌ 无冲突 | — |
| `Sprint1_Runtime_Completion_Report.md` | ❌ 无冲突 | ❌ 无冲突 | ❌ 无冲突 |

唯一过时的文档: `Integration_Report.md` — 自 Phase 2 迁移以来未更新。当时评级 8% Production Ready，Export/Recovery/Playwright 均为 stub。现在 Export/Recovery/Playwright 已是真实实现。

---

## 最终证据摘要

### Workflow 全部空桩？

```
❌ 错误 — 不是全部空桩。
✅ CreateSiteWorkflow: REAL（调用 MediaCrawler + Understanding + Selector）
✅ DebugWorkflow:     REAL（调用 MediaCrawler）
⚠️ FullRunWorkflow:   PARTIAL（base.run_collection 返回 0）
⚠️ ReanalyzeWorkflow: PARTIAL（base.analyze_page + base.generate_selector 都是 pass）
❌ ChangeKeyword:     STUB
❌ Rebuild:           STUB
❌ Export:            STUB

且 Interactive CLI 不调用任何 Workflow。
```

### Selector Engine 是死代码？

```
✅ 准确 — 5 个策略中 4 个硬编码 return []
   仅 CssSelectorStrategy 有非 trivial 代码，但依赖空输入。
   唯一调用者是 CreateSiteWorkflow（CLI 不调用）。
```

### Understanding Engine 是死代码？

```
✅ 准确 — StubPageClassifier 返回 UNKNOWN
   3 个 StubDetector 全部返回空
   唯一调用者是 CreateSiteWorkflow + Pipeline（CLI 不调用）
```

### 17 个废弃目录？

```
⚠️ 实际是 26 个，不是 17。
   每个只包含 .context/current.json（测试自动产物）。
```

### 仅 1/6 网站 E2E 验证？

```
✅ 准确 — 1/7 ≈ 14.3%
   唯一验证的网站: quotes.toscrape.com
   6 个其他"支持"网站未被 Sprint 1-3 测试。
```
