"""
MCP Server for Claude Tools orchestration.

This package provides a FastMCP server that enables spawning and managing
Claude Code sub-agents through MCP tools.
"""

from mcp_server.server import main, mcp
from mcp_server.tools import invoke_agent, list_agents, spawn_agent

__version__ = "0.2.0"

__all__ = ["mcp", "main", "spawn_agent", "invoke_agent", "list_agents"]
