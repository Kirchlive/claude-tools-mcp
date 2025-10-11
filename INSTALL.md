# Installation Guide: subagent-mcp-tools

## Overview

subagent-mcp-tools offers three installation methods optimized for different use cases:

### Tier 1: Instant Try (5 seconds) ⚡

**For**: Quick demos, testing, exploring features without commitment

```bash
uvx subagent-mcp-tools --demo
```

This command:
- Downloads and runs the MCP server in demo mode
- Automatically launches MCP Inspector in your browser
- Creates a temporary playground at `/tmp/subagent-mcp-tools-demo`
- No configuration or installation required
- Perfect for evaluating the tool

**Requirements**: Node.js v18+ (for MCP Inspector)

### Tier 2: Quick Install (30-60 seconds) 🚀

**For**: Production use with minimal effort

**Option A: One-line installer (recommended)**
```bash
curl -sSL https://raw.githubusercontent.com/Kirchlive/subagent-mcp-tools/main/scripts/install.sh | sh
```

**Option B: Interactive installer**
```bash
uvx subagent-mcp-tools --install
```

The smart installer:
- ✓ Detects your platform (Linux/Mac/Windows)
- ✓ Auto-installs UV package manager if missing
- ✓ Clones repository to smart default location
- ✓ Installs all dependencies with `uv sync`
- ✓ Auto-generates `~/.claude/claude_desktop_config.json`
- ✓ Backs up existing configuration
- ✓ Validates installation before completion
- ✓ Idempotent (safe to re-run)

**Requirements**: curl, git, Python 3.11+

### Tier 3: Developer Install (8-11 minutes) 🔧

**For**: Contributors, customization, development work

```bash
# Clone repository
git clone https://github.com/Kirchlive/subagent-mcp-tools.git
cd subagent-mcp-tools

# Install UV package manager (if needed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Manually configure Claude Desktop (see below)
```

**Requirements**: git, Python 3.11+, UV

---

## What Gets Installed

All tiers configure Claude Desktop with this MCP server entry:

