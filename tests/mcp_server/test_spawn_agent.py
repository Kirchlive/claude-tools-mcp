"""Tests for the spawn_agent tool."""

from pathlib import Path

import pytest
import yaml

from fastmcp import Client, FastMCP
from mcp_server.tools.agent_utils import AgentUtilities


class TestValidateAgentName:
    """Test agent name validation."""

    def test_valid_names(self):
        """Test that valid agent names pass validation."""
        valid_names = [
            "code-specialist",
            "test_writer",
            "CodeReviewer",
            "agent123",
            "my-awesome-agent_v2",
        ]

        for name in valid_names:
            AgentUtilities.validate_agent_name(name)  # Should not raise

    def test_empty_name(self):
        """Test that empty names are rejected."""
        with pytest.raises(ValueError, match="Agent name cannot be empty"):
            AgentUtilities.validate_agent_name("")

    def test_invalid_characters(self):
        """Test that names with invalid characters are rejected."""
        invalid_names = [
            "agent name",  # space
            "agent@123",  # @
            "agent.test",  # .
            "agent/test",  # /
            "agent\\test",  # backslash
            "agent$123",  # $
        ]

        for name in invalid_names:
            with pytest.raises(
                ValueError,
                match="must contain only alphanumeric characters, hyphens, and underscores",
            ):
                AgentUtilities.validate_agent_name(name)

    def test_name_too_long(self):
        """Test that names over 64 characters are rejected."""
        long_name = "a" * 65

        with pytest.raises(ValueError, match="must be 64 characters or less"):
            AgentUtilities.validate_agent_name(long_name)

    def test_max_length_name(self):
        """Test that exactly 64 character names are accepted."""
        max_length_name = "a" * 64
        AgentUtilities.validate_agent_name(max_length_name)  # Should not raise


