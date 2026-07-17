"""
Playwright Stealth — 统一防检测脚本

从 sites/douyin/adapter.py 和 sites/xiaohongshu/adapter.py 提取并合并。
各 adapter 不再重复定义 STEALTH_JS。
"""

STEALTH_JS = r"""
Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
window.chrome={runtime:{}};
Object.defineProperty(navigator,'languages',{get:()=>['zh-CN','zh']});
Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});
Object.defineProperty(navigator,'platform',{get:()=>'Win32'});
const oq=navigator.permissions?.query?.bind(navigator.permissions);
if(oq)navigator.permissions.query=(p)=>(
    ['notifications','geolocation'].includes(p.name)
    ?Promise.resolve({state:'denied',onchange:null}):oq(p));
"""


def get_stealth_script() -> str:
    """获取统一的反检测脚本"""
    return STEALTH_JS


def get_extra_args() -> list[str]:
    """获取浏览器启动参数"""
    return [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
    ]
