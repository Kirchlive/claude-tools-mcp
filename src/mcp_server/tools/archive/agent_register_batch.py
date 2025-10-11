"""
Tool for batch registering multiple agent metadata in a single atomic operation.

DEPRECATED: Use register_agents instead. This tool will be removed in v3.0.0.

This module implements the agent_register_batch tool that efficiently tracks
multiple agents in a single call, reducing coordination overhead from ~10s to ~3s.
Provides atomicity, validation, and rollback capabilities for batch operations.
"""

from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


async def agent_register_batch(
    agents: list[dict[str, Any]],
    swarm_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Register multiple agents in a single atomic operation.

    **DEPRECATED**: This tool is deprecated and will be removed in v3.0.0.
    Please use `register_agents` instead, which auto-detects batch mode.

    Migration:
        agent_register_batch(agents=[...])
        -> register_agents(agents=[...])

    This tool optimizes coordination overhead by registering multiple agents
    with a single tracker operation instead of N individual calls. Reduces
    typical 4-agent registration from ~10s to ~3s.

    All agents are validated before any registration occurs (fail-fast).
    If registration fails mid-batch, a rollback is attempted to maintain
    consistency.

    Args:
        agents: List of agent dictionaries, each containing:
            - agent_name (str, required): Agent identifier
            - agent_type (str, required): Agent role (e.g., "coder", "tester")
            - capabilities (list[str], optional): Agent capabilities
            - metadata (dict[str, Any], optional): Additional metadata
        swarm_id: Optional swarm ID to join all agents to the same swarm
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "success", "partial_success", or "error"
            - batch_size: Number of agents in the request
            - registered_count: Number successfully registered
            - failed_count: Number that failed to register
            - results: List of per-agent results with:
                - agent_id: Generated ID (or empty string on failure)
                - agent_name: Agent name from request
                - status: "success" or "error"
                - message: Status message
            - message: Overall batch operation message

    Example:
        >>> # Batch register 4 agents in one call
        >>> result = await agent_register_batch(
        ...     agents=[
        ...         {
        ...             "agent_name": "coder",
        ...             "agent_type": "coder",
        ...             "capabilities": ["python", "typescript"]
        ...         },
        ...         {
        ...             "agent_name": "tester",
        ...             "agent_type": "tester",
        ...             "capabilities": ["pytest", "jest"]
        ...         },
        ...         {
        ...             "agent_name": "reviewer",
        ...             "agent_type": "reviewer",
        ...             "capabilities": ["code-review", "security"]
        ...         },
        ...         {
        ...             "agent_name": "orchestrator",
        ...             "agent_type": "orchestrator",
        ...             "capabilities": ["planning", "coordination"]
        ...         }
        ...     ],
        ...     swarm_id="swarm_1234567890_abc123"
        ... )
        >>> print(result["status"])
        success
        >>> print(result["registered_count"])
        4
    """
    # Log deprecation warning
    if ctx:
        await ctx.info(
            "DEPRECATION WARNING: agent_register_batch is deprecated and will be removed in v3.0.0. "
            "Use register_agents with a list of agents instead."
        )

    # Input validation
    if not agents or not isinstance(agents, list):
        error_msg = "agents must be a non-empty list"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "batch_size": 0,
            "registered_count": 0,
            "failed_count": 0,
            "results": [],
            "message": error_msg,
        }

    batch_size = len(agents)

    # Phase 1: Validate ALL agents before any registration (fail-fast)
    validation_errors: list[dict[str, str]] = []

    for idx, agent in enumerate(agents):
        if not isinstance(agent, dict):
            validation_errors.append(
                {
                    "index": idx,
                    "error": f"Agent at index {idx} is not a dictionary",
                }
            )
            continue

        # Required field validation
        agent_name = agent.get("agent_name")
        if not agent_name or not isinstance(agent_name, str) or not agent_name.strip():
            validation_errors.append(
                {
                    "index": idx,
                    "agent_name": str(agent_name),
                    "error": "agent_name is required and must be a non-empty string",
                }
            )

        agent_type = agent.get("agent_type")
        if not agent_type or not isinstance(agent_type, str) or not agent_type.strip():
            validation_errors.append(
                {
                    "index": idx,
                    "agent_name": str(agent_name),
                    "error": "agent_type is required and must be a non-empty string",
                }
            )

        # Optional field validation
        capabilities = agent.get("capabilities")
        if capabilities is not None and not isinstance(capabilities, list):
            validation_errors.append(
                {
                    "index": idx,
                    "agent_name": str(agent_name),
                    "error": "capabilities must be a list if provided",
                }
            )

        metadata = agent.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            validation_errors.append(
                {
                    "index": idx,
                    "agent_name": str(agent_name),
                    "error": "metadata must be a dictionary if provided",
                }
            )

    # If validation failed, return early
    if validation_errors:
        error_msg = f"Validation failed for {len(validation_errors)} agent(s)"
        if ctx:
            await ctx.error(f"{error_msg}: {validation_errors}")
        return {
            "status": "error",
            "batch_size": batch_size,
            "registered_count": 0,
            "failed_count": batch_size,
            "validation_errors": validation_errors,
            "message": error_msg,
        }

    try:
        # Get tracker singleton
        tracker = get_tracker()

        # Phase 2: Verify swarm exists and has capacity (if provided)
        if swarm_id:
            swarm = tracker.get_swarm(swarm_id)
            if not swarm:
                error_msg = f"Swarm '{swarm_id}' not found"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "batch_size": batch_size,
                    "registered_count": 0,
                    "failed_count": batch_size,
                    "results": [],
                    "message": f"{error_msg}. Initialize the swarm first with swarm_init.",
                }

            # Check if swarm has capacity for all agents
            current_count = swarm["agent_count"]
            max_agents = swarm["max_agents"]
            available_capacity = max_agents - current_count

            if available_capacity < batch_size:
                error_msg = (
                    f"Swarm '{swarm_id}' has insufficient capacity "
                    f"(need {batch_size}, available {available_capacity}/{max_agents})"
                )
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "batch_size": batch_size,
                    "registered_count": 0,
                    "failed_count": batch_size,
                    "results": [],
                    "message": error_msg,
                }

        # Phase 3: Register all agents atomically
        results: list[dict[str, Any]] = []
        registered_agent_ids: list[str] = []
        registered_count = 0
        failed_count = 0

        # Use single lock scope for atomicity
        with tracker._data_lock:
            for idx, agent in enumerate(agents):
                try:
                    agent_name = agent["agent_name"].strip()
                    agent_type = agent["agent_type"].strip()
                    capabilities = agent.get("capabilities")
                    metadata = agent.get("metadata")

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

                    # Track agent (inside lock, direct manipulation for atomicity)
                    from datetime import datetime

                    now = datetime.now().isoformat()
                    tracked_data = {
                        **agent_data,
                        "id": agent_id,
                        "created_at": now,
                        "last_active": now,
                    }
                    tracker.agents[agent_id] = tracked_data

                    # Track for potential rollback
                    registered_agent_ids.append(agent_id)
                    registered_count += 1

                    results.append(
                        {
                            "agent_id": agent_id,
                            "agent_name": agent_name,
                            "agent_type": agent_type,
                            "status": "success",
                            "message": f"Agent '{agent_name}' registered successfully",
                        }
                    )

                except Exception as e:
                    failed_count += 1
                    agent_name = agent.get("agent_name", f"agent_at_index_{idx}")
                    error_msg = f"Failed to register agent '{agent_name}': {e}"

                    results.append(
                        {
                            "agent_id": "",
                            "agent_name": agent_name,
                            "status": "error",
                            "message": error_msg,
                        }
                    )

                    # Rollback all previously registered agents in this batch
                    if ctx:
                        await ctx.error(f"{error_msg}. Rolling back batch registration.")

                    for rollback_agent_id in registered_agent_ids:
                        if rollback_agent_id in tracker.agents:
                            del tracker.agents[rollback_agent_id]

                    return {
                        "status": "error",
                        "batch_size": batch_size,
                        "registered_count": 0,
                        "failed_count": batch_size,
                        "results": results,
                        "message": f"Batch registration failed at agent {idx + 1}/{batch_size}. All registrations rolled back.",
                    }

            # Update parent swarm counts AFTER all agents are tracked
            if swarm_id and swarm_id in tracker.swarms:
                swarm = tracker.swarms[swarm_id]
                swarm["agent_count"] = swarm.get("agent_count", 0) + registered_count
                swarm["active_agents"] = swarm.get("active_agents", 0) + registered_count

        # Phase 4: Determine final status
        if failed_count == 0:
            status = "success"
            msg_parts = [f"Successfully registered {registered_count} agent(s)"]
            if swarm_id:
                swarm = tracker.get_swarm(swarm_id)
                if swarm:
                    msg_parts.append(
                        f"joined swarm '{swarm['name']}' "
                        f"({swarm['agent_count']}/{swarm['max_agents']} agents)"
                    )
            message = " - ".join(msg_parts)
        elif registered_count == 0:
            status = "error"
            message = f"Failed to register all {batch_size} agent(s)"
        else:
            status = "partial_success"
            message = f"Registered {registered_count}/{batch_size} agent(s), {failed_count} failed"

        if ctx:
            if status == "success":
                await ctx.info(message)
            elif status == "partial_success":
                await ctx.error(message)
            else:
                await ctx.error(message)

        return {
            "status": status,
            "batch_size": batch_size,
            "registered_count": registered_count,
            "failed_count": failed_count,
            "results": results,
            "message": message,
        }

    except Exception as e:
        error_msg = f"Batch registration failed: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "batch_size": batch_size,
            "registered_count": 0,
            "failed_count": batch_size,
            "results": [],
            "message": error_msg,
        }