class TestCreateAgentFile:
    """Test agent file creation."""

    def test_creates_agent_file(self, tmp_path, monkeypatch):
        """Test that agent file is created with correct structure."""
        # Change to temp directory for this test
        monkeypatch.chdir(tmp_path)

        # Create .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_path = AgentUtilities.create_agent_file(
            name="test-agent",
            description="Test agent description",
            system_prompt="Test system prompt",
            tools="Read,Write",
            model="sonnet",
        )

        assert agent_path.exists()
        assert agent_path.name == "test-agent.md"

        # Parse YAML frontmatter
        content = agent_path.read_text()
        assert content.startswith("---\n")

        # Extract YAML and markdown
        parts = content.split("---\n", 2)
        assert len(parts) == 3

        frontmatter = yaml.safe_load(parts[1])
        markdown_body = parts[2]

        # Verify frontmatter
        assert frontmatter["name"] == "test-agent"
        assert frontmatter["description"] == "Test agent description"
        assert frontmatter["tools"] == "Read,Write"
        assert frontmatter["model"] == "sonnet"

        # Verify body (may have leading newline after YAML)
        assert markdown_body.strip() == "Test system prompt"

    def test_creates_agents_directory_if_missing(self, tmp_path, monkeypatch):
        """Test that .claude/agents directory is created if it doesn't exist."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        assert not agents_dir.exists()

        AgentUtilities.create_agent_file(
            name="test-agent",
            description="Test",
            system_prompt="Test",
            tools="Read",
            model="sonnet",
        )

        assert agents_dir.exists()

    def test_fails_if_agent_exists(self, tmp_path, monkeypatch):
        """Test that creating duplicate agent raises FileExistsError."""
        monkeypatch.chdir(tmp_path)

        # Create .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create first agent
        AgentUtilities.create_agent_file(
            name="duplicate",
            description="First",
            system_prompt="First",
            tools="Read",
            model="sonnet",
        )

        # Try to create duplicate
        with pytest.raises(FileExistsError, match="Agent 'duplicate' already exists"):
            AgentUtilities.create_agent_file(
                name="duplicate",
                description="Second",
                system_prompt="Second",
                tools="Read",
                model="sonnet",
            )

    def test_returns_absolute_path(self, tmp_path, monkeypatch):
        """Test that returned path can be made absolute."""
        monkeypatch.chdir(tmp_path)

        # Create .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        agent_path = AgentUtilities.create_agent_file(
            name="test-agent",
            description="Test",
            system_prompt="Test",
            tools="Read",
            model="sonnet",
        )

        # Path should exist and absolute() should work
        assert agent_path.exists()
        assert agent_path.absolute().is_absolute()


class TestSpawnAgentTool:
    """Test spawn_agent tool integration."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with spawn_agent tool."""
        # Change to temp directory
        monkeypatch.chdir(tmp_path)

        # Set up temporary .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create test MCP server
        test_mcp_server = FastMCP("test-server")

        # Register spawn_agent with our test mcp server
        # Since we refactored to avoid circular imports, spawn_agent is now a plain async function
        from mcp_server.tools.spawn_agent import spawn_agent

        # Register it with our test server
        test_mcp_server.tool(spawn_agent)

        return test_mcp_server

    async def test_spawn_agent_success(self, test_mcp, tmp_path):
        """Test successful agent creation."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "code-specialist",
                    "description": "Expert in writing code",
                    "system_prompt": "You are an expert coder.",
                },
            )

            # Check result structure
            assert result.data["status"] == "success"
            assert result.data["agent_id"] == "code-specialist"
            assert "path" in result.data
            assert ".claude/agents/code-specialist.md" in result.data["path"]

            # Verify file was created
            agent_path = Path(result.data["path"])
            assert agent_path.exists()

            # Verify file content
            content = agent_path.read_text()
            assert "name: code-specialist" in content
            assert "Expert in writing code" in content
            assert "You are an expert coder." in content

    async def test_spawn_agent_with_custom_tools(self, test_mcp):
        """Test agent creation with custom tool configuration."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "test-writer",
                    "description": "Writes tests",
                    "system_prompt": "Write comprehensive tests.",
                    "tools": "Read,Write,Bash",
                    "model": "opus",
                },
            )

            assert result.data["status"] == "success"

            # Verify custom tools and model in file
            agent_path = Path(result.data["path"])
            content = agent_path.read_text()
            assert "tools: Read,Write,Bash" in content
            assert "model: opus" in content

    async def test_spawn_agent_invalid_name(self, test_mcp):
        """Test that invalid names are rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "invalid name",  # space is invalid
                    "description": "Test",
                    "system_prompt": "Test",
                },
            )

            assert result.data["status"] == "error"
            assert "Invalid input" in result.data["message"]
            assert "alphanumeric" in result.data["message"]

    async def test_spawn_agent_empty_description(self, test_mcp):
        """Test that empty description is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "test-agent",
                    "description": "",
                    "system_prompt": "Test",
                },
            )

            assert result.data["status"] == "error"
            assert "description cannot be empty" in result.data["message"]

    async def test_spawn_agent_empty_system_prompt(self, test_mcp):
        """Test that empty system prompt is rejected."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "test-agent",
                    "description": "Test agent",
                    "system_prompt": "   ",  # whitespace only
                },
            )

            assert result.data["status"] == "error"
            assert "system prompt cannot be empty" in result.data["message"]

    async def test_spawn_agent_already_exists(self, test_mcp):
        """Test that duplicate agent creation is rejected."""
        async with Client(test_mcp) as client:
            # Create first agent
            result1 = await client.call_tool(
                "spawn_agent",
                {
                    "name": "duplicate-agent",
                    "description": "First agent",
                    "system_prompt": "First prompt",
                },
            )
            assert result1.data["status"] == "success"

            # Try to create duplicate
            result2 = await client.call_tool(
                "spawn_agent",
                {
                    "name": "duplicate-agent",
                    "description": "Second agent",
                    "system_prompt": "Second prompt",
                },
            )

            assert result2.data["status"] == "error"
            assert "already exists" in result2.data["message"]
            assert "different name" in result2.data["message"]

    async def test_spawn_agent_yaml_format(self, test_mcp):
        """Test that agent file has correct YAML format."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "format-test",
                    "description": "Test YAML format",
                    "system_prompt": "# Agent Instructions\n\nTest markdown content.",
                    "tools": "Read,Write,Edit",
                    "model": "haiku",
                },
            )

            assert result.data["status"] == "success"

            # Read and parse agent file
            agent_path = Path(result.data["path"])
            content = agent_path.read_text()

            # Verify structure
            parts = content.split("---\n")
            assert len(parts) >= 3
            assert parts[0] == ""  # Before first ---

            # Parse YAML frontmatter
            frontmatter = yaml.safe_load(parts[1])
            assert isinstance(frontmatter, dict)
            assert frontmatter["name"] == "format-test"
            assert frontmatter["description"] == "Test YAML format"
            assert frontmatter["tools"] == "Read,Write,Edit"
            assert frontmatter["model"] == "haiku"

            # Verify markdown body
            markdown_body = "---\n".join(parts[2:])
            assert "# Agent Instructions" in markdown_body
            assert "Test markdown content." in markdown_body

    async def test_spawn_agent_default_values(self, test_mcp):
        """Test that default tool and model values are applied."""
        async with Client(test_mcp) as client:
            result = await client.call_tool(
                "spawn_agent",
                {
                    "name": "default-test",
                    "description": "Test defaults",
                    "system_prompt": "Test prompt",
                    # Not specifying tools and model
                },
            )

            assert result.data["status"] == "success"

            # Verify defaults in file
            agent_path = Path(result.data["path"])
            content = agent_path.read_text()

            # Default tools should be "Read,Write,Edit,Bash,Grep,Glob"
            assert "Read,Write,Edit,Bash,Grep,Glob" in content
            # Default model should be "sonnet"
            assert "model: sonnet" in content
