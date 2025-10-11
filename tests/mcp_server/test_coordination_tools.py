"""Tests for coordination layer tools (swarm_init, agent_register, task_orchestrate)."""

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tracking import get_tracker


@pytest.fixture
def test_mcp(tmp_path, monkeypatch):
    """Create test MCP server with coordination tools."""
    monkeypatch.chdir(tmp_path)

    # Create test MCP server
    test_mcp_server = FastMCP("test-coordination-server")

    # Register coordination tools
    from mcp_server.tools.agent_register import agent_register
    from mcp_server.tools.swarm_init import swarm_init
    from mcp_server.tools.task_orchestrate import task_orchestrate

    test_mcp_server.tool(swarm_init)
    test_mcp_server.tool(agent_register)
    test_mcp_server.tool(task_orchestrate)

    return test_mcp_server


@pytest.fixture(autouse=True)
def clear_tracker():
    """Clear tracker state before and after each test."""
    tracker = get_tracker()
    tracker.clear_all()
    yield
    tracker.clear_all()


class TestSwarmInit:
    """Test swarm_init tool."""

    async def test_swarm_init_success(self, test_mcp):
        """Test successful swarm initialization with default values."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("swarm_init", {})

            assert result.data["status"] == "success"
            assert "swarm_id" in result.data
            assert result.data["topology"] == "mesh"
            assert result.data["max_agents"] == 10
            assert result.data["strategy"] == "auto"
            assert "message" in result.data

    async def test_swarm_init_mesh_topology(self, test_mcp):
        """Test swarm initialization with mesh topology."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "mesh",
                    "max_agents": 5,
                    "strategy": "round_robin",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["topology"] == "mesh"
            assert result.data["max_agents"] == 5
            assert result.data["strategy"] == "round_robin"

    async def test_swarm_init_hierarchical_topology(self, test_mcp):
        """Test swarm initialization with hierarchical topology."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "hierarchical",
                    "max_agents": 8,
                    "strategy": "capability_match",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["topology"] == "hierarchical"
            assert result.data["strategy"] == "capability_match"

    async def test_swarm_init_ring_topology(self, test_mcp):
        """Test swarm initialization with ring topology."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "ring",
                    "strategy": "load_balanced",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["topology"] == "ring"

    async def test_swarm_init_star_topology(self, test_mcp):
        """Test swarm initialization with star topology."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "star",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["topology"] == "star"

    async def test_swarm_init_invalid_topology(self, test_mcp):
        """Test that invalid topology is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "invalid_topology",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid topology" in result.data["message"]
            assert "invalid_topology" in result.data["message"]

    async def test_swarm_init_invalid_strategy(self, test_mcp):
        """Test that invalid strategy is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "strategy": "invalid_strategy",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid strategy" in result.data["message"]

    async def test_swarm_init_max_agents_validation(self, test_mcp):
        """Test that max_agents must be at least 1."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 0,
                },
            )

            assert result.data["status"] == "error"
            assert "max_agents must be at least 1" in result.data["message"]

            result2 = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": -5,
                },
            )

            assert result2.data["status"] == "error"

    async def test_swarm_init_creates_tracker_entry(self, test_mcp):
        """Test that swarm is tracked in AgentTracker."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "mesh",
                    "max_agents": 7,
                },
            )

            swarm_id = result.data["swarm_id"]
            swarm = tracker.get_swarm(swarm_id)

            assert swarm is not None
            assert swarm["id"] == swarm_id
            assert swarm["topology"] == "mesh"
            assert swarm["max_agents"] == 7
            assert swarm["agent_count"] == 0
            assert swarm["status"] == "active"

    async def test_swarm_init_with_name(self, test_mcp):
        """Test swarm initialization with custom name."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "name": "code-review-swarm",
                    "topology": "hierarchical",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["name"] == "code-review-swarm"

    async def test_swarm_init_without_name(self, test_mcp):
        """Test that default name is generated when not provided."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("swarm_init", {})

            assert result.data["status"] == "success"
            assert "name" in result.data
            assert result.data["name"].startswith("swarm-")

    async def test_swarm_init_all_strategies(self, test_mcp):
        """Test all valid strategy options."""
        strategies = ["auto", "round_robin", "capability_match", "load_balanced"]

        async with Client(test_mcp) as client:
            for strategy in strategies:
                result = await client.call_tool(
                    "swarm_init",
                    {
                        "strategy": strategy,
                    },
                )

                assert result.data["status"] == "success"
                assert result.data["strategy"] == strategy

    async def test_swarm_init_with_pre_registration(self, test_mcp):
        """Test swarm initialization with agent pre-registration."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "mesh",
                    "max_agents": 10,
                    "agent_templates": [
                        {
                            "agent_name": "code-gen-1",
                            "agent_type": "coder",
                            "capabilities": ["python", "algorithms"],
                        },
                        {
                            "agent_name": "code-gen-2",
                            "agent_type": "coder",
                            "capabilities": ["typescript", "react"],
                        },
                    ],
                },
            )

            assert result.data["status"] == "success"
            assert "pre_registered_agents" in result.data
            assert "pre_registered_count" in result.data
            assert result.data["pre_registered_count"] == 2
            assert len(result.data["pre_registered_agents"]) == 2

            # Verify agent details
            agents = result.data["pre_registered_agents"]
            assert agents[0]["agent_name"] == "code-gen-1"
            assert agents[1]["agent_name"] == "code-gen-2"
            assert "agent_id" in agents[0]
            assert "agent_id" in agents[1]

            # Verify swarm counts updated
            swarm_id = result.data["swarm_id"]
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 2  # type: ignore[index]
            assert swarm["active_agents"] == 2  # type: ignore[index]

            # Verify agents are tracked
            agent1 = tracker.get_agent(agents[0]["agent_id"])
            assert agent1 is not None
            assert agent1["name"] == "code-gen-1"
            assert agent1["type"] == "coder"
            assert agent1["capabilities"] == ["python", "algorithms"]
            assert agent1["swarm_id"] == swarm_id

    async def test_swarm_init_pre_registration_exceeds_max(self, test_mcp):
        """Test that pre-registration respects max_agents limit."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 2,
                    "agent_templates": [
                        {"agent_name": "agent1", "agent_type": "coder"},
                        {"agent_name": "agent2", "agent_type": "coder"},
                        {"agent_name": "agent3", "agent_type": "coder"},
                    ],
                },
            )

            assert result.data["status"] == "error"
            assert "Cannot pre-register 3 agents" in result.data["message"]
            assert "max_agents is 2" in result.data["message"]

    async def test_swarm_init_pre_registration_missing_agent_name(self, test_mcp):
        """Test that missing agent_name in template is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "agent_templates": [
                        {"agent_type": "coder"},
                    ],
                },
            )

            assert result.data["status"] == "error"
            assert "missing required field 'agent_name'" in result.data["message"]

    async def test_swarm_init_pre_registration_missing_agent_type(self, test_mcp):
        """Test that missing agent_type in template is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "agent_templates": [
                        {"agent_name": "test-agent"},
                    ],
                },
            )

            assert result.data["status"] == "error"
            assert "missing required field 'agent_type'" in result.data["message"]

    async def test_swarm_init_pre_registration_invalid_template_type(self, test_mcp):
        """Test that non-dict template is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "agent_templates": [
                        "invalid-template",
                    ],
                },
            )

            assert result.data["status"] == "error"
            assert "must be a dictionary" in result.data["message"]

    async def test_swarm_init_pre_registration_with_metadata(self, test_mcp):
        """Test pre-registration with agent metadata."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "agent_templates": [
                        {
                            "agent_name": "metadata-agent",
                            "agent_type": "coder",
                            "capabilities": ["python"],
                            "metadata": {
                                "version": "1.0",
                                "priority": "high",
                            },
                        },
                    ],
                },
            )

            assert result.data["status"] == "success"
            agent_id = result.data["pre_registered_agents"][0]["agent_id"]

            agent = tracker.get_agent(agent_id)
            assert agent["metadata"]["version"] == "1.0"  # type: ignore[index]
            assert agent["metadata"]["priority"] == "high"  # type: ignore[index]

    async def test_swarm_init_without_templates_backward_compatible(self, test_mcp):
        """Test that swarm_init without templates works as before."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "swarm_init",
                {
                    "topology": "mesh",
                    "max_agents": 5,
                },
            )

            assert result.data["status"] == "success"
            assert "pre_registered_agents" not in result.data
            assert "pre_registered_count" not in result.data


