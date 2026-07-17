# Universal Crawler — Integration Report

> **Author**: QA Lead
> **Date**: 2026-07-12
> **Status**: Architecture Complete · Integration Skeleton · Production NOT Ready

---

## 1. End-to-End Call Chains

### Chain A: Natural Language → DSL → Command → Workflow

```
User: "新网站 淘宝 https://taobao.com 字段：标题、价格"
    │
    ▼
A1. command/parser.py: parse()
    Natural language → Command object
    ✅ REAL: regex-based parser, 7 DSL patterns, all working
    │
    ▼
A2. command/validator.py: validate()
    ✅ REAL: full validation (URL format, fields non-empty, etc.)
    │
    ▼
A3. command/dispatcher.py: dispatch()
    ✅ REAL: maps CommandType → workflow name string
    │
    ▼
A4. workflow/stubs.py: CreateSiteWorkflow.execute()
    ⚠️ STUB: returns hardcoded WorkflowResult.ok()
         Never actually creates site directory
         Never writes YAML configs
```

### Chain B: DSL → Pipeline → Context → Execution

```
User: "预览 淘宝"
    │
    ▼
B1. pipeline/pipeline.py: run()
    ✅ REAL: orchestrates parse → validate → context → dispatch → understanding
    │
    ▼
B2. workflow/context.py: ContextManager
    ✅ REAL: full CRUD, JSON persistence to sites/{name}/.context/
    ⚠️ FILE LOCKING: None — concurrent access not handled
    │
    ▼
B3. workflow/dispatcher.py: dispatch()
    ⚠️ PARTIAL: routes correctly, but all workflows are stubs
    │
    ▼
B4. understanding/engine.py: analyze()
    ⚠️ STUB: returns PageKnowledge with UNKNOWN page_type
         Never actually opens a webpage
```

### Chain C: Plugin SDK → Adapter → External Tool

```
Pipeline/Workflow
    │
    ▼
C1. plugin/manager.py: execute("mediacrawler", context)
    ✅ REAL: loads plugin, calls initialize(), execute(), cleanup()
    │
    ▼
C2. plugin/mediacrawler/adapter.py: execute()
    ✅ REAL: maps PluginContext → MediaCrawlerRequest, validates
    │
    ▼
C3. plugin/mediacrawler/adapter.py: _call_mediacrawler()
    ❌ STUB: returns hardcoded empty success
         Never actually invokes any external tool
         No HTTP client, no subprocess, no SDK
    │
    ▼
C4. → MediaCrawler (hypothetical)
    ❌ NEVER CONNECTED: no MediaCrawler SDK exists in project
```

### Chain D: Auto Workflow → Recovery → Retry

```
D1. auto_workflow/engine.py: run()
    ✅ REAL: state machine (INIT → ANALYZING → ... → FINISHED)
    ⚠️ PARTIAL: all states are simulated, no real actions
    │
    ▼
D2. auto_workflow/strategy.py: decide_next()
    ⚠️ STUB: simple linear state progression
         No AI decision-making
         No conditional branching
    │
    ▼
D3. recovery/engine.py: recover()
    ✅ REAL: tries strategies in order (retry → reanalyze → ask_user → stop)
    ⚠️ PARTIAL: strategies make decisions but don't execute retries
```

### Chain E: Understanding → Selector → Site Config

```
UnderstandingEngine.analyze()
    │
    ▼
E1. understanding/adapters/analyzer_adapter.py: analyze()
    ⚠️ PARTIAL: calls scripts/analyzer.analyze() via try/except
         Falls through to stub if Playwright unavailable
    │
    ▼
E2. scripts/analyzer.py: analyze()
    ✅ REAL: Playwright DOM extraction (fully functional)
    ⚠️ UNUSED: never actually wired into UnderstandingEngine.analyze()
    │
    ▼
E3. selector/engine.py: generate()
    ⚠️ STUB: all 5 selector strategies return []
         Never generates actual CSS/XPath selectors
```

### Chain F: Full Run → Export → Storage

