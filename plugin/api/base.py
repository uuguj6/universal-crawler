"""BaseAPIPlugin — API Plugin 抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from plugin.api.models import (
    APICapability, APICapabilitySet,
    APIRequest, APIResponse, APIResult,
    APIAuth,
)


class BaseAPIPlugin(ABC):
    name: str = ""
    description: str = ""
    base_url: str = ""
    capabilities: APICapabilitySet = APICapabilitySet()
    auth: Optional[APIAuth] = None

    async def initialize(self) -> None:
        pass

    async def authenticate(self) -> bool:
        return True

    async def build_request(self, **kwargs: Any) -> APIRequest:
        return APIRequest(**kwargs)

    @abstractmethod
    async def execute(self, request: APIRequest) -> APIResult:
        ...

    async def parse_response(self, response: APIResponse) -> APIResult:
        if response.is_success:
            return APIResult.ok(data=response.body)
        return APIResult.failed(error=response.error or f"HTTP {response.status_code}",
                                  status_code=response.status_code)

    async def cleanup(self) -> None:
        pass

    def has_capability(self, cap: str) -> bool:
        try:
            return self.capabilities.has(APICapability(cap))
        except ValueError:
            return False
