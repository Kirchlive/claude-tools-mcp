"""
FastMCP Server for Claude Code Agent Orchestration.

This module provides the main MCP server instance that enables spawning
and managing Claude Code sub-agents through MCP tools.
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastmcp import FastMCP

# Configure logging to stderr (NEVER stdout for STDIO transport!)
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)


@asynccontextmanager
async def lifespan(server: FastMCP):
    """Lifespan context manager for server initialization and cleanup."""
    # Startup
    logger.info("Claude Tools MCP Server starting...")

    # Ensure .claude/agents directory exists
    agents_dir = Path(".claude/agents")
    agents_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Agent directory ready: {agents_dir.absolute()}")

    yield

    # Shutdown
    logger.info("Claude Tools MCP Server shutting down...")


# Create FastMCP server instance
mcp = FastMCP(
    name="claude-tools-mcp",
    instructions=(
        "MCP server for spawning and managing Claude Code sub-agents. "
        "Use the spawn_agent tool to create new specialized agents that can "
        "delegate tasks and collaborate on complex workflows."
    ),
    lifespan=lifespan,
)

# Import and register tools
# Note: Import after mcp instance creation to avoid circular imports
from mcp_server.tools.agent_register import agent_register
from mcp_server.tools.get_agent_invocation import get_agent_invocation
from mcp_server.tools.invoke_agent import invoke_agent
from mcp_server.tools.list_agents import list_agents
from mcp_server.tools.spawn_agent import spawn_agent
from mcp_server.tools.swarm_init import swarm_init
from mcp_server.tools.task_orchestrate import task_orchestrate

# Register tools manually (avoiding circular import with @mcp.tool decorator)
# Core agent lifecycle
mcp.tool(spawn_agent)
mcp.tool(get_agent_invocation)
mcp.tool(invoke_agent)
mcp.tool(list_agents)

# Coordination layer
mcp.tool(swarm_init)
mcp.tool(agent_register)
mcp.tool(task_orchestrate)


def main() -> None:
    """CLI entry point for running the MCP server."""
    logger.info("Starting Claude Tools MCP Server...")
    mcp.run()


if __name__ == "__main__":
    main()
