# Task Orchestrate Next Step Enhancement

## Summary

Added a structured `next_step` field to `task_orchestrate` tool's return value to provide explicit execution guidance to agents. This bridges the gap between orchestration (planning) and execution (Task tool delegation).

## What Changed

### File Modified
- `/mnt/c/Development/claude-tools-mcp/src/mcp_server/tools/task_orchestrate.py`

### Changes Made (Lines 245-285)

1. **Agent Name Retrieval** (Lines 245-250):
   - Extracts agent name from tracker when an agent is assigned
   - Falls back to agent_id if name is not available

2. **Next Step Construction** (Lines 252-272):
   - **When agent assigned**: Provides explicit Task tool execution example
   - **When no agent**: Instructs to assign agent first with examples

3. **Return Value Update** (Line 280):
   - Added `next_step` field to success response dictionary

## Why This Helps

### Problem
The `task_orchestrate` tool creates execution plans but doesn't explicitly tell the agent **how** to execute them. Agents were left inferring that they should use the Task tool, leading to confusion about the handoff between orchestration and execution.

### Solution
The `next_step` field provides:

1. **Clear Action**: Tells agent whether to execute or assign first
2. **Explicit Instruction**: Explains that orchestration ≠ execution
3. **Code Example**: Shows exact Task tool syntax with actual values

### Benefits

- **Reduced Ambiguity**: No guessing about next steps
- **Better UX**: Agents understand the orchestration → execution flow
- **Self-Documenting**: Response includes its own usage guide
- **Error Prevention**: Catches unassigned tasks before execution attempts

## Code Example

### When Agent is Assigned

```python
result = await task_orchestrate(
    task_description="Implement user authentication with JWT tokens",
    agent_id="agent_1234567890_xyz789"
)

# Result contains:
{
    "status": "success",
    "task_id": "task_1234567890_abc123",
    "assigned_agent": "agent_1234567890_xyz789",
    "next_step": {
        "action": "execute_with_task_tool",
        "instruction": "Coordination complete. Now execute the assigned agent using Claude Code's Task tool. This MCP tool only plans—execution requires the Task tool.",
        "example": "Task(subagent_type='code-specialist', description='Implement user authentication with JWT tokens...', prompt='Implement user authentication with JWT tokens')"
    }
}
```

### When No Agent Assigned

```python
result = await task_orchestrate(
    task_description="Review security vulnerabilities"
    # No agent_id or requirements provided
)

# Result contains:
{
    "status": "success",
    "task_id": "task_1234567890_def456",
    "assigned_agent": None,
    "next_step": {
        "action": "assign_agent_first",
        "instruction": "No agent assigned yet. Either specify an agent_id or provide requirements for capability-based matching.",
        "example": "task_orchestrate(task_description='...', agent_id='agent_xxx') or task_orchestrate(..., requirements=['python', 'testing'])"
    }
}
```

## Implementation Details

### Task Preview Truncation
Long task descriptions are truncated to 50 characters in the example to prevent overwhelming output:

```python
task_preview = task_description[:50] + "..." if len(task_description) > 50 else task_description
```

### Fallback Logic
If agent exists but has no name, falls back to agent_id:

```python
agent_name = agent.get('name', assigned_agent_id)
```

### Dual Path Logic
Two distinct next_step structures based on assignment state:
- **Assigned**: Focus on execution with Task tool
- **Unassigned**: Focus on assignment methods

## Testing Recommendations

1. **Test with assigned agent**: Verify example syntax is correct
2. **Test with unassigned task**: Verify guidance is helpful
3. **Test with long descriptions**: Verify truncation works
4. **Test with missing agent name**: Verify fallback to agent_id

## Related Patterns

This follows the same pattern established in `get_agent_invocation` (commit 51b13ba5), creating consistency across tools that coordinate execution.

## Future Enhancements

Consider adding:
- Dependency status in next_step when dependencies exist
- Priority-based execution urgency indicators
- Swarm context in the example syntax
