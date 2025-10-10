"""
Tool for orchestrating task execution plans.

This module implements the task_orchestrate tool that creates task
execution plans and tracks them in the coordination system. This tool
coordinates but does NOT execute - actual execution happens via
Claude Code's Task tool.
"""

from typing import Any

from fastmcp import Context
from mcp_server.tracking import get_tracker


def _calculate_capability_score(agent_capabilities: list[str], requirements: list[str]) -> float:
    """
    Calculate how well an agent's capabilities match task requirements.

    Args:
        agent_capabilities: List of agent capability strings
        requirements: List of required capability strings

    Returns:
        Match score between 0.0 and 1.0
    """
    if not requirements:
        return 1.0  # No requirements means any agent matches

    matches = sum(1 for req in requirements if req in agent_capabilities)
    return matches / len(requirements)


def _find_best_agent(
    tracker: Any, requirements: list[str], swarm_id: str | None
) -> dict[str, Any] | None:
    """
    Find the best matching agent for given requirements.

    Args:
        tracker: AgentTracker instance
        requirements: List of required capabilities
        swarm_id: Optional swarm to search within

    Returns:
        Best matching agent data or None
    """
    agents = tracker.get_agents(swarm_id)

    # Filter to active agents only
    active_agents = [a for a in agents if a.get("status") == "active"]

    if not active_agents:
        return None

    # Score each agent
    scored_agents = []
    for agent in active_agents:
        score = _calculate_capability_score(agent.get("capabilities", []), requirements)
        if score > 0:
            scored_agents.append((score, agent))

    if not scored_agents:
        return None

    # Sort by score descending and return best match
    scored_agents.sort(key=lambda x: x[0], reverse=True)
    return scored_agents[0][1]


