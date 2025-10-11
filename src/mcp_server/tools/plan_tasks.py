"""
Consolidated tool for planning task execution (single or batch).

This module replaces both task_orchestrate and task_orchestrate_batch with a
single unified API that auto-detects batch mode based on input type. Provides
the same functionality with cleaner API surface.
"""

import asyncio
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


async def _match_agent_for_task(
    tracker: Any,
    task_dict: dict[str, Any],
    swarm_id: str | None,
) -> tuple[str | None, str]:
    """
    Async wrapper for agent capability matching.

    This enables parallel matching across multiple tasks using asyncio.gather.

    Args:
        tracker: AgentTracker instance
        task_dict: Task dictionary with agent_id and requirements
        swarm_id: Optional swarm to search within

    Returns:
        Tuple of (assigned_agent_id, assignment_method)
    """
    # If agent_id explicitly provided, use it
    if task_dict.get("agent_id"):
        return task_dict["agent_id"], "manual"

    # Otherwise, try capability matching
    requirements = task_dict.get("requirements", [])
    if requirements:
        best_agent = _find_best_agent(tracker, requirements, swarm_id)
        if best_agent:
            return best_agent["id"], "capability_match"

    return None, "unassigned"


def _build_next_step(
    tracker: Any, assigned_agent_id: str | None, task_description: str
) -> dict[str, str]:
    """
    Build the next_step guidance for a task.

    This is critical for execution - each task needs clear guidance
    on how to proceed after orchestration.

    Args:
        tracker: AgentTracker instance
        assigned_agent_id: Assigned agent ID or None
        task_description: Task description

    Returns:
        Dictionary with action, instruction, and example
    """
    if assigned_agent_id:
        agent = tracker.get_agent(assigned_agent_id)
        agent_name = agent.get("name", assigned_agent_id) if agent else assigned_agent_id

        # Truncate task description for example
        task_preview = (
            task_description[:50] + "..." if len(task_description) > 50 else task_description
        )

        return {
            "action": "execute_with_task_tool",
            "instruction": (
                "Coordination complete. Now execute the assigned agent using Claude Code's Task tool. "
                "This MCP tool only plans—execution requires the Task tool."
            ),
            "example": f"Task(subagent_type='{agent_name}', description='{task_preview}', prompt='{task_description}')",
        }
    else:
        return {
            "action": "assign_agent_first",
            "instruction": (
                "No agent assigned yet. Either specify an agent_id or provide requirements "
                "for capability-based matching."
            ),
            "example": "plan_tasks(tasks='...', agent_id='agent_xxx') or plan_tasks(tasks={..., 'requirements': ['python', 'testing']})",
        }


async def _orchestrate_single_task(
    task_description: str,
    agent_id: str | None,
    priority: str,
    dependencies: list[str] | None,
    requirements: list[str] | None,
    swarm_id: str | None,
    tracker: Any,
    ctx: Context | None,
) -> dict[str, Any]:
    """
    Orchestrate a single task.

    Args:
        task_description: Task description
        agent_id: Optional agent ID
        priority: Task priority
        dependencies: Optional task dependencies
        requirements: Optional capability requirements
        swarm_id: Optional swarm ID
        tracker: AgentTracker instance
        ctx: FastMCP context

    Returns:
        Single task result dictionary
    """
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
            raise ValueError(
                f"Agent '{assigned_agent_id}' not found. "
                "Register the agent first with register_agents."
            )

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

    # Build next_step guidance
    next_step = _build_next_step(tracker, assigned_agent_id, task_description)

    return {
        "status": "success",
        "task_id": task_id,
        "assigned_agent": assigned_agent_id,
        "priority": priority,
        "orchestration_plan": orchestration_plan,
        "next_step": next_step,
        "message": (
            f"{message} Use Claude Code's Task tool to delegate execution to the assigned agent."
        ),
    }


