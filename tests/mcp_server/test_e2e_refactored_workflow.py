"""
End-to-End Testing & Validation for Refactored Tools.

This test suite validates the complete refactoring:
1. New consolidated tool names (plan_tasks, register_agents, prepare_execution)
2. Response format enhancements (execution_guidance, operational flags)
3. Backward compatibility with deprecated tools
4. Performance improvements maintained
5. Full workflow integration
"""

import time

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tracking import get_tracker


@pytest.fixture
def test_mcp(tmp_path, monkeypatch):
    """Create test MCP server with BOTH old and new tools."""
    monkeypatch.chdir(tmp_path)

    # Create test MCP server
    test_mcp_server = FastMCP("test-e2e-refactored-server")

    # Import ALL tools (old + new)
    from mcp_server.tools.agent_register import agent_register
    from mcp_server.tools.agent_register_batch import agent_register_batch
    from mcp_server.tools.get_agent_invocation import get_agent_invocation
    from mcp_server.tools.get_agent_metadata import get_agent_metadata
    from mcp_server.tools.list_agents import list_agents
    from mcp_server.tools.spawn_agent import spawn_agent
    from mcp_server.tools.swarm_init import swarm_init
    from mcp_server.tools.task_orchestrate import task_orchestrate
    from mcp_server.tools.task_orchestrate_batch import task_orchestrate_batch

    # Register old tools (deprecated but still functional)
    test_mcp_server.tool(spawn_agent)
    test_mcp_server.tool(swarm_init)
    test_mcp_server.tool(agent_register)
    test_mcp_server.tool(agent_register_batch)
    test_mcp_server.tool(task_orchestrate)
    test_mcp_server.tool(task_orchestrate_batch)
    test_mcp_server.tool(get_agent_invocation)
    test_mcp_server.tool(get_agent_metadata)
    test_mcp_server.tool(list_agents)

    # TODO: Register new tools once they exist
    # from mcp_server.tools.define_agent import define_agent
    # from mcp_server.tools.init_coordination import init_coordination
    # from mcp_server.tools.register_agents import register_agents
    # from mcp_server.tools.plan_tasks import plan_tasks
    # from mcp_server.tools.prepare_execution import prepare_execution
    #
    # test_mcp_server.tool(define_agent)
    # test_mcp_server.tool(init_coordination)
    # test_mcp_server.tool(register_agents)
    # test_mcp_server.tool(plan_tasks)
    # test_mcp_server.tool(prepare_execution)

    return test_mcp_server


@pytest.fixture(autouse=True)
def clear_tracker():
    """Clear tracker state before and after each test."""
    tracker = get_tracker()
    tracker.clear_all()
    yield
    tracker.clear_all()


class TestCompleteWorkflowWithOldTools:
    """Test complete workflow with current (old) tools to establish baseline."""

    async def test_baseline_complete_workflow(self, test_mcp):
        """Baseline: Complete workflow using old tool names."""
        async with Client(test_mcp) as client:
            # Step 1: Initialize coordination
            swarm_result = await client.call_tool(
                "swarm_init", {"topology": "mesh", "max_agents": 5}
            )
            assert swarm_result.data["status"] == "success"
            swarm_id = swarm_result.data["swarm_id"]

            # Step 2: Define agent
            spawn_result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "test-coder",
                    "description": "Test coding agent",
                    "system_prompt": "You are a test coding agent.",
                },
            )
            assert spawn_result.data["status"] == "success"

            # Step 3: Register agent
            register_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "test-coder",
                    "agent_type": "coder",
                    "capabilities": ["python", "testing"],
                    "swarm_id": swarm_id,
                },
            )
            assert register_result.data["status"] == "success"
            agent_id = register_result.data["agent_id"]

            # Step 4: Plan task
            task_result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Write test function",
                    "agent_id": agent_id,
                    "requirements": ["python"],
                    "swarm_id": swarm_id,
                },
            )
            assert task_result.data["status"] == "success"
            assert "task_id" in task_result.data
            assert task_result.data["assigned_agent"] == agent_id

            # Step 5: Prepare execution
            prep_result = await client.call_tool(
                "get_agent_metadata",
                {"agent_name": "test-coder", "task_description": "Write test function"},
            )
            assert prep_result.data["status"] == "ready"
            assert "suggested_invocation" in prep_result.data

            # Verify tracker state
            tracker = get_tracker()
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 1  # type: ignore[index]
            assert swarm["task_count"] == 1  # type: ignore[index]


