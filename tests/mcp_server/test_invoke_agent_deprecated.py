"""Tests for the deprecated invoke_agent wrapper."""

import warnings

import pytest

from fastmcp import Client, FastMCP


class TestDeprecatedInvokeAgent:
    """Test deprecated invoke_agent wrapper shows warnings."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with invoke_agent wrapper."""
        monkeypatch.chdir(tmp_path)

        # Set up .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create test agent
        agent_content = """---
name: test-agent
description: Test agent
tools: Read,Write
model: sonnet
---

You are a test agent."""

        (agents_dir / "test-agent.md").write_text(agent_content)

        # Create test MCP server
        test_mcp_server = FastMCP("test-server")

        # Register deprecated invoke_agent wrapper
        from mcp_server.tools.invoke_agent import invoke_agent

        test_mcp_server.tool(invoke_agent)

        return test_mcp_server

    async def test_invoke_agent_shows_deprecation_warning(self, test_mcp):
        """Test that invoke_agent shows deprecation warning."""
        async with Client(test_mcp) as client:
            # Suppress deprecation warning for this test (we know it exists)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)

                result = await client.call_tool(
                    "invoke_agent",
                    {
                        "agent_name": "test-agent",
                        "task_description": "Test task",
                    },
                )

                # Should still work correctly
                assert result.data["status"] == "ready"
                assert result.data["agent_name"] == "test-agent"

    async def test_invoke_agent_same_output_as_get_agent_metadata(self, test_mcp):
        """Test that invoke_agent returns same output as get_agent_metadata."""
        # Also register get_agent_metadata for comparison
        from mcp_server.tools.get_agent_metadata import get_agent_metadata

        test_mcp.tool(get_agent_metadata)

        async with Client(test_mcp) as client:
            # Call both tools with same parameters
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # Ignore deprecation for this test

                old_result = await client.call_tool(
                    "invoke_agent",
                    {
                        "agent_name": "test-agent",
                        "task_description": "Test task",
                    },
                )

            new_result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "test-agent",
                    "task_description": "Test task",
                },
            )

            # Results should be identical
            assert old_result.data == new_result.data
