# README Update Plan: invoke_agent and list_agents Tools

## Executive Summary

The README.md requires updates to document two newly implemented Phase 2 tools: `invoke_agent` and `list_agents`. These tools complete the basic agent lifecycle: spawn → list → invoke. The documentation follows a clean, pragmatic style with focused code examples and clear structure. All examples use Python dictionary syntax to show tool parameters.

## Current State Analysis

### Structure & Style
- **Table of Contents**: Well-organized navigation
- **Overview Section**: Clear problem/solution framing
- **Features Section**: Divided into "Current (MVP)" and "Planned (Post-MVP)"
- **Usage Section**: Detailed tool examples with parameters and results
- **Code Example Style**: Python dict syntax, comments for clarity
- **Tone**: Technical but accessible, focused on practical usage

### Existing spawn_agent Documentation
Lines 144-206 cover `spawn_agent` comprehensively:
- Parameter dictionary with inline comments
- Expected result showing generated markdown file
- Natural language invocation example

### Missing Documentation
- No mention of `invoke_agent` tool
- No mention of `list_agents` tool
- No multi-agent orchestration workflow example
- Features section still shows these as "Planned"

## Tool Analysis

### invoke_agent Tool
**Purpose**: Read agent definition and prepare invocation details

**Parameters**:
- `agent_name` (required): Name of existing agent
- `task_description` (required): Task for agent to perform
- `input_data` (optional): Dict with structured input data

**Returns**:
```python
{
    "status": "success",
    "agent_name": "code-gen",
    "agent_config": {...},  # Parsed frontmatter
    "system_prompt": "...",
    "task": "Generate a FastAPI server",
    "input_data": {"filename": "server.py"},
    "suggested_invocation": "@code-gen Generate...",
    "message": "Agent 'code-gen' is ready. Use Task tool with: @code-gen..."
}
```

**Key Features**:
- Validates agent exists
- Parses YAML frontmatter
- Provides formatted invocation string
- Includes agent metadata for context

### list_agents Tool
**Purpose**: Discover available agents

**Parameters**:
- `include_details` (optional, default=True): Full metadata vs names only

**Returns (details=True)**:
```python
{
    "status": "success",
    "count": 3,
    "agents_details": [
        {
            "name": "code-specialist",
            "description": "Expert in writing Python code",
            "tools": "Read,Write,Edit,Bash",
            "model": "sonnet",
            "file": "/path/to/.claude/agents/code-specialist.md"
        }
    ],
    "message": "Found 3 agent(s). Use invoke_agent to run them..."
}
```

**Returns (details=False)**:
```python
{
    "status": "success",
    "count": 3,
    "agents": ["code-specialist", "test-writer", "reviewer"],
    "message": "Found 3 agent(s): code-specialist, test-writer, reviewer"
}
```

## Detailed Update Plan

### 1. Features Section (Lines 42-57)

**Current State**: "Current (MVP)" only lists spawn_agent

**Update Action**: Add two new bullet points under "Current (MVP)"

