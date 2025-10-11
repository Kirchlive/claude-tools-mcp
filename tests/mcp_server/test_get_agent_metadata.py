"""Tests for the get_agent_metadata tool."""

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tools.agent_utils import AgentUtilities


class TestReadAgentFile:
    """Test agent file reading and parsing."""

    def test_read_valid_agent_file(self, tmp_path, monkeypatch):
        """Test reading a valid agent file with all parameters."""
        monkeypatch.chdir(tmp_path)

        # Create .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create valid agent file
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

        # Read and verify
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

        # Create .claude/agents directory but no agent file
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        with pytest.raises(FileNotFoundError, match="Agent 'nonexistent' not found"):
            AgentUtilities.read_agent_file("nonexistent")

    def test_read_agent_file_missing_frontmatter(self, tmp_path, monkeypatch):
        """Test reading agent file without frontmatter raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file without frontmatter
        agent_content = "This is just a markdown file without YAML frontmatter."
        (agents_dir / "no-frontmatter.md").write_text(agent_content)

        with pytest.raises(ValueError, match="Invalid agent file format"):
            AgentUtilities.read_agent_file("no-frontmatter")

    def test_read_agent_file_invalid_yaml(self, tmp_path, monkeypatch):
        """Test reading agent file with invalid YAML raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with invalid YAML
        agent_content = """---
name: bad-yaml
description: [this is: invalid: yaml::
---

System prompt"""

        (agents_dir / "bad-yaml.md").write_text(agent_content)

        with pytest.raises(ValueError, match="Failed to parse YAML frontmatter"):
            AgentUtilities.read_agent_file("bad-yaml")

    def test_read_agent_file_malformed_frontmatter(self, tmp_path, monkeypatch):
        """Test reading agent file with incomplete frontmatter structure."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with only opening ---
        agent_content = """---
name: incomplete
description: Missing closing delimiter"""

        (agents_dir / "incomplete.md").write_text(agent_content)

        with pytest.raises(ValueError):
            AgentUtilities.read_agent_file("incomplete")

    def test_read_agent_file_empty(self, tmp_path, monkeypatch):
        """Test reading empty agent file raises ValueError."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create empty file
        (agents_dir / "empty.md").write_text("")

        with pytest.raises(ValueError, match="Invalid agent file format"):
            AgentUtilities.read_agent_file("empty")

    def test_read_agent_file_empty_prompt(self, tmp_path, monkeypatch):
        """Test reading agent file with empty system prompt."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with valid frontmatter but no prompt
        agent_content = """---
name: no-prompt
description: Agent with no prompt
---

"""

        (agents_dir / "no-prompt.md").write_text(agent_content)

        frontmatter, system_prompt = AgentUtilities.read_agent_file("no-prompt")

        assert frontmatter["name"] == "no-prompt"
        assert system_prompt == ""  # Empty but valid

    def test_read_agent_file_special_characters_in_prompt(self, tmp_path, monkeypatch):
        """Test reading agent file with special characters in system prompt."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with special characters
        agent_content = """---
name: special-chars
description: Agent with special chars
---

System prompt with special chars: @#$%^&*()
Unicode: 你好 世界 🚀
Code blocks: ```python
def hello():
    return "world"
```
"""

        (agents_dir / "special-chars.md").write_text(agent_content)

        frontmatter, system_prompt = AgentUtilities.read_agent_file("special-chars")

        assert "@#$%^&*()" in system_prompt
        assert "你好 世界 🚀" in system_prompt
        assert "```python" in system_prompt

    def test_read_agent_file_multiline_prompt(self, tmp_path, monkeypatch):
        """Test reading agent file with multiline system prompt."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with multiline prompt
        agent_content = """---
name: multiline
description: Multiline prompt
---

Line 1

Line 2

