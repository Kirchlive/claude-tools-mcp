"""
MCP Tools for agent spawning and management.

This module contains tool implementations for creating and managing
Claude Code sub-agents.
"""

from mcp_server.tools.define_agent import define_agent
from mcp_server.tools.init_coordination import init_coordination
from mcp_server.tools.list_agents import list_agents
from mcp_server.tools.plan_tasks import plan_tasks
from mcp_server.tools.prepare_execution import prepare_execution
from mcp_server.tools.register_agents import register_agents

__all__ = [
    # Agent definition and discovery
    "define_agent",
    "list_agents",
    # Execution preparation
    "prepare_execution",
    # Coordination initialization
    "init_coordination",
    # Agent registration
    "register_agents",
    # Task planning
    "plan_tasks",
]
