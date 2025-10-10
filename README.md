# claude-tools-mcp

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![GitHub](https://img.shields.io/badge/github-Kirchlive%2Fclaude--tools--mcp-blue)](https://github.com/Kirchlive/claude-tools-mcp)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

An MCP server that enables Claude Code sub-agents to spawn other sub-agents by exposing Claude Code's native tools through the Model Context Protocol.

## Table of Contents

- [Overview](#overview)
- [Why This Exists](#why-this-exists)
- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## Overview

This project provides an MCP server built with [FastMCP](https://gofastmcp.com) that solves a specific limitation in Claude Code: **sub-agents cannot spawn other sub-agents** because they lack access to Claude Code's Task tool.

By wrapping Claude Code's native tools as MCP tools, this server creates a proxy layer that enables nested agent spawning and advanced multi-agent workflows.

## Why This Exists

### The Problem

Claude Code allows agents to spawn sub-agents using the Task tool. However, sub-agents themselves don't have access to the Task tool, preventing them from spawning additional sub-agents. This limitation restricts the depth of agent hierarchies and multi-agent orchestration patterns.

### The Solution

This MCP server exposes Claude Code's native tools (Task, TodoWrite, Read, Edit, Bash, etc.) as MCP tools. When sub-agents connect to this MCP server, they gain access to these tools through the MCP protocol, effectively enabling:

- **Nested agent spawning**: Sub-agents can spawn their own sub-agents
- **Deep agent hierarchies**: Create complex multi-level agent workflows
- **Advanced orchestration**: Build sophisticated agent coordination patterns

## Features

### Current (MVP)

- **Agent Spawning Tool**: Create new Claude Code sub-agents programmatically
  - Generates properly formatted `.claude/agents/*.md` files
  - Configurable agent descriptions and system prompts
  - Tool access control per agent
  - YAML frontmatter with agent metadata

- **Agent Invocation Tool**: Invoke previously spawned agents for task execution
  - Reads agent definition files from `.claude/agents/`
  - Prepares structured invocation for Claude Code's Task tool
  - Supports passing task descriptions and input data
  - Returns suggested invocation format

- **Agent Listing Tool**: Discover and query spawned agents
  - Scans `.claude/agents/` directory for available agents
  - Returns agent metadata (name, description, tools, model)
  - Supports detailed or name-only listing modes
  - Helps with agent discovery and management

### Planned (Post-MVP)

- **Additional Tool Wrappers**: TodoWrite, Read, Edit, Bash, and more
- **Agent Communication**: Inter-agent messaging and shared state
- **Resources**: Agent state tracking, metrics, and history
- **Advanced Patterns**: Orchestrator, evaluator-optimizer, parallelization

## Installation

### Prerequisites

- Python 3.11 or higher
- [UV package manager](https://github.com/astral-sh/uv) (recommended)
- Claude Code (for testing and usage)

### Install Dependencies

```bash
# Clone the repository
git clone https://github.com/Kirchlive/claude-tools-mcp.git
cd claude-tools-mcp

# Install with UV (recommended)
uv sync

# Or with pip
pip install -e .
```

## Quick Start

### 1. Configure Claude Code

Add the MCP server to your Claude Code configuration:

**Option A: Project-specific** (`.claude/mcp_servers.json`):
```json
{
  "mcpServers": {
    "claude-tools": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/absolute/path/to/claude-tools-mcp",
      "env": {
        "PYTHONPATH": "/absolute/path/to/claude-tools-mcp",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

**Option B: Global** (`~/.claude/mcp_servers.json`):
```json
{
  "mcpServers": {
    "claude-tools": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/absolute/path/to/claude-tools-mcp",
      "env": {
        "PYTHONPATH": "/absolute/path/to/claude-tools-mcp",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

### 2. Test with MCP Inspector

```bash
# Install and run MCP Inspector
npx @modelcontextprotocol/inspector

# Open browser at http://localhost:5173
# Connect to: python src/mcp_server/server.py
```

### 3. Use in Claude Code

Ask Claude to spawn an agent:

```
Please use the spawn_agent tool to create a code specialist agent
that can implement Python functions with proper error handling and tests.
```

The agent will be created in `.claude/agents/` and immediately available for use.

## Usage

### Spawn a Sub-Agent

The `spawn_agent` tool creates a new Claude Code sub-agent:

```python
# Tool parameters
{
  "name": "code-specialist",
  "description": "Expert in writing clean, tested Python code",
  "system_prompt": """You are an expert Python developer.

## Your Role
- Implement code based on specifications
- Write comprehensive tests
- Follow PEP 8 and best practices
- Include error handling and validation

## Guidelines
- Read existing code before changes
- Make minimal, focused changes
- Run tests before committing
- Write clear commit messages""",
  "tools": "Read,Write,Edit,Bash,Grep,Glob",  # Optional
  "model": "sonnet"  # Optional: sonnet/opus/haiku/inherit
}
```

### Result

The tool creates `.claude/agents/code-specialist.md`:

```markdown
---
name: code-specialist
description: Expert in writing clean, tested Python code
tools: Read,Write,Edit,Bash,Grep,Glob
model: sonnet
---

You are an expert Python developer.

## Your Role
- Implement code based on specifications
- Write comprehensive tests
- Follow PEP 8 and best practices
- Include error handling and validation

## Guidelines
- Read existing code before changes
- Make minimal, focused changes
- Run tests before committing
- Write clear commit messages
```

### Invoke the Agent

Once spawned, delegate tasks using Claude Code's natural language interface or the Task tool:

```
@code-specialist Please implement a FastMCP tool that validates JSON schemas.
Include error handling and write tests using pytest.
```

### Retrieve Agent Metadata with get_agent_invocation

The `get_agent_invocation` tool retrieves metadata from a spawned agent for execution:

```python
# Tool parameters
{
  "agent_name": "code-specialist",
  "task_description": "Implement a JSON schema validator with error handling",
  "input_data": {  # Optional
    "schema_file": "schemas/api.json",
    "output_path": "src/validators/",
    "include_tests": true
  },
  "response_format": "comprehensive"  # Optional: comprehensive/minimal/invocation_string
}
```

### Response Formats

**Comprehensive (default)** - Full metadata with execution guidance:
```python
{
  "status": "ready",
  "agent_name": "code-specialist",
  "agent_config": {
    "name": "code-specialist",
    "description": "Expert in writing clean, tested Python code",
    "tools": "Read,Write,Edit,Bash,Grep,Glob",
    "model": "sonnet"
  },
  "system_prompt": "You are an expert Python developer...",
  "task_description": "Implement a JSON schema validator with error handling",
  "input_data": {...},
  "task_invocation": {
    "subagent_type": "code-specialist",
    "prompt": "Implement a JSON schema validator with error handling",
    "context": {...}
  },
  "next_step": {
    "action": "execute_with_task_tool",
    "instruction": "Use Claude Code's Task tool to execute this agent",
    "example": "Task(subagent_type='code-specialist', prompt='Implement...')"
  },
  "suggested_invocation": "@code-specialist Implement a JSON schema validator...",
  "message": "Agent 'code-specialist' invocation prepared. Use Task tool to execute."
}
```

**Minimal** - Essential fields only:
```python
{
  "agent_name": "code-specialist",
  "task_description": "Implement a JSON schema validator",
  "next_step": {
    "action": "execute_with_task_tool",
    "example": "Task(subagent_type='code-specialist', prompt='Implement...')"
  }
}
```

**Invocation String** - Just the Task tool command:
```python
{
  "invocation_string": "Task(subagent_type='code-specialist', prompt='Implement a JSON schema validator with error handling')"
}
```

### Usage Examples

```python
# Get comprehensive metadata (default)
metadata = await get_agent_invocation(
    "code-specialist",
    "Implement JSON validator"
)
print(metadata["next_step"]["instruction"])  # Execution guidance

# Get minimal info for quick execution
info = await get_agent_invocation(
    "code-specialist",
    "Implement JSON validator",
    response_format="minimal"
)

# Get just the invocation string
command = await get_agent_invocation(
    "code-specialist",
    "Implement JSON validator",
    response_format="invocation_string"
)
print(command["invocation_string"])  # Ready to use
```

### Invoke an Agent with invoke_agent (DEPRECATED)

**Note**: `invoke_agent` is deprecated. Use `get_agent_invocation` instead.

The `invoke_agent` tool prepares a spawned agent for task execution:

```python
# Tool parameters
{
  "agent_name": "code-specialist",
  "task_description": "Implement a JSON schema validator with error handling",
  "input_data": {  # Optional
    "schema_file": "schemas/api.json",
    "output_path": "src/validators/",
    "include_tests": true
  }
}
```

### Migration from invoke_agent (Deprecated)

`invoke_agent` is deprecated and will be removed in v3.0.0. Migration is simple:

```python
# Old (deprecated)
result = await invoke_agent("agent-name", "task")

# New (recommended)
result = await get_agent_invocation("agent-name", "task")
# Default response_format="comprehensive" maintains compatibility
```

**Response Format Options**:
- `comprehensive` (default): Full metadata, equivalent to old invoke_agent
- `minimal`: Essential fields only (agent_name, task_description, next_step)
- `invocation_string`: Just the Task tool command string

**Which format should I use?**
- Use `comprehensive` when you need full agent configuration and context
- Use `minimal` for quick status checks before execution
- Use `invocation_string` for convenience when you just want the command

**Deprecation Timeline**:
- **v2.1.0**: `get_agent_invocation` added, `invoke_agent` deprecated
- **v2.2.0**: Increased deprecation warnings
- **v3.0.0**: `invoke_agent` removed (6-12 months from v2.1.0)

### List Agents with list_agents

The `list_agents` tool discovers all spawned agents:

```python
# Tool parameters - detailed view
{
  "include_details": true
}
```

### Result

```python
{
  "status": "success",
  "count": 3,
  "agents_details": [
    {
      "name": "code-specialist",
      "description": "Expert in writing clean, tested Python code",
      "tools": "Read,Write,Edit,Bash,Grep,Glob",
      "model": "sonnet",
      "file": "/path/to/.claude/agents/code-specialist.md"
    },
    {
      "name": "test-writer",
      "description": "Writes comprehensive test suites",
      "tools": "Read,Write,Edit,Bash",
      "model": "sonnet",
      "file": "/path/to/.claude/agents/test-writer.md"
    },
    {
      "name": "reviewer",
      "description": "Reviews code for quality and best practices",
      "tools": "Read,Grep,Glob",
      "model": "opus",
      "file": "/path/to/.claude/agents/reviewer.md"
    }
  ],
  "message": "Found 3 agent(s). Use invoke_agent to run them or spawn_agent to create new ones."
}
```

For a compact name-only list:

```python
# Tool parameters - names only
{
  "include_details": false
}

# Result
{
  "status": "success",
  "count": 3,
  "agents": ["code-specialist", "test-writer", "reviewer"],
  "message": "Found 3 agent(s): code-specialist, test-writer, reviewer"
}
```

### Multi-Agent Orchestration Example

Here's a complete workflow using all three tools:

```python
# 1. Spawn specialized agents
await spawn_agent(
    name="planner",
    description="Creates detailed implementation plans",
    system_prompt="You analyze requirements and create step-by-step plans..."
)

await spawn_agent(
    name="coder",
    description="Implements code based on plans",
    system_prompt="You write clean, tested production code..."
)

await spawn_agent(
    name="reviewer",
    description="Reviews code quality and suggests improvements",
    system_prompt="You review code for bugs, style, and best practices..."
)

# 2. List available agents
agents = await list_agents(include_details=False)
print(f"Available agents: {agents['agents']}")
# Output: Available agents: ['planner', 'coder', 'reviewer']

# 3. Execute workflow
# Step 1: Planner creates implementation plan
plan_result = await invoke_agent(
    agent_name="planner",
    task_description="Create implementation plan for user authentication system",
    input_data={"requirements": "JWT-based auth with refresh tokens"}
)

# Step 2: Coder implements based on plan
code_result = await invoke_agent(
    agent_name="coder",
    task_description="Implement the authentication system",
    input_data={"plan": plan_result["system_prompt"]}
)

# Step 3: Reviewer checks the implementation
review_result = await invoke_agent(
    agent_name="reviewer",
    task_description="Review authentication implementation for security issues"
)
```

## Agent Execution Flow

Understanding how to use the MCP tools for agent orchestration:

### Discovery Phase (Optional)

Use `list_agents` and `get_agent_invocation` to explore available agents:

```python
# List all available agents
agents_list = await list_agents(include_details=True)
print(f"Found {agents_list['count']} agents")

# Get detailed metadata for a specific agent
metadata = await get_agent_invocation(
    agent_name="code-specialist",
    task_description="Write JSON validator"
)

# metadata contains:
# - agent_config: name, description, tools, model
# - system_prompt: Full instructions for the agent
# - task_invocation: Ready-to-use Task tool parameters
# - next_step: Explicit execution guidance
```

### Execution Phase (Required)

**IMPORTANT**: `get_agent_invocation` does NOT execute agents! Use Claude Code's Task tool:

```python
# This ONLY returns metadata - does NOT execute!
metadata = await get_agent_invocation("code-specialist", "Write validator")

# To ACTUALLY execute the agent, use Task tool:
result = await Task(
    subagent_type="code-specialist",
    description="Write JSON validator",
    prompt="Implement a JSON schema validator with error handling and tests"
)
```

### Hybrid Workflow (Best Practice)

Combine discovery and execution for intelligent orchestration:

```python
# 1. Discover available agents
agents = await list_agents(include_details=False)
print(f"Available: {agents['agents']}")

# 2. Get metadata to decide which agent to use
specialist_meta = await get_agent_invocation(
    "code-specialist", 
    "Write validator",
    response_format="comprehensive"
)
generalist_meta = await get_agent_invocation(
    "general-coder", 
    "Write validator",
    response_format="minimal"
)

# 3. Choose based on metadata (e.g., tools available)
if "Bash" in specialist_meta["agent_config"]["tools"]:
    chosen_agent = "code-specialist"
    invocation = specialist_meta["task_invocation"]
else:
    chosen_agent = "general-coder"
    # Get full invocation for generalist
    full_meta = await get_agent_invocation(
        "general-coder",
        "Write validator",
        response_format="comprehensive"
    )
    invocation = full_meta["task_invocation"]

# 4. Execute the chosen agent with Task tool
result = await Task(
    subagent_type=invocation["subagent_type"],
    description="Write validator",
    prompt=invocation["prompt"]
)
```

### Direct Execution (Simplest)

If you already know which agent to use, skip discovery entirely:

```python
# Just use Task tool directly - no MCP tools needed!
result = await Task(
    subagent_type="code-specialist",
    description="Write JSON validator",
    prompt="Implement a JSON schema validator with comprehensive error handling"
)
```

## Development

### Setup Development Environment

```bash
# Install dependencies with dev tools
uv sync

# Install pre-commit hooks
uv run pre-commit install
```

### Run Quality Checks

Before committing, **always** run:

```bash
uv sync                              # Update dependencies
uv run pre-commit run --all-files    # Lint, format, type check
uv run pytest                        # Run tests
```

Or use the shorthand:

```bash
just build && just typecheck && just test
```

### Run Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=src --cov-report=html

# Specific tests
pytest tests/test_tools.py
pytest -m "not integration"  # Skip integration tests
pytest -xvs                  # Stop on first failure, verbose
```

### Code Standards

This project follows [FastMCP development guidelines](https://gofastmcp.com):

- **Python 3.11+** with full type annotations
- **Ruff** for linting and formatting
- **Pyright** for type checking
- **Pytest** for testing with in-memory transport
- **Pre-commit hooks** enforce code quality

### Project Structure

```
claude-tools-mcp/
├── .claude/              # Claude Code configuration
│   ├── agents/           # Spawned sub-agent definitions
│   ├── commands/         # Custom slash commands
│   └── settings.json     # Hooks configuration
├── src/
│   └── mcp_server/
│       ├── server.py     # Main FastMCP server
│       ├── tools/        # MCP tool implementations
│       ├── resources/    # MCP resources
│       └── agents/       # Agent orchestration logic
├── tests/                # Test suite
├── examples/             # Example usage
├── docs/                 # Documentation
├── pyproject.toml        # Project configuration
└── README.md
```

## Contributing

Contributions are welcome! This project follows FastMCP's development practices.

### Guidelines

1. **Fork and clone** the repository
2. **Create a feature branch**: `git checkout -b feature/my-feature`
3. **Make changes** following code standards
4. **Run quality checks**: `uv run pre-commit run --all-files && uv run pytest`
5. **Commit with clear messages**: Brief, focused commit messages
6. **Push and create PR**: Include description and focused code example

### Commit Standards

- Keep messages brief (headline only preferred)
- Focus on what changed, not how or why
- Run pre-commit hooks before pushing
- Never force-push on collaborative branches

### PR Standards

- 1-2 paragraphs: problem + solution
- Focused code example showing key capability
- No bullet summaries or verbose test plans
- Be opinionated about why the change matters

For detailed guidelines, see [FastMCP Contributing Guide](https://github.com/jlowin/fastmcp/blob/main/CONTRIBUTING.md).

## FAQ

### General Questions

**Q: What happened to invoke_agent?**

A: `invoke_agent` has been deprecated in favor of `get_agent_invocation`. The old name suggested execution, but the tool only returns metadata. The new name is clearer: "get" = read-only, "agent_invocation" = invocation metadata (not execution).

Migration is simple:
```python
# Old (deprecated)
metadata = await invoke_agent("agent-name", "task")

# New (recommended)
metadata = await get_agent_invocation("agent-name", "task")
```

`invoke_agent` still works but will be removed in v3.0.0 (6-12 months).

**Q: Which response_format should I use?**

A: Choose based on your needs:

- **`comprehensive`** (default): Full metadata including agent config, system prompt, task invocation, and next-step guidance. Use when you need complete context or are building orchestration logic.

- **`minimal`**: Just agent_name, task_description, and next_step. Use for quick checks or when you already know the agent well.

- **`invocation_string`**: Just the Task tool command string. Use for convenience when you want to copy-paste the command.

Example:
```python
# Full context
metadata = await get_agent_invocation("agent", "task", response_format="comprehensive")

# Quick check
info = await get_agent_invocation("agent", "task", response_format="minimal")

# Just the command
cmd = await get_agent_invocation("agent", "task", response_format="invocation_string")
```

**Q: What's the difference between get_agent_invocation and Task tool?**

A: `get_agent_invocation` is a metadata/discovery tool that reads agent configuration files. The `Task` tool is Claude Code's execution engine that actually runs agents. Think of it this way:
- `get_agent_invocation` = Looking up a phone number 📖
- `Task` = Actually making the phone call ☎️

**Q: Do I need get_agent_invocation to run agents?**

A: No! You can use the Task tool directly if you know the agent name:
```python
# Direct execution - no get_agent_invocation needed
result = await Task(subagent_type="my-agent", prompt="Do something")
```

`get_agent_invocation` is useful for:
- Discovering what agents are available
- Getting agent metadata before execution
- Building dynamic orchestration logic

**Q: Why doesn't get_agent_invocation execute my agent?**

A: By design. `get_agent_invocation` follows the Single Responsibility Principle - it only handles metadata. Execution is handled by Claude Code's Task tool. This separation allows:
- Flexible discovery without execution overhead
- Using metadata for decision-making before execution
- Compatibility with Claude Code's native agent system

**Q: How do I actually run an agent?**

A: Use Claude Code's Task tool (not an MCP tool):
```python
# Method 1: Direct (simple)
result = await Task(subagent_type="agent-name", prompt="...")

# Method 2: With discovery (sophisticated)
metadata = await get_agent_invocation("agent-name", "task")
result = await Task(
    subagent_type=metadata["agent_name"],
    prompt=metadata["task_invocation"]["prompt"]
)
```

### Tool-Specific Questions

**Q: What does spawn_agent return?**

A: Returns agent file path and status. The agent is immediately available for use with the Task tool.

**Q: What does list_agents return?**

A: Two modes:
- `include_details=true`: Full metadata (name, description, tools, model, file path)
- `include_details=false`: Just agent names

**Q: Can I invoke an agent that hasn't been spawned?**

A: No. `get_agent_invocation` requires the agent file to exist in `.claude/agents/`. Use `spawn_agent` first to create new agents.

### Troubleshooting

**Q: I called get_agent_invocation but nothing happened. Why?**

A: `get_agent_invocation` returns metadata, it doesn't execute. Check the return value:
```python
metadata = await get_agent_invocation("agent", "task")
print(metadata)  # You'll see config, not execution results

# To execute:
result = await Task(subagent_type="agent", prompt="task")
```

**Q: How can I see agent execution logs?**

A: Agent execution happens via Task tool, so logs appear in Claude Code's output, not in MCP server logs. The MCP server only logs metadata operations (spawn, get_agent_invocation, list).

**Q: Can I use these tools outside Claude Code?**

A: The MCP tools (spawn_agent, get_agent_invocation, list_agents) work anywhere MCP is supported. However, actual agent execution requires Claude Code's Task tool, which is Claude Code-specific.

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Links

- **GitHub Repository**: https://github.com/Kirchlive/claude-tools-mcp
- **FastMCP Framework**: https://gofastmcp.com
- **MCP Specification**: https://modelcontextprotocol.io
- **Claude Code Documentation**: https://docs.claude.com/en/docs/claude-code

## Acknowledgments

Built with [FastMCP](https://github.com/jlowin/fastmcp) by Jeremiah Lowin (@jlowin).

Inspired by the need for deeper agent hierarchies in Claude Code workflows.

---

**Status**: MVP - Core agent spawning functionality implemented. Additional tools and features coming soon.