"""ClaudeProvider — Claude (Anthropic) AI Provider

Connects to Anthropic's Claude API using HTTP requests.
If API key is not configured, provides clear error reporting.
"""

from __future__ import annotations

import json
import os
from typing import Any

from ai.base import BaseProvider
from ai.models import (
    AIProviderCapability, CapabilitySet,
    ProviderRequest, ProviderResponse, ProviderStatus, ProviderUsage,
)


class ClaudeProvider(BaseProvider):
    """Claude AI Provider (Runtime)

    Uses Anthropic API via HTTP (no SDK required).
    Supports: text, json_output, long_context, streaming.

    Configure via ANTHROPIC_API_KEY or CLAUDE_API_KEY environment variable.
    """

    name = "claude"
    model = "claude-sonnet-4-20250514"
    capabilities = CapabilitySet({
        AIProviderCapability.TEXT,
        AIProviderCapability.JSON_OUTPUT,
        AIProviderCapability.LONG_CONTEXT,
    })
    status: ProviderStatus = ProviderStatus.UNAVAILABLE

    _api_key: str = ""
    _api_url: str = "https://api.anthropic.com/v1/messages"
    _api_version: str = "2023-06-01"

    async def initialize(self) -> None:
        self._api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY", "")
        if self._api_key:
            self.status = ProviderStatus.READY
            self.model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")
        else:
            self.status = ProviderStatus.UNAVAILABLE

    async def validate(self) -> bool:
        return bool(self._api_key)

    async def health_check(self) -> bool:
        return self.status == ProviderStatus.READY and bool(self._api_key)

    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        if not self._api_key:
            return ProviderResponse.failed(
                "Claude API key not configured. "
                "Set ANTHROPIC_API_KEY or CLAUDE_API_KEY environment variable."
            )

        import time
        start = time.time()

        try:
            import requests as req

            system = request.system_prompt or "You are a helpful assistant."
            messages = []
            if request.history:
                for msg in request.history:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    messages.append({"role": role, "content": content})

            messages.append({"role": "user", "content": request.user_prompt})

            payload = {
                "model": self.model,
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
                "system": system,
                "messages": messages,
            }

            resp = req.post(
                self._api_url,
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": self._api_version,
                    "content-type": "application/json",
                },
                json=payload,
                timeout=60,
            )

            if resp.status_code == 401:
                return ProviderResponse.failed("Invalid Claude API key")
            if resp.status_code == 429:
                return ProviderResponse.failed("Rate limited by Claude API")
            if resp.status_code != 200:
                return ProviderResponse.failed(
                    f"Claude API error (HTTP {resp.status_code}): {resp.text[:200]}"
                )

            result = resp.json()
            content = ""
            for block in result.get("content", []):
                if block.get("type") == "text":
                    content += block.get("text", "")

            usage_data = result.get("usage", {})
            usage = ProviderUsage(
                prompt_tokens=usage_data.get("input_tokens", 0),
                completion_tokens=usage_data.get("output_tokens", 0),
                total_tokens=usage_data.get("input_tokens", 0) + usage_data.get("output_tokens", 0),
                duration_ms=(time.time() - start) * 1000,
            )

            # Try to parse as JSON if requested
            structured = {}
            if "json" in request.capabilities or "json_output" in request.capabilities:
                try:
                    import json as j
                    structured = j.loads(content)
                except (ValueError, json.JSONDecodeError):
                    pass

            return ProviderResponse(
                content=content,
                structured_output=structured,
                success=True,
                usage=usage,
            )

        except ImportError:
            return ProviderResponse.failed("requests library not available")
        except Exception as e:
            return ProviderResponse.failed(f"Claude API call failed: {e}")
