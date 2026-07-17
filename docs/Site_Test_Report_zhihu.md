# Site Test Report: zhihu

| 项目 | 值 |
|------|-----|
| 网站 | https://www.zhihu.com/hot |
| Plugin | mediacrawler |
| 总体状态 | SKIP |
| 耗时 | 428ms |
| HTTP 请求 | 1 |
| 通过 | 0 |
| 失败 | 0 |
| 跳过 | 2 |

## 测试步骤详情

| 步骤 | 状态 | 耗时 | 详情 |
|------|------|------|------|
| Plugin 初始化 + 页面抓取 | SKIP | 428ms | 请求失败: MediaCrawler 执行失败 |
| 字段提取验证 | SKIP | 0ms | Step 1 未通过，跳过字段验证 |

## Runtime 错误

- 知乎访问失败: MediaCrawler 执行失败. 这是网站端的限制，不是 Runtime Bug。
