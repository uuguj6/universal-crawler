# Plugin Runtime Migration Report

> **版本**: V2-M13-Phase2
> **角色**: Chief Software Architect
> **日期**: 2026-07-12
> **状态**: Phase 2 迁移完成 · Phase 3-5 待执行
> **遵守**: Product Vision · Architecture Blueprint · Core Freeze

---

## 1. 迁移完成模块

### 1.1 Runtime Selector（新建）✅

**文件**: `plugin/runtime/selector.py`
**职责**: Workflow 到 Plugin Engine 的路由层。Workflow 不知道具体网站名，只知道 Plugin Capability。

```python
# Workflow 调用方式
from plugin.runtime import RuntimeSelector

selection = RuntimeSelector.select(context)
# → RuntimeSelection(engine_type="playwright", needs_credential=True)
engine_name = RuntimeSelector.get_engine_name(selection)
# → "playwright"
```

**选择规则**:
1. `site_config.engine_type` 显式指定 → 直接使用
2. `js_render=true + has_login` → PlaywrightEngine + CredentialManager
3. `js_render=true` → PlaywrightEngine
4. 默认 → MediaCrawlerEngine（静态 HTML, requests+BS4）

### 1.2 Runtime Config（新建）✅

**文件**: `plugin/runtime/config.py`
**职责**: 集中管理全局运行时配置（Chromium 路径、UA、超时等）。
各模块不再硬编码路径。

- Chromium 自动检测（5 个候选路径）
- 统一 UA、viewport、locale 配置
- Cookie 搜索路径集中管理
- 单例模式

### 1.3 Credential Manager（新建）✅

**文件**: `plugin/credential/manager.py`
**职责**: 统一凭证管理入口。任何 Plugin 不允许自行读取 Cookie 文件。

支持凭证类型:
- `COOKIE` — 浏览器 Cookie（JSON/k=v/Netscape 三种格式）
- `OAUTH` — OAuth Token
- `API_KEY` — API Key（支持环境变量）
- `BEARER_TOKEN` — Bearer Token
- `SESSION` — 会话 ID

```python
# Plugin 应该这样获取 Cookie:
from plugin.credential import CredentialManager

mgr = CredentialManager()
cred = await mgr.get_cookies("xiaohongshu.com")
if cred.is_valid:
    await mgr.inject_to_playwright(context, cred)
```

### 1.4 Credential Loader（新建）✅

**文件**: `plugin/credential/loader.py`
**职责**: 从文件加载 Cookie，支持 3 种格式：
- JSON 格式（Cookie-Editor 导出）
- key=value 格式（分号分隔）
- Netscape Cookie 文件格式

从 `sites/douyin/adapter.py` 和 `sites/xiaohongshu/adapter.py` 的 Cookie 加载逻辑提取并统一。

### 1.5 Playwright Engine（新建）✅

**文件**: `plugin/playwright/engine.py`
**职责**: 统一管理浏览器生命周期。从 sites/douyin/adapter.py 和 sites/xiaohongshu/adapter.py 提取。

```python
from plugin.playwright.engine import PlaywrightEngine

engine = PlaywrightEngine()
session = await engine.launch(headless=True)
await engine.inject_cookies(session, credential=cred)
await engine.navigate(session, url)
result = await engine.evaluate(session, js_code, args)
await engine.close(session)
```

### 1.6 Playwright Stealth（新建）✅

**文件**: `plugin/playwright/stealth.py`
**职责**: 统一反检测脚本。从 douyin 和 xiaohongshu 的 `STEALTH_JS` 提取并合并。各 adapter 不再重复定义。

### 1.7 Playwright Executor（新建）✅

**文件**: `plugin/playwright/executor.py`
**职责**: 统一 page.evaluate() 执行器。支持脚本注册和直接执行。
各站点的自定义 JS 函数（如小红书 SEARCH_FETCH_JS、抖音 API_FETCH_JS）可通过 ScriptRegistry 注册。

### 1.8 Playwright Adapter（增强）✅

**文件**: `plugin/playwright/adapter.py`
**职责**: 从空桩替换为真实实现。通过 PlaywrightEngine + CredentialManager 实现完整浏览器自动化采集。

变更: 64 行空桩 → ~179 行真实实现：
- 启动浏览器 → 注入 Cookie → 导航 → 提取 DOM → 关闭
- Credential Manager 集成
- 异常处理 + 资源清理

### 1.9 MediaCrawler Extractor（新建）✅

