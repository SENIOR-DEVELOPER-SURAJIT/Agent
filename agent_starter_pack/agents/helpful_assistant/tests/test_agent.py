import importlib


def test_agent_imports_and_tools():
    mod = importlib.import_module("agent_starter_pack.agents.helpful_assistant.app")
    app = getattr(mod, "app")
    agent = app.root_agent
    assert agent.name == "suro"
    # tools: get_weather, get_current_time, echo_tool
    assert callable(agent.tools[0])
    assert callable(agent.tools[1])
    assert callable(agent.tools[2])
    weather_resp = agent.tools[0]("San Francisco")
    assert any(x in weather_resp for x in ("degrees", "sunny", "foggy"))
    time_resp = agent.tools[1]("San Francisco")
    assert ("current time" in time_resp) or ("Sorry" in time_resp)
    assert agent.tools[2]("x") == "Echo: x"