Line 3
"""

        (agents_dir / "multiline.md").write_text(agent_content)

        frontmatter, system_prompt = AgentUtilities.read_agent_file("multiline")

        assert "Line 1" in system_prompt
        assert "Line 2" in system_prompt
        assert "Line 3" in system_prompt


class TestGetAgentMetadataTool:
    """Test get_agent_metadata tool integration."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with get_agent_metadata tool and sample agents."""
        # Change to temp directory
        monkeypatch.chdir(tmp_path)

        # Set up temporary .claude/agents directory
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
- Follow PEP 8 standards
- Add comprehensive docstrings""",
            "test-writer": """---
name: test-writer
description: Writes comprehensive unit tests
tools: Read,Write,Bash
model: opus
---

You are a testing expert.

## Guidelines
- Use pytest framework
- Aim for >90% coverage
- Test edge cases""",
            "minimal-agent": """---
name: minimal-agent
description: Minimal configuration
---

Basic agent with defaults.""",
        }

        for agent_name, content in test_agents.items():
            (agents_dir / f"{agent_name}.md").write_text(content)

        # Create test MCP server
        test_mcp_server = FastMCP("test-server")

        # Register get_agent_metadata with our test mcp server
        from mcp_server.tools.get_agent_metadata import get_agent_metadata

        test_mcp_server.tool(get_agent_metadata)

        return test_mcp_server

    async def test_get_agent_metadata_success(self, test_mcp):
        """Test successful agent metadata retrieval."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write a FastAPI server",
                },
            )

            # Check result structure
            assert result.data["status"] == "ready"
            assert result.data["agent_name"] == "code-specialist"
            assert result.data["task"] == "Write a FastAPI server"

            # Check agent_config
            config = result.data["agent_config"]
            assert config["name"] == "code-specialist"
            assert config["description"] == "Expert in writing Python code"
            assert config["tools"] == "Read,Write,Edit,Bash"
            assert config["model"] == "sonnet"

            # Check system_prompt
            prompt = result.data["system_prompt"]
            assert "You are an expert Python developer." in prompt
            assert "## Your Role" in prompt

            # Check suggested_invocation
            assert result.data["suggested_invocation"] == "@code-specialist Write a FastAPI server"

    async def test_get_agent_metadata_with_input_data(self, test_mcp):
        """Test agent metadata retrieval with input_data parameter."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "test-writer",
                    "task_description": "Write tests for user module",
                    "input_data": {"module": "user", "coverage": 95, "framework": "pytest"},
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["agent_name"] == "test-writer"

            # Check input_data passthrough
            input_data = result.data["input_data"]
            assert input_data["module"] == "user"
            assert input_data["coverage"] == 95
            assert input_data["framework"] == "pytest"

            # Check suggested_invocation includes input_data
            invocation = result.data["suggested_invocation"]
            assert "@test-writer Write tests for user module" in invocation
            assert "module: user" in invocation
            assert "coverage: 95" in invocation

    async def test_get_agent_metadata_not_found(self, test_mcp):
        """Test retrieving metadata for non-existent agent returns error."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "nonexistent-agent",
                    "task_description": "Do something",
                },
            )

            assert result.data["status"] == "error"
            assert result.data["error"] == "agent_not_found"
            assert result.data["agent_name"] == "nonexistent-agent"
            assert "not found" in result.data["message"]
            assert "list_agents" in result.data["message"]

    async def test_get_agent_metadata_invalid_format(self, test_mcp, tmp_path):
        """Test retrieving metadata for agent with invalid file format."""
        # Create agent with invalid format
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "broken-agent.md").write_text("No frontmatter here!")

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "broken-agent",
                    "task_description": "Do something",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid agent file" in result.data["message"]
            assert "format" in result.data["message"].lower()

    async def test_get_agent_metadata_minimal_config(self, test_mcp):
        """Test retrieving metadata for agent with minimal configuration."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "minimal-agent",
                    "task_description": "Simple task",
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["agent_name"] == "minimal-agent"

            # Config should have at least name and description
            config = result.data["agent_config"]
            assert config["name"] == "minimal-agent"
            assert config["description"] == "Minimal configuration"

            # System prompt should exist
            assert result.data["system_prompt"] == "Basic agent with defaults."

    async def test_get_agent_metadata_empty_input_data(self, test_mcp):
        """Test that None input_data becomes empty dict."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                    # Not passing input_data
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["input_data"] == {}

    async def test_get_agent_metadata_suggested_invocation_format(self, test_mcp):
        """Test suggested_invocation format for various scenarios."""
        async with Client(test_mcp) as client:
            # Without input_data
            result1 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write a function",
                },
            )
            assert result1.data["suggested_invocation"] == "@code-specialist Write a function"

            # With input_data
            result2 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "test-writer",
                    "task_description": "Add tests",
                    "input_data": {"file": "api.py"},
                },
            )
            invocation = result2.data["suggested_invocation"]
            assert invocation.startswith("@test-writer Add tests\n\nInput data:")
            assert "file: api.py" in invocation

    async def test_get_agent_metadata_message_format(self, test_mcp):
        """Test message format for success and error cases."""
        async with Client(test_mcp) as client:
            # Success case
            result1 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Write code",
                },
            )
            assert (
                "ready" in result1.data["message"].lower()
                or "prepared" in result1.data["message"].lower()
            )
            assert "Task tool" in result1.data["message"]
            assert "@code-specialist" in result1.data["message"]

            # Error case - not found
            result2 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "missing",
                    "task_description": "Do task",
                },
            )
            assert "not found" in result2.data["message"]
            assert "list_agents" in result2.data["message"]

    async def test_get_agent_metadata_preserves_task_description(self, test_mcp):
        """Test that task_description is preserved in all cases."""
        async with Client(test_mcp) as client:
            task = "This is a very specific task description with details"

            # Success case
            result1 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": task,
                },
            )
            assert result1.data["task"] == task

            # Error case - task field may not be in error response
            result2 = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "nonexistent",
                    "task_description": task,
                },
            )
            # Error response doesn't guarantee task field
            assert result2.data["status"] == "error"

    async def test_get_agent_metadata_complex_input_data(self, test_mcp):
        """Test agent metadata retrieval with complex nested input_data."""
        async with Client(test_mcp) as client:
            complex_data = {
                "config": {
                    "timeout": 30,
                    "retry": True,
                    "endpoints": ["api/v1", "api/v2"],
                },
                "metadata": {"author": "test", "version": "1.0"},
            }

            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "code-specialist",
                    "task_description": "Configure API client",
                    "input_data": complex_data,
                },
            )

            assert result.data["status"] == "ready"
            assert result.data["input_data"] == complex_data

            # Verify it's in suggested_invocation as YAML
            invocation = result.data["suggested_invocation"]
            assert "config:" in invocation
            assert "timeout: 30" in invocation
            assert "metadata:" in invocation

    async def test_get_agent_metadata_unicode_characters(self, test_mcp, tmp_path):
        """Test agent metadata retrieval with unicode characters in task and prompt."""
        # Create agent with unicode
        agents_dir = tmp_path / ".claude" / "agents"
        (agents_dir / "unicode-agent.md").write_text(
            """---
name: unicode-agent
description: Agent with unicode 你好
---

System prompt with emoji 🚀 and unicode 世界"""
        )

        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "unicode-agent",
                    "task_description": "Task with unicode: 日本語 🎌",
                },
            )

            assert result.data["status"] == "ready"
            assert "日本語 🎌" in result.data["task"]
            assert "🚀" in result.data["system_prompt"]
            assert "世界" in result.data["system_prompt"]

    async def test_get_agent_metadata_error_response_structure(self, test_mcp):
        """Test that error responses have consistent structure."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "get_agent_metadata",
                {
                    "agent_name": "nonexistent",
                    "task_description": "Test task",
                },
            )

            # Verify expected keys in error response
            assert "status" in result.data
            assert "error" in result.data
            assert "agent_name" in result.data
            assert "message" in result.data

            # Verify error values
            assert result.data["status"] == "error"
            assert result.data["error"] == "agent_not_found"