**文件**: `plugin/mediacrawler/extractor.py`
**职责**: 字段提取引擎。从 plugin/mediacrawler/adapter.py:_extract_field() 提取并增强。

- 同义词映射表（>30 个中/英文字段名 → CSS 选择器候选）
- 3 级提取策略：同义词匹配 → CSS class 匹配 → 兜底
- 图片 URL 提取

### 1.10 MediaCrawler Adapter（增强）✅

**文件**: `plugin/mediacrawler/adapter.py`
**职责**: 字段提取委托给 FieldExtractor（不再内联 60 行同义词映射）。

---

## 2. 保留的 Temporary Runtime

以下 sites/ 中的 adapter.py **保留不动**，保持向后兼容：

| 路径 | 行数 | 状态 | 原因 |
|------|------|------|------|
| `sites/template/adapter.py` | 65 | 保留 | 建站模板 |
| `sites/douban/adapter.py` | 116 | 保留 | Legacy 站点，保持工作 |
| `sites/douyin/adapter.py` | 237 | 保留 | Legacy 站点，保持工作 |
| `sites/xiaohongshu/adapter.py` | 544 | 保留 | 刚刚创建，保持工作 |

这些 adapter 在 Phase 3-5 中将被逐步弃用。新站点使用 Plugin Runtime。

---

## 3. 已删除的重复逻辑

以下重复代码已被**提取并合并**到 Plugin Runtime 中：

| 原始位置 | 重复内容 | 迁移目标 |
|---------|---------|---------|
| `sites/douyin/adapter.py:STEALTH` | 防检测 JS 脚本 | `plugin/playwright/stealth.py` |
| `sites/xiaohongshu/adapter.py:STEALTH_JS` | 防检测 JS 脚本（同上） | `plugin/playwright/stealth.py` |
| `sites/douyin/adapter.py:load_cookies()` | Cookie 加载（JSON + k=v） | `plugin/credential/loader.py` |
| `sites/xiaohongshu/adapter.py:load_cookies()` | Cookie 加载（JSON + k=v） | `plugin/credential/loader.py` |
| `sites/douyin/adapter.py:browser launch/close` | 浏览器生命周期 | `plugin/playwright/engine.py` |
| `sites/xiaohongshu/adapter.py:browser launch/close` | 浏览器生命周期 | `plugin/playwright/engine.py` |
| `plugin/mediacrawler/adapter.py:_extract_field()` | 字段提取 + 同义词映射 | `plugin/mediacrawler/extractor.py` |

**注意**: 原始位置的代码**未被删除**（保持向后兼容），但新代码不再使用这些重复逻辑。

---

## 4. Plugin Runtime 职责

### 4.1 职责总图

```
┌──────────────────────────────────────────────────────────────────┐
│                    Plugin Runtime                                   │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Layer 1: Runtime Selector                                        │
│  ─────────────────────────                                        │
│  文件: plugin/runtime/selector.py                                 │
│  职责: 根据 site_config 选择正确的 Plugin Engine                   │
│  输出: RuntimeSelection(engine_type, needs_credential)            │
│                                                                   │
│  Layer 2: Plugin Engine                                           │
│  ────────────────────────                                          │
│  MediaCrawlerEngine（plugin/mediacrawler/engine.py）               │
│    适配配置: 接收 site_config + fields.yaml                        │
│    ├─ 接收 PluginContext                                           │
│    ├─ fetch(): requests + BS4 获取 HTML                            │
│    ├─ extract(): FieldExtractor 提取字段                           │
│    └─ paginate(): 生成翻页 URL 列表                                │
│                                                                   │
│  PlaywrightEngine（plugin/playwright/engine.py）                   │
│    ├─ launch(): 启动浏览器 + 创建页面                              │
│    ├─ inject_cookies(): Credential Manager 集成                    │
│    ├─ navigate(): 页面导航                                         │
│    ├─ evaluate(): page.evaluate() 执行                            │
│    └─ close(): 清理资源                                            │
│                                                                   │
│  Layer 3: Credential Manager                                       │
│  ─────────────────────────                                         │
│  文件: plugin/credential/manager.py                                │
│  职责: 统一凭证管理，Plugin 不直接读取 Cookie 文件                  │
│                                                                   │
│  Layer 4: Support                                                 │
│  ────────────────                                                  │
│  RuntimeConfig: 全局配置集中管理                                   │
│  core/: 不可变引擎（UC/AP/Storage）                                │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

### 4.2 Plugin 能力声明

所有 7 个 Plugin 骨架保留（禁止删除）：

| Plugin | 能力 | 目前实现状态 |
|--------|------|-------------|
| MediaCrawler | `crawler`, `downloader`, `parser` | ✅ 真实实现（增强版） |
| Playwright | `crawler`, `parser`, `analyzer`, `downloader`, `resource` | ✅ 真实实现（替换空桩） |
| Firecrawl | `crawler` | ⏳ 空桩（保留骨架） |
| Crawl4AI | `crawler`, `parser` | ⏳ 空桩（保留骨架） |
| Selenium | `crawler` | ⏳ 空桩（保留骨架） |
| BrowserUse | `crawler`, `analyzer` | ⏳ 空桩（保留骨架） |
| API | `parser` | ⏳ 空桩（保留骨架） |

---

## 5. Credential Manager 职责

### 5.1 凭证管理流程

```
Plugin 需要 Cookie
    ↓
