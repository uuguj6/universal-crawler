# 抖音搜索适配器

## 功能
通过 Playwright 浏览器自动化 + API 直连双策略，采集抖音搜索结果中的热门视频数据。

## 采集字段
1. **title** - 视频标题
2. **tags** - 视频话题标签（全部，竖线分隔）
3. **content_type** - 内容类型（普通视频/图文）
4. **likes** - 点赞数量（已标准化）
5. **favorites** - 收藏数量（已标准化）
6. **comments** - 评论数量（已标准化）
7. **video_url** - 视频链接
8. **author** - 作者昵称

## 使用方式

```bash
# Debug 模式（2条预览）
python sites/douyin/main.py --mode debug

# 全量抓取
python sites/douyin/main.py --mode full

# 自定义关键词
python sites/douyin/main.py --mode full --keyword 原神

# API 直连模式（需 Cookie，推荐）
python sites/douyin/main.py --mode full --use-api
```

## 输出
Excel 文件，自动保存到 `桌面/data/抖音搜索/YYYY-MM-DD/数据.xlsx`

## 前置依赖
```bash
pip install playwright openpyxl httpx
playwright install chromium
```

## 关于抖音反爬

抖音使用 ByteDance 自研的 **Argus 安全系统**，具有严格的自动化检测机制。

### 策略对比

| 策略 | 命令 | 前置条件 | 可靠性 |
|------|------|---------|--------|
| Playwright 渲染 | 默认 | Chromium 浏览器 | 可能触发验证码 |
| API 直连 | `--use-api` | config/cookies.txt 含登录 Cookie | 高 |

### 解决验证码（推荐方案）

1. 用浏览器（Chrome/Edge）登录 [抖音官网](https://www.douyin.com/)
2. 按 F12 打开开发者工具
3. Application → Cookies → 选择 `www.douyin.com`
4. 右键任意 Cookie → "全部导出"（或手动复制为 key=value 格式）
5. 粘贴到 `config/cookies.txt`（可在项目根目录新建 config/ 文件夹）
6. 运行 `python sites/douyin/main.py --mode full --use-api`

### 注意事项
- 抖音搜索 API 需要登录 Cookie 才能正常返回数据
- Cookie 有有效期，过期后需要重新导出
- 同一 IP 频繁请求可能被封，默认已配置 3-6 秒随机延迟
