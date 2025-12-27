"""Small demo runner for the helpful_assistant agent.

Run from the project root with the virtualenv activated:

    python scripts/run_helpful_assistant.py

This script imports the agent and runs its tools directly (using the local shim).
"""

from agent_starter_pack.agents.helpful_assistant.app import app

agent = app.root_agent

print(f"Agent name: {agent.name}")
print('Calling tools...')
print('1) weather ->', agent.tools[0]('San Francisco'))
print('2) time    ->', agent.tools[1]('San Francisco'))
print('3) echo    ->', agent.tools[2]('hello world'))
