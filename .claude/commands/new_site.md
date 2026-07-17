# /new_site — 自动创建新站点适配包

## 触发条件

当用户说"新网站"或请求适配一个新站点时，执行此命令。

## 执行流程

### 1. 信息提取

从用户的口头描述中提取以下内容：

| 信息 | 示例 | 说明 |
|------|------|------|
| 站点名称 / 域名 | taobao | 用于文件夹命名 |
| 入口 URL | https://www.taobao.com/search?q=手机 | 采集起始页 |
| 字段列表 | 标题、价格、销量、店铺名 | 需要提取的数据字段 |
| 是否需 JS 渲染 | 是/否 | js_render: true/false |
| 翻页方式 | URL参数 / 点击下一页 / 无限滚动 | pagination.type |
| 输出格式 | csv / json / excel | output.format |

### 2. 创建站点目录

在 `sites/` 下创建以域名命名的文件夹：

```
sites/taobao/
├── __init__.py          # 空文件
├── site_config.yaml     # 站点配置
├── fields.yaml          # 字段映射
├── adapter.py           # 自定义适配器（选填）
└── main.py              # 命令行入口
```

复制 `sites/template/` 下的所有文件到新目录。

### 3. 填充 site_config.yaml

根据用户提供的信息自动填充：

```yaml
name: "淘宝"
entry_url: "https://www.taobao.com/search?q=手机"
js_render: true           # 如果用户说需要渲染动态内容
proxy: ""                 # 默认走系统 VPN
headers:
  Referer: "https://www.taobao.com"
pagination:
  type: "url_params"      # 根据用户描述
  param_name: "s"
  start_from: 1
  max_pages: 10
delay_range: [1, 3]
output:
  format: "csv"           # 根据用户描述
```

### 4. 填充 fields.yaml（占位符）

根据用户描述的字段列表，为每个字段创建占位符配置，**选择器留空**：

```yaml
fields:
  标题:
    selector: ""          # 留空，等待 analyzer 结果
    type: "css"
  价格:
    selector: ""
    type: "css"
```

### 5. 输出提示

创建完成后输出以下内容（逐字输出，不要编造）：

> 新站点适配包已创建于 sites/[域名]/，请运行 python scripts/analyzer.py --url [URL] 分析页面结构，然后把结果贴给我，我会帮你填好选择器。

## 注意事项

- 禁止反问用户技术细节（如"请问选择器怎么写"、"你想用什么库"等）
- 字段选择器一律留空，等待 analyzer 分析结果后再补全
- 如果用户没有明确说 JS 渲染，默认 js_render: false
- 如果用户没有明确说翻页方式，默认 pagination.type: "url_params"
- 如果用户没有明确说输出格式，默认 output.format: "csv"