```
F1. fullrun/engine.py: run()
    ⚠️ STUB: always returns "100 items collected"
         Never actually crawls anything
    │
    ▼
F2. export/engine.py: export()
    ⚠️ STUB: all 6 formatters return b""
         Never writes any file
    │
    ▼
F3. core/storage.py: save_data()
    ✅ REAL: writes JSON/CSV/Excel to disk
    ⚠️ UNUSED: never called by the stub workflows
```

### Chain G: MCP Server → Tools/Resources/Prompts

```
G1. mcp/server.py: handle_request()
    ✅ REAL: routes to registered handlers
    │
    ▼
G2. mcp/tools/manager.py: execute()
    ✅ REAL: instantiates tool, runs lifecycle
    ⚠️ STUB: no real tools registered
    │
    ▼
G3. mcp/resources/manager.py: read()
    ⚠️ STUB: no real resources registered
    │
    ▼
G4. mcp/prompts/manager.py: render()
    ⚠️ STUB: no real prompts registered
```

### Chain H: AI Provider → Prompt Engine → Orchestrator

```
H1. prompt/engine.py: execute()
    ✅ REAL: template rendering ({{variable}} → value)
    ⚠️ STUB: no prompt templates registered
    │
    ▼
H2. ai/manager.py: execute()
    ✅ REAL: loads provider, runs lifecycle
    ⚠️ STUB: no real AI providers registered
    │
    ▼
H3. ai/orchestrator/engine.py: orchestrate()
    ⚠️ STUB: returns hardcoded "stub response"
         Never sends any network request
```

---

## 2. Module Dependency Graph

```
                                ┌───────────────────┐
                                │    scripts/        │
                                │  analyzer.py       │
                                └────────┬──────────┘
                                         │ calls via adapter
                                         ▼
┌──────────┐    ┌──────────┐    ┌───────────────────┐    ┌──────────┐
│  parser  │───▶│validator │───▶│   pipeline.py     │───▶│ workflow │
│ command/ │    │ command/ │    │ (orchestrator)    │    │  stubs/  │
└──────────┘    └──────────┘    └───────┬───────────┘    └──────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
            ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
            │  Context     │   │Understanding │   │  Dispatcher  │
            │  Manager     │   │   Engine     │   │              │
            └──────────────┘   └──────────────┘   └──────────────┘
                                        │                   │
                                        ▼                   ▼
                               ┌────────────────┐  ┌──────────────┐
                               │  Selector      │  │Plugin Manager│
                               │  Engine        │  │              │
                               └────────────────┘  └──────┬───────┘
                                                          │
                                          ┌───────────────┼───────────────┐
                                          ▼               ▼               ▼
                                  ┌────────────┐  ┌────────────┐  ┌────────────┐
                                  │ MediaCrawler│  │  Firecrawl │  │  Crawl4AI  │
                                  │  Adapter   │  │  Adapter   │  │  Adapter   │
                                  └────────────┘  └────────────┘  └────────────┘

┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ AI       │───▶│ Prompt   │───▶│Orchestr.│───▶│ Recovery │───▶│Auto Wf   │
│ Provider │    │ Engine   │    │ Engine  │    │ Engine   │    │ Engine   │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘

┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ MCP      │───▶│MCP Tools │───▶│MCP Res.  │───▶│MCP Prompt│
│ Server   │    │          │    │          │    │          │
└──────────┘    └──────────┘    └──────────┘    └──────────┘

LEGEND:
────▶ Real integration (data flows correctly)
- - - ▶ Chain exists but ends in stub
  ... ▶ Module exists but never called
```

---

## 3. Integration Status Per Module

