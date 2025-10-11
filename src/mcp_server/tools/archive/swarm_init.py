"""
Tool for initializing swarm coordination configurations.

This module implements the swarm_init tool that creates and tracks
swarm coordination topologies for multi-agent collaboration.

DEPRECATED: Use init_coordination instead. This tool will be removed in v3.0.0.
"""

import warnings
from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


async def swarm_init(
    topology: str = "mesh",
    max_agents: int = 10,
    strategy: str = "auto",
    name: str | None = None,
    agent_templates: list[dict[str, Any]] | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Initialize a swarm coordination configuration.

    **DEPRECATED**: This tool is deprecated and will be removed in v3.0.0.
    Please use `init_coordination` instead, which has the same API but clearer
    naming (swarm → coordination).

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
        agent_templates: Optional list of agent templates to pre-register.
            Each template should contain:
            - agent_name: Agent identifier (required)
            - agent_type: Agent type/role (required)
            - capabilities: List of capabilities (optional)
            Pre-registration eliminates the phase transition gap between
            swarm initialization and agent registration.
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "success" or "error"
            - swarm_id: Unique swarm identifier
            - topology: Configured topology
            - max_agents: Maximum agent capacity
            - strategy: Task distribution strategy
            - message: Human-readable status message
            - pre_registered_agents: List of pre-registered agents (if templates provided)
            - pre_registered_count: Count of pre-registered agents (if templates provided)

    Example:
        >>> result = await swarm_init(
        ...     topology="hierarchical",
        ...     max_agents=5,
        ...     strategy="capability_match",
        ...     name="code-review-swarm"
        ... )
        >>> print(result["swarm_id"])
        swarm_1234567890_abc123

        >>> # Pre-register agents during swarm init (eliminates 5s gap)
        >>> result = await swarm_init(
        ...     topology="mesh",
        ...     max_agents=10,
        ...     agent_templates=[
        ...         {
        ...             "agent_name": "code-gen-1",
        ...             "agent_type": "coder",
        ...             "capabilities": ["python", "algorithms"]
        ...         },
        ...         {
        ...             "agent_name": "code-gen-2",
        ...             "agent_type": "coder",
        ...             "capabilities": ["typescript", "react"]
        ...         }
        ...     ]
        ... )
        >>> print(result["pre_registered_count"])
        2
    """
    # Emit deprecation warning
    warnings.warn(
        "swarm_init is deprecated and will be removed in v3.0.0. Use init_coordination instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    if ctx:
        await ctx.info(
            "⚠️ DEPRECATION WARNING: swarm_init is deprecated. "
            "Please use init_coordination instead. This tool will be removed in v3.0.0."
        )

    # Validate inputs
    valid_topologies = ["mesh", "hierarchical", "ring", "star"]
    if topology not in valid_topologies:
        error_msg = f"Invalid topology '{topology}'. Must be one of: {', '.join(valid_topologies)}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "coordination_operational": False,
            "swarm_id": "",
            "message": error_msg,
            "execution_guidance": {
                "note": "Invalid topology - use one of: mesh, hierarchical, ring, star",
                "next_action": "fix_parameters",
                "instruction": f"Call init_coordination again with valid topology: {', '.join(valid_topologies)}",
                "example": "init_coordination(topology='mesh', max_agents=10)",
                "documentation": "See README.md for topology descriptions",
                "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
            },
        }

    valid_strategies = ["auto", "round_robin", "capability_match", "load_balanced"]
    if strategy not in valid_strategies:
        error_msg = f"Invalid strategy '{strategy}'. Must be one of: {', '.join(valid_strategies)}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "coordination_operational": False,
            "swarm_id": "",
            "message": error_msg,
            "execution_guidance": {
                "note": "Invalid strategy - use one of: auto, round_robin, capability_match, load_balanced",
                "next_action": "fix_parameters",
                "instruction": f"Call init_coordination again with valid strategy: {', '.join(valid_strategies)}",
                "example": "init_coordination(strategy='auto', topology='mesh')",
                "documentation": "See README.md for strategy descriptions",
                "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
            },
        }

    if max_agents < 1:
        error_msg = "max_agents must be at least 1"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "coordination_operational": False,
            "swarm_id": "",
            "message": error_msg,
            "execution_guidance": {
                "note": "Invalid max_agents - must be at least 1",
                "next_action": "fix_parameters",
                "instruction": "Call init_coordination again with max_agents >= 1",
                "example": "init_coordination(max_agents=10)",
                "documentation": "See README.md for configuration limits",
                "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
            },
        }

    # Validate agent_templates if provided
    if agent_templates is not None:
        if not isinstance(agent_templates, list):
            error_msg = "agent_templates must be a list"
            if ctx:
                await ctx.error(error_msg)
            return {
                "status": "error",
                "coordination_operational": False,
                "swarm_id": "",
                "message": error_msg,
                "execution_guidance": {
                    "note": "Invalid agent_templates - must be a list",
                    "next_action": "fix_parameters",
                    "instruction": "Pass agent_templates as a list of dictionaries",
                    "example": "init_coordination(agent_templates=[{'agent_name': 'x', 'agent_type': 'y'}])",
                    "documentation": "See README.md for agent_templates format",
                    "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
                },
            }

        if len(agent_templates) > max_agents:
            error_msg = (
                f"Cannot pre-register {len(agent_templates)} agents: "
                f"swarm max_agents is {max_agents}"
            )
            if ctx:
                await ctx.error(error_msg)
            return {
                "status": "error",
                "coordination_operational": False,
                "swarm_id": "",
                "message": error_msg,
                "execution_guidance": {
                    "note": "Too many agent_templates for max_agents limit",
                    "next_action": "fix_parameters",
                    "instruction": f"Either reduce agent_templates count or increase max_agents to at least {len(agent_templates)}",
                    "example": f"init_coordination(max_agents={len(agent_templates)}, agent_templates=[...])",
                    "documentation": "See README.md for configuration limits",
                    "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
                },
            }

        # Validate each template
        for i, template in enumerate(agent_templates):
            if not isinstance(template, dict):
                error_msg = f"agent_templates[{i}] must be a dictionary"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "coordination_operational": False,
                    "swarm_id": "",
                    "message": error_msg,
                    "execution_guidance": {
                        "note": f"Invalid agent_templates[{i}] - must be dictionary",
                        "next_action": "fix_parameters",
                        "instruction": "Each agent template must be a dictionary with agent_name and agent_type",
                        "example": "agent_templates=[{'agent_name': 'coder', 'agent_type': 'coder'}]",
                        "documentation": "See README.md for agent template structure",
                        "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
                    },
                }

            if "agent_name" not in template or not template["agent_name"]:
                error_msg = f"agent_templates[{i}] missing required field 'agent_name'"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "coordination_operational": False,
                    "swarm_id": "",
                    "message": error_msg,
                    "execution_guidance": {
                        "note": f"agent_templates[{i}] missing agent_name",
                        "next_action": "fix_parameters",
                        "instruction": "Add 'agent_name' field to each agent template",
                        "example": "{'agent_name': 'coder', 'agent_type': 'coder'}",
                        "documentation": "See README.md for required template fields",
                        "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
                    },
                }

            if "agent_type" not in template or not template["agent_type"]:
                error_msg = f"agent_templates[{i}] missing required field 'agent_type'"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "coordination_operational": False,
                    "swarm_id": "",
                    "message": error_msg,
                    "execution_guidance": {
                        "note": f"agent_templates[{i}] missing agent_type",
                        "next_action": "fix_parameters",
                        "instruction": "Add 'agent_type' field to each agent template",
                        "example": "{'agent_name': 'coder', 'agent_type': 'coder'}",
                        "documentation": "See README.md for required template fields",
                        "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
                    },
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

        # Pre-register agents if templates provided
        pre_registered_agents: list[dict[str, str]] = []
        if agent_templates:
            for template in agent_templates:
                # Generate agent ID
                agent_id = tracker.generate_id("agent")

                # Create agent data
                agent_data = {
                    "name": template["agent_name"],
                    "type": template["agent_type"],
                    "capabilities": template.get("capabilities", []),
                    "swarm_id": swarm_id,
                    "status": "active",
                    "metadata": template.get("metadata", {}),
                }

                # Track agent (this atomically updates swarm counts)
                tracker.track_agent(agent_id, agent_data)

                # Record pre-registered agent
                pre_registered_agents.append(
                    {
                        "agent_id": agent_id,
                        "agent_name": template["agent_name"],
                    }
                )

            if ctx:
                await ctx.info(
                    f"Pre-registered {len(pre_registered_agents)} agents to swarm '{tracked_swarm['name']}'"
                )

        if ctx:
            swarm_msg = (
                f"Swarm '{tracked_swarm['name']}' initialized with "
                f"{topology} topology and {strategy} strategy"
            )
            if pre_registered_agents:
                swarm_msg += f" - {len(pre_registered_agents)} agents pre-registered"
            await ctx.info(swarm_msg)

        # Build response
        response: dict[str, Any] = {
            "status": "initialized",
            "coordination_operational": False,
            "swarm_id": swarm_id,
            "topology": topology,
            "max_agents": max_agents,
            "strategy": strategy,
            "name": tracked_swarm["name"],
            "message": (
                f"Swarm initialized successfully. "
                f"Can coordinate up to {max_agents} agents using {topology} topology. "
                f"Coordination is ready but agents are not yet executing."
            ),
            "execution_guidance": {
                "note": "⚠️ Coordination created but agents not yet running",
                "next_action": "register_agents",
                "instruction": "Next, register agents or start task orchestration",
                "example": f"register_agents(agents={{'agent_name': 'coder', 'agent_type': 'coder'}}, swarm_id='{swarm_id}')",
                "documentation": "See README.md for multi-agent coordination workflow",
                "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
            },
        }

        # Add pre-registration details if applicable
        if pre_registered_agents:
            response["pre_registered_agents"] = pre_registered_agents
            response["pre_registered_count"] = len(pre_registered_agents)
            response["message"] += (
                f" Pre-registered {len(pre_registered_agents)} agents "
                f"(eliminates phase transition gap)."
            )
            response["execution_guidance"]["note"] = (
                "⚠️ Coordination created with pre-registered agents - ready for task orchestration"
            )
            response["execution_guidance"]["next_action"] = "orchestrate_tasks"
            response["execution_guidance"]["example"] = (
                f"plan_tasks(tasks='Your task', swarm_id='{swarm_id}')"
            )

        return response

    except Exception as e:
        error_msg = f"Failed to initialize swarm: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "coordination_operational": False,
            "swarm_id": "",
            "message": error_msg,
            "execution_guidance": {
                "note": "Coordination initialization failed - check error and retry",
                "next_action": "debug_error",
                "instruction": f"Fix error and call init_coordination again. Error: {e}",
                "example": "Check tracker status and retry: init_coordination(topology='mesh')",
                "documentation": "See README.md for troubleshooting",
                "deprecation_notice": "⚠️ swarm_init is deprecated. Use init_coordination instead.",
            },
        }
