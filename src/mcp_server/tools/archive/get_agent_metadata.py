"""
Tool for retrieving metadata from previously spawned Claude Code agents.

DEPRECATED: Use prepare_execution instead. This tool will be removed in v3.0.0.

This module implements the get_agent_metadata tool that reads agent definition files
and returns structured metadata. The clear naming eliminates confusion - this tool
does NOT execute agents, it only retrieves their configuration and metadata.

For actual agent execution, use Claude Code's Task tool with the returned metadata.
"""

from typing import Any

from fastmcp import Context


async def get_agent_metadata(
    agent_name: str,
    task_description: str,
    input_data: dict[str, Any] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Retrieve metadata from a spawned agent configuration.

    **DEPRECATED**: This tool is deprecated and will be removed in v3.0.0.
    Please use `prepare_execution` instead, which provides the same comprehensive
    metadata with a clearer name and simplified API.

    Migration:
        get_agent_metadata(agent_name="x", task_description="y")
        -> prepare_execution(agent_name="x", task_description="y")

    **IMPORTANT: This tool does NOT execute the agent!**

    This is a metadata retrieval tool that reads agent definition files and returns
    structured information. The name clearly indicates its purpose - getting metadata,
    not executing agents.

    To actually run the agent, use Claude Code's Task tool with the returned metadata.

    Workflow:
    1. get_agent_metadata("agent-name", "task") -> Get metadata (this tool)
    2. Task(subagent_type="agent-name", prompt="task") -> Execute agent (Task tool)

    Args:
        agent_name: Name of the agent (must exist in .claude/agents/)
        task_description: Description of the task for the agent to perform
        input_data: Optional dictionary of input data to pass to the agent
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        dict with:
        - status: "ready" or "error"
        - agent_name: Name of the agent
        - agent_config: Parsed configuration (name, description, tools, model)
        - system_prompt: Full system prompt from agent file
        - task: The task description
        - input_data: Input data passed to agent
        - suggested_invocation: Formatted string for Task tool (@agent-name task)
        - next_step: Guidance for executing the agent
        - message: Human-readable status message

    Raises:
        Returns error dict (does not raise exceptions)

    Example:
        # Get agent metadata
        metadata = await get_agent_metadata(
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
    # Log deprecation warning
    if ctx:
        await ctx.info(
            "DEPRECATION WARNING: get_agent_metadata is deprecated and will be removed in v3.0.0. "
            "Use prepare_execution instead."
        )

    # Import here to avoid circular dependency
    from .get_agent_invocation import get_agent_invocation

    # Delegate to get_agent_invocation with comprehensive response format
    return await get_agent_invocation(
        agent_name=agent_name,
        task_description=task_description,
        input_data=input_data,
        response_format="comprehensive",  # Always comprehensive for full metadata
        ctx=ctx,
    )
