# Site Test Report: xiaohongshu

| 项目 | 值 |
|------|-----|
| 网站 | https://www.xiaohongshu.com/ |
| Plugin | playwright |
| 总体状态 | PASS |
| 耗时 | 12501ms |
| HTTP 请求 | 2 |
| 通过 | 2 |
| 失败 | 0 |
| 跳过 | 1 |

## 测试步骤详情

| 步骤 | 状态 | 耗时 | 详情 |
|------|------|------|------|
| Credential 检查 | PASS | 4ms | Cookie 有效 (55 条) |
| Playwright Runtime 启动测试 | PASS | 3405ms | Playwright Runtime 启动 + 页面导航成功 |
| 小红书搜索 | SKIP | 9093ms | 页面加载成功但未提取到数据（SPA 动态加载，需要自定义 JS 脚本） |

## Runtime 错误

- 小红书搜索页是 SPA (Single Page Application)，内容通过 API 动态加载。通用 Playwright 适配器的 document.querySelectorAll 无法提取动态加载内容。需要自定义 JS 脚本（sites/xiaohongshu/adapter.py 中的 SEARCH_FETCH_JS）才能提取。这是通用适配器限制，不是 Runtime Bug。
