# Memory System Refactor Report

> **日期**: 2026-07-13
> **操作**: 重构 AI Context System → 统一 memory/ 系统
> **原则**: 只重组，不重新设计；只简化，不创造新概念

---

## 1. 已删除的文件

以下 4 个分散在根目录和 `AI_CONTEXT/` 中的文件已被移除，内容合并到 `memory/` 中：

| 原文件 | 原因 |
|--------|------|
| `PROJECT_CONTEXT.md`（根目录） | 移至 `memory/PROJECT_CONTEXT.md` |
| `PROJECT_INDEX.yaml`（根目录） | 移至 `memory/PROJECT_INDEX.yaml` |
| `AI_CONTEXT/chatgpt.md` | 合并到 `memory/AI_GUIDE.md`（统一指南） |
| `AI_CONTEXT/claude.md` | 合并到 `memory/AI_GUIDE.md`（统一指南） |
| `AI_CONTEXT/gemini.md` | 合并到 `memory/AI_GUIDE.md`（统一指南） |
| `AI_CONTEXT/copilot.md` | 合并到 `memory/AI_GUIDE.md`（统一指南） |

---

## 2. 已移动的文件

| 原路径 | 新路径 |
|--------|--------|
| `PROJECT_CONTEXT.md`（根目录） | `memory/PROJECT_CONTEXT.md` |
| `PROJECT_INDEX.yaml`（根目录） | `memory/PROJECT_INDEX.yaml` |
| `AI_CONTEXT/README.md` | `memory/README.md` |
| `AI_CONTEXT/QUICK_START.md` | `memory/QUICK_START.md` |
| `AI_CONTEXT/HANDOFF.md` | `memory/HANDOFF.md` |

---

## 3. 最终 memory/ 结构

```
memory/
├── README.md              # 记忆系统概述 — 为什么存在、各文件职责、维护规则
├── PROJECT_CONTEXT.md     # 项目事实入口（Single Source of Truth）
├── PROJECT_INDEX.yaml     # 项目唯一目录（相对路径）
├── HANDOFF.md             # 项目交接 — 版本、重点、优先级、下一步
├── QUICK_START.md         # AI/开发者首次进入阅读路径指引
└── AI_GUIDE.md            # AI 通用行为准则 — 信任顺序、行为规则、工作方式
```

共 **6 个文件**，无重复、无分散、无平台专属文档。

---

## 4. 简化原因

### 4.1 消除重复
- 之前 `PROJECT_CONTEXT.md` 和 `PROJECT_INDEX.yaml` 各有两个副本（根目录 + AI_CONTEXT/ 引用）
- 现在一份内容，一个位置

### 4.2 消除分散
- 之前 AI 上下文文件分布在根目录（2 个）+ `AI_CONTEXT/`（7 个）
- 现在全部在 `memory/` 下，共 6 个

### 4.3 消除平台冗余
- 之前 4 份平台指引（chatgpt/claude/gemini/copilot.md）内容完全一致
- 现在合并为 1 份 `AI_GUIDE.md`，适用于所有 AI
- 维护成本从 4 降到 1，避免了 4 份文档不同步的风险

### 4.4 减少认知负荷
- 之前：AI 需要知道 "根目录有 PROJECT_*，AI_CONTEXT/ 下有其余文件"
- 现在：所有项目记忆相关文件在 `memory/` 下，一条规则

---

## 5. 迁移说明

### 对 AI 的影响
- 进入项目后，读取顺序从：
  `PROJECT_CONTEXT.md → PROJECT_INDEX.yaml → AI_CONTEXT/QUICK_START.md → AI_CONTEXT/HANDOFF.md`
  变为：
  `memory/PROJECT_CONTEXT.md → memory/PROJECT_INDEX.yaml → memory/HANDOFF.md`
- 不再需要按平台选择指引文件

### 对开发者的影响
- 所有项目记忆文档统一在 `memory/` 下
- 新增正式文档后，更新 `memory/PROJECT_INDEX.yaml`
- 每次 Release，更新 `memory/PROJECT_CONTEXT.md`

### 遗留问题
- 旧的根目录 `PROJECT_CONTEXT.md` 和 `PROJECT_INDEX.yaml` 需要手动删除
- 旧的 `AI_CONTEXT/` 目录需要手动删除
- `docs/AI_Project_Context_Report.md` 保持原样，不修改

### 引用路径更新
使用 `memory/` 前缀引用新系统文档：
- 引用项目事实：`memory/PROJECT_CONTEXT.md`
- 引用文档索引：`memory/PROJECT_INDEX.yaml`
- 引用交接信息：`memory/HANDOFF.md`
- 引用 AI 准则：`memory/AI_GUIDE.md`
- 引用快速入门：`memory/QUICK_START.md`
