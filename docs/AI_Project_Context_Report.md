# AI Project Context System V1 — 建设报告

> **日期**: 2026-07-13
> **版本**: V1
> **状态**: 已完成

---

## 1. 新增文件清单

共新增 **10 个文件**，分布在 3 个位置：

### 根目录（2 个）

| 文件 | 大小 | 类型 |
|------|------|------|
| `PROJECT_CONTEXT.md` | 项目事实入口 | 文档 |
| `PROJECT_INDEX.yaml` | 项目唯一目录 | YAML 索引 |

### AI_CONTEXT/ 目录（7 个）

| 文件 | 类型 |
|------|------|
| `AI_CONTEXT/README.md` | 系统概述 |
| `AI_CONTEXT/QUICK_START.md` | AI 阅读指引 |
| `AI_CONTEXT/HANDOFF.md` | 项目交接信息 |
| `AI_CONTEXT/chatgpt.md` | ChatGPT 专用指引 |
| `AI_CONTEXT/claude.md` | Claude 专用指引 |
| `AI_CONTEXT/gemini.md` | Gemini 专用指引 |
| `AI_CONTEXT/copilot.md` | GitHub Copilot 专用指引 |

### docs/ 目录（1 个）

| 文件 | 类型 |
|------|------|
| `docs/AI_Project_Context_Report.md` | 本文件 — 建设报告 |

---

## 2. 每个文件的职责

### PROJECT_CONTEXT.md — Single Source of Truth

整个项目的唯一事实入口。任何 AI 进入项目后，阅读此文件即可了解全部关键信息，无需逐个打开其他文档。包含：项目简介、当前版本、开发阶段、架构图、生产模块状态、遗留问题清单（按 P0-P3 分级）、下一阶段目标、当前维护重点。

不复制历史报告内容，不记录已修复的问题，只描述当前状态。

### PROJECT_INDEX.yaml — 项目目录

项目内所有正式文档的唯一索引。维护规则简单：新增正式文档时在此登记。路径一律使用相对于仓库根目录的相对路径，禁止本机绝对路径。

### AI_CONTEXT/README.md — 系统说明书

说明 AI Context System 是什么、为什么需要、文件结构、维护规则。面向未来进入此目录的任何人或 AI。

### AI_CONTEXT/QUICK_START.md — AI 快速入门

告诉任何 AI 第一次进入项目时的标准阅读路径：先读 PROJECT_CONTEXT.md → PROJECT_INDEX.yaml → CLAUDE.md，然后根据任务类型选择其他文档。同时列出明确禁止的行为。

### AI_CONTEXT/HANDOFF.md — 交接文档

只保留当前版本、开发重点、下一阶段目标、优先事项。不记录历史。任何开发者或 AI 接手时，读此文件即可知道当前要做什么。

### AI_CONTEXT/{chatgpt,claude,gemini,copilot}.md — 平台指引

统一格式：告诉每个 AI 平台进入项目后优先阅读 PROJECT_CONTEXT.md 和 PROJECT_INDEX.yaml，不要默认扫描整个仓库。核心原则一致，格式一致。

---

## 3. 维护方式

| 操作 | 触发条件 | 动作 |
|------|----------|------|
| 更新 PROJECT_CONTEXT.md | 每次 Release | 更新版本号、状态、架构变化、问题清单、下一阶段目标 |
| 更新 PROJECT_INDEX.yaml | 新增正式文档 | 新增一行登记 |
| 更新 HANDOFF.md | 开发重点变化 | 更新当前重点、优先事项、状态 |
| 保持历史报告 | 任何时候 | 不修改、不覆盖、保持原样 |
| 新增本文档外的正式文档 | 需要时 | 登记到 PROJECT_INDEX.yaml |

禁止碰触的边界：
- 不修改 `core/`、`workflow/`、`plugin/`、CLI 等业务模块
- 不新增宪法级规范文档（如 PROJECT_RULES.md）
- 不增加新的架构层

---

## 4. 为什么这种设计可以减少 AI 恢复项目上下文的成本

### 问题：AI 在会话中的信息损失

当 AI 在一个项目中工作时，每次会话结束后，下一次进入需要重新理解项目。如果项目有 200+ 文件，AI 默认会：

1. 扫描目录结构（耗费大量 token）
2. 随机打开文件（可能打开不相关的文件）
3. 尝试理解项目上下文（可能产生错误理解）
4. 发现 `core/` 不可修改（但可能已经尝试修改，浪费 token）

### 解决方案：三层上下文恢复结构

```
第一层：PROJECT_CONTEXT.md + PROJECT_INDEX.yaml
        → 快速理解项目和定位文档
        → 1-2 次读取即可

第二层：AI_CONTEXT/QUICK_START.md + HANDOFF.md
        → 知道从哪里入手、当前做什么
        → 3 次以内读取

第三层：按需定位到 docs/ 中的具体文档
        → 精确命中需要的信息
        → 不浪费 token 在无关内容上
```

### 成本降低量化估算

| 场景 | 之前（估算） | 之后（估算） | 节省 |
|------|-------------|-------------|------|
| 首次理解项目 | 扫描 50-100 文件 / 5000-15000 token | 读 2-3 文件 / 500-1500 token | **~90%** |
| 理解当前状态 | 需读 V1_Beta_Review + Architecture_Blueprint 等 | 只读 PROJECT_CONTEXT.md | **~80%** |
| 接手开发 | 需从多个报告提取关键信息 | 读 HANDOFF.md | **~90%** |
| 查找文档位置 | 遍历目录或猜测 | 查 PROJECT_INDEX.yaml | **~95%** |

### 核心设计原则总结

1. **分层入口** — 从宏观到微观，不要求 AI 一次读完全部
2. **单一事实源** — PROJECT_CONTEXT.md 是唯一入口，避免多份文档之间的不一致
3. **唯一目录** — PROJECT_INDEX.yaml 是导航起点，避免 AI 在目录结构中迷失
4. **只描述当前** — HANDOFF.md 不堆历史，任何 AI 拿到即知当前状态
5. **平台无关** — chatgpt/claude/gemini/copilot 指引格式一致，维护成本低
6. **文档即代码** — 维护规则写入文档本身，不需要额外管理成本
7. **非侵入** — 文档与业务代码分离，不影响测试、运行、部署