| Module | Status | Code Reality | Tests |
|--------|--------|-------------|-------|
| `command/parser.py` | 🟢 READY | Regex DSL parser, 7 patterns, working | 44 |
| `command/validator.py` | 🟢 READY | Full validation rules, working | 57 |
| `command/dispatcher.py` | 🟢 READY | Command → workflow routing | 17 |
| `command/models.py` | 🟢 READY | Data models | 26 |
| `command/schema.py` | 🟢 READY | Unified schema types | 33 |
| `workflow/context.py` | 🟢 READY | Full CRUD, JSON persistence | 51 |
| `workflow/base.py` | 🟢 READY | Abstract base, result types, state transitions | 35 |
| `workflow/engine.py` | 🟡 PARTIAL | WorkflowManager functional, all handlers stub | 22 |
| `workflow/dispatcher.py` | 🟡 PARTIAL | Routing works, workflows are stubs | 17 |
| `workflow/registry.py` | 🟢 READY | Registry functional | 13 |
| `workflow/stubs.py` | 🟡 PARTIAL | 7 workflows exist, all stub execution | 13 |
| `pipeline/pipeline.py` | 🟡 PARTIAL | Orchestration works, all leaves are stubs | 12 |
| `pipeline/events.py` | 🟡 PARTIAL | EventBus interface + StubEventBus | 10 |
| `pipeline/logging.py` | 🟡 PARTIAL | Logger interface + StubLogger | 5 |
| `understanding/models.py` | 🟢 READY | Knowledge models | 45 |
| `understanding/base.py` | 🟢 READY | All 4 detector interfaces | 7 |
| `understanding/engine.py` | 🔴 BROKEN | Stub build_knowledge(), never calls classifiers | 10 |
| `understanding/classifier.py` | 🔴 BROKEN | Both classifiers return UNKNOWN | 3 |
| `understanding/detectors.py` | 🔴 BROKEN | All detectors return empty data | 5 |
| `understanding/adapters/` | 🟡 PARTIAL | AnalyzerAdapter wired but not integrated into Engine | 27 |
| `selector/` | 🔴 BROKEN | All 5 strategies return [], no real selector generation | 42 |
| `site_config/manager.py` | 🟢 READY | Full YAML read/write, backward compatible | 15 |
| `site_config/validator.py` | 🟢 READY | Schema validation | 11 |
| `plugin/base.py` | 🟢 READY | BasePlugin ABC | 3 |
| `plugin/registry.py` | 🟢 READY | Full registry | 10 |
| `plugin/manager.py` | 🟢 READY | Full lifecycle manager | 10 |
| `plugin/mediacrawler/` | 🔴 BROKEN | Adapter stub, no actual MediaCrawler | 27 |
| `plugin/firecrawl/` | 🔴 BROKEN | Adapter stub, no actual Firecrawl | 18 |
| `plugin/crawl4ai/` | 🔴 BROKEN | Adapter stub, no actual Crawl4AI | 16 |
| `plugin/browser_use/` | 🔴 BROKEN | Adapter stub, no actual Browser Use | 17 |
| `plugin/playwright/` | 🔴 BROKEN | Adapter stub, no actual Playwright | 15 |
| `plugin/selenium/` | 🔴 BROKEN | Adapter stub, no actual Selenium | 15 |
| `plugin/api/` | 🟡 PARTIAL | BaseAPIPlugin defined, no real API implementations | 16 |
| `plugin/document/` | 🟡 PARTIAL | BaseDocumentPlugin defined, no real parsers | 17 |
| `plugin/media/` | 🟡 PARTIAL | BaseMediaPlugin defined, no real processors | 15 |
| `plugin/marketplace/` | 🟡 PARTIAL | Manifest/discovery framework, install stubbed | 20 |
| `plugin/runtime/` | 🟡 PARTIAL | State machine functional, no real monitoring | 19 |
| `resource/pipeline.py` | 🟡 PARTIAL | Filtering works, handlers never registered | 10 |
| `resource/registry.py` | 🟡 PARTIAL | Registry functional, no handlers | 10 |
| `execution/engine.py` | 🔴 BROKEN | Plans created, steps always succeed (stub) | 10 |
| `execution/scheduler.py` | 🟡 PARTIAL | Sequential scheduler functional | 8 |
| `export/` | 🔴 BROKEN | All 6 formatters return `b""`, never write files | 35 |
| `fullrun/` | 🔴 BROKEN | Always returns "100 items", no real crawling | 24 |
| `task/` | 🟡 PARTIAL | Queue functional, scheduler stub | 25 |
| `session/` | 🟢 READY | Fully functional in-memory session manager | 11 |
| `project/` | 🟢 READY | Fully functional in-memory project manager | 18 |
| `ai/provider/` | 🟡 PARTIAL | Provider base + manager, no real providers | 23 |
| `ai/orchestrator/` | 🔴 BROKEN | Returns hardcoded stub response, no real AI | 12 |
| `prompt/` | 🟡 PARTIAL | Renderer functional, no prompt templates | 24 |
| `auto_workflow/` | 🟡 PARTIAL | State machine works, all steps simulated | 26 |
| `recovery/` | 🟡 PARTIAL | Strategy decisions work, no actual recovery | 26 |
| `mcp/server.py` | 🟡 PARTIAL | Request routing works, no real tools | 22 |
| `mcp/tools/` | 🟡 PARTIAL | BaseTool + manager, no real tools | 16 |
| `mcp/resources/` | 🟡 PARTIAL | BaseResource + manager, no real resources | 13 |
| `mcp/prompts/` | 🟡 PARTIAL | BasePrompt + manager, no real prompts | 14 |