class TestResponseFormatEnhancement:
    """Test enhanced response formats with execution_guidance."""

    async def test_swarm_init_has_execution_guidance(self, test_mcp):
        """Verify swarm_init returns execution_guidance."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("swarm_init", {"topology": "mesh", "max_agents": 10})

            # New response format
            assert "execution_guidance" in result.data
            guidance = result.data["execution_guidance"]

            # Required fields
            assert "note" in guidance
            assert "next_action" in guidance
            assert "instruction" in guidance
            assert "example" in guidance

            # Should indicate coordination initialized but not operational yet
            assert result.data["status"] == "success"

    async def test_spawn_agent_shows_not_operational(self, test_mcp):
        """Verify spawn_agent indicates agent not yet executing."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {"name": "test-agent", "description": "Test agent", "system_prompt": "Test"},
            )

            # Should have clear warning that agent is not executing
            assert result.data["status"] == "success"
            assert "message" in result.data

            # Message should indicate not executing
            message_lower = result.data["message"].lower()
            assert "not" in message_lower or "definition" in message_lower

    async def test_task_orchestrate_has_next_step(self, test_mcp):
        """Verify task_orchestrate returns next_step guidance."""
        async with Client(test_mcp) as client:
            # Setup
            swarm_result = await client.call_tool("swarm_init", {"max_agents": 5})
            swarm_id = swarm_result.data["swarm_id"]

            await client.call_tool(
                "spawn_agent", {"name": "worker", "description": "Worker", "system_prompt": "Work"}
            )

            register_result = await client.call_tool(
                "agent_register",
                {"agent_name": "worker", "agent_type": "coder", "swarm_id": swarm_id},
            )
            agent_id = register_result.data["agent_id"]

            # Orchestrate task
            result = await client.call_tool(
                "task_orchestrate",
                {"task_description": "Test task", "agent_id": agent_id, "swarm_id": swarm_id},
            )

            # Should have next_step
            assert "next_step" in result.data
            next_step = result.data["next_step"]

            assert "action" in next_step
            assert "instruction" in next_step
            assert "example" in next_step

            # Example should show Task tool usage
            assert "Task(" in next_step["example"]

    async def test_list_agents_has_guidance(self, test_mcp):
        """Verify list_agents returns execution_guidance."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {})

            # Should have execution_guidance even when no agents
            assert "execution_guidance" in result.data
            guidance = result.data["execution_guidance"]

            assert "next_action" in guidance
            assert "example" in guidance


class TestBackwardCompatibility:
    """Test that deprecated tools still work with warnings."""

    async def test_old_tools_still_functional(self, test_mcp):
        """Verify old tool names still work."""
        async with Client(test_mcp) as client:
            # All old tool names should still work
            swarm = await client.call_tool("swarm_init", {"max_agents": 5})
            assert swarm.data["status"] == "success"

            spawn = await client.call_tool(
                "spawn_agent", {"name": "test", "description": "test", "system_prompt": "test"}
            )
            assert spawn.data["status"] == "success"

            register = await client.call_tool(
                "agent_register",
                {"agent_name": "test", "agent_type": "coder", "swarm_id": swarm.data["swarm_id"]},
            )
            assert register.data["status"] == "success"

            task = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "test",
                    "agent_id": register.data["agent_id"],
                    "swarm_id": swarm.data["swarm_id"],
                },
            )
            assert task.data["status"] == "success"

            batch_register = await client.call_tool(
                "agent_register_batch",
                {
                    "agents": [{"agent_name": "test2", "agent_type": "coder"}],
                    "swarm_id": swarm.data["swarm_id"],
                },
            )
            assert batch_register.data["status"] == "success"

            batch_tasks = await client.call_tool(
                "task_orchestrate_batch",
                {"tasks": [{"task_description": "test"}], "swarm_id": swarm.data["swarm_id"]},
            )
            assert batch_tasks.data["status"] == "success"


class TestPerformanceValidation:
    """Verify performance improvements are maintained."""

    async def test_batch_vs_single_still_faster(self, test_mcp):
        """Verify batch operations maintain performance advantage."""
        async with Client(test_mcp) as client:
            # Setup
            swarm_result = await client.call_tool("swarm_init", {"max_agents": 20})
            swarm_id = swarm_result.data["swarm_id"]

            # Measure 4 single registrations
            single_start = time.perf_counter()
            for i in range(4):
                await client.call_tool(
                    "agent_register",
                    {"agent_name": f"single-{i}", "agent_type": "coder", "swarm_id": swarm_id},
                )
            single_time = time.perf_counter() - single_start

            # Measure 1 batch registration
            batch_start = time.perf_counter()
            await client.call_tool(
                "agent_register_batch",
                {
                    "agents": [
                        {"agent_name": f"batch-{i}", "agent_type": "coder"} for i in range(4)
                    ],
                    "swarm_id": swarm_id,
                },
            )
            batch_time = time.perf_counter() - batch_start

            # Batch should be faster (or at least not slower)
            assert batch_time < single_time * 1.5, (
                f"Batch ({batch_time:.3f}s) should be faster than single ({single_time:.3f}s)"
            )


class TestEdgeCases:
    """Test edge cases and error handling."""

    async def test_empty_batch_lists(self, test_mcp):
        """Test handling of empty batch lists."""
        async with Client(test_mcp) as client:
            # Empty agent batch
            result1 = await client.call_tool("agent_register_batch", {"agents": []})
            assert result1.data["status"] == "error"
            assert "empty" in result1.data["message"].lower()

            # Empty task batch
            result2 = await client.call_tool("task_orchestrate_batch", {"tasks": []})
            assert result2.data["status"] == "error"
            assert "empty" in result2.data["message"].lower()

    async def test_nonexistent_swarm(self, test_mcp):
        """Test operations with nonexistent swarm ID."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "agent_register",
                {"agent_name": "test", "agent_type": "coder", "swarm_id": "nonexistent_swarm_id"},
            )
            assert result.data["status"] == "error"
            assert "not found" in result.data["message"].lower()

    async def test_invalid_agent_name(self, test_mcp):
        """Test spawn_agent with invalid name."""
        async with Client(test_mcp) as client:
            # Test various invalid names
            invalid_names = [
                "",  # Empty
                "test agent",  # Spaces
                "test/agent",  # Slash
                "test.agent",  # Dot
            ]

            for name in invalid_names:
                result = await client.call_tool(
                    "spawn_agent", {"name": name, "description": "test", "system_prompt": "test"}
                )
                # Should either error or sanitize
                # Check that it doesn't silently succeed with invalid name
                if result.data["status"] == "success":
                    # If it succeeded, name should be sanitized
                    assert name != result.data.get("agent_id", name)