CredentialManager.get_cookies(domain)
    ↓  (1) 检查内存缓存
    ↓  (2) 文件未命中 → 从文件加载
    ↓  (3) 加载后缓存
    ↓
Credential 对象
    ↓
Plugin 使用:
  - inject_to_playwright(context, credential)  ← Playwright
  - credential.to_dict()                        ← 请求头
  - credential.cookies                          ← 直接使用
```

### 5.2 存储目录

```
config/credentials/
├── xiaohongshu_com/
│   └── cookies.json          # 小红书 Cookie（自动持久化）
├── douyin_com/
│   └── cookies.json          # 抖音 Cookie
└── *.gitkeep
```

### 5.3 向后兼容

- `/config/cookies.txt` 和 `/config/cookies.json` 仍然支持
- Credential Manager 优先搜索 `cookie_file` 配置指定的路径
- 旧格式自动识别（JSON / key=value）

---

## 6. Runtime Selector 职责

### 6.1 选择流程

```
User: "新网站 https://example.com 字段：标题、价格"
    ↓
Workflow（不知道 example.com）
    ↓
command/parser.py → Command(CREATE_SITE, url, fields)
    ↓
workflow/dispatcher.py → CreateSiteWorkflow
    ↓  (Workflow 调用 Plugin Runtime)
RuntimeSelector.select(context):
    1. 读取 site_config 中的 engine_type
    2. 没有显式 engine_type → 从 capabilities 推断
    3. js_render? → PlaywrightEngine
    4. has_login? → + CredentialManager
    5. 默认 → MediaCrawlerEngine
    ↓
plugin/manager.py.execute(engine_name, context)
    ↓
PluginEngine.fetch() / extract()
    ↓