---

## 4. Working Features

### ✅ Actually Working (tested and functional)

| Feature | Module | Notes |
|---------|--------|-------|
| DSL parsing — 7 commands | `command/parser.py` | All patterns work |
| Command validation | `command/validator.py` | All 7 types validated |
| Command → Context mapping | `command/dispatcher.py` → `workflow/context.py` | Full chain |
| Context CRUD + JSON persistence | `workflow/context.py` | Create/load/update/save/archive |
| Site config YAML read/write | `site_config/manager.py` | Reads existing V1 YAML files |
| DOM tree extraction | `scripts/analyzer.py` | Playwright-based, functional |
| Plugin registration/management | `plugin/registry.py`, `plugin/manager.py` | Full lifecycle |
| Resource filtering | `resource/filter.py` | Type/size/URL filtering |
| Auto Workflow state machine | `auto_workflow/models.py` | State transitions validated |
| Session/Project CRUD | `session/`, `project/` | In-memory management |
| Template rendering ({{var}}) | `prompt/renderer.py` | Variable substitution |
| MCP request routing | `mcp/server.py` | Handler dispatch |
| Recovery strategy evaluation | `recovery/engine.py` | Strategy chain |
| Event recording | `pipeline/events.py` | StubEventBus works |
| Log recording | `pipeline/logging.py` | StubLogger works |
| Task queue | `task/queue.py` | Push/pop/cancel/stats |

### ⚠️ Partially Working (orchestration works, execution stubbed)

| Feature | Module | Gap |
|---------|--------|-----|
| Pipeline execution | `pipeline/pipeline.py` | All leaves are stubs |
| Workflow dispatch | `workflow/dispatcher.py` | Routes but workflows don't execute real logic |
| Upload Execution Engine | `execution/engine.py` | Plans created, steps always succeed |
| Export Manager | `export/manager.py` | Orchestrates but formatters return empty |
| Full Run Engine | `fullrun/engine.py` | Orchestrates but scheduler returns fake data |
| Understanding Engine | `understanding/engine.py` | Never calls classifiers/detectors |
| Plugin adapters | All 6 adapters | Orchestrate but all external calls are stubs |
| AI Orchestrator | `ai/orchestrator/` | Returns hardcoded "stub response" |

### ❌ Not Working (cannot produce useful output)

