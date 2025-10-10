"""
FastMCP Server for Claude Code Agent Orchestration.

This module provides the main MCP server instance that enables spawning
and managing Claude Code sub-agents through MCP tools.
"""

import logging
import sys
from pathlib import Path

from fastmcp import FastMCP

# Configure logging to stderr (NEVER stdout for STDIO transport!)
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)

# Create FastMCP server instance
mcp = FastMCP(
    name="claude-tools-mcp",
    instructions=(
        "MCP server for spawning and managing Claude Code sub-agents. "
        "Use the spawn_agent tool to create new specialized agents that can "
        "delegate tasks and collaborate on complex workflows."
    ),
)


@mcp.on_startup
async def startup() -> None:
    """Initialize server on startup."""
    logger.info("Claude Tools MCP Server starting...")

    # Ensure .claude/agents directory exists
    agents_dir = Path(".claude/agents")
    agents_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Agent directory ready: {agents_dir.absolute()}")


@mcp.on_shutdown
async def shutdown() -> None:
    """Clean up resources on shutdown."""
    logger.info("Claude Tools MCP Server shutting down...")


# Import and register tools
from mcp_server.tools.spawn_agent import spawn_agent  # noqa: E402

# Tools are automatically registered via @mcp.tool decorator


def main() -> None:
    """CLI entry point for running the MCP server."""
    logger.info("Starting Claude Tools MCP Server...")
    mcp.run()


if __name__ == "__main__":
    main()
