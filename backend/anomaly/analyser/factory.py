"""Pick the analyser based on settings.

Imports are deferred so users who pick `claude_code` never pay the cost of
loading the anthropic SDK, and users who pick `api` don't need httpx-VLM bits
to be reachable, etc.
"""

from __future__ import annotations

from anomaly.analyser.base import Analyser
from anomaly.settings import settings


def get_analyser(name: str | None = None) -> Analyser:
    chosen = name or settings.analyser
    if chosen == "claude_code":
        from anomaly.analyser.claude_code import ClaudeCodeAnalyser
        return ClaudeCodeAnalyser()
    if chosen == "api":
        from anomaly.analyser.api import AnthropicAPIAnalyser
        return AnthropicAPIAnalyser()
    if chosen == "local":
        from anomaly.analyser.local import LocalVLMAnalyser
        return LocalVLMAnalyser()
    raise ValueError(f"Unknown analyser: {chosen}")
