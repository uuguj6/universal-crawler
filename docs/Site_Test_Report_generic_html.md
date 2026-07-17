# Site Test Report: generic_html

| 项目 | 值 |
|------|-----|
| 网站 | https://quotes.toscrape.com/ |
| Plugin | mediacrawler |
| 总体状态 | PASS |
| 耗时 | 1163ms |
| HTTP 请求 | 1 |
| 通过 | 3 |
| 失败 | 0 |
| 跳过 | 0 |

## 测试步骤详情

| 步骤 | 状态 | 耗时 | 详情 |
|------|------|------|------|
| Plugin 初始化 | PASS | 1163ms | MediaCrawler Plugin 启动成功 |
| 字段提取验证 | PASS | 0ms | 提取到 1 条，首条 quote 长度: 115 |
| 数据格式验证 | PASS | 0ms | 字段: ['quote', 'author', 'tags'] |
