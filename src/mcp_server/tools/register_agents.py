"""
Consolidated tool for registering agents (single or batch).

This module replaces both agent_register and agent_register_batch with a
single unified API that auto-detects batch mode based on input type.
"""

from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


async def _register_single_agent(
    agent_name: str,
    agent_type: str,
    capabilities: list[str] | None,
    swarm_id: str | None,
    metadata: dict[str, Any] | None,
    tracker: Any,
    ctx: Context | None,
) -> dict[str, Any]:
    """
    Register a single agent.

    Args:
        agent_name: Agent identifier
        agent_type: Agent type/role
        capabilities: Optional capabilities list
        swarm_id: Optional swarm ID
        metadata: Optional metadata dict
        tracker: AgentTracker instance
        ctx: FastMCP context

    Returns:
        Single agent registration result
    """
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


async def _register_batch_agents(
    agents: list[dict[str, Any]],
    swarm_id: str | None,
    tracker: Any,
    ctx: Context | None,
) -> dict[str, Any]:
    """
    Register multiple agents in batch.

    Args:
        agents: List of agent dictionaries
        swarm_id: Optional swarm ID
        tracker: AgentTracker instance
        ctx: FastMCP context

    Returns:
        Batch registration result
    """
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

    # Phase 2: Register all agents atomically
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

    # Phase 3: Determine final status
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


async def register_agents(
    agents: dict[str, Any] | list[dict[str, Any]],
    swarm_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Register agent(s) in coordination system (single or batch).

    This tool consolidates agent_register and agent_register_batch into a
    single API that auto-detects batch mode based on input type.

    Auto-detects mode:
    - agents: dict with agent_name/agent_type → single agent
    - agents: list[dict] → batch mode

    Single Agent Mode:
        Dict must contain:
        - agent_name: str (required)
        - agent_type: str (required)
        - capabilities: list[str] (optional)
        - metadata: dict (optional)

    Batch Agent Mode:
        List of dicts, each with same structure as single mode.

    Args:
        agents: Single agent dict or list of agent dicts
        swarm_id: Optional swarm ID to join agents to
        ctx: FastMCP context (auto-injected)

    Returns:
        Single mode: {status, agent_id, agent_name, ...}
        Batch mode: {status, batch_size, results: [{agent_id, ...}], ...}

    Examples:
        # Single agent
        >>> result = await register_agents(
        ...     agents={
        ...         "agent_name": "code-specialist",
        ...         "agent_type": "coder",
        ...         "capabilities": ["python", "typescript"]
        ...     },
        ...     swarm_id="swarm_123"
        ... )

        # Batch agents
        >>> result = await register_agents(
        ...     agents=[
        ...         {"agent_name": "coder", "agent_type": "coder"},
        ...         {"agent_name": "tester", "agent_type": "tester"}
        ...     ],
        ...     swarm_id="swarm_123"
        ... )
    """
    # Detect mode
    is_batch = isinstance(agents, list)
    is_single = isinstance(agents, dict)

    # Validate input type
    if not (is_batch or is_single):
        error_msg = f"Invalid agents type: {type(agents).__name__}. Must be dict or list[dict]"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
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
                    "message": f"{error_msg}. Initialize the swarm first with init_coordination.",
                }

            # Check swarm capacity
            if is_batch:
                current_count = swarm["agent_count"]
                max_agents = swarm["max_agents"]
                available_capacity = max_agents - current_count

                if available_capacity < len(agents):
                    error_msg = (
                        f"Swarm '{swarm_id}' has insufficient capacity "
                        f"(need {len(agents)}, available {available_capacity}/{max_agents})"
                    )
                    if ctx:
                        await ctx.error(error_msg)
                    return {
                        "status": "error",
                        "message": error_msg,
                    }
            else:
                if swarm["agent_count"] >= swarm["max_agents"]:
                    error_msg = f"Swarm '{swarm_id}' is at capacity ({swarm['max_agents']} agents)"
                    if ctx:
                        await ctx.error(error_msg)
                    return {
                        "status": "error",
                        "message": error_msg,
                    }

        if is_batch:
            # Batch mode
            if not agents:
                error_msg = "agents list cannot be empty"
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

            return await _register_batch_agents(agents, swarm_id, tracker, ctx)

        else:
            # Single mode - validate required fields
            agent_name = agents.get("agent_name")
            if not agent_name or not agent_name.strip():
                raise ValueError("agent_name cannot be empty")

            agent_type = agents.get("agent_type")
            if not agent_type or not agent_type.strip():
                raise ValueError("agent_type cannot be empty")

            capabilities = agents.get("capabilities")
            metadata = agents.get("metadata")

            return await _register_single_agent(
                agent_name, agent_type, capabilities, swarm_id, metadata, tracker, ctx
            )

    except ValueError as e:
        error_msg = str(e)
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "message": error_msg,
        }

    except Exception as e:
        error_msg = f"Failed to register agent(s): {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "message": error_msg,
        }