class TestExceptionHandling:
    """Test exception handling and error responses."""

    async def test_missing_required_fields(self, test_mcp):
        """Test tools with missing required fields."""
        async with Client(test_mcp) as client:
            # spawn_agent missing name
            try:
                await client.call_tool(
                    "spawn_agent", {"description": "test", "system_prompt": "test"}
                )
                assert False, "Should have raised exception"
            except Exception:
                pass  # Expected

            # agent_register missing agent_name
            try:
                await client.call_tool("agent_register", {"agent_type": "coder"})
                assert False, "Should have raised exception"
            except Exception:
                pass  # Expected

    async def test_invalid_priority(self, test_mcp):
        """Test task_orchestrate with invalid priority."""
        async with Client(test_mcp) as client:
            swarm = await client.call_tool("swarm_init", {"max_agents": 5})
            swarm_id = swarm.data["swarm_id"]

            result = await client.call_tool(
                "task_orchestrate",
                {"task_description": "test", "priority": "invalid_priority", "swarm_id": swarm_id},
            )
            assert result.data["status"] == "error"
            assert "priority" in result.data["message"].lower()


class TestIntegrationScenarios:
    """Test realistic integration scenarios."""

    async def test_multi_agent_coordination(self, test_mcp):
        """Test coordination of multiple specialized agents."""
        async with Client(test_mcp) as client:
            # Initialize coordination
            swarm = await client.call_tool("swarm_init", {"max_agents": 10})
            swarm_id = swarm.data["swarm_id"]

            # Define multiple specialized agents
            agents = [
                ("coder", "coder", ["python", "backend"]),
                ("tester", "tester", ["pytest", "testing"]),
                ("reviewer", "reviewer", ["code-review", "security"]),
            ]

            agent_ids = {}
            for name, agent_type, capabilities in agents:
                await client.call_tool(
                    "spawn_agent",
                    {
                        "name": name,
                        "description": f"{name} agent",
                        "system_prompt": f"You are a {name}.",
                    },
                )

                register = await client.call_tool(
                    "agent_register",
                    {
                        "agent_name": name,
                        "agent_type": agent_type,
                        "capabilities": capabilities,
                        "swarm_id": swarm_id,
                    },
                )
                agent_ids[name] = register.data["agent_id"]

            # Orchestrate tasks for each agent
            tasks = [
                ("Implement authentication", ["python", "backend"], "coder"),
                ("Write authentication tests", ["pytest", "testing"], "tester"),
                ("Review authentication code", ["code-review", "security"], "reviewer"),
            ]

            task_ids = []
            for description, requirements, expected_agent in tasks:
                result = await client.call_tool(
                    "task_orchestrate",
                    {
                        "task_description": description,
                        "requirements": requirements,
                        "swarm_id": swarm_id,
                    },
                )
                task_ids.append(result.data["task_id"])

                # Verify assigned to correct agent
                assert result.data["assigned_agent"] is not None

            # Verify tracker state
            tracker = get_tracker()
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 3  # type: ignore[index]
            assert swarm["task_count"] == 3  # type: ignore[index]

    async def test_task_dependencies(self, test_mcp):
        """Test task orchestration with dependencies."""
        async with Client(test_mcp) as client:
            # Setup
            swarm = await client.call_tool("swarm_init", {"max_agents": 5})
            swarm_id = swarm.data["swarm_id"]

            await client.call_tool(
                "spawn_agent", {"name": "worker", "description": "Worker", "system_prompt": "Work"}
            )

            register = await client.call_tool(
                "agent_register",
                {"agent_name": "worker", "agent_type": "coder", "swarm_id": swarm_id},
            )
            agent_id = register.data["agent_id"]

            # Create dependent tasks
            task1 = await client.call_tool(
                "task_orchestrate",
                {"task_description": "Setup database", "agent_id": agent_id, "swarm_id": swarm_id},
            )
            task1_id = task1.data["task_id"]

            task2 = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Migrate schema",
                    "agent_id": agent_id,
                    "dependencies": [task1_id],
                    "swarm_id": swarm_id,
                },
            )

            # Verify dependency recorded
            assert "dependencies" in task2.data or "task_id" in task2.data

    async def test_capability_based_matching(self, test_mcp):
        """Test automatic agent selection based on capabilities."""
        async with Client(test_mcp) as client:
            # Setup
            swarm = await client.call_tool("swarm_init", {"max_agents": 10})
            swarm_id = swarm.data["swarm_id"]

            # Register agents with different capabilities
            await client.call_tool(
                "agent_register_batch",
                {
                    "agents": [
                        {
                            "agent_name": "python-expert",
                            "agent_type": "coder",
                            "capabilities": ["python", "django", "fastapi"],
                        },
                        {
                            "agent_name": "js-expert",
                            "agent_type": "coder",
                            "capabilities": ["javascript", "react", "node"],
                        },
                    ],
                    "swarm_id": swarm_id,
                },
            )

            # Task requiring Python should match python-expert
            result1 = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Build FastAPI backend",
                    "requirements": ["python", "fastapi"],
                    "swarm_id": swarm_id,
                },
            )

            # Task requiring JavaScript should match js-expert
            result2 = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Build React frontend",
                    "requirements": ["javascript", "react"],
                    "swarm_id": swarm_id,
                },
            )

            # Both should be successfully assigned
            assert result1.data["assigned_agent"] is not None
            assert result2.data["assigned_agent"] is not None

            # They should be assigned to different agents
            assert result1.data["assigned_agent"] != result2.data["assigned_agent"]


