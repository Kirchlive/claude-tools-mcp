"""
MCP Server for Claude Tools orchestration.

This package provides a FastMCP server that enables spawning and managing
Claude Code sub-agents through MCP tools.
"""

from mcp_server.server import main, mcp
from mcp_server.tools import (
    define_agent,
    register_agents,
    plan_tasks,
    prepare_execution,
    init_coordination,
    list_agents,
)

__version__ = "0.2.0"

__all__ = [
    "mcp",
    "main",
    "define_agent",
    "register_agents",
    "plan_tasks",
    "prepare_execution",
    "init_coordination",
    "list_agents",
]