async def _orchestrate_batch_tasks(
    tasks: list[dict[str, Any]],
    swarm_id: str | None,
    tracker: Any,
    ctx: Context | None,
) -> dict[str, Any]:
    """
    Orchestrate multiple tasks in batch.

    Args:
        tasks: List of task dictionaries
        swarm_id: Optional swarm ID
        tracker: AgentTracker instance
        ctx: FastMCP context

    Returns:
        Batch results dictionary
    """
    # Validate task structures
    valid_priorities = ["low", "medium", "high", "critical"]
    validated_tasks = []

    for i, task in enumerate(tasks):
        # Ensure task_description exists
        if not task.get("task_description") or not task["task_description"].strip():
            raise ValueError(f"Task at index {i}: task_description cannot be empty")

        # Validate priority
        priority = task.get("priority", "medium")
        if priority not in valid_priorities:
            raise ValueError(
                f"Task at index {i}: Invalid priority '{priority}'. "
                f"Must be one of: {', '.join(valid_priorities)}"
            )

        validated_tasks.append({**task, "priority": priority})

    # Cross-task dependency validation
    task_ids_in_batch = set()
    for _ in validated_tasks:
        task_ids_in_batch.add(tracker.generate_id("task"))

    # Check dependencies refer to existing or in-batch tasks
    for i, task in enumerate(validated_tasks):
        dependencies = task.get("dependencies", [])
        if dependencies:
            for dep_id in dependencies:
                # Check if dependency exists in tracker OR in current batch
                if not tracker.get_task(dep_id) and dep_id not in task_ids_in_batch:
                    if ctx:
                        await ctx.info(
                            f"Task at index {i}: Dependency '{dep_id}' not found. "
                            "Task will be created but may fail at execution."
                        )

    # PARALLEL CAPABILITY MATCHING using asyncio.gather
    match_coros = [_match_agent_for_task(tracker, task, swarm_id) for task in validated_tasks]
    match_results = await asyncio.gather(*match_coros)

    # Verify assigned agents exist
    for i, (assigned_agent_id, _) in enumerate(match_results):
        if assigned_agent_id:
            agent = tracker.get_agent(assigned_agent_id)
            if not agent:
                raise ValueError(
                    f"Task at index {i}: Agent '{assigned_agent_id}' not found. "
                    "Register the agent first with register_agents."
                )

    # SINGLE ATOMIC TRACKER OPERATION for all tasks
    results = []
    task_ids = []

    for i, (task, (assigned_agent_id, assignment_method)) in enumerate(
        zip(validated_tasks, match_results, strict=False)
    ):
        # Generate task ID
        task_id = tracker.generate_id("task")
        task_ids.append(task_id)

        # Create task data
        task_data = {
            "description": task["task_description"],
            "priority": task["priority"],
            "status": "pending" if assigned_agent_id else "unassigned",
            "assigned_agent": assigned_agent_id,
            "assignment_method": assignment_method,
            "dependencies": task.get("dependencies", []),
            "requirements": task.get("requirements", []),
            "swarm_id": swarm_id,
        }

        # Track task
        tracker.track_task(task_id, task_data)

        # Build next_step guidance for this task
        next_step = _build_next_step(tracker, assigned_agent_id, task["task_description"])

        # Build result for this task
        results.append(
            {
                "task_id": task_id,
                "assigned_agent": assigned_agent_id,
                "status": task_data["status"],
                "priority": task["priority"],
                "next_step": next_step,
            }
        )

    # Build summary message
    assigned_count = sum(1 for r in results if r["assigned_agent"])
    unassigned_count = len(results) - assigned_count

    message_parts = [f"Batch orchestration complete: {len(results)} tasks processed"]
    if assigned_count > 0:
        message_parts.append(f"{assigned_count} assigned")
    if unassigned_count > 0:
        message_parts.append(f"{unassigned_count} pending assignment")

    message = " - ".join(message_parts) + "."

    if ctx:
        await ctx.info(message)

    return {
        "status": "success",
        "batch_size": len(tasks),
        "orchestrated_count": len(results),
        "results": results,
        "message": (
            f"{message} Use Claude Code's Task tool to delegate execution to assigned agents."
        ),
    }


