import sys
import json
from typing import Dict, Any
from langgraph_mcp_agent.mcp_bridge import MCPClientBridge
from langgraph_mcp_agent.orchestrator import LangGraphMCPOrchestrator


def sample_read_tool(file_path: str) -> str:
    return f"Simulated content of file '{file_path}'"


def sample_write_tool(file_path: str, content: str) -> str:
    return f"Simulated writing '{content}' to file '{file_path}'"


def main():
    print("🤖 LangGraph + MCP Dynamic Agent Initializing...")

    bridge = MCPClientBridge()

    # Register sample MCP tools dynamically
    bridge.register_mcp_tool(
        name="read_file",
        description="Reads contents of a workspace file",
        input_schema={"type": "object", "properties": {"file_path": {"type": "string"}}},
        handler=sample_read_tool,
        server_name="FileSystem_MCP"
    )

    bridge.register_mcp_tool(
        name="write_file",
        description="Writes content to a workspace file (Sensitive action)",
        input_schema={"type": "object", "properties": {"file_path": {"type": "string"}, "content": {"type": "string"}}},
        handler=sample_write_tool,
        server_name="FileSystem_MCP"
    )

    print(f"✅ Discovered {len(bridge.discover_tools())} MCP tools at runtime.")
    for t in bridge.discover_tools():
        print(f"  - [{t.server_name}] {t.name}: {t.description}")

    orchestrator = LangGraphMCPOrchestrator(bridge)

    # 1. Run safe action
    print("\n--- Running Task 1: Safe Action (read_file) ---")
    res1 = orchestrator.run(
        user_task="Read config.json file",
        pending_action={"name": "read_file", "arguments": {"file_path": "config.json"}}
    )
    print("Final Output:\n", res1.get("final_output"))

    # 2. Run sensitive action without approval
    print("\n--- Running Task 2: Sensitive Action (write_file - Unapproved) ---")
    res2 = orchestrator.run(
        user_task="Write new license key",
        pending_action={"name": "write_file", "arguments": {"file_path": "key.txt", "content": "12345"}},
        approval_granted=False
    )
    print("Requires Human Approval?", res2.get("requires_human_approval"))

    # 3. Run sensitive action WITH approval
    print("\n--- Running Task 3: Sensitive Action (write_file - Approved) ---")
    res3 = orchestrator.run(
        user_task="Write new license key",
        pending_action={"name": "write_file", "arguments": {"file_path": "key.txt", "content": "12345"}},
        approval_granted=True
    )
    print("Final Output:\n", res3.get("final_output"))


if __name__ == "__main__":
    main()