class TestAgentRegister:
    """Test agent_register tool."""

    async def test_agent_register_success(self, test_mcp):
        """Test basic agent registration."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "code-specialist",
                    "agent_type": "coder",
                },
            )

            assert result.data["status"] == "success"
            assert "agent_id" in result.data
            assert result.data["agent_name"] == "code-specialist"
            assert result.data["agent_type"] == "coder"
            assert result.data["registration_status"] == "active"

    async def test_agent_register_with_swarm(self, test_mcp):
        """Test agent registration to a swarm."""
        async with Client(test_mcp) as client:
            # First create a swarm
            swarm_result = await client.call_tool("swarm_init", {})
            swarm_id = swarm_result.data["swarm_id"]

            # Register agent to swarm
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "test-agent",
                    "agent_type": "tester",
                    "swarm_id": swarm_id,
                },
            )

            assert result.data["status"] == "success"
            assert result.data["swarm_id"] == swarm_id
            assert "joined swarm" in result.data["message"]

    async def test_agent_register_capabilities(self, test_mcp):
        """Test agent registration with capabilities."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "full-stack-dev",
                    "agent_type": "coder",
                    "capabilities": ["python", "typescript", "react", "testing"],
                },
            )

            assert result.data["status"] == "success"
            assert result.data["capabilities"] == [
                "python",
                "typescript",
                "react",
                "testing",
            ]

    async def test_agent_register_swarm_not_found(self, test_mcp):
        """Test that non-existent swarm returns error."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "test-agent",
                    "agent_type": "tester",
                    "swarm_id": "nonexistent_swarm",
                },
            )

            assert result.data["status"] == "error"
            assert "not found" in result.data["message"]
            assert "swarm_init" in result.data["message"]

    async def test_agent_register_swarm_at_capacity(self, test_mcp):
        """Test that swarm at capacity rejects new agents."""
        async with Client(test_mcp) as client:
            # Create swarm with max 2 agents
            swarm_result = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 2,
                },
            )
            swarm_id = swarm_result.data["swarm_id"]

            # Register first agent
            result1 = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "agent1",
                    "agent_type": "coder",
                    "swarm_id": swarm_id,
                },
            )
            assert result1.data["status"] == "success"

            # Register second agent
            result2 = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "agent2",
                    "agent_type": "tester",
                    "swarm_id": swarm_id,
                },
            )
            assert result2.data["status"] == "success"

            # Try to register third agent - should fail
            result3 = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "agent3",
                    "agent_type": "reviewer",
                    "swarm_id": swarm_id,
                },
            )
            assert result3.data["status"] == "error"
            assert "at capacity" in result3.data["message"]
            assert "2 agents" in result3.data["message"]

    async def test_agent_register_updates_swarm_count(self, test_mcp):
        """Test that agent registration updates swarm agent count."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            # Create swarm
            swarm_result = await client.call_tool("swarm_init", {})
            swarm_id = swarm_result.data["swarm_id"]

            # Verify initial count
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 0  # type: ignore[index]

            # Register first agent
            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "agent1",
                    "agent_type": "coder",
                    "swarm_id": swarm_id,
                },
            )

            # Verify count increased
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 1  # type: ignore[index]

            # Register second agent
            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "agent2",
                    "agent_type": "tester",
                    "swarm_id": swarm_id,
                },
            )

            # Verify count increased again
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 2  # type: ignore[index]

    async def test_agent_register_empty_name(self, test_mcp):
        """Test that empty agent name is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "",
                    "agent_type": "coder",
                },
            )

            assert result.data["status"] == "error"
            assert "agent_name cannot be empty" in result.data["message"]

    async def test_agent_register_empty_type(self, test_mcp):
        """Test that empty agent type is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "test-agent",
                    "agent_type": "",
                },
            )

            assert result.data["status"] == "error"
            assert "agent_type cannot be empty" in result.data["message"]

    async def test_agent_register_with_metadata(self, test_mcp):
        """Test agent registration with custom metadata."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "metadata-agent",
                    "agent_type": "coder",
                    "metadata": {
                        "version": "1.0",
                        "author": "test",
                        "priority": "high",
                    },
                },
            )

            assert result.data["status"] == "success"

            # Verify metadata is stored in tracker
            tracker = get_tracker()
            agent = tracker.get_agent(result.data["agent_id"])
            assert agent["metadata"]["version"] == "1.0"  # type: ignore[index]
            assert agent["metadata"]["author"] == "test"  # type: ignore[index]

    async def test_agent_register_creates_tracker_entry(self, test_mcp):
        """Test that agent is tracked in AgentTracker."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "track-test",
                    "agent_type": "coder",
                    "capabilities": ["python"],
                },
            )

            agent_id = result.data["agent_id"]
            agent = tracker.get_agent(agent_id)

            assert agent is not None
            assert agent["id"] == agent_id
            assert agent["name"] == "track-test"
            assert agent["type"] == "coder"
            assert agent["capabilities"] == ["python"]
            assert agent["status"] == "active"


