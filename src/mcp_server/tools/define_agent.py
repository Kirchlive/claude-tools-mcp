"""
Tool for defining Claude Code sub-agents.

This module implements the define_agent tool that creates properly formatted
agent definition files in .claude/agents/ for Claude Code to load and use.

Note: This is the new name for spawn_agent. The old name is deprecated.
"""

from typing import Any

from fastmcp import Context

from .agent_utils import AgentUtilities
from .exceptions import AgentSpawnError, ValidationError


async def define_agent(
    name: str,
    description: str,
    system_prompt: str,
    tools: str = "Read,Write,Edit,Bash,Grep,Glob",
    model: str = "sonnet",
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Create a new Claude Code sub-agent definition.

    This tool creates a properly formatted agent definition file in .claude/agents/
    that Claude Code will recognize and load automatically. The agent can then be
    invoked using Claude Code's Task tool for delegation.

    Args:
        name: Agent identifier (e.g., "code-specialist", "test-writer").
            Must contain only alphanumeric characters, hyphens, and underscores.
        description: When to use this agent. This description is used by Claude
            to determine when to delegate tasks to this agent. Be specific and
            action-oriented (e.g., "Use PROACTIVELY to implement code based on
            approved plans").
        system_prompt: Detailed instructions for the agent. Should include:
            - The agent's role and expertise
            - Guidelines and best practices to follow
            - Process/workflow to execute
            - What to avoid or watch out for
        tools: Comma-separated list of Claude Code tools this agent can use.
            Default: "Read,Write,Edit,Bash,Grep,Glob" (basic file and code tools).
            Available tools include: Read, Write, Edit, MultiEdit, Bash, Grep,
            Glob, Task (if agent needs to spawn sub-agents), TodoWrite, etc.
        model: Model to use for this agent. Options:
            - "sonnet" (default): Fast and capable (Claude 3.5 Sonnet)
            - "opus": Most capable, slower (Claude 3 Opus)
            - "haiku": Fastest, less capable (Claude 3 Haiku)
            - "inherit": Use same model as parent agent
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        Dictionary containing:
            - status: "defined" (agent definition created but not yet executing)
            - agent_operational: False (agent is not running yet)
            - agent_id: Name of the created agent
            - path: Absolute path to the agent file
            - message: Human-readable status message
            - execution_guidance: Object with next steps for using the agent

    Raises:
        ValueError: If name format is invalid or parameters are missing
        FileExistsError: If agent with this name already exists
        OSError: If file creation fails

    Example:
        >>> result = await define_agent(
        ...     name="code-specialist",
        ...     description="Use PROACTIVELY to implement code based on approved plans",
        ...     system_prompt=\"\"\"You are an expert software engineer.
        ...
        ...     ## Your Role
        ...     - Implement code based on approved plans
        ...     - Write clean, tested, production-ready code
        ...     - Follow project coding standards
        ...
        ...     ## Guidelines
        ...     - Always read existing code before making changes
        ...     - Run tests before committing
        ...     \"\"\",
        ...     tools="Read,Write,Edit,Bash,Grep,Glob",
        ...     model="sonnet"
        ... )
        >>> print(result["status"])
        defined
        >>> print(result["execution_guidance"]["example"])
        Task(subagent_type='code-specialist', prompt='Your task here')
    """
    try:
        # Validate inputs using utilities
        AgentUtilities.validate_agent_name(name)
        AgentUtilities.validate_agent_params(description, system_prompt)

        # Log operation
        if ctx:
            await ctx.info(f"Creating agent '{name}'...")

        # Create agent file using utilities
        agent_path = AgentUtilities.create_agent_file(
            name, description, system_prompt, tools, model
        )

        # Log success
        if ctx:
            await ctx.info(f"Agent '{name}' defined successfully at {agent_path}")

        return {
            "status": "defined",
            "agent_operational": False,
            "agent_id": name,
            "path": str(agent_path.absolute()),
            "message": f"Agent '{name}' definition created successfully. The agent is NOT yet executing.",
            "execution_guidance": {
                "note": "⚠️ Agent definition created but not executing yet",
                "next_action": "execute_agent",
                "instruction": "To use this agent, call Claude Code's Task tool with the agent name",
                "example": f"Task(subagent_type='{name}', prompt='Your task here')",
                "documentation": "See README.md for complete execution workflow",
            },
        }

    except (ValueError, ValidationError) as e:
        error_msg = f"Invalid input: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_operational": False,
            "agent_id": name,
            "path": "",
            "message": error_msg,
            "execution_guidance": {
                "note": "Agent definition failed - fix errors and try again",
                "next_action": "fix_errors",
                "instruction": "Correct the validation errors and call define_agent again",
                "example": f"define_agent(name='{name}', description='...', system_prompt='...')",
                "documentation": "See README.md for parameter requirements",
            },
        }

    except FileExistsError as e:
        error_msg = str(e)
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_operational": False,
            "agent_id": name,
            "path": "",
            "message": f"{error_msg}. Please choose a different name or delete the existing agent first.",
            "execution_guidance": {
                "note": "Agent already exists - choose different name or delete existing",
                "next_action": "resolve_conflict",
                "instruction": "Either choose a different agent name or delete the existing agent file",
                "example": "list_agents() to see existing agents, or use a different name",
                "documentation": "See README.md for agent management",
            },
        }

    except OSError as e:
        error_msg = f"Failed to create agent file: {e}"
        if ctx:
            await ctx.error(error_msg)
        raise AgentSpawnError(error_msg) from e
