# Gemini-like Chat Component

This component provides a simple, clear chat UI for the `helpful_assistant` agent.

Features:
- Header with agent name and short description
- Tool selector to pick `weather`, `time`, or `echo`
- Examples sidebar to populate quick prompts
- Message list with timestamps and author metadata
- Persistent conversation history stored in `localStorage`
- Controls to Clear and Save (download) the conversation

How to use locally:
1) Ensure backend `/call` endpoint is running at http://127.0.0.1:8001 (or use React proxy in `package.json`).
2) Start the React dev server and open http://localhost:3000/.
3) Interact with the chat and try examples.
