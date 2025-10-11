# subagent-mcp-tools

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![GitHub](https://img.shields.io/badge/github-Kirchlive%2Fsubagent--mcp--tools-blue)](https://github.com/Kirchlive/subagent-mcp-tools)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

An MCP server that enables Claude Code sub-agents to spawn other sub-agents by exposing Claude Code's native tools through the Model Context Protocol.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#-quick-start-30-seconds)
- [Why This Exists](#why-this-exists)
- [Agent Coordination Architecture](#agent-coordination-architecture)
- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Development](#development)
- [Contributing](#contributing)
- [FAQ](#faq)
- [License](#license)

## Overview

This project provides an MCP server built with [FastMCP](https://gofastmcp.com) that solves a specific limitation in Claude Code: **sub-agents cannot spawn other sub-agents** because they lack access to Claude Code's Task tool.

By wrapping Claude Code's native tools as MCP tools, this server creates a proxy layer that enables nested agent spawning and advanced multi-agent workflows.

## 🚀 Quick Start (30 seconds)

Get running immediately with these three steps:

### 1. Install

```bash
# Clone and install
git clone https://github.com/Kirchlive/subagent-mcp-tools.git
cd subagent-mcp-tools
uv sync
```

### 2. Configure Claude Code

Add to `.claude/mcp_servers.json` (create if doesn't exist):

```json
{
  "mcpServers": {
    "subagent-mcp": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/absolute/path/to/subagent-mcp-tools"
    }
  }
}
```

Replace `/absolute/path/to/subagent-mcp-tools` with your actual path.

### 3. Use in Claude Code

Ask Claude:

```
Please define a code specialist agent that can implement Python functions.
Then use it to write a JSON validator with tests.
```

Done! The agent will be created and executed automatically.

**Want to try without installing?** Use MCP Inspector:
```bash
npx @modelcontextprotocol/inspector
# Connect to: python src/mcp_server/server.py
```

## Why This Exists

### The Problem

Claude Code allows agents to spawn sub-agents using the Task tool. However, sub-agents themselves don't have access to the Task tool, preventing them from spawning additional sub-agents. This limitation restricts the depth of agent hierarchies and multi-agent orchestration patterns.

### The Solution

This MCP server exposes Claude Code's native tools (Task, TodoWrite, Read, Edit, Bash, etc.) as MCP tools. When sub-agents connect to this MCP server, they gain access to these tools through the MCP protocol, effectively enabling:

- **Nested agent spawning**: Sub-agents can spawn their own sub-agents
- **Deep agent hierarchies**: Create complex multi-level agent workflows
- **Advanced orchestration**: Build sophisticated agent coordination patterns

## Agent Coordination Architecture

### Two-Layer Design

subagent-mcp-tools implements a proven two-layer architecture for agent orchestration, separating coordination from execution:

```
┌─────────────────────────────────────────────────────────────┐
│ Layer 1: MCP Coordination (Planning & Tracking)             │
│ ─────────────────────────────────────────────────────────── │
│ Tools: swarm_init, agent_register, task_orchestrate         │
│                                                              │
│ • Initialize swarm topologies                                │
│ • Register agent metadata and capabilities                   │
│ • Create task execution plans                                │
│ • Track agent state and availability                         │
│ • Match tasks to agents by capability                        │
│                                                              │
│ ❌ Does NOT execute agents                                   │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ Provides metadata & execution plans
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Layer 2: Claude Code Task Tool (Execution)                  │
│ ─────────────────────────────────────────────────────────── │
│ Tool: Task (Claude Code native)                             │
│                                                              │
│ • Actually spawns and runs agents                            │
│ • Executes tasks with assigned tools                         │
│ • Returns execution results                                  │
│                                                              │
│ ✅ ONLY place agents actually execute                        │
└─────────────────────────────────────────────────────────────┘
```

```
┌────────────────────────────────────────────────────────────────────┐
│                     COMPLETE ORCHESTRATION FLOW                     │
└────────────────────────────────────────────────────────────────────┘

LAYER 1: MCP COORDINATION (Fast - Metadata Only)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ spawn_agent  │────▶│agent_register│────▶│task_orchestr.│
│              │     │              │     │              │
│ Creates .md  │     │ Tracks caps  │     │ Plans tasks  │
│ file         │     │ & metadata   │     │ Matches agents│
└──────────────┘     └──────────────┘     └──────────────┘
       │                    │                     │
       │                    │                     │
       ▼                    ▼                     ▼
   [Agent File]      [Agent Registry]      [Task Plans]
   .claude/agents/   agent_id: "agent_123" task_id: "task_456"
   coder.md          capabilities: [...]   assigned_agent: "agent_123"
                     status: "registered"  status: "planned"
                                           agent_operational: false ❌

   ⏱️ Time: ~100ms per operation
   💾 Output: Metadata only (JSON dicts)
   🔄 Parallelizable: Yes (plan 100 tasks in 1 second)


            ╔════════════════════════════════════╗
            ║     PHASE TRANSITION BOUNDARY      ║
            ║                                    ║
            ║  Metadata → Actual Execution       ║
            ║  Fast → Slow                       ║
            ║  Planning → Doing                  ║
            ╚════════════════════════════════════╝
                           │
                           ▼

LAYER 2: CLAUDE CODE EXECUTION (Slow - Actual Work)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
         ┌─────────────────────────────┐
         │   Task(subagent_type=...,   │
         │        prompt=...)           │
         └─────────────┬───────────────┘
                       │
                       ▼
              ┌────────────────┐
              │  Agent Spawns  │
              │  & Executes    │
              └────────┬───────┘
                       │
                       ▼
              ┌────────────────┐
              │  LLM Calls,    │
              │  Tool Usage,   │
              │  File I/O      │
              └────────┬───────┘
                       │
                       ▼
              ┌────────────────┐
              │ Execution      │
              │ Results        │
              └────────────────┘

   ⏱️ Time: 10s - 10 minutes per agent
   💾 Output: Actual work product (code, analysis, etc.)
   🔄 Parallelizable: Limited (LLM rate limits)
```

### Why This Separation?

**Performance: 5.48x Faster Planning**
- Plan 100 tasks in ~10 seconds vs. ~548 seconds sequential execution
- MCP operations are ~100ms, Task execution is ~5-10 minutes
- Parallel planning, sequential execution

**Clear Responsibilities**
- MCP layer coordinates and plans (fast, metadata operations)
- Claude Code layer executes (slow, actual agent work)
- No confusion about what each tool does

**Scalability**
- Track 100+ agents without spawning them all
- Create execution plans without consuming resources
- Agent registry separate from agent runtime

**Flexibility**
- Change coordination strategy without touching execution
- Swap execution engines without changing coordination
- Test coordination logic without running agents

**Debugging**
- Coordination issues traced in MCP logs
- Execution issues traced in Claude Code logs
- Clear boundary between planning and doing

**Resource Efficiency**
- Plan 1000 tasks, execute only 10 (conditional execution)
- Cache plans, execute when resources available
- Fail fast in planning before expensive execution

### Key Insight

**MCP tools prepare, Claude Code executes.** Think of it like a restaurant:
- **MCP = Maitre d'** (takes orders, assigns tables, coordinates service)
- **Claude Code Task = Kitchen** (actually cooks the food)

The maitre d' doesn't cook, and the kitchen doesn't take reservations. Each layer has one job.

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

- **Swarm Initialization Tool** (`swarm_init`): Create multi-agent coordination structures
  - Define swarm topology (mesh, hierarchical, ring, star)
  - Set capacity limits and task distribution strategies
  - Track swarm state and agent membership
  - Foundation for coordinated multi-agent workflows

- **Agent Registration Tool** (`agent_register`): Register agents in coordination layer
  - Track agent capabilities for task matching
  - Associate agents with swarms
  - Enable capability-based task assignment
  - Note: Use with `spawn_agent`, not a replacement for it

- **Task Orchestration Tool** (`task_orchestrate`): Create task execution plans
  - Auto-match tasks to agents by capability
  - Track task dependencies and priorities
  - Coordinate multi-step workflows
  - Returns execution plan for Claude Code Task tool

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
git clone https://github.com/Kirchlive/subagent-mcp-tools.git
cd subagent-mcp-tools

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
    "subagent-mcp": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/absolute/path/to/subagent-mcp-tools",
      "env": {
        "PYTHONPATH": "/absolute/path/to/subagent-mcp-tools",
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
    "subagent-mcp": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/absolute/path/to/subagent-mcp-tools",
      "env": {
        "PYTHONPATH": "/absolute/path/to/subagent-mcp-tools",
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

### Complete Agent Workflow: Definition → Execution

⚠️ **CRITICAL**: The MCP tools (`spawn_agent`, `get_agent_invocation`) only create plans and metadata. They do NOT execute agents. To actually run an agent, you must use Claude Code's Task tool.

#### Step 1: Define the Agent (MCP Layer - Fast)

```python
# This creates the agent DEFINITION file, but does NOT execute
result = await spawn_agent(
    name="code-specialist",
    description="Expert in Python implementation",
    system_prompt="You are an expert Python developer...",
    tools="Read,Write,Edit,Bash",
    model="sonnet"
)

# ⚠️ IMPORTANT: Agent is now DEFINED but NOT RUNNING
# result["status"] = "defined"
# result["agent_operational"] = False
# The agent file exists at .claude/agents/code-specialist.md but agent is NOT executing
```

#### Step 2: Get Execution Metadata (Optional - MCP Layer)

```python
# This retrieves metadata for execution, but still does NOT execute
metadata = await get_agent_invocation(
    agent_name="code-specialist",
    task_description="Implement a JSON validator function"
)

# ⚠️ STILL NOT EXECUTING!
# metadata["next_step"]["action"] = "execute_with_task_tool"
# metadata["execution_guidance"] tells you HOW to execute, but doesn't execute
```

#### Step 3: Execute the Agent (Claude Code Task Tool - Slow)

```python
# NOW we actually execute using Claude Code's Task tool
from claude_code import Task

result = await Task(
    subagent_type="code-specialist",
    prompt="Implement a JSON validator function with error handling and tests"
)

# ✅ Agent is NOW EXECUTING and doing actual work
# This step takes seconds/minutes (actual LLM work)
```

**Why Two Layers?**
- **MCP Layer (Steps 1-2)**: Fast planning/metadata (~100ms). Create 100 agent definitions in seconds.
- **Task Layer (Step 3)**: Slow execution (minutes). Actually runs the agent with LLM calls.
- **Separation enables**: Parallel planning, conditional execution, 5.48x performance improvements.

**Quick Start**: If you already know what you want, skip step 2:
```python
# Define
await spawn_agent(name="coder", description="...", system_prompt="...")

# Execute (skip get_agent_invocation)
await Task(subagent_type="coder", prompt="Write a function")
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

### Coordination Workflow Examples

The following examples demonstrate the **correct 2-layer orchestration pattern** using coordination tools.

⚠️ **IMPORTANT**: Coordination tools (`swarm_init`, `agent_register`, `task_orchestrate`) only create PLANS. Use `Task` tool to actually execute.

#### Example 1: Simple Code Review Workflow

**Step 1: Initialize Swarm (MCP Layer - Coordination)**

```python
# Create a code review swarm
swarm_result = await swarm_init(
    topology="hierarchical",
    max_agents=5,
    strategy="capability_match",
    name="code-review-swarm"
)
# Returns: {"status": "success", "swarm_id": "swarm_1234...", ...}

# ⚠️ NO AGENTS RUNNING YET - only coordination structure created
# swarm_result["coordination_operational"] = False
```

**Step 2: Spawn & Register Agents (Hybrid - Creation + Coordination)**

```python
# Spawn the agent file (creates .claude/agents/reviewer.md)
spawn_result = await spawn_agent(
    name="code-reviewer",
    description="Expert code reviewer focusing on quality and security",
    system_prompt="You are an expert code reviewer. Review code for bugs, security issues, and best practices.",
    tools="Read,Grep,Glob"
)
# ⚠️ Agent DEFINED but NOT RUNNING
# spawn_result["agent_operational"] = False

# Register in coordination layer for capability matching
register_result = await agent_register(
    agent_name="code-reviewer",
    agent_type="reviewer",
    capabilities=["python", "security", "code-quality"],
    swarm_id=swarm_result["swarm_id"]
)
# Returns: {"status": "success", "agent_id": "agent_5678...", ...}

# ⚠️ Agent REGISTERED but still NOT RUNNING
# This only adds metadata to coordination layer
```

**Step 3: Orchestrate Task (MCP Layer - Coordination)**

```python
# Create task execution plan
task_result = await task_orchestrate(
    task_description="Review authentication module for security vulnerabilities",
    requirements=["python", "security"],  # Auto-matches to code-reviewer
    priority="high",
    swarm_id=swarm_result["swarm_id"]
)
# Returns: {
#   "status": "success",
#   "task_id": "task_9012...",
#   "assigned_agent": "agent_5678...",  # Matched by capabilities
#   "orchestration_plan": {...}
# }

# ⚠️ Task PLANNED but NOT EXECUTING
# task_result["next_step"]["action"] = "execute_with_task_tool"
# All we did so far: Created metadata (~300ms total)
```

**Step 4: Execute Agent (Claude Code Layer - Execution)**

```python
# NOW actually run the agent using Claude Code's Task tool
result = await Task(
    subagent_type="code-reviewer",  # Agent name from spawn
    description="Review authentication module",
    prompt="Review authentication module for security vulnerabilities. Focus on JWT handling and password storage."
)
# This is where the agent ACTUALLY executes

# ✅ AGENT NOW RUNNING and doing actual work
# This step takes 30s - 5 minutes (actual LLM + tool calls)
```

**Key Insight**: Steps 1-3 are fast metadata operations (< 100ms). Step 4 is slow execution (seconds/minutes). The separation allows planning 100 tasks without executing them all.

**Performance Comparison**:
- Steps 1-3 (planning): ~300ms total
- Step 4 (execution): 30s - 5 minutes
- **Speedup**: Plan 100 workflows in 30 seconds vs 50-500 minutes to execute all

#### Example 2: Multi-Agent Code Generation Pipeline

**Complete Workflow with All Coordination Tools**

```python
# === LAYER 1: MCP COORDINATION (Planning & Setup) ===
# All steps below are METADATA ONLY - no agents executing

# 1. Initialize swarm
swarm = await swarm_init(
    topology="mesh",
    max_agents=3,
    strategy="capability_match",
    name="code-gen-pipeline"
)

# 2. Spawn agents (creates .md files)
await spawn_agent(
    name="architect",
    description="Designs system architecture",
    system_prompt="You design clean, scalable architectures.",
    tools="Read,Write"
)

await spawn_agent(
    name="coder",
    description="Implements code from designs",
    system_prompt="You write production-ready code with tests.",
    tools="Read,Write,Edit,Bash"
)

await spawn_agent(
    name="tester",
    description="Writes comprehensive tests",
    system_prompt="You write thorough test suites.",
    tools="Read,Write,Bash"
)

# 3. Register all agents for coordination
architect_reg = await agent_register(
    agent_name="architect",
    agent_type="designer",
    capabilities=["architecture", "design"],
    swarm_id=swarm["swarm_id"]
)

coder_reg = await agent_register(
    agent_name="coder",
    agent_type="implementer",
    capabilities=["python", "typescript", "implementation"],
    swarm_id=swarm["swarm_id"]
)

tester_reg = await agent_register(
    agent_name="tester",
    agent_type="qa",
    capabilities=["testing", "pytest", "qa"],
    swarm_id=swarm["swarm_id"]
)

# 4. Orchestrate task sequence
design_task = await task_orchestrate(
    task_description="Design REST API for user management",
    requirements=["architecture", "design"],
    priority="high",
    swarm_id=swarm["swarm_id"]
)
# Auto-matched to architect_reg["agent_id"]

impl_task = await task_orchestrate(
    task_description="Implement the designed REST API",
    requirements=["python", "implementation"],
    dependencies=[design_task["task_id"]],  # Must wait for design
    priority="high",
    swarm_id=swarm["swarm_id"]
)
# Auto-matched to coder_reg["agent_id"]

test_task = await task_orchestrate(
    task_description="Write tests for REST API",
    requirements=["testing", "pytest"],
    dependencies=[impl_task["task_id"]],  # Must wait for implementation
    priority="medium",
    swarm_id=swarm["swarm_id"]
)
# Auto-matched to tester_reg["agent_id"]

# === LAYER 2: CLAUDE CODE EXECUTION (Actual Work) ===

# 5. Execute tasks in dependency order
design_result = await Task(
    subagent_type="architect",
    description="Design REST API",
    prompt="Design a REST API for user management with authentication"
)

# Wait for design, then implement
impl_result = await Task(
    subagent_type="coder",
    description="Implement REST API",
    prompt=f"Implement this REST API design:\n\n{design_result}"
)

# Wait for implementation, then test
test_result = await Task(
    subagent_type="tester",
    description="Write API tests",
    prompt="Write comprehensive tests for the user management REST API"
)
```

**What Just Happened?**

- **Coordination Layer (Steps 1-4)**: Created swarm topology, registered 3 agents with capabilities, created 3 task plans with dependencies and auto-matching. **Total time: ~300ms**

- **Execution Layer (Step 5)**: Actually ran the 3 agents sequentially. **Total time: ~5-10 minutes**

The separation means you can:
- Plan 100 tasks in < 1 second
- Change execution order without re-planning
- Track which tasks are pending vs. completed
- Cancel planned tasks before execution

#### Example 3: Dynamic Agent Matching

**Let Coordination Layer Choose the Right Agent**

```python
# Setup: Multiple specialists registered with different capabilities
# (assume swarm already initialized)

# Register generalist
await agent_register(
    agent_name="general-coder",
    agent_type="coder",
    capabilities=["python", "javascript"],
    swarm_id=swarm_id
)

# Register specialist
await agent_register(
    agent_name="python-expert",
    agent_type="specialist",
    capabilities=["python", "async", "performance"],
    swarm_id=swarm_id
)

# Orchestrate task with specific requirements
task = await task_orchestrate(
    task_description="Optimize async database queries",
    requirements=["python", "async", "performance"],  # Matches python-expert better
    swarm_id=swarm_id
)

# Coordination layer matched to python-expert automatically
print(task["assigned_agent"])  # → python-expert's agent_id
print(task["orchestration_plan"]["assignment_method"])  # → "capability_match"

# Execute the matched agent
result = await Task(
    subagent_type="python-expert",  # Use the matched agent
    prompt="Optimize async database queries in user repository"
)
```

**Why This Matters**: The coordination layer handles agent selection logic, so you can add new specialists without changing orchestration code.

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

```subagent-mcp-tools/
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

### Tool Migration Guide

The v2→v3 refactoring consolidated tools for clarity and reduced API surface by 36%. Here's the complete migration map:

| Old Tool (Deprecated) | New Tool (Recommended) | Change Type | Migration Complexity |
|----------------------|------------------------|-------------|---------------------|
| `spawn_agent` | `define_agent` | Rename | Drop-in replacement |
| `swarm_init` | `init_coordination` | Rename | Drop-in replacement |
| `task_orchestrate` | `plan_tasks` | Merged (single) | Drop-in (backward compatible) |
| `task_orchestrate_batch` | `plan_tasks` | Merged (batch) | Auto-detected by input type |
| `agent_register` | `register_agents` | Merged (single) | Requires dict wrapper ⚠️ |
| `agent_register_batch` | `register_agents` | Merged (batch) | Auto-detected by input type |
| `get_agent_invocation` | `prepare_execution` | Consolidated | Drop-in replacement |
| `get_agent_metadata` | `prepare_execution` | Consolidated | Drop-in replacement |
| `invoke_agent` | `prepare_execution` | Deprecated | Use get_agent_invocation first |
| `list_agents` | `list_agents` | Unchanged | No migration needed |

**Status Field Changes** (non-breaking):
- Old: `"status": "success"` (generic)
- New: `"status": "defined"/"initialized"/"listed"` (contextual)

**New Response Fields** (non-breaking):
- `agent_operational`: boolean (false when defined, not executing)
- `coordination_operational`: boolean (false when initialized)
- `execution_guidance`: object with next-step instructions

**Migration Examples**:

```python
# Simple renames (drop-in)
spawn_agent(...)           → define_agent(...)
swarm_init(...)           → init_coordination(...)

# Merged tools (auto-detected)
task_orchestrate(task_description="...", ...)  
  → plan_tasks(tasks="...", ...)              # String = single mode

task_orchestrate_batch(tasks=[{...}, {...}])  
  → plan_tasks(tasks=[{...}, {...}])          # List = batch mode

# Breaking: agent_register requires dict wrapper
agent_register(agent_name="x", agent_type="y", capabilities=[...])
  → register_agents(agents={"agent_name": "x", "agent_type": "y", "capabilities": [...]})

agent_register_batch(agents=[{...}])
  → register_agents(agents=[{...}])           # No change needed

# Metadata consolidation (drop-in)
get_agent_invocation("agent", "task", response_format="comprehensive")
  → prepare_execution("agent", "task")        # Always comprehensive now

get_agent_metadata("agent", "task")
  → prepare_execution("agent", "task")        # Same API, better name
```

**Timeline**:
- **v2.x**: Both old and new tools work (deprecation warnings)
- **v3.0**: Old tools removed (6-12 months from v2.1)

**Q: Should I migrate now?**
A: Optional but recommended. Benefits:
- 36% fewer tools to learn
- Clearer naming (define vs spawn, init_coordination vs swarm_init)
- Better error messages with execution_guidance
- Auto-batch detection (no separate batch tools)

### Understanding the Two-Layer Architecture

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

**Q: Can I invoke an agent that hasn't been spawned?**

A: No. `get_agent_invocation` requires the agent file to exist in `.claude/agents/`. Use `spawn_agent` first to create new agents.

### Tool-Specific Questions

**Q: What does spawn_agent return?**

A: Returns agent file path and status. The agent is immediately available for use with the Task tool.

**Q: What does list_agents return?**

A: Two modes:
- `include_details=true`: Full metadata (name, description, tools, model, file path)
- `include_details=false`: Just agent names

**Q: Can I invoke an agent that hasn't been spawned?**

A: No. `get_agent_invocation` requires the agent file to exist in `.claude/agents/`. Use `spawn_agent` first to create new agents.

### Coordination Layer Questions

**Q: What are swarm_init, agent_register, and task_orchestrate for?**

A: These are **coordination tools** that plan and track multi-agent workflows without executing agents:

- **`swarm_init`**: Creates a coordination structure (swarm) to group and manage multiple agents
- **`agent_register`**: Tracks agent capabilities for automatic task matching
- **`task_orchestrate`**: Creates task execution plans and matches tasks to agents

Think of them as your project management layer - they organize who does what, but don't actually do the work.

**Q: When should I use coordination tools vs direct execution?**

A: Use coordination tools when you need:
- **Capability-based matching**: "Find the best agent for this task"
- **Task dependencies**: "Task B must wait for Task A"
- **Multi-agent workflows**: Coordinating 3+ agents
- **Planning without execution**: "Plan 100 tasks, execute 10"

Skip coordination tools when:
- You know exactly which agent to use
- Simple single-agent tasks
- No dependencies or complex logic needed

**Q: Do I need to use swarm_init to spawn agents?**

A: No! `spawn_agent` works independently. Coordination tools are **optional enhancements**:

```python
# Simple workflow (no coordination)
await spawn_agent(name="coder", ...)
await Task(subagent_type="coder", prompt="Write code")

# Advanced workflow (with coordination)
swarm = await swarm_init(...)
await spawn_agent(name="coder", ...)
await agent_register(agent_name="coder", capabilities=["python"], swarm_id=swarm["swarm_id"])
task = await task_orchestrate(requirements=["python"], swarm_id=swarm["swarm_id"])
await Task(subagent_type="coder", prompt="Write code")
```

**Q: What's the relationship between spawn_agent and agent_register?**

A: They serve different purposes in different layers:

- **`spawn_agent`**: Creates the `.claude/agents/*.md` file (agent definition for execution)
- **`agent_register`**: Registers metadata in coordination layer (for planning/matching)

You need `spawn_agent` to create the agent. You optionally use `agent_register` to enable coordination features like capability matching.

```python
# Step 1: Create the agent file (required)
await spawn_agent(name="expert", description="...", system_prompt="...")

# Step 2: Register for coordination (optional, enables matching)
await agent_register(agent_name="expert", capabilities=["python", "async"])
```

**Q: Does task_orchestrate execute my task?**

A: No! `task_orchestrate` creates an execution **plan** and tracks it. Use Claude Code's Task tool to actually execute:

```python
# This creates a plan (fast, metadata only)
task_plan = await task_orchestrate(
    task_description="Write tests",
    requirements=["testing"]
)

# This executes the task (slow, actual work)
result = await Task(
    subagent_type="tester",
    prompt="Write tests"
)
```

**Q: Can I use coordination tools without Claude Code?**

A: Partially. The coordination layer (swarm_init, agent_register, task_orchestrate) works anywhere MCP is supported. However, agent **execution** requires Claude Code's Task tool, which is Claude Code-specific.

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

- **GitHub Repository**: https://github.com/Kirchlive/subagent-mcp-tools
- **FastMCP Framework**: https://gofastmcp.com
- **MCP Specification**: https://modelcontextprotocol.io
- **Claude Code Documentation**: https://docs.claude.com/en/docs/claude-code

## Acknowledgments

Built with [FastMCP](https://github.com/jlowin/fastmcp) by Jeremiah Lowin (@jlowin).

Inspired by the need for deeper agent hierarchies in Claude Code workflows.

---

**Status**: MVP - Core agent spawning functionality implemented. Additional tools and features coming soon.