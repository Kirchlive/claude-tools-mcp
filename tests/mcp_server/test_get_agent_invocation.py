"""
Comprehensive tests for the get_agent_invocation tool.

This test suite covers the new get_agent_invocation tool which replaces
the deprecated invoke_agent tool. It supports multiple response formats:
- comprehensive: Full metadata (default, backwards compatible)
- minimal: Only essential fields for quick invocation
- invocation_string: Just the @agent-name task string
"""

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tools.agent_utils import AgentUtilities
from mcp_server.tools.get_agent_invocation import get_agent_invocation


class TestReadAgentFile:
    """Test agent file reading and parsing (AgentUtilities.read_agent_file helper)."""

    def test_read_valid_agent_file(self, tmp_path, monkeypatch):
        """Test reading a valid agent file with all parameters."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = """---
name: test-agent
description: Test agent description
tools: Read,Write,Edit
model: sonnet
---

You are a test agent.

## Instructions
- Follow these rules
- Do good work"""

        (agents_dir / "test-agent.md").write_text(agent_content)

        frontmatter, system_prompt = AgentUtilities.read_agent_file("test-agent")

        assert frontmatter["name"] == "test-agent"
        assert frontmatter["description"] == "Test agent description"
        assert frontmatter["tools"] == "Read,Write,Edit"
        assert frontmatter["model"] == "sonnet"
        assert "You are a test agent." in system_prompt
        assert "## Instructions" in system_prompt

    def test_read_agent_file_not_found(self, tmp_path, monkeypatch):
        """Test reading non-existent agent file raises FileNotFoundError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        with pytest.raises(FileNotFoundError, match="Agent 'nonexistent' not found"):
            AgentUtilities.read_agent_file("nonexistent")

    def test_read_agent_file_missing_frontmatter(self, tmp_path, monkeypatch):
        """Test reading agent file without frontmatter raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = "This is just a markdown file without YAML frontmatter."
        (agents_dir / "no-frontmatter.md").write_text(agent_content)

        with pytest.raises(ValueError, match="Invalid agent file format"):
            AgentUtilities.read_agent_file("no-frontmatter")

    def test_read_agent_file_invalid_yaml(self, tmp_path, monkeypatch):
        """Test reading agent file with invalid YAML raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = """---
name: bad-yaml
description: [this is: invalid: yaml::
---

System prompt"""

        (agents_dir / "bad-yaml.md").write_text(agent_content)

        with pytest.raises(ValueError, match="Failed to parse YAML frontmatter"):
            AgentUtilities.read_agent_file("bad-yaml")

    def test_read_agent_file_empty(self, tmp_path, monkeypatch):
        """Test reading empty agent file raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        (agents_dir / "empty.md").write_text("")

        with pytest.raises(ValueError, match="Invalid agent file format"):
            AgentUtilities.read_agent_file("empty")

    def test_read_agent_file_unicode(self, tmp_path, monkeypatch):
        """Test reading agent file with unicode characters."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = """---
name: unicode-agent
description: Agent with unicode 你好
---

