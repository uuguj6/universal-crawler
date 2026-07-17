# Quick Start — AI / 开发者进入项目指引

## 第一步：阅读入口文档（按顺序）

```text
1. memory/PROJECT_CONTEXT.md   ← 项目事实入口，必须阅读
2. memory/PROJECT_INDEX.yaml   ← 项目文档索引，快速定位
3. memory/HANDOFF.md            ← 当前工作和优先级
```

## 第二步：按需阅读

根据你的任务类型，选择以下文档：

| 任务 | 文档 |
|------|------|
| 理解产品定位 | `docs/Product_Vision.md` |
| 理解架构设计 | `docs/Architecture_Blueprint.md` |
| 了解版本评审 | `docs/V1_Beta_Review.md` |
| 上手运行 | `README.md` |
| AI 行为准则 | `memory/AI_GUIDE.md` |

## 核心原则

| 原则 | 说明 |
|------|------|
| `core/` 不可修改 | 核心引擎绝对禁止改动 |
| 配置驱动 | 适配新网站只改 YAML |
| 历史报告不修改 | docs/ 中的报告保持原样 |

## 不要做的事情

- ❌ 不要默认从根目录开始扫描全部 200+ 文件
- ❌ 不要修改 `core/` 下的任何文件
- ❌ 不要修改 `docs/` 中的历史报告
- ❌ 不要新增宪法级规范文档
