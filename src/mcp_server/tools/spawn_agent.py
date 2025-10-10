"""
Tool for spawning Claude Code sub-agents.

This module implements the spawn_agent tool that creates properly formatted
agent definition files in .claude/agents/ for Claude Code to load and use.
"""

import re
from pathlib import Path
from typing import Any

import yaml
from fastmcp import Context

from mcp_server.server import mcp


def _validate_agent_name(name: str) -> None:
    """
    Validate agent name format.

    Args:
        name: Agent name to validate

    Raises:
        ValueError: If name is invalid
    """
    if not name:
        raise ValueError("Agent name cannot be empty")

    if not re.match(r"^[a-zA-Z0-9_-]+$", name):
        raise ValueError(
            "Agent name must contain only alphanumeric characters, hyphens, and underscores"
        )

    if len(name) > 64:
        raise ValueError("Agent name must be 64 characters or less")


def _create_agent_file(
    name: str, description: str, system_prompt: str, tools: str, model: str
) -> Path:
    """
    Create agent definition file with YAML frontmatter.

    Args:
        name: Agent identifier
        description: When to use this agent
        system_prompt: Detailed instructions for the agent
        tools: Comma-separated tool names
        model: Model to use (sonnet/opus/haiku/inherit)

    Returns:
        Path to created agent file

    Raises:
        FileExistsError: If agent file already exists
        OSError: If file creation fails
    """
    agents_dir = Path(".claude/agents")
    agents_dir.mkdir(parents=True, exist_ok=True)

    agent_path = agents_dir / f"{name}.md"

    if agent_path.exists():
        raise FileExistsError(f"Agent '{name}' already exists at {agent_path}")

    # Create YAML frontmatter
    frontmatter = {"name": name, "description": description, "tools": tools, "model": model}

    # Build file content
    content = "---\n"
    content += yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)
    content += "---\n\n"
    content += system_prompt

    # Write to file
    agent_path.write_text(content, encoding="utf-8")

    return agent_path


@mcp.tool
async def spawn_agent(
    name: str,
    description: str,
    system_prompt: str,
    tools: str = "Read,Write,Edit,Bash,Grep,Glob",
    model: str = "sonnet",
    ctx: Context | None = None,
) -> dict[str, Any]:
    """
    Create a new Claude Code sub-agent.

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
            - status: "success" or "error"
            - agent_id: Name of the created agent
            - path: Absolute path to the agent file
            - message: Human-readable status message

    Raises:
        ValueError: If name format is invalid or parameters are missing
        FileExistsError: If agent with this name already exists
        OSError: If file creation fails

    Example:
        >>> result = await spawn_agent(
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
        success
    """
    try:
        # Validate inputs
        _validate_agent_name(name)

        if not description or not description.strip():
            raise ValueError("Agent description cannot be empty")

        if not system_prompt or not system_prompt.strip():
            raise ValueError("Agent system prompt cannot be empty")

        # Log operation
        if ctx:
            await ctx.info(f"Creating agent '{name}'...")

        # Create agent file
        agent_path = _create_agent_file(name, description, system_prompt, tools, model)

        # Log success
        if ctx:
            await ctx.info(f"Agent '{name}' created successfully at {agent_path}")

        return {
            "status": "success",
            "agent_id": name,
            "path": str(agent_path.absolute()),
            "message": f"Agent '{name}' created successfully. It can now be invoked using Claude Code's Task tool for delegation.",
        }

    except ValueError as e:
        error_msg = f"Invalid input: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": name,
            "path": "",
            "message": error_msg,
        }

    except FileExistsError as e:
        error_msg = str(e)
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": name,
            "path": "",
            "message": f"{error_msg}. Please choose a different name or delete the existing agent first.",
        }

    except OSError as e:
        error_msg = f"Failed to create agent file: {e}"
        if ctx:
            await ctx.error(error_msg)
        return {
            "status": "error",
            "agent_id": name,
            "path": "",
            "message": f"{error_msg}. Check file permissions and try again.",
        }