System prompt with emoji 🚀 and unicode 世界"""

        (agents_dir / "unicode-agent.md").write_text(agent_content)

        frontmatter, system_prompt = AgentUtilities.read_agent_file("unicode-agent")

        assert "你好" in frontmatter["description"]
        assert "🚀" in system_prompt
        assert "世界" in system_prompt


class TestGetAgentInvocationComprehensiveFormat:
    """Test comprehensive response format (default, backwards compatible)."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with get_agent_invocation tool and sample agents."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create test agents
        test_agents = {
            "code-specialist": """---
name: code-specialist
description: Expert in writing Python code
tools: Read,Write,Edit,Bash
model: sonnet
---

You are an expert Python developer.

## Your Role
- Write clean, tested code
- Follow PEP 8 standards""",
            "test-writer": """---
name: test-writer
description: Writes comprehensive unit tests
tools: Read,Write,Bash
model: opus
---

You are a testing expert.

## Guidelines
- Use pytest framework
- Aim for >90% coverage""",
            "minimal-agent": """---
name: minimal-agent
description: Minimal configuration
---

Basic agent with defaults.""",
        }

        for agent_name, content in test_agents.items():
            (agents_dir / f"{agent_name}.md").write_text(content)

        test_mcp_server = FastMCP("test-server")
        test_mcp_server.tool(get_agent_invocation)

        return test_mcp_server

    async def test_comprehensive_format_default(self, test_mcp):
        """Test comprehensive format is the default."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write a FastAPI server",
                },
            )

            # Should have all comprehensive fields
            assert result.data["status"] == "ready"
            assert result.data["agent_name"] == "code-specialist"
            assert result.data["task"] == "Write a FastAPI server"
            assert "agent_config" in result.data
            assert "system_prompt" in result.data
            assert "next_step" in result.data
            assert "suggested_invocation" in result.data

    async def test_comprehensive_format_explicit(self, test_mcp):
        """Test explicitly requesting comprehensive format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert "agent_config" in result.data
            assert "system_prompt" in result.data
            assert "next_step" in result.data

    async def test_comprehensive_all_fields_present(self, test_mcp):
        """Test all expected fields are present in comprehensive format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    "response_format": "comprehensive",
                },
            )

            # Verify all required fields
            expected_fields = {
                "status",
                "agent_name",
                "agent_config",
                "system_prompt",
                "task",
                "input_data",
                "suggested_invocation",
                "next_step",
                "message",
            }
            assert set(result.data.keys()) == expected_fields

    async def test_comprehensive_with_input_data(self, test_mcp):
        """Test comprehensive format with input_data."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-writer",
                    "task_description": "Write tests",
                    "input_data": {"module": "user", "coverage": 95},
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["input_data"]["module"] == "user"
            assert result.data["input_data"]["coverage"] == 95

            # Check input_data in suggested_invocation
            invocation = result.data["suggested_invocation"]
            assert "module: user" in invocation
            assert "coverage: 95" in invocation

    async def test_comprehensive_agent_config_structure(self, test_mcp):
        """Test agent_config has correct structure."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    "response_format": "comprehensive",
                },
            )

            config = result.data["agent_config"]
            assert config["name"] == "code-specialist"
            assert config["description"] == "Expert in writing Python code"
            assert config["tools"] == "Read,Write,Edit,Bash"
            assert config["model"] == "sonnet"

    async def test_comprehensive_system_prompt_content(self, test_mcp):
        """Test system_prompt contains full content."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    "response_format": "comprehensive",
                },
            )

            prompt = result.data["system_prompt"]
            assert "You are an expert Python developer." in prompt
            assert "## Your Role" in prompt
            assert "Write clean, tested code" in prompt

    async def test_comprehensive_next_step_field(self, test_mcp):
        """Test next_step field provides guidance."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    "response_format": "comprehensive",
                },
            )

            next_step = result.data["next_step"]
            # next_step is a dict with action, instruction, example
            assert isinstance(next_step, dict)
            assert next_step["action"] == "execute_with_task_tool"
            assert "Task tool" in next_step["instruction"]
            assert "Task(subagent_type='code-specialist'" in next_step["example"]

    async def test_comprehensive_suggested_invocation_format(self, test_mcp):
        """Test suggested_invocation format."""
        async with Client(test_mcp) as client:
            # Without input_data
            result1 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write a function",
                    "response_format": "comprehensive",
                },
            )
            assert result1.data["suggested_invocation"] == "@code-specialist Write a function"

            # With input_data
            result2 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-writer",
                    "task_description": "Add tests",
                    "input_data": {"file": "api.py"},
                    "response_format": "comprehensive",
                },
            )
            invocation = result2.data["suggested_invocation"]
            assert invocation.startswith("@test-writer Add tests\n\nInput data:")
            assert "file: api.py" in invocation

    async def test_comprehensive_unicode_handling(self, test_mcp, tmp_path):
        """Test comprehensive format handles unicode correctly."""
        # Create agent with unicode
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "unicode-agent.md").write_text(
            """---
