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

### Planned (Post-MVP)

- **Additional Tool Wrappers**: TodoWrite, Read, Edit, Bash, and more
- **Agent Management**: List, query, and terminate spawned agents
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
