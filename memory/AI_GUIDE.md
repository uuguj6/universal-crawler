# AI_GUIDE — 通用 AI 行为准则

> 本指南适用于所有 AI 模型（ChatGPT / Claude / Gemini / Copilot 等）。
> 进入 Universal Crawler 项目后，请遵守以下规则。

---

## 信任顺序

1. **始终信任 `memory/PROJECT_CONTEXT.md` 中的事实描述**
   —— 这是项目唯一的事实入口，代表当前状态。

2. **使用 `memory/PROJECT_INDEX.yaml` 仅用于导航**
   —— 查找文档位置时使用，不依赖其描述性内容做决策。

3. **`CLAUDE.md` 是项目宪法，必须遵守**
   —— 铁律优先级高于一切。

## 行为规则

- **不要默认扫描整个仓库**
  —— 先读入口文档（`memory/QUICK_START.md` 给出了完整路径）。

- **如果 `PROJECT_CONTEXT.md` 与代码不符，报告冲突而不是猜测**
  —— 猜测会导致错误的变更。将发现的矛盾告知人类维护者。

- **不要修改 `docs/` 中的历史报告**
  —— 所有历史报告保持原样，不修改、不覆盖。

- **不要修改 `core/` 下的任何文件**
  —— 核心引擎永久冻结，修改即违反宪法。

## 工作方式

- 先读 → 再理解 → 再行动
- 不确定时，问人类，不猜
- 新增正式文档后，在 `memory/PROJECT_INDEX.yaml` 中登记
