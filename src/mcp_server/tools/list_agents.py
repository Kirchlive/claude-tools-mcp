"""
Tool for listing spawned Claude Code agents.

This module implements the list_agents tool that scans the .claude/agents/
directory and returns information about all available agents.
"""

from pathlib import Path
from typing import Any

import yaml

from fastmcp import Context


def _scan_agents_directory() -> list[dict[str, Any]]:
    """
    Scan .claude/agents/ directory for agent files.

    Returns:
        List of agent metadata dicts

    Raises:
        OSError: If directory cannot be read
    """
    agents_dir = Path(".claude/agents")

    if not agents_dir.exists():
        return []

    agents = []

    for agent_file in sorted(agents_dir.glob("*.md")):
        try:
            content = agent_file.read_text(encoding="utf-8")

            # Parse YAML frontmatter
            if content.startswith("---\n"):
                parts = content.split("---\n", 2)
                if len(parts) >= 3:
                    frontmatter = yaml.safe_load(parts[1])
                    agents.append(
                        {
                            "name": frontmatter.get("name", agent_file.stem),
                            "description": frontmatter.get("description", ""),
                            "tools": frontmatter.get("tools", ""),
                            "model": frontmatter.get("model", "inherit"),
                            "file": str(agent_file.absolute()),
                        }
                    )
        except (yaml.YAMLError, OSError):
            # Skip invalid files
            continue

    return agents


async def list_agents(include_details: bool = True, ctx: Context | None = None) -> dict[str, Any]:
    """
    List all spawned agents in .claude/agents/ directory.

    This tool scans the .claude/agents/ directory and returns information
    about all available agents that have been created via spawn_agent.

    Args:
        include_details: Include full agent metadata (default: True).
                        If False, returns only agent names.
        ctx: FastMCP context (auto-injected, do not pass manually)

    Returns:
        Dictionary containing:
            - status: "success" or "error"
            - count: Number of agents found
            - agents: List of agent names (if include_details=False)
            - agents_details: List of agent metadata (if include_details=True)
            - message: Human-readable status message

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
                "status": "success",
                "count": len(agents_data),
                "agents_details": agents_data,
                "message": (
                    f"Found {len(agents_data)} agent(s). "
                    f"Use invoke_agent to run them or spawn_agent to create new ones."
                ),
            }
        else:
            agent_names = [agent["name"] for agent in agents_data]
            response_data = {
                "status": "success",
                "count": len(agent_names),
                "agents": agent_names,
                "message": (
                    f"Found {len(agent_names)} agent(s): {', '.join(agent_names) if agent_names else 'none'}"
                ),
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
        return {
            "status": "error",
            "count": 0,
            "agents": [],
            "agents_details": [],
            "message": f"{error_msg} Check directory permissions.",
        }
