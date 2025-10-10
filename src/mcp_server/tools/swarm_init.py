"""
Tool for initializing swarm coordination configurations.

This module implements the swarm_init tool that creates and tracks
swarm coordination topologies for multi-agent collaboration.
"""

from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


async def swarm_init(
    topology: str = "mesh",
    max_agents: int = 10,
    strategy: str = "auto",
    name: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Initialize a swarm coordination configuration.

    A swarm is a coordination structure that defines how multiple agents
    collaborate and communicate. This tool sets up the swarm topology
    and tracking infrastructure.

    Args:
        topology: Swarm topology type. Options:
            - "mesh": All agents can communicate with each other (default)
            - "hierarchical": Tree structure with coordinator agents
            - "ring": Circular communication pattern
            - "star": Central coordinator with spoke agents
        max_agents: Maximum number of agents allowed in this swarm (default: 10)
        strategy: Task distribution strategy. Options:
            - "auto": Automatic based on agent capabilities (default)
            - "round_robin": Distribute tasks evenly
            - "capability_match": Match task requirements to agent capabilities
            - "load_balanced": Consider agent workload
        name: Optional human-readable swarm name
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "success" or "error"
            - swarm_id: Unique swarm identifier
            - topology: Configured topology
            - max_agents: Maximum agent capacity
            - strategy: Task distribution strategy
            - message: Human-readable status message

    Example:
        >>> result = await swarm_init(
        ...     topology="hierarchical",
        ...     max_agents=5,
        ...     strategy="capability_match",
        ...     name="code-review-swarm"
        ... )
        >>> print(result["swarm_id"])
        swarm_1234567890_abc123
    """
    # Validate inputs
    valid_topologies = ["mesh", "hierarchical", "ring", "star"]
    if topology not in valid_topologies:
        error_msg = f"Invalid topology '{topology}'. Must be one of: {', '.join(valid_topologies)}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "swarm_id": "",
            "message": error_msg,
        }

    valid_strategies = ["auto", "round_robin", "capability_match", "load_balanced"]
    if strategy not in valid_strategies:
        error_msg = f"Invalid strategy '{strategy}'. Must be one of: {', '.join(valid_strategies)}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "swarm_id": "",
            "message": error_msg,
        }

    if max_agents < 1:
        error_msg = "max_agents must be at least 1"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "swarm_id": "",
            "message": error_msg,
        }

    try:
        # Get tracker singleton
        tracker = get_tracker()

        # Generate swarm ID
        swarm_id = tracker.generate_id("swarm")

        # Create swarm data
        swarm_data = {
            "name": name or f"swarm-{swarm_id}",
            "topology": topology,
            "max_agents": max_agents,
            "strategy": strategy,
            "status": "active",
        }

        # Track swarm
        tracked_swarm = tracker.track_swarm(swarm_id, swarm_data)

        if ctx:
            await ctx.info(
                f"Swarm '{tracked_swarm['name']}' initialized with "
                f"{topology} topology and {strategy} strategy"
            )

        return {
            "status": "success",
            "swarm_id": swarm_id,
            "topology": topology,
            "max_agents": max_agents,
            "strategy": strategy,
            "name": tracked_swarm["name"],
            "message": (
                f"Swarm initialized successfully. "
                f"Can coordinate up to {max_agents} agents using {topology} topology."
            ),
        }

    except Exception as e:
        error_msg = f"Failed to initialize swarm: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "swarm_id": "",
            "message": error_msg,
        }