class TestTaskOrchestrate:
    """Test task_orchestrate tool."""

    async def test_task_orchestrate_success(self, test_mcp):
        """Test basic task orchestration."""
        async with Client(test_mcp) as client:
            # Register an agent first
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "worker",
                    "agent_type": "coder",
                },
            )
            agent_id = agent_result.data["agent_id"]

            # Orchestrate task
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Implement user authentication",
                    "agent_id": agent_id,
                },
            )

            assert result.data["status"] == "success"
            assert "task_id" in result.data
            assert result.data["assigned_agent"] == agent_id
            assert result.data["priority"] == "medium"

            # Verify next_step field exists and has correct structure
            assert "next_step" in result.data
            assert result.data["next_step"]["action"] == "execute_with_task_tool"
            assert "instruction" in result.data["next_step"]
            assert "example" in result.data["next_step"]
            assert "Task(" in result.data["next_step"]["example"]

    async def test_task_orchestrate_with_agent_id(self, test_mcp):
        """Test manual task assignment to specific agent."""
        async with Client(test_mcp) as client:
            # Register agent
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "specialist",
                    "agent_type": "coder",
                },
            )
            agent_id = agent_result.data["agent_id"]

            # Manually assign task
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Review code changes",
                    "agent_id": agent_id,
                    "priority": "high",
                },
            )

            assert result.data["status"] == "success"
            assert result.data["assigned_agent"] == agent_id
            assert result.data["orchestration_plan"]["assignment_method"] == "manual"

            # Verify next_step for manual assignment
            assert "next_step" in result.data
            assert result.data["next_step"]["action"] == "execute_with_task_tool"
            assert "specialist" in result.data["next_step"]["example"]

    async def test_task_orchestrate_auto_assign(self, test_mcp):
        """Test automatic agent assignment based on capabilities."""
        async with Client(test_mcp) as client:
            # Register agents with different capabilities
            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "python-dev",
                    "agent_type": "coder",
                    "capabilities": ["python", "testing"],
                },
            )

            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "frontend-dev",
                    "agent_type": "coder",
                    "capabilities": ["react", "typescript"],
                },
            )

            # Request task with python requirement
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Write Python tests",
                    "requirements": ["python", "testing"],
                },
            )

            assert result.data["status"] == "success"
            assert result.data["assigned_agent"] is not None
            assert result.data["orchestration_plan"]["assignment_method"] == "capability_match"

            # Verify next_step for auto-assigned task
            assert "next_step" in result.data
            assert result.data["next_step"]["action"] == "execute_with_task_tool"
            assert "python-dev" in result.data["next_step"]["example"]

    async def test_task_orchestrate_priority_levels(self, test_mcp):
        """Test all priority levels."""
        priorities = ["low", "medium", "high", "critical"]

        async with Client(test_mcp) as client:
            # Register an agent
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "worker",
                    "agent_type": "coder",
                },
            )
            agent_id = agent_result.data["agent_id"]

            for priority in priorities:
                result = await client.call_tool(
                    "task_orchestrate",
                    {
                        "task_description": f"Task with {priority} priority",
                        "agent_id": agent_id,
                        "priority": priority,
                    },
                )

                assert result.data["status"] == "success"
                assert result.data["priority"] == priority

    async def test_task_orchestrate_with_dependencies(self, test_mcp):
        """Test task orchestration with dependencies."""
        async with Client(test_mcp) as client:
            # Register agent
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "worker",
                    "agent_type": "coder",
                },
            )
            agent_id = agent_result.data["agent_id"]

            # Create task with dependencies
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Deploy application",
                    "agent_id": agent_id,
                    "dependencies": ["task_123", "task_456"],
                },
            )

            assert result.data["status"] == "success"
            assert result.data["orchestration_plan"]["has_dependencies"]
            assert result.data["orchestration_plan"]["dependency_count"] == 2
            assert "waiting on 2 dependencies" in result.data["message"]

    async def test_task_orchestrate_no_capable_agent(self, test_mcp):
        """Test task orchestration when no capable agent exists."""
        async with Client(test_mcp) as client:
            # Register agent without matching capabilities
            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "frontend-dev",
                    "agent_type": "coder",
                    "capabilities": ["react"],
                },
            )

            # Request task requiring different capabilities
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Rust systems programming",
                    "requirements": ["rust", "systems"],
                },
            )

            assert result.data["status"] == "success"
            assert result.data["assigned_agent"] is None
            assert "pending agent assignment" in result.data["message"]

            # Verify next_step for unassigned task
            assert "next_step" in result.data
            assert result.data["next_step"]["action"] == "assign_agent_first"
            assert "instruction" in result.data["next_step"]

    async def test_task_orchestrate_invalid_priority(self, test_mcp):
        """Test that invalid priority is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Test task",
                    "priority": "invalid_priority",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid priority" in result.data["message"]

    async def test_task_orchestrate_empty_description(self, test_mcp):
        """Test that empty task description is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "",
                },
            )

            assert result.data["status"] == "error"
            assert "task_description cannot be empty" in result.data["message"]

    async def test_task_orchestrate_agent_not_found(self, test_mcp):
        """Test that non-existent agent returns error."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Test task",
                    "agent_id": "nonexistent_agent",
                },
            )

            assert result.data["status"] == "error"
            assert "not found" in result.data["message"]
            assert "agent_register" in result.data["message"]

    async def test_task_orchestrate_swarm_not_found(self, test_mcp):
        """Test that non-existent swarm returns error."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Test task",
                    "swarm_id": "nonexistent_swarm",
                },
            )

            assert result.data["status"] == "error"
            assert "not found" in result.data["message"]
            assert "swarm_init" in result.data["message"]

    async def test_task_orchestrate_creates_tracker_entry(self, test_mcp):
        """Test that task is tracked in AgentTracker."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            # Register agent
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "worker",
                    "agent_type": "coder",
                },
            )
            agent_id = agent_result.data["agent_id"]

            # Orchestrate task
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Build feature",
                    "agent_id": agent_id,
                    "priority": "high",
                },
            )

            task_id = result.data["task_id"]
            task = tracker.get_task(task_id)

            assert task is not None
            assert task["id"] == task_id
            assert task["description"] == "Build feature"
            assert task["priority"] == "high"
            assert task["assigned_agent"] == agent_id
            assert task["status"] == "pending"

    async def test_task_orchestrate_with_swarm(self, test_mcp):
        """Test task orchestration within a swarm."""
        tracker = get_tracker()

        async with Client(test_mcp) as client:
            # Create swarm
            swarm_result = await client.call_tool("swarm_init", {})
            swarm_id = swarm_result.data["swarm_id"]

            # Register agent to swarm
            agent_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "swarm-worker",
                    "agent_type": "coder",
                    "swarm_id": swarm_id,
                },
            )
            agent_id = agent_result.data["agent_id"]

            # Orchestrate task in swarm
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Swarm task",
                    "agent_id": agent_id,
                    "swarm_id": swarm_id,
                },
            )

            assert result.data["status"] == "success"

            # Verify swarm task count updated
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["task_count"] == 1  # type: ignore[index]
            assert swarm["pending_tasks"] == 1  # type: ignore[index]


class TestAgentTracker:
    """Test AgentTracker functionality."""

    def test_tracker_singleton(self):
        """Test that AgentTracker is a singleton."""
        tracker1 = get_tracker()
        tracker2 = get_tracker()

        assert tracker1 is tracker2

    def test_tracker_thread_safety(self):
        """Test concurrent access to tracker."""
        import threading

        tracker = get_tracker()
        results = []

        def register_agent(i):
            agent_id = tracker.generate_id("agent")
            tracked = tracker.track_agent(agent_id, {"name": f"agent-{i}"})
            results.append(tracked)

        # Create multiple threads
        threads = [threading.Thread(target=register_agent, args=(i,)) for i in range(10)]

        # Start all threads
        for t in threads:
            t.start()

        # Wait for all to complete
        for t in threads:
            t.join()

        # Verify all agents were tracked
        assert len(results) == 10
        assert len(tracker.agents) == 10

    def test_tracker_cascade_updates(self):
        """Test that parent swarm is updated when agents/tasks change."""
        tracker = get_tracker()

        # Create swarm
        swarm_id = tracker.generate_id("swarm")
        tracker.track_swarm(
            swarm_id,
            {
                "name": "test-swarm",
                "topology": "mesh",
                "max_agents": 10,
                "strategy": "auto",
                "status": "active",
            },
        )

        # Track agent in swarm
        agent_id = tracker.generate_id("agent")
        tracker.track_agent(
            agent_id,
            {
                "name": "test-agent",
                "type": "coder",
                "status": "active",
                "swarm_id": swarm_id,
            },
        )

        # Verify swarm counts updated
        swarm = tracker.get_swarm(swarm_id)
        assert swarm["agent_count"] == 1  # type: ignore[index]
        assert swarm["active_agents"] == 1  # type: ignore[index]

        # Update agent status
        tracker.update_agent_status(agent_id, "idle")

        # Verify swarm active count updated
        swarm = tracker.get_swarm(swarm_id)
        assert swarm["active_agents"] == 0  # type: ignore[index]

    def test_tracker_statistics(self):
        """Test tracker statistics computation."""
        tracker = get_tracker()

        # Create multiple entities
        for i in range(3):
            agent_id = tracker.generate_id("agent")
            tracker.track_agent(
                agent_id,
                {
                    "name": f"agent-{i}",
                    "type": "coder",
                    "status": "active" if i < 2 else "idle",
                },
            )

        for i in range(5):
            task_id = tracker.generate_id("task")
            status = "pending" if i < 2 else "completed"
            tracker.track_task(
                task_id,
                {
                    "description": f"task-{i}",
                    "status": status,
                    "priority": "medium",
                },
            )

        stats = tracker.get_stats()

        assert stats["total_agents"] == 3
        assert stats["active_agents"] == 2
        assert stats["total_tasks"] == 5
        assert stats["pending_tasks"] == 2
        assert stats["completed_tasks"] == 3


class TestCoordinationIntegration:
    """Integration tests for coordination workflow."""

    async def test_full_coordination_workflow(self, test_mcp):
        """Test complete swarm -> agent -> task workflow."""
        async with Client(test_mcp) as client:
            # 1. Initialize swarm
            swarm_result = await client.call_tool(
                "swarm_init",
                {
                    "name": "dev-team",
                    "topology": "hierarchical",
                    "max_agents": 5,
                    "strategy": "capability_match",
                },
            )
            assert swarm_result.data["status"] == "success"
            swarm_id = swarm_result.data["swarm_id"]

            # 2. Register multiple agents
            coder_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "code-specialist",
                    "agent_type": "coder",
                    "capabilities": ["python", "typescript"],
                    "swarm_id": swarm_id,
                },
            )
            assert coder_result.data["status"] == "success"

            tester_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "test-specialist",
                    "agent_type": "tester",
                    "capabilities": ["pytest", "testing"],
                    "swarm_id": swarm_id,
                },
            )
            assert tester_result.data["status"] == "success"

            # 3. Orchestrate tasks with auto-matching
            code_task = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Implement API endpoints",
                    "requirements": ["python"],
                    "swarm_id": swarm_id,
                    "priority": "high",
                },
            )
            assert code_task.data["status"] == "success"
            assert code_task.data["assigned_agent"] is not None

            test_task = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Write integration tests",
                    "requirements": ["testing"],
                    "swarm_id": swarm_id,
                    "dependencies": [code_task.data["task_id"]],
                },
            )
            assert test_task.data["status"] == "success"

            # 4. Verify coordination state
            tracker = get_tracker()
            swarm = tracker.get_swarm(swarm_id)

            assert swarm["agent_count"] == 2  # type: ignore[index]
            assert swarm["task_count"] == 2  # type: ignore[index]
            assert swarm["pending_tasks"] == 2  # type: ignore[index]

    async def test_capability_matching_workflow(self, test_mcp):
        """Test that capability matching selects best agent."""
        async with Client(test_mcp) as client:
            # Register agents with different capability scores
            await client.call_tool(
                "agent_register",
                {
                    "agent_name": "generalist",
                    "agent_type": "coder",
                    "capabilities": ["python"],  # 1/2 match
                },
            )

            specialist_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "specialist",
                    "agent_type": "coder",
                    "capabilities": ["python", "testing", "fastapi"],  # 2/2 match
                },
            )
            specialist_id = specialist_result.data["agent_id"]

            # Request task requiring python and testing
            result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Write Python tests",
                    "requirements": ["python", "testing"],
                },
            )

            # Should select specialist (higher capability score)
            assert result.data["status"] == "success"
            assert result.data["assigned_agent"] == specialist_id

    async def test_complete_coordination_to_execution_workflow(self, test_mcp, tmp_path):
        """Test the complete 2-layer workflow from coordination to execution guidance."""
        async with Client(test_mcp) as client:
            # Layer 1: Coordination - Set up swarm and agents
            # Step 1: Initialize swarm
            swarm_result = await client.call_tool(
                "swarm_init",
                {
                    "name": "test-workflow-swarm",
                    "topology": "mesh",
                    "max_agents": 5,
                    "strategy": "capability_match",
                },
            )
            assert swarm_result.data["status"] == "success"
            swarm_id = swarm_result.data["swarm_id"]

            # Step 2: Create agent definition file (spawn_agent creates this)
            agents_dir = tmp_path / ".claude" / "agents"
            agents_dir.mkdir(parents=True, exist_ok=True)

            agent_file_content = """---
