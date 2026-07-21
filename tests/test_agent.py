import pytest
from langgraph_mcp_agent.mcp_bridge import MCPClientBridge
from langgraph_mcp_agent.orchestrator import LangGraphMCPOrchestrator


def test_mcp_bridge_discovery_and_execution():
    bridge = MCPClientBridge()
    bridge.register_mcp_tool(
        name="test_tool",
        description="A test tool",
        input_schema={"type": "object"},
        handler=lambda val: f"Output: {val}"
    )

    tools = bridge.discover_tools()
    assert len(tools) == 1
    assert tools[0].name == "test_tool"

    res = bridge.invoke_tool("test_tool", {"val": "hello"})
    assert res["status"] == "success"
    assert res["result"] == "Output: hello"


def test_langgraph_safe_action():
    bridge = MCPClientBridge()
    bridge.register_mcp_tool(
        name="get_weather",
        description="Gets weather",
        input_schema={},
        handler=lambda city: f"Sunny in {city}"
    )

    orchestrator = LangGraphMCPOrchestrator(bridge)
    state = orchestrator.run(
        user_task="Get weather for London",
        pending_action={"name": "get_weather", "arguments": {"city": "London"}}
    )

    assert state["requires_human_approval"] is False
    assert "Completed task" in state["final_output"]
    assert len(state["executed_actions"]) == 1


def test_langgraph_sensitive_action_human_approval():
    bridge = MCPClientBridge()
    bridge.register_mcp_tool(
        name="write_file",
        description="Overwrites file",
        input_schema={},
        handler=lambda path: f"Wrote to {path}"
    )

    orchestrator = LangGraphMCPOrchestrator(bridge)

    # Unapproved run -> Should pause for approval
    unapproved_state = orchestrator.run(
        user_task="Overwrite secrets.json",
        pending_action={"name": "write_file", "arguments": {"path": "secrets.json"}},
        approval_granted=False
    )
    assert unapproved_state["requires_human_approval"] is True
    assert unapproved_state["final_output"] is None

    # Approved run -> Should execute cleanly
    approved_state = orchestrator.run(
        user_task="Overwrite secrets.json",
        pending_action={"name": "write_file", "arguments": {"path": "secrets.json"}},
        approval_granted=True
    )
    assert approved_state["requires_human_approval"] is False
    assert "Completed task" in approved_state["final_output"]
    assert len(approved_state["executed_actions"]) == 1