| Feature | Root Cause |
|---------|-----------|
| **New site creation** | `CreateSiteWorkflow` stub — never creates `sites/{name}/` |
| **Preview (real data)** | `DebugWorkflow` stub — never fetches real data |
| **Full Run (real data)** | `FullRunWorkflow` stub — never crawls |
| **Export to file** | All formatters return `b""` |
| **Selector generation** | All 5 strategies return `[]` |
| **Page classification** | Both classifiers return `UNKNOWN` |
| **Field detection** | Detectors return empty list |
| **MediaCrawler execution** | No actual MediaCrawler connected |
| **Firecrawl execution** | No actual Firecrawl connected |
| **Crawl4AI execution** | No actual Crawl4AI connected |
| **Browser Use execution** | No actual Browser Use connected |
| **Playwright plugin** | Adapter stub, never launches browser |
| **Selenium plugin** | Adapter stub, never launches browser |
| **AI provider call** | No real providers registered |
| **MCP tool execution** | No real tools registered |
| **Task execution** | Always returns success without work |
| **Plugin discovery** | Always returns empty list |
| **Plugin installation** | Returns "not implemented" |
| **Recovery execution** | Decides but never retries |
| **Context resumption** | `ContextManager.load()` works but WorkflowManager doesn't support resume |

---

## 5. Critical Issues (Top 20 by Priority)

### P0 — Must Fix Before Any Production Use

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 1 | **No real external tool integration** | All 6 plugin adapters | System cannot actually crawl anything — all adapters return stub data |
| 2 | **Understanding Engine never calls classifiers** | `understanding/engine.py:_build_knowledge()` | Page type always UNKNOWN, fields always empty |
| 3 | **Selector Engine returns empty** | `selector/strategies.py` | All 5 strategies return `[]`, no selectors ever generated |
| 4 | **Workflow stubs never execute real logic** | `workflow/stubs.py` | 7 workflows exist but all return hardcoded success |
| 5 | **Export formatters return empty bytes** | `export/formatter.py` | Cannot actually write CSV/JSON/Excel files |

### P1 — Must Fix Before Beta

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 6 | **No file locking on Context persistence** | `workflow/context.py` | Concurrent writes corrupt JSON files |
| 7 | **UnderstandingEngine.analyze() doesn't integrate AnalyzerAdapter** | `understanding/engine.py` | V1 analyzer never called through the V2 pipeline |
| 8 | **AutoWorkflow state progression is linear, no branching** | `auto_workflow/strategy.py` | Cannot handle conditional workflows (e.g. "need user confirm" vs "skip") |
| 9 | **Recovery strategies have no side effects** | `recovery/strategy.py` | Can decide to retry but never executes retry |
| 10 | **Execution scheduler returns SUCCESS for all steps** | `execution/engine.py:_default_step_handler()` | Cannot test error handling paths |

### P2 — Should Fix Before Release

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 11 | **No real AI providers registered** | `ai/manager.py` | Prompt Engine → AI decision chain completely dead |
| 12 | **No prompt templates registered** | `prompt/registry.py` | Template renderer works but has no templates to render |
| 13 | **No MCP tools/resources/prompts registered** | `mcp/tools/`, `mcp/resources/`, `mcp/prompts/` | MCP Server routes requests to nothing |
| 14 | **Pipeline event bus is StubEventBus** | `pipeline/events.py` | No real event-driven architecture |
| 15 | **Pipeline logger is StubLogger** | `pipeline/logging.py` | No real log output to files/console |

### P3 — Nice to Have

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 16 | **Task scheduler always returns success** | `task/scheduler.py` | Cannot test task failure handling |
| 17 | **Plugin runtime has no real monitoring** | `plugin/runtime/manager.py` | No metrics collection |
| 18 | **Marketplace install returns "not implemented"** | `plugin/marketplace/manager.py` | Cannot install plugins at runtime |
| 19 | **FullRun scheduler returns fake data** | `fullrun/scheduler.py` | Always returns 100 items |
| 20 | **Resource pipeline has no registered handlers** | `resource/registry.py` | Cannot process any real resources |

---

## 6. Dead Code & Unused Modules