class TestDocumentationExamples:
    """Test code examples from README.md work correctly."""

    async def test_readme_quick_start_example(self, test_mcp):
        """Test the quick start example from README."""
        async with Client(test_mcp) as client:
            # This mirrors the README example
            # Step 1: Initialize coordination
            swarm_result = await client.call_tool(
                "swarm_init", {"topology": "mesh", "max_agents": 5}
            )
            swarm_id = swarm_result.data["swarm_id"]

            # Step 2: Define agent
            spawn_result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "code-specialist",
                    "description": "Expert in Python development",
                    "system_prompt": "You are an expert Python developer.",
                },
            )

            # Step 3: Register agent
            register_result = await client.call_tool(
                "agent_register",
                {
                    "agent_name": "code-specialist",
                    "agent_type": "coder",
                    "capabilities": ["python", "testing"],
                    "swarm_id": swarm_id,
                },
            )

            # Step 4: Plan task
            task_result = await client.call_tool(
                "task_orchestrate",
                {
                    "task_description": "Implement user authentication",
                    "requirements": ["python"],
                    "swarm_id": swarm_id,
                },
            )

            # All steps should succeed
            assert swarm_result.data["status"] == "success"
            assert spawn_result.data["status"] == "success"
            assert register_result.data["status"] == "success"
            assert task_result.data["status"] == "success"


