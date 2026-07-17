# Memory System Optimization Report

> **日期**: 2026-07-13
> **操作**: 精简记忆系统 — 将知识合并到三个核心文件
> **原则**: 知识只进三个核心文件，不新增 memory 文档

---

## 1. 合并的信息

### 从 QUICK_START.md 合并

| 内容 | 目标文件 |
|------|---------|
| 阅读顺序（1. PROJECT_CONTEXT → 2. PROJECT_INDEX → 3. HANDOFF） | HANDOFF.md — # Continue From Here |
| 任务到文档的映射表（产品定位→Product_Vision 等） | HANDOFF.md — # Continue From Here |
| 核心原则表（core/ 不可修改、配置驱动等） | PROJECT_CONTEXT.md — # Current Principles |
| "不要扫描整个仓库" 等禁止规则 | HANDOFF.md — # Don't Do |

### 从 AI_GUIDE.md 合并

| 内容 | 目标文件 |
|------|---------|
| "信任 PROJECT_CONTEXT 而不是猜测" | PROJECT_CONTEXT.md — # Current Principles（原则 8） |
| "当文档与代码冲突时报告问题" | HANDOFF.md — # Don't Do（"不要猜测"） |
| "不要修改 core/" | HANDOFF.md — # Don't Do（已有） |
| "不要修改 docs/ 中的历史报告" | HANDOFF.md — # Don't Do |
| "不要扫描整个仓库" | HANDOFF.md — # Don't Do（与 QUICK_START 合并） |
| 工作方式（先读→再理解→再行动） | HANDOFF.md — # Continue From Here（阅读顺序） |

---

## 2. 移除的重复概念

| 重复概念 | 旧分布 | 新位置 |
|---------|--------|--------|
| Core Freeze 原则 | PROJECT_CONTEXT.md（宪法摘要）+ QUICK_START.md（原则表）+ AI_GUIDE.md（行为规则） | **PROJECT_CONTEXT.md** — # Current Principles（原则 1） |
| 配置驱动 / YAML 优先 | PROJECT_CONTEXT.md + QUICK_START.md | **PROJECT_CONTEXT.md** — # Current Principles（原则 5） |
| 不扫描仓库 | QUICK_START.md + AI_GUIDE.md | **HANDOFF.md** — # Don't Do |
| 不修改历史报告 | QUICK_START.md + AI_GUIDE.md | **HANDOFF.md** — # Don't Do |
| 阅读顺序 | QUICK_START.md（完整版）+ AI_GUIDE.md（隐含） | **HANDOFF.md** — # Continue From Here |
| "不要新增宪法级规范文档"约束 | QUICK_START.md + AI_GUIDE.md（"不要新增…"） | **HANDOFF.md** — # Don't Do |

---

## 3. PROJECT_CONTEXT 如何成为唯一的长期知识源

重构后，PROJECT_CONTEXT.md 包含 6 个章节，覆盖所有需要长期保留的知识：

| 章节 | 包含的知识 | 来源 |
|------|-----------|------|
| # Project Summary | 一句话项目定义 | 原有简介，精简为一段 |
| # Current Status | 版本、里程碑、生产就绪度、运行时状态 | 原有"当前版本"+"当前开发阶段"合并 |
| # Current Architecture | 4 层执行路径 + 设计理由 | 原有架构图，去掉实现细节 |
| # Current Principles | 8 条核心原则 | 原有宪法摘要 + AI_GUIDE 信任规则 + QUICK_START 原则 |
| # Current Capabilities | 仅已实现的能力（12 项） | 原有"已投产模块"，去掉待办和计划 |
| # Known Limitations | 仅当前限制（11 项），不带历史 | 原有"当前问题"，去掉 P2/P3 中已过时的项 |

**明确排除的内容**（移到 HANDOFF.md）：
- "下一阶段目标" → HANDOFF.md # Current Priority
- "当前维护重点" → HANDOFF.md # Current Focus + # Don't Do
- 协作规则和行为准则 → HANDOFF.md # Don't Do + # Continue From Here

---

## 4. HANDOFF 如何成为唯一的短期协作源

重构后，HANDOFF.md 包含 5 个章节，覆盖所有当前工作和协作规则：

| 章节 | 包含的知识 |
|------|-----------|
| # Current Sprint | 当前 Sprint 定义（V1 Beta → V1 GA） |
| # Current Focus | 当前开发重点（4 条） |
| # Current Priority | 按 P0-P2 排序的工作项（7 项，附状态） |
| # Don't Do | 所有协作和行为规则（11 条），来自 HANDOFF + AI_GUIDE + QUICK_START |
| # Continue From Here | 阅读顺序、任务定位表、下一步具体行动指南 |

HANDOFF 不再包含：
- 版本信息（移到 PROJECT_CONTEXT）
- 长期原则（移到 PROJECT_CONTEXT）
- 能力清单（移到 PROJECT_CONTEXT）

---

## 5. 未新增 memory 文档确认

**零新增。** 本次优化：
- 仅更新了 3 个核心文件：PROJECT_CONTEXT.md、HANDOFF.md、PROJECT_INDEX.yaml
- 可选更新了 1 个文件：README.md（职责描述微调）
- 未创建任何新的 memory 文档
- 未新增任何治理文件（无 Design_Philosophy.md、AI_Rules.md、Constitution.md 等）

新增的唯一文件是本文档 `docs/Memory_System_Optimization_Report.md`，属于 docs/ 下的历史报告，不在 memory/ 中，不违反规则。
