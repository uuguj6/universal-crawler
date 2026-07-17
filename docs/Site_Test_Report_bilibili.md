# Site Test Report: bilibili

| 项目 | 值 |
|------|-----|
| 网站 | https://api.bilibili.com/x/web-interface/popular?ps=10 |
| Plugin | mediacrawler |
| 总体状态 | PASS |
| 耗时 | 452ms |
| HTTP 请求 | 1 |
| 通过 | 2 |
| 失败 | 0 |
| 跳过 | 0 |

## 测试步骤详情

| 步骤 | 状态 | 耗时 | 详情 |
|------|------|------|------|
| Plugin 初始化 + API 调用 | PASS | 452ms | API 调用成功，数据量: 1 条 |
| JSON 响应解析验证 | PASS | 0ms | 获取到响应，长度: 14188 bytes |
