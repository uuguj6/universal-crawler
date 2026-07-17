"""
Base Understanding — Understanding Engine 抽象基类

所有 Understanding 组件必须继承此类并实现其抽象方法。
Understanding Engine 是 Workflow 获取页面知识的唯一途径。
Workflow 不得直接读取 DOM。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from understanding.models import (
    PageKnowledge,
    UnderstandingResult,
    FieldInfo,
    PaginationInfo,
    ResourceInfo,
    LinkInfo,
    Confidence,
)


class BaseUnderstanding(ABC):
    """Understanding Engine 抽象基类

    所有 Understanding 组件（页面分类、字段检测、翻页检测等）
    都必须继承此类。

    Usage:
        class MyUnderstanding(BaseUnderstanding):
            async def analyze(self, url: str, fields: list[str]) -> UnderstandingResult:
                # 实现分析逻辑
                return UnderstandingResult.ok(knowledge)
    """

    name: str = ""
    """组件名称"""
    description: str = ""
    """组件描述"""

    @abstractmethod
    async def analyze(
        self,
        url: str,
        user_fields: Optional[list[str]] = None,
    ) -> UnderstandingResult:
        """分析页面并返回 PageKnowledge

        Args:
            url: 目标页面 URL
            user_fields: 用户期望的字段列表（可选）

        Returns:
            UnderstandingResult 对象
        """
        ...

    async def validate_url(self, url: str) -> bool:
        """校验 URL 是否可分析

        Args:
            url: 目标 URL

        Returns:
            True 表示 URL 可分析
        """
        return bool(url and url.startswith(("http://", "https://")))

    async def on_start(self, url: str) -> None:
        """分析开始时的钩子"""
        pass

    async def on_complete(self, result: UnderstandingResult) -> None:
        """分析完成时的钩子"""
        pass

    async def on_error(self, url: str, error: Exception) -> None:
        """分析出错时的钩子"""
        pass


class PageClassifier(ABC):
    """页面分类器接口

    负责识别页面的类型（搜索列表、详情页、排行榜等）。
    """

    name: str = ""
    description: str = ""

    @abstractmethod
    async def classify(
        self,
        url: str,
        html: str = "",
    ) -> tuple[Any, Confidence]:
        """分类页面类型

        Args:
            url: 页面 URL
            html: 页面 HTML 内容（可选）

        Returns:
            (PageType, Confidence) 元组
        """
        ...


class FieldDetector(ABC):
    """字段检测器接口

    负责从页面中检测和推断数据字段。
    """

    name: str = ""
    description: str = ""

    @abstractmethod
    async def detect_fields(
        self,
        url: str,
        user_fields: list[str],
        html: str = "",
    ) -> list[FieldInfo]:
        """检测页面中的字段

        Args:
            url: 页面 URL
            user_fields: 用户期望的字段列表
            html: 页面 HTML 内容（可选）

        Returns:
            FieldInfo 列表
        """
        ...


class PaginationDetector(ABC):
    """翻页检测器接口

    负责检测页面的翻页机制。
    """

    name: str = ""
    description: str = ""

    @abstractmethod
    async def detect_pagination(
        self,
        url: str,
        html: str = "",
    ) -> PaginationInfo:
        """检测翻页方式

        Args:
            url: 页面 URL
            html: 页面 HTML 内容（可选）

        Returns:
            PaginationInfo 对象
        """
        ...


class ResourceDetector(ABC):
    """资源检测器接口

    负责检测页面中的资源（API 端点、脚本、图片等）。
    """

    name: str = ""
    description: str = ""

    @abstractmethod
    async def detect_resources(
        self,
        url: str,
        html: str = "",
    ) -> list[ResourceInfo]:
        """检测页面资源

        Args:
            url: 页面 URL
            html: 页面 HTML 内容（可选）

        Returns:
            ResourceInfo 列表
        """
        ...
