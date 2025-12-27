"""Minimal shim for google.adk.agents used by agent templates during tests.

This is intentionally tiny and only stores attributes needed by the scaffolded
agents: `name`, `model`, `instruction`, and `tools`.
"""

from typing import Any, Callable, Iterable, List, Optional


class Agent:
    def __init__(self, name: str, model: Any = None, instruction: str = "", tools: Optional[Iterable[Callable]] = None):
        self.name = name
        self.model = model
        self.instruction = instruction
        self.tools: List[Callable] = list(tools or [])

    def call_tool(self, index: int, *args, **kwargs):
        return self.tools[index](*args, **kwargs)