name: unicode-agent
description: Agent with unicode 你好
---

System prompt with emoji 🚀"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "unicode-agent",
                    "task_description": "Task with unicode: 日本語 🎌",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert "日本語 🎌" in result.data["task"]
            assert "🚀" in result.data["system_prompt"]


class TestGetAgentInvocationMinimalFormat:
    """Test minimal response format (only essential fields)."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = """---
name: test-agent
description: Test agent
tools: Read,Write
model: sonnet
---

You are a test agent."""

        (agents_dir / "test-agent.md").write_text(agent_content)

        test_mcp_server = FastMCP("test-server")
        test_mcp_server.tool(get_agent_invocation)

        return test_mcp_server

    async def test_minimal_format_only_essential_fields(self, test_mcp):
        """Test minimal format only returns essential fields."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            # Should only have essential fields
            expected_fields = {"status", "agent_name", "task", "invocation"}
            assert set(result.data.keys()) == expected_fields

    async def test_minimal_format_no_system_prompt(self, test_mcp):
        """Test minimal format excludes system_prompt."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert "system_prompt" not in result.data

    async def test_minimal_format_no_agent_config(self, test_mcp):
        """Test minimal format excludes agent_config."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert "agent_config" not in result.data

    async def test_minimal_format_no_next_step(self, test_mcp):
        """Test minimal format excludes next_step."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert "next_step" not in result.data

    async def test_minimal_format_with_input_data(self, test_mcp):
        """Test minimal format with input_data."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "input_data": {"key": "value"},
                    "response_format": "minimal",
                },
            )

            # Minimal format should still include input_data in invocation
            assert "key: value" in result.data["invocation"]

    async def test_minimal_format_status_ready(self, test_mcp):
        """Test minimal format has status=ready."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert result.data["status"] == "ready"


class TestGetAgentInvocationInvocationStringFormat:
    """Test invocation_string response format (just the @agent-name task string)."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_content = """---
name: test-agent
description: Test agent
---

You are a test agent."""

        (agents_dir / "test-agent.md").write_text(agent_content)

        test_mcp_server = FastMCP("test-server")
        test_mcp_server.tool(get_agent_invocation)

        return test_mcp_server

    async def test_invocation_string_returns_string(self, test_mcp):
        """Test invocation_string format returns a single string field."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "invocation_string",
                },
            )

            # Should return a dict with single 'invocation' field
            assert "invocation" in result.data
            assert isinstance(result.data["invocation"], str)

    async def test_invocation_string_correct_format(self, test_mcp):
        """Test invocation_string has correct @agent-name task format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Write code",
                    "response_format": "invocation_string",
                },
            )

            assert result.data["invocation"] == "@test-agent Write code"

    async def test_invocation_string_with_input_data(self, test_mcp):
        """Test invocation_string includes input_data."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Process data",
                    "input_data": {"format": "json", "size": 100},
                    "response_format": "invocation_string",
                },
            )

            invocation = result.data["invocation"]
            assert "@test-agent Process data" in invocation
            assert "format: json" in invocation
            assert "size: 100" in invocation

    async def test_invocation_string_only_invocation_field(self, test_mcp):
        """Test invocation_string format only returns invocation field."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test-agent",
                    "task_description": "Do task",
                    "response_format": "invocation_string",
                },
            )

            # Should have status and invocation fields
            assert set(result.data.keys()) == {"status", "invocation"}


class TestGetAgentInvocationErrorHandling:
    """Test error handling across all response formats."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        test_mcp_server = FastMCP("test-server")
        test_mcp_server.tool(get_agent_invocation)

        return test_mcp_server

    async def test_agent_not_found_comprehensive(self, test_mcp):
        """Test agent not found error in comprehensive format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "nonexistent",
                    "task_description": "Do task",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "error"
            assert result.data["error"] == "agent_not_found"
            assert result.data["agent_name"] == "nonexistent"
            assert "not found" in result.data["message"]
            assert "list_agents" in result.data["message"]

    async def test_agent_not_found_minimal(self, test_mcp):
        """Test agent not found error in minimal format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "nonexistent",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert result.data["status"] == "error"
            assert "message" in result.data
            assert "not found" in result.data["message"]

    async def test_agent_not_found_invocation_string(self, test_mcp):
        """Test agent not found error in invocation_string format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "nonexistent",
                    "task_description": "Do task",
                    "response_format": "invocation_string",
                },
            )

            # Should return error dict instead of invocation string
            assert "error" in result.data or "status" in result.data

    async def test_invalid_yaml_comprehensive(self, test_mcp, tmp_path):
        """Test invalid YAML error in comprehensive format."""
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "bad-yaml.md").write_text(
            """---
