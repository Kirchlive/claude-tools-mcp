"""
Shared utilities for agent orchestration tools.

This module provides common utility functions used across multiple agent
tools to eliminate code duplication and ensure consistency. Extracted from
~130 lines of duplicated code across get_agent_invocation, get_agent_metadata,
task_orchestrate, task_orchestrate_batch, spawn_agent, and others.
"""

import random
import re
import time
from pathlib import Path
from typing import Any

import yaml


class AgentUtilities:
    """Shared utility functions for agent tools."""

    @staticmethod
    def read_agent_file(name: str) -> tuple[dict[str, Any], str]:
        """
        Read and parse agent definition file.

        Args:
            name: Agent name

        Returns:
            Tuple of (frontmatter dict, system prompt)

        Raises:
            FileNotFoundError: If agent file doesn't exist
            ValueError: If file format is invalid
        """
        agents_dir = Path(".claude/agents")
        agent_path = agents_dir / f"{name}.md"

        if not agent_path.exists():
            raise FileNotFoundError(
                f"Agent '{name}' not found. Use spawn_agent to create it first."
            )

        content = agent_path.read_text(encoding="utf-8")

        # Parse YAML frontmatter
        if not content.startswith("---\n"):
            raise ValueError(f"Agent file '{name}' has invalid format (missing frontmatter)")

        parts = content.split("---\n", 2)
        if len(parts) < 3:
            raise ValueError(f"Agent file '{name}' has invalid format")

        try:
            frontmatter = yaml.safe_load(parts[1])
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in agent '{name}': {e}") from e

        system_prompt = parts[2].strip()

        return frontmatter, system_prompt

    @staticmethod
    def calculate_capability_score(agent_capabilities: list[str], requirements: list[str]) -> float:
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

    @staticmethod
    def find_best_agent(
        agents: list[dict[str, Any]], requirements: list[str]
    ) -> dict[str, Any] | None:
        """
        Find best matching agent for requirements.

        Args:
            agents: List of agent dictionaries (must contain 'capabilities' field)
            requirements: List of required capability strings

        Returns:
            Best matching agent data or None if no matches found
        """
        if not agents:
            return None

        # Filter to active agents only
        active_agents = [a for a in agents if a.get("status") == "active"]

        if not active_agents:
            return None

        # Score each agent
        scored_agents = []
        for agent in active_agents:
            score = AgentUtilities.calculate_capability_score(
                agent.get("capabilities", []), requirements
            )
            if score > 0:
                scored_agents.append((score, agent))

        if not scored_agents:
            return None

        # Sort by score descending and return best match
        scored_agents.sort(key=lambda x: x[0], reverse=True)
        return scored_agents[0][1]

    @staticmethod
    def validate_agent_name(name: str) -> None:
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

    @staticmethod
    def create_agent_path(name: str) -> Path:
        """
        Generate standardized agent file path.

        Args:
            name: Agent name

        Returns:
            Path to agent file in .claude/agents/
        """
        agents_dir = Path(".claude/agents")
        agents_dir.mkdir(parents=True, exist_ok=True)
        return agents_dir / f"{name}.md"

    @staticmethod
    def format_yaml_frontmatter(config: dict[str, Any]) -> str:
        """
        Format configuration as YAML frontmatter.

        Args:
            config: Configuration dictionary

        Returns:
            Formatted YAML string with frontmatter delimiters
        """
        content = "---\n"
        content += yaml.dump(config, default_flow_style=False, sort_keys=False)
        content += "---\n\n"
        return content

    @staticmethod
    def generate_unique_id(prefix: str) -> str:
        """
        Generate unique ID with timestamp and random suffix.

        Args:
            prefix: ID prefix (e.g., "agent", "task", "swarm")

        Returns:
            Unique ID string in format: prefix_timestamp_random
        """
        timestamp = int(time.time())
        random_suffix = "".join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=6))
        return f"{prefix}_{timestamp}_{random_suffix}"

    @staticmethod
    def get_agents_dir() -> Path:
        """
        Get .claude/agents directory, creating if needed.

        Returns:
            Path to .claude/agents directory
        """
        agents_dir = Path(".claude/agents")
        agents_dir.mkdir(parents=True, exist_ok=True)
        return agents_dir

    @staticmethod
    def build_agent_invocation(
        agent_name: str, task_description: str, input_data: dict[str, Any] | None = None
    ) -> str:
        """
        Build @agent-name invocation string for Task tool.

        Args:
            agent_name: Name of agent to invoke
            task_description: Task description
            input_data: Optional input data to include

        Returns:
            Formatted invocation string
        """
        invocation = f"@{agent_name} {task_description}"
        if input_data:
            invocation += f"\n\nInput data: {yaml.dump(input_data, default_flow_style=False)}"
        return invocation

    @staticmethod
    def validate_agent_params(description: str, system_prompt: str) -> None:
        """
        Validate agent description and system_prompt are non-empty.

        Args:
            description: Agent description
            system_prompt: Agent system prompt

        Raises:
            ValueError: If parameters are empty
        """
        if not description or not description.strip():
            raise ValueError("Agent description cannot be empty")

        if not system_prompt or not system_prompt.strip():
            raise ValueError("Agent system prompt cannot be empty")

    @staticmethod
    def create_agent_file(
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
        agent_path = AgentUtilities.create_agent_path(name)

        if agent_path.exists():
            raise FileExistsError(f"Agent '{name}' already exists at {agent_path}")

        # Create YAML frontmatter
        frontmatter = {"name": name, "description": description, "tools": tools, "model": model}

        # Build file content
        content = AgentUtilities.format_yaml_frontmatter(frontmatter)
        content += system_prompt

        # Write to file
        agent_path.write_text(content, encoding="utf-8")

        return agent_path