name: code-specialist
description: Expert in writing Python code
tools: Read, Write, Edit, Bash
model: sonnet
---

You are an expert Python developer.

## Your Role
Implement code based on specifications.

## Guidelines
- Write clean, tested code
- Follow best practices
"""
            agent_file = agents_dir / "code-specialist.md"
            agent_file.write_text(agent_file_content)

            # Step 3: Register the agent to the swarm
            registration_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "code-specialist",
                    "agent_type": "coder",
                    "capabilities": ["python", "testing"],
                    "swarm_id": swarm_id,
                },
            )
            assert registration_result.data["status"] == "success"
            agent_id = registration_result.data["agent_id"]

            # Step 4: Orchestrate a task
            task_result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Implement user authentication module",
                    "requirements": ["python"],
                    "swarm_id": swarm_id,
                    "priority": "high",
                },
            )

            # Verify coordination layer complete
            assert task_result.data["status"] == "success"
            assert task_result.data["assigned_agent"] == agent_id
            assert task_result.data["priority"] == "high"
            assert "task_id" in task_result.data

            # Layer 2: Verify execution guidance
            # Verify next_step provides clear execution guidance
            assert "next_step" in task_result.data
            next_step = task_result.data["next_step"]

            # Check action type
            assert next_step["action"] == "execute_with_task_tool"

            # Check instruction is present
            assert "instruction" in next_step
            assert "Task tool" in next_step["instruction"]
            assert "Coordination complete" in next_step["instruction"]

            # Check example contains proper Task invocation
            assert "example" in next_step
            example = next_step["example"]
            assert "Task(" in example
            assert "subagent_type=" in example
            assert "code-specialist" in example
            assert "Implement user authentication" in example or "user authentication" in example

            # Verify orchestration plan
            plan = task_result.data["orchestration_plan"]
            assert plan["assignment_method"] == "capability_match"
            assert plan["assigned_agent"] == agent_id
            assert plan["priority"] == "high"

            # Verify tracker state
            tracker = get_tracker()
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 1  # type: ignore[index]
            assert swarm["task_count"] == 1  # type: ignore[index]

            task = tracker.get_task(task_result.data["task_id"])
            assert task["status"] == "pending"  # type: ignore[index]
            assert task["assigned_agent"] == agent_id  # type: ignore[index]

            # Layer 2 simulation: What would happen next
            # (In real usage, Claude Code would execute: Task(subagent_type='code-specialist', ...))
            # We can't test the Task tool here as it's Claude Code-specific,
            # but we've verified that coordination provides all necessary metadata