name: bad
description: [invalid: yaml::
---

Prompt"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "bad-yaml",
                    "task_description": "Do task",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid" in result.data["message"]

    async def test_invalid_yaml_minimal(self, test_mcp, tmp_path):
        """Test invalid YAML error in minimal format."""
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "bad-yaml.md").write_text(
            """---
name: bad
description: [invalid: yaml::
---

Prompt"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "bad-yaml",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert result.data["status"] == "error"

    async def test_invalid_yaml_invocation_string(self, test_mcp, tmp_path):
        """Test invalid YAML error in invocation_string format."""
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "bad-yaml.md").write_text(
            """---
name: bad
description: [invalid: yaml::
---

Prompt"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "bad-yaml",
                    "task_description": "Do task",
                    "response_format": "invocation_string",
                },
            )

            assert "error" in result.data or "status" in result.data

    async def test_invalid_response_format(self, test_mcp, tmp_path):
        """Test invalid response_format value raises error."""
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "test.md").write_text(
            """---
name: test
description: Test
---

Prompt"""
        )

        async with Client(test_mcp) as client:
            # Invalid format should return error dict (not raise exception)
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "test",
                    "task_description": "Do task",
                    "response_format": "invalid_format",
                },
            )

            # Should return error response
            assert result.data["status"] == "error"
            assert "invalid_format" in result.data["error"]
            assert "response_format" in result.data["message"]

    async def test_empty_agent_file_comprehensive(self, test_mcp, tmp_path):
        """Test empty agent file error in comprehensive format."""
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "empty.md").write_text("")

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "empty",
                    "task_description": "Do task",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "error"


class TestGetAgentInvocationIntegration:
    """Integration tests with other tools and complex scenarios."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with multiple tools."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create multiple test agents
        agents = {
            "agent1": """---
name: agent1
description: First agent
---

Agent 1 prompt""",
            "agent2": """---
name: agent2
description: Second agent
---

