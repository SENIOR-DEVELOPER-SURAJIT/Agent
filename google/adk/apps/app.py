"""Minimal App shim used by agent templates during local testing.

Stores the `root_agent` and a `name` for simple inspection.
"""

from typing import Any


class App:
    def __init__(self, root_agent: Any, name: str | None = None):
        self.root_agent = root_agent
        self.name = name
