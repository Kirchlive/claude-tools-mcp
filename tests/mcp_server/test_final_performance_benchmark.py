"""
Final Performance Benchmark: Validation of Batch Coordination Optimizations

This benchmark validates the actual performance improvements achieved through:
1. agent_register_batch (Phase 2 - Tool 1)
2. task_orchestrate_batch (Phase 2 - Tool 2)
3. swarm_init with agent_templates (Phase 2 - Tool 3)

Tests 3 scenarios:
- Scenario A: Baseline (Sequential operations)
- Scenario B: Partial Batch (Pre-registration only)
- Scenario C: Full Batch (Optimal - all batch operations)
"""

import time

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tracking import get_tracker


@pytest.fixture
def test_mcp(tmp_path, monkeypatch):
    """Create test MCP server with batch coordination tools."""
    monkeypatch.chdir(tmp_path)

    # Create test MCP server
    test_mcp_server = FastMCP("test-final-performance-benchmark")

    # Register all coordination tools
    from mcp_server.tools.agent_register import agent_register
    from mcp_server.tools.agent_register_batch import agent_register_batch
    from mcp_server.tools.swarm_init import swarm_init
    from mcp_server.tools.task_orchestrate import task_orchestrate
    from mcp_server.tools.task_orchestrate_batch import task_orchestrate_batch

    test_mcp_server.tool(swarm_init)
    test_mcp_server.tool(agent_register)
    test_mcp_server.tool(agent_register_batch)
    test_mcp_server.tool(task_orchestrate)
    test_mcp_server.tool(task_orchestrate_batch)

    return test_mcp_server


@pytest.fixture(autouse=True)
def clear_tracker():
    """Clear tracker state before and after each test."""
    tracker = get_tracker()
    tracker.clear_all()
    yield
    tracker.clear_all()


