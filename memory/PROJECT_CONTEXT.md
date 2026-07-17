# Project Summary

Universal Crawler 是一个配置驱动的通用数据采集框架。用户通过自然语言描述需求（"采集淘宝上卖得最好的 10 款手机"），AI 自动完成站点适配、选择器生成、反爬处理、数据导出全流程。目标用户是非技术人员，核心理念是「一句话拿到数据」。输出格式支持 JSON / CSV / Excel。

---

# Current Status

| 条目 | 值 |
|------|-----|
| **版本** | V1 Beta |
| **发布日期** | 2026-07-12 |
| **里程碑** | V1 Beta — 首个端到端运行时管道就绪 |
| **生产就绪度** | 81/100（评审评分） |
| **测试通过数** | 1175 / 100% |
| **核心冻结状态** | 已冻结 — 0 文件修改（41 个里程碑） |

**当前运行时**: 1 个端到端管道已运行（CLI → Workflow → MediaCrawler → Understanding → Selector → Export）。17 个桩代码未实现。仅 CSS 选择器策略可用。

---

# Current Architecture

## 执行路径

```
CLI  (command/parser.py + cli/interactive.py)
 ↓
Workflow  (workflow/dispatcher.py + workflow/engine.py + pipeline/pipeline.py)
 ↓
Plugin  (mediacrawler/adapter.py + understanding/engine.py + selector/strategies.py)
 ↓
Export  (export/engine.py → CSV / JSON / XLSX)
```

## 为什么这样分层

- **CLI 层**将用户自然语言解析为结构化指令，与后端完全解耦
- **Workflow 层**编排执行流程，不依赖任何具体网站
- **Plugin 层**提供可替换的采集能力（MediaCrawler / Playwright / Selenium 等），新增能力通过新增 Plugin 实现，不修改 Core
- **Export 层**将结果序列化为文件，与采集逻辑分离

---

# Current Principles

1. **Core Freeze** — core/ 目录一经交付永久冻结。新增能力只能通过 Plugin 或 Workflow 实现。
2. **WHAT 与 HOW 分离** — 用户描述 WHAT（要什么数据），AI 决定 HOW（怎么采）。
3. **Plugin 按能力增长，不按网站增长** — 新增站点只需配置 YAML，无需新建 Plugin。
4. **Workflow 不依赖具体网站** — Workflow 只编排流程，不包含任何站点逻辑。
5. **YAML 优先，代码兜底** — 90% 的适配通过 YAML 配置解决，adapter.py 仅作为最后手段。
6. **不创建第二运行时** — 所有采集走同一条执行路径，不存在两套独立的采集引擎。
7. **配置去重** — 相同配置不写两遍，翻页规则、字段映射、输出格式各只定义一次。
8. **信任 PROJECT_CONTEXT** — 当文档与代码冲突时，报告冲突，不做猜测。

---

# Current Capabilities

| 能力 | 状态 | 说明 |
|------|------|------|
| 自然语言 DSL | 已实现 | 7 种指令模式（parser.py） |
| Workflow 引擎 | 已实现 | 状态机 + 上下文管理 |
| MediaCrawler 采集 | 已实现 | HTTP 请求 + BS4 解析 |
| 页面理解 | 已实现 | 分类器 + 检测器 + PageKnowledge |
| CSS 选择器 | 已实现 | 基于 CSS 的字段提取 |
| 预览模式 | 已实现 | 抓取 2-3 条预览数据 |
| 导出 (CSV) | 已实现 | 写入文件 |
| 导出 (JSON) | 已实现 | 写入文件 |
| 导出 (XLSX) | 已实现 | 写入文件（需 openpyxl） |
| Plugin SDK | 已实现 | 注册 → 生命周期 → 运行时选择 |
| 恢复引擎 | 已实现 | 5 种策略评估 |
| 站点适配 | 已验证 | douban / douyin / bilibili / xiaohongshu |

---

# Known Limitations

| 限制 | 影响 | 模块 |
|------|------|------|
| FullRun workflow 未实现 | 无法执行全量采集 | workflow/stubs.py |
| 5 个外部插件适配器未连接 | 无法切换 Playwright/Selenium/Firecrawl/Crawl4AI/BrowserUse | plugin/*/ |
| ExecutionEngine step handler 为桩 | 执行步骤总是返回 SUCCESS | execution/engine.py |
| FullRun scheduler 返回假数据 | 全量进度不可靠 | fullrun/scheduler.py |
| 4 个选择器策略未实现 | 仅 CSS 可用，无 XPath/正则/属性/混合兜底 | selector/strategies.py |
| 5 个 workflow 类型为桩 | 仅 CreateSite 和 Debug 可运行 | workflow/stubs.py |
| HTTP 请求无缓存 | 相同 URL 重复请求 | plugin/mediacrawler/ |
| 页面重复抓取 | MediaCrawler 与 Understanding 各抓一次 | understanding/ + workflow/ |
| AI orchestrator 未连接真实 Provider | 智能决策能力受限 | ai/orchestrator/ |
| 导出无数据校验 | 脏数据可能产生无效文件 | export/formatter.py |