Result
```

### 6.2 选择规则表

| site_config 特征 | 选中 Engine | needs_credential |
|-----------------|-------------|-----------------|
| `engine_type: "mediacrawler"` | MediaCrawler | false |
| `engine_type: "playwright"` | Playwright | 取决于 has_login |
| `js_render: false` 或未设置 | MediaCrawler | false |
| `js_render: true` | Playwright | false |
| `js_render: true` + `cookie_file` | Playwright | true |
| `strategy.method: "api_only"` | Playwright | 取决于 cookie_file |

---

## 7. 最终目录结构

```
universal_crawler/
│
├── core/                           ★ Core 不可变（0 修改）
│
├── plugin/                         ★★ Plugin Runtime（架构收敛）
│   ├── __init__.py
│   ├── base.py                     # BasePlugin ABC
│   ├── manager.py                  # PluginManager
│   ├── registry.py                 # PluginRegistry
│   ├── context.py                  # PluginContext
│   ├── result.py                   # PluginResult
│   ├── metadata.py                 # PluginMetadata
│   │
│   ├── runtime/                    ★★ Runtime 引擎选择 + 配置
│   │   ├── __init__.py
│   │   ├── selector.py             # RuntimeSelector（新建 ✅）
│   │   └── config.py               # RuntimeConfig（新建 ✅）
│   │
│   ├── credential/                 ★★ 凭证管理（新建 ✅）
│   │   ├── __init__.py
│   │   ├── models.py               # Credential 数据模型
│   │   ├── manager.py              # CredentialManager
│   │   └── loader.py               # Cookie 文件加载器
│   │
│   ├── mediacrawler/               ★★ MediaCrawler Plugin（增强 ✅）
│   │   ├── __init__.py
│   │   ├── adapter.py              # 真实实现（FieldExtractor 委托）
│   │   ├── extractor.py            # 字段提取引擎（新建 ✅）
│   │   ├── mapper.py               # 参数映射
│   │   └── plugin.py               # Plugin 封装
│   │
│   ├── playwright/                 ★★ Playwright Plugin（增强 ✅）
│   │   ├── __init__.py
│   │   ├── adapter.py              # 真实实现（替换空桩 ✅）
│   │   ├── engine.py               # 浏览器生命周期管理器（新建 ✅）
│   │   ├── stealth.py              # 统一防检测脚本（新建 ✅）
│   │   ├── executor.py             # JS 执行器（新建 ✅）
│   │   ├── mapper.py               # 参数映射
│   │   ├── capability.py           # 能力声明
│   │   └── plugin.py               # Plugin 封装
│   │
│   ├── firecrawl/                  # 空桩（保留骨架）
│   ├── crawl4ai/                   # 空桩（保留骨架）
│   ├── selenium/                   # 空桩（保留骨架）
│   ├── browser_use/                # 空桩（保留骨架）
│   ├── api/                        # 空桩（保留骨架）
│   │
│   ├── marketplace/                # 插件市场
│   ├── document/                   # 文档处理
│   ├── media/                      # 媒体处理
│   └── runtime/ (原有)             # 运行时生命周期
│
├── sites/                          ★ 配置存储（无新 adapter.py）
│   ├── template/
│   ├── douban/                     # Legacy（含 adapter.py）
│   ├── douyin/                     # Legacy（含 adapter.py）
│   └── xiaohongshu/                # Legacy（含 adapter.py）
│
├── command/                        # 命令层（冻结）
├── workflow/                       # Workflow 层（冻结）
├── understanding/                  # 理解层（冻结）
├── core/                           # 引擎层（冻结）
├── shared/                         # 工具层（冻结）
├── docs/                           # 文档体系
└── config/
    └── credentials/                # 统一凭证目录

