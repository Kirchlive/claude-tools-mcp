"""
Custom exceptions for agent orchestration tools.

This module defines a hierarchy of specific exceptions for agent tools,
replacing generic Exception catches with clear, actionable error types.
"""


class AgentToolError(Exception):
    """Base exception for all agent tool errors."""

    pass


class AgentSpawnError(AgentToolError):
    """Raised when agent spawning/definition fails."""

    pass


class AgentNotFoundError(AgentToolError):
    """Raised when referenced agent doesn't exist."""

    pass


class AgentFileError(AgentToolError):
    """Raised when agent file operations fail."""

    pass


class OrchestrationError(AgentToolError):
    """Raised when task orchestration fails."""

    pass


class RegistrationError(AgentToolError):
    """Raised when agent registration fails."""

    pass


class SwarmError(AgentToolError):
    """Raised when swarm operations fail."""

    pass


class ValidationError(AgentToolError):
    """Raised when input validation fails."""

    pass
