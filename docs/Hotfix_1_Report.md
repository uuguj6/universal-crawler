# V1.0 RC Hotfix 1 Report

> **Date:** 2026-07-13 01:15:19
> **Author:** Principal QA Engineer
> **Scope:** Only cli/interactive.py modified

---

## Hotfix #1: DEF-001 — 删除尾部 NULL Bytes

### 问题
`cli/interactive.py` 文件尾部存在 26 个 NULL 字节（byte 23937–23962），导致 Python 无法直接 import 该模块（`ValueError: source code string cannot contain null bytes`）。

### 修改
通过 `content.rstrip(b'\x00')` 删除所有尾部空字节后重新写入。

| 指标 | 修改前 | 修改后 |
|------|--------|--------|
| 文件大小 | 23963 bytes | 23937 bytes |
| NULL 字节数 | 26 | 0 |
| Python import | ❌ 抛 ValueError | ✅ 正常 |

### 修改行
仅文件尾部字节变化，Python 代码行数不变。

---

## Hotfix #2: DEF-002 — say() 参数错误

### 问题
`_do_preview()` 方法中第 437 行调用 `say()` 时未传入必需的 `msg` 参数，导致预览完成后抛出 `TypeError`：

```
TypeError: say() missing 1 required positional argument: 'msg'
```

### 修改

| 文件 | 行号 | 修改前 | 修改后 |
|------|------|--------|--------|
| cli/interactive.py | 437 | `say()` | `say("")` |

### 影响范围
仅此一行。修复后预览流程正常完成，不触发 TypeError。

---

## 真实测试结果

### 测试场景
```
新网站 → https://quotes.toscrape.com/
→ 全部字段
→ 预览
→ 全量采集
→ Excel 导出
```

### 测试调用链
```
CLI → Workflow → Plugin → Export
```

### 分步结果

| 步骤 | 状态 | 说明 |
|------|------|------|
| 1. 新网站创建 | ✅ 通过 | 自动检测到字段「标题」，状态 awaiting_fields |
| 2. 字段选择 + 预览 | ✅ 通过 | 选择全部字段，返回 5 条预览数据，`say()` 不再抛异常 |
| 3. 全量采集 | ✅ 通过 | 采集 50 条数据（5 页分页） |
| 4. Excel 导出 | ✅ 通过 | 51 行 × 1 列，openpyxl 验证通过 |

### 数据验证

| 检查项 | 结果 | 详情 |
|--------|------|------|
| 预览数据量 | ✅ | 5 条 |
| 全量数据量 | ✅ | 50 条 |
| Excel 行数 | ✅ | 51 行（含表头） |
| Excel 表头 | ✅ | 「标题」 |
| 文件可读性 | ✅ | openpyxl 正常读取 |

---

## Git Diff 摘要

> 注意：项目非 Git 仓库，以下为文件层面的变更对比。

### 文件: cli/interactive.py

**Change 1 — 尾部 NULL 字节 (bytes 23937–23962)**
```diff
- 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00
- 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00
- 0x00 0x00 0x00 0x00 0x00 0x00
+ (删除)
```
影响：仅尾部字节，Python 代码零行变化。

**Change 2 — say() 参数 (line 437)**
```diff
-        say()
+        say("")
```
影响：1 行 Python 代码。

**总变更：**
- 修改文件：1 个（cli/interactive.py）
- 修改代码行：1 行（+1/-1）
- 删除 NULL 字节：26 个
- 未修改文件：0 个（core/、workflow/、plugin/、architecture/、runtime/ 均未触碰）

---

## 结论

| 检查项 | 结果 |
|--------|------|
| DEF-001 修复 | ✅ 26 个 NULL 字节已删除，import 正常 |
| DEF-002 修复 | ✅ say("") 修复，预览流程正常 |
| CLI → Workflow → Plugin → Export | ✅ 全链路正常运行 |
| 禁止修改的模块 | ✅ core/ workflow/ plugin/ 均未修改 |
| 禁止重构/优化 | ✅ 仅修复两处具体缺陷 |

**状态: 🟢 Hotfix 完成，准备发布**
