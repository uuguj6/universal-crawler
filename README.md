# Universal Crawler — 通用多源数据采集框架

## 项目用途

Universal Crawler 是一个**配置驱动的通用数据采集框架**，支持从任意网站提取结构化数据，输出到 JSON / CSV / Excel 格式。

适用于电商商品采集、新闻资讯聚合、竞品数据监控等场景。

---

## 核心设计理念

```
universal_crawler/
├── core/       ← 不可变引擎（绝对禁止修改）
├── sites/      ← 配置驱动的站点适配包
├── shared/     ← 共享工具函数
├── scripts/    ← 辅助分析脚本
├── logs/       ← 运行日志
└── config/     ← 全局配置（如 cookies.txt）
```

### 宪法级原则

| 原则 | 说明 |
|------|------|
| **core/ 不可变** | 核心引擎一旦交付永久冻结。适配新网站只能在 `sites/` 下新建文件夹 |
| **配置驱动** | 90% 的适配工作只需填写 YAML 配置文件，无需编写代码 |
| **选择器优先级** | CSS 选择器 > XPath > 正则表达式 > JSONPath |
| **防封内置** | 随机 UA 轮换 + 随机延迟 + 系统代理自动识别 |
| **对话式交互** | 口头描述需求 → Claude 自动完成适配 |

---

## 快速开始

### 1. 安装依赖

```bash
pip install httpx pyyaml beautifulsoup4 lxml openpyxl
pip install playwright
playwright install chromium
```

### 2. 适配新网站

**方式一：对话式（推荐）**

对 Claude 说："新网站 + URL + 字段 + 输出格式"，Claude 会自动在 `sites/` 下创建适配包。

**方式二：手动复制模板**

```bash
cp -r sites/template sites/taobao
# 编辑 sites/taobao/site_config.yaml
# 编辑 sites/taobao/fields.yaml
```

### 3. 分析页面结构

运行 analyzer 查看目标页面的 DOM 树状结构：

```bash
python scripts/analyzer.py --url https://example.com
```

输出示例：

```
📄 页面 DOM 结构树：

html
└── body
    ├── div#app
    │   ├── h1.product-title  (文本: "iPhone 15 Pro Max 热卖")
    │   ├── span.price        (文本: "¥6999.00")
    │   └── div.seller        (文本: "老王数码店")
    └── div.footer            (文本: "关于我们")
```

将打印结果粘贴给 Claude，Claude 自动填好 `fields.yaml` 的选择器。

### 4. 运行采集

```bash
# 调试模式（抓 2 条预览，打印到终端）
python sites/xxx/main.py --mode debug

# 全量模式（抓取所有页面，写入本地文件）
python sites/xxx/main.py --mode full
```

### 5. 切换输出格式

在 `site_config.yaml` 中修改：

```yaml
output:
  format: "json"        # json / csv / excel(需安装openpyxl)
```

数据统一输出到桌面目录 `C:/Users/13719/Desktop/data/站点名/日期/`。

---

## 常用命令

```bash
# DOM 结构分析
python scripts/analyzer.py --url "https://example.com"
python scripts/analyzer.py --url "https://example.com" --timeout 60

# 调试采集（预览2条）
python sites/template/main.py --mode debug

# 全量采集
python sites/template/main.py --mode full

# 使用 Cookie 登录态（创建文件后自动携带）
echo "sessionid=abc123; token=xyz" > config/cookies.txt
```

---

## 目录结构

```
universal_crawler/
├── .claude/commands/new_site.md    # /new_site 斜杠指令
├── config/                         # 全局配置
│   └── cookies.txt                 # Cookie 文件（可选）
├── core/                           # ★ 不可变引擎
│   ├── base_crawler.py             # 抽象基类
│   ├── http_client.py              # 智能 HTTP 客户端（httpx + Playwright）
│   ├── anti_detect.py              # 防检测中间件（UA + 延迟 + VPN 检测）
│   └── storage.py                  # 多后端存储（JSON / CSV / Excel）
├── shared/                         # 共享工具
│   ├── utils.py                    # YAML 加载等工具函数
│   └── logger.py                   # 统一日志（彩色终端 + 文件滚动）
├── scripts/
│   └── analyzer.py                 # DOM 结构分析器
├── sites/                          # 站点适配包
│   └── template/                   # 适配模板
│       ├── site_config.yaml        # 站点配置
│       ├── fields.yaml             # 字段映射
│       ├── adapter.py              # 自定义适配器
│       └── main.py                 # 命令行入口
├── logs/
│   ├── crawler.log                 # 运行日志（按天滚动，保留30天）
│   └── captcha/                    # 验证码截图/证据
└── CLAUDE.md                       # 项目宪法
```

---

## 技术栈

| 组件 | 用途 |
|------|------|
| Python 3.10+ | 运行时 |
| httpx | 异步 HTTP 请求 |
| Playwright | JS 渲染 / DOM 分析 |
| BeautifulSoup4 | HTML 解析 |
| lxml | XPath 支持 |
| PyYAML | 配置文件解析 |
| openpyxl | Excel 输出 |
