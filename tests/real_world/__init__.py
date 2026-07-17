"""
Real World Validation Suite

测试整个 Universal Crawler 是否能够真正解决真实世界的问题。
所有测试基于真实的互联网网站，不使用任何 Mock 或 Fake。
"""

TEST_SITES = {
    "xiaohongshu": {
        "name": "小红书搜索",
        "url": "https://www.xiaohongshu.com/",
        "fields": ["标题", "作者", "点赞", "收藏", "发布时间", "正文", "图片"],
        "plugin": "playwright",
        "needs_cookie": True,
    },
    "zhihu": {
        "name": "知乎热榜",
        "url": "https://www.zhihu.com/hot",
        "fields": ["标题", "热度", "链接"],
        "plugin": "mediacrawler",
        "needs_cookie": False,
    },
    "bilibili": {
        "name": "B站热门视频",
        "url": "https://api.bilibili.com/x/web-interface/popular?ps=10",
        "fields": ["title", "author", "play", "like", "cover"],
        "plugin": "mediacrawler",
        "is_api": True,
    },
    "gov_data": {
        "name": "政府公开数据",
        "url": "http://www.stats.gov.cn/sj/zxfb/",
        "fields": ["标题", "日期", "链接"],
        "plugin": "mediacrawler",
        "needs_cookie": False,
    },
    "generic_html": {
        "name": "通用 HTML 网站",
        "url": "https://quotes.toscrape.com/",
        "fields": ["quote", "author", "tags"],
        "plugin": "mediacrawler",
        "needs_cookie": False,
    },
}