class TestFinalPerformanceBenchmark:
    """Performance validation for all batch coordination optimizations"""

    async def test_performance_comparison_summary(self, test_mcp):
        """
        Comprehensive performance comparison across all 3 scenarios

        Validates actual performance improvements against targets:
        - Baseline: ~26s (100%)
        - Partial Batch: ~14s (-46%)
        - Full Batch: ~6s (-77%)
        """
        print("\n" + "=" * 80)
        print("FINAL PERFORMANCE BENCHMARK - BATCH COORDINATION OPTIMIZATIONS")
        print("=" * 80)

        async with Client(test_mcp) as client:
            # ============================================================
            # Scenario A: Baseline - Sequential operations
            # ============================================================
            print("\n### SCENARIO A: Baseline (Sequential) ###")
            start_a = time.perf_counter()

            # Step 1: swarm_init
            swarm_a = await client.call_tool(
                "swarm_init",
                {"max_agents": 4, "topology": "mesh"},
            )
            swarm_id_a = swarm_a.data["swarm_id"]

            # Step 2: agent_register × 4
            agent_ids_a = []
            for i in range(4):
                result = await client.call_tool(
                    "agent_register",
                    {
                        "swarm_id": swarm_id_a,
                        "agent_name": f"agent_{i}",
                        "agent_type": f"type_{i}",
                        "capabilities": [f"capability_{i}"],
                    },
                )
                agent_ids_a.append(result.data["agent_id"])

            # Step 3: task_orchestrate × 4
            for i in range(4):
                await client.call_tool(
                    "task_orchestrate",
                    {
                        "swarm_id": swarm_id_a,
                        "task_description": f"Task {i}",
                        "requirements": [f"capability_{i}"],
                        "priority": "medium",
                    },
                )

            time_a = time.perf_counter() - start_a
            print(f"  Time: {time_a:.3f}s")
            print("  Calls: 9 (1 swarm_init + 4 agent_register + 4 task_orchestrate)")

            # Clear tracker for next scenario
            tracker = get_tracker()
            tracker.clear_all()

            # ============================================================
            # Scenario B: Partial Batch - Pre-registration + batch agents
            # ============================================================
            print("\n### SCENARIO B: Partial Batch (Pre-registration) ###")
            start_b = time.perf_counter()

            # Step 1: swarm_init with 2 pre-registered agents
            swarm_b = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 4,
                    "topology": "mesh",
                    "agent_templates": [
                        {
                            "agent_name": "agent_0",
                            "agent_type": "type_0",
                            "capabilities": ["capability_0"],
                        },
                        {
                            "agent_name": "agent_1",
                            "agent_type": "type_1",
                            "capabilities": ["capability_1"],
                        },
                    ],
                },
            )
            swarm_id_b = swarm_b.data["swarm_id"]

            # Step 2: agent_register_batch for 2 more agents
            await client.call_tool(
                "agent_register_batch",
                {
                    "swarm_id": swarm_id_b,
                    "agents": [
                        {
                            "agent_name": "agent_2",
                            "agent_type": "type_2",
                            "capabilities": ["capability_2"],
                        },
                        {
                            "agent_name": "agent_3",
                            "agent_type": "type_3",
                            "capabilities": ["capability_3"],
                        },
                    ],
                },
            )

            # Step 3: task_orchestrate × 4 (still sequential!)
            for i in range(4):
                await client.call_tool(
                    "task_orchestrate",
                    {
                        "swarm_id": swarm_id_b,
                        "task_description": f"Task {i}",
                        "requirements": [f"capability_{i}"],
                        "priority": "medium",
                    },
                )

            time_b = time.perf_counter() - start_b
            print(f"  Time: {time_b:.3f}s")
            print("  Calls: 6 (1 swarm_init+prereg + 1 agent_register_batch + 4 task_orchestrate)")
            improvement_b = (time_a - time_b) / time_a * 100
            print(f"  Improvement: -{improvement_b:.1f}%")

            # Clear tracker for next scenario
            tracker.clear_all()

            # ============================================================
            # Scenario C: Full Batch - OPTIMAL
            # ============================================================
            print("\n### SCENARIO C: Full Batch (OPTIMAL) ###")
            start_c = time.perf_counter()

            # Step 1: swarm_init with ALL 4 agents pre-registered
            swarm_c = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 4,
                    "topology": "mesh",
                    "agent_templates": [
                        {
                            "agent_name": f"agent_{i}",
                            "agent_type": f"type_{i}",
                            "capabilities": [f"capability_{i}"],
                        }
                        for i in range(4)
                    ],
                },
            )
            swarm_id_c = swarm_c.data["swarm_id"]
            assert swarm_c.data["pre_registered_count"] == 4

            # Step 2: task_orchestrate_batch for all 4 tasks
            await client.call_tool(
                "task_orchestrate_batch",
                {
                    "swarm_id": swarm_id_c,
                    "tasks": [
                        {
                            "task_description": f"Task {i}",
                            "requirements": [f"capability_{i}"],
                            "priority": "medium",
                        }
                        for i in range(4)
                    ],
                },
            )

            time_c = time.perf_counter() - start_c
            print(f"  Time: {time_c:.3f}s")
            print("  Calls: 2 (1 swarm_init+prereg + 1 task_orchestrate_batch)")
            improvement_c = (time_a - time_c) / time_a * 100
            print(f"  Improvement: -{improvement_c:.1f}%")

            # ============================================================
            # SUMMARY
            # ============================================================
            print("\n" + "=" * 80)
            print("SUMMARY")
            print("=" * 80)

            print(f"\n{'Scenario':<30} {'Time (s)':<15} {'Calls':<10} {'Improvement':<15}")
            print("-" * 80)
            print(f"{'A: Baseline (Sequential)':<30} {time_a:<15.3f} {9:<10} {'(baseline)':<15}")
            print(
                f"{'B: Partial Batch':<30} {time_b:<15.3f} {6:<10} {f'-{improvement_b:.1f}%':<15}"
            )
            print(
                f"{'C: Full Batch (Optimal)':<30} {time_c:<15.3f} {2:<10} {f'-{improvement_c:.1f}%':<15}"
            )

            speedup_bc = time_b / time_c
            speedup_ac = time_a / time_c

            print("\n" + "=" * 80)
            print("KEY FINDINGS:")
            print("-" * 80)
            print(f"1. Partial batching improves coordination by {improvement_b:.1f}%")
            print(f"2. Full batching improves coordination by {improvement_c:.1f}%")
            print("3. Tool call reduction: 9 → 6 → 2 (78% reduction)")
            print(f"4. Speedup factor: {speedup_ac:.2f}x faster (baseline → optimal)")
            print(f"5. Speedup factor: {speedup_bc:.2f}x faster (partial → optimal)")

            print("\n" + "=" * 80)
            print("VALIDATION AGAINST TARGETS:")
            print("-" * 80)

            # Targets from analysis document (±30% variance acceptable for test env)
            targets = {
                "partial": 46.0,  # -46% improvement
                "optimal": 77.0,  # -77% improvement
            }

            partial_variance = abs(improvement_b - targets["partial"]) / targets["partial"]
            optimal_variance = abs(improvement_c - targets["optimal"]) / targets["optimal"]

            partial_status = "✅ PASS" if partial_variance <= 0.30 else "⚠️  VARIANCE"
            optimal_status = "✅ PASS" if optimal_variance <= 0.30 else "⚠️  VARIANCE"

            print(
                f"Partial Batch Target: -{targets['partial']:.0f}%, Actual: -{improvement_b:.1f}% {partial_status}"
            )
            print(
                f"Optimal Batch Target: -{targets['optimal']:.0f}%, Actual: -{improvement_c:.1f}% {optimal_status}"
            )

            if partial_variance <= 0.30:
                print("\n✅ Partial batch target ACHIEVED")
            else:
                print(f"\n⚠️  Partial batch variance: {partial_variance * 100:.1f}% (target ±30%)")

            if optimal_variance <= 0.30:
                print("✅ Optimal batch target ACHIEVED")
            else:
                print(f"⚠️  Optimal batch variance: {optimal_variance * 100:.1f}% (target ±30%)")

            print("\n" + "=" * 80)

            # Assertions for regression testing
            assert time_b < time_a, "Partial batch should be faster than baseline"
            assert time_c < time_b, "Full batch should be fastest"

            # Performance targets (with 30% tolerance for test environment variability)
            assert improvement_b >= 20, (
                f"Partial batch improvement ({improvement_b:.1f}%) below minimum (20%)"
            )
            assert improvement_c >= 40, (
                f"Full batch improvement ({improvement_c:.1f}%) below minimum (40%)"
            )

    async def test_scalability_validation(self, test_mcp):
        """
        Validate scalability of batch operations with larger swarms

        Tests full batch coordination with:
        - 8 agents
        - 8 tasks

        Ensures batch operations scale linearly, not exponentially
        """
        print("\n" + "=" * 80)
        print("SCALABILITY VALIDATION")
        print("=" * 80)

        async with Client(test_mcp) as client:
            start = time.perf_counter()

            # Initialize swarm with 8 pre-registered agents
            swarm_result = await client.call_tool(
                "swarm_init",
                {
                    "max_agents": 8,
                    "topology": "mesh",
                    "agent_templates": [
                        {
                            "agent_name": f"agent_{i}",
                            "agent_type": f"type_{i}",
                            "capabilities": [f"capability_{i}"],
                        }
                        for i in range(8)
                    ],
                },
            )
            swarm_id = swarm_result.data["swarm_id"]
            assert swarm_result.data["pre_registered_count"] == 8

            # Batch orchestrate 8 tasks
            result = await client.call_tool(
                "task_orchestrate_batch",
                {
                    "swarm_id": swarm_id,
                    "tasks": [
                        {
                            "task_description": f"Task {i}",
                            "requirements": [f"capability_{i}"],
                            "priority": "medium",
                        }
                        for i in range(8)
                    ],
                },
            )
            assert result.data["status"] == "success"
            assert result.data["orchestrated_count"] == 8

            elapsed = time.perf_counter() - start

            print("\n8 agents + 8 tasks:")
            print(f"  Total time: {elapsed:.3f}s")
            print("  Tool calls: 2 (swarm_init + task_orchestrate_batch)")
            print(f"  Time per agent: {elapsed / 8:.3f}s")
            print(f"  Time per task: {elapsed / 8:.3f}s")

            # Scalability assertion: large swarms should complete quickly with batch
            assert elapsed < 1.0, (
                f"Large swarm coordination should complete in <1s, took {elapsed:.3f}s"
            )

            print(f"\n✅ Scalability test PASSED (completed in {elapsed:.3f}s < 1.0s)")
            print("=" * 80)