async def task_orchestrate(
    task_description: str,
    agent_id: str | None = None,
    priority: str = "medium",
    dependencies: list[str] | None = None,
    requirements: list[str] | None = None,
    swarm_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Create a task execution plan and track it in the coordination system.

    This tool orchestrates task assignment and tracking but does NOT execute
    the task. Actual task execution happens when you delegate to the agent
    using Claude Code's Task tool.

    Args:
        task_description: Description of the task to be executed
        agent_id: Optional specific agent ID to assign task to.
            If not provided and requirements are given, will auto-match
            based on capabilities.
        priority: Task priority level. Options:
            - "low": Background/non-urgent tasks
            - "medium": Normal priority (default)
            - "high": Important/time-sensitive tasks
            - "critical": Urgent tasks requiring immediate attention
        dependencies: Optional list of task IDs that must complete first
        requirements: Optional list of required capabilities for auto-matching
            (e.g., ["python", "testing"])
        swarm_id: Optional swarm ID for swarm-scoped orchestration
        ctx: FastMCP context (auto-injected)

    Returns:
        Dictionary containing:
            - status: "success" or "error"
            - task_id: Unique task identifier
            - assigned_agent: Agent ID if assigned
            - priority: Task priority level
            - orchestration_plan: Execution plan details
            - message: Human-readable status message

    Example:
        >>> # Auto-match based on capabilities
        >>> result = await task_orchestrate(
        ...     task_description="Implement user authentication",
        ...     requirements=["python", "security"],
        ...     priority="high",
        ...     swarm_id="swarm_1234567890_abc123"
        ... )
        >>> print(result["assigned_agent"])
        agent_1234567890_xyz789
        >>>
        >>> # Manually assign to specific agent
        >>> result = await task_orchestrate(
        ...     task_description="Review code changes",
        ...     agent_id="agent_1234567890_def456",
        ...     priority="medium"
        ... )
    """
    # Validate inputs
    if not task_description or not task_description.strip():
        error_msg = "task_description cannot be empty"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "task_id": "",
            "message": error_msg,
        }

    valid_priorities = ["low", "medium", "high", "critical"]
    if priority not in valid_priorities:
        error_msg = f"Invalid priority '{priority}'. Must be one of: {', '.join(valid_priorities)}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "task_id": "",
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
                    "task_id": "",
                    "message": f"{error_msg}. Initialize the swarm first with swarm_init.",
                }

        # Agent assignment logic
        assigned_agent_id = agent_id
        assignment_method = "manual"

        if not assigned_agent_id and requirements:
            # Auto-match based on capabilities
            best_agent = _find_best_agent(tracker, requirements, swarm_id)
            if best_agent:
                assigned_agent_id = best_agent["id"]
                assignment_method = "capability_match"
            else:
                if ctx:
                    await ctx.info(
                        f"No agent found matching requirements: {requirements}. "
                        "Task will be pending until an agent is manually assigned."
                    )

        # Verify assigned agent exists
        if assigned_agent_id:
            agent = tracker.get_agent(assigned_agent_id)
            if not agent:
                error_msg = f"Agent '{assigned_agent_id}' not found"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "task_id": "",
                    "message": f"{error_msg}. Register the agent first with agent_register.",
                }

        # Generate task ID
        task_id = tracker.generate_id("task")

        # Create task data
        task_data = {
            "description": task_description,
            "priority": priority,
            "status": "pending" if assigned_agent_id else "unassigned",
            "assigned_agent": assigned_agent_id,
            "assignment_method": assignment_method,
            "dependencies": dependencies or [],
            "requirements": requirements or [],
            "swarm_id": swarm_id,
        }

        # Track task
        tracker.track_task(task_id, task_data)

        # Build orchestration plan
        orchestration_plan = {
            "task_id": task_id,
            "description": task_description,
            "priority": priority,
            "assigned_agent": assigned_agent_id,
            "assignment_method": assignment_method,
            "has_dependencies": bool(dependencies),
            "dependency_count": len(dependencies) if dependencies else 0,
        }

        # Build status message
        msg_parts = [f"Task '{task_id}' orchestrated successfully"]
        if assigned_agent_id:
            agent = tracker.get_agent(assigned_agent_id)
            if agent:
                msg_parts.append(f"assigned to agent '{agent['name']}' via {assignment_method}")
        else:
            msg_parts.append("pending agent assignment")

        if dependencies:
            msg_parts.append(f"waiting on {len(dependencies)} dependencies")

        message = " - ".join(msg_parts) + "."

        if ctx:
            await ctx.info(message)

        # Get agent name for next_step guidance
        agent_name = None
        if assigned_agent_id:
            agent = tracker.get_agent(assigned_agent_id)
            if agent:
                agent_name = agent.get("name", assigned_agent_id)

        # Build next_step guidance
        if assigned_agent_id and agent_name:
            # Truncate task description for example
            task_preview = (
                task_description[:50] + "..." if len(task_description) > 50 else task_description
            )
            next_step = {
                "action": "execute_with_task_tool",
                "instruction": (
                    "Coordination complete. Now execute the assigned agent using Claude Code's Task tool. "
                    "This MCP tool only plans—execution requires the Task tool."
                ),
                "example": f"Task(subagent_type='{agent_name}', description='{task_preview}', prompt='{task_description}')",
            }
        else:
            next_step = {
                "action": "assign_agent_first",
                "instruction": (
                    "No agent assigned yet. Either specify an agent_id or provide requirements "
                    "for capability-based matching."
                ),
                "example": "task_orchestrate(task_description='...', agent_id='agent_xxx') or task_orchestrate(..., requirements=['python', 'testing'])",
            }

        return {
            "status": "success",
            "task_id": task_id,
            "assigned_agent": assigned_agent_id,
            "priority": priority,
            "orchestration_plan": orchestration_plan,
            "next_step": next_step,
            "message": (
                f"{message} "
                "Use Claude Code's Task tool to delegate execution to the assigned agent."
            ),
        }

    except Exception as e:
        error_msg = f"Failed to orchestrate task: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "task_id": "",
            "message": error_msg,
        }