async def plan_tasks(
    tasks: str | dict[str, Any] | list[dict[str, Any]],
    agent_id: str | None = None,
    priority: str = "medium",
    dependencies: list[str] | None = None,
    requirements: list[str] | None = None,
    swarm_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Plan and coordinate task execution (single or batch).

    This tool consolidates task_orchestrate and task_orchestrate_batch into a
    single API that auto-detects batch mode based on input type.

    Auto-detects mode:
    - tasks: str → single task (backward compatible with task_orchestrate)
    - tasks: dict → single task with metadata
    - tasks: list[dict] → batch mode (replaces task_orchestrate_batch)

    Single Task Mode:
        For string input, other parameters (agent_id, priority, etc.) are used
        directly to configure the task.

        For dict input, the dict should contain:
        - task_description: str (required)
        - agent_id: str | None
        - priority: str (default: "medium")
        - dependencies: list[str] | None
        - requirements: list[str] | None

    Batch Task Mode:
        When tasks is a list, each element should be a dict with same structure
        as single dict mode. Function-level parameters (agent_id, priority, etc.)
        are ignored in batch mode.

    Args:
        tasks: Task description (str), task dict, or list of task dicts
        agent_id: Optional agent ID (single mode only)
        priority: Task priority (single mode only, default: "medium")
        dependencies: Task dependencies (single mode only)
        requirements: Required capabilities (single mode only)
        swarm_id: Optional swarm ID for coordination
        ctx: FastMCP context (auto-injected)

    Returns:
        Single mode: {status, task_id, assigned_agent, next_step, ...}
        Batch mode: {status, batch_size, results: [{task_id, ...}], ...}

    Examples:
        # Single task (string - backward compatible)
        >>> result = await plan_tasks(
        ...     tasks="Implement user authentication",
        ...     requirements=["python", "security"],
        ...     priority="high"
        ... )

        # Single task (dict)
        >>> result = await plan_tasks(
        ...     tasks={
        ...         "task_description": "Write tests",
        ...         "requirements": ["python", "testing"],
        ...         "priority": "medium"
        ...     }
        ... )

        # Batch tasks
        >>> result = await plan_tasks(
        ...     tasks=[
        ...         {"task_description": "Implement auth", "requirements": ["python"]},
        ...         {"task_description": "Write tests", "requirements": ["testing"]}
        ...     ],
        ...     swarm_id="swarm_123"
        ... )
    """
    # Detect mode based on input type
    is_batch = isinstance(tasks, list)
    is_dict_single = isinstance(tasks, dict)
    is_string_single = isinstance(tasks, str)

    # Validate input type
    if not (is_batch or is_dict_single or is_string_single):
        error_msg = f"Invalid tasks type: {type(tasks).__name__}. Must be str, dict, or list[dict]"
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

        if is_batch:
            # Batch mode
            if not tasks:
                error_msg = "tasks list cannot be empty"
                if ctx:
                    await ctx.error(error_msg)
                return {
                    "status": "error",
                    "batch_size": 0,
                    "orchestrated_count": 0,
                    "results": [],
                    "message": error_msg,
                }

            return await _orchestrate_batch_tasks(tasks, swarm_id, tracker, ctx)

        else:
            # Single mode - normalize to common parameters
            if is_string_single:
                # String mode: use function parameters directly
                task_description = tasks
                if not task_description.strip():
                    raise ValueError("task_description cannot be empty")

            else:  # is_dict_single
                # Dict mode: extract from dict, ignore function parameters
                task_description = tasks.get("task_description")
                if not task_description or not task_description.strip():
                    raise ValueError("task_description in dict cannot be empty")

                # Override with dict values
                agent_id = tasks.get("agent_id", agent_id)
                priority = tasks.get("priority", "medium")
                dependencies = tasks.get("dependencies")
                requirements = tasks.get("requirements")

            # Validate priority
            valid_priorities = ["low", "medium", "high", "critical"]
            if priority not in valid_priorities:
                raise ValueError(
                    f"Invalid priority '{priority}'. Must be one of: {', '.join(valid_priorities)}"
                )

            return await _orchestrate_single_task(
                task_description,
                agent_id,
                priority,
                dependencies,
                requirements,
                swarm_id,
                tracker,
                ctx,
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
        error_msg = f"Failed to plan tasks: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "message": error_msg,
        }