**New Content**:
```markdown
### Current (MVP)

- **Agent Spawning Tool**: Create new Claude Code sub-agents programmatically
  - Generates properly formatted `.claude/agents/*.md` files
  - Configurable agent descriptions and system prompts
  - Tool access control per agent
  - YAML frontmatter with agent metadata

- **Agent Invocation Tool**: Prepare spawned agents for task execution
  - Reads agent configuration and validates existence
  - Returns formatted invocation strings for Task tool
  - Supports optional structured input data
  - Provides agent metadata for context-aware delegation

- **Agent Listing Tool**: Discover and inspect spawned agents
  - Scans `.claude/agents/` directory automatically
  - Returns agent names or full metadata
  - Enables dynamic agent discovery in workflows
  - Supports both detailed and lightweight modes
```

**Rationale**: Mirrors spawn_agent documentation style with 4 sub-bullets each. Emphasizes practical capabilities.

### 2. Planned Section Update (Lines 51-57)

**Update Action**: Remove "Agent Management" line since listing is now implemented

**Modified Content**:
```markdown
### Planned (Post-MVP)

- **Additional Tool Wrappers**: TodoWrite, Read, Edit, Bash, and more
- **Agent Communication**: Inter-agent messaging and shared state
- **Advanced Agent Management**: Terminate agents, monitor status, view metrics
- **Resources**: Agent state tracking, metrics, and history
- **Advanced Patterns**: Orchestrator, evaluator-optimizer, parallelization
```

**Rationale**: "Agent Management" partially complete (list ✓, terminate ✗), so reframe remaining work as "Advanced Agent Management"

### 3. Usage Section: Add "Invoke an Agent" Subsection (After line 206)

**Insert Location**: After "Invoke the Agent" natural language section, before "Development"

**New Content**:
```markdown
### Invoke an Agent with invoke_agent Tool

The `invoke_agent` tool reads agent configuration and prepares detailed invocation information:

```python
# Tool parameters
{
  "agent_name": "code-specialist",
  "task_description": "Implement a FastAPI endpoint for user authentication",
  "input_data": {  # Optional structured data
    "endpoint": "/api/auth/login",
    "method": "POST",
    "auth_required": False
  }
}
```

### Result

```python
{
  "status": "success",
  "agent_name": "code-specialist",
  "agent_config": {
    "name": "code-specialist",
    "description": "Expert in writing clean, tested Python code",
    "tools": "Read,Write,Edit,Bash,Grep,Glob",
    "model": "sonnet"
  },
  "system_prompt": "You are an expert Python developer...",
  "task": "Implement a FastAPI endpoint for user authentication",
  "input_data": {
    "endpoint": "/api/auth/login",
    "method": "POST",
    "auth_required": False
  },
  "suggested_invocation": "@code-specialist Implement a FastAPI endpoint...\n\nInput data:\nauth_required: false\nendpoint: /api/auth/login\nmethod: POST",
  "message": "Agent 'code-specialist' is ready. Use Task tool with: @code-specialist..."
}
```

The `suggested_invocation` field provides a ready-to-use string for Claude Code's Task tool or natural language delegation.
```

**Rationale**:
- Follows spawn_agent example structure
- Shows optional `input_data` usage (important feature)
- Demonstrates structured data passing to agents
- Includes realistic FastAPI use case

### 4. Usage Section: Add "List Agents" Subsection

**Insert Location**: After invoke_agent section

**New Content**:
```markdown
### List Available Agents

The `list_agents` tool discovers all spawned agents:

**Full Details Mode** (default):
```python
# Tool parameters
{
  "include_details": True  # Default, can be omitted
}
```

### Result

```python
{
  "status": "success",
  "count": 3,
  "agents_details": [
    {
      "name": "code-specialist",
      "description": "Expert in writing clean, tested Python code",
      "tools": "Read,Write,Edit,Bash,Grep,Glob",
      "model": "sonnet",
      "file": "/path/to/.claude/agents/code-specialist.md"
    },
    {
      "name": "test-writer",
      "description": "Creates comprehensive test suites with pytest",
      "tools": "Read,Write,Bash,Grep",
      "model": "sonnet",
      "file": "/path/to/.claude/agents/test-writer.md"
    },
    {
      "name": "reviewer",
      "description": "Performs thorough code reviews",
      "tools": "Read,Grep,Glob",
      "model": "sonnet",
      "file": "/path/to/.claude/agents/reviewer.md"
    }
  ],
  "message": "Found 3 agent(s). Use invoke_agent to run them or spawn_agent to create new ones."
}
```

**Names Only Mode** (lightweight):
```python
# Tool parameters
{
  "include_details": False
}
```

### Result

```python
{
  "status": "success",
  "count": 3,
  "agents": ["code-specialist", "test-writer", "reviewer"],
  "message": "Found 3 agent(s): code-specialist, test-writer, reviewer"
}
```

Use `include_details=False` when you only need agent names for quick checks or iteration.
```

**Rationale**:
- Shows both modes (important distinction)
- 3 example agents demonstrate real-world variety
- Names-only mode use case explained
- Realistic agent names and descriptions

### 5. Usage Section: Add "Multi-Agent Orchestration" Example

**Insert Location**: After list_agents section, before Development

**New Content**:
```markdown
### Multi-Agent Orchestration Workflow

Complete workflow showing all three tools working together:

```python
# 1. List existing agents to check what's available
list_result = await call_tool("list_agents", {"include_details": False})
# Returns: {"agents": ["reviewer", "tester"]}

# 2. Spawn a new agent if needed
if "code-specialist" not in list_result["agents"]:
    spawn_result = await call_tool("spawn_agent", {
        "name": "code-specialist",
        "description": "Expert in writing clean, tested Python code",
        "system_prompt": """You are an expert Python developer.

        ## Your Role
        - Implement code based on specifications
        - Write comprehensive tests
        - Follow PEP 8 and best practices

        ## Guidelines
        - Read existing code before changes
        - Make minimal, focused changes
        - Run tests before committing""",
        "tools": "Read,Write,Edit,Bash,Grep,Glob",
        "model": "sonnet"
    })
    # Agent created at .claude/agents/code-specialist.md

# 3. Invoke the agent with task details
invoke_result = await call_tool("invoke_agent", {
    "agent_name": "code-specialist",
    "task_description": "Add input validation to UserService.create_user() method",
    "input_data": {
        "file": "src/services/user_service.py",
        "method": "create_user",
        "validations": ["email_format", "password_strength", "username_unique"]
    }
})

# 4. Use suggested invocation for delegation
print(invoke_result["suggested_invocation"])
# Output: "@code-specialist Add input validation to UserService.create_user() method
#
# Input data:
# email_format: email_format
# file: src/services/user_service.py
# method: create_user
# password_strength: password_strength
# username_unique: username_unique"
```

This orchestration pattern enables:
- **Dynamic agent discovery**: Check what's available before spawning
- **Conditional agent creation**: Only create agents when needed
- **Structured task delegation**: Pass detailed context via input_data
- **Reusable agent pool**: Build up a library of specialized agents
```

**Rationale**:
- Shows complete lifecycle: list → spawn → invoke
- Demonstrates conditional logic (if agent not in list)
- Real-world example (code validation task)
- Explains benefits of orchestration pattern
- Uses realistic service/method names
- Shows structured input_data with multiple fields

### 6. Quick Start Section: Minor Update (Line 140)

**Current**: "The agent will be created in `.claude/agents/` and immediately available for use."

**Updated**: "The agent will be created in `.claude/agents/` and immediately available for use. List available agents with `list_agents` or invoke them with `invoke_agent`."

**Rationale**: Quick mention of new tools in Quick Start flow

## Code Example Style Guidelines for readme-updater

### Consistent Formatting
1. **Comments**: Use inline comments after parameters: `"model": "sonnet"  # Optional`
2. **Dictionaries**: Python dict syntax, not JSON
3. **Spacing**: Blank line before `# Result` heading
4. **Results**: Show as Python dicts, not prose
5. **Tool Calls**: Use `await call_tool(name, params)` syntax in workflows

### Content Principles
1. **Realistic Examples**: Use actual use cases (FastAPI, user auth, testing)
2. **Show Optional Parameters**: Demonstrate when to use/omit them
3. **Explain Key Fields**: Brief inline notes for important return values
4. **Error Cases**: Not shown in MVP docs (handled by tool implementations)

### Structural Consistency
Each tool section should have:
```markdown
### [Tool Name with Descriptive Title]

[1-sentence purpose statement]

```python
# Tool parameters
{...}
```

### Result

```python
{...}
```

[1-2 sentences explaining result or usage notes]
```

## Documentation Quality Metrics

**Completeness**:
- ✓ All three MVP tools documented
- ✓ Parameter reference complete
- ✓ Return value examples included
- ✓ Usage patterns demonstrated

**Clarity**:
- ✓ Progressive disclosure (spawn → list → invoke)
- ✓ Real-world examples
- ✓ Clear section headings
- ✓ Consistent formatting

**Actionability**:
- ✓ Copy-paste ready examples
- ✓ Complete workflows shown
- ✓ Optional parameters explained
- ✓ Integration patterns demonstrated

## Implementation Notes for readme-updater Agent

### Update Sequence
1. **Features Section** - Lines 42-57 (add bullets, modify planned)
2. **Quick Start** - Line 140 (minor addition)
3. **Usage Section** - After line 206 (three new subsections)
4. **Final Check** - Verify all code blocks use triple backticks + python

### Testing Checklist
- [ ] All code examples use consistent dictionary syntax
- [ ] Section headers match existing style (###)
- [ ] Examples show realistic use cases
- [ ] Optional parameters clearly marked
- [ ] Multi-agent workflow demonstrates all 3 tools
- [ ] Table of Contents remains accurate (no new TOC entries needed)

### Potential Issues
- **Line Numbers**: May shift during editing - use section markers instead
- **Code Block Formatting**: Ensure triple backticks with `python` tag
- **YAML Examples**: Only in spawn_agent result (agent file contents)
- **Consistency**: Match spawn_agent example structure for new sections

## Research Insights

### FastMCP Documentation Patterns
- Tool docs focus on practical usage over API reference style
- Examples show complete parameter dicts, not signatures
- Return values demonstrated with example output
- Workflow examples tie multiple tools together

### MCP Tool Documentation Best Practices
- Lead with purpose statement
- Show realistic, copy-paste ready examples
- Explain optional parameters in context
- Demonstrate integration patterns
- Keep tone technical but accessible

## Summary

The README update requires:
- **2 sections modified**: Features (add bullets), Quick Start (add sentence)
- **3 sections added**: Invoke tool, List tool, Orchestration workflow
- **~150 lines added**: Mostly code examples and results
- **Consistency maintained**: All examples follow spawn_agent style

The documentation will be complete, actionable, and consistent with existing style. Users will understand the full agent lifecycle and be able to build orchestration patterns immediately.

**Estimated Time**: 15-20 minutes for careful implementation
**Risk Level**: Low (additions only, no major restructuring)
**Testing**: Verify code blocks render correctly, examples are syntactically valid

---

*This plan was created by readme-analyzer agent on 2025-10-10*
*Total analysis size: ~4.2 KB*
*Ready for implementation by readme-updater agent*