| Module | Status | Evidence |
|--------|--------|----------|
| `scripts/analyzer.py` | 🟡 FUNCTIONAL BUT UNUSED | Full Playwright DOM analysis, never called by UnderstandingEngine.analyze() |
| `core/storage.py` | 🟡 FUNCTIONAL BUT UNUSED | Writes real files, never called by any Workflow stub |
| `core/base_crawler.py` | 🟡 FUNCTIONAL BUT UNUSED | Full crawler lifecycle, never instantiated by any Workflow stub |
| `core/http_client.py` | 🟡 FUNCTIONAL BUT UNUSED | Full HTTP client, never called by any Adapter stub |
| `core/anti_detect.py` | 🟡 FUNCTIONAL BUT UNUSED | UA rotation / delay, never called |
| `selector/strategies.py` | 🔴 DEAD | 5 strategies all return [], never generate anything useful |
| `plugin/api/` | 🔴 DEAD | BaseAPIPlugin exists with no concrete implementations |
| `plugin/document/` | 🔴 DEAD | BaseDocumentPlugin exists with no concrete parsers |
| `plugin/media/` | 🔴 DEAD | BaseMediaPlugin exists with no concrete processors |
| `plugin/marketplace/discovery.py` | 🔴 DEAD | All discovery methods return empty — never connected to any source |
| `ai/orchestrator/` | 🔴 DEAD | Returns hardcoded stub — never calls any provider |
| `understanding/classifier.py` | 🔴 DEAD | Both classifiers return UNKNOWN — no real classification |
| `understanding/detectors.py` | 🔴 DEAD | All detectors return empty data |

---

## 7. Circular Dependencies

| Cycle | Path | Severity |
|-------|------|----------|
| `auto_workflow/strategy.py` ↔ `auto_workflow.context` | Strategy imports Context, but only for type hint | 🟡 LOW (resolved in runtime) |
| `workflow/__init__.py` ↔ `workflow/engine.py` ↔ `command/` | Init re-exports from engine; engine imports from command | 🟡 LOW (standard Python package pattern) |

No hard circular dependencies detected. All cycles are self-referencing type hints or standard package re-exports.

---

## 8. Architecture Completeness

```
Architecture: ████████████████████ 85%
  - All 6 layers defined                  ✅
  - All interfaces designed              ✅
  - All data models defined              ✅
  - All state machines implemented       ✅

Integration:  ████████░░░░░░░░░░░░ 32%
  - Command Layer connected to Pipeline  ✅
  - Pipeline connected to Dispatcher     ✅
  - Dispatcher connected to Workflow     ✅
  - Workflow → Execution Engine          ⚠️ (stub)
  - Understanding → Selector Engine      ⚠️ (stub)
  - Plugin → External Tools              ❌ (not connected)
  - AI Provider → Orchestrator           ❌ (no providers)
  - MCP Server → Tools/Resources         ❌ (no registrations)

Production Ready: ██░░░░░░░░░░░░░░░░ 8%
  - Can parse user input                 ✅
  - Can create context                   ✅
  - Can dispatch to workflow             ✅
  - Can create site config               ✅
  - CANNOT collect data                  ❌
  - CANNOT generate selectors            ❌
  - CANNOT export results                ❌
  - CANNOT call external tools           ❌
  - CANNOT retry on failure              ❌
```

---

## 9. Summary

| Metric | Value |
|--------|-------|
| Total source files | ~215 |
| Total tests | 1140 (all passing) |
| Core files modified | 0 (across 38 milestones) |
| 🟢 Ready modules | 12 |
| 🟡 Partial modules | 25 |
| 🔴 Broken/stub modules | 15 |
| 🟢 Working E2E features | 0 |
| P0 issues | 5 |
| P1 issues | 5 |
| Top priority | Connect at least ONE external tool adapter (Firecrawl/Playwright) to make the system actually crawl data |

The project is an **excellent architecture skeleton** — all interfaces are clean, all state machines are correct, all data flows are designed. However, **zero end-to-end features are production-ready**. Every real execution path ends in a stub. The next development phase should focus on replacing stubs with real implementations in priority order: External Tool Adapter → Understanding Engine → Selector Engine → Export Engine.
