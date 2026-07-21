import json
from typing import Dict, List, Any, Callable, Optional
from pydantic import BaseModel, Field


class MCPToolDefinition(BaseModel):
    """Represents a tool schema dynamically discovered from an MCP server."""
    name: str
    description: str
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    server_name: str = "default_mcp_server"


class MCPClientBridge:
    """
    Bridge that connects to MCP host servers, dynamically queries available tool definitions,
    and exposes them for LangGraph agent orchestration.
    """

    def __init__(self):
        self.registered_tools: Dict[str, MCPToolDefinition] = {}
        self.tool_handlers: Dict[str, Callable[..., Any]] = {}

    def register_mcp_tool(
        self,
        name: str,
        description: str,
        input_schema: Dict[str, Any],
        handler: Callable[..., Any],
        server_name: str = "mcp_server"
    ):
        """
        Registers a dynamically discovered MCP tool schema along with its execution handler.
        """
        tool_def = MCPToolDefinition(
            name=name,
            description=description,
            input_schema=input_schema,
            server_name=server_name
        )
        self.registered_tools[name] = tool_def
        self.tool_handlers[name] = handler

    def discover_tools(self) -> List[MCPToolDefinition]:
        """
        Returns all dynamically registered MCP tools.
        """
        return list(self.registered_tools.values())

    def invoke_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes an MCP tool by name with specified arguments.

        Raises:
            KeyError: If tool_name is not registered.
        """
        if tool_name not in self.tool_handlers:
            raise KeyError(f"Tool '{tool_name}' is not registered in MCP bridge.")

        handler = self.tool_handlers[tool_name]
        try:
            result = handler(**arguments)
            return {
                "status": "success",
                "tool_name": tool_name,
                "result": result
            }
        except Exception as e:
            return {
                "status": "error",
                "tool_name": tool_name,
                "error": str(e)
            }