**Config Location**: `~/.claude/claude_desktop_config.json` (Linux/Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (Mac)

```json
{
  "mcpServers": {
    "subagent-mcp-tools": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/subagent-mcp-tools",
      "env": {
        "PYTHONPATH": "/absolute/path/to/subagent-mcp-tools"
      }
    }
  }
}
```

**Important**: The installer uses **absolute paths** to ensure reliability across different working directories.

---

## Platform-Specific Notes

### Linux
- Config location: `~/.config/Claude/claude_desktop_config.json`
- UV install location: `~/.local/bin/uv`
- Recommended install path: `~/projects/subagent-mcp-tools`

### macOS
- Config location: `~/Library/Application Support/Claude/claude_desktop_config.json`
- UV install location: `~/.cargo/bin/uv`
- Recommended install path: `~/projects/subagent-mcp-tools`

### Windows (WSL/Git Bash)
- Config location: `%APPDATA%/Claude/claude_desktop_config.json`
- UV install location: `%USERPROFILE%/.local/bin/uv`
- Recommended install path: `%USERPROFILE%/projects/subagent-mcp-tools`
- **Note**: Use Git Bash or WSL for best experience

---

## Post-Installation

### 1. Restart Claude Desktop

**Critical**: Claude Desktop must be fully restarted to load the MCP server.

- **Mac**: Cmd+Q to quit, then relaunch
- **Windows**: Task Manager → End Task, then relaunch
- **Linux**: `killall claude-desktop && claude-desktop`

### 2. Verify Installation

Open Claude Desktop and check for the MCP server:

1. Look for the 🔌 icon in the input area (indicates MCP tools loaded)
2. Try spawning an agent:
   ```
   Create a code-specialist agent
   ```

Claude should recognize the `spawn_agent` tool and create an agent file in `.claude/agents/`.

### 3. Test with MCP Inspector (Optional)

For manual testing:

```bash
cd /path/to/subagent-mcp-tools
npx @modelcontextprotocol/inspector
```

Then connect to `http://localhost:5173` and test tools interactively.

---

## Troubleshooting

### Issue: "Command not found: uv"

**Solution**: Install UV manually
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# Add to PATH
export PATH="$HOME/.local/bin:$PATH"
```

### Issue: "ModuleNotFoundError: No module named 'mcp_server'"

**Causes**:
1. Dependencies not installed
2. Wrong working directory in config
3. PYTHONPATH not set correctly

**Solution**: 
```bash
cd /path/to/subagent-mcp-tools
uv sync  # Reinstall dependencies

# Verify config has absolute path
cat ~/.claude/claude_desktop_config.json
```

### Issue: "Tools not appearing in Claude Desktop"

**Checklist**:
1. Did you restart Claude Desktop completely?
2. Is the config file in the correct location?
3. Does the `cwd` path in config exist?
4. Can you manually run the server?
   ```bash
   uv run python -m mcp_server.server
   ```

**Debug**: Check Claude Desktop logs
- **Mac**: `~/Library/Logs/Claude/`
- **Linux**: `~/.config/Claude/logs/`
- **Windows**: `%APPDATA%/Claude/logs/`

### Issue: Installation hangs during "uv sync"

**Causes**: Network issues, slow mirrors, large dependencies

**Solution**:
```bash
# Use faster mirror (if in China)
export UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

# Increase timeout
export UV_HTTP_TIMEOUT=300

# Retry installation
uv sync --verbose
```

### Issue: "Permission denied" errors

**Linux/Mac**:
```bash
chmod +x scripts/install.sh
sudo chown -R $USER:$USER /path/to/subagent-mcp-tools
```

**Windows**: Run Git Bash as Administrator

---

## Manual Configuration

If automatic installation fails, configure manually:

### 1. Create config file

```bash
# Linux
mkdir -p ~/.config/Claude
touch ~/.config/Claude/claude_desktop_config.json

# Mac
mkdir -p ~/Library/Application\ Support/Claude
touch ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

### 2. Add MCP server entry

Edit the config file and add:

```json
{
  "mcpServers": {
    "subagent-mcp-tools": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/subagent-mcp-tools",
      "env": {
        "PYTHONPATH": "/absolute/path/to/subagent-mcp-tools"
      }
    }
  }
}
```

**Important**: Replace `/absolute/path/to/subagent-mcp-tools` with your actual installation path. Use `pwd` to get the absolute path.

### 3. Validate config

```bash
# Check JSON syntax
python3 -m json.tool ~/.claude/claude_desktop_config.json

# Test server manually
cd /absolute/path/to/subagent-mcp-tools
uv run python -m mcp_server.server
```

---

## Updating

### Update installed version

```bash
cd /path/to/subagent-mcp-tools
git pull
uv sync
```

### Re-run installer (idempotent)

```bash
curl -sSL https://raw.githubusercontent.com/Kirchlive/subagent-mcp-tools/main/scripts/install.sh | sh
```

The installer safely updates existing installations.

---

## Uninstallation

### 1. Remove MCP server entry

Edit `~/.claude/claude_desktop_config.json` and remove the `subagent-mcp-tools` entry.

### 2. Remove installation

```bash
rm -rf /path/to/subagent-mcp-tools
```

### 3. Restart Claude Desktop

Full restart to unload the MCP server.

---

## Performance Comparison

| Tier | Time | Use Case | Persistence |
|------|------|----------|-------------|
| Instant Try | 5 sec | Demo/Testing | Temporary |
| Quick Install | 30-60 sec | Production | Permanent |
| Developer Install | 8-11 min | Development | Permanent |

**Time Improvement**: Quick Install reduces setup from 8-11 minutes to 30-60 seconds (90% faster).

---

## Next Steps

After installation:

1. **Read the README**: `cat README.md` for usage examples
2. **Explore tools**: Use `list_agents` to see available tools
3. **Spawn your first agent**: Create a specialized sub-agent
4. **Check examples**: Browse `.claude/agents/` for agent templates

**Documentation**:
- GitHub: https://github.com/Kirchlive/subagent-mcp-tools
- Issues: https://github.com/Kirchlive/subagent-mcp-tools/issues
- API Reference: See README.md

---

## Support

**Questions?** Open an issue on GitHub:
https://github.com/Kirchlive/subagent-mcp-tools/issues

**Contributions?** See CONTRIBUTING.md (coming soon)