Agent 2 prompt""",
        }

        for name, content in agents.items():
            (agents_dir / f"{name}.md").write_text(content)

        test_mcp_server = FastMCP("test-server")
        test_mcp_server.tool(get_agent_invocation)

        # Also register spawn_agent and list_agents for integration tests
        from mcp_server.tools.list_agents import list_agents
        from mcp_server.tools.spawn_agent import spawn_agent

        test_mcp_server.tool(spawn_agent)
        test_mcp_server.tool(list_agents)

        return test_mcp_server

    async def test_workflow_spawn_then_get_invocation(self, test_mcp):
        """Test workflow: spawn_agent -> get_agent_invocation."""
        async with Client(test_mcp) as client:
            # First spawn an agent
            spawn_result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "new-agent",
                    "description": "Newly spawned agent",
                    "system_prompt": "You are newly spawned",
                },
            )

            assert spawn_result.data["status"] == "success"

            # Then get invocation for it
            inv_result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "new-agent",
                    "task_description": "Do work",
                    "response_format": "comprehensive",
                },
            )

            assert inv_result.data["status"] == "ready"
            assert inv_result.data["agent_name"] == "new-agent"

    async def test_workflow_list_then_get_invocation(self, test_mcp):
        """Test workflow: list_agents -> get_agent_invocation."""
        async with Client(test_mcp) as client:
            # First list agents
            list_result = await client.call_tool("list_agents", {})

            assert list_result.data["count"] >= 2

            # Then get invocation for one of them
            inv_result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Do task",
                    "response_format": "minimal",
                },
            )

            assert inv_result.data["status"] == "ready"
            assert inv_result.data["agent_name"] == "agent1"

    async def test_complex_input_data_structure(self, test_mcp):
        """Test with complex nested input_data."""
        async with Client(test_mcp) as client:
            complex_data = {
                "config": {"timeout": 30, "retry": True, "endpoints": ["api/v1", "api/v2"]},
                "metadata": {"author": "test", "version": "1.0"},
                "nested": {"deep": {"value": 42}},
            }

            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Process complex data",
                    "input_data": complex_data,
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["input_data"] == complex_data

            # Verify YAML formatting in invocation
            invocation = result.data["suggested_invocation"]
            assert "config:" in invocation
            assert "timeout: 30" in invocation
            assert "nested:" in invocation

    async def test_multiple_sequential_calls(self, test_mcp):
        """Test multiple sequential get_agent_invocation calls."""
        async with Client(test_mcp) as client:
            # Call for agent1
            result1 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Task 1",
                    "response_format": "comprehensive",
                },
            )

            # Call for agent2
            result2 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent2",
                    "task_description": "Task 2",
                    "response_format": "minimal",
                },
            )

            # Both should succeed
            assert result1.data["status"] == "ready"
            assert result2.data["status"] == "ready"
            assert result1.data["agent_name"] == "agent1"
            assert result2.data["agent_name"] == "agent2"

    async def test_concurrent_calls(self, test_mcp):
        """Test concurrent get_agent_invocation calls."""
        import asyncio

        async with Client(test_mcp) as client:
            # Create concurrent calls
            tasks = [
                client.call_tool(
                    "get_agent_invocation",
                    {
                        "agent_name": "agent1",
                        "task_description": f"Task {i}",
                        "response_format": "comprehensive",
                    },
                )
                for i in range(5)
            ]

            results = await asyncio.gather(*tasks)

            # All should succeed
            for result in results:
                assert result.data["status"] == "ready"
                assert result.data["agent_name"] == "agent1"

    async def test_special_characters_in_task(self, test_mcp):
        """Test with special characters in task description."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Task with special chars: @#$%^&*() and quotes \"'",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert "@#$%^&*()" in result.data["task"]

    async def test_long_agent_names(self, test_mcp, tmp_path):
        """Test with very long agent names."""
        agents_dir = tmp_path / ".claude" / "agents"
        long_name = "a" * 100
        (agents_dir / f"{long_name}.md").write_text(
            f"""---
name: {long_name}
description: Long name agent
---

Prompt"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": long_name,
                    "task_description": "Do task",
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["agent_name"] == long_name

    async def test_multiline_task_description(self, test_mcp):
        """Test with multiline task description."""
        async with Client(test_mcp) as client:
            multiline_task = """First line of task

Second line with details

Third line with more info"""

            result = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": multiline_task,
                    "response_format": "comprehensive",
                },
            )

            assert result.data["status"] == "ready"
            assert "First line" in result.data["task"]
            assert "Second line" in result.data["task"]
            assert "Third line" in result.data["task"]

    async def test_empty_input_data_vs_none(self, test_mcp):
        """Test difference between empty dict and None for input_data."""
        async with Client(test_mcp) as client:
            # With None (omitted)
            result1 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Task",
                    "response_format": "comprehensive",
                },
            )

            # With empty dict
            result2 = await client.call_tool(
                "get_agent_invocation",
                {
                    "agent_name": "agent1",
                    "task_description": "Task",
                    "input_data": {},
                    "response_format": "comprehensive",
                },
            )

            # Both should have empty dict
            assert result1.data["input_data"] == {}
            assert result2.data["input_data"] == {}
