# 🤖 Dynamic Agent Orchestrator (LangGraph + MCP Client)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Protocol](https://img.shields.io/badge/MCP-1.0.0-green.svg)](https://modelcontextprotocol.io)
[![Framework: LangGraph](https://img.shields.io/badge/LangGraph-0.1+-purple.svg)](https://github.com/langchain-ai/langgraph)

A production-style, stateful **LangGraph AI Agent** that dynamically discovers MCP tools at runtime from external hosts (instead of hardcoding tool schemas), orchestrating plan-and-execute workflows with **Human-in-the-Loop** safety safeguards.

---

## 📽️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["User / Developer CLI"]
        A[User Task Goal]
    end

    subgraph Agent ["LangGraph Stateful Agent Graph"]
        B[Planner Node]
        C[Evaluator Node]
        D{Human-in-the-Loop Interceptor}
        E[Executor Node]
        F[Responder Node]
    end

    subgraph Bridge ["MCP Client Bridge"]
        G[Dynamic Tool Discovery]
        H[JSON-RPC Tool Invocation]
    end

    subgraph Servers ["Target MCP Servers"]
        I[(FileSystem MCP Server)]
        J[(Database MCP Server)]
        K[(Weather MCP Server)]
    end

    A --> B
    B --> C
    C --> D
    D -->|Safe Action| E
    D -.->|Sensitive Action: Await Approval| Y[Human User Confirmation]
    Y -->|Approved| E
    E --> H
    H --> I & J & K
    G <-->|ListTools| I & J & K
    E --> F
```

---

## 💡 Real-World Use Case

In production AI agent deployments, hardcoding tool definitions into agent code creates fragile maintenance headaches:
* **Tool Inflation & Maintenance Overhead**: Every time a backend tool API changes or a new MCP server is added, the entire agent codebase must be re-deployed.
* **Uncontrolled Execution Risks**: Fully autonomous agents executing mutating database commands or file operations without human oversight risk catastrophic errors.

### How This Orchestrator Solves Production Agent Workflows
1. **Runtime Tool Discovery (`MCPClientBridge`)**: Connects to active MCP servers via Stdio/HTTP, fetches JSON-RPC schemas via `ListTools`, and translates them into agent tools dynamically.
2. **Stateful Plan-and-Execute Loop**: Built on **LangGraph**, keeping state persistence across user task steps.
3. **Human-in-the-Loop Interception**: Automatically flags sensitive tool calls (`write_file`, `execute_query`, `delete`) and pauses execution until human approval is received.

---

## 🧰 Agent Graph Nodes

The state graph manages workflow transitions across **4 core nodes**:

1. **`planner_node`**: Inspects dynamically discovered MCP tools and constructs a multi-step execution plan.
2. **`evaluator_node`**: Checks pending tool calls for safety risks and sets `requires_human_approval = True` if sensitive keywords are detected.
3. **`executor_node`**: Dispatches the tool call through `MCPClientBridge` to the target MCP server.
4. **`responder_node`**: Synthesizes executed action results into a clear final answer.

---

## 📦 Installation & Quickstart

### Prerequisites
* Python 3.10 or higher
* Git

### Step-by-Step Setup

```bash
# 1. Clone the repository
git clone https://github.com/jdbruh18/langgraph-mcp-agent.git
cd langgraph-mcp-agent

# 2. Create and activate virtual environment
python -m venv venv

# On Windows (PowerShell):
.\venv\Scripts\activate

# On Linux / macOS:
source venv/bin/activate

# 3. Install package & dependencies
pip install -e .
```

---

## 🚀 Interactive CLI Demo

Run the built-in interactive CLI demonstration showing runtime tool discovery, safe execution, and human-in-the-loop approval loops:

```bash
python -m langgraph_mcp_agent.cli
```

---

## 🧪 Testing & Verification

Run the comprehensive agent test suite:

```bash
python -m pytest -o pythonpath=src
```

### Expected Output
```text
============================= test session starts =============================
platform win32 -- Python 3.11.1, pytest-9.1.1, pluggy-1.6.0
collected 3 items

tests\test_agent.py ...                                                  [100%]

============================== 3 passed in 0.08s ==============================
```

---

## 📄 License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for details.
