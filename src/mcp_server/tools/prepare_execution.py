"""
Consolidated tool for preparing agent execution with full metadata.

This module replaces both get_agent_invocation and get_agent_metadata with a
single unified API that always returns comprehensive metadata. Simplifies the
API by removing the response_format parameter.
"""

from pathlib import Path
from typing import Any

import yaml

from fastmcp import Context


def _read_agent_file(name: str) -> tuple[dict[str, Any], str]:
    """
    Read and parse agent definition file.

    Args:
        name: Agent name

    Returns:
        Tuple of (frontmatter dict, system prompt)

    Raises:
        FileNotFoundError: If agent file doesn't exist
        ValueError: If file format is invalid
    """
    agents_dir = Path(".claude/agents")
    agent_path = agents_dir / f"{name}.md"

    if not agent_path.exists():
        raise FileNotFoundError(f"Agent '{name}' not found. Use define_agent to create it first.")

    content = agent_path.read_text(encoding="utf-8")

    # Parse YAML frontmatter
    if not content.startswith("---\n"):
        raise ValueError(f"Agent file '{name}' has invalid format (missing frontmatter)")

    parts = content.split("---\n", 2)
    if len(parts) < 3:
        raise ValueError(f"Agent file '{name}' has invalid format")

    try:
        frontmatter = yaml.safe_load(parts[1])
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in agent '{name}': {e}") from e

    system_prompt = parts[2].strip()

    return frontmatter, system_prompt


async def prepare_execution(
    agent_name: str,
    task_description: str,
    input_data: dict[str, Any] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Prepare agent for execution with full metadata.

    **IMPORTANT: This tool does NOT execute the agent!**

    This is a metadata tool that reads agent definition files and returns
    comprehensive information for execution. To actually run the agent,
    use Claude Code's Task tool with the returned metadata.

    This tool consolidates get_agent_invocation and get_agent_metadata by
    always returning comprehensive metadata. The response_format parameter
    has been removed - users can extract needed fields from the full response.

    Workflow:
    1. prepare_execution("agent-name", "task") -> Get metadata (this tool)
    2. Task(subagent_type="agent-name", prompt="task") -> Execute agent (Task tool)

    Args:
        agent_name: Name of the agent (must exist in .claude/agents/)
        task_description: Description of the task for the agent to perform
        input_data: Optional dictionary of input data to pass to the agent
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "ready" or "error"
            - agent_name: Name of the agent
            - agent_config: Parsed configuration (name, description, tools, model)
            - system_prompt: Full system prompt from agent file
            - task: The task description
            - input_data: Input data passed to agent
            - suggested_invocation: Formatted string for Task tool (@agent-name task)
            - execution_guidance: Clear instructions on how to execute
            - message: Human-readable status message

    Examples:
        # Get comprehensive metadata
        >>> metadata = await prepare_execution(
        ...     agent_name="code-specialist",
        ...     task_description="Write JSON validator",
        ...     input_data={"schema": "api.json"}
        ... )
        >>> print(metadata["agent_name"])
        code-specialist
        >>> print(metadata["execution_guidance"]["action"])
        execute_with_task_tool

        # Then execute with Task tool (separate step!)
        >>> result = await Task(
        ...     subagent_type=metadata["agent_name"],
        ...     prompt=metadata["suggested_invocation"]
        ... )
    """
    try:
        # Log operation
        if ctx:
            await ctx.info(f"Preparing execution for agent '{agent_name}'")

        # Read and parse agent file
        frontmatter, system_prompt = _read_agent_file(agent_name)

        # Build suggested invocation for Task tool
        suggested_invocation = f"@{agent_name} {task_description}"
        if input_data:
            suggested_invocation += (
                f"\n\nInput data: {yaml.dump(input_data, default_flow_style=False)}"
            )

        # Truncate task description for example
        task_preview = (
            task_description[:50] + "..." if len(task_description) > 50 else task_description
        )

        # Build execution guidance
        execution_guidance = {
            "action": "execute_with_task_tool",
            "instruction": (
                "Use Claude Code's Task tool to execute this agent. "
                "This MCP tool only provides metadata—execution requires Task tool."
            ),
            "example": f"Task(subagent_type='{agent_name}', description='{task_preview}', prompt='{task_description}')",
            "workflow": [
                "1. Review agent configuration and system prompt",
                "2. Confirm task description matches agent capabilities",
                "3. Use Task tool with suggested_invocation",
                "4. Monitor agent execution and results",
            ],
        }

        # Log success
        if ctx:
            await ctx.info(
                f"Agent '{agent_name}' ready for execution. "
                f"Tools: {frontmatter.get('tools', 'default')}, "
                f"Model: {frontmatter.get('model', 'inherit')}"
            )

        return {
            "status": "ready",
            "agent_name": agent_name,
            "agent_config": frontmatter,
            "system_prompt": system_prompt,
            "task": task_description,
            "input_data": input_data or {},
            "suggested_invocation": suggested_invocation,
            "execution_guidance": execution_guidance,
            "message": (
                f"Agent '{agent_name}' execution prepared. "
                f"Use Task tool with: {suggested_invocation}"
            ),
        }

    except FileNotFoundError as e:
        error_msg = str(e)
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "error": "agent_not_found",
            "agent_name": agent_name,
            "message": f"{error_msg} Available agents can be listed with list_agents tool.",
        }

    except ValueError as e:
        error_msg = f"Invalid agent file: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "error": "invalid_agent_file",
            "agent_name": agent_name,
            "message": f"{error_msg} Check agent file format.",
        }

    except Exception as e:
        error_msg = f"Failed to prepare execution: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_name": agent_name,
            "message": error_msg,
        }
