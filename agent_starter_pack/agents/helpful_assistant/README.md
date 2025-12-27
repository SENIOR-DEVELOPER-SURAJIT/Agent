# suro (helpful_assistant scaffold)

This scaffold defines the `suro` agent (created from the `adk_base` template).

Capabilities:

- `get_weather(query)` — simulated weather lookups (hardcoded for SF).
- `get_current_time(query)` — simulated timezone/time lookup (hardcoded for SF).
- `echo_tool(message)` — echoes a message back.

Usage:

- Import the agent app and interact with `app.root_agent` in your runtime environment. The agent name is `suro`.

Notes:

- This scaffold follows the ADK pattern used in the repository. Configure credentials and model settings in your environment before running.
