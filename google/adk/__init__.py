"""Local shim for google.adk used for local testing only.

This provides minimal classes to allow importing agent templates without the
full ADK runtime. Remove or replace with the real ADK in production.
"""

__all__ = ["agents", "models", "apps"]
