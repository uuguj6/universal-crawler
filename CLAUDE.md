---
# 项目宪法（通用爬虫框架 - 永久生效）

## 铁律（绝对禁止违反）
1. core/ 目录下的任何 .py 文件绝对禁止修改。无论任何情况，适配新网站只能在 sites/ 下新建文件夹解决。
2. 适配新网站的标准流程：
   - 复制 sites/template/ 并重命名为目标网站域名（如 sites/taobao/）。
   - 修改 site_config.yaml：填写入口URL、请求头、是否启用JS渲染、翻页规则。
   - 修改 fields.yaml：映射字段名到选择器表达式。
   - 仅当上述配置无法满足时，才允许修改 adapter.py。
3. 选择器优先级：CSS 选择器 > XPath > 正则表达式 > JSONPath。
4. 调试规范：每个站点适配包必须支持 --mode debug（只抓2条预览）和 --mode full（全量抓取）。
5. 防封策略：所有请求必须经过 core/anti_detect.py 的中间件，包含随机UA轮换和可配置随机延迟。
6. 存储规范：所有本地文件（CSV/Excel/JSON）统一输出到 C:\Users\13719\Desktop\data\ 目录，按 站点名/日期/ 自动归类。
7. 对话式交互：用户口头说"新网站 + URL + 字段 + 输出格式"时，Claude 自动在 sites/ 下建文件夹并填好配置，禁止反问用户技术细节。
