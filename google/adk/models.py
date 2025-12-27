"""Minimal shim for google.adk.models (Gemini) to allow local imports.

This provides a tiny `Gemini` class that stores model configuration.
"""

from typing import Any, Optional


class Gemini:
    def __init__(self, model: str = "gemini-shim", retry_options: Optional[Any] = None):
        self.model = model
        self.retry_options = retry_options
