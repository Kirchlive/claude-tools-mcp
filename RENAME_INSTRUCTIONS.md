# GitHub Repository Rename Instructions

⚠️ **Manual Step Required**: GitHub repository rename cannot be automated via API or Git commands.

## Step 1: Rename Repository on GitHub

1. Navigate to: https://github.com/Kirchlive/claude-tools-mcp/settings
2. Scroll to "Repository name" section
3. In the text field, change from: `claude-tools-mcp`
4. To: `subagent-mcp-tools`
5. Click **"Rename"** button
6. Confirm the rename when prompted

**Note**: GitHub will automatically redirect old URLs to the new repository for a while, but you should update references.

---

## Step 2: Update Local Repository

After renaming on GitHub, update your local git configuration:

```bash
# Navigate to your local repository
cd /path/to/claude-tools-mcp

# Update the remote URL
git remote set-url origin https://github.com/Kirchlive/subagent-mcp-tools.git

# Verify the change
git remote -v
# Should output:
# origin  https://github.com/Kirchlive/subagent-mcp-tools.git (fetch)
# origin  https://github.com/Kirchlive/subagent-mcp-tools.git (push)

# Pull to confirm connection
git pull
```

---

## Step 3: Update Claude Desktop Configuration

Update `~/.claude/mcp_servers.json` or `.claude/mcp_servers.json`:

### Before
```json
{
  "mcpServers": {
    "claude-tools-mcp": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/claude-tools-mcp",
      "env": {
        "PYTHONPATH": "/absolute/path/to/claude-tools-mcp"
      }
    }
  }
}
```

### After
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

**Note**: Update the `cwd` and `PYTHONPATH` to reflect the new directory name if you renamed it locally.

**Restart Claude Desktop** after making these changes.

---

## Step 4: Rename Local Directory (Optional)

If you want to match the repository name locally:

```bash
# Navigate to parent directory
cd /path/to/parent

# Rename directory
mv claude-tools-mcp subagent-mcp-tools

# Navigate to renamed directory
cd subagent-mcp-tools

# Verify git still works
git status
git remote -v
```

---

## Step 5: Update CI/CD and External References

### GitHub Actions
If you have workflows that reference the repository:

```yaml
# .github/workflows/*.yml
# Update any hardcoded repository references
runs-on: ubuntu-latest
env:
  REPO_NAME: subagent-mcp-tools  # Updated
```

### Package Registries
If published to PyPI or other registries:

```toml
# pyproject.toml (already updated)
[project]
name = "subagent-mcp-tools"

[project.urls]
Repository = "https://github.com/Kirchlive/subagent-mcp-tools"
```

### Documentation Links
Update any external documentation, blog posts, or READMEs that link to the old repository name.

---

## Step 6: Notify Users (If Public Repository)

Create a GitHub release or announcement:

```markdown
# v3.0.0 Release: Repository Renamed

📢 **Important**: This repository has been renamed from `claude-tools-mcp` to `subagent-mcp-tools`.

## Action Required

1. Update your git remote:
   ```bash
   git remote set-url origin https://github.com/Kirchlive/subagent-mcp-tools.git
   ```

2. Update Claude Desktop configuration (see MIGRATION.md)

3. Update any CI/CD pipelines or documentation

## More Information

- Migration Guide: [MIGRATION.md](MIGRATION.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)

GitHub will redirect old URLs temporarily, but please update your references.
```

---

## Verification Checklist

After completing all steps, verify:

- [ ] Repository accessible at new URL: https://github.com/Kirchlive/subagent-mcp-tools
- [ ] Old URL redirects to new URL (temporary)
- [ ] Local git remote updated (`git remote -v`)
- [ ] Can pull from remote (`git pull`)
- [ ] Can push to remote (`git push`)
- [ ] Claude Desktop config updated
- [ ] Claude Desktop restarted
- [ ] MCP server loads correctly in Claude
- [ ] All tools accessible

---

## Rollback Plan

If you need to revert the rename:

### On GitHub
1. Go to Settings again
2. Rename back to `claude-tools-mcp`
3. Wait a few minutes for changes to propagate

### Locally
```bash
# Update remote URL back
git remote set-url origin https://github.com/Kirchlive/claude-tools-mcp.git

# Rename directory back (if renamed)
cd /path/to/parent
mv subagent-mcp-tools claude-tools-mcp

# Update Claude config back to old values
# Restart Claude Desktop
```

---

## Timeline

**Recommended order**:
1. Complete all code changes (commits ready)
2. Push final commits to current repository
3. Rename on GitHub (this document)
4. Update local configurations
5. Test thoroughly
6. Create release announcement

**Estimated time**: 10-15 minutes for all steps

---

## Support

Questions or issues?
- **Issues**: https://github.com/Kirchlive/subagent-mcp-tools/issues
- **Migration Guide**: [MIGRATION.md](MIGRATION.md)
