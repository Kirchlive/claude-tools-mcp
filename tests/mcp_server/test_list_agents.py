"""Tests for the list_agents tool."""

import pytest

from fastmcp import Client, FastMCP
from mcp_server.tools.list_agents import _scan_agents_directory


class TestScanAgentsDirectory:
    """Test agent directory scanning."""

    def test_empty_directory(self, tmp_path, monkeypatch):
        """Test scanning an empty agents directory."""
        monkeypatch.chdir(tmp_path)

        # Create empty .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        result = _scan_agents_directory()
        assert result == []

    def test_nonexistent_directory(self, tmp_path, monkeypatch):
        """Test scanning when .claude/agents doesn't exist."""
        monkeypatch.chdir(tmp_path)

        result = _scan_agents_directory()
        assert result == []

    def test_single_agent(self, tmp_path, monkeypatch):
        """Test scanning directory with one agent."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create single agent file
        agent_content = """---
name: test-agent
description: Test agent
tools: Read,Write
model: sonnet
---

Test system prompt"""

        (agents_dir / "test-agent.md").write_text(agent_content)

        result = _scan_agents_directory()
        assert len(result) == 1
        assert result[0]["name"] == "test-agent"
        assert result[0]["description"] == "Test agent"
        assert result[0]["tools"] == "Read,Write"
        assert result[0]["model"] == "sonnet"
        assert result[0]["file"].endswith("test-agent.md")

    def test_multiple_agents(self, tmp_path, monkeypatch):
        """Test scanning directory with multiple agents."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create multiple agent files
        agent1 = """---
name: agent1
description: First agent
tools: Read
model: sonnet
---

Agent 1 prompt"""

        agent2 = """---
name: agent2
description: Second agent
tools: Write
model: opus
---

Agent 2 prompt"""

        agent3 = """---
name: agent3
description: Third agent
tools: Bash
model: haiku
---

Agent 3 prompt"""

        (agents_dir / "agent1.md").write_text(agent1)
        (agents_dir / "agent2.md").write_text(agent2)
        (agents_dir / "agent3.md").write_text(agent3)

        result = _scan_agents_directory()
        assert len(result) == 3

        # Verify sorted by filename
        assert result[0]["name"] == "agent1"
        assert result[1]["name"] == "agent2"
        assert result[2]["name"] == "agent3"

    def test_ignores_non_md_files(self, tmp_path, monkeypatch):
        """Test that non-.md files are ignored."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create valid agent
        valid_agent = """---
name: valid-agent
description: Valid agent
---

Prompt"""
        (agents_dir / "valid-agent.md").write_text(valid_agent)

        # Create non-.md files
        (agents_dir / "readme.txt").write_text("Not an agent")
        (agents_dir / "config.json").write_text('{"key": "value"}')
        (agents_dir / "notes.doc").write_text("Notes")

        result = _scan_agents_directory()
        assert len(result) == 1
        assert result[0]["name"] == "valid-agent"

    def test_handles_malformed_yaml(self, tmp_path, monkeypatch):
        """Test that malformed YAML files are skipped."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create malformed YAML
        malformed = """---
name: bad-agent
description: [unclosed bracket
tools: Read
---

Prompt"""
        (agents_dir / "malformed.md").write_text(malformed)

        # Create valid agent
        valid_agent = """---
name: good-agent
description: Good agent
---

Prompt"""
        (agents_dir / "good-agent.md").write_text(valid_agent)

        result = _scan_agents_directory()
        # Only valid agent should be returned
        assert len(result) == 1
        assert result[0]["name"] == "good-agent"

    def test_handles_missing_frontmatter(self, tmp_path, monkeypatch):
        """Test that files without frontmatter are skipped."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file without frontmatter
        no_frontmatter = "Just markdown content without frontmatter"
        (agents_dir / "no-frontmatter.md").write_text(no_frontmatter)

        # Create valid agent
        valid_agent = """---
name: with-frontmatter
description: Has frontmatter
---

Prompt"""
        (agents_dir / "with-frontmatter.md").write_text(valid_agent)

        result = _scan_agents_directory()
        assert len(result) == 1
        assert result[0]["name"] == "with-frontmatter"

    def test_handles_incomplete_frontmatter(self, tmp_path, monkeypatch):
        """Test that files with incomplete frontmatter are handled gracefully."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create file with only one --- separator
        incomplete = """---
name: incomplete-agent

This is missing the closing ---"""
        (agents_dir / "incomplete.md").write_text(incomplete)

        result = _scan_agents_directory()
        # Should skip files without proper frontmatter
        assert len(result) == 0

    def test_default_values_for_missing_fields(self, tmp_path, monkeypatch):
        """Test that missing fields get default values."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create agent with minimal frontmatter
        minimal = """---
name: minimal-agent
---

Prompt"""
        (agents_dir / "minimal-agent.md").write_text(minimal)

        result = _scan_agents_directory()
        assert len(result) == 1
        assert result[0]["name"] == "minimal-agent"
        assert result[0]["description"] == ""
        assert result[0]["tools"] == ""
        assert result[0]["model"] == "inherit"

    def test_uses_filename_if_name_missing(self, tmp_path, monkeypatch):
        """Test that filename is used if 'name' field is missing."""
        monkeypatch.chdir(tmp_path)

        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create agent without name field
        no_name = """---
