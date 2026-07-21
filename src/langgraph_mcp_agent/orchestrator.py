from typing import Dict, List, Any, TypedDict, Optional
from langgraph.graph import StateGraph, END
from langgraph_mcp_agent.mcp_bridge import MCPClientBridge


class AgentState(TypedDict):
    """Represents the state of the LangGraph agent execution workflow."""
    user_task: str
    plan: List[str]
    current_step_index: int
    executed_actions: List[Dict[str, Any]]
    pending_tool_call: Optional[Dict[str, Any]]
    requires_human_approval: bool
    approval_granted: bool
    final_output: Optional[str]


class LangGraphMCPOrchestrator:
    """
    Stateful LangGraph Agent Orchestrator that plans, evaluates human-in-the-loop safety,
    and dynamically executes tools discovered from MCP servers.
    """

    SENSITIVE_KEYWORDS = {"write", "delete", "drop", "update", "execute_query", "write_file"}

    def __init__(self, mcp_bridge: MCPClientBridge):
        self.bridge = mcp_bridge
        self.graph = self._build_graph()

    def _planner_node(self, state: AgentState) -> AgentState:
        """Decomposes user task into planned steps based on available tools."""
        tools = self.bridge.discover_tools()
        tool_names = [t.name for t in tools]

        user_task = state["user_task"]
        # Basic heuristic planner for demo / fallback
        plan = [
            f"Discover available MCP tools ({', '.join(tool_names)})",
            f"Execute primary tool task for '{user_task}'",
            "Synthesize final results"
        ]

        state["plan"] = plan
        state["current_step_index"] = 0
        state["executed_actions"] = []
        state["requires_human_approval"] = False
        return state

    def _evaluator_node(self, state: AgentState) -> AgentState:
        """Evaluates pending tool actions to check if human approval is required."""
        pending = state.get("pending_tool_call")
        if not pending:
            state["requires_human_approval"] = False
            return state

        tool_name = pending.get("name", "").lower()
        is_sensitive = any(kw in tool_name for kw in self.SENSITIVE_KEYWORDS)

        if is_sensitive and not state.get("approval_granted", False):
            state["requires_human_approval"] = True
        else:
            state["requires_human_approval"] = False

        return state

    def _executor_node(self, state: AgentState) -> AgentState:
        """Executes the pending tool action via MCP client bridge."""
        pending = state.get("pending_tool_call")
        if not pending:
            return state

        tool_name = pending["name"]
        arguments = pending.get("arguments", {})

        result = self.bridge.invoke_tool(tool_name, arguments)

        executed = list(state.get("executed_actions", []))
        executed.append({
            "step": state["current_step_index"],
            "tool": tool_name,
            "result": result
        })

        state["executed_actions"] = executed
        state["pending_tool_call"] = None
        state["current_step_index"] += 1
        return state

    def _responder_node(self, state: AgentState) -> AgentState:
        """Generates final output summary from executed actions."""
        actions = state.get("executed_actions", [])
        summary_lines = [f"Completed task: '{state['user_task']}' with {len(actions)} action(s)."]

        for act in actions:
            res_status = act["result"].get("status", "unknown")
            summary_lines.append(f"- Tool '{act['tool']}' status: {res_status}")

        state["final_output"] = "\n".join(summary_lines)
        return state

    def _should_approve_or_execute(self, state: AgentState) -> str:
        """Conditional routing node logic."""
        if state.get("requires_human_approval", False) and not state.get("approval_granted", False):
            return "wait_for_approval"
        if state.get("pending_tool_call"):
            return "executor"
        return "responder"

    def _build_graph(self) -> StateGraph:
        """Constructs the LangGraph state machine graph."""
        builder = StateGraph(AgentState)

        builder.add_node("planner", self._planner_node)
        builder.add_node("evaluator", self._evaluator_node)
        builder.add_node("executor", self._executor_node)
        builder.add_node("responder", self._responder_node)

        builder.set_entry_point("planner")
        builder.add_edge("planner", "evaluator")

        builder.add_conditional_edges(
            "evaluator",
            self._should_approve_or_execute,
            {
                "executor": "executor",
                "wait_for_approval": END,
                "responder": "responder"
            }
        )

        builder.add_edge("executor", "responder")
        builder.add_edge("responder", END)

        return builder.compile()

    def run(self, user_task: str, pending_action: Optional[Dict[str, Any]] = None, approval_granted: bool = False) -> AgentState:
        """
        Runs the agent state graph for a given user task.
        """
        initial_state: AgentState = {
            "user_task": user_task,
            "plan": [],
            "current_step_index": 0,
            "executed_actions": [],
            "pending_tool_call": pending_action,
            "requires_human_approval": False,
            "approval_granted": approval_granted,
            "final_output": None
        }

        return self.graph.invoke(initial_state)
