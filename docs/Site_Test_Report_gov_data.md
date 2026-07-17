# Site Test Report: gov_data

| 项目 | 值 |
|------|-----|
| 网站 | http://www.stats.gov.cn/sj/zxfb/ |
| Plugin | mediacrawler |
| 总体状态 | SKIP |
| 耗时 | 63ms |
| HTTP 请求 | 1 |
| 通过 | 0 |
| 失败 | 0 |
| 跳过 | 3 |

## 测试步骤详情

| 步骤 | 状态 | 耗时 | 详情 |
|------|------|------|------|
| 前置检查: 网站可达性 | SKIP | 63ms | 国家统计局网站 502 Bad Gateway (服务器端故障) |
| 页面抓取 | SKIP | 0ms | 服务器不可用，跳过 |
| 页面可访问性验证 | SKIP | 0ms | 服务器不可用，跳过 |

## Runtime 错误

- 国家统计局 (stats.gov.cn) 返回 HTTP 502 Bad Gateway。这是网站服务器端故障，不是 Runtime Bug。测试跳过。
