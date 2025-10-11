"""
Tool for registering agent metadata in the coordination system.

DEPRECATED: Use register_agents instead. This tool will be removed in v3.0.0.

This module implements the agent_register tool that tracks agent
metadata for coordination purposes. Note: This does NOT create the
.md agent file - use spawn_agent for that. This is for tracking
existing agents in the coordination layer.
"""

from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


async def agent_register(
    agent_name: str,
    agent_type: str,
    capabilities: list[str] | None = None,
    swarm_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Register an agent in the coordination tracking system.

    **DEPRECATED**: This tool is deprecated and will be removed in v3.0.0.
    Please use `register_agents` instead, which provides a unified API.

    Migration:
        agent_register(agent_name="x", agent_type="y", ...)
        -> register_agents(agents={"agent_name": "x", "agent_type": "y", ...})

    This tool registers agent metadata for coordination and capability matching.
    It does NOT create the .claude/agents/*.md file - use spawn_agent for that.
    This is specifically for tracking agents in the coordination layer.

    Args:
        agent_name: Agent identifier (should match the spawned agent's name)
        agent_type: Agent type/role (e.g., "coder", "tester", "reviewer", "orchestrator")
        capabilities: List of agent capabilities for matching
            (e.g., ["python", "testing", "code-review"])
        swarm_id: Optional swarm ID to join this agent to a swarm
        metadata: Optional additional metadata as key-value pairs
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "success" or "error"
            - agent_id: Generated unique agent identifier
            - agent_name: The registered agent name
            - registration_status: Registration result
            - message: Human-readable status message

    Example:
        >>> # First spawn the agent file
        >>> spawn_result = await spawn_agent(
        ...     name="code-specialist",
        ...     description="Expert code implementation",
        ...     system_prompt="..."
        ... )
        >>> # Then register it for coordination
        >>> result = await agent_register(
        ...     agent_name="code-specialist",
        ...     agent_type="coder",
        ...     capabilities=["python", "typescript", "testing"],
        ...     swarm_id="swarm_1234567890_abc123"
        ... )
        >>> print(result["agent_id"])
        agent_1234567890_xyz789
    """
    # Log deprecation warning
    if ctx:
        await ctx.info(
            "DEPRECATION WARNING: agent_register is deprecated and will be removed in v3.0.0. "
            "Use register_agents instead."
        )

    # Validate inputs
    if not agent_name or not agent_name.strip():
        error_msg = "agent_name cannot be empty"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": "",
            "agent_name": agent_name,
            "message": error_msg,
        }

    if not agent_type or not agent_type.strip():
        error_msg = "agent_type cannot be empty"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": "",
            "agent_name": agent_name,
            "message": error_msg,
        }

    try:
        # Get tracker singleton
        tracker = get_tracker()

        # Verify swarm exists if provided
        if swarm_id:
            swarm = tracker.get_swarm(swarm_id)
            if not swarm:
                error_msg = f"Swarm '{swarm_id}' not found"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "agent_id": "",
                    "agent_name": agent_name,
                    "message": f"{error_msg}. Initialize the swarm first with swarm_init.",
                }

            # Check swarm capacity
            if swarm["agent_count"] >= swarm["max_agents"]:
                error_msg = f"Swarm '{swarm_id}' is at capacity ({swarm['max_agents']} agents)"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "agent_id": "",
                    "agent_name": agent_name,
                    "message": error_msg,
                }

        # Generate agent ID
        agent_id = tracker.generate_id("agent")

        # Create agent data
        agent_data = {
            "name": agent_name,
            "type": agent_type,
            "capabilities": capabilities or [],
            "swarm_id": swarm_id,
            "status": "active",
            "metadata": metadata or {},
        }

        # Track agent
        tracker.track_agent(agent_id, agent_data)

        msg_parts = [f"Agent '{agent_name}' registered successfully"]
        if swarm_id:
            swarm = tracker.get_swarm(swarm_id)
            if swarm:
                msg_parts.append(
                    f"joined swarm '{swarm['name']}' "
                    f"({swarm['agent_count']}/{swarm['max_agents']} agents)"
                )

        if ctx:
            await ctx.info(" - ".join(msg_parts))

        return {
            "status": "success",
            "agent_id": agent_id,
            "agent_name": agent_name,
            "agent_type": agent_type,
            "swarm_id": swarm_id,
            "capabilities": capabilities or [],
            "registration_status": "active",
            "message": ". ".join(msg_parts) + ".",
        }

    except Exception as e:
        error_msg = f"Failed to register agent: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": "",
            "agent_name": agent_name,
            "message": error_msg,
        }