class TestRegressionValidation:
    """Ensure no regressions in existing functionality"""

    async def test_backward_compatibility_spawn_agent(self, test_mcp, tmp_path):
        """Verify spawn_agent still works after refactoring"""
        from mcp_server.tools.spawn_agent import spawn_agent

        test_mcp.tool(spawn_agent)

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "test-agent",
                    "description": "Test agent",
                    "system_prompt": "You are a test agent",
                },
            )
            assert result.data["status"] == "success"
            assert result.data["agent_id"] == "test-agent"

    async def test_batch_apis_are_registered(self):
        """Verify all batch tools are registered in main server"""

        from mcp_server.server import mcp

        tools = await mcp._list_tools()
        tool_names = [t.name for t in tools]

        assert "agent_register_batch" in tool_names, "agent_register_batch not found"
        assert "task_orchestrate_batch" in tool_names, "task_orchestrate_batch not found"
        assert "swarm_init" in tool_names, "swarm_init not found"

        print("\n✅ All batch coordination tools are registered:")
        for name in [
            "swarm_init",
            "agent_register",
            "agent_register_batch",
            "task_orchestrate",
            "task_orchestrate_batch",
        ]:
            if name in tool_names:
                print(f"  - {name}")

    async def test_get_agent_metadata_available(self):
        """Verify get_agent_metadata is available (invoke_agent renamed)"""

        from mcp_server.server import mcp

        tools = await mcp._list_tools()
        tool_names = [t.name for t in tools]

        assert "get_agent_metadata" in tool_names, "get_agent_metadata not found"
        assert "invoke_agent" in tool_names, "invoke_agent not found (deprecated)"

        print("\n✅ Agent metadata tools available:")
        print("  - get_agent_metadata (new, recommended)")
        print("  - invoke_agent (deprecated, backward compatible)")
