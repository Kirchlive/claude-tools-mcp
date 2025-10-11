# Migration Guide: claude-tools-mcp → subagent-mcp-tools (v3.0.0)

## Overview

This guide helps you migrate from `claude-tools-mcp` to `subagent-mcp-tools` v3.0.0. The refactoring includes:
- Repository rename
- Tool consolidation (11 → 7 tools, -36%)
- Enhanced response formats with execution guidance
- Code quality improvements

**Timeline**: v2.x → v3.0 (current) → v4.0 (6 months, old names removed)

---

## Breaking Changes

### 1. Repository Name Change

| Old | New |
|-----|-----|
| `claude-tools-mcp` | `subagent-mcp-tools` |

**Impact**: URLs, git remotes, configuration files, import statements

**Action Required**: See sections below for specific update instructions

### 2. Tool Naming Changes

All tool renames are **backward compatible** with deprecation warnings until v4.0.

| Old Tool | New Tool | Migration Complexity |
|----------|----------|---------------------|
| `spawn_agent` | `define_agent` | Low - drop-in replacement |
| `swarm_init` | `init_coordination` | Low - drop-in replacement |
| `task_orchestrate` | `plan_tasks` | Low - backward compatible |
| `task_orchestrate_batch` | `plan_tasks` | Medium - merged, auto-detect |
| `agent_register` | `register_agents` | Medium - merged, auto-detect |
| `agent_register_batch` | `register_agents` | Medium - merged, auto-detect |
| `get_agent_invocation` | `prepare_execution` | Low - backward compatible |
| `get_agent_metadata` | `prepare_execution` | Medium - merged |
| `invoke_agent` | REMOVED | High - use prepare_execution |

### 3. Response Format Changes

**Status Field Values** (non-breaking, additive):

| Tool | Old Status | New Status |
|------|-----------|-----------|
| `define_agent` / `spawn_agent` | "success" | "defined" |
| `init_coordination` / `swarm_init` | "success" | "initialized" |
| `list_agents` | "success" | "listed" |

**New Fields Added** (non-breaking):
- `agent_operational`: boolean (false when defined, not executing)
- `coordination_operational`: boolean (false when initialized)
- `execution_guidance`: object with next-step instructions

---

## Migration Instructions

### Step 1: Update Git Remote

```bash
# Navigate to your local repository
cd /path/to/claude-tools-mcp

# Update remote URL (after GitHub rename)
git remote set-url origin https://github.com/Kirchlive/subagent-mcp-tools.git

# Verify
git remote -v

# Pull to confirm
git pull
```

### Step 2: Update Claude Desktop Configuration

**Update `~/.claude/mcp_servers.json` or `.claude/mcp_servers.json`**:

**Before**:
```json
{
  "mcpServers": {
    "claude-tools-mcp": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/claude-tools-mcp",
      "env": {
        "PYTHONPATH": "/absolute/path/to/claude-tools-mcp"
      }
    }
  }
}
```

**After**:
```json
{
  "mcpServers": {
    "subagent-mcp-tools": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/subagent-mcp-tools",
      "env": {
        "PYTHONPATH": "/absolute/path/to/subagent-mcp-tools"
      }
    }
  }
}
```

**Restart Claude Desktop** after making changes.

### Step 3: Update Tool Names (Optional)

Old tool names still work with deprecation warnings. Update at your own pace.

#### Example 1: spawn_agent → define_agent

**Before**:
```python
result = await client.call_tool("spawn_agent", {
    "name": "coder",
    "description": "Python expert",
    "system_prompt": "You are an expert..."
})
# Expected: result["status"] == "success"
```

**After (Option A - Use new tool)**:
```python
result = await client.call_tool("define_agent", {
    "name": "coder",
    "description": "Python expert",
    "system_prompt": "You are an expert..."
})
# Expected: result["status"] == "defined"
# New: result["agent_operational"] == False
# New: result["execution_guidance"] exists
```

**After (Option B - Keep old tool, get warning)**:
```python
result = await client.call_tool("spawn_agent", {  # Still works!
    "name": "coder",
    "description": "Python expert",
    "system_prompt": "You are an expert..."
})
# Still works, but logs deprecation warning
# Response format updated to v3.0 format
```

#### Example 2: Batch Operations

**Before**:
```python
# Had to use different function
result = await client.call_tool("task_orchestrate_batch", {
    "tasks": [
        {"task_description": "Task 1"},
        {"task_description": "Task 2"}
    ]
})
```

