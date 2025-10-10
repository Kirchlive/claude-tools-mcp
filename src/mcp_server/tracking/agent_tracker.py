"""
AgentTracker: In-memory real-time state tracking for agent coordination.

This module implements the singleton AgentTracker that provides fast in-memory
access to agent, swarm, and task state. Based on claude-flow coordination patterns.
"""

import secrets
import time
from datetime import datetime
from threading import Lock
from typing import Any


class AgentTracker:
    """
    Singleton tracker for real-time agent, swarm, and task state.

    This provides fast in-memory access for coordination operations.
    Should be used in conjunction with persistent storage (future memory store).

    Thread-safe operations using locks for concurrent access.
    """

    _instance: "AgentTracker | None" = None
    _lock: Lock = Lock()

    def __new__(cls) -> "AgentTracker":
        """Ensure singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        """Initialize tracker state if not already initialized."""
        if self._initialized:
            return

        self.agents: dict[str, dict[str, Any]] = {}
        self.swarms: dict[str, dict[str, Any]] = {}
        self.tasks: dict[str, dict[str, Any]] = {}
        self._data_lock = Lock()
        self._initialized = True

    # Agent Tracking Methods

    def track_agent(self, agent_id: str, agent_data: dict[str, Any]) -> dict[str, Any]:
        """
        Track a new agent in real-time state.

        Args:
            agent_id: Unique agent identifier
            agent_data: Agent metadata (name, type, status, capabilities, etc.)

        Returns:
            Complete agent data with timestamps
        """
        with self._data_lock:
            now = datetime.now().isoformat()
            tracked_data = {
                **agent_data,
                "id": agent_id,
                "created_at": now,
                "last_active": now,
            }
            self.agents[agent_id] = tracked_data

            # Update parent swarm counts if applicable
            if "swarm_id" in agent_data and agent_data["swarm_id"]:
                swarm_id = agent_data["swarm_id"]
                if swarm_id in self.swarms:
                    swarm = self.swarms[swarm_id]
                    swarm["agent_count"] = swarm.get("agent_count", 0) + 1
                    swarm["active_agents"] = swarm.get("active_agents", 0) + 1

            return tracked_data

    def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        """
        Retrieve agent data by ID.

        Args:
            agent_id: Agent identifier

        Returns:
            Agent data or None if not found
        """
        with self._data_lock:
            return self.agents.get(agent_id)

    def get_agents(self, swarm_id: str | None = None) -> list[dict[str, Any]]:
        """
        Get all agents, optionally filtered by swarm.

        Args:
            swarm_id: Optional swarm ID to filter by

        Returns:
            List of agent data dictionaries
        """
        with self._data_lock:
            if swarm_id:
                return [
                    agent for agent in self.agents.values() if agent.get("swarm_id") == swarm_id
                ]
            return list(self.agents.values())

    def update_agent_status(self, agent_id: str, status: str) -> bool:
        """
        Update agent status and last_active timestamp.

        Args:
            agent_id: Agent identifier
            status: New status (active, idle, busy, completed, failed)

        Returns:
            True if updated, False if agent not found
        """
        with self._data_lock:
            if agent_id not in self.agents:
                return False

            agent = self.agents[agent_id]
            old_status = agent.get("status")
            agent["status"] = status
            agent["last_active"] = datetime.now().isoformat()

            # Update parent swarm counts
            if "swarm_id" in agent and agent["swarm_id"]:
                swarm_id = agent["swarm_id"]
                if swarm_id in self.swarms:
                    swarm = self.swarms[swarm_id]
                    if old_status == "active" and status != "active":
                        swarm["active_agents"] = max(0, swarm.get("active_agents", 0) - 1)
                    elif old_status != "active" and status == "active":
                        swarm["active_agents"] = swarm.get("active_agents", 0) + 1

            return True

    # Swarm Tracking Methods

    def track_swarm(self, swarm_id: str, swarm_data: dict[str, Any]) -> dict[str, Any]:
        """
        Track a new swarm configuration.

        Args:
            swarm_id: Unique swarm identifier
            swarm_data: Swarm configuration (topology, max_agents, strategy, etc.)

        Returns:
            Complete swarm data with timestamps
        """
        with self._data_lock:
            now = datetime.now().isoformat()
            tracked_data = {
                **swarm_data,
                "id": swarm_id,
                "created_at": now,
                "last_updated": now,
                "agent_count": 0,
                "active_agents": 0,
                "task_count": 0,
                "pending_tasks": 0,
                "completed_tasks": 0,
            }
            self.swarms[swarm_id] = tracked_data
            return tracked_data

    def get_swarm(self, swarm_id: str) -> dict[str, Any] | None:
        """
        Retrieve swarm data by ID.

        Args:
            swarm_id: Swarm identifier

        Returns:
            Swarm data or None if not found
        """
        with self._data_lock:
            return self.swarms.get(swarm_id)

    def get_swarms(self) -> list[dict[str, Any]]:
        """
        Get all tracked swarms.

        Returns:
            List of swarm data dictionaries
        """
        with self._data_lock:
            return list(self.swarms.values())

    # Task Tracking Methods

    def track_task(self, task_id: str, task_data: dict[str, Any]) -> dict[str, Any]:
        """
        Track a new task in the system.

        Args:
            task_id: Unique task identifier
            task_data: Task metadata (description, priority, status, etc.)

        Returns:
            Complete task data with timestamps
        """
        with self._data_lock:
            now = datetime.now().isoformat()
            tracked_data = {
                **task_data,
                "id": task_id,
                "created_at": now,
                "last_updated": now,
            }
            self.tasks[task_id] = tracked_data

            # Update parent swarm counts
            if "swarm_id" in task_data and task_data["swarm_id"]:
                swarm_id = task_data["swarm_id"]
                if swarm_id in self.swarms:
                    swarm = self.swarms[swarm_id]
                    swarm["task_count"] = swarm.get("task_count", 0) + 1
                    if task_data.get("status") == "pending":
                        swarm["pending_tasks"] = swarm.get("pending_tasks", 0) + 1

            return tracked_data

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        """
        Retrieve task data by ID.

        Args:
            task_id: Task identifier

        Returns:
            Task data or None if not found
        """
        with self._data_lock:
            return self.tasks.get(task_id)

    def get_tasks(self, swarm_id: str | None = None) -> list[dict[str, Any]]:
        """
        Get all tasks, optionally filtered by swarm.

        Args:
            swarm_id: Optional swarm ID to filter by

        Returns:
            List of task data dictionaries
        """
        with self._data_lock:
            if swarm_id:
                return [task for task in self.tasks.values() if task.get("swarm_id") == swarm_id]
            return list(self.tasks.values())

    def update_task_status(self, task_id: str, status: str) -> bool:
        """
        Update task status with cascade effects on parent swarm.

        Args:
            task_id: Task identifier
            status: New status (pending, running, completed, failed)

        Returns:
            True if updated, False if task not found
        """
        with self._data_lock:
            if task_id not in self.tasks:
                return False

            task = self.tasks[task_id]
            old_status = task.get("status")
            task["status"] = status
            task["last_updated"] = datetime.now().isoformat()

            # Update parent swarm counts
            if "swarm_id" in task and task["swarm_id"]:
                swarm_id = task["swarm_id"]
                if swarm_id in self.swarms:
                    swarm = self.swarms[swarm_id]

                    # Pending task count adjustments
                    if old_status == "pending" and status != "pending":
                        swarm["pending_tasks"] = max(0, swarm.get("pending_tasks", 0) - 1)
                    elif old_status != "pending" and status == "pending":
                        swarm["pending_tasks"] = swarm.get("pending_tasks", 0) + 1

                    # Completed task count adjustments
                    if status == "completed" and old_status != "completed":
                        swarm["completed_tasks"] = swarm.get("completed_tasks", 0) + 1

            return True

    def store_task_result(self, task_id: str, result: Any) -> bool:
        """
        Store task execution result and mark as completed.

        Args:
            task_id: Task identifier
            result: Task execution result

        Returns:
            True if stored successfully
        """
        with self._data_lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task["result"] = result
                task["completed_at"] = datetime.now().isoformat()
                self.update_task_status(task_id, "completed")
                return True

            # Store even if not tracked (resilience pattern)
            self.tasks[task_id] = {
                "id": task_id,
                "result": result,
                "status": "completed",
                "completed_at": datetime.now().isoformat(),
            }
            return True

    # Utility Methods

    def generate_id(self, prefix: str = "entity") -> str:
        """
        Generate a unique ID with timestamp and random component.

        Args:
            prefix: ID prefix (agent, swarm, task, etc.)

        Returns:
            Unique identifier string
        """
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(3)
        return f"{prefix}_{timestamp}_{random_suffix}"

    def clear_all(self) -> None:
        """Clear all tracked state. Use with caution - primarily for testing."""
        with self._data_lock:
            self.agents.clear()
            self.swarms.clear()
            self.tasks.clear()

    def get_stats(self) -> dict[str, Any]:
        """
        Get overall tracker statistics.

        Returns:
            Statistics about tracked entities
        """
        with self._data_lock:
            return {
                "total_agents": len(self.agents),
                "active_agents": sum(
                    1 for a in self.agents.values() if a.get("status") == "active"
                ),
                "total_swarms": len(self.swarms),
                "total_tasks": len(self.tasks),
                "pending_tasks": sum(
                    1 for t in self.tasks.values() if t.get("status") == "pending"
                ),
                "completed_tasks": sum(
                    1 for t in self.tasks.values() if t.get("status") == "completed"
                ),
            }


# Global singleton accessor
def get_tracker() -> AgentTracker:
    """
    Get the global AgentTracker singleton instance.

    Returns:
        The singleton AgentTracker instance
    """
    return AgentTracker()
