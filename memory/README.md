# memory/ — Project Memory System

## 为什么存在

`memory/` 是 Universal Crawler 项目的唯一记忆系统。所有与项目上下文、状态、协作规则相关的文件集中于此。

## 各文件职责

| 文件 | 职责 | 知识类型 |
|------|------|---------|
| `PROJECT_CONTEXT.md` | 项目事实入口 — 摘要、状态、架构、原则、能力、限制 | **长周期** |
| `PROJECT_INDEX.yaml` | 项目唯一目录 — 所有正式文档的位置索引 | 导航 |
| `HANDOFF.md` | 当前工作 — Sprint、焦点、优先级、协作规则 | **短周期** |
| `QUICK_START.md` | AI/开发者首次进入指引 | 辅助 |
| `AI_GUIDE.md` | AI 通用行为准则 | 辅助 |

## 维护规则

- **PROJECT_CONTEXT.md** — 每次 Release 更新，始终代表当前事实。所有长周期知识在此。
- **HANDOFF.md** — 随 Sprint 更新。所有短周期知识在此。不保留历史。
- **PROJECT_INDEX.yaml** — 新增正式文档时登记。使用相对路径。
- **知识合并优先** — 能合并到已有文件的就不创建新文档。
- **历史报告** — docs/ 中的报告保持原样，不修改，不覆盖。
