"""
DEPRECATED: Backward compatibility wrapper for invoke_agent.

This module provides a deprecated wrapper around get_agent_metadata for
backward compatibility. The invoke_agent function will be removed in v3.0.0.

Please migrate to get_agent_metadata instead.

Migration Guide:
    Old: invoke_agent(agent_name, task_description, input_data)
    New: get_agent_metadata(agent_name, task_description, input_data)

The APIs are identical - only the name has changed to better reflect that
this tool retrieves metadata and does NOT execute agents.
"""

import warnings
from typing import Any

from fastmcp import Context
from mcp_server.tools.get_agent_metadata import get_agent_metadata


async def invoke_agent(
    agent_name: str,
    task_description: str,
    input_data: dict[str, Any] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    DEPRECATED: Use get_agent_metadata instead.

    This function is deprecated and will be removed in v3.0.0.
    Please use get_agent_metadata instead, which has the same API
    but a clearer name that doesn't imply execution.

    The name "invoke_agent" caused confusion as it suggests execution,
    but this tool only retrieves metadata. Use get_agent_metadata for
    clearer semantics.

    Args:
        agent_name: Name of the agent (must exist in .claude/agents/)
        task_description: Description of the task for the agent to perform
        input_data: Optional dictionary of input data to pass to the agent
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        dict with agent metadata (same format as get_agent_metadata)

    Raises:
        DeprecationWarning: Always raised when called

    Example:
        # DEPRECATED - Don't use this!
        metadata = await invoke_agent("agent-name", "task")

        # NEW - Use this instead!
        metadata = await get_agent_metadata("agent-name", "task")
    """
    # Issue deprecation warning
    warnings.warn(
        "invoke_agent is deprecated and will be removed in v3.0.0. "
        "Use get_agent_metadata instead. The APIs are identical - "
        "only the name has changed for clarity.",
        DeprecationWarning,
        stacklevel=2,
    )

    # Log warning to user if context available
    if ctx:
        await ctx.info(
            "⚠️  DEPRECATION: invoke_agent is deprecated. "
            "Please use get_agent_metadata instead. "
            "This wrapper will be removed in v3.0.0."
        )

    # Delegate to get_agent_metadata
    return await get_agent_metadata(
        agent_name=agent_name,
        task_description=task_description,
        input_data=input_data,
        ctx=ctx,
    )
