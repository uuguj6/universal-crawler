# Current Sprint

V1 Beta → V1 GA

---

# Current Focus

1. **实现 FullRun workflow** — 这是 V1 GA 的门槛（P0）
2. **连接 Playwright 插件适配器** — 使 JS 渲染采集可运行（P0）
3. **实现 4 个选择器策略** — XPath / 正则 / 属性 / 混合选择器（P1）
4. **实现 ExecutionEngine step handler** — 替代当前桩实现（P1）

---

# Current Priority

| 优先级 | 工作项 | 模块 | 状态 |
|--------|--------|------|------|
| P0 | FullRun workflow 真实实现 | workflow/stubs.py | 🔴 未开始 |
| P0 | Playwright 插件适配器 | plugin/playwright/ | 🔴 未开始 |
| P1 | XPath / 正则 / 属性 / 混合选择器 | selector/strategies.py | 🔴 未开始 |
| P1 | ExecutionEngine step handler | execution/engine.py | 🔴 未开始 |
| P1 | HTTP 请求缓存 | plugin/mediacrawler/ | 🔴 未开始 |
| P1 | 消除页面重复抓取 | understanding/ + workflow/ | 🔴 未开始 |
| P2 | AI Orchestrator 真实 Provider 连接 | ai/orchestrator/ | 🔴 未开始 |

---

# Don't Do

- **不要重写架构** — 当前 4 层架构（CLI → Workflow → Plugin → Export）已定型
- **不要引入第二运行时** — 所有采集走同一条执行路径
- **不要修改 Core** — core/ 永久冻结，违反即违宪
- **不要过度抽象** — 解决当前问题，不为未来假设创建框架
- **不要创建框架性假设** — 只用存在的接口，不预留给未来功能

## 文档规范

- **不要新增宪法级文档** — 不创建 Design_Philosophy.md / AI_Rules.md / Developer_Guide.md / Constitution.md 等
- **不要修改 docs/ 中的历史报告** — 保持原样，不修改，不覆盖
- **不要默认扫描整个仓库** — 先读入口文档
- **不要猜测** — 当 PROJECT_CONTEXT 与代码不符时，报告冲突而非猜测
- **不要新增 memory 文件** — 所有长周期知识放进 PROJECT_CONTEXT.md，短周期知识放进 HANDOFF.md

---

# Continue From Here

## 阅读顺序

```
1. memory/PROJECT_CONTEXT.md   — 项目事实入口
2. memory/PROJECT_INDEX.yaml   — 文档定位
3. memory/HANDOFF.md            — 当前工作和优先级（你在这里）
```

## 按需定位

| 任务 | 文档 |
|------|------|
| 理解产品定位 | docs/Product_Vision.md |
| 理解架构设计 | docs/Architecture_Blueprint.md |
| 了解版本评审 | docs/V1_Beta_Review.md |
| 上手运行 | README.md |

## 从何继续

1. 选择上述 Priority 列表中的 P0 或 P1 项
2. 阅读对应的模块代码和测试
3. 实现真实逻辑替代桩代码
4. 保持所有 1175 测试通过
5. 更新此文件和 PROJECT_CONTEXT.md 中的状态
