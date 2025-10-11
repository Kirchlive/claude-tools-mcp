"""
Tool for retrieving agent invocation metadata with flexible output formats.

DEPRECATED: Use prepare_execution instead. This tool will be removed in v3.0.0.

This module implements the get_agent_invocation tool that reads agent definition
files and prepares them for execution via Claude Code's Task tool. It supports
three response formats: comprehensive (full metadata), minimal (essential fields),
and invocation_string (just the command string).
"""

from typing import Any

from fastmcp import Context

from .agent_utils import AgentUtilities


async def get_agent_invocation(
    agent_name: str,
    task_description: str,
    input_data: dict[str, Any] | None = None,
    response_format: str = "comprehensive",
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Retrieve agent invocation metadata with flexible output formatting.

    **DEPRECATED**: This tool is deprecated and will be removed in v3.0.0.
    Please use `prepare_execution` instead, which always returns comprehensive
    metadata without the response_format parameter.

    Migration:
        get_agent_invocation(agent_name="x", task="y", response_format="comprehensive")
        -> prepare_execution(agent_name="x", task_description="y")

        For minimal/invocation_string formats, extract needed fields from
        prepare_execution response.

    **IMPORTANT: This tool does NOT execute the agent!**

    This is a metadata tool that reads agent definition files and returns
    structured information in various formats. To actually run the agent,
    use Claude Code's Task tool with the returned information.

    Workflow:
    1. get_agent_invocation("agent-name", "task") -> Get metadata (this tool)
    2. Task(subagent_type="agent-name", prompt="task") -> Execute agent (Task tool)

    Args:
        agent_name: Name of the agent to invoke (must exist in .claude/agents/)
        task_description: Description of the task for the agent to perform
        input_data: Optional dictionary of input data to pass to the agent
        response_format: Output format - "comprehensive" (default), "minimal", or "invocation_string"
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        Dict with format-specific structure:

        **comprehensive** (default) - Full metadata with guidance:
        {
            "status": "ready",
            "agent_name": str,
            "agent_config": dict,
            "system_prompt": str,
            "task": str,
            "input_data": dict,
            "suggested_invocation": str,
            "next_step": {
                "action": "execute_with_task_tool",
                "instruction": str,
                "example": str
            },
            "message": str
        }

        **minimal** - Essential fields only:
        {
            "status": "ready",
            "agent_name": str,
            "task": str,
            "invocation": str
        }

        **invocation_string** - Just the command string:
        {
            "status": "ready",
            "invocation": str
        }

    Raises:
        Returns error dict (does not raise exceptions)

    Examples:
        # Comprehensive format (full metadata)
        result = await get_agent_invocation(
            agent_name="code-specialist",
            task_description="Write JSON validator",
            response_format="comprehensive"
        )
        # Returns all metadata + execution guidance

        # Minimal format (essential fields)
        result = await get_agent_invocation(
            agent_name="code-specialist",
            task_description="Write JSON validator",
            response_format="minimal"
        )
        # Returns: {"status": "ready", "agent_name": "code-specialist", ...}

        # Invocation string only (quick execution)
        result = await get_agent_invocation(
            agent_name="code-specialist",
            task_description="Write JSON validator",
            response_format="invocation_string"
        )
        # Returns: {"status": "ready", "invocation": "@code-specialist Write JSON validator"}

        # Then execute with Task tool (separate step!)
        result = await Task(
            subagent_type=metadata["agent_name"],
            prompt=metadata["suggested_invocation"]
        )
    """
    # Log deprecation warning
    if ctx:
        await ctx.info(
            "DEPRECATION WARNING: get_agent_invocation is deprecated and will be removed in v3.0.0. "
            "Use prepare_execution instead."
        )

    # Validate response_format
    valid_formats = {"comprehensive", "minimal", "invocation_string"}
    if response_format not in valid_formats:
        error_msg = (
            f"Invalid response_format: '{response_format}'. "
            f"Must be one of: {', '.join(valid_formats)}"
        )
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "error": "invalid_format",
            "message": error_msg,
            "valid_formats": list(valid_formats),
        }

    try:
        # Log operation
        if ctx:
            await ctx.info(
                f"Retrieving agent invocation for '{agent_name}' in '{response_format}' format"
            )

        # Read and parse agent file using utilities
        frontmatter, system_prompt = AgentUtilities.read_agent_file(agent_name)

        # Build suggested invocation using utilities
        suggested_invocation = AgentUtilities.build_agent_invocation(
            agent_name, task_description, input_data
        )

        # Log success
        if ctx:
            await ctx.info(
                f"Agent '{agent_name}' ready for invocation. "
                f"Tools: {frontmatter.get('tools', 'default')}, "
                f"Model: {frontmatter.get('model', 'inherit')}"
            )

        # Build response based on format
        if response_format == "invocation_string":
            # Minimal response: just the invocation string
            return {
                "status": "ready",
                "invocation": suggested_invocation,
            }

        elif response_format == "minimal":
            # Essential fields only
            return {
                "status": "ready",
                "agent_name": agent_name,
                "task": task_description,
                "invocation": suggested_invocation,
            }

        else:  # comprehensive (default)
            # Full metadata with execution guidance
            return {
                "status": "ready",
                "agent_name": agent_name,
                "agent_config": frontmatter,
                "system_prompt": system_prompt,
                "task": task_description,
                "input_data": input_data or {},
                "suggested_invocation": suggested_invocation,
                "next_step": {
                    "action": "execute_with_task_tool",
                    "instruction": (
                        "Use Claude Code's Task tool to execute this agent. "
                        "This MCP tool only provides metadata—execution requires Task tool."
                    ),
                    "example": f"Task(subagent_type='{agent_name}', prompt='{task_description}')",
                },
                "message": (
                    f"Agent '{agent_name}' invocation prepared. "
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