description: No name field
---

Prompt"""
        (agents_dir / "fallback-name.md").write_text(no_name)

        result = _scan_agents_directory()
        assert len(result) == 1
        assert result[0]["name"] == "fallback-name"


class TestListAgentsTool:
    """Test list_agents tool integration."""

    @pytest.fixture
    def test_mcp(self, tmp_path, monkeypatch):
        """Create test MCP server with list_agents tool and sample agents."""
        # Change to temp directory
        monkeypatch.chdir(tmp_path)

        # Set up temporary .claude/agents directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create sample agents
        agent1 = """---
name: code-specialist
description: Expert in writing Python code
tools: Read,Write,Edit,Bash
model: sonnet
---

You are an expert Python developer."""

        agent2 = """---
name: test-writer
description: Writes comprehensive tests
tools: Read,Write,Bash
model: opus
---

You are a testing expert."""

        agent3 = """---
name: reviewer
description: Reviews code quality
tools: Read,Grep
model: haiku
---

You review code for quality."""

        (agents_dir / "code-specialist.md").write_text(agent1)
        (agents_dir / "test-writer.md").write_text(agent2)
        (agents_dir / "reviewer.md").write_text(agent3)

        # Create test MCP server
        test_mcp_server = FastMCP("test-server")

        # Register list_agents
        from mcp_server.tools.list_agents import list_agents

        test_mcp_server.tool(list_agents)

        return test_mcp_server

    async def test_list_agents_with_details(self, test_mcp):
        """Test listing agents with full details."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {"include_details": True})

            assert result.data["status"] == "success"
            assert result.data["count"] == 3
            assert "agents_details" in result.data
            assert len(result.data["agents_details"]) == 3

            # Verify first agent details
            agent1 = result.data["agents_details"][0]
            assert agent1["name"] == "code-specialist"
            assert agent1["description"] == "Expert in writing Python code"
            assert agent1["tools"] == "Read,Write,Edit,Bash"
            assert agent1["model"] == "sonnet"
            assert "code-specialist.md" in agent1["file"]

    async def test_list_agents_names_only(self, test_mcp):
        """Test listing agents with names only."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {"include_details": False})

            assert result.data["status"] == "success"
            assert result.data["count"] == 3
            assert "agents" in result.data
            # Verify all expected agents are present
            assert set(result.data["agents"]) == {"code-specialist", "test-writer", "reviewer"}

    async def test_list_agents_default_include_details(self, test_mcp):
        """Test that include_details defaults to True."""
        async with Client(test_mcp) as client:
            # Call without include_details parameter
            result = await client.call_tool("list_agents", {})

            assert result.data["status"] == "success"
            assert "agents_details" in result.data
            assert len(result.data["agents_details"]) == 3

    async def test_list_agents_empty_directory(self, tmp_path, monkeypatch):
        """Test listing agents when directory is empty."""
        monkeypatch.chdir(tmp_path)

        # Create empty directory
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)

        # Create new MCP server
        test_mcp_server = FastMCP("test-server")
        from mcp_server.tools.list_agents import list_agents

        test_mcp_server.tool(list_agents)

        async with Client(test_mcp_server) as client:
            result = await client.call_tool("list_agents", {})

            assert result.data["status"] == "success"
            assert result.data["count"] == 0
            assert result.data["agents_details"] == []
            assert "Found 0 agent(s)" in result.data["message"]

    async def test_list_agents_count_accuracy(self, test_mcp):
        """Test that count matches actual number of agents."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {"include_details": True})

            assert result.data["count"] == len(result.data["agents_details"])

            result2 = await client.call_tool("list_agents", {"include_details": False})

            assert result2.data["count"] == len(result2.data["agents"])

    async def test_list_agents_metadata_completeness(self, test_mcp):
        """Test that all metadata fields are present."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {"include_details": True})

            for agent in result.data["agents_details"]:
                assert "name" in agent
                assert "description" in agent
                assert "tools" in agent
                assert "model" in agent
                assert "file" in agent
                assert isinstance(agent["name"], str)
                assert isinstance(agent["description"], str)
                assert isinstance(agent["tools"], str)
                assert isinstance(agent["model"], str)
                assert isinstance(agent["file"], str)

    async def test_list_agents_sorted_alphabetically(self, test_mcp):
        """Test that agents are sorted alphabetically by filename."""
        async with Client(test_mcp) as client:
            result = await client.call_tool("list_agents", {"include_details": False})

            agents = result.data["agents"]
            # Should be sorted: code-specialist, reviewer, test-writer
            assert agents == sorted(agents)

    async def test_list_agents_message_format(self, test_mcp):
        """Test that message is informative."""
        async with Client(test_mcp) as client:
            # With details
            result1 = await client.call_tool("list_agents", {"include_details": True})
            assert "Found 3 agent(s)" in result1.data["message"]
            assert "invoke_agent" in result1.data["message"]
            assert "spawn_agent" in result1.data["message"]

            # Names only
            result2 = await client.call_tool("list_agents", {"include_details": False})
            assert "Found 3 agent(s)" in result2.data["message"]
            assert "code-specialist" in result2.data["message"]
            assert "test-writer" in result2.data["message"]
            assert "reviewer" in result2.data["message"]
