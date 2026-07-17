# Universal Crawler — 架构蓝图（Architecture Blueprint）

> **版本**: V2（目标架构）
> **签发者**: 首席软件架构师
> **日期**: 2026-07-12
> **状态**: 永久生效，所有 V2 开发以此为准
> **遵守**: Product Vision · 项目宪法 18 条

---

## 目录

1. [当前架构分析](#1-当前架构分析)
2. [目标架构（V2）](#2-目标架构v2)
3. [系统分层](#3-系统分层)
4. [Command 模型](#4-command-模型)
5. [Workflow Engine](#5-workflow-engine)
6. [Page Understanding Engine](#6-page-understanding-engine)
7. [Plugin 架构](#7-plugin-架构)
8. [Context 系统](#8-context-系统)
9. [状态机](#9-状态机)
10. [Milestone 规划](#10-milestone-规划)

---

## 1. 当前架构分析

### 1.1 模块全景

当前系统由 5 个目录层构成，共约 15 个源文件：

```
universal_crawler/
├── .claude/commands/new_site.md   # Claude 斜杠命令
├── config/
│   └── cookies.txt                # Cookie 存储
├── core/                          ★ 不可变引擎
│   ├── base_crawler.py            # 抽象基类 + 生命周期编排
│   ├── http_client.py             # 智能 HTTP 客户端（httpx + Playwright）
│   ├── anti_detect.py             # 防检测中间件（UA轮换/延迟/VPN检测）
│   └── storage.py                 # 多后端存储（JSON/CSV/Excel）
├── shared/
│   ├── utils.py                   # YAML 加载工具
│   └── logger.py                  # 统一日志（彩色终端 + 文件滚动）
├── scripts/
│   └── analyzer.py                # DOM 结构分析器
├── sites/
│   ├── template/                  # 站点适配模板
│   │   ├── fields.yaml            # 字段映射配置
│   │   ├── site_config.yaml       # 站点配置
│   │   ├── adapter.py             # 自定义适配器兜底
│   │   └── main.py                # CLI 入口
│   ├── douban/                    # 豆瓣电影 Top250 适配
│   └── douyin/                    # 抖音搜索适配
├── docs/                          # 文档
└── logs/captcha/                  # 验证码证据
```

### 1.2 各模块职责

| 模块 | 职责 | 符合 Product Vision 的程度 |
|------|------|---------------------------|
| `core/base_crawler.py` | 定义采集器生命周期（init→fetch→parse→save），提供字段提取引擎（CSS/XPath/Regex/JSONPath）、翻页枚举（5种模式）、字段转换器 | ✅ Core 不可变原则已实现。字段提取引擎完美支持"配置驱动"理念 |
| `core/http_client.py` | 智能 HTTP 客户端，根据 js_render 自动切换 httpx / Playwright，验证码检测 + 证据保存 | ✅ 开箱即用符合"防封内置"理念。Playwright 切换对用户完全透明 |
| `core/anti_detect.py` | UA 轮换（21个UA）、随机延迟、VPN 出口 IP 检测 | ✅ 用户零配置，完全符合"AI 负责反爬"的边界 |
| `core/storage.py` | 三种格式写入（JSON/CSV/Excel），输出路径固定 `桌面/data/站点名/日期/` | ✅ 符合"存储规范固化"。路径不可自定义是优点 |
| `shared/utils.py` | YAML 加载 | ⚠️ 纯工具函数，职责明确，无需演进 |
| `shared/logger.py` | 彩色终端日志 + 文件滚动 | ⚠️ 内部工具，V2 应减少其使用——Workflow 不应输出内部日志给用户 |
| `scripts/analyzer.py` | Playwright 打开页面，递归遍历 DOM 打印树状图 | ❌ **违反 Product Vision 理念五**。Analyzer 输出 DOM 给用户看，而不是输出 Knowledge 给 AI。这是 V1 的过渡方案，V2 必须重构 |
| `sites/template/` | 站点适配模板，含 4 个文件和 2 个 YAML 配置 | ✅ 模板化设计良好。但 adapter.py 和 main.py 有重复代码，V2 应统一 |
| `sites/douban/adapter.py` | 豆瓣自定义解析（BS4 + 正则） | ✅ adapter 使用合理（CSS 不足以分离密集信息）|
| `sites/douyin/adapter.py` | 抖音纯 API 方案（Playwright + fetch） | ⚠️ 不走 Core 的标准生命周期，完全自建流程。这是 V1 的权宜之计 |
| `.claude/commands/new_site.md` | Claude 斜杠命令 | ⚠️ 目前是"AI 辅助"模式（AI 创建目录 + 用户运行 analyzer），不是"AI 自动"模式 |

### 1.3 符合 Product Vision 的方面

1. **Core 不可变已实施** — `core/` 标记为"绝对禁止修改"，项目宪法第 4 条在 CLAUDE.md 中已落地
2. **配置驱动已实施** — 90% 适配只需 YAML，douban 和 douyin 的 adapter 是合理的例外
3. **存储规范已固化** — 统一输出到 `桌面/data/站点名/日期/`
4. **防封内置** — UA 轮换、随机延迟、代理检测全线内置
5. **选择器优先级** — CSS > XPath > Regex > JSONPath 已实现
6. **对话式交互雏形** — `/new_site` 命令实现了"用户说需求→AI 创建目录→等待 analyzer"

### 1.4 需要演进的部分

1. **Analyzer 定位错误** — 当前输出给用户看（终端打印），V2 必须改为输出给 Workflow 使用（Page Knowledge）
2. **无 Workflow 层** — 当前 AI 只做"建目录 + 填占位符"，不做"自动分析→自动推断→自动 Debug→自动修正"。这是 V1 到 V2 的核心差距
3. **无 Context 系统** — 当前没有统一的任务上下文管理。Workflow 执行过程中间状态（站点名、字段、页码、选择器置信度等）全部散落在对话中
4. **无状态机** — 没有正式的站点生命周期管理。无法判断"这个站点是否已经 Preview 通过"
5. **无 Command 层** — 自然语言直接操作文件系统，没有经过统一的 Command → Intent → Workflow 管线
6. **douyin 不走标准生命周期** — 抖音适配器完全自建流程（Playwright 直接 session 管理），没有复用 `base_crawler` 的标准生命周期。V2 应抽象 Playwright session 管理到 Engine 层
7. **main.py 代码重复** — template/main.py、douban/main.py 都有几乎相同的 CLI 入口代码，V2 应该统一为一个入口点

---

## 2. 目标架构（V2）

### 2.1 设计原则

1. **Core 不增加一行代码** — V2 的所有新能力都构建在 `core/` 之上或之外，绝不修改 `core/` 中的任何文件
2. **Command 层隔离 DSL 与 Workflow** — 用户说自然语言 → Command 层解析为 Command 对象 → Workflow 层执行
3. **Workflow 层不可见** — 用户只看到 Preview 和最终文件，看不到 Workflow 的内部步骤
4. **Context 贯穿全流程** — 所有模块通过 Context 通信，不通过临时文件或参数传递
5. **Page Understanding 产出的不是 DOM 而是 Knowledge** — Analyzer 输出的结构化 Knowledge 直接喂给 Workflow 做决策

### 2.2 V2 目录树

```
universal_crawler/                          ← 项目根（不变）
│
├── docs/                                   ★ 新增：设计文档体系
│   ├── Product_Vision.md                   # 产品白皮书（已签发）
│   └── Architecture_Blueprint.md           # 架构蓝图（本文档）
│
├── core/                                   ★ Core 不可变（不增不减）
│   ├── __init__.py
│   ├── base_crawler.py                     # 抽象基类（冻结）
│   ├── http_client.py                      # 智能 HTTP 客户端（冻结）
│   ├── anti_detect.py                      # 防检测中间件（冻结）
│   └── storage.py                          # 多后端存储（冻结）
│
├── shared/                                 ★ 共享工具（冻结）
│   ├── utils.py                            # YAML 加载
│   └── logger.py                           # 统一日志
│
├── config/                                 ★ 全局配置（不变）
│   └── cookies.txt
│
├── sites/                                  ★ 站点适配（不变 + 新增策略配置）
│   ├── template/                           # 模板（不变，保持 V1 兼容）
│   ├── douban/                             # 豆瓣（不变）
│   └── douyin/                             # 抖音（不变，后续可优化）
│
├── command/                                ★★ 新增：Command 层
│   ├── __init__.py                         # 模块声明
│   ├── parser.py                           # 自然语言 → Command 解析器
│   ├── models.py                           # Command 数据模型
│   ├── validator.py                        # Command 合法性校验
│   └── dispatcher.py                       # Command → Workflow 分发器
│
├── workflow/                               ★★ 新增：Workflow 层
│   ├── __init__.py
│   ├── engine.py                           # Workflow Engine（调度器）
│   ├── context.py                          # Context 管理器
│   ├── create_site.py                      # Workflow 1：一键建站
│   ├── debug.py                            # Workflow 2：调试采集
│   ├── full_run.py                         # Workflow 3：全量采集
│   ├── change_keyword.py                   # Workflow 4：换词重采
│   ├── reanalyze.py                        # Workflow 5：增量更新
│   ├── rebuild.py                          # Workflow 6：完全重建
│   └── export.py                           # Workflow 7：格式转换
│
├── understanding/                          ★★ 新增：Page Understanding Engine
│   ├── __init__.py
│   ├── engine.py                           # Understanding Engine 入口
│   ├── knowledge.py                        # Page Knowledge 数据模型
│   ├── page_classifier.py                  # 页面类型分类器
│   ├── field_detector.py                   # 字段自动推断器
│   ├── pagination_detector.py              # 翻页方式检测器
│   ├── selector_inferrer.py                # 选择器自动生成器
│   └── layout_analyzer.py                  # 布局分析器（V2 基础版）
│
├── plugin/                                 ★★ 新增：Plugin 架构（V2 预留）
│   ├── __init__.py
│   ├── registry.py                         # Plugin 注册表
│   ├── base.py                             # Plugin 基类
│   └── loader.py                           # Plugin 加载器
│
├── cli/                                    ★★ 新增：统一命令行入口
│   ├── __init__.py
│   └── main.py                             # 统一 CLI 入口（替代各 sites/*/main.py）
│
├── mcp/                                    ★★ 新增：MCP 接口（V2 预留）
│   └── server.py                           # MCP Server
│
├── logs/
│   └── captcha/
│
└── .claude/
    └── commands/
        ├── new_site.md                     # 保留（向后兼容）
        └── workflow.md                     ★ 新增：V2 Unified Workflow 命令
```

### 2.3 模块间调用关系

```
用户（自然语言）
    │
    ▼
┌──────────────────────────────────────────────────────────────┐
│  .claude/commands/new_site.md 或 workflow.md                  │
│  （AI 解析自然语言 → 调用 command/parser.py）                  │
└───────────────────────┬──────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────┐
│  command/parser.py                                           │
│  自然语言 → Command 结构体                                   │
│  command/validator.py                                        │
│  合法性校验                                                   │
│  command/dispatcher.py                                       │
│  Command → Workflow Engine                                   │
└───────────────────────┬──────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────┐
│  workflow/engine.py                                          │
│  Workflow Engine                                             │
│  根据 Command 类型调度对应 Workflow                          │
│  管理 Context 生命周期                                       │
├───────────────────────┬──────────────────────────────────────┤
│                       │                                      │
│  ┌─────────────────┐ │  ┌────────────────────────────────┐  │
│  │ Workflow 1       │ │  │ Workflow 2-7                  │  │
│  │ CREATE_SITE      │ │  │ DEBUG / FULL_RUN / ...        │  │
│  │ 内部步骤：       │ │  │ 每个 Workflow 都               │  │
│  │  1. 解析         │ │  │  读取 Context                  │  │
│  │  2. 分析页面     │ │  │  操作 sites/ 目录              │  │
│  │  3. 推断选择器   │ │  │  调用 core/ 引擎               │  │
│  │  4. 填充配置     │ │  │  更新 Context 状态             │  │
│  │  5. 自动 Debug   │ │  └────────────────────────────────┘  │
│  │  6. 自动修正     │ │                                      │
│  │  7. 展示Preview  │ │                                      │
│  └────────┬─────────┘ │                                      │
│           │           │                                      │
└───────────┼───────────┴──────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────────────────────────┐
│  understanding/engine.py                                     │
│  Page Understanding Engine                                   │
│  调用 Playwright 分析页面                                    │
│  输出 Page Knowledge（而非 DOM）                              │
│  供 Workflow 做选择器推断、翻页判断、页面分类                 │
└──────────────────────────────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────────────────────────┐
│  core/（不可变引擎）                                           │
│  执行实际的 HTTP 请求、字段提取、数据存储                     │
│  Workflow 通过 Context 传递参数给 core/ 的 run()              │
└──────────────────────────────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────────────────────────┐
│  输出：桌面/data/站点名/日期/数据.扩展名                      │
└──────────────────────────────────────────────────────────────┘
```

### 2.4 V1 → V2 演进对照

| 维度 | V1（当前） | V2（目标） |
|------|-----------|-----------|
| Analyzer | 输出 DOM 给用户看 | 输出 Page Knowledge 给 Workflow |
| 站点创建 | AI 建目录 + 用户手动运行 analyzer | AI 全自动：建目录→分析→推断→Debug→修正 |
| 入口 | 每个站点有独立的 main.py | 统一 CLI 入口 `cli/main.py` |
| 状态管理 | 无（全在对话中） | Context 系统（持久化任务状态） |
| 修正机制 | 用户发现问题后反馈 | Workflow 自动修正回路（3 次重试） |
| 流程可见性 | AI 向用户输出中间步骤 | Workflow 对用户不可见 |
| Core 依赖 | 站点直接调用 core/ | Workflow 编排 core/，站点不直接接触 |
| 命令行 | `python sites/xxx/main.py --mode debug` | `python -m cli.main --site xxx --mode debug` |

---

## 3. 系统分层

### 3.1 六层架构

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 1: Interface Layer（接口层）                          │
│  职能：与外界通信的边界                                     │
│  组件：自然语言界面、CLI、MCP Server、Plugin API              │
│  用户可见范围：全部可见                                      │
├─────────────────────────────────────────────────────────────┤
│  Layer 2: Command Layer（命令层） ★★ 新增                    │
│  职能：自然语言 → Command 的解析与校验                       │
│  组件：Parser、Validator、Dispatcher                        │
│  用户可见范围：不可见（用户只看到自然语言输入和结果）          │
├─────────────────────────────────────────────────────────────┤
│  Layer 3: Workflow Layer（工作流层） ★★ 新增                 │
│  职能：编排完整的采集任务生命周期                            │
│  组件：Workflow Engine、Context Manager、7 个 Workflow       │
│  用户可见范围：不可见（用户只看到 Preview 和文件输出）         │
├─────────────────────────────────────────────────────────────┤
│  Layer 4: Understanding Layer（理解层） ★★ 新增              │
│  职能：分析页面、生成 Knowledge、推断选择器                   │
│  组件：Page Understanding Engine、Knowledge Model            │
│  用户可见范围：完全不可见                                    │
├─────────────────────────────────────────────────────────────┤
│  Layer 5: Engine Layer（引擎层）                             │
│  职能：执行 HTTP 请求、字段提取、数据存储                    │
│  组件：core/（不可变）                                       │
│  用户可见范围：完全不可见                                    │
├─────────────────────────────────────────────────────────────┤
│  Layer 6: Storage & Output Layer（存储输出层）               │
│  职能：数据持久化到本地文件                                  │
│  组件：storage.py、桌面/data/目录                            │
│  用户可见范围：输出路径可见，内部不可见                       │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 各层详细职责

#### Layer 1: Interface Layer

**职责**：
- 接收用户输入（自然语言、CLI 参数、MCP 请求）
- 将输入标准化后传递给 Command Layer
- 将输出格式化为用户可消费的形式（Preview 文本、文件路径）
- 提供 CLI 回退入口（当 AI 不可用时，用户可通过 `--mode` 直接调用 Engine）

**不能做什么**：
- 不能直接调用 Engine Layer 或 Understanding Layer
- 不能包含任何业务逻辑
- 不能修改 Context

**通信方式**：
- 输入：自然语言字符串 / CLI 参数 / MCP 请求体
- 输出：格式化字符串（Preview）/ 文件路径

---

#### Layer 2: Command Layer

**职责**：
- 解析自然语言为结构化 Command（Parser）
- 校验 Command 的合法性（Validator）
- 将 Command 派发给正确的 Workflow（Dispatcher）
- 处理缺失参数（设置默认值）

**不能做什么**：
- 不能执行任何采集操作
- 不能直接操作文件系统
- 不能修改 core/ 中的任何文件
- 不能包含理解页面逻辑

**通信方式**：
- 输入：接口层传递的解析后参数
- 输出：`Command` 结构体（包含 type、params、metadata）
- 内部：Parser → Validator → Dispatcher 顺序流水线

---

#### Layer 3: Workflow Layer

**职责**：
- 接收 Command 并执行对应 Workflow
- 管理 Context 生命周期（创建、读取、更新、销毁）
- 编排 Understanding Layer、Engine Layer 的调用顺序
- 实现自动修正回路（失败 → 重试 → 变更策略）
- 管理用户介入点（仅在置信度不足时）
- 生成 Preview 并等待用户确认

**不能做什么**：
- 不能直接操作文件系统（通过 Engine Layer 间接操作）
- 不能暴露内部步骤给用户
- 不能修改 core/ 中的任何文件
- 不能缓存页面数据（通过 Context 传递）

**通信方式**：
- 输入：Command 结构体
- 输出：Preview 数据 / 文件路径 / 错误信息
- 内部：调用 Understanding Layer → 调用 Engine Layer → 更新 Context

---

#### Layer 4: Understanding Layer

**职责**：
- 打开目标 URL 并分析页面
- 输出 Page Knowledge（页面类型、字段列表、翻页方式、选择器置信度）
- 推断字段与 DOM 节点的映射关系
- 检测翻页方式（URL 参数 / 点击下一页 / 滚动 / API）

**不能做什么**：
- 不能执行采集任务
- 不能修改站点配置
- 不能与用户交互

**通信方式**：
- 输入：URL + 用户期望字段列表
- 输出：`PageKnowledge` 结构体
- 调用：通过 Engine Layer 使用 Playwright 打开页面

---

#### Layer 5: Engine Layer

**职责**：
- 执行 HTTP 请求（httpx / Playwright）
- 执行字段提取（CSS / XPath / Regex / JSONPath）
- 管理翻页流程
- 检测并处理验证码
- 防反爬策略（UA 轮换、延迟、代理）

**不能做什么**：
- 不能修改自身代码（Core 不可变）
- 不能包含业务编排逻辑
- 不能理解页面语义

**通信方式**：
- 输入：配置字典 + URL
- 输出：原始 HTML / JSON 字符串
- 本层为纯技术层，不感知 Command、Workflow、Context

---

#### Layer 6: Storage & Output Layer

**职责**：
- 将结构化数据写入本地文件
- 管理输出目录结构（`桌面/data/站点名/日期/`）
- 支持三种格式（JSON / CSV / Excel）

**不能做什么**：
- 不能包含任何采集逻辑
- 不能修改数据内容（格式转换除外）
- 不能访问网络

**通信方式**：
- 输入：结构化数据列表 + 配置
- 输出：文件路径

---

### 3.3 层间通信协议

```
┌─────────┐    自然语言 / CLI / MCP      ┌─────────┐
│  User   │ ──────────────────────────▶  │  L1     │
│         │ ◀──────────────────────────  │  Interface │
└─────────┘    Preview / 文件路径         └────┬────┘
                                              │ 解析后参数
                                              ▼
                                         ┌─────────┐
                                         │  L2     │
                                         │  Command │
                                         └────┬────┘
                                              │ Command 结构体
                                              ▼
                                         ┌─────────┐
                                         │  L3     │
                                         │  Workflow│
                                         └──┬──┬───┘
                                            │  │
                          ┌─────────────────┘  └──────────────┐
                          ▼                                    ▼
                    ┌───────────┐                       ┌───────────┐
                    │  L4       │                       │  L5       │
                    │  Understanding│                   │  Engine   │
                    └─────┬─────┘                       └─────┬─────┘
                          │                                    │
                          └──────────┬─────────────────────────┘
                                     ▼
                              ┌───────────┐
                              │  L6       │
                              │  Storage  │
                              └───────────┘
```

**通信规则**：

1. **禁止跨层调用** — Layer N 只能调用 Layer N+1 或 Layer N-1（通过规定的接口）
2. **禁止反向依赖** — Layer N 不能依赖 Layer N-1（Engine 不能引用 Command）
3. **Context 贯穿** — Workflow Layer 创建的 Context 可传递到 Understanding、Engine 和 Storage，但传递的是数据（配置字段值），不是 Context 对象
4. **Command 只下不上** — Command 创建后向下传递，各层不向上返回 Command

---

## 4. Command 模型

### 4.1 为什么需要 Command

Product Vision 规定 DSL 永远固定 7 条指令。但 DSL 指令不能直接作为系统调用的参数——因为：
- 自然语言有歧义（"重新分析" vs "重新生成"在自然语言中容易混淆）
- DSL 指令可以有多种自然语言表达（"预览一下"、"看看数据"、"debug 模式"都是 `DEBUG`）
- Workflow 需要一个无歧义的、结构化的输入

所以设计了 Command 模型——**DSL 指令的规范化表示**。

### 4.2 Command 结构

每个 Command 包含以下字段：

```
Command {
    id:          string        # 唯一标识（如 "cmd_20260712_001"）
    type:        CommandType   # 枚举：7 种之一
    origin:      string        # 原始用户输入（自然语言原文）
    params: {
        site_name:      string           # 站点名
        url:            string           # 入口 URL
        fields:         string[]         # 字段列表
        keyword:        string           # 搜索关键词
        output_format:  "csv"|"json"|"excel"   # 输出格式
        site_path:      string           # sites/ 下的路径（已有站点时）
    }
    timestamp:   datetime      # 创建时间
    source:      "nl"|"cli"|"mcp"   # 来源
}
```

### 4.3 CommandType 枚举

| CommandType | 对应 DSL | 必填参数 | 可选参数 |
|---|---|---|---|
| `CREATE_SITE` | "新网站..." | url, fields | site_name, output_format |
| `DEBUG` | "预览..." | site_path | — |
| `FULL_RUN` | "全量..." | site_path | — |
| `CHANGE_KEYWORD` | "...换关键词：..." | site_path, keyword | — |
| `REANALYZE` | "重新分析..." | site_path | — |
| `REBUILD` | "重新生成..." | site_path | — |
| `EXPORT` | "...导出..." | site_path, output_format | — |

### 4.4 Command 生命周期

```
                   ┌──────────┐
                   │  PARSING  │  ← 自然语言正在被解析为 Command
                   └─────┬────┘
                         │ 解析成功
                         ▼
                   ┌──────────┐
                   │  VALID    │  ← Command 已通过合法性校验
                   └─────┬────┘
                         │ 校验通过
                         ▼
                   ┌──────────┐
                   │  DISPATCHED│  ← 已派发给 Workflow Engine
                   └─────┬────┘
                         │ 开始执行
                         ▼
                   ┌──────────┐
                   │  RUNNING  │  ← Workflow 正在执行
                   └─────┬────┘
                         │ 执行完成
                         ▼
                   ┌──────────┐
                   │  COMPLETED│  ← 完成（成功或失败）
                   └──────────┘
```

### 4.5 Command 流转

```
用户说"新网站 淘宝 https://taobao.com/search?q=手机 字段：标题、价格"
    │
    ▼
Parser 解析：
    type: CREATE_SITE
    params:
        url: "https://taobao.com/search?q=手机"
        fields: ["标题", "价格"]
        site_name: "淘宝"
        output_format: "csv"       ← 自动补全默认值
    │
    ▼
Validator 校验：
    ✓ URL 格式合法
    ✓ 至少 1 个字段
    ✓ 站点名不重复
    │
    ▼
Dispatcher 派发：
    → workflow.engine.dispatch(CREATE_SITE, params)
    │
    ▼
Workflow Engine 执行 CREATE_SITE:
    1. 创建 Context → 存入 params
    2. 调用 Understanding Engine 分析页面
    3. ...（Workflow 内部步骤）...
```

### 4.6 Workflow 为什么只认识 Command

因为 Workflow 是一个**无状态执行器**。它不关心用户的输入是"帮我搞个淘宝采集"还是"新网站淘宝"，也不关心输入来自聊天还是 CLI。Workflow 只关心：

```
我收到一个 Command：
    type = CREATE_SITE
    params.url = "https://taobao.com/search?q=手机"
    params.fields = ["标题", "价格"]

现在开始执行我的流程。
```

这种设计的优势：
1. **接口统一** — 无论是自然语言、CLI 还是 MCP，全部归一为 Command
2. **可测试** — Command 可以用 JSON 构造，不依赖自然语言解析
3. **可重放** — 记录 Command 可以重放整个 Workflow
4. **可审计** — 每次执行都能追溯到原始用户输入

---

## 5. Workflow Engine

### 5.1 职责

Workflow Engine 是 V2 架构的核心。它负责：
1. **接收 Command** — 从 Dispatcher 获取已校验的 Command
2. **调度 Workflow** — 根据 Command.type 路由到对应的 Workflow 实现
3. **管理 Context** — 创建、维护、持久化任务执行上下文
4. **编排步骤** — 按 Product Vision 中定义的流程执行每个步骤
5. **自动修正** — 当步骤失败时自动重试和调整策略
6. **用户介入点管理** — 仅在必要时向用户提问，提供有限选项

### 5.2 Workflow 如何调度

```
Dispatcher 传入 Command
    │
    ▼
Engine.route(Command):
    match command.type:
        CREATE_SITE      → CreateSiteWorkflow
        DEBUG            → DebugWorkflow
        FULL_RUN         → FullRunWorkflow
        CHANGE_KEYWORD   → ChangeKeywordWorkflow
        REANALYZE        → ReanalyzeWorkflow
        REBUILD          → RebuildWorkflow
        EXPORT           → ExportWorkflow
    │
    ▼
Engine 创建 Context:
    { command_id, site_name, status: "running", step: 0, ... }
    │
    ▼
Engine 调用对应 Workflow:
    workflow.run(context)
    │
    ▼
Workflow 执行流程步骤，每一步：
    1. 更新 Context.step
    2. 调用 Understanding Layer 或 Engine Layer
    3. 检查结果 → 成功则继续，失败则自动修正
    │
    ▼
Workflow 完成后：
    Engine 更新 Context.status = "completed" | "failed" | "awaiting_user"
```

### 5.3 Workflow 如何自动分析页面

```
Workflow 调用 Understanding Engine:

1. Workflow 传递 URL → Understanding Engine

2. Understanding Engine:
   a. 使用 Playwright 打开页面（通过 Engine Layer 的 http_client）
   b. 提取 DOM 结构树
   c. 提取可视文本和布局信息
   d. 分类页面类型（列表页 / 详情页 / 搜索页 / API 数据）
   e. 检测翻页方式（URL 参数规律 / "下一页"按钮 / 滚动触发 / API 分页参数）
   f. 输出 PageKnowledge

3. Workflow 接收 PageKnowledge，不做任何修改

4. Workflow 将 PageKnowledge 存入 Context
```

### 5.4 Workflow 如何自动生成 Selector

```
Workflow 收到 PageKnowledge 后：

1. 对于用户期望的每个字段（如"标题"、"价格"）：
    a. 在 PageKnowledge.fields[] 中查找语义匹配
       匹配策略：
         - 字段名匹配（"价格" ↔ "price"、"¥6999"）
         - 位置匹配（标题通常在页面顶部 h1）
         - 格式匹配（价格通常带 ¥/$/元 符号）
         - 属性匹配（CSS class 含 "price"、"title" 等关键词）
    b. 为每个匹配计算置信度分数（0.0 - 1.0）
    c. 选择置信度最高的选择器
    d. 如果最高置信度 < 阈值（如 0.6），记录为"存疑"

2. 输出 SelectorProposal[]：
    [
        { field: "标题", selector: "h1.product-title", type: "css", confidence: 0.92 },
        { field: "价格", selector: "span.price", type: "css", confidence: 0.88 },
        { field: "店铺名", selector: "", type: "css", confidence: 0.12 }  // 存疑
    ]

3. Workflow 将 SelectorProposal 写入 fields.yaml

4. 如果存在存疑字段（confidence < 0.6）：
    a. 尝试其他策略（XPath / 正则 / JSONPath）
    b. 如果所有策略 < 0.6，将此字段标记为"待修正"

5. 只有当所有策略都失败时，Workflow 才考虑询问用户
```

### 5.5 Workflow 如何自动 Debug

```
Config 填充完毕后，Workflow 自动执行 Debug:

1. Workflow 调用 Engine Layer 执行采集：
    mode = "debug"（仅 2 条）
    site_path = Context.site_path
    config = Context.config（刚生成的配置）

2. Engine Layer 执行：
    a. 发起 HTTP 请求 → 获取 HTML
    b. 应用选择器 → 提取字段值
    c. 返回 [{标题: "iPhone 15", 价格: "¥6999.00"}, {标题: "iPhone 14", 价格: ""}]

3. Workflow 验证 Debug 结果：
    a. 检查每条记录是否全部字段都有值
    b. 计算字段填充率（字段非空的比例）
    c. 检查字段值格式是否合理（价格字段应该含数字）
```

### 5.6 Workflow 如何自动修正

```
如果 Debug 结果不理想（如价格字段为空）：

1. Workflow 进入自动修正回路（最多 3 次）：

   第 1 次修正：
    → 分析空值字段的特征（价格字段在页面上可能有多个候选）
    → 尝试不同的选择器变体（span.price → .price → div.price-area span）
    → 重新 Debug → 检查填充率
    → 如果 OK → 退出修正回路

   第 2 次修正（如果第 1 次失败）：
    → 切换到 XPath 策略
    → 重新 Debug → 检查填充率
    → 如果 OK → 退出修正回路

   第 3 次修正（如果第 2 次失败）：
    → 切换到正则策略（如 r"¥(\d+\.?\d*)"）
    → 重新 Debug → 检查填充率
    → 如果 OK → 退出修正回路

2. 如果全部修正失败：
    a. Workflow 将此字段标记为"需要用户帮助"
    b. 展示 Preview 时向用户说明："价格字段未能自动识别，请确认页面上哪个位置是价格？"
```

### 5.7 Workflow 在什么情况下停止

```
Workflow 停止条件（任一满足即停止）：

1. 正常完成 — 所有步骤执行完毕，字段填充率 > 95%
2. 用户取消 — 用户看了 Preview 后说"不要了"
3. 修正耗尽 — 3 次自动修正均失败
4. 验证码卡住 — 检测到验证码且用户未处理
5. 不可恢复错误 — 页面 404、网站封锁、URL 无效

停止时：
   ✅ 已保存的数据不丢弃
   ✅ Context 保留当前状态（可从中断处恢复）
   ✅ 向用户展示已完成的进度
```

### 5.8 什么时候询问用户

```
询问用户的唯一条件：

AI 置信度低于阈值（< 0.6）AND 所有自动策略均已尝试过。

允许的提问场景（仅此 3 种）：

场景 1：翻页方式不确定
    "这个页面看起来有两种翻页方式，请确认：
     A. 点击'下一页'按钮翻页
     B. 滚动到底部自动加载更多"
     → 用户选择后，Workflow 继续

场景 2：字段歧义
    "页面上找到了多个价格：
     原价 ¥9999.00 和 折扣价 ¥6999.00
     您需要哪个？"
     → 用户选择后，Workflow 继续

场景 3：字段缺失（全自动策略失败后）
    "标题和价格已自动识别，但'店铺名'未能自动找到。
     请问店铺名在页面上的什么位置？
     （您可以描述一下在页面上哪里可以看到店铺名）"
     → 用户描述后，Workflow 重新分析

禁止的提问：
   ✗ "你想用什么选择器类型？"         ← 违反宪法第 12 条
   ✗ "翻页参数是 page 还是 p？"       ← 违反宪法第 12 条
   ✗ "要不要启用 JS 渲染？"           ← 违反宪法第 12 条
   ✗ "请运行 analyzer.py 并贴结果"    ← 违反产品理念（V2 不再需要）
```

### 5.9 Workflow 如何保持对用户不可见

```
实现"Workflow 不可见"的具体措施：

1. 所有日志输出到文件（logs/），不打印到终端
2. 终端只展示：
   - 输入后的即时确认（"好的，正在为您采集..."）
   - Preview 数据（结构化的表格/列表）
   - 最终文件路径
3. 错误信息用自然语言包装：
   - ❌ "CSS select 返回 None"  →  ✅ "这个字段暂时没找到，我换个方式试试"
   - ❌ "HTTP 429 Too Many Requests"  →  ✅ "对方服务器有点忙，稍等一下再试试"
4. 修正过程完全不输出：
   - ❌ "第 1 次修正：尝试 span.price... 失败"  →  沉默修正
   - 只输出最终结果
5. 进度用自然语言一句话描述：
   - "正在分析页面结构..."
   - "正在提取数据..."
   - "数据已准备好！"
```

---

## 6. Page Understanding Engine

### 6.1 重新定义 Analyzer

Product Vision 要求：**Analyzer 输出 Knowledge，而不是 DOM。**

V1 的 `scripts/analyzer.py` 输出的是 DOM 树给用户看：

```
📄 页面 DOM 结构树：
html
└── body
    ├── div#app
    │   ├── h1.product-title  (文本: "iPhone 15 Pro Max")
    │   └── span.price        (文本: "¥6999.00")
```

V2 的 `understanding/engine.py` 输出的是 Page Knowledge 给 Workflow 使用：

```json
{
    "page_type": "search_result_list",
    "confidence": 0.95,
    "pagination": {
        "type": "url_params",
        "param_name": "page",
        "pattern": "page={n}",
        "confidence": 0.88
    },
    "fields": [
        {"name": "标题", "selector": "h1.product-title", "type": "css", "confidence": 0.92},
        {"name": "价格", "selector": "span.price::text", "type": "css", "confidence": 0.88}
    ],
    "total_estimate": 100,
    "items_per_page": 20,
    "requires_js": false
}
```

### 6.2 Knowledge 模型

Page Knowledge 是 Understanding Engine 的完整输出模型：

```
PageKnowledge {
    // ==========================================
    // 1. 页面类型（page_type）
    // ==========================================
    page_type: PageType          // 枚举
    page_type_confidence: float   // 0.0 - 1.0

    // ==========================================
    // 2. 列表识别（list_recognition）
    // ==========================================
    has_list: boolean             // 是否存在列表结构
    item_selector: string         // 列表项容器选择器
    item_count: int               // 可见列表项数量
    total_estimate: int           // 总条目估计值（如有翻页）
    list_type: ListType           // 枚举：grid / list / card / table

    // ==========================================
    // 3. 字段识别（field_detection）
    // ==========================================
    detected_fields: FieldInfo[]
    // FieldInfo 结构：
    // {
    //     semantic_name: string,        // 语义名称（如"标题"、"价格"）
    //     selector: string,             // 建议的选择器
    //     selector_type: "css"|"xpath"|"regex"|"jsonpath",
    //     confidence: float,            // 匹配置信度
    //     sample_value: string,         // 示例值（如"¥6999.00"）
    //     data_type: "text"|"number"|"price"|"date"|"image"|"link",
    //     attributes: string[],         // 关联的 HTML 属性（href, src, data-id）
    //     position_hint: { row, col }   // 在列表中的位置提示
    // }

    // ==========================================
    // 4. 翻页识别（pagination_detection）
    // ==========================================
    pagination: PaginationInfo
    // PaginationInfo 结构：
    // {
    //     type: "url_params"|"url_pattern"|"click_next"|"scroll"|"api_offset"|"none",
    //     confidence: float,
    //     param_name: string,           // URL 参数名
    //     pattern: string,              // URL 模板
    //     max_pages: int,               // 估计最大页数
    //     next_button_selector: string, // "下一页"按钮选择器
    //     api_endpoint: string,         // API 端点（如果适用）
    //     api_params: dict,             // API 参数
    // }

    // ==========================================
    // 5. 资源识别（resource_detection）
    // ==========================================
    resources: ResourceInfo[]
    // ResourceInfo 结构：
    // {
    //     type: "script"|"api"|"iframe"|"image",
    //     url: string,
    //     purpose: string,              // 资源用途
    //     data_format: "json"|"html"|"protobuf",
    // }

    // ==========================================
    // 6. 链接识别（link_detection）
    // ==========================================
    links: LinkInfo[]
    // LinkInfo 结构：
    // {
    //     pattern: string,              // URL 模式（如 "/detail/{id}"）
    //     count: int,                   // 出现次数
    //     sample: string,               // 示例链接
    //     leads_to: "detail"|"category"|"other",
    // }

    // ==========================================
    // 7. 页面特征（page_features）
    // ==========================================
    requires_js: boolean          // 是否需要 JS 渲染
    requires_login: boolean       // 是否需要登录
    has_captcha_risk: boolean     // 是否有验证码风险
    encoding: string              // 字符编码（UTF-8 / GBK / ...）
    technology: "spa"|"ssr"|"static"|"amp"   // 技术栈
}
```

### 6.3 页面类型枚举（PageType）

| PageType | 说明 | 示例 |
|---|---|---|
| `search_result_list` | 搜索结果列表 | 淘宝搜索、百度搜索 |
| `category_list` | 分类列表页 | 京东分类、知乎话题 |
| `detail_page` | 详情页 | 商品详情、文章内容 |
| `rank_list` | 排行榜 | 豆瓣Top250、App Store排行 |
| `feed_stream` | 信息流 | 抖音推荐、微博时间线 |
| `gallery` | 图库/卡片 | Pinterest、花瓣 |
| `table_data` | 表格数据 | 股票行情、统计报表 |
| `api_response` | 纯 API 响应 | JSON 数据接口 |
| `unknown` | 未识别 | 兜底 |

### 6.4 Knowledge 如何提供给 Workflow

```
Understanding Engine 的输出 → PageKnowledge 结构体

Workflow 在其步骤中调用 Understanding Engine：

1. Workflow 创建 → 需要分析页面
    │
    ▼
2. Workflow 调用：knowledge = understanding.engine.analyze(url, user_fields)
    │
    ▼
3. Understanding Engine：
    a. Playwright 加载页面
    b. 提取 DOM + 布局 + 文本
    c. 分类页面类型
    d. 检测列表结构
    e. 推断字段映射
    f. 检测翻页方式
    g. 组装 PageKnowledge
    │
    ▼
4. Workflow 接收 PageKnowledge
    │
    ▼
5. Workflow 使用 PageKnowledge：
    a. page_type → 决定策略（列表页走 item_selector，详情页整页一条）
    b. detected_fields → 填充 fields.yaml
    c. pagination → 填充 site_config.yaml pagination
    d. requires_js → 填充 site_config.yaml js_render
    e. item_selector → 填充 site_config.yaml item_selector
    │
    ▼
6. Workflow 将所有配置存入 Context
```

### 6.5 V2 Understanding Engine 能力边界

V2 的 Understanding Engine 专注于**基于 DOM 结构的推断**，不包含视觉分析、自然语言理解页面内容等高级能力。

| 能力 | V2 | V3+ |
|------|-----|-----|
| DOM 结构分析 | ✅ | ✅ |
| 选择器自动生成 | ✅ | ✅ |
| 翻页方式检测 | ✅ | ✅ |
| 页面类型分类 | ✅（基础规则） | ✅（ML 模型） |
| 字段语义匹配 | ✅（关键词 + 位置） | ✅（NLP + 视觉） |
| 视觉布局分析 | ❌ | ✅ |
| 自适应更新（网站改版） | ❌ | ✅ |
| 详情页-列表页关系 | ❌ | ✅ |

---

## 7. Plugin 架构

### 7.1 为什么需要 Plugin

Product Vision 的 V5 路线图明确提出了 Plugin 生态。但 Plugin 架构需要从 V2 开始预留，否则 V5 时无法低成本接入。

Plugin 解决的问题：
1. **社区共享** — 用户 A 适配了"淘宝商品采集"，可以导出为 Plugin 给用户 B 直接用
2. **复用** — 同一网站的不同页面（列表页 + 详情页）可以作为不同的 Plugin
3. **隔离** — Plugin 与 Core 严格隔离，确保 Core 不可变
4. **标准化** — 所有 Plugin 遵循同一套接口，Workflow 可以统一调度

### 7.2 Plugin 与 Core 的隔离

```
Core 不可变层（禁止修改）：
├── core/base_crawler.py        ← 冻结的基类
├── core/http_client.py         ← 冻结的客户端
├── core/anti_detect.py         ← 冻结的防检测
└── core/storage.py             ← 冻结的存储

Plugin 层（可扩展）：
├── plugin/registry.py          ← Plugin 注册表（新增不修改 Core）
├── plugin/base.py              ← Plugin 基类（新增不修改 Core）
├── plugin/loader.py            ← Plugin 加载器（新增不修改 Core）
└── sites/xxx/adapter.py        ← 具体 Plugin（通过基类继承 Core）

隔离规则：
┌─────────────────────────────────────────────────┐
│  Plugin 可以做的事情：                             │
│  ✓ 继承 BasePlugin（plugin/base.py 定义）         │
│  ✓ 调用 core/ 的公共方法（如 _do_fetch、save_data）│
│  ✓ 添加自己的依赖（在 requirements.txt 中）        │
│  ✓ 定义自己的辅助函数                              │
├─────────────────────────────────────────────────┤
│  Plugin 不可以做的事情：                           │
│  ✗ 修改 core/ 中的任何文件                        │
│  ✗ 修改其他 Plugin 的文件                         │
│  ✗ 修改 plugin/ 中的文件                         │
│  ✗ 访问其他 Plugin 的内部状态                    │
└─────────────────────────────────────────────────┘
```

### 7.3 Plugin 如何注册

```
Plugin 注册流程：

1. 用户或社区开发了一个 Plugin（如 sites/taobao/）

2. 用户在 Plugin 根目录创建 plugin.yaml：
    ---
    plugin:
      name: "taobao"
      version: "1.0.0"
      author: "community_user"
      description: "淘宝商品搜索采集"
      entry: "adapter.SiteAdapter"
      fields: ["标题", "价格", "月销量", "店铺名"]
      site_domain: "taobao.com"
      compatible: [">=2.0.0"]
    ---

3. 运行注册命令：
    python -m plugin.register sites/taobao/

4. Plugin Registry 将信息存储到 plugin/index.json：
    {
        "taobao": {
            "version": "1.0.0",
            "path": "sites/taobao/",
            "entry": "adapter.SiteAdapter",
            "fields": ["标题", "价格", "月销量", "店铺名"],
            "status": "active"
        }
    }

5. Workflow 通过 Registry 发现可用的 Plugin：
    → 用户说"新网站 淘宝..."
    → Workflow 检查 Registry 是否有 taobao Plugin
    → 如果有 → 直接使用，跳过建站流程
    → 如果没有 → 执行完整 CREATE_SITE Workflow
```

### 7.4 Workflow 如何调用 Plugin

```
Workflow 调用 Plugin 有两种模式：

模式 A：Plugin 已注册（复用）
    1. Workflow 收到 CREATE_SITE Command
    2. Workflow 检查 Registry → 发现 taobao Plugin
    3. Workflow 使用 Plugin 的适配器（跳过页面理解和选择器推断）
    4. 直接执行 Debug → 展示 Preview
    5. 用户确认 → 全量采集

模式 B：Plugin 未注册（新建）
    1. Workflow 收到 CREATE_SITE Command
    2. Workflow 检查 Registry → 未找到
    3. Workflow 执行完整建站流程（Understanding → 推断 → Debug → 修正）
    4. 完成后 Workflow 可选：是否将新站点注册为 Plugin？
    5. 如果用户同意 → 生成 plugin.yaml → 注册

模式 C：Plugin 版本更新
    1. Workflow 收到 REANALYZE Command
    2. Workflow 检测到 Plugin 版本低于最新
    3. Workflow 询问用户是否更新
    4. 用户同意 → 重新分析 → 更新 Plugin 配置
```

### 7.5 为什么 MediaCrawler 不需要修改 Core

```
假设未来需要适配一个完全不同的数据源类型（如微信小程序、移动 App API）。

MediaCrawler 是一个 Plugin，而不是 Core 的扩展。
它通过以下机制实现对 Core 的零修改：

Plugin 基类（plugin/base.py）定义：
    class BasePlugin:
        async def execute(self, context: dict) -> list[dict]:
            """Plugin 的核心执行方法"""
            raise NotImplementedError

        async def validate(self, context: dict) -> bool:
            """校验配置是否有效"""
            ...

        def get_metadata(self) -> dict:
            """返回 Plugin 元信息"""
            ...

MediaCrawler Plugin 实现：
    class WechatMiniProgramPlugin(BasePlugin):
        async def execute(self, context):
            # 使用自己的微信 API 客户端
            # 不依赖 core/http_client.py
            # 但可以使用 core/storage.py 保存数据
            ...

        def get_metadata(self):
            return {
                "type": "mobile_app",      // 不是 web_site
                "protocol": "wechat_mars",  // 微信私有协议
                "requires": ["wechat_session"],
            }

关键点：
    - MediaCrawler 不继承 BaseCrawler（不需要 HTTP 请求引擎）
    - MediaCrawler 继承 BasePlugin（通用的执行接口）
    - MediaCrawler 可以选择性地使用 core/storage.py
    - MediaCrawler 通过 Plugin Registry 注册，Workflow 统一调度
    - Core 不需要知道 MediaCrawler 的存在

结果：Core 零修改，零感知。
```

---

## 8. Context 系统

### 8.1 为什么需要 Context

没有 Context 时的问题：

| 问题 | 表现 | 后果 |
|------|------|------|
| 任务状态丢失 | AI 不记得当前站点到了哪一步 | 重复建站、重复分析 |
| 信息分散 | 站点名在对话中，字段在代码里，输出格式在配置里 | Workflow 无法统一管理 |
| 无恢复能力 | 中间步骤出错（如网络断开） | 所有进度丢失，从头再来 |
| 跨会话困难 | 上次的 Preview 结果只有用户记得 | AI 每次都要重新分析 |
| 不可审计 | 谁在什么时候采集了什么 | 无法追溯数据来源 |

Context 系统解决以上所有问题。

### 8.2 Context 模型

```
Context {
    // ==========================================
    // 1. 任务标识
    // ==========================================
    context_id: string           // 唯一标识（如 "ctx_20260712_taobao_001"）
    session_id: string           // 关联的会话 ID

    // ==========================================
    // 2. 当前站点（current_site）
    // ==========================================
    site: {
        name: string,            // 站点中文名
        site_path: string,       // sites/ 下的路径
        domain: string,          // 域名
        entry_url: string,       // 入口 URL
        status: SiteStatus,      // 当前状态（见第 9 章状态机）
        version: int,            // 站点配置版本号
        created_at: datetime,
        last_modified: datetime,
    }

    // ==========================================
    // 3. 当前任务（current_task）
    // ==========================================
    task: {
        command_type: CommandType,  // 当前执行的 Command 类型
        command_id: string,         // 关联的 Command ID
        mode: "debug"|"full",       // 当前模式
        keyword: string|null,       // 搜索关键词
        started_at: datetime,
        status: "running"|"paused"|"completed"|"failed",
        current_step: int,          // 当前执行到的步骤号
        total_steps: int,           // 总步骤数
        error_count: int,           // 已发生错误次数
        retry_count: int,           // 当前步骤已重试次数
    }

    // ==========================================
    // 4. 字段配置（fields）
    // ==========================================
    fields: {
        user_requested: string[],   // 用户要求的字段名列表
        configured: FieldConfig[],  // 已配置的字段详细信息
        // FieldConfig: {
        //     name: string,
        //     selector: string,
        //     selector_type: "css"|"xpath"|"regex"|"jsonpath",
        //     confidence: float,
        //     sample_value: string,
        //     status: "pending"|"verified"|"failed"|"user_help",
        // }
        fill_rate: float,           // 字段填充率（0.0 - 1.0）
    }

    // ==========================================
    // 5. 站点配置（resources/config）
    // ==========================================
    config: {
        site_config: {              // site_config.yaml 的内容
            name: string,
            entry_url: string,
            js_render: boolean,
            pagination: PaginationConfig,
            delay_range: [float, float],
            output: { format: string },
            item_selector: string,
        },
        fields_yaml: dict,          // fields.yaml 的内容
        output_format: "csv"|"json"|"excel",
    }

    // ==========================================
    // 6. 输出信息（output）
    // ==========================================
    output: {
        preview_data: list[dict],     // Preview 数据（最多 2 条）
        full_data_path: string|null,  // 全量采集文件路径
        total_count: int,             // 采集总条数
        output_format: string,
        generated_at: datetime|null,
    }

    // ==========================================
    // 7. Workflow 执行记录（workflow_log）
    // ==========================================
    workflow_log: WorkflowStep[]
    // WorkflowStep: {
    //     step_number: int,
    //     step_name: string,
    //     status: "success"|"failed"|"retrying"|"skipped",
    //     started_at: datetime,
    //     completed_at: datetime|null,
    //     error: string|null,
    //     retries: int,
    // }
}
```

### 8.3 Context 生命周期

```
Context 从创建到销毁的完整生命周期：

创建（Creation）
    ↑ 触发：Parser 成功解析 Command
    ↑ 创建者：Workflow Engine
    ↑ 初始化：从 Command 提取 site_name、url、fields
    ↑ 状态：site.status = "NEW"

活跃（Active）
    ↑ Workflow 执行过程中持续更新 Context
    ↑ 每次步骤结束 → 更新 task.current_step
    ↑ 每次出错 → 更新 task.retry_count + workflow_log
    ↑ 每次用户交互 → 更新对应字段

暂停（Paused）
    ↑ 触发：用户离开、验证码等待、网络错误
    ↑ 保持：Context 完整保留，可从暂停处恢复
    ↑ 持久化：写入 file

完成（Completed）
    ↑ 触发：Workflow 执行完毕
    ↑ 保存：output 字段写入最终结果
    ↑ 归档：Context 移动到 history/ 目录

归档（Archived）
    ↑ 触发：采集完成后的某个时间
    ↑ 清理：保留基本信息（site、output），清理中间状态
    ↑ 用途：历史追溯、数据来源证明

注意：Context 永不删除。所有 Context 都会归档保留。
```

### 8.4 Context 持久化

```
Context 存储位置：sites/站点名/.context/

文件结构：
sites/taobao/.context/
├── current.json          # 当前活跃 Context（仅一个）
├── history/
│   ├── 20260712_001.json  # 历史 Context
│   ├── 20260712_002.json
│   └── ...
└── index.json            # 索引（快速查找）

持久化规则：
- 每次 Context 更新时写 current.json
- Workflow 完成时复制 current.json 到 history/ 并更新 index.json
- 每次重启时从 current.json 恢复（如果存在未完成的 Context）
- Context 采用 JSON 格式（便于 AI 读写）
```

### 8.5 为什么整个系统必须依赖 Context

```
没有 Context 的系统是"失忆"的：

  用户说"预览淘宝"
    → AI 需要重新读 sites/taobao/site_config.yaml
    → AI 需要重新读 sites/taobao/fields.yaml
    → AI 需要重新调用 Understanding Engine
    → AI 需要重新选择翻页方式
    → AI 不知道之前是否 Preview 过
    → AI 不知道字段选择器是否已验证
    ↓
  以上每一步都依赖 AI 的"临时记忆"（对话上下文）
  一旦对话中断，全部丢失

有 Context 的系统是"有记忆"的：

  用户说"预览淘宝"
    → Workflow 读取 Context
    → Context 中已有：站点配置、已验证的选择器、上次 Preview 结果
    → Workflow 直接执行 FULL_RUN（跳过建站、分析、Debug）
    ↓
  即使对话中断，Context 在磁盘上，下次恢复

强制依赖 Context 的原因：
  1. 工作流可恢复 —— 断网、重启、切换会话都不丢进度
  2. 状态可追踪 —— 随时知道当前到了哪一步
  3. 结果可追溯 —— 每条数据都能关联到执行它的 Context
  4. 无需 AI 记忆 —— Context 替代了 AI 的对话记忆，更可靠
  5. 可审计 —— 所有操作都有记录
```

---

## 9. 状态机

### 9.1 为什么需要状态机

每个站点在其生命周期中会经历多个阶段。没有状态机时：
- Workflow 不知道站点是否已经通过 Preview
- 用户说"全量淘宝"时，Workflow 不确定是否需要先建站
- REANALYZE 命令可能在未建站的站点上执行（错误）

状态机为每个站点定义了一个**清晰的生命周期**。

### 9.2 状态定义

```
站点生命周期状态（SiteStatus）：

    NEW               新站点，尚未开始任何处理
    SITE_CREATED      目录已创建，配置占位已填充
    PAGE_ANALYZED     页面已分析，PageKnowledge 已生成
    SELECTOR_READY    选择器已生成并写入配置
    DEBUG_READY       Debug 配置已就绪（可以开始测试）
    PREVIEW_READY     已通过 Debug，Preview 数据已展示给用户
    USER_CONFIRMED    用户已确认 Preview，同意全量采集
    FULL_RUNNING      全量采集执行中
    COMPLETED         全量采集完成
    FAILED            采集失败（不可恢复错误）
    OUTDATED          网站可能已改版，需要重新分析
```

### 9.3 状态转换图

```
                    ┌────────────────────────────────────────────┐
                    │            站点生命周期                      │
                    └────────────────────────────────────────────┘

  ┌──────────┐
  │   NEW    │ ←── 用户说"新网站..."
  └────┬─────┘
       │ CREATE_SITE Workflow 开始
       ▼
  ┌──────────┐
  │ SITE_CREATED│ ←── 目录创建 + 配置占位填充
  └────┬─────┘
       │ Understanding Engine 分析页面
       ▼
  ┌──────────┐
  │ PAGE_ANALYZED│ ←── PageKnowledge 已生成
  └────┬─────┘
       │ 选择器自动推断 + 填入 fields.yaml
       ▼
  ┌──────────┐
  │ SELECTOR_READY│ ←── 选择器已生成
  └────┬─────┘
       │ 自动执行 --mode debug
       ▼
  ┌──────────┐
  │ DEBUG_READY │ ←── Debug 执行完毕
  └────┬─────┘
       │ 检查字段填充率
       │
       ├── 填充率 ≥ 95% ──→ 展示 Preview
       │                       │
       │                       ▼
       │                 ┌──────────┐
       │                 │PREVIEW_READY│ ←── 用户看到数据
       │                 └────┬─────┘
       │                      │ 用户说"全量"
       │                      ▼
       │                 ┌──────────┐
       │                 │USER_CONFIRMED│ ←── 用户确认
       │                 └────┬─────┘
       │                      │ 执行 FULL_RUN
       │                      ▼
       │                 ┌──────────┐
       │                 │FULL_RUNNING│ ←── 采集中
       │                 └────┬─────┘
       │                      │ 采集完成
       │                      ▼
       │                 ┌──────────┐
       │                 │ COMPLETED │ ←── ✅ 成功
       │                 └──────────┘
       │
       ├── 填充率 < 95% ──→ 自动修正回路
       │                      │
       │                      ├── 修正成功 → 回到 DEBUG_READY
       │                      │
       │                      └── 3 次修正失败 → 询问用户
       │                           │
       │                           ├── 用户帮助 → 回到 DEBUG_READY
       │                           │
       │                           └── 用户放弃
       │                                │
       │                                ▼
       │                           ┌──────────┐
       │                           │  FAILED   │ ←── ❌ 失败
       │                           └──────────┘
       │
       └── 不可恢复错误（验证码、404、封锁）
            │
            ▼
       ┌──────────┐
       │  FAILED   │ ←── ❌ 失败（可从中断处恢复）
       └──────────┘

  ┌──────────┐
  │ COMPLETED │ → 一段时间后网站改版 → OUTDATED
  └────┬─────┘
       │ 用户说"重新分析..."
       ▼
  ┌──────────┐
  │ OUTDATED  │ ←── 网站可能已改版
  └────┬─────┘
       │ REANALYZE → 回到 PAGE_ANALYZED
       ▼
  ┌──────────┐
  │PAGE_ANALYZED│ ←── 重新分析（增量更新选择器）
  └──────────┘
       │ → SELECTOR_READY → ...（后续不变）

  ┌──────────┐      ┌─────────────┐
  │ ANY STATE│ ──→ │ COMPLETED    │ ←── 如果用户说"全量"并且
  └──────────┘      └─────────────┘      该站点已有有效配置
  （跳过建站/分析/Debug）
```

### 9.4 允许的状态转换

| 当前状态 | 允许的下一个状态 | 触发条件 |
|----------|-----------------|---------|
| NEW | SITE_CREATED | CREATE_SITE 开始 |
| SITE_CREATED | PAGE_ANALYZED | 页面分析完成 |
| SITE_CREATED | FAILED | 页面打不开 / URL无效 |
| PAGE_ANALYZED | SELECTOR_READY | 选择器生成完成 |
| PAGE_ANALYZED | FAILED | 页面无有效内容 |
| SELECTOR_READY | DEBUG_READY | Debug 执行完成 |
| SELECTOR_READY | FAILED | 配置写入失败 |
| DEBUG_READY | PREVIEW_READY | Preview 展示给用户 |
| DEBUG_READY | SELECTOR_READY | 需要修正选择器（自动修正回路） |
| DEBUG_READY | FAILED | 修正 3 次均失败 |
| PREVIEW_READY | USER_CONFIRMED | 用户确认全量 |
| PREVIEW_READY | COMPLETED | 用户说"够了"（只要 Preview） |
| USER_CONFIRMED | FULL_RUNNING | 全量采集开始 |
| FULL_RUNNING | COMPLETED | 采集完成 |
| FULL_RUNNING | FAILED | 采集中断（网络/反爬/取消） |
| COMPLETED | OUTDATED | 网站改版检测到 |
| OUTDATED | PAGE_ANALYZED | REANALYZE 触发 |
| FAILED | PAGE_ANALYZED | REBUILD 触发（从头重建） |
| ANY | COMPLETED | DEBUG 或 REANALYZE 或 EXPORT |

### 9.5 禁止的转换

| 禁止的转换 | 原因 |
|-----------|------|
| NEW → COMPLETED | 没分析页面、没配置、没 Debug，不可能直接完成 |
| NEW → FULL_RUNNING | 站点还没建，直接采集没意义 |
| SITE_CREATED → COMPLETED | 配置都没填，不可能完成 |
| FULL_RUNNING → PREVIEW_READY | 全量采集中不能回到 Preview。全量是最终步骤 |
| FAILED → COMPLETED | 失败状态必须经过修复才能完成 |
| USER_CONFIRMED → SELECTOR_READY | 用户已确认，不应倒退到选择器阶段 |
| COMPLETED → NEW | 已完成站点不能回到"新建"状态，应该走 OUTDATED |

### 9.6 状态持久化

每个站点的 `.context/current.json` 中包含当前状态：

```json
{
    "site": {
        "name": "淘宝",
        "status": "PREVIEW_READY",
        "version": 3
    },
    "task": {
        "command_type": "CREATE_SITE",
        "current_step": 6,
        "total_steps": 7,
        "retry_count": 1
    }
}
```

Workflow 启动时首先读取状态，基于当前状态决定可以做什么：

```
用户说"全量淘宝"
    → Workflow 读取 Context
    → site.status = "PREVIEW_READY"
    → 状态机判断：PREVIEW_READY 可以转换到 USER_CONFIRMED
    → Workflow 直接执行步骤：等待用户确认
    → 用户说"好的"
    → status → USER_CONFIRMED → FULL_RUNNING

用户说"全量一个新建的站点"
    → Workflow 读取 Context
    → site.status = "NEW"
    → 状态机判断：NEW → FULL_RUNNING 禁止
    → Workflow 回复：这个站点还没建好，要我先建站吗？
```

---

## 10. Milestone 规划

### 10.1 V2 总览

```
V2 共分 6 个 Milestone，按依赖顺序排列。
预计总工期：根据团队规模调整，Milestone 之间可部分并行。

Milestone 1: Command Layer            [基础 · 必须最先完成]
Milestone 2: Context System           [基础 · 必须最先完成]
Milestone 3: Workflow Foundation      [核心 · 依赖 M1 + M2]
Milestone 4: Page Understanding       [核心 · 依赖 M3]
Milestone 5: Auto Debug & Correction  [增强 · 依赖 M4]
Milestone 6: Unified CLI & Polish     [收尾 · 依赖 M5]
```

---

### Milestone 1: Command Layer

**目标**：建立从自然语言到结构化 Command 的完整管线。

**涉及模块**：
- `command/`（全部新建）：parser.py、models.py、validator.py、dispatcher.py

**具体交付**：
1. `command/models.py` — Command 数据模型（Command + CommandType 枚举 + Params）
2. `command/parser.py` — 自然语言解析器（将 DSL 指令解析为 Command 结构体）
3. `command/validator.py` — 合法性校验（字段非空、URL 格式、站点名不重复）
4. `command/dispatcher.py` — Command → Workflow 派发（当前仅派发到伪实现）

**风险**：
- 自然语言解析的边界情况（用户说"帮我搞个淘宝采集"而不是"新网站 淘宝"）
- 字段名分隔符不一致（逗号 / 顿号 / 空格 / "和"）
- 风险级别：低

**不包含**：
- 任何 Workflow 逻辑（仅解析和校验）
- 任何 Understanding 逻辑
- 任何 Engine 调用

**验收标准**：
```
✅ Parser 能将"新网站 淘宝 https://taobao.com 字段：标题、价格 输出：Excel"
   解析为正确的 Command 结构体

✅ Parser 能在参数缺失时补全默认值

✅ Validator 能拒绝无效 URL

✅ Validator 能拒绝空字段列表

✅ Dispatcher 能根据 CommandType 路由到正确的目标

✅ 所有 7 种 DSL 指令都能被正确解析
```

---

### Milestone 2: Context System

**目标**：建立统一的任务上下文管理，实现 Workflow 状态持久化。

**涉及模块**：
- `workflow/context.py` — Context 管理器（新建、读取、更新、归档）
- 新增 `sites/站点名/.context/` 目录约定

**具体交付**：
1. Context 数据模型（完整覆盖第 8 章中定义的 Context 结构）
2. Context 管理器 CRUD 操作（create / read / update / archive）
3. Context 持久化到文件系统（`sites/站点名/.context/current.json`）
4. Context 历史归档（`sites/站点名/.context/history/`）
5. Context 恢复（从 current.json 恢复未完成的任务）

**风险**：
- Context 文件读写并发（同一个站点被同时操作）
- Context 版本兼容（旧版 Context 升级到新版）
- 风险级别：低

**不包含**：
- 任何 Workflow 逻辑
- 任何用户交互

**验收标准**：
```
✅ 创建 Context → 磁盘生成 current.json
✅ 更新 Context → current.json 内容更新
✅ 读取 Context → 正确反序列化
✅ 归档 Context → current.json 移动到 history/，更新 index
✅ 恢复 Context → 从磁盘重建内存对象
✅ 不合法 Context → 优雅降级（重建默认 Context）
```

---

### Milestone 3: Workflow Foundation

**目标**：实现 Workflow Engine 的核心调度能力，完成 Workflow 2（DEBUG）、Workflow 3（FULL_RUN）、Workflow 7（EXPORT）。

**涉及模块**：
- `workflow/engine.py` — Workflow Engine 调度器
- `workflow/debug.py` — Workflow 2：调试采集
- `workflow/full_run.py` — Workflow 3：全量采集
- `workflow/export.py` — Workflow 7：格式转换

**具体交付**：
1. Workflow Engine 路由机制（Command → Workflow 实例）
2. Workflow Context 生命周期管理（创建 → 执行 → 完成 → 归档）
3. DEBUG Workflow：读取已有配置 → 执行 2 条采集 → 展示 Preview
4. FULL_RUN Workflow：读取已有配置 → 全量采集 → 保存文件
5. EXPORT Workflow：读取已有数据 → 格式转换 → 保存文件

**风险**：
- 与现有 `sites/douban/main.py`、`sites/template/main.py` 的兼容性
- `sites/douyin/adapter.py` 不走标准生命周期，Workflow 需要特殊处理
- 风险级别：中

**不包含**：
- 页面自动分析（Understanding）
- 选择器自动推断
- 自动修正回路
- CREATE_SITE Workflow（完整的一键建站）

**验收标准**：
```
✅ Workflow Engine 能接收 Command 并路由到正确的 Workflow

✅ DEBUG Workflow 能加载已有站点配置并执行 2 条采集

✅ FULL_RUN Workflow 能执行全量采集并输出到桌面/data/

✅ EXPORT Workflow 能读取已有数据并转换格式

✅ Workflow 执行期间 Context 正确更新

✅ 执行完成后 Context 正确归档
```

---

### Milestone 4: Page Understanding

**目标**：实现 Page Understanding Engine，完成 Workflow 1（CREATE_SITE）的核心步骤。

**涉及模块**：
- `understanding/`（全部新建）：engine.py、knowledge.py、page_classifier.py、field_detector.py、pagination_detector.py
- `workflow/create_site.py` — Workflow 1：一键建站（第 1 版，无自动修正）

**具体交付**：
1. Page Knowledge 模型（覆盖第 6 章 Knowledge Model 的子集）
2. Page Classifier：识别页面类型（至少支持：search_result_list / detail_page / rank_list / unknown）
3. Field Detector：根据用户字段名自动推断选择器（基础版，支持 CSS + JSONPath）
4. Pagination Detector：检测翻页方式（至少支持 URL params / click_next / none）
5. Understanding Engine：整合以上组件输出 Page Knowledge
6. CREATE_SITE Workflow（第 1 版）：建目录 → 分析页面 → 推断选择器 → 填充配置 → 结束（无 Debug）

**风险**：
- 不同网站的 DOM 结构差异极大，规则引擎的覆盖率
- Playwright 在部分网站上的稳定性
- 风险级别：高

**不包含**：
- 自动 Debug（Milestone 5）
- 自动修正回路（Milestone 5）
- 页面视觉分析（V3）
- 详情页-列表页关系（V3）

**验收标准**：
```
✅ Understanding Engine 能打开指定 URL 并输出 PageKnowledge

✅ Page Classifier 在 80%+ 的测试页面上正确分类

✅ Field Detector 在 70%+ 的测试页面上的 Top-3 选择器建议中包含正确答案

✅ Pagination Detector 在 80%+ 的测试页面上正确识别翻页方式

✅ CREATE_SITE Workflow 能从"新网站..."到"配置已填充"全自动完成

✅ Knowledge 输出给 Workflow 后，Workflow 能正确写入 fields.yaml 和 site_config.yaml
```

---

### Milestone 5: Auto Debug & Correction

**目标**：实现自动 Debug 回路和选择器自动修正，使 CREATE_SITE 达到可用状态。

**涉及模块**：
- `workflow/create_site.py`（增强）— 增加 Debug + 修正回路
- `workflow/debug.py`（增强）— Debug 结果自动验证
- `understanding/selector_inferrer.py`（新增）— 选择器智能推断器
- `understanding/`（增强）— 支持多轮修正

**具体交付**：
1. Debug 自动验证：执行 2 条采集 → 检查字段填充率 → 输出验证结果
2. 自动修正回路：至少 3 种修正策略（选择器变体 / XPath 回退 / 正则回退）
3. 选择器智能推断器：相比 M4 的 Field Detector，增加多轮修正能力
4. 用户介入点管理：仅在 3 次修正失败时询问用户，提供有限选项
5. Preview 展示：以结构化表格/列表展示 Preview 数据
6. 完整的 CREATE_SITE Workflow：从 DSL 到 Preview 全自动

**风险**：
- 修正回路可能进入死循环——需要设计"最大重试次数"保护
- 某些网站确实需要 adapter.py 才能解析——需要"降级到 adapter"的路径
- 风险级别：高

**不包含**：
- Plugin 注册（V5）
- MCP 接口（V6）
- 多源采集（V4）

**验收标准**：
```
✅ 用户在 Top-5 常用网站上执行"新网站..."，3 轮对话内看到 Preview

✅ Debug 自动验证能在 5 秒内完成（网络开销除外）

✅ 修正回路在 80%+ 的测试场景中 3 次内修复选择器

✅ 修正回路不会进入死循环（严格限制 3 次）

✅ 用户在 90%+ 的场景中不需要手动干预

✅ Preview 展示清晰明确，用户能一眼确认数据是否正确
```

---

### Milestone 6: Unified CLI & Polish

**目标**：统一命令行入口，完成剩余 Workflow（CHANGE_KEYWORD / REANALYZE / REBUILD），整体打磨。

**涉及模块**：
- `cli/main.py` — 统一 CLI 入口（替代 sites/*/main.py）
- `workflow/change_keyword.py` — Workflow 4：换词重采
- `workflow/reanalyze.py` — Workflow 5：增量更新
- `workflow/rebuild.py` — Workflow 6：完全重建
- `workflow/engine.py`（增强）— 完成所有 7 个 Workflow 的路由

**具体交付**：
1. 统一 CLI 入口：`python -m cli.main --site 站点名 --mode debug|full --keyword xxx`
2. 向后兼容：旧的 `python sites/xxx/main.py --mode debug` 仍然可用
3. CHANGE_KEYWORD Workflow：更新关键词 → 执行 FULL_RUN
4. REANALYZE Workflow：重新分析页面 → 增量更新选择器 → Debug
5. REBUILD Workflow：备份 → 完整重建 → 对比差异
6. 状态机实现：所有状态转换逻辑可运行
7. Context 全生命周期管理（创建 → 执行 → 完成/失败 → 归档）

**风险**：
- 向后兼容可能遗漏部分 V1 行为
- REANALYZE 与 REBUILD 的边界可能模糊
- 风险级别：中

**不包含**：
- Plugin SDK（V5）
- MCP Server（V6）
- 多源采集（V4）

**验收标准**：
```
✅ python -m cli.main --site douban --mode full 能正常采集

✅ 旧的 python sites/douban/main.py --mode debug 仍然能运行

✅ CHANGE_KEYWORD 能正确更新关键词并执行全量采集

✅ REANALYZE 能更新选择器且不覆盖 adapter.py

✅ REBUILD 能完整重建站点配置并保留备份

✅ 状态机在所有 Workflow 执行中正确转换

✅ Context 在所有场景下正确持久化
```

---

### 10.2 Milestone 依赖关系图

```
M1: Command Layer
    │
    ├── (无依赖) ──→ 可独立启动
    │
    ▼
M2: Context System
    │
    ├── (无依赖) ──→ 可与 M1 并行
    │
    ▼
M3: Workflow Foundation
    │
    ├── 依赖 M1 (Command 输入)
    ├── 依赖 M2 (Context 管理)
    │
    ▼
M4: Page Understanding
    │
    ├── 依赖 M3 (Workflow 编排)
    │
    ▼
M5: Auto Debug & Correction
    │
    ├── 依赖 M4 (Understanding)
    │
    ▼
M6: Unified CLI & Polish
    │
    ├── 依赖 M3 (Workflow 基础) ← 可不等 M4/M5，并行
    └── 依赖 M5 (完整的 Workflow)
```

### 10.3 推荐执行顺序

```
Phase 1（并行启动）：
    Milestone 1: Command Layer      ← 最优先
    Milestone 2: Context System     ← 可与 M1 并行

Phase 2（串行，依赖 Phase 1）：
    Milestone 3: Workflow Foundation

Phase 3（串行，依赖 Phase 2）：
    Milestone 4: Page Understanding

Phase 4（串行，依赖 Phase 3）：
    Milestone 5: Auto Debug & Correction

Phase 5（可与 Phase 3/4 并行）：
    Milestone 6: Unified CLI & Polish
```

---

## 附录 A：架构宪法遵从清单

> 逐条对照项目宪法 18 条，确认 V2 架构设计是否合规。

| 宪法 | 内容 | 本架构是否合规 |
|------|------|--------------|
| 第 1 条 | 自然语言至上 | ✅ 用户永远通过自然语言交互 |
| 第 2 条 | 用户决定 What，AI 决定 How | ✅ Command/Workflow/Engine 严格分层 |
| 第 3 条 | 零代码承诺 | ✅ 用户不需要碰任何代码 |
| 第 4 条 | Core 永远不可变 | ✅ V2 不修改 core/ 任何文件 |
| 第 5 条 | 配置驱动 | ✅ Understanding Engine 自动填配置 |
| 第 6 条 | Plugin 不允许修改 Core | ✅ Plugin 继承 BasePlugin |
| 第 7 条 | DSL 永远向后兼容 | ✅ 7 条 DSL 不变，新增不影响旧版 |
| 第 8 条 | DSL 数量不超过 10 条 | ✅ 保持 7 条 |
| 第 9 条 | Workflow 不可见 | ✅ Understanding/Engine 层对用户隐藏 |
| 第 10 条 | AI 负责自动修正 | ✅ Workflow 修正回路设计 |
| 第 11 条 | AI 不暴露技术细节 | ✅ 禁止的提问已明确列出 |
| 第 12 条 | AI 不反问技术问题 | ✅ 用户介入点仅限 3 种场景 |
| 第 13 条 | 合规优先 | ✅ 非适用场景已在设计中排除 |
| 第 14 条 | 存储规范固化 | ✅ 输出路径不变 |
| 第 15 条 | 复杂度向内部收敛 | ✅ 所有新增复杂度在 Workflow/Understanding 内部 |
| 第 16 条 | 能力向 Workflow 增加 | ✅ 新能力在 Workflow，不在配置 |
| 第 17 条 | 每次交付必须有 Preview | ✅ PREVIEW_READY 状态不可跳过 |
| 第 18 条 | 每次交付必须有可复现性 | ✅ Engine Layer 确定性的采集 |

## 附录 B：术语对照表

| 术语 | 定义 |
|------|------|
| DSL | 用户与系统的自然语言指令模板，共 7 条，永远不变 |
| Intent | Product Vision 中定义的 7 种意图（CREATE_SITE 等） |
| Command | Intent 的结构化表示，包含参数、来源、时间戳 |
| Workflow | 基于 Command 的可执行流程，共 7 个 |
| Context | 任务上下文，包含站点信息、字段配置、执行状态 |
| Page Knowledge | Understanding Engine 输出的结构化页面信息 |
| Selector Proposal | 字段选择器的建议列表，包含置信度 |
| Plugin | 可共享的站点适配包，与 Core 严格隔离 |
| Site Status | 站点生命周期状态（NEW → COMPLETED → OUTDATED） |
| AI Boundary | AI 与用户的职责边界定义（What vs How） |
| Understanding | 页面理解层，分析 DOM 输出 Knowledge |
| Engine | 核心引擎层，执行 HTTP 请求和字段提取 |

---

> **本文档为 Universal Crawler V2 架构的最高级别设计文档。**
> **所有 V2 开发必须严格遵循本文档定义的架构分层、模块职责、通信规则。**
> **违反本文档的设计变更需首席架构师批准。**
> **本文档与 Product Vision.md 冲突时，以 Product Vision.md 为准。**