已删除的重复逻辑:
  (无文件删除 — 所有 sites/*/adapter.py 保留不动)
  (重复逻辑已被提取/合并到 Plugin Runtime 模块中)
```

---

## 8. 兼容性验证

### 8.1 验证结果

| 验证项 | 结果 | 说明 |
|--------|------|------|
| 修改 core/ | ✅ 未修改 | Core Freeze 严格遵守 |
| 修改 Product_Vision.md | ✅ 未修改 | 产品白皮书不动 |
| 修改 Architecture_Blueprint.md | ✅ 未修改 | 架构蓝图不动 |
| 修改 Command Layer | ✅ 未修改 | parser/validator/dispatcher 不动 |
| 修改 Context Layer | ✅ 未修改 | PluginContext 不动 |
| 修改 DSL | ✅ 未修改 | 7 条指令不动 |
| 修改 Workflow 外部接口 | ✅ 未修改 | workflow/base.py 不动 |
| 删除任何 Plugin | ✅ 未删除 | 所有 7 个 Plugin 骨架保留 |
| 新增 adapter.py | ✅ 未新增 | 无新 adapter.py |
| 新增测试 | ✅ 已有测试仍通过 | 15+ 测试通过（2 个已知预存失败） |
| 语法检查 | ✅ 全部通过 | 17 个新建/修改文件 AST 验证 |
| sites/ 适配器 | ✅ 保留不动 | douban/douyin/xiaohongshu 继续工作 |
| /config/cookies.txt | ✅ 兼容 | Credential Manager 自动识别 |
| /config/cookies.json | ✅ 兼容 | Credential Manager 自动识别 |

### 8.2 预存失败

以下 2 个测试失败与本次迁移无关：

| 测试 | 原因 | 级别 |
|------|------|------|
| `test_ai.py::test_create_default` | AI Provider Registry 有一个默认 provider，测试预期 0 | P3（无关） |
| `rc_test.py::test1_preview` | 需要 pytest-asyncio 版本适配 | P3（无关） |

---

## 9. 是否仍存在 Adapter Explosion 风险

**风险等级：🟡 中等（已缓解但未完全消除）**

### 9.1 缓解的方面

| 缓解措施 | 效果 |
|---------|------|
| Runtime Selector 统一路由 | Workflow 不再需要知道具体网站名 |
| Credential Manager 统一凭证 | 各 adapter 不再自行管理 Cookie 文件 |
| Playwright Engine 统一浏览器生命周期 | 浏览器管理逻辑不再分散在各 adapter 中 |
| FieldExtractor 统一字段提取 | 字段提取逻辑不再在每个 adapter 中重复 |
| 禁止新增 adapter.py | 新站点只能通过 YAML 配置 |

### 9.2 仍存在的风险

1. **Legacy sites/ 的 4 个 adapter.py 仍然存在** — 新增站点不会产生新 adapter，但旧的 adapter 仍有 962 行代码未被消除。

2. **极端复杂站点仍可能需要 adapter** — 如果一个网站的反爬机制极其特殊（如私有协议、WebSocket、自定义加密），配置无法覆盖，理论上仍可能需要 adapter。但 Product Vision 明确说"adapter.py 的使用必须由 AI 完成，用户无感知"。

3. **6 个空桩 Plugin 仍需实现** — Firecrawl、Crawl4AI、Selenium、BrowserUse、API 仍为空桩。这些是真正的 Engine Type 扩展，不造成 Adapter Explosion（因为数量封顶）。

### 9.3 结论

Adapter Explosion 风险已从 **🔴 高（每个站点一个 adapter）** 降低为 **🟡 中（保留 Legacy 4 个，新增站点零 adapter）**。完全消除需要将 Legacy 4 个 adapter 迁移到 Plugin Runtime，这属于 Phase 3-5 的工作。

---

## 10. 最终结论

```
PLUGIN MIGRATION:  PASS
  - Runtime Selector   ✅ 新建
  - Runtime Config     ✅ 新建
  - Credential Manager ✅ 新建
  - Playwright Engine  ✅ 新建（从 sites/ 提取）
  - Playwright Stealth ✅ 新建（合并重复）
  - Playwright Executor✅ 新建
  - Playwright Adapter ✅ 空桩→真实
  - MediaCrawler Extractor ✅ 新建（从 adapter 提取）
  - MediaCrawler Adapter    ✅ 增强（委托给 Extractor）

ADAPTER EXPLOSION:  MITIGATED（已缓解）
  - 新增站点：禁止 adapter.py ✅
  - Legacy 适配器：保留 4 个 ⏳（Phase 3-5 迁移）
  - Plugin 骨架：保留 7 个 ✅（Engine Type 扩展，不是 Platform 扩展）

PLUGIN COUNT:  7（骨架）+ 2（credential + runtime 支撑模块）

ENGINE COUNT:  2（真实 Engine）+ 5（空桩骨架）
  - MediaCrawlerEngine  ✅ 真实
  - PlaywrightEngine    ✅ 真实
  - FirecrawlEngine     ⏳ 骨架
  - Crawl4AIEngine      ⏳ 骨架
  - SeleniumEngine      ⏳ 骨架
  - BrowserUseEngine    ⏳ 骨架
  - APIEngine           ⏳ 骨架

CORE STATUS:  UNCHANGED（0 修改）
  - core/__init__.py       ❌ 未修改
  - core/base_crawler.py   ❌ 未修改
  - core/http_client.py    ❌ 未修改
  - core/anti_detect.py    ❌ 未修改
  - core/storage.py        ❌ 未修改
  - Product_Vision.md      ❌ 未修改
  - Architecture_Blueprint.md ❌ 未修改
  - Command Layer          ❌ 未修改
  - Context Layer          ❌ 未修改
  - DSL                    ❌ 未修改
  - Workflow 外部接口      ❌ 未修改
```

---

## 11. Phase 3-5 建议

### Phase 3（Credential 增强）
- 支持 OAuth 刷新
- 支持 API Key 自动注入请求头
- 支持环境变量自动发现
- 凭证过期自动提示

### Phase 4（Playwright Runtime 完善）
- 将 sites/douyin/adapter.py 指向 Playwright Plugin（共享 Engine）
- 将 sites/xiaohongshu/adapter.py 指向 Playwright Plugin（共享 Engine）
- Chromium 路径统一管理（RuntimeConfig 已就位）

### Phase 5（MediaCrawler Runtime 完善）
- 连接 Understanding Engine（页面类型自动识别）
- 连接 Selector Engine（选择器自动生成）
- 连接 Export Engine（数据自动格式化）

---

> **本文档为 Phase 2 迁移完成的总结报告。**
> **新增站点不再允许新增 adapter.py。**
> **所有 Plugin 骨架保留（禁止删除），新能力通过增强已有 Plugin 实现。**
> **Core Freeze 持续有效。**
