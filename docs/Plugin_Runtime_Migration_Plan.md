# Plugin Runtime Consolidation — 迁移计划（V1 to V2）

> **版本**: V2-M13
> **角色**: Chief Software Architect
> **日期**: 2026-07-12
> **状态**: 方案稿 · 未开始迁移 · 禁止修改任何代码
> **遵守**: Product Vision · Architecture Blueprint · Core Freeze

---

## 目录

1. [资产盘点：所有 adapter.py 与 Platform Runtime](#1-资产盘点所有-adapterpy-与-platform-runtime)
2. [分类矩阵：Temporary vs Plugin vs 删除 vs 迁移 vs 保留](#2-分类矩阵temporary-vs-plugin-vs-删除-vs-迁移-vs-保留)
3. [迁移计划总览](#3-迁移计划总览)
4. [MediaCrawler Plugin 设计](#4-mediacrawler-plugin-设计)
5. [Credential Manager 设计](#5-credential-manager-设计)
6. [Plugin Runtime 设计](#6-plugin-runtime-设计)
7. [sites/ 的未来定位](#7-sites-的未来定位)
8. [迁移矩阵（Migration Matrix）](#8-迁移矩阵migration-matrix)
9. [风险评估](#9-风险评估)
10. [最终目录结构](#10-最终目录结构)
11. [迁移路线图（Phase 2-5）](#11-迁移路线图phase-2-5)

---

## 1. 资产盘点：所有 adapter.py 与 Platform Runtime

### 1.1 全部 11 个 adapter.py

| # | 路径 | 行数 | 引擎 | 真实采集？ |
|---|------|------|------|-----------|
| 1 | `sites/template/adapter.py` | 65 | base_crawler | 模板，无真实数据 |
| 2 | `sites/douban/adapter.py` | 116 | base_crawler + BS4 | ✅ 可采集豆瓣Top250 |
| 3 | `sites/douyin/adapter.py` | 237 | Playwright + fetch API | ✅ 可采集抖音搜索 |
| 4 | `sites/xiaohongshu/adapter.py` | 544 | Playwright + fetch API | ✅ 可采集小红书搜索（需Cookie） |
| 5 | `plugin/mediacrawler/adapter.py` | 275 | requests + BS4 | ✅ 可采集静态HTML页面 |
| 6 | `plugin/firecrawl/adapter.py` | 81 | — | ❌ 空桩 |
| 7 | `plugin/crawl4ai/adapter.py` | 80 | — | ❌ 空桩 |
| 8 | `plugin/playwright/adapter.py` | 64 | — | ❌ 空桩 |
| 9 | `plugin/selenium/adapter.py` | 64 | — | ❌ 空桩 |
| 10 | `plugin/browser_use/adapter.py` | 80 | — | ❌ 空桩 |
| 11 | `plugin/api/adapter.py` | 41 | — | ❌ 空桩 |

### 1.2 Plugin Runtime 完整结构

```
plugin/                               # 共 17 个模块目录
├── base.py                           # BasePlugin ABC（就绪）
├── manager.py                        # PluginManager 生命周期（就绪）
├── registry.py                       # PluginRegistry（就绪）
├── context.py                        # PluginContext（就绪）
├── result.py                         # PluginResult（就绪）
├── metadata.py                       # PluginMetadata（就绪）
│
├── api/                              # API Plugin（空桩）
├── browser_use/                      # Browser Use Plugin（空桩）
├── crawl4ai/                         # Crawl4AI Plugin（空桩）
├── firecrawl/                        # Firecrawl Plugin（空桩）
├── mediacrawler/                     # MediaCrawler Plugin（唯一有真实代码）
├── playwright/                       # Playwright Plugin（空桩）
├── selenium/                         # Selenium Plugin（空桩）
│
├── document/                         # 文档处理（空）
├── media/                            # 媒体处理（空）
├── marketplace/                      # 插件市场（空）
└── runtime/                          # 运行时监控（部分实现）
```

### 1.3 其他相关目录

```
auto_workflow/    6 文件  状态机，全部模拟
pipeline/         5 文件  编排，所有叶节点为空桩
recovery/         7 文件  策略决策正常，从不执行
execution/        6 文件  计划创建，步骤永远成功
fullrun/          5 文件  永远返回"100条"
export/           7 文件  所有格式化器返回空
selector/         6 文件  5个策略全部返回[]
understanding/    10 文件  Engine从未调用分类器/检测器
resource/         5 文件  过滤器正常，从未注册Handler
task/             5 文件  队列正常，调度器空桩
mcp/              22 文件  Server路由正常，从未注册工具
session/          5 文件  内存管理器正常
project/          5 文件  内存管理器正常
ai/               13 文件  无真实Provider
prompt/           6 文件  渲染正常，无模板注册
site_config/      4 文件  读写YAML正常
command/          6 文件  全部工作（测试通过）
workflow/         7 文件  路由正常，执行全空桩
```

### 1.4 Integration Report 核心数据

| 指标 | 值 |
|------|-----|
| 总源文件 | ~215 |
| 总测试 | 1140（全部通过） |
| Core修改 | 0 |
| 🟢 就绪模块 | 12 |
| 🟡 部分模块 | 25 |
| 🔴 空桩模块 | 15 |
| 🟢 端到端工作 | 0 |
| P0问题 | 5 |

---

## 2. 分类矩阵：Temporary vs Plugin vs 删除 vs 迁移 vs 保留

### 2.1 adapter.py 分类

```
┌─────────────────────────────────────────────────────────────────────┐
│                    adapter.py 分类总图                                 │
├─────────────┬──────────┬──────────┬──────────┬──────────┬──────────┤
│ 路径         │ 代码行数 │ 当前类别   │ 目标类别   │ 操作      │ 依据     │
├─────────────┼──────────┼──────────┼──────────┼──────────┼──────────┤
│ sites/      │          │          │          │          │          │
│  template   │    65    │ Template │ Template │ 保留      │ 建站模板  │
│  douban     │   116    │ Temporary│ Legacy   │ 保留      │ 配置不足  │
│  douyin     │   237    │ Temporary│ Legacy   │ 保留      │ 配置不足  │
│  xiaohongshu│   544    │ Temporary│ Legacy   │ 保留      │ 配置不足  │
├─────────────┼──────────┼──────────┼──────────┼──────────┼──────────┤
│ plugin/     │          │          │          │          │          │
│  mediacrawler│   275   │ PluginRt │ PluginRt │ 增强      │ 唯一真实  │
│  firecrawl  │    81    │ PluginRt │删除      │ 删除      │ 从未实现  │
│  crawl4ai   │    80    │ PluginRt │删除      │ 删除      │ 从未实现  │
│  playwright │    64    │ PluginRt │ PluginRt │ 迁移逻辑  │ 空桩→实现│
│  selenium   │    64    │ PluginRt │删除      │ 删除      │ 从未实现  │
│  browser_use│    80    │ PluginRt │删除      │ 删除      │ 从未实现  │
│  api        │    41    │ PluginRt │删除      │ 删除      │ 从未实现  │
└─────────────┴──────────┴──────────┴──────────┴──────────┴──────────┘
```

### 2.2 分类定义

**Temporary Runtime（临时运行时）：**
当前 `sites/` 下的 adapter.py。这些是 V1 的手写兜底方案，在产品白皮书中被定义为"临时"——它们存在是因为 Plugin Runtime 尚未成熟。

- `sites/douban/adapter.py` — V1 遗留。可正常工作，配置不足（豆瓣密集页面）
- `sites/douyin/adapter.py` — V1 遗留。可正常工作，需要 Playwright + Cookie
- `sites/xiaohongshu/adapter.py` — 刚刚创建。可正常工作，需要 Playwright + Cookie
- `sites/template/adapter.py` — 模板。既是 Temporary（手动拷贝）也是模板（新建起点）

**Plugin Runtime（插件运行时）：**
`plugin/` 目录下的代码。已具备完整的接口定义（BasePlugin、PluginManager、Registry、Context、Result）。但除了 MediaCrawler，所有 adapter 都是空桩。

**应删除（Delete）：**
6 个从未实现的空桩 Plugin adapter：
- `plugin/firecrawl/` — 声明了 Firecrawl API 调用，但 `_call_firecrawl()` 永远返回空成功
- `plugin/crawl4ai/` — 同上
- `plugin/selenium/` — 同上
- `plugin/browser_use/` — 同上
- `plugin/api/` — 同上
- `plugin/playwright/` — 需要保留其 mapper 逻辑，adapter 删除重建

这些 Plugin 从来没有被任何 Workflow 调用过（所有 Workflow 都是空桩），删除零影响。

> ⚠️ **注意**：删除的是 `adapter.py` 空桩代码。每个 Plugin 文件夹中的 `capability.py`、`mapper.py`、`plugin.py` 中可能包含有价值的接口定义，需要在删除前审查并保留到 Plugin Runtime 的核心模型中。

**应保留（Retain as Legacy）：**
`plugin/` 核心基础设施：
- `plugin/base.py` — BasePlugin ABC（保留）
- `plugin/manager.py` — PluginManager（保留）
- `plugin/registry.py` — PluginRegistry（保留）
- `plugin/context.py` — PluginContext（保留）
- `plugin/result.py` — PluginResult（保留）
- `plugin/metadata.py` — PluginMetadata（保留）
- `plugin/runtime/` — 运行时监控（保留，增强）

以及 `sites/` 全部站点（保留为 Legacy 站点配置）。

**应迁移（Migrate）：**
`plugin/mediacrawler/adapter.py` 中的 275 行真实代码。需要把它从"一个独立的 MediaCrawler 适配器"改造成 **Plugin Runtime 内置的默认采集引擎**。

关键是：**不重命名，不改接口，只把 mediacrawler 的实现夯实**，让它成为 Runtime 默认的 Engine，而不是 7 个并列的 Plugin 之一。

### 2.3 项目宪法合规检查

| 动作 | 违反宪法？ | 说明 |
|------|-----------|------|
| 删除 firecrawl adapter | ❌ 不违反 | 空桩代码，从未被 Workflow 调用 |
| 删除 crawl4ai adapter | ❌ 不违反 | 同上 |
| 删除 selenium adapter | ❌ 不违反 | 同上 |
| 删除 browser_use adapter | ❌ 不违反 | 同上 |
| 删除 api adapter | ❌ 不违反 | 同上 |
| 重构 plugin/playwright | ❌ 不违反 | 不修改 core/ |
| 保留 sites/ 全部 | ❌ 不违反 | 保持向后兼容 |
| 不修改 core/ | ✅ 严格遵守 | Core Freeze 生效 |

---

## 3. 迁移计划总览

### 3.1 核心原则

```
                  ╔══════════════════════════════════╗
                  ║     Plugin Runtime Consolidation ║
                  ║     = 做减法，不是做加法          ║
                  ╚══════════════════════════════════╝

1. 删除 6 个空桩 Plugin → 消除虚假能力声明
2. 夯实 1 个真实 Plugin → MediaCrawler 作为默认 Runtime Engine
3. 保留 4 个 Legacy 站点 → 向后兼容，不迁移
4. 重建 Credential Manager → 统一 Cookie/OAuth/API Key 管理
5. 统一 Browser Runtime → 提取 Playwright 会话管理到 Runtime 层
```

### 3.2 最终架构关系

```
迁移前：                         迁移后：
Workflow                        Workflow
    ↓                               ↓
Plugin SDK                      Plugin Runtime (唯一的引擎层)
    ↓                          ┌───┴───┐
┌───┼───────┬───────┐      MediaCrawler  Playwright
│   │       │       │       Runtime         Runtime
MC  FW  C4AI  PW  SL  BU  API   (默认引擎)   (浏览器引擎)
(真实)(空)(空)(空)(空)(空)(空)      ↓               ↓
                             requests+BS4     Playwright
                               ↓               ↓
                           sites/ 配置      sites/ 配置
                           (YAML only)     (YAML only)
```

### 3.3 关键架构变化

| 维度 | 迁移前（V1 混乱） | 迁移后（V2 收敛） |
|------|------------------|------------------|
| Engine 数量 | 7 个 Plugin（6 个空桩）+ 4 个 Site Adapter | 2 个 Runtime（MediaCrawler + Playwright） |
| 真实采集能力 | 分散在 sites/ | 集中在 Plugin Runtime |
| 配置 | 4 份 site_config + 4 份 fields + 4 份 adapter.py | site_config + fields（无 adapter.py） |
| 新增站点 | 需要 adapter.py（代码） | 只需要 YAML（配置） |
| Cookie 管理 | 散落在各 adapter.py 中 | Credential Manager 统一管理 |

---

## 4. MediaCrawler Plugin 设计

### 4.1 定位

**MediaCrawler 不是"一个 Plugin"，而是 Plugin Runtime 的默认 Engine。**

当前错误：`plugin/mediacrawler/adapter.py` 和其他 6 个空桩 Plugin 平级。

修正后：mediacrawler 的实现应该融合进 `plugin/runtime/`，成为 Runtime 的内置能力。

### 4.2 哪些逻辑进入 MediaCrawler Runtime

```
┌───────────────────────────────────────────────────────────────────┐
│                    MediaCrawler Runtime                           │
├───────────────────────────────────────────────────────────────────┤
│  进入 MediaCrawler Runtime 的逻辑：                                 │
│                                                                   │
│  1. HTTP 请求执行                                                  │
│     来源: plugin/mediacrawler/adapter.py:_call_mediacrawler()     │
│     形态: requests + BeautifulSoup → 静态页面采集                    │
│                                                                   │
│  2. 字段提取引擎（heuristic）                                       │
│     来源: plugin/mediacrawler/adapter.py:_extract_field()         │
│     形态: 同义词映射 + CSS class 模糊匹配 + 兜底提取                  │
│                                                                   │
│  3. URL 管理                                                      │
│     来源: 分散在 core/base_crawler.py + sites/*/adapter.py        │
│     形态: URL 生成、关键词替换、翻页 URL 构造                        │
│                                                                   │
│  4. 页面类型判断                                                   │
│     来源: understanding/classifier.py（已实现但从未被调用）           │
│     形态: 集成 understanding 输出到 MediaCrawler 流程                │
│                                                                   │
│  5. 基本 JS 渲染支持                                               │
│     来源: 需要 Playwright 时通过 Playwright Runtime 兜底             │
│     形态: MediaCrawler 检查 site_config.js_render → 调用 Playwright │
│                                                                   │
├───────────────────────────────────────────────────────────────────┤
│  不进入 MediaCrawler Runtime 的逻辑：                               │
│                                                                   │
│  ✗ Cookie 管理 → Credential Manager                                │
│  ✗ 浏览器会话 → Playwright Runtime                                 │
│  ✗ 反爬策略 → core/anti_detect.py（Core 不可变）                   │
│  ✗ 数据存储 → core/storage.py（Core 不可变）                       │
│  ✗ 字段配置 → sites/{name}/fields.yaml                             │
│  ✗ 翻页配置 → sites/{name}/site_config.yaml                        │
└───────────────────────────────────────────────────────────────────┘
```

### 4.3 MediaCrawler Runtime 接口

```python
class MediaCrawlerRuntime:
    """Plugin Runtime 默认 Engine"""

    async def fetch(self, url: str, config: SiteConfig) -> str:
        """获取页面内容。根据 config.js_render 自动选择：
           - False → requests + BS4（默认）
           - True  → Playwright Runtime（委托）
        """
        pass

    async def extract(self, html: str, fields: list[FieldConfig]) -> list[dict]:
        """从 HTML 中提取结构化字段。流程：
           1. 遍历 fields.yaml 中的每个字段
           2. 按选择器优先级尝试：JSONPath → CSS → XPath → Regex
           3. 如果指定 heuristic: true，启用同义词模糊匹配（MediaCrawler 特色）
        """
        pass

    async def paginate(self, url: str, config: PaginationConfig) -> list[str]:
        """生成翻页 URL 列表"""
        pass

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        """完整的采集执行流程：
           1. paginate() → 生成所有翻页 URL
           2. for each URL: fetch() → extract()
           3. 去重 → 格式化数字 → 输出
        """
        pass
```

### 4.4 Field Extraction 的演进

当前 `_extract_field()` 的实现（275 行 MediaCrawler adapter 的核心）需要从 **启发式提取** 升级为 **配置驱动 + 启发式兜底**：

```
提取流程（优先级从高到低）：

1. 精确选择器匹配
   fields.yaml 中配置了 selector + type
   → CSS / XPath / Regex / JSONPath 精确提取

2. 同义词模糊匹配
   字段名 → synonym_map → CSS class 扫描
   仅当精确选择器未配置或返回空时触发

3. AI 辅助提取（未来 V3）
   当 1 和 2 都失败时，AI 分析 HTML 推断字段位置
```

---

## 5. Credential Manager 设计

### 5.1 为什么需要 Credential Manager

当前 Cookie 管理的问题：

| 文件 | Cookie 加载方式 | 问题 |
|------|--------------|------|
| `sites/douyin/adapter.py` | 读取 `config/cookies.txt`，手动注入 Playwright | 路径硬编码、格式假设多 |
| `sites/xiaohongshu/adapter.py` | 读取 `config/cookies.json` 或 `sites/xxx/cookies.json` | 路径散落、无统一管理 |
| `plugin/mediacrawler/adapter.py` | 无 Cookie 支持 | 只能抓取公开页面 |

### 5.2 Credential Manager 职责

```python
class CredentialManager:
    """统一凭证管理器

    管理三类凭证：
    - COOKIE: 浏览器 Cookie（JSON 格式，编辑友好）
    - OAUTH: OAuth Token（access_token + refresh_token）
    - API_KEY: API Key（name-value 对）
    
    存储规则：
    - Cookie 默认路径: config/credentials/{domain}/cookies.json
    - Token 默认路径: config/credentials/{domain}/token.json
    - 所有凭证格式标准化，支持 add/remove/list/export
    """

    async def get_cookies(self, domain: str) -> list[dict]:
        """获取指定域名的 Cookie 列表"""
        pass

    async def set_cookies(self, domain: str, cookies: list[dict]) -> None:
        """设置指定域名的 Cookie"""
        pass

    async def has_credentials(self, domain: str) -> bool:
        """检查是否有凭证"""
        pass

    async def inject_to_playwright(self, domain: str, context) -> bool:
        """将 Cookie 注入 Playwright browser context"""
        pass
```

### 5.3 Credential Manager 目录结构

```
config/
├── credentials/
│   ├── xiaohongshu.com/
│   │   └── cookies.json     # 小红书 Cookie
│   ├── douyin.com/
│   │   └── cookies.json     # 抖音 Cookie
│   └── weibo.cn/
│       └── cookies.json     # 微博 Cookie
└── cookies.txt              # ← 保留（向后兼容，自动迁移）
```

### 5.4 哪些逻辑进入 Credential Manager

```
┌───────────────────────────────────────────────────────────────────┐
│                     Credential Manager                             │
├───────────────────────────────────────────────────────────────────┤
│  进入 Credential Manager 的逻辑：                                   │
│                                                                   │
│  1. Cookie 文件读取和解析                                          │
│     来源: sites/douyin/adapter.py:load_cookies()                  │
│            sites/xiaohongshu/adapter.py:load_cookies()            │
│     形态: 统一 JSON 格式，支持多种导出格式兼容                        │
│                                                                   │
│  2. Cookie 注入 Playwright                                         │
│     来源: sites/douyin/adapter.py:add_cookies()                   │
│            sites/xiaohongshu/adapter.py:add_cookies()             │
│     形态: 统一的 context.add_cookies() 包装                        │
│                                                                   │
│  3. 凭证存在性检查                                                 │
│     来源: 各 adapter 中的 if cookie_file.exists()                  │
│     形态: has_credentials(domain) 统一接口                         │
│                                                                   │
├───────────────────────────────────────────────────────────────────┤
│  不进入 Credential Manager 的逻辑：                                 │
│                                                                   │
│  ✗ Cookie 值的获取方式（用户导出 / AI 引导 / 扫码登录）              │
│  ✗ 验证码处理（保持 V1 策略：检测到就暂停，等用户处理）               │
│  ✗ 代理配置（用户自己配置，产品不做代理管理）                         │
└───────────────────────────────────────────────────────────────────┘
```

---

## 6. Plugin Runtime 设计

### 6.1 Runtime 分层

```
┌──────────────────────────────────────────────────────────────┐
│                    Plugin Runtime                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  Layer 1: Orchestration（编排层）                              │
│  ───────────────────────────────────                          │
│  职责: 接收 PluginContext → 选择 Runtime Engine → 执行 → 返回  │
│  组件: PluginManager (已存在，保留)                           │
│        PluginRegistry (已存在，保留)                          │
│                                                              │
│  Layer 2: Engine Selection（引擎选择层）                      │
│  ───────────────────────────────────                          │
│  职责: 根据 site_config 决定使用哪个 Runtime Engine           │
│         js_render=false → MediaCrawlerRuntime (默认)          │
│         js_render=true  → PlaywrightRuntime                   │
│         has_login=true  → + CredentialManager                  │
│  组件: RuntimeSelector (新增)                                 │
│                                                              │
│  Layer 3: Engine Layer（执行层）                              │
│  ──────────────────────────────                               │
│  职责: 实际的采集执行                                          │
│  组件: MediaCrawlerRuntime (增强自 mediacrawler adapter)      │
│        PlaywrightRuntime (重建自 playwright adapter)          │
│                                                              │
│  Layer 4: Support Layer（支撑层）                             │
│  ──────────────────────────────                               │
│  职责: 凭证管理、反爬、存储                                    │
│  组件: CredentialManager (新增)                               │
│        core/anti_detect.py (Core 不可变，直接调用)           │
│        core/storage.py (Core 不可变，直接调用)               │
│        core/http_client.py (Core 不可变，直接调用)           │
└──────────────────────────────────────────────────────────────┘
```

### 6.2 Runtime Engine 选择逻辑

```
用户说"新网站 https://example.com 字段：标题、价格"

    ↓

site_config.yaml 生成（Workflow 自动）:
    js_render: false    ← Understanding Engine 判断
    js_render: true     ← 如果页面是 SPA/动态渲染

    ↓

RuntimeSelector.select(site_config):
    case js_render=false, no_login:
        → MediaCrawlerRuntime.fetch(url)          # requests + BS4
    case js_render=true, no_login:
        → PlaywrightRuntime.fetch(url)            # 无头浏览器
    case js_render=true, has_login:
        → cred = CredentialManager.get_cookies(domain)
        → PlaywrightRuntime.fetch(url, cookies=cred)
    case has_login, API call:
        → cred = CredentialManager.get_credentials(domain)
        → PlaywrightRuntime.fetch(api_url, auth=cred)
```

### 6.3 哪些逻辑进入 Plugin Runtime

```
┌──────────────────────────────────────────────────────────────────┐
│                      Plugin Runtime                               │
├──────────────────────────────────────────────────────────────────┤
│  进入 Plugin Runtime 的逻辑：                                      │
│                                                                    │
│  1. Engine 选择器                                                  │
│     来源: 新建（当前各 adapter 手动判断是否需要 Playwright）          │
│     形态: RuntimeSelector.select(site_config) → Engine             │
│                                                                    │
│  2. 浏览器生命周期管理                                              │
│     来源: sites/douyin/adapter.py:Playwright 启动/关闭              │
│            sites/xiaohongshu/adapter.py:Playwright 启动/关闭        │
│     形态: PlaywrightRuntime 统一管理 browser/context/page           │
│                                                                    │
│  3. 反检测脚本注入                                                  │
│     来源: sites/douyin/adapter.py:STEALTH_JS                       │
│            sites/xiaohongshu/adapter.py:STEALTH_JS                  │
│     形态: PlaywrightRuntime 内置 stealth 脚本，各站点不需重复        │
│                                                                    │
│  4. 页面内 API 调用（page.evaluate）                                │
│     来源: sites/douyin/adapter.py:API_FETCH_JS                     │
│            sites/xiaohongshu/adapter.py:SEARCH_FETCH_JS             │
│     形态: PlaywrightRuntime 提供 execute_in_page(js_code) 方法      │
│                                                                    │
│  5. Chromium 路径管理                                               │
│     来源: sites/douyin/adapter.py:CHROME 硬编码                     │
│            sites/xiaohongshu/adapter.py:CHROME 硬编码               │
│     形态: RuntimeConfig 集中配置，不再硬编码                       │
│                                                                    │
├──────────────────────────────────────────────────────────────────┤
│  不进入 Plugin Runtime 的逻辑：                                     │
│                                                                    │
│  ✗ API 签名算法（各站点的 x-s/x-t 生成——这些必须在页面 JS 中执行）   │
│  ✗ 站点特定的数据解析逻辑（留在 sites/{name}/fields.yaml）          │
│  ✗ 翻页具体参数（留在 site_config.yaml）                            │
│  ✗ 具体字段名（留在 fields.yaml）                                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## 7. sites/ 的未来定位

### 7.1 sites/ 是什么

**sites/ 不是 Runtime，是 Configuration Store。**

```
迁移前：
    sites/xiaohongshu/adapter.py    ← 544 行代码（临时代码）
    sites/xiaohongshu/site_config.yaml
    sites/xiaohongshu/fields.yaml
    sites/xiaohongshu/main.py

迁移后：
    sites/xiaohongshu/site_config.yaml    ← 纯配置
    sites/xiaohongshu/fields.yaml         ← 纯配置
    (adapter.py 和 main.py 删除)
```

### 7.2 哪些保留在 sites/

```
┌──────────────────────────────────────────────────────────────────┐
│                     sites/ (Configuration Store)                  │
├──────────────────────────────────────────────────────────────────┤
│  保留在 sites/ 的逻辑：                                            │
│                                                                   │
│  1. site_config.yaml                                              │
│     - name, entry_url, plugin_type (mediacrawler/playwright)      │
│     - pagination (type, param, max_pages)                         │
│     - delay_range, proxy                                          │
│     - credential_ref (指向 CredentialManager 的引用)              │
│     ✗ 删除: js_render（由 plugin_type 替代）                      │
│     ✗ 删除: cookie_file（由 credential_ref 替代）                 │
│                                                                   │
│  2. fields.yaml                                                   │
│     - 字段名 → 选择器映射                                          │
│     - 字段类型、格式规则                                            │
│     - 图片处理策略                                                  │
│                                                                   │
│  3. .context/（Workflow Context 持久化）                          │
│     - Workflow 执行状态                                            │
│     - 字段填充率、修正历史                                          │
│     - 输出路径、采集时间戳                                          │
│                                                                   │
├──────────────────────────────────────────────────────────────────┤
│  不保留在 sites/ 的逻辑：                                          │
│                                                                   │
│  ✗ adapter.py          → Plugin Runtime（引擎层）                  │
│  ✗ main.py             → cli/main.py（统一入口）                   │
│  ✗ cookies.json        → config/credentials/（统一管理）           │
│  ✗ __init__.py         → 不需要（站点不是 Python 模块）            │
└──────────────────────────────────────────────────────────────────┘
```

### 7.3 新增未来站点的流程

**迁移前（禁止）：**
```
1. 用户说"新网站 xxx"
2. AI 复制 sites/template/ → sites/xxx/
3. 填写 site_config.yaml、fields.yaml
4. 修改 adapter.py ← 需要写代码
5. Debug → 全量
```

**迁移后（最终目标）：**
```
1. 用户说"新网站 xxx"
2. AI 复制 sites/template/ → sites/xxx/
3. 填写 site_config.yaml（含 plugin_type）
4. 填写 fields.yaml
5. Plugin Runtime 自动选择 Engine
6. Debug → 全量
```

**新增一个未来站点只能做两件事：**
1. 填写 `site_config.yaml`
2. 填写 `fields.yaml`
**禁止新增 adapter.py。**

---

## 8. 迁移矩阵（Migration Matrix）

### 8.1 sites/adapter.py → Plugin Runtime

```
┌─────────────────────────────────────────────────────────────────────────┐
│               sites/douban/adapter.py (116 lines)                        │
├─────────────────────────────────────────────────────────────────────────┤
│ 逻辑                          │ 迁移目标                    │ 操作      │
├──────────────────────────────┼────────────────────────────┼──────────┤
│ main.py: CLI 入口             │ cli/main.py                │ 创建统一入口│
│ SiteAdapter.parse(): BS4 解析  │ MediaCrawlerRuntime.extract│ 增强提取引擎│
│ 自定义翻页（?start=0→25→50）   │ site_config.yaml pagination│ 已支持     │
│ site_config.yaml              │ 保留                       │ 增强      │
│ fields.yaml                   │ 保留                       │ 增强      │
└──────────────────────────────┴────────────────────────────┴──────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│               sites/douyin/adapter.py (237 lines)                       │
├─────────────────────────────────────────────────────────────────────────┤
│ 逻辑                          │ 迁移目标                    │ 操作      │
├──────────────────────────────┼────────────────────────────┼──────────┤
│ Playwright 浏览器启动          │ PlaywrightRuntime           │ 统一管理   │
│ Cookie 加载                   │ CredentialManager           │ 统一管理   │
│ STEALTH_JS 防检测脚本          │ PlaywrightRuntime           │ 内置     │
│ API_FETCH_JS 页面内 API 调用   │ PlaywrightRuntime.execute_js│ 提供接口  │
│ _parse_count 数字格式化        │ MediaCrawlerRuntime         │ 增强格式化│
│ save_custom Excel 保存        │ core/storage.py             │ 已存在    │
│ Chromium 路径硬编码            │ RuntimeConfig              │ 集中配置  │
│ mode/keyword 参数              │ site_config.yaml/Command   │ 已有      │
└──────────────────────────────┴────────────────────────────┴──────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│              sites/xiaohongshu/adapter.py (544 lines)                   │
├─────────────────────────────────────────────────────────────────────────┤
│ 逻辑                          │ 迁移目标                    │ 操作      │
├──────────────────────────────┼────────────────────────────┼──────────┤
│ Playwright 浏览器启动          │ PlaywrightRuntime           │ 统一管理   │
│ Cookie 加载（JSON/k=v 格式）   │ CredentialManager           │ 统一管理   │
│ STEALTH_JS 防检测脚本          │ PlaywrightRuntime           │ 内置     │
│ SEARCH_FETCH_JS 搜索 API 调用  │ PlaywrightRuntime.execute_js│ 提供接口  │
│ API 响应解析（items/note_card）│ fields.yaml JSONPath        │ 增强配置  │
│ 数字格式化/时间格式化           │ MediaCrawlerRuntime         │ 增强格式化│
│ Excel 保存                    │ core/storage.py             │ 已存在    │
│ Chromium 路径硬编码            │ RuntimeConfig              │ 集中配置  │
│ 分页逻辑（page=1→2→...）       │ site_config.yaml pagination│ 已支持    │
└─────────────────────────────────────────────────────────────────────────┘
```

### 8.2 plugin/mediacrawler → MediaCrawlerRuntime

```
┌─────────────────────────────────────────────────────────────────────────┐
│              plugin/mediacrawler/adapter.py (275 lines)                 │
├─────────────────────────────────────────────────────────────────────────┤
│ 逻辑                          │ 迁移目标                    │ 操作      │
├──────────────────────────────┼────────────────────────────┼──────────┤
│ _call_mediacrawler():         │ MediaCrawlerRuntime.fetch() │ 保留优化  │
│   requests + BS4 采集         │                             │          │
│ _extract_field():             │ MediaCrawlerRuntime.extract│ 保留优化  │
│   synonym_map 启发式提取       │  .extract_field()          │ 增强同义词│
│ PluginContext → Request 映射   │ PluginRuntime 直接接收      │ 简化为    │
│                              │ PluginContext               │ 直接参数  │
│ Response → PluginResult 映射   │ PluginRuntime 直接返回      │ 简化为    │
│                              │ CrawlResult                 │ 直接返回  │
│ validate_request               │ RuntimeConfig 配置项       │ 保留      │
└───────────────────────────────────────────────┴────────────────────────┘
```

### 8.3 空桩 Plugin → 删除

```
┌─────────────────────────────────────────────────────────────────────────┐
│              6 个空桩 Plugin → 删除（代码清理）                           │
├─────────────────────────────────────────────────────────────────────────┤
│ 路径              │ 删除内容                         │ 保留内容          │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/firecrawl │ adapter.py (81行)               │ capability.py    │
│                  │ mapper.py                       │ (接口可能有价值)  │
│                  │ plugin.py                       │                  │
│                  │ __init__.py                     │                  │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/crawl4ai  │ adapter.py (80行)               │ capability.py    │
│                  │ mapper.py                       │                  │
│                  │ plugin.py                       │                  │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/selenium  │ adapter.py (64行)               │ capability.py    │
│                  │ mapper.py                       │                  │
│                  │ plugin.py                       │                  │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/browser_use│ adapter.py (80行)              │ capability.py    │
│                  │ mapper.py                       │                  │
│                  │ plugin.py                       │                  │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/api       │ adapter.py (41行)               │ base.py          │
│                  │ mapper.py                       │ models.py        │
│                  │ registry.py                     │ (保留为API抽象)  │
├──────────────────┼─────────────────────────────────┼──────────────────┤
│ plugin/playwright│ adapter.py (64行)               │ plugin.py        │
│                  │ mapper.py                       │ capability.py    │
│                  │                                 │ (重建为Runtime)  │
└──────────────────┴─────────────────────────────────┴──────────────────┘
```

### 8.4 Credential Manager → 新建

```
┌─────────────────────────────────────────────────────────────────────────┐
│                   Credential Manager（新建）                             │
├─────────────────────────────────────────────────────────────────────────┤
│ 逻辑                          │ 来源                        │ 操作      │
├──────────────────────────────┼────────────────────────────┼──────────┤
│ cookies.json 读取和解析       │ sites/douyin:load_cookies() │ 提取     │
│                              │ sites/xiaohongshu:load_cookies()│        │
│ Cookie 注入 Playwright        │ sites/douyin:add_cookies()  │ 提取     │
│                              │ sites/xiaohongshu:add_cookies()│        │
│ Cookie 存在性检查             │ 各 adapter 的 path.exists()  │ 统一化   │
│ 多种格式兼容（JSON/k=v）      │ 各 adapter 手动处理           │ 统一化   │
│ config/cookies.txt → 自动迁移 │ 现有配置兼容                 │ 自动     │
└─────────────────────────────────────────────────────────────────────────┘
```

### 8.5 Core 零修改确认

```
迁移过程中涉及的 core/ 文件：
    core/__init__.py         ❌ 不修改
    core/base_crawler.py     ❌ 不修改（保留，Legacy 站点继续使用）
    core/http_client.py      ❌ 不修改（保留，MediaCrawlerRuntime 可以调用）
    core/anti_detect.py      ❌ 不修改（保留，MediaCrawlerRuntime 可以调用）
    core/storage.py          ❌ 不修改（保留，所有出口统一调用）

Core Freeze 严格遵守。不修改 core/ 中任何一行代码。
```

---

## 9. 风险评估

### 9.1 风险矩阵

| # | 风险 | 等级 | 影响 | 缓解方案 |
|---|------|------|------|---------|
| 1 | **向后兼容性**：删除 6 个空桩 Plugin 可能破坏已有代码引用 | 🟢 低 | 无影响，空桩从未被 Workflow 调用 | 全局搜索引用确认（预期 0 调用点） |
| 2 | **向后兼容性**：删除 sites/ 中的 adapter.py 破坏现有采集流程 | 🔴 高 | douban/douyin/xiaohongshu 当前可工作 | 保留 sites/ 全部 adapter.py（不删除） |
| 3 | **向后兼容性**：删除 sites/*/main.py 破坏 CLI 入口 | 🟡 中 | 用户习惯的 `python sites/xxx/main.py` 失效 | 保留 main.py 指向 cli/main.py 的转译器 |
| 4 | **性能**：Credential Manager 增加一层间接调用 | 🟢 低 | Cookie 注入增加 <10ms | 缓存热点凭证 |
| 5 | **性能**：RuntimeSelector 增加一层判断 | 🟢 低 | <1ms 决策时间 | 可忽略 |
| 6 | **维护成本**：MediaCrawlerRuntime 需要维护 3 种不同提取策略 | 🟡 中 | 配置驱动 + 启发式 + AI 辅助 | 分层设计，策略可插拔 |
| 7 | **未来扩展**：sites/ 不做 adapter.py 后如何应对极端复杂网站 | 🟡 中 | 适配能力受限 | Plugin Runtime 内置的 Heuristic 引擎兜底 |
| 8 | **迁移风险**：MediaCrawlerRuntime 重构会破坏现有 mediacrawler 功能 | 🟡 中 | 唯一真实采集引擎受影响 | 迁移过程中保持两种实现并存 |
| 9 | **集成风险**：PlaywrightRuntime 需要管理浏览器生命周期 | 🟡 中 | 内存泄漏、进程泄漏 | 统一 Cleanup 机制 |
| 10 | **数据安全**：Credential Manager 存储明文 Cookie | 🟡 中 | Cookie 泄露 | 文件权限控制（产品不涉及加密） |

### 9.2 兼容性策略

```
迁移过程中的兼容性保证：

1. sites/*/adapter.py 保留不动
   → 已配置的站点继续工作，零影响
   → 新站点使用 Plugin Runtime（无 adapter.py）

2. sites/*/main.py 保留不动
   → CLI 入口继续有效
   → 新增 cli/main.py 作为统一入口

3. plugin/ 基础设施保留不动
   → plugin/base.py, manager.py, registry.py 接口不变
   → 仅在内部新增 Runtime 逻辑

4. config/cookies.txt 保留不动
   → Credential Manager 兼容读取
   → 自动迁移到 config/credentials/

5. core/ 一个字不动
   → Core Freeze 绝对遵守
```

### 9.3 Phase 1（当前阶段）风险控制

Phase 1 只做三件事，不做任何代码修改：

| 动作 | 风险 | 控制 |
|------|------|------|
| 生成迁移方案文档 | 🟢 无 | 只写文件，不碰代码 |
| 标识哪些删除 | 🟢 无 | 只标记，不执行 |
| 设计最终目录结构 | 🟢 无 | 只输出文档，不新建目录 |

---

## 10. 最终目录结构

### 10.1 迁移完成后完整目录

```
universal_crawler/
│
├── core/                                   ★ 不可变引擎（冻结）
│   ├── __init__.py
│   ├── base_crawler.py                     # 保留（Legacy 兼容）
│   ├── http_client.py                      # 保留（MediaCrawler 可调用）
│   ├── anti_detect.py                      # 保留（Plugin Runtime 可调用）
│   └── storage.py                          # 保留（所有出口）
│
├── plugin/                                 ★★ Plugin Runtime（架构收敛核心）
│   ├── __init__.py
│   ├── base.py                             # BasePlugin ABC（保留）
│   ├── manager.py                          # PluginManager（保留）
│   ├── registry.py                         # PluginRegistry（保留）
│   ├── context.py                          # PluginContext（保留）
│   ├── result.py                           # PluginResult（保留）
│   ├── metadata.py                         # PluginMetadata（保留）
│   │
│   ├── runtime/                            ★★ 新增：Runtime 引擎整合
│   │   ├── __init__.py
│   │   ├── selector.py                     # RuntimeEngine 选择器
│   │   ├── config.py                       # Runtime 配置（Chromium路径等）
│   │   ├── mediacrawler/                   # ← MediaCrawlerRuntime（增强）
│   │   │   ├── __init__.py
│   │   │   ├── engine.py                   # 采集引擎（来自 mediacrawler/adapter.py）
│   │   │   ├── extractor.py                # 字段提取引擎（来自 _extract_field()）
│   │   │   └── paginator.py                # 翻页生成器（来自 paginate logic）
│   │   └── playwright/                     # ← PlaywrightRuntime（重建）
│   │       ├── __init__.py
│   │       ├── engine.py                   # 浏览器引擎（从各 adapter 提取）
│   │       ├── stealth.py                  # 统一防检测脚本
│   │       └── executor.py                 # page.evaluate() 执行器
│   │
│   ├── credential/                         ★★ 新增：凭证管理器
│   │   ├── __init__.py
│   │   ├── manager.py                      # CredentialManager
│   │   ├── models.py                       # Credential 数据模型
│   │   └── loader.py                       # Cookie 文件加载器
│   │
│   ├── market/                             # 插件市场（保留接口）
│   │   └── ...                             # 维持原状
│   │
│   └── document/                           # 文档处理（保留接口）
│       └── ...                             # 维持原状
│
├── sites/                                  ★ 配置存储（不再包含代码）
│   ├── template/                           # 模板（保留）
│   │   ├── site_config.yaml
│   │   └── fields.yaml
│   │
│   ├── douban/                             # Legacy（保留，含 adapter.py）
│   │   ├── adapter.py                      # ← 保留不动（向后兼容）
│   │   ├── fields.yaml
│   │   ├── site_config.yaml
│   │   └── main.py                         # ← 保留不动（向后兼容）
│   │
│   ├── douyin/                             # Legacy（保留，含 adapter.py）
│   │   ├── adapter.py                      # ← 保留不动
│   │   ├── fields.yaml
│   │   ├── site_config.yaml
│   │   └── main.py
│   │
│   ├── xiaohongshu/                        # Legacy（保留，含 adapter.py）
│   │   ├── adapter.py                      # ← 保留不动
│   │   ├── fields.yaml
│   │   ├── site_config.yaml
│   │   └── main.py
│   │
│   └── {新站点}/                          # ★ 新增站点：纯配置，无adapter
│       ├── site_config.yaml                # 含 plugin_type 字段
│       └── fields.yaml                     # 纯字段映射
│
├── command/                                # 命令行层（就绪，保留）
│   ├── parser.py
│   ├── validator.py
│   ├── dispatcher.py
│   ├── models.py
│   └── schema.py
│
├── workflow/                               # Workflow 层（就绪，保留）
│   ├── engine.py
│   ├── context.py
│   ├── dispatcher.py
│   ├── base.py
│   └── stubs.py                           # ← 后续 Milestone 替换为真实实现
│
├── understanding/                          # 理解层（就绪，保留）
│   ├── engine.py                          # ← 后续 Milestone 连接真实分类器
│   ├── classifier.py
│   ├── detectors.py
│   ├── models.py
│   └── adapters/
│       └── analyzer_adapter.py
│
├── cli/                                    # 统一入口（新建）
│   ├── __init__.py
│   └── main.py                             # python -m cli.main --site xxx
│
├── config/
│   ├── credentials/                        # ★★ 新增：统一凭证目录
│   │   └── .gitkeep
│   └── cookies.txt                         # 保留（自动迁移）
│
├── docs/                                   # 文档体系
│   ├── Product_Vision.md
│   ├── Architecture_Blueprint.md
│   ├── Integration_Report.md
│   ├── RC_Test_Report.md
│   └── Plugin_Runtime_Migration_Plan.md    # ← 本文档
│
├── selector/                               # 保留（后续增强）
├── site_config/                            # 保留（YAML 读写管理）
├── export/                                 # 保留（后续实现）
├── fullrun/                                # 保留（后续实现）
├── recovery/                               # 保留（后续实现）
├── execution/                              # 保留（后续实现）
├── auto_workflow/                          # 保留（后续实现）
├── task/                                   # 保留（后续实现）
├── mcp/                                    # 保留（后续实现）
├── session/                                # 保留
├── project/                                # 保留
├── ai/                                     # 保留
├── prompt/                                 # 保留
├── resource/                               # 保留
└── logs/
    └── captcha/
```

### 10.2 删除清单（Phase 2 执行）

以下目录和文件在 Phase 2 将被删除：

```
plugin/firecrawl/       ← 整个目录（adapter.py 81行，从未工作）
plugin/crawl4ai/        ← 整个目录（adapter.py 80行，从未工作）
plugin/selenium/        ← 整个目录（adapter.py 64行，从未工作）
plugin/browser_use/     ← 整个目录（adapter.py 80行，从未工作）
plugin/api/adapter.py   ← 仅 adapter.py（保留 base.py + models.py + registry.py）
plugin/playwright/adapter.py  ← 仅 adapter.py（plugin.py + capability.py 保留重建）
```

### 10.3 保留清单（Phase 1 确认不动）

```
sites/douban/adapter.py       ← 保留（历史适配，向后兼容）
sites/douyin/adapter.py       ← 保留（历史适配，向后兼容）
sites/xiaohongshu/adapter.py  ← 保留（刚刚创建，暂时留存）
sites/template/adapter.py     ← 保留（模板兜底）
sites/template/main.py        ← 保留（模板兜底）
```

---

## 11. 迁移路线图（Phase 2-5）

### Phase 1（当前 — 方案设计）

**目标**：完成迁移方案设计，不修改代码。

- [x] 扫描所有 adapter.py 和 Platform Runtime
- [x] 分类为 Temporary / Plugin / Delete / Retain / Migrate
- [x] 设计 MediaCrawlerRuntime
- [x] 设计 CredentialManager
- [x] 设计 PlaywrightRuntime
- [x] 设计 Migration Matrix
- [x] 评估风险
- [x] 输出最终目录结构
- [x] 输出本文档

### Phase 2（代码清理）

**目标**：删除空桩代码，清理虚假能力声明。

- [ ] 全局搜索引用确认：6 个空桩 Plugin 的调用点（预期 0）
- [ ] 删除 `plugin/firecrawl/` 整个目录
- [ ] 删除 `plugin/crawl4ai/` 整个目录
- [ ] 删除 `plugin/selenium/` 整个目录
- [ ] 删除 `plugin/browser_use/` 整个目录
- [ ] 删除 `plugin/api/adapter.py`
- [ ] 删除 `plugin/playwright/adapter.py`
- [ ] 更新 `plugin/__init__.py`（移除已删除模块的导入）
- [ ] 清理测试文件（1140 个测试需要更新引用）
- [ ] 全量测试验证（预期 1140 测试仍全部通过）

### Phase 3（Credential Manager）

**目标**：实现统一凭证管理。

- [ ] 新建 `plugin/credential/`
- [ ] 实现 `CredentialManager`
- [ ] 支持 JSON 格式 Cookie 加载
- [ ] 支持 key=value 格式 Cookie 加载
- [ ] 支持注入 Playwright context
- [ ] 支持 config/cookies.txt 自动迁移到 config/credentials/
- [ ] 测试：无 Cookie / 有效 Cookie / 过期 Cookie / 多域名
- [ ] 测试覆盖

### Phase 4（MediaCrawlerRuntime）

**目标**：将 mediacrawler adapter 夯实为默认 Runtime Engine。

- [ ] 新建 `plugin/runtime/`
- [ ] 新建 `plugin/runtime/mediacrawler/engine.py`
  - 从 `plugin/mediacrawler/adapter.py:_call_mediacrawler()` 迁移
  - 增强：支持 httpx（替代 requests）+ 超时策略
- [ ] 新建 `plugin/runtime/mediacrawler/extractor.py`
  - 从 `plugin/mediacrawler/adapter.py:_extract_field()` 迁移
  - 增强：扩展同义词库、支持中文字段名
- [ ] 新建 `plugin/runtime/mediacrawler/paginator.py`
  - 从 `core/base_crawler.py` 翻页逻辑参考
  - 支持 5 种翻页模式
- [ ] 新建 `plugin/runtime/selector.py`
  - 根据 site_config 选择 MediaCrawlerRuntime 或 PlaywrightRuntime
- [ ] 新建 `plugin/runtime/config.py`
  - 统一 Runtime 配置（Chromium 路径、超时、重试）
- [ ] 新建 `cli/main.py`
  - 统一 CLI 入口 `python -m cli.main --site xxx --mode debug`
  - 向后兼容：sites/*/main.py 保留
- [ ] 全量测试

### Phase 5（PlaywrightRuntime）

**目标**：从各 adapter 提取 Playwright 管理逻辑到统一 Runtime。

- [ ] 新建 `plugin/runtime/playwright/`
- [ ] 从 `sites/douyin/adapter.py` 提取：
  - 浏览器启动/关闭
  - STEALTH_JS
  - Cookie 注入
- [ ] 从 `sites/xiaohongshu/adapter.py` 提取：
  - 浏览器启动/关闭（与抖音去重）
  - STEALTH_JS（与抖音去重）
  - Cookie 注入（使用 CredentialManager）
  - page.evaluate() 执行器
- [ ] 新建 `plugin/runtime/playwright/stealth.py`
  - 统一防检测脚本
- [ ] 新建 `plugin/runtime/playwright/executor.py`
  - 统一 page.evaluate() 执行器
  - 支持各站点的自定义 JS 函数注册
- [ ] 测试：douyin 和 xiaohongshu 的现有适配器指向 PlaywrightRuntime
- [ ] 全量测试

### 迁移完成验证标准

```
✅ 6 个空桩 Plugin 已删除，plugin/ 目录减少 50% 文件量
✅ CredentialManager 可管理多域名 Cookie
✅ MediaCrawlerRuntime 可采集静态 HTML 页面
✅ PlaywrightRuntime 可管理浏览器会话
✅ 新增站点只需 site_config.yaml + fields.yaml
✅ 旧站点（douban/douyin/xiaohongshu）仍然可工作
✅ 命令行 python -m cli.main 可替代 python sites/*/main.py
✅ 1140 测试全部通过
✅ core/ 0 修改
```

---

## 附录 A：宪法 18 条检查清单

| # | 宪法条款 | 本方案是否合规 |
|---|---------|--------------|
| 1 | 自然语言至上 | ✅ 用户交互不变 |
| 2 | 用户决定 What，AI 决定 How | ✅ 所有技术细节收敛到 Runtime 内部 |
| 3 | 零代码承诺 | ✅ 新增不再需要 adapter.py |
| 4 | Core 永远不可变 | ✅ core/ 0 修改 |
| 5 | 配置驱动 | ✅ 适配新站点只增 YAML |
| 6 | Plugin 不允许修改 Core | ✅ Plugin Runtime 不碰 core/ |
| 7 | DSL 永远向后兼容 | ✅ DSL 不变 |
| 8 | DSL 数量不超过 10 条 | ✅ 维持 7 条 |
| 9 | Workflow 不可见 | ✅ Runtime 对 Workflow 透明 |
| 10 | AI 负责自动修正 | ✅（后续 Milestone 实现） |
| 11 | AI 不暴露技术细节 | ✅ Cookie 管理对用户不可见 |
| 12 | AI 不反问技术问题 | ✅ Runtime 选择对用户不可见 |
| 13 | 合规优先 | ✅ 不增加违规风险 |
| 14 | 存储规范固化 | ✅ 输出路径不变 |
| 15 | 复杂度向内部收敛 | ✅ Runtime 内部复杂度不扩散 |
| 16 | 能力向 Workflow 增加 | ✅（后续 Milestone 实现） |
| 17 | 每次交付必须有 Preview | ✅（后续 Milestone 实现） |
| 18 | 每次交付必须有可复现性 | ✅ 确定性 Runtime |

---

## 附录 B：项目灵魂三问自答

**问题一：用户需要说几句话才能用？**
依然是 1 句："新网站 xxx"。不改变 DSL，用户无感知。

**问题二：用户需要学到什么新知识？**
0。用户不需要知道什么是 Runtime、什么是 Plugin、什么是 Credential Manager。用户仍然只需要说"新网站 URL 字段：xxx"。

**问题三：AI 替用户省了多少事？**
省了 100% 的技术工作。迁移后，AI 不需要写 adapter.py，只需要填 YAML。用户也不需要导出 Cookie 到特定路径——AI 可以引导用户完成 Cookie 导出并通过 Credential Manager 自动管理。

---

> **本文档为 Universal Crawler Milestone 13（Plugin Runtime Consolidation Phase 1）的完整迁移方案。**
> **Phase 1 只输出文档，不修改任何代码。Phase 2-5 按计划分阶段执行。**
> **Core Freeze 绝对遵守。与 Product Vision.md 冲突时，以 Product Vision.md 为准。**
