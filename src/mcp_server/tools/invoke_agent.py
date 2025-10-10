"""
Tool for invoking previously spawned Claude Code agents.

This module implements the invoke_agent tool that reads agent definition files
and prepares them for execution via Claude Code's Task tool.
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
        raise FileNotFoundError(f"Agent '{name}' not found. Use spawn_agent to create it first.")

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


async def invoke_agent(
    agent_name: str,
    task_description: str,
    input_data: dict[str, Any] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Read spawned agent configuration and prepare for invocation.

    **IMPORTANT: This tool does NOT execute the agent!**

    This is a metadata tool that reads agent definition files and returns
    structured information. To actually run the agent, use Claude Code's
    Task tool with the returned information.

    Workflow:
    1. invoke_agent("agent-name", "task") -> Get metadata (this tool)
    2. Task(subagent_type="agent-name", prompt="task") -> Execute agent (Task tool)

    Args:
        agent_name: Name of the agent to invoke (must exist in .claude/agents/)
        task_description: Description of the task for the agent to perform
        input_data: Optional dictionary of input data to pass to the agent
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        dict with:
        - status: "success" or "error"
        - agent_name: Name of the agent
        - agent_config: Parsed configuration (name, description, tools, model)
        - system_prompt: Full system prompt from agent file
        - task: The task description
        - input_data: Input data passed to agent
        - suggested_invocation: Formatted string for Task tool (@agent-name task)
        - message: Human-readable status message

    Raises:
        Returns error dict (does not raise exceptions)

    Example:
        # Get agent metadata
        metadata = await invoke_agent(
            agent_name="code-specialist",
            task_description="Write JSON validator",
            input_data={"schema": "api.json"}
        )

        # Then execute with Task tool (separate step!)
        result = await Task(
            subagent_type=metadata["agent_name"],
            prompt=metadata["suggested_invocation"]
        )
    """
    try:
        # Log operation
        if ctx:
            await ctx.info(f"Invoking agent '{agent_name}' for task: {task_description}")

        # Read and parse agent file
        frontmatter, system_prompt = _read_agent_file(agent_name)

        # Build suggested invocation for Task tool
        suggested_invocation = f"@{agent_name} {task_description}"
        if input_data:
            suggested_invocation += (
                f"\n\nInput data: {yaml.dump(input_data, default_flow_style=False)}"
            )

        # Log success
        if ctx:
            await ctx.info(
                f"Agent '{agent_name}' ready for invocation. "
                f"Tools: {frontmatter.get('tools', 'default')}, "
                f"Model: {frontmatter.get('model', 'inherit')}"
            )

        return {
            "status": "success",
            "agent_name": agent_name,
            "agent_config": frontmatter,
            "system_prompt": system_prompt,
            "task": task_description,
            "input_data": input_data or {},
            "suggested_invocation": suggested_invocation,
            "message": (
                f"Agent '{agent_name}' is ready. Use Task tool with: {suggested_invocation}"
            ),
        }

    except FileNotFoundError as e:
        error_msg = str(e)
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_name": agent_name,
            "agent_config": {},
            "system_prompt": "",
            "task": task_description,
            "input_data": input_data or {},
            "suggested_invocation": "",
            "message": f"{error_msg} Available agents can be listed with list_agents tool.",
        }

    except ValueError as e:
        error_msg = f"Invalid agent file: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_name": agent_name,
            "agent_config": {},
            "system_prompt": "",
            "task": task_description,
            "input_data": input_data or {},
            "suggested_invocation": "",
            "message": f"{error_msg} Check agent file format.",
        }
