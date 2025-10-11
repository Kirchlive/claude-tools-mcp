"""
Tool for listing spawned Claude Code agents.

This module implements the list_agents tool that scans the .claude/agents/
directory and returns information about all available agents.
"""

from typing import Any

from fastmcp import Context

from .agent_utils import AgentUtilities
from .exceptions import AgentFileError


def _scan_agents_directory() -> list[dict[str, Any]]:
    """
    Scan .claude/agents/ directory for agent files.

    Returns:
        List of agent metadata dicts

    Raises:
        OSError: If directory cannot be read
    """
    agents_dir = AgentUtilities.get_agents_dir()

    if not agents_dir.exists():
        return []

    agents = []

    for agent_file in sorted(agents_dir.glob("*.md")):
        try:
            # Use AgentUtilities to read agent file
            agent_name = agent_file.stem
            frontmatter, _ = AgentUtilities.read_agent_file(agent_name)

            agents.append(
                {
                    "name": frontmatter.get("name", agent_name),
                    "description": frontmatter.get("description", ""),
                    "tools": frontmatter.get("tools", ""),
                    "model": frontmatter.get("model", "inherit"),
                    "file": str(agent_file.absolute()),
                }
            )
        except (FileNotFoundError, ValueError, OSError):
            # Skip invalid files
            continue

    return agents


async def list_agents(include_details: bool = True, ctx: Context | None = None) -> dict[str, Any]:
    """
    List all spawned agents in .claude/agents/ directory.

    This tool scans the .claude/agents/ directory and returns information
    about all available agents that have been created via define_agent.

    Args:
        include_details: Include full agent metadata (default: True).
                        If False, returns only agent names.
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        Dictionary containing:
            - status: "listed" or "error"
            - count: Number of agents found
            - agents: List of agent names (if include_details=False)
            - agents_details: List of agent metadata (if include_details=True)
            - message: Human-readable status message
            - execution_guidance: Object with next steps

    Example:
        >>> result = await list_agents(include_details=True)
        >>> print(result["count"])
        3
        >>> print(result["agents_details"][0])
        {
            "name": "code-specialist",
            "description": "Expert in writing Python code",
            "tools": "Read,Write,Edit,Bash",
            "model": "sonnet",
            "file": "/path/to/.claude/agents/code-specialist.md"
        }

        >>> # List only names
        >>> result = await list_agents(include_details=False)
        >>> print(result["agents"])
        ["code-specialist", "test-writer", "reviewer"]
    """
    try:
        # Log operation
        if ctx:
            await ctx.info("Scanning .claude/agents/ directory...")

        # Scan agents directory
        agents_data = _scan_agents_directory()

        # Build response
        if include_details:
            response_data = {
                "status": "listed",
                "count": len(agents_data),
                "agents_details": agents_data,
                "message": (
                    f"Found {len(agents_data)} agent(s). "
                    f"Use prepare_execution to get execution metadata or define_agent to create new ones."
                ),
                "execution_guidance": {
                    "note": f"Found {len(agents_data)} defined agent(s) - none are currently executing",
                    "next_action": "execute_agent" if agents_data else "define_agent",
                    "instruction": "To use an agent, call Claude Code's Task tool with the agent name"
                    if agents_data
                    else "No agents found - create one with define_agent first",
                    "example": f"Task(subagent_type='{agents_data[0]['name']}', prompt='Your task')"
                    if agents_data
                    else "define_agent(name='my-agent', description='...', system_prompt='...')",
                    "documentation": "See README.md for agent execution workflow",
                },
            }
        else:
            agent_names = [agent["name"] for agent in agents_data]
            response_data = {
                "status": "listed",
                "count": len(agent_names),
                "agents": agent_names,
                "message": (
                    f"Found {len(agent_names)} agent(s): {', '.join(agent_names) if agent_names else 'none'}"
                ),
                "execution_guidance": {
                    "note": f"Found {len(agent_names)} defined agent(s) - none are currently executing",
                    "next_action": "execute_agent" if agent_names else "define_agent",
                    "instruction": "To use an agent, call Claude Code's Task tool with the agent name"
                    if agent_names
                    else "No agents found - create one with define_agent first",
                    "example": f"Task(subagent_type='{agent_names[0]}', prompt='Your task')"
                    if agent_names
                    else "define_agent(name='my-agent', description='...', system_prompt='...')",
                    "documentation": "See README.md for agent execution workflow",
                },
            }

        # Log success
        if ctx:
            agent_names = [agent["name"] for agent in agents_data]
            await ctx.info(
                f"Found {len(agents_data)} agent(s): {', '.join(agent_names) if agent_names else 'none'}"
            )

        return response_data

    except OSError as e:
        error_msg = f"Failed to scan agents directory: {e}"
        if ctx:
            await ctx.error(error_msg)
        raise AgentFileError(error_msg) from e