**After**:
```python
# Use consolidated function
result = await client.call_tool("plan_tasks", {
    "tasks": [  # Auto-detects batch mode
        {"task_description": "Task 1"},
        {"task_description": "Task 2"}
    ]
})
```

#### Example 3: Metadata Retrieval

**Before**:
```python
# Three different formats
result = await client.call_tool("get_agent_invocation", {
    "agent_name": "coder",
    "task_description": "Write code",
    "response_format": "comprehensive"  # or "minimal" or "invocation_string"
})
```

**After**:
```python
# Single comprehensive format
result = await client.call_tool("prepare_execution", {
    "agent_name": "coder",
    "task_description": "Write code"
})
# Always returns comprehensive format
# Extract needed fields yourself
```

### Step 4: Update Response Parsing (If Needed)

If your code checks the `status` field:

**Before**:
```python
if result["status"] == "success":
    # Handle success
```

**After**:
```python
# Check for contextual status values
if result["status"] in ["defined", "initialized", "listed", "success"]:
    # Handle success (backward compatible)
```

Or more specifically:
```python
if result["status"] == "defined":  # for define_agent
    print("Agent defined successfully")
    if not result.get("agent_operational", True):  # Check operational flag
        print("Agent not yet executing - use Task tool")
```

### Step 5: Handle New Fields (Optional)

New fields are additive and optional to use:

```python
result = await client.call_tool("define_agent", {...})

# New fields available
print(result["agent_operational"])  # False
print(result["execution_guidance"]["next_action"])  # "execute_agent"
print(result["execution_guidance"]["example"])  # Task tool example
```

---

## Non-Breaking Changes

### Enhanced Response Formats

All tools now return `execution_guidance` with clear next steps:

```python
{
  "execution_guidance": {
    "note": "⚠️ Agent definition created but not executing yet",
    "next_action": "execute_agent",
    "instruction": "To use this agent, call Claude Code's Task tool",
    "example": "Task(subagent_type='code-specialist', prompt='Your task')",
    "documentation": "See README.md for complete workflow"
  }
}
```

### Batch API Consolidation

Batch operations now auto-detect mode based on input type:

```python
# Single mode: Pass dict or string
result = await plan_tasks(tasks={"task_description": "..."})
result = await plan_tasks(tasks="Write tests")

# Batch mode: Pass list
result = await plan_tasks(tasks=[{...}, {...}])
```

---

## Testing Your Migration

### 1. Run Your Existing Code

```bash
# Test against v3.0
python your_script.py

# Check logs for deprecation warnings
```

### 2. Update Tests

Update test assertions for new status values:

```python
# Old
assert result["status"] == "success"

# New
assert result["status"] == "defined"  # or "initialized", "listed"
```

### 3. Validate Installation

```bash
cd /path/to/subagent-mcp-tools
uv sync
uv run pre-commit run --all-files
uv run pytest
```

---

## Deprecation Timeline

| Version | Status | Old Tool Names | New Tool Names |
|---------|--------|---------------|---------------|
| v2.x | Stable | Fully functional | Not available |
| v3.0 (current) | Current | Functional with warnings | Recommended |
| v3.1 | Planned | Louder warnings | Standard |
| v4.0 | Future (6mo) | Removed | Required |

**Recommendation**: Migrate to new tool names within 6 months to avoid breaking changes in v4.0.

---

## Rollback Plan

If you encounter critical issues:

### Option 1: Pin to v2.x

```toml
# pyproject.toml
dependencies = ["claude-tools-mcp==2.9.0"]
```

### Option 2: Revert Git Remote

```bash
git remote set-url origin https://github.com/Kirchlive/claude-tools-mcp.git
git checkout v2.9.0
```

### Option 3: Use Old Configuration

Keep using `claude-tools-mcp` configuration name - the server will still work.

---

## Getting Help

- **Issues**: https://github.com/Kirchlive/subagent-mcp-tools/issues
- **Discussions**: https://github.com/Kirchlive/subagent-mcp-tools/discussions
- **Documentation**: README.md

---

## Summary Checklist

- [ ] Update git remote URL
- [ ] Update Claude Desktop config file
- [ ] Restart Claude Desktop
- [ ] Test existing workflows
- [ ] Update tool names (optional, recommended)
- [ ] Update response parsing if checking `status` field
- [ ] Run tests and fix assertions
- [ ] Review deprecation warnings
- [ ] Plan migration timeline

---

**Migration Complexity**: Low to Medium
**Time Required**: 10-30 minutes
**Breaking Impact**: Minimal (mostly config updates)
**Backward Compatibility**: 100% until v4.0
