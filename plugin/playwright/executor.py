"""
Playwright Executor — page.evaluate() 执行器

统一管理在页面内执行 JS 的逻辑。
支持各站点的自定义 JS 函数注册。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class JSScript:
    """JS 脚本定义"""
    name: str
    """脚本名称（唯一标识）"""
    code: str
    """JavaScript 代码字符串"""
    description: str = ""
    """脚本描述"""
    requires_login: bool = False
    """是否需要登录态"""


@dataclass
class ExecutionResult:
    """JS 执行结果"""
    success: bool = False
    data: Any = None
    error: str = ""
    duration_ms: float = 0.0


class ScriptRegistry:
    """JS 脚本注册表

    管理所有可执行的 JS 脚本。
    各站点通过此注册表注册其自定义 JS。
    """

    def __init__(self):
        self._scripts: dict[str, JSScript] = {}

    def register(self, script: JSScript) -> None:
        """注册脚本"""
        self._scripts[script.name] = script

    def get(self, name: str) -> Optional[JSScript]:
        """获取脚本"""
        return self._scripts.get(name)

    def unregister(self, name: str) -> None:
        """注销脚本"""
        self._scripts.pop(name, None)

    def list_scripts(self) -> list[JSScript]:
        """列出所有已注册脚本"""
        return list(self._scripts.values())

    @property
    def count(self) -> int:
        return len(self._scripts)


class PlaywrightExecutor:
    """page.evaluate() 执行器

    统一执行页面内 JS。
    支持脚本注册和直接执行。

    Usage:
        executor = PlaywrightExecutor()

        # 注册站点自定义脚本
        executor.register(JSScript(
            name="search_notes",
            code=SEARCH_FETCH_JS,
            description="小红书搜索API调用",
            requires_login=True,
        ))

        # 执行
        result = await executor.execute(page, "search_notes", {"keyword": "美食", "page": 1})
    """

    def __init__(self):
        self._registry = ScriptRegistry()

    @property
    def registry(self) -> ScriptRegistry:
        return self._registry

    def register(self, script: JSScript) -> None:
        """注册脚本"""
        self._registry.register(script)

    async def execute(
        self,
        page: Any,
        script_name_or_code: str,
        args: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """执行 JS

        Args:
            page: Playwright Page 对象
            script_name_or_code: 已注册的脚本名，或直接传入 JS 代码字符串
            args: JS 函数参数

        Returns:
            ExecutionResult
        """
        import time
        from datetime import datetime

        start = datetime.now()

        # 查找已注册脚本
        script = self._registry.get(script_name_or_code)
        if script:
            code = script.code
        else:
            code = script_name_or_code  # 直接作为代码执行

        if not code:
            return ExecutionResult(success=False, error="空脚本")

        try:
            result = await page.evaluate(code, args or {})
            duration = (datetime.now() - start).total_seconds() * 1000
            return ExecutionResult(
                success=True,
                data=result,
                duration_ms=duration,
            )
        except Exception as e:
            duration = (datetime.now() - start).total_seconds() * 1000
            return ExecutionResult(
                success=False,
                error=str(e),
                duration_ms=duration,
            )

    async def execute_raw(
        self,
        page: Any,
        js_code: str,
        args: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """直接执行原生 JS 代码

        Args:
            page: Playwright Page 对象
            js_code: JS 代码字符串
            args: JS 函数参数

        Returns:
            ExecutionResult
        """
        return await self.execute(page, js_code, args)