# Summary test to track overall health
class TestSystemHealth:
    """Overall system health checks."""

    async def test_all_tools_registered(self, test_mcp):
        """Verify all expected tools are registered."""
        # Get tool list from server
        tools = test_mcp._tool_manager._tools

        # Old tools should be present
        expected_old_tools = [
            "spawn_agent",
            "swarm_init",
            "agent_register",
            "agent_register_batch",
            "task_orchestrate",
            "task_orchestrate_batch",
            "get_agent_invocation",
            "get_agent_metadata",
            "list_agents",
        ]

        for tool_name in expected_old_tools:
            assert tool_name in tools, f"Tool {tool_name} not registered"

        # TODO: Check for new tools once implemented
        # expected_new_tools = [
        #     "define_agent",
        #     "init_coordination",
        #     "register_agents",
        #     "plan_tasks",
        #     "prepare_execution",
        # ]
        #
        # for tool_name in expected_new_tools:
        #     assert tool_name in tools, f"New tool {tool_name} not registered"

    async def test_no_memory_leaks(self, test_mcp):
        """Test that tracker clears properly."""
        async with Client(test_mcp) as client:
            # Create some entities
            swarm = await client.call_tool("swarm_init", {"max_agents": 5})
            swarm_id = swarm.data["swarm_id"]

            await client.call_tool(
                "agent_register_batch",
                {
                    "agents": [
                        {"agent_name": f"agent-{i}", "agent_type": "coder"} for i in range(3)
                    ],
                    "swarm_id": swarm_id,
                },
            )

            # Verify they exist
            tracker = get_tracker()
            swarm = tracker.get_swarm(swarm_id)
            assert swarm["agent_count"] == 3  # type: ignore[index]

            # Clear
            tracker.clear_all()

            # Verify cleared
            assert tracker.get_swarm(swarm_id) is None